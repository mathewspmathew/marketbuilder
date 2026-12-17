"""Apify adapter: run an actor with a spend cap, cache raw results, log cost."""
from __future__ import annotations

import hashlib
import json
import threading
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Protocol
from urllib.parse import quote_plus

import httpx
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from mb.sources.budget import Budget

API = "https://api.apify.com/v2"

ADS_ACTOR = "apify~facebook-ads-scraper"
IG_ACTOR = "apify~instagram-scraper"

# USD per result on the FREE tier (checked 2026-12-16); higher tiers are cheaper, so this is an upper bound.
PRICE_PER_ITEM = {ADS_ACTOR: 0.0058, IG_ACTOR: 0.0027}

TERMINAL = {"SUCCEEDED", "FAILED", "ABORTED", "TIMED-OUT"}

# Apify's free plan allows 5 actor runs at once; keep one slot free for manual use.
MAX_CONCURRENT_RUNS = 4
_run_slots = threading.Semaphore(MAX_CONCURRENT_RUNS)


class Files(Protocol):
    """Where raw responses are cached: the store's files table."""
    def get_file(self, key: str) -> bytes | None: ...
    def put_file(self, key: str, data: bytes) -> None: ...


class ApifyLimitError(RuntimeError):
    """Apify refused to start a run (HTTP 402): usually the monthly usage limit of the plan."""


@dataclass
class ApifyResult:
    items: list[dict]
    errors: list[str]
    from_cache: bool
    path: str
    cost_usd: float


def _retryable(e: BaseException) -> bool:
    if isinstance(e, httpx.HTTPStatusError):
        return e.response.status_code == 429 or e.response.status_code >= 500
    return isinstance(e, httpx.TransportError)


