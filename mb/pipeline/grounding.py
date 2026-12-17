"""Check that every LLM claim cites real ads/posts from this run (CLAUDE.md: no advice without data)."""
from __future__ import annotations

import re

_ID = re.compile(r"(ad|post):\s*([A-Za-z0-9_\-]+)")


def normalize_ids(refs, valid: set[str]) -> list[str]:
    """Keep only citations that exist in this run, in the canonical 'ad:<id>' / 'post:<id>' form."""
    if isinstance(refs, str):
        refs = [refs]
    out: list[str] = []
    for ref in refs or []:
        for kind, ident in _ID.findall(str(ref)):
            key = f"{kind}:{ident}"
            if key in valid and key not in out:
                out.append(key)
    return out


def ground_winners(items: list[dict], valid: set[str]) -> tuple[list[dict], int]:
    """Drop breakdowns whose source_id isn't in the data. Returns (kept, dropped_count)."""
    kept = []
    for it in items or []:
        ids = normalize_ids(it.get("source_id"), valid)
        if ids:
            kept.append({**it, "source_id": ids[0]})
    return kept, len(items or []) - len(kept)


def ground_list(items: list[dict], field: str, valid: set[str]) -> tuple[list[dict], int]:
    """Clean the citation field; mark items that cite nothing real as ungrounded."""
    out, flagged = [], 0
    for it in items or []:
        ids = normalize_ids(it.get(field), valid)
        it = {**it, field: ids, "ungrounded": not ids}
        flagged += not ids
        out.append(it)
    return out, flagged


def ground_patterns(data: dict, valid: set[str]) -> tuple[dict, int]:
    data = dict(data)
    total = 0
    for key in ("patterns", "offers_seen", "gaps", "customer_voice"):
        data[key], n = ground_list(data.get(key) or [], "evidence", valid)
        total += n
    return data, total
