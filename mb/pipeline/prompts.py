"""Prompts for the three LLM steps, plus helpers that turn rows into compact text the model can cite."""
from __future__ import annotations

import json
from urllib.parse import urlparse

SYSTEM = """You are a senior performance-marketing strategist at an Indian agency that runs Meta (Facebook/Instagram) ads.
You study competitors' real ads and posts and turn them into concrete, testable ideas for a client.

Rules:
- Use ONLY the data given. Every claim must point to the IDs of the ads/posts it comes from (fields named source_ids / based_on / evidence).
- You see ad text, numbers and captions, not the images or videos. Don't describe visuals you can't see; say "visual not visible" where it matters.
- Be specific: name the offer, the price, the words used, the format. No generic advice like "post consistently" or "use storytelling".
- Prices in ₹. Write in plain English for Indian audiences.
- Reply with one JSON object only, matching the schema given. No prose outside the JSON."""


def client_block(client: dict, competitors: list[dict]) -> str:
    kinds = {"mall": "shopping mall", "online": "online product seller", "store": "physical store"}
    lines = [
        f"Client: {client['name']} — {kinds.get(client['kind'], client['kind'])}",
        f"City: {client.get('city') or 'n/a'} | Category: {client.get('category') or 'n/a'}",
        f"Competitors: {', '.join(c['name'] for c in competitors)}",
    ]
    if client.get("notes"):
        lines.append(f"Agency notes: {client['notes']}")
    return "\n".join(lines)


def _domain(url: str | None) -> str:
    return urlparse(url).netloc.replace("www.", "") if url else ""


def _cut(s: str | None, n: int) -> str:
    s = (s or "").replace("\n", " ").strip()
    return s if len(s) <= n else s[: n - 1] + "…"


def ad_line(a: dict, text_len: int = 400) -> str:
    return (f"[ad:{a['ad_id']}] {a['account']} | running {a['days_running']}d | copies {a['copies']} | "
            f"{a['format'] or '?'} | CTA {a['cta'] or '-'} → {_domain(a['link_url']) or '-'}\n"
            f"  title: {_cut(a['title'], 120)}\n  text: {_cut(a['body'], text_len)}")


def post_line(p: dict, text_len: int = 300) -> str:
    val = p.get(p["metric"]) if p.get("metric") else None
    score = f"{p['outlier_score']}x typical {p['metric']}" if p.get("outlier_score") else "no score"
    dur = f" | {int(p['duration_s'])}s" if p.get("duration_s") else ""
    return (f"[post:{p['post_id']}] {p['account']} | {p['kind']}{dur} | {p['metric']}={val} | {score}\n"
            f"  caption: {_cut(p['caption'], text_len)}")


def winners_prompt(client_txt: str, ads: list[dict], posts: list[dict]) -> str:
    return f"""{client_txt}

These are competitors' strongest ads (long-running or copied into many versions, which means they keep paying for them)
and their organic posts that beat their usual performance.

WINNING ADS
{chr(10).join(ad_line(a) for a in ads) or '(none found)'}

OUTLIER POSTS
{chr(10).join(post_line(p) for p in posts) or '(none found)'}

For EACH item above, break down why it works. Schema:
{{"winners": [{{
  "source_id": "ad:<id> or post:<id> exactly as shown",
  "account": "...",
  "hook": "the opening line / first thing the viewer reads, quoted or paraphrased",
  "angle": "the reason-to-buy it sells (e.g. price drop, festive gifting, problem→solution, social proof)",
  "offer": "the concrete offer, or 'none'",
  "format": "e.g. video, carousel, single image, reel + duration",
  "cta": "...",
  "why_it_works": "1–2 sentences, tied to the numbers (days running, copies, outlier score)"
}}]}}"""


def patterns_prompt(client_txt: str, snapshot: list[dict], winners: list[dict], client_ads: list[dict],
                    client_posts: list[dict], other_ads: list[dict], comments: list[dict]) -> str:
    comment_lines = [f"[post:{c['post_id']}] {c['account']}: {_cut(c['text'], 200)}" for c in comments]
    return f"""{client_txt}

COMPETITOR SNAPSHOT (counted from the data)
{json.dumps(snapshot, ensure_ascii=False)}

WINNER BREAKDOWNS (from the previous step)
{json.dumps(winners, ensure_ascii=False)}

OTHER ACTIVE COMPETITOR ADS
{chr(10).join(ad_line(a, 200) for a in other_ads) or '(none)'}

THE CLIENT'S OWN ACTIVE ADS
{chr(10).join(ad_line(a, 200) for a in client_ads) or '(none found — the client may not be running ads right now)'}

THE CLIENT'S RECENT POSTS
{chr(10).join(post_line(p, 150) for p in client_posts) or '(none collected)'}

CUSTOMER COMMENTS ON COMPETITOR AND CLIENT POSTS
{chr(10).join(comment_lines) or '(none)'}

Find what works in this market and what the client is missing. Schema:
{{
  "summary": "3–4 sentences an agency account manager can read to the client",
  "competitors": [{{"account": "...", "main_angles": ["..."], "main_offers": ["..."], "main_formats": ["..."]}}],
  "patterns": [{{"pattern": "something several competitors do", "evidence": ["ad:<id>", "post:<id>"]}}],
  "offers_seen": [{{"offer": "...", "account": "...", "evidence": ["ad:<id>"]}}],
  "gaps": [{{"gap": "what the client isn't doing or nobody owns yet", "why_it_matters": "...", "evidence": ["..."]}}],
  "customer_voice": [{{"theme": "complaint / question / wish", "quote": "short quote", "evidence": ["post:<id>"]}}]
}}
3–6 patterns, 3–5 gaps, up to 5 customer_voice themes (empty list if no useful comments)."""


def ideas_prompt(client_txt: str, winners: list[dict], patterns: dict, n: int = 5) -> str:
    return f"""{client_txt}

WINNER BREAKDOWNS
{json.dumps(winners, ensure_ascii=False)}

PATTERNS AND GAPS
{json.dumps(patterns, ensure_ascii=False)}

Write {n} new Meta ad ideas for the client that the agency can brief to a designer or shoot this week.
Borrow the STRUCTURE of what's working (angle, offer type, format, hook pattern), never copy competitors' wording.
Mix formats (at least one video/reel and one static or carousel). At least one idea should attack a gap.
Schema:
{{"ideas": [{{
  "title": "short name for the idea",
  "angle": "...",
  "format": "e.g. 20s reel, 3-card carousel, single image",
  "hooks": ["3 alternative opening lines"],
  "script": ["4–6 beats or frames, in order; for statics describe the layout and text"],
  "offer": "suggested offer, or 'none'",
  "cta": "button / closing line",
  "audience": "who to target",
  "based_on": ["ad:<id>", "post:<id>"],
  "why": "why this should work for THIS client, citing the evidence"
}}]}}"""