class Apify:
    def __init__(self, token: str, files: Files, freshness_hours: float, client: httpx.Client | None = None):
        if not token:
            raise ValueError("APIFY_TOKEN is missing from .env")
        self.files = files
        self.freshness_s = freshness_hours * 3600
        self.http = client or httpx.Client(timeout=90, headers={"Authorization": f"Bearer {token}"})

    # ---- public -----------------------------------------------------------
    def run(self, actor: str, run_input: dict, max_items: int, budget: Budget,
            run_timeout_s: int = 600) -> ApifyResult:
        path = self._cache_key(actor, run_input)
        cached = self._read_cache(path)
        if cached is not None:
            items, errors = _split_errors(cached["items"])
            return ApifyResult(items, errors, True, path, 0.0)

        estimate = max_items * PRICE_PER_ITEM.get(actor, 0.01) * 1.2 + 0.01
        cap = budget.require(estimate)
        try:
            with _run_slots:
                run = self._post(f"/acts/{actor}/runs", run_input,
                                 params={"maxTotalChargeUsd": f"{cap:.2f}", "waitForFinish": 60})
                run = self._wait(run, run_timeout_s)
        except httpx.HTTPStatusError as e:
            budget.add("apify", actor, 0.0, reserved=cap, failed=True)
            if e.response.status_code == 402:
                raise ApifyLimitError(f"Apify refused the run (402): {_error_message(e.response)}") from e
            raise
        except Exception:
            budget.add("apify", actor, 0.0, reserved=cap, failed=True)
            raise
        raw_items = self._get(f"/datasets/{run['defaultDatasetId']}/items", params={"clean": "true"})
        items, errors = _split_errors(raw_items)
        if run["status"] != "SUCCEEDED":
            errors.append(f"Apify run {run['id']} ended {run['status']}; kept {len(items)} results")

        cost = round(len(items) * PRICE_PER_ITEM.get(actor, 0.01), 4)
        budget.add("apify", actor, cost, reserved=cap, items=len(items), run_id=run["id"],
                   charged_events=run.get("chargedEventCounts"))
        self._write_cache(path, actor, run_input, raw_items, run, cost)
        return ApifyResult(items, errors, False, path, cost)

    # ---- helpers ------------------------------------------------------------
    def _wait(self, run: dict, timeout_s: int) -> dict:
        deadline = time.monotonic() + timeout_s
        while run["status"] not in TERMINAL:
            if time.monotonic() > deadline:
                self._post(f"/actor-runs/{run['id']}/abort", None)
                run = self._get(f"/actor-runs/{run['id']}")
                break
            run = self._get(f"/actor-runs/{run['id']}", params={"waitForFinish": 60})
        return run

    @retry(retry=retry_if_exception(_retryable), stop=stop_after_attempt(4),
           wait=wait_exponential(multiplier=2, max=30), reraise=True)
    def _get(self, path: str, params: dict | None = None):
        r = self.http.get(API + path, params=params)
        r.raise_for_status()
        body = r.json()
        return body["data"] if isinstance(body, dict) and "data" in body else body

    @retry(retry=retry_if_exception(_retryable), stop=stop_after_attempt(3),
           wait=wait_exponential(multiplier=2, max=30), reraise=True)
    def _post(self, path: str, payload: dict | None, params: dict | None = None):
        r = self.http.post(API + path, json=payload, params=params)
        r.raise_for_status()
        return r.json()["data"]

    def _cache_key(self, actor: str, run_input: dict) -> str:
        key = hashlib.sha256(json.dumps([actor, run_input], sort_keys=True).encode()).hexdigest()[:20]
        return f"raw/apify/{actor.replace('~', '__')}/{key}.json"

    def _read_cache(self, path: str) -> dict | None:
        raw = self.files.get_file(path)
        if raw is None:
            return None
        data = json.loads(raw)
        fetched = datetime.fromisoformat(data["meta"]["fetched_at"])
        if (datetime.now(timezone.utc) - fetched).total_seconds() > self.freshness_s:
            return None
        return data

    def _write_cache(self, path: str, actor: str, run_input: dict, items: list, run: dict, cost: float) -> None:
        meta = {"actor": actor, "input": run_input, "fetched_at": datetime.now(timezone.utc).isoformat(),
                "apify_run_id": run["id"], "status": run["status"], "cost_usd": cost}
        self.files.put_file(path, json.dumps({"meta": meta, "items": items}, ensure_ascii=False).encode())


def _error_message(resp: httpx.Response) -> str:
    try:
        err = resp.json().get("error") or {}
        return f"{err.get('type', '')}: {err.get('message', '')}".strip(": ")
    except ValueError:
        return resp.text[:200]


def _split_errors(items: list[dict]) -> tuple[list[dict], list[str]]:
    good, errors = [], []
    for it in items:
        if "error" in it and len(it) <= 6:
            errors.append(f"{it.get('inputUrl') or it.get('url')}: {it.get('errorDescription') or it['error']}")
        else:
            good.append(it)
    return good, errors


# ---- input builders ---------------------------------------------------------

def ads_input(ref: str, limit: int) -> tuple[dict, str | None]:
    """Build Ad Library scraper input from a page URL, Ad Library URL or brand name.

    Returns (input, name_filter). name_filter is set for keyword searches, because those
    also return other advertisers that mention the word.
    """
    ref = ref.strip()
    if ref.startswith("http"):
        url, name_filter = ref, None
    else:
        url = ("https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=IN"
               f"&q={quote_plus(ref)}&search_type=keyword_unordered&media_type=all")
        name_filter = ref
    return {"startUrls": [{"url": url}], "resultsLimit": limit, "activeStatus": "active"}, name_filter


def page_ads_url(page_id: str) -> str:
    return ("https://www.facebook.com/ads/library/?active_status=active&ad_type=all&country=IN"
            f"&view_all_page_id={page_id}&search_type=page&media_type=all")


def posts_input(handle: str, limit: int) -> dict:
    return {"directUrls": [f"https://www.instagram.com/{handle}/"], "resultsType": "posts", "resultsLimit": limit}
