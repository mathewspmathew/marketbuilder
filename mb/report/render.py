"""Render a run as one self-contained HTML page (same file is shown in the app and downloaded)."""
from __future__ import annotations

import base64
import json
from html import escape
from pathlib import Path

from mb.config import get_settings
from mb.store import Store

KIND_LABEL = {"mall": "Shopping mall", "online": "Online seller", "store": "Physical store"}


def load_report(store: Store, run_id: int) -> dict:
    run = store.get_run(run_id)
    client = store.get_client(run["client_id"])
    ads = store.rows("ads", run_id, "score DESC")
    posts = store.rows("posts", run_id, "outlier_score DESC")
    return {
        "run": run,
        "client": client,
        "competitors": store.list_competitors(client["id"]),
        "ads": {a["ad_id"]: a for a in ads},
        "posts": {p["post_id"]: p for p in posts},
        "winners": store.get_analysis(run_id, "winners") or [],
        "patterns": store.get_analysis(run_id, "patterns") or {},
        "ideas": store.get_analysis(run_id, "ideas") or [],
        "diff": store.get_analysis(run_id, "diff") or {},
    }


# ---- small helpers ------------------------------------------------------------------

def e(x) -> str:
    return escape(str(x)) if x not in (None, "") else ""


def url(u: str | None) -> str:
    """Only http(s) links reach the page; anything else (e.g. javascript:) becomes '#'."""
    u = (u or "").strip()
    return escape(u) if u.startswith(("https://", "http://")) else "#"


def local_media(path: str, data_dir: Path | None = None) -> Path | None:
    """The saved preview file for a stored thumb_path, or None. Paths saved on another machine
    (e.g. a laptop run shipped to the cloud app) are looked up by their part from media/ on."""
    if "://" in path:
        return None
    p = Path(path)
    if p.is_file():
        return p
    if "media" not in p.parts:
        return None
    root = (data_dir or get_settings().data_dir).resolve()
    q = root.joinpath(*p.parts[p.parts.index("media"):]).resolve()
    return q if q.is_relative_to(root / "media") and q.is_file() else None


def _img(path: str | None, cls: str = "thumb") -> str:
    if not path:
        return f'<div class="{cls} noimg">no preview</div>'
    p = local_media(path)
    if p:
        data = base64.b64encode(p.read_bytes()).decode()
        return f'<img class="{cls}" src="data:image/jpeg;base64,{data}" alt="">'
    return f'<img class="{cls}" src="{url(path)}" alt="" referrerpolicy="no-referrer">'


def ad_link(ad_id: str) -> str:
    return f"https://www.facebook.com/ads/library/?id={escape(ad_id)}"


def source_chip(ref: str, R: dict) -> str:
    kind, _, ident = ref.partition(":")
    if kind == "ad" and ident in R["ads"]:
        a = R["ads"][ident]
        return f'<a class="chip" href="{ad_link(ident)}" target="_blank">Ad · {e(a["account"])} · {a["days_running"]}d</a>'
    if kind == "post" and ident in R["posts"]:
        p = R["posts"][ident]
        score = f' · {p["outlier_score"]}×' if p.get("outlier_score") else ""
        return f'<a class="chip" href="{url(p["url"])}" target="_blank">{e(p["kind"].title())} · {e(p["account"])}{score}</a>'
    return f'<span class="chip">{e(ref)}</span>'


def chips(refs, R) -> str:
    return "".join(source_chip(r, R) for r in refs or [])


def unverified(item: dict) -> str:
    return '<span class="warn-badge">unverified: cites no data</span>' if item.get("ungrounded") else ""


# ---- sections -----------------------------------------------------------------------

def _header(R: dict) -> str:
    c, run, snap = R["client"], R["run"], R["patterns"].get("snapshot", [])
    comp = [s for s in snap if not s["is_client"]]
    total_ads = sum(s["active_ads"] for s in comp)
    proven = sum(s["proven_ads"] for s in comp)
    when = (run.get("finished_at") or run["started_at"])[:10]
    return f"""
<header>
  <div class="eyebrow">Competitor ad report · {e(when)}</div>
  <h1>{e(c['name'])}</h1>
  <div class="meta">{e(KIND_LABEL.get(c['kind'], c['kind']))} · {e(c.get('city'))} · {e(c.get('category'))}</div>
  <div class="stats">
    <div><b>{len(comp)}</b><span>competitors tracked</span></div>
    <div><b>{total_ads}</b><span>active competitor ads</span></div>
    <div><b>{proven}</b><span>proven ads (30+ days or 3+ copies)</span></div>
    <div><b>{len(R['ideas'])}</b><span>new ad ideas</span></div>
  </div>
  <p class="summary">{e(R['patterns'].get('summary'))}</p>
</header>"""


