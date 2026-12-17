"""Winner scoring for ads and outlier scoring for posts. Pure functions."""
from __future__ import annotations

import math
from datetime import datetime, timedelta
from statistics import median

PROVEN_DAYS = 30
PROVEN_COPIES = 3
MIN_POST_AGE = timedelta(days=7)


def ad_score(days_running: int, copies: int) -> float:
    """Long-running ads and ads copied into many versions are what brands keep paying for."""
    return round(days_running * (1 + math.log2(max(copies, 1))), 1)


def is_proven(days_running: int, copies: int) -> bool:
    return days_running >= PROVEN_DAYS or copies >= PROVEN_COPIES


def score_ads(ads: list[dict]) -> list[dict]:
    for ad in ads:
        ad["score"] = ad_score(ad["days_running"] or 0, ad["copies"] or 1)
        ad["proven"] = int(is_proven(ad["days_running"] or 0, ad["copies"] or 1))
    return ads


def _metric(post: dict) -> str:
    return "views" if post["kind"] == "reel" and post.get("views") else "likes"


def score_posts(posts: list[dict], now: datetime) -> list[dict]:
    """outlier_score = value ÷ the account's typical (median) value for the same metric.

    The median skips pinned posts and posts younger than 7 days, which haven't finished collecting views.
    If fewer than 3 posts qualify, all non-pinned posts are used.
    """
    groups: dict[tuple[str, str], list[dict]] = {}
    for p in posts:
        p["metric"] = _metric(p)
        groups.setdefault((p["account"], p["metric"]), []).append(p)

    for group in groups.values():
        def value(p: dict) -> float | None:
            return p.get(p["metric"])

        def old_enough(p: dict) -> bool:
            if not p.get("posted_at"):
                return True
            return now - datetime.fromisoformat(p["posted_at"].replace("Z", "+00:00")) >= MIN_POST_AGE

        base = [value(p) for p in group if not p["is_pinned"] and old_enough(p) and value(p) is not None]
        if len(base) < 3:
            base = [value(p) for p in group if not p["is_pinned"] and value(p) is not None]
        typical = median(base) if base else None
        for p in group:
            v = value(p)
            p["typical"] = typical
            p["outlier_score"] = round(v / typical, 2) if typical and v is not None else None
    return posts


def top_ads(ads: list[dict], n: int, per_account: int = 4) -> list[dict]:
    """Best competitor ads by score, at most `per_account` from one brand so a big spender can't fill the list."""
    out: list[dict] = []
    taken: dict[str, int] = {}
    for a in sorted((a for a in ads if not a["is_client"]), key=lambda a: a["score"] or 0, reverse=True):
        if taken.get(a["account"], 0) < per_account:
            out.append(a)
            taken[a["account"]] = taken.get(a["account"], 0) + 1
        if len(out) == n:
            break
    return out


def top_posts(posts: list[dict], n: int, min_score: float = 1.5) -> list[dict]:
    # pinned posts are usually old and pinned for other reasons, so they don't count as current winners
    comp = [p for p in posts if not p["is_client"] and not p["is_pinned"] and (p["outlier_score"] or 0) >= min_score]
    return sorted(comp, key=lambda p: p["outlier_score"], reverse=True)[:n]
