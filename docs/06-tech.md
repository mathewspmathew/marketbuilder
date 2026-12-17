# Tech stack & coding conventions

## Stack
| Layer | Choice |
|---|---|
| Backend | Python, FastAPI |
| Agents / orchestration | LangGraph (pipeline: discover → collect → score → analyse → report) |
| LLM | Claude via **OpenRouter** (default `anthropic/claude-sonnet-5.5`); keep the provider swappable |
| DB | Postgres (+ pgvector) **or** ChromaDB for client-specific RAG |
| Jobs | Celery / Cloud Scheduler for weekly tracking runs |
| Frontend | Next.js (or Streamlit for the very first prototype) |
| Messaging (v2) | WhatsApp Cloud API |
| Cloud | GCP or AWS |

Undecided choices (the "or"s above) are tracked in [open-questions.md](open-questions.md).

## Conventions
- Build the pipeline as small, testable LangGraph nodes, one per step.
- All external API calls go through a `sources/` adapter layer (one module per provider) with retries, caching and cost logging.
- Store raw scraped data separately from derived insights.
- Every LLM output that gives advice must reference the data it's based on (no generic advice).
- Keep secrets in `.env`; never commit them.

## Agency demo architecture (draft, 2026-12-16)
Goal: a working tool for the pitch in the week of 2026-12-21. Checklist: [07-mvp-plan.md](07-mvp-plan.md).

```
 Streamlit UI ──(start run)──► Pipeline (LangGraph, runs in a background thread)
      │                              │
      │ reads                        │ calls
      ▼                              ▼
 Store: SQLite + raw JSON files ◄── sources/  (apify.py, openrouter.py)
                                     each call: retries, cache, cost log, spend cap
```

### Pipeline nodes (one per step)
| # | Node | Does | Paid? |
|---|---|---|---|
| 1 | `load_client` | Reads the client and its 3–5 competitors | – |
| 2 | `collect_ads` | Active Meta ads per competitor (and the client), up to 30 each | Apify ~$0.006/ad |
| 3 | `collect_posts` | Last 30 Instagram posts/Reels per account, with comments | Apify ~$0.003/post |
| 4 | `normalize` | Raw JSON → `ads` and `posts` tables; downloads thumbnails (Meta media links expire) | – |
| 5 | `score` | Ads: days running, number of copies. Posts: outlier score | – |
| 6 | `pick_winners` | Top ~10 ads and ~6 posts | – |
| 7 | `analyze_winners` | For each winner: hook, angle, offer, format, CTA, why it works | LLM |
| 8 | `patterns_and_gaps` | Across competitors: common offers, angles, formats; what the client isn't doing; customer voice from comments | LLM |
| 9 | `write_ideas` | 5 ad ideas: 3 hooks, script beats, offer, format, CTA, **source ads/posts** | LLM |
| 10 | `diff` | New, stopped and still-running ads since the last run | – |
| 11 | `save_report` | Stores the report; export to HTML | – |

### Scoring rules
- **Ad winner signals:** days running (now − start date) and `collationCount` (copies of the same ad). "Proven" = running ≥ 30 days **or** ≥ 3 copies. Score = days × (1 + log2(copies)).
- **Post outliers:** views ÷ the account's median views, excluding pinned posts and posts < 7 days old. Image posts use likes instead of views.

### Grounding rule
Every LLM item carries `source_ids` (ad archive IDs / post shortcodes). The pipeline checks they exist in this run's data and flags or drops items that cite nothing.

### Data
- **Raw** (never edited): `data/raw/<provider>/<actor>/<hash>.json`, plus an index table.
- **Derived** (SQLite): `clients`, `competitors`, `runs`, `ads`, `posts`, `analyses` (LLM JSON per node), `cost_log`.

### Inputs for a competitor
A Facebook page URL, a Meta Ad Library URL **or** a brand name (keyword search, country India, filtered by page name). Our test showed page URLs sometimes return nothing, so all three are allowed. Instagram handle is optional.

### Cost and caching
- About $1–2 in Apify and ~$0.15 in LLM per report. Default cap **$3 per run**; each Apify call also passes `maxTotalChargeUsd`.
- Same Apify input inside 6 days → served from cache (re-running a report is free; the weekly run gets fresh data).

### Folders
```
mb/
  config.py
  sources/   apify.py · openrouter.py · budget.py
  store.py   (SQLite + raw files)
  pipeline/  nodes.py · graph.py · prompts.py · scoring.py · normalize.py
  report/    render.py (HTML export)
  ui/        app.py (Streamlit)
tests/       scoring, normalize, grounding check, sources (mocked HTTP)
```

### How to run
`uv sync`, then `uv run streamlit run mb/ui/app.py`. Tests: `uv run pytest`.

### Known risks
- Local malls and stores may run few or no ads → the report falls back to organic posts and says so.
- Scraper failures for some pages → keep going, list them as warnings in the report.
- Meta media links expire → thumbnails are downloaded at collection time.
- Apify free plan: $5/month and 5 concurrent runs.