def _diff(R: dict) -> str:
    d = R["diff"]
    if not d or d.get("previous_run_id") is None:
        return """<section><h2>What changed this week</h2>
<p class="muted">This is the first report for this client. Next week's run will show new and stopped competitor ads here.</p></section>"""
    rows = "".join(f"<tr><td>{e(x['account'])}</td><td class='pos'>+{x['new']}</td><td class='neg'>−{x['stopped']}</td>"
                   f"<td>{x['still_running']}</td></tr>" for x in d["per_account"])
    new = [R["ads"][i] for i in d.get("new_ads", []) if i in R["ads"]][:6]
    new_html = "".join(f'<li>{source_chip("ad:" + a["ad_id"], R)} {e((a["title"] or a["body"] or "")[:120])}</li>' for a in new)
    stopped = "".join(f"<li><b>{e(s['account'])}</b>: {e((s['title'] or s['body'] or '')[:120])}</li>"
                      for s in d.get("stopped_ads", [])[:6])
    return f"""<section><h2>What changed this week</h2>
<table><tr><th>Brand</th><th>New ads</th><th>Stopped</th><th>Still running</th></tr>{rows}</table>
<div class="two">
<div><h3>New ads</h3><ul>{new_html or '<li class="muted">none</li>'}</ul></div>
<div><h3>Stopped ads</h3><ul>{stopped or '<li class="muted">none</li>'}</ul></div>
</div></section>"""


def _ideas(R: dict) -> str:
    cards = []
    for i, idea in enumerate(R["ideas"], 1):
        hooks = "".join(f"<li>{e(h)}</li>" for h in idea.get("hooks") or [])
        beats = "".join(f"<li>{e(b)}</li>" for b in idea.get("script") or [])
        cards.append(f"""
<div class="idea">
  <div class="idea-head"><span class="num">{i}</span><h3>{e(idea.get('title'))}</h3>{unverified(idea)}</div>
  <div class="tags"><span>{e(idea.get('format'))}</span><span>{e(idea.get('angle'))}</span></div>
  <div class="two">
    <div><h4>Hook options</h4><ol>{hooks}</ol></div>
    <div><h4>Script / layout</h4><ol>{beats}</ol></div>
  </div>
  <p><b>Offer:</b> {e(idea.get('offer'))} &nbsp;·&nbsp; <b>CTA:</b> {e(idea.get('cta'))} &nbsp;·&nbsp; <b>Audience:</b> {e(idea.get('audience'))}</p>
  <p class="why">{e(idea.get('why'))}</p>
  <div class="based">Based on: {chips(idea.get('based_on'), R)}</div>
</div>""")
    return f'<section><h2>{len(R["ideas"])} ad ideas for this week</h2>{"".join(cards)}</section>'


def _winners(R: dict) -> str:
    cards = []
    for w in R["winners"]:
        kind, _, ident = w["source_id"].partition(":")
        if kind == "ad" and ident in R["ads"]:
            a = R["ads"][ident]
            img, link = _img(a["thumb_path"]), ad_link(ident)
            stats = f'Running <b>{a["days_running"]} days</b> · <b>{a["copies"]}</b> copies · {e(a["format"])}'
            text = a["body"] or a["title"] or ""
        elif kind == "post" and ident in R["posts"]:
            p = R["posts"][ident]
            img, link = _img(p["thumb_path"]), p["url"]
            stats = f'<b>{p["outlier_score"]}×</b> its usual {e(p["metric"])} · {e(p["kind"])}'
            text = p["caption"] or ""
        else:
            continue
        cards.append(f"""
<div class="win">
  <a href="{url(link)}" target="_blank">{img}</a>
  <div class="win-body">
    <div class="acct">{e(w.get('account'))}</div>
    <div class="stat">{stats}</div>
    <p class="adtext">{e(text[:260])}{'…' if len(text) > 260 else ''}</p>
    <dl>
      <dt>Hook</dt><dd>{e(w.get('hook'))}</dd>
      <dt>Angle</dt><dd>{e(w.get('angle'))}</dd>
      <dt>Offer</dt><dd>{e(w.get('offer'))}</dd>
      <dt>Why it works</dt><dd>{e(w.get('why_it_works'))}</dd>
    </dl>
    <a class="open" href="{url(link)}" target="_blank">Open original ↗</a>
  </div>
</div>""")
    return f'<section><h2>What is working for competitors</h2><div class="grid">{"".join(cards) or "<p class=muted>No winners found.</p>"}</div></section>'


