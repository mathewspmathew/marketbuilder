# Market Builder (working name)

An AI marketing strategist for small brands in South India. A brand enters its name, category, city, goals and budget, and gets:

1. **Market research:** its own presence, competitors and customer complaints
2. **Opportunities:** trends, gaps and unique angles
3. **A content plan:** pillars, calendar and scripts (English/Malayalam)
4. **Weekly tracking:** competitor alerts plus 3–5 "what to do next" actions

## Read in this order
1. [Vision](docs/01-vision.md): why this exists
2. [Features](docs/02-features.md): what it does
3. [Business](docs/03-business.md): pricing and validation
4. [Data sources](docs/04-data-sources.md): where the data comes from
5. [Outlier method](docs/05-outlier-method.md): the core content research method
6. [Tech](docs/06-tech.md): stack and conventions
7. [MVP plan](docs/07-mvp-plan.md): what to build first, and progress

Also: [open questions](docs/open-questions.md) · [decisions](docs/decisions.md)

## Run the agency demo
1. Put `APIFY_TOKEN` and `OPENROUTER_API_KEY` in `.env` (see `.env.example`).
2. `uv sync`
3. `uv run streamlit run mb/ui/app.py` and open http://localhost:8501
4. Add a client and 3–5 competitors, then **Run & history → Run report** (3–6 minutes, about $1–2).

**Cloud database:** set `DATABASE_URL` to a Neon Postgres connection string (in `.env`, or in Streamlit Cloud's secrets) and the app stores clients, reports, preview images and the raw cache there instead of `data/mb.sqlite`. An empty database is filled once from `seed/mb.sqlite`. To refresh the seed from your local data: `sqlite3 data/mb.sqlite "VACUUM INTO 'seed/mb.sqlite.new'" && mv seed/mb.sqlite.new seed/mb.sqlite`. To copy a SQLite store into the database by hand: `uv run python -m mb.importer seed/mb.sqlite`.

Tests: `uv run pytest` (add `TEST_DATABASE_URL=postgresql://...` to also run the store tests on Postgres)
