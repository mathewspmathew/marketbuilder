"""Pipeline steps. Each node takes the graph state and returns the keys it changes."""
from __future__ import annotations

import json
import hashlib
import operator
import re
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import datetime, timezone
from statistics import median
from typing import Annotated, Any, Callable, TypedDict

import httpx

from mb.images import shrink
from mb.pipeline import prompts
from mb.pipeline.grounding import ground_list, ground_patterns, ground_winners
from mb.pipeline.normalize import normalize_ad, normalize_post, pick_page_id
from mb.pipeline.scoring import score_ads, score_posts, top_ads, top_posts
from mb.sources.apify import ADS_ACTOR, IG_ACTOR, Apify, ads_input, page_ads_url, posts_input
from mb.sources.budget import Budget
from mb.sources.openrouter import OpenRouter
from mb.store import Store

ADS_PER_ACCOUNT = 30
POSTS_PER_ACCOUNT = 30
RESOLVE_LIMIT = 20        # ads fetched when looking up a brand's page by name
WINNER_ADS = 10
WINNER_POSTS = 6
N_IDEAS = 5


class State(TypedDict, total=False):
    run_id: int
    client: dict
    competitors: list[dict]
    raw_ads: Annotated[list[dict], operator.add]     # [{account, is_client, items}]
    raw_posts: Annotated[list[dict], operator.add]
    ads: list[dict]
    posts: list[dict]
    win_ads: list[dict]
    win_posts: list[dict]
    winners: list[dict]
    patterns: dict
    ideas: list[dict]
    diff: dict
    warnings: Annotated[list[str], operator.add]


_SAFE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")


def _media_name(kind: str, item_id: Any) -> str:
    """File name for a scraped item's preview. IDs come from scraped data, so anything that is not a plain
    ID gets hashed: it can never point outside the media folder."""
    sid = str(item_id)
    if not _SAFE_ID.fullmatch(sid):
        sid = hashlib.sha256(sid.encode()).hexdigest()[:24]
    return f"{kind}_{sid}.jpg"


@dataclass
class Deps:
    store: Store
    apify: Apify
    llm: OpenRouter
    budget: Budget
    now: datetime
    on_step: Callable[[str], None] = lambda step: None


def _accounts(state: State) -> list[dict]:
    c = state["client"]
    accs = [{"account": c["name"], "is_client": True, "fb_ref": c.get("fb_ref") or "", "ig": c.get("ig_handle") or ""}]
    accs += [{"account": x["name"], "is_client": False, "fb_ref": x.get("fb_ref") or "", "ig": x.get("ig_handle") or ""}
             for x in state["competitors"]]
    return accs


# ---- 1. load_client ---------------------------------------------------------------

def load_client(state: State, d: Deps) -> dict:
    run = d.store.get_run(state["run_id"])
    client = d.store.get_client(run["client_id"])
    competitors = d.store.list_competitors(client["id"])
    if not competitors:
        raise ValueError("Add at least one competitor before running a report")
    return {"client": client, "competitors": competitors}


# ---- 2. collect_ads -----------------------------------------------------------------

def _fetch_ads(acc: dict, d: Deps, run_id: int) -> tuple[dict, list[str]]:
    """Find the account's active ads. Order: given Facebook link → facebook.com/<ig handle> → name search."""
    warnings: list[str] = []

    def run(url: str, limit: int) -> list[dict]:
        res = d.apify.run(ADS_ACTOR, ads_input(url, limit)[0], limit, d.budget)
        d.store.index_raw(run_id, "apify", ADS_ACTOR, acc["account"], res.path, res.from_cache)
        return res.items

    def result(items):
        return {"account": acc["account"], "is_client": acc["is_client"], "items": items}, warnings

    ref = acc["fb_ref"].strip()
    if ref.startswith("http"):
        items = run(ref, ADS_PER_ACCOUNT)
        if items or "ads/library" in ref:
            return result(items)
        warnings.append(f"{acc['account']}: the Facebook link returned no active ads")

    if acc["ig"]:  # many brands use the same handle on Facebook; costs nothing if the page doesn't exist
        items = run(f"https://www.facebook.com/{acc['ig']}", ADS_PER_ACCOUNT)
        if items:
            return result(items)

    name = ref if ref and not ref.startswith("http") else acc["account"]
    found = pick_page_id(run(name, RESOLVE_LIMIT), name)
    if found:
        return result(run(page_ads_url(found[0]), ADS_PER_ACCOUNT))
    warnings.append(f"{acc['account']}: no active Meta ads found. If they do run ads, add their Facebook page link")
    return result([])


def collect_ads(state: State, d: Deps) -> dict:
    accs = _accounts(state)
    out, warnings = [], []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_fetch_ads, a, d, state["run_id"]) for a in accs]
        for acc, f in zip(accs, futures):
            try:
                result, warn = f.result()
                out.append(result)
                warnings += warn
            except Exception as e:  # keep going: one broken page shouldn't kill the report
                warnings.append(f"{acc['account']}: ads collection failed ({type(e).__name__}: {e})")
    return {"raw_ads": out, "warnings": warnings}