def _patterns(R: dict) -> str:
    P = R["patterns"]

    def items(key, title_key, extra_key=None):
        out = []
        for it in P.get(key) or []:
            extra = f'<div class="muted">{e(it.get(extra_key))}</div>' if extra_key and it.get(extra_key) else ""
            out.append(f'<li><b>{e(it.get(title_key))}</b>{unverified(it)}{extra}<div>{chips(it.get("evidence"), R)}</div></li>')
        return "".join(out) or '<li class="muted">none</li>'

    offers = "".join(f'<li><b>{e(o.get("account"))}</b>: {e(o.get("offer"))} {chips(o.get("evidence"), R)}</li>'
                     for o in P.get("offers_seen") or []) or '<li class="muted">none</li>'
    voice = "".join(f'<li><b>{e(v.get("theme"))}</b> — “{e(v.get("quote"))}” {chips(v.get("evidence"), R)}</li>'
                    for v in P.get("customer_voice") or []) or '<li class="muted">no useful comments found</li>'
    return f"""<section><h2>Market patterns</h2>
<div class="two">
  <div><h3>What competitors keep doing</h3><ul class="list">{items('patterns', 'pattern')}</ul></div>
  <div><h3>Gaps the client can own</h3><ul class="list">{items('gaps', 'gap', 'why_it_matters')}</ul></div>
</div>
<div class="two">
  <div><h3>Offers seen</h3><ul class="list">{offers}</ul></div>
  <div><h3>What customers say</h3><ul class="list">{voice}</ul></div>
</div></section>"""


def _snapshot(R: dict) -> str:
    angles = {c.get("account"): c for c in R["patterns"].get("competitors") or []}
    rows = []
    for s in R["patterns"].get("snapshot", []):
        a = angles.get(s["account"], {})
        fmts = ", ".join(f"{k.title()} {v}" for k, v in s["formats"].items()) or "–"
        views = f'{s["median_reel_views"]:,}' if s.get("median_reel_views") else "–"
        rows.append(f"<tr class='{'client' if s['is_client'] else ''}'><td>{e(s['account'])}{' (client)' if s['is_client'] else ''}</td>"
                    f"<td>{s['active_ads']}</td><td>{s['proven_ads']}</td><td>{s['longest_running_days']}d</td><td>{e(fmts)}</td>"
                    f"<td>{views}</td><td>{e(', '.join(a.get('main_angles') or []))}</td></tr>")
    return f"""<section><h2>Competitor snapshot</h2>
<table><tr><th>Brand</th><th>Active ads</th><th>Proven</th><th>Longest</th><th>Formats</th><th>Median reel views</th><th>Main angles</th></tr>
{''.join(rows)}</table></section>"""


def _outliers(R: dict) -> str:
    posts = [p for p in R["posts"].values() if not p["is_client"] and (p.get("outlier_score") or 0) >= 1.5][:8]
    if not posts:
        return ""
    rows = "".join(f"<tr><td>{e(p['account'])}</td><td><a href='{url(p['url'])}' target='_blank'>{e(p['kind'])}</a></td>"
                   f"<td>{(p.get(p['metric']) or 0):,} {e(p['metric'])}</td><td>{int(p['typical'] or 0):,}</td>"
                   f"<td><b>{p['outlier_score']}×</b></td><td>{e((p.get('posted_at') or '')[:10])}</td>"
                   f"<td>{e((p.get('caption') or '')[:80])}</td></tr>" for p in posts)
    return f"""<section><h2>Organic posts that beat their usual numbers</h2>
<table><tr><th>Account</th><th>Post</th><th>Result</th><th>Typical</th><th>Score</th><th>Date</th><th>Caption opener</th></tr>{rows}</table></section>"""


