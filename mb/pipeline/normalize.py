"""Turn raw Apify items into flat rows for the `ads` and `posts` tables. Pure functions, no I/O."""
from __future__ import annotations

import json
from datetime import datetime, timezone


def _ts(epoch: int | float | None) -> datetime | None:
    return datetime.fromtimestamp(epoch, tz=timezone.utc) if epoch else None


def ad_thumb_url(item: dict) -> str | None:
    snap = item.get("snapshot") or {}
    for img in snap.get("images") or []:
        if img.get("originalImageUrl") or img.get("resizedImageUrl"):
            return img.get("resizedImageUrl") or img.get("originalImageUrl")
    for vid in snap.get("videos") or []:
        if vid.get("videoPreviewImageUrl"):
            return vid["videoPreviewImageUrl"]
    for card in snap.get("cards") or []:
        url = card.get("resizedImageUrl") or card.get("originalImageUrl") or card.get("videoPreviewImageUrl")
        if url:
            return url
    return None


def normalize_ad(item: dict, run_id: int, account: str, is_client: bool, now: datetime) -> dict | None:
    ad_id = str(item.get("adArchiveID") or item.get("adArchiveId") or "")
    if not ad_id:
        return None
    snap = item.get("snapshot") or {}
    cards = snap.get("cards") or []
    body = ((snap.get("body") or {}).get("text") or "").strip()
    title = (snap.get("title") or "").strip()
    if not body and cards:  # carousel ads keep their text on the cards
        body = (cards[0].get("body") or "").strip()
        title = title or (cards[0].get("title") or "").strip()

    start = _ts(item.get("startDate"))
    end = _ts(item.get("endDate"))
    is_active = bool(item.get("isActive"))
    stop = now if is_active or not end else min(end, now)
    days = max(0, (stop - start).days) if start else 0

    return {
        "run_id": run_id,
        "account": account,
        "is_client": int(is_client),
        "ad_id": ad_id,
        "page_name": item.get("pageName") or snap.get("pageName"),
        "start_date": start.date().isoformat() if start else None,
        "days_running": days,
        "copies": int(item.get("collationCount") or 1),
        "is_active": int(is_active),
        "format": (snap.get("displayFormat") or "").upper() or None,
        "title": title or None,
        "body": body or None,
        "cta": snap.get("ctaText"),
        "link_url": snap.get("linkUrl") or (cards[0].get("linkUrl") if cards else None),
        "thumb_path": ad_thumb_url(item),  # remote URL until the thumbnail is downloaded
        "platforms": ",".join(item.get("publisherPlatform") or []),
        "score": None,
        "proven": None,
    }


def post_kind(item: dict) -> str:
    if item.get("productType") == "clips" or item.get("type") == "Video":
        return "reel"
    if item.get("type") == "Sidecar":
        return "carousel"
    return "image"


def normalize_post(item: dict, run_id: int, account: str, is_client: bool) -> dict | None:
    sc = item.get("shortCode")
    if not sc:
        return None
    likes = item.get("likesCount")
    comments = [c.get("text", "").strip() for c in (item.get("latestComments") or []) if c.get("text")]
    return {
        "run_id": run_id,
        "account": account,
        "is_client": int(is_client),
        "post_id": sc,
        "url": item.get("url") or f"https://www.instagram.com/p/{sc}/",
        "kind": post_kind(item),
        "caption": (item.get("caption") or "").strip() or None,
        "likes": likes if isinstance(likes, int) and likes >= 0 else None,
        "comments": item.get("commentsCount"),
        "views": item.get("videoPlayCount") or item.get("videoViewCount"),
        "posted_at": item.get("timestamp"),
        "is_pinned": int(bool(item.get("isPinned"))),
        "duration_s": item.get("videoDuration"),
        "top_comments": json.dumps(comments[:10], ensure_ascii=False),
        "thumb_path": item.get("displayUrl"),
        "metric": None,
        "typical": None,
        "outlier_score": None,
    }


def pick_page_id(items: list[dict], name: str) -> tuple[str, str] | None:
    """From keyword-search results, pick the advertiser whose page name best matches `name`."""
    target = _squash(name)
    counts: dict[str, tuple[str, int]] = {}
    for it in items:
        pname = it.get("pageName") or (it.get("snapshot") or {}).get("pageName") or ""
        pid = str(it.get("pageID") or it.get("pageId") or "")
        if pid and target and (target in _squash(pname) or _squash(pname) in target):
            counts[pid] = (pname, counts.get(pid, (pname, 0))[1] + 1)
    if not counts:
        return None
    pid, (pname, _) = max(counts.items(), key=lambda kv: kv[1][1])
    return pid, pname


def _squash(s: str) -> str:
    return "".join(ch for ch in s.lower() if ch.isalnum())