# ---- 3. collect_posts ---------------------------------------------------------------

def _fetch_posts(acc: dict, d: Deps, run_id: int) -> tuple[dict, list[str]]:
    res = d.apify.run(IG_ACTOR, posts_input(acc["ig"], POSTS_PER_ACCOUNT), POSTS_PER_ACCOUNT, d.budget)
    d.store.index_raw(run_id, "apify", IG_ACTOR, acc["account"], res.path, res.from_cache)
    warnings = [f"{acc['account']} (@{acc['ig']}): {e}" for e in res.errors]
    return {"account": acc["account"], "is_client": acc["is_client"], "items": res.items}, warnings


def collect_posts(state: State, d: Deps) -> dict:
    accs = [a for a in _accounts(state) if a["ig"]]
    missing = [a["account"] for a in _accounts(state) if not a["ig"]]
    warnings = [f"{m}: no Instagram handle, posts skipped" for m in missing]
    out = []
    with ThreadPoolExecutor(max_workers=6) as pool:
        futures = [pool.submit(_fetch_posts, a, d, state["run_id"]) for a in accs]
        for acc, f in zip(accs, futures):
            try:
                result, warn = f.result()
                out.append(result)
                warnings += warn
            except Exception as e:
                warnings.append(f"{acc['account']}: Instagram collection failed ({type(e).__name__}: {e})")
    return {"raw_posts": out, "warnings": warnings}


# ---- 4. normalize -------------------------------------------------------------------

def _download(url: str | None, key: str, store: Store) -> str | None:
    """Save a preview (shrunk) under key in the files table. Returns the key, or the URL if it can't be fetched."""
    if not url or not url.startswith(("https://", "http://")):
        return None  # scraped value that isn't a link: never keep it (it could name another stored file)
    if store.has_file(key):
        return key
    try:
        r = httpx.get(url, timeout=20, follow_redirects=True)
        r.raise_for_status()
        store.put_file(key, shrink(r.content))
        return key
    except (httpx.HTTPError, OSError):  # OSError: not an image
        return url


def normalize(state: State, d: Deps) -> dict:
    run_id = state["run_id"]
    ads: dict[str, dict] = {}
    for block in state.get("raw_ads", []):
        for it in block["items"]:
            row = normalize_ad(it, run_id, block["account"], block["is_client"], d.now)
            if row:
                ads.setdefault(row["ad_id"], row)
    posts: dict[str, dict] = {}
    for block in state.get("raw_posts", []):
        for it in block["items"]:
            row = normalize_post(it, run_id, block["account"], block["is_client"])
            if row:
                posts.setdefault(row["post_id"], row)

    jobs = [(r, f"media/{run_id}/{_media_name('ad', r['ad_id'])}") for r in ads.values()]
    jobs += [(r, f"media/{run_id}/{_media_name('post', r['post_id'])}") for r in posts.values()]
    with ThreadPoolExecutor(max_workers=6) as pool:
        for (row, key), saved in zip(jobs, pool.map(lambda j: _download(j[0]["thumb_path"], j[1], d.store), jobs)):
            row["thumb_path"] = saved
    return {"ads": list(ads.values()), "posts": list(posts.values())}


# ---- 5. score -----------------------------------------------------------------------

def score(state: State, d: Deps) -> dict:
    ads = score_ads(state["ads"])
    posts = score_posts(state["posts"], d.now)
    d.store.save_rows("ads", ads)
    d.store.save_rows("posts", posts)
    return {"ads": ads, "posts": posts}


# ---- 6. pick_winners ----------------------------------------------------------------

def pick_winners(state: State, d: Deps) -> dict:
    return {"win_ads": top_ads(state["ads"], WINNER_ADS), "win_posts": top_posts(state["posts"], WINNER_POSTS)}


def _valid_ids(state: State) -> set[str]:
    return {f"ad:{a['ad_id']}" for a in state["ads"]} | {f"post:{p['post_id']}" for p in state["posts"]}


# ---- 7. analyze_winners (LLM) ----------------------------------------------------------

def analyze_winners(state: State, d: Deps) -> dict:
    if not state["win_ads"] and not state["win_posts"]:
        d.store.save_analysis(state["run_id"], "winners", [])
        return {"winners": [], "warnings": ["No competitor ads or outlier posts found, so there are no winners to analyse"]}
    client_txt = prompts.client_block(state["client"], state["competitors"])
    data = d.llm.json(prompts.SYSTEM, prompts.winners_prompt(client_txt, state["win_ads"], state["win_posts"]),
                      d.budget, op="analyze_winners")
    winners, dropped = ground_winners(data.get("winners") or [], _valid_ids(state))
    d.store.save_analysis(state["run_id"], "winners", winners)
    warn = [f"Dropped {dropped} winner breakdown(s) that cited no real ad/post"] if dropped else []
    return {"winners": winners, "warnings": warn}


# ---- 8. patterns_and_gaps (LLM) ----------------------------------------------------------

