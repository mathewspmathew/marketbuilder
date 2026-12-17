"""OpenRouter adapter (OpenAI-compatible chat API): retries, response cache, cost logging, JSON output."""
from __future__ import annotations

import hashlib
import json
import re

import httpx
from tenacity import retry, retry_if_exception, stop_after_attempt, wait_exponential

from mb.sources.apify import Files
from mb.sources.budget import Budget

URL = "https://openrouter.ai/api/v1/chat/completions"


class LLMError(RuntimeError):
    pass


def _retryable(e: BaseException) -> bool:
    if isinstance(e, httpx.HTTPStatusError):
        return e.response.status_code in (408, 429) or e.response.status_code >= 500
    return isinstance(e, httpx.TransportError)


class OpenRouter:
    def __init__(self, api_key: str, model: str, files: Files, client: httpx.Client | None = None):
        if not api_key:
            raise ValueError("OPENROUTER_API_KEY is missing from .env")
        self.model = model
        self.files = files
        self.http = client or httpx.Client(timeout=300, headers={
            "Authorization": f"Bearer {api_key}",
            "X-Title": "marketbuilder",
        })

    def json(self, system: str, user: str, budget: Budget, op: str, max_tokens: int = 8000,
             est_cost_usd: float = 0.15) -> dict:
        """Ask for a JSON object. Cached by (model, prompts). Retries once if the JSON doesn't parse."""
        key = hashlib.sha256(json.dumps([self.model, system, user, max_tokens]).encode()).hexdigest()[:24]
        path = f"raw/openrouter/{key}.json"
        if (cached := self.files.get_file(path)) is not None:
            return json.loads(cached)["parsed"]

        messages = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        for attempt in range(2):
            reserved = budget.require(est_cost_usd)
            try:
                body = self._call(messages, max_tokens)
            except Exception:
                budget.add("openrouter", op, 0.0, reserved=reserved, failed=True)
                raise
            usage = body.get("usage") or {}
            budget.add("openrouter", op, float(usage.get("cost") or 0.0), reserved=reserved, model=body.get("model"),
                       prompt_tokens=usage.get("prompt_tokens"), completion_tokens=usage.get("completion_tokens"))
            text = body["choices"][0]["message"]["content"] or ""
            try:
                parsed = parse_json(text)
                break
            except ValueError:
                if attempt == 1:
                    raise LLMError(f"{op}: model did not return valid JSON")
                messages += [{"role": "assistant", "content": text},
                             {"role": "user", "content": "That was not valid JSON. Reply with only the JSON object."}]

        self.files.put_file(path, json.dumps({"op": op, "model": self.model, "raw": text, "parsed": parsed},
                                             ensure_ascii=False).encode())
        return parsed

    @retry(retry=retry_if_exception(_retryable), stop=stop_after_attempt(4),
           wait=wait_exponential(multiplier=2, max=40), reraise=True)
    def _call(self, messages: list[dict], max_tokens: int) -> dict:
        r = self.http.post(URL, json={
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
            "temperature": 0.4,
            "usage": {"include": True},
        })
        r.raise_for_status()
        body = r.json()
        if "error" in body:
            raise LLMError(str(body["error"]))
        return body


def parse_json(text: str) -> dict:
    """Pull the first JSON object out of a model reply (handles ```json fences and stray prose)."""
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    candidate = m.group(1) if m else text[text.find("{"): text.rfind("}") + 1]
    try:
        obj = json.loads(candidate)
    except json.JSONDecodeError as e:
        raise ValueError(str(e)) from e
    if not isinstance(obj, dict):
        raise ValueError("not a JSON object")
    return obj