def _footer(R: dict) -> str:
    warns = "".join(f"<li>{e(w)}</li>" for w in R["run"].get("warnings") or [])
    w_html = f'<details><summary>Data notes ({len(R["run"]["warnings"])})</summary><ul>{warns}</ul></details>' if warns else ""
    return f"""<footer>{w_html}
<p class="muted">Sources: Meta Ad Library (active ads, India) and public Instagram posts. Ads are "proven" when they have run 30+ days
or the brand runs 3+ copies, a sign it keeps paying for them. Every idea and pattern links to the ads/posts it is based on.</p></footer>"""


CSS = """
*{box-sizing:border-box} body{font-family:Inter,-apple-system,Segoe UI,Roboto,sans-serif;margin:0;background:#f6f5f2;color:#1d1d1f;line-height:1.5}
.wrap{max-width:1080px;margin:0 auto;padding:32px 24px}
header{background:#14213d;color:#fff;border-radius:16px;padding:28px 32px;margin-bottom:24px}
.eyebrow{text-transform:uppercase;letter-spacing:.08em;font-size:12px;opacity:.7}
h1{margin:4px 0 2px;font-size:32px} .meta{opacity:.8}
.stats{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:20px 0 8px}
.stats div{background:rgba(255,255,255,.08);border-radius:10px;padding:12px}
.stats b{display:block;font-size:26px} .stats span{font-size:13px;opacity:.8}
.summary{font-size:16px;margin:12px 0 0}
section{background:#fff;border-radius:16px;padding:24px 28px;margin-bottom:20px;box-shadow:0 1px 2px rgba(0,0,0,.05)}
h2{margin:0 0 16px;font-size:21px} h3{font-size:16px;margin:12px 0 6px} h4{margin:8px 0 4px;font-size:13px;text-transform:uppercase;color:#666}
.two{display:grid;grid-template-columns:1fr 1fr;gap:24px}
.idea{border:1px solid #e6e3dc;border-radius:12px;padding:16px 20px;margin-bottom:14px}
.idea-head{display:flex;align-items:center;gap:10px} .idea-head h3{margin:0}
.num{background:#fca311;color:#14213d;font-weight:700;border-radius:50%;width:28px;height:28px;display:inline-flex;align-items:center;justify-content:center}
.tags span{display:inline-block;background:#eef1f8;border-radius:6px;padding:2px 8px;font-size:13px;margin:8px 6px 0 0}
.why{color:#444;font-style:italic} .based{font-size:13px}
.chip{display:inline-block;background:#f2efe8;color:#14213d;border-radius:999px;padding:2px 10px;margin:2px 4px 2px 0;font-size:12px;text-decoration:none}
.chip:hover{background:#fca311}
.grid{display:grid;grid-template-columns:1fr 1fr;gap:16px}
.win{display:flex;gap:14px;border:1px solid #e6e3dc;border-radius:12px;padding:12px}
.thumb{width:130px;height:130px;object-fit:cover;border-radius:8px;flex-shrink:0;background:#eee}
.noimg{display:flex;align-items:center;justify-content:center;color:#999;font-size:12px}
.acct{font-weight:700} .stat{font-size:13px;color:#555} .adtext{font-size:13px;color:#333;margin:6px 0}
dl{display:grid;grid-template-columns:90px 1fr;gap:2px 8px;font-size:13px;margin:6px 0} dt{color:#777} dd{margin:0}
.open{font-size:13px}
table{width:100%;border-collapse:collapse;font-size:14px} th,td{text-align:left;padding:8px;border-bottom:1px solid #eee;vertical-align:top}
th{color:#666;font-weight:600;font-size:12px;text-transform:uppercase} tr.client td{background:#fff8e8}
.pos{color:#1a7f37;font-weight:600} .neg{color:#b42318;font-weight:600}
.list li{margin-bottom:10px} .muted{color:#888} .warn-badge{background:#fde2e1;color:#b42318;font-size:11px;border-radius:6px;padding:1px 6px;margin-left:6px}
footer{font-size:13px;padding:8px 4px}
@media (max-width:800px){.two,.grid,.stats{grid-template-columns:1fr}}
"""


def render_html(R: dict) -> str:
    body = "".join([_header(R), _ideas(R), _winners(R), _diff(R), _patterns(R), _snapshot(R), _outliers(R), _footer(R)])
    title = f"{R['client']['name']} — competitor ad report"
    return f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>{e(title)}</title><style>{CSS}</style></head><body><div class="wrap">{body}</div></body></html>"""
