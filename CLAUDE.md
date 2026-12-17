# CLAUDE.md — AI Brand & Market Intelligence Platform

> Working name: TBD. Builder: Mathe (AI/ML engineer — RAG, LangGraph, FastAPI, AWS/GCP).

**What it is:** an AI marketing strategist for small Indian brands that sell a physical product online through Instagram/Facebook (DMs, WhatsApp or their own store), founder-run, with some sales but not yet scaled (full definition: [docs/01-vision.md](docs/01-vision.md)). It researches the market and competitors, finds gaps, plans organic content and tracks everything weekly with "what to do next" actions. "AI-powered, human-guided."

## Where things are
Read the doc for the topic you're working on before writing code.

| Topic | File |
|---|---|
| Vision, problem, competitors, our angle | [docs/01-vision.md](docs/01-vision.md) |
| Features (5 modules) and product shape | [docs/02-features.md](docs/02-features.md) |
| Pricing, human strategist, validation | [docs/03-business.md](docs/03-business.md) |
| Data sources and scraping rules | [docs/04-data-sources.md](docs/04-data-sources.md) |
| Reel outlier research method | [docs/05-outlier-method.md](docs/05-outlier-method.md) |
| Tech stack and coding conventions | [docs/06-tech.md](docs/06-tech.md) |
| MVP scope and progress checklist | [docs/07-mvp-plan.md](docs/07-mvp-plan.md) |
| Target customer research (size, pain, competitors, categories) | [docs/08-customer-research.md](docs/08-customer-research.md) |
| Undecided questions | [docs/open-questions.md](docs/open-questions.md) |
| Decisions made (with why) | [docs/decisions.md](docs/decisions.md) |
| Outside tools we studied (copies, with our notes in `docs/`) | [reference/README.md](reference/README.md) |

## Rules (always apply)
- Build the pipeline as small, testable LangGraph nodes, one per step.
- All external API calls go through a `sources/` adapter layer (one module per provider) with retries, caching and cost logging.
- Use official APIs where they exist. Scrape only public business data. Every scraping run has a spend cap. Cache raw data and don't re-scrape inside the freshness window.
- Store raw scraped data separately from derived insights.
- Every LLM output that gives advice must reference the data it's based on (no generic advice).
- Keep secrets in `.env`; never commit them.
- **Ask before** adding paid services or changing the data-source strategy.

## Keeping docs current
- Feature done → tick it in `docs/07-mvp-plan.md`.
- Something decided → add a line to `docs/decisions.md` and remove it from `docs/open-questions.md`.
- Keep each doc short and on one topic. Don't create new docs unless a topic clearly doesn't fit an existing one.