def competitor_snapshot(state: State) -> list[dict]:
    snap = []
    for acc in _accounts(state):
        name = acc["account"]
        ads = [a for a in state["ads"] if a["account"] == name]
        posts = [p for p in state["posts"] if p["account"] == name]
        reel_views = [p["views"] for p in posts if p["kind"] == "reel" and p.get("views")]
        snap.append({
            "account": name,
            "is_client": acc["is_client"],
            "active_ads": len(ads),
            "proven_ads": sum(a["proven"] for a in ads),
            "longest_running_days": max((a["days_running"] for a in ads), default=0),
            "formats": dict(Counter(a["format"] or "?" for a in ads).most_common()),
            "ctas": dict(Counter(a["cta"] or "-" for a in ads).most_common(4)),
            "posts_collected": len(posts),
            "median_reel_views": int(median(reel_views)) if reel_views else None,
        })
    return snap


def patterns_and_gaps(state: State, d: Deps) -> dict:
    client_txt = prompts.client_block(state["client"], state["competitors"])
    snapshot = competitor_snapshot(state)
    win_ids = {a["ad_id"] for a in state["win_ads"]}
    other_ads = sorted((a for a in state["ads"] if not a["is_client"] and a["ad_id"] not in win_ids),
                       key=lambda a: a["score"] or 0, reverse=True)[:25]
    client_ads = [a for a in state["ads"] if a["is_client"]][:15]
    client_posts = sorted((p for p in state["posts"] if p["is_client"]),
                          key=lambda p: p.get("posted_at") or "", reverse=True)[:12]
    comments = []
    for p in sorted(state["posts"], key=lambda p: p["comments"] or 0, reverse=True)[:15]:
        for text in json.loads(p["top_comments"] or "[]")[:4]:
            comments.append({"post_id": p["post_id"], "account": p["account"], "text": text})

    data = d.llm.json(prompts.SYSTEM, prompts.patterns_prompt(
        client_txt, snapshot, state["winners"], client_ads, client_posts, other_ads, comments[:50]),
        d.budget, op="patterns_and_gaps")
    data, flagged = ground_patterns(data, _valid_ids(state))
    data["snapshot"] = snapshot
    d.store.save_analysis(state["run_id"], "patterns", data)
    warn = [f"{flagged} pattern/gap item(s) cite no real ad/post (marked as unverified)"] if flagged else []
    return {"patterns": data, "warnings": warn}


# ---- 9. write_ideas (LLM) ------------------------------------------------------------------

def write_ideas(state: State, d: Deps) -> dict:
    client_txt = prompts.client_block(state["client"], state["competitors"])
    patterns = {k: v for k, v in state["patterns"].items() if k != "snapshot"}
    data = d.llm.json(prompts.SYSTEM, prompts.ideas_prompt(client_txt, state["winners"], patterns, N_IDEAS),
                      d.budget, op="write_ideas")
    ideas, flagged = ground_list(data.get("ideas") or [], "based_on", _valid_ids(state))
    d.store.save_analysis(state["run_id"], "ideas", ideas)
    warn = [f"{flagged} idea(s) cite no real ad/post (marked as unverified)"] if flagged else []
    return {"ideas": ideas, "warnings": warn}


# ---- 10. diff ------------------------------------------------------------------------------

def diff_ads(current: list[dict], previous: list[dict]) -> dict:
    cur = {a["ad_id"]: a for a in current}
    prev = {a["ad_id"]: a for a in previous}
    accounts = sorted({a["account"] for a in current} | {a["account"] for a in previous})
    per_account = []
    for acc in accounts:
        c_ids = {i for i, a in cur.items() if a["account"] == acc}
        p_ids = {i for i, a in prev.items() if a["account"] == acc}
        per_account.append({"account": acc, "new": len(c_ids - p_ids), "stopped": len(p_ids - c_ids),
                            "still_running": len(c_ids & p_ids)})
    return {
        "per_account": per_account,
        "new_ads": [a["ad_id"] for i, a in cur.items() if i not in prev],
        "stopped_ads": [{"ad_id": i, "account": a["account"], "title": a["title"], "body": (a["body"] or "")[:160]}
                        for i, a in prev.items() if i not in cur],
    }


def diff(state: State, d: Deps) -> dict:
    prev_id = d.store.previous_done_run(state["client"]["id"], state["run_id"])
    if prev_id is None:
        result: dict[str, Any] = {"previous_run_id": None}
    else:
        result = {"previous_run_id": prev_id, **diff_ads(state["ads"], d.store.rows("ads", prev_id))}
    d.store.save_analysis(state["run_id"], "diff", result)
    return {"diff": result}


# ---- 11. save_report -------------------------------------------------------------------------

def save_report(state: State, d: Deps) -> dict:
    d.store.update_run(state["run_id"], status="done", step="done", finished_at=datetime.now(timezone.utc).isoformat(
        timespec="seconds"), cost_usd=round(d.budget.spent_usd, 4), warnings=state.get("warnings", []))
    return {}
