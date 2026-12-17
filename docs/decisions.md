# Decisions log

One line per decision, newest at the top. Say **what** was decided and **why**.

| Date | Decision | Why |
|---|---|---|
| 2026-12-17 | Finding a competitor's ads: Facebook link → `facebook.com/<Instagram handle>` → name search with page-name match | A name search returns other advertisers that mention the word (e.g. "Plum" → Purplle); page links were reliable in testing |
| 2026-12-17 | At most 4 Apify runs at once | Apify's free plan allows 5 concurrent runs; 6 at once failed with HTTP 402 |
| 2026-12-17 | The report is one self-contained HTML page, shown in the app and downloaded as the same file | The agency can send exactly what it saw to its client; one renderer to maintain |
| 2026-12-16 | LLM calls go through OpenRouter (Claude models), default `anthropic/claude-sonnet-5.5` | Mathe already has an OpenRouter key; keeps the provider swappable |
| 2026-12-16 | First buyer is a Meta-ads marketing agency (pitch week of 2026-12-21); its clients are malls, online sellers and physical stores. Direct-to-brand customer moves to "later" | A real buyer with a date beats broad research; agencies need weekly ad ideas and competitor research for many clients |
| 2026-12-16 | Competitor **ad** tracking becomes the core feature (was a Module 5 extra) | It's what a Meta-ads agency works on every week |
| 2026-12-16 | Use Apify to scrape the public Meta Ad Library (approved) | Meta's official Ad Library API only returns political/issue ads outside the EU, so it can't show Indian product ads |
| 2026-12-16 | Demo stack: Streamlit UI, SQLite + cached raw JSON files; competitors entered by hand | Fastest path to a working demo in one week; Postgres and auto-discovery come later |
| 2026-12-16 | Target customer: founder-run Indian brands selling a physical product online via Instagram/Facebook (DMs, WhatsApp or own store), with some sales but not scaled, anywhere in India; resellers/dropshippers out (full definition in [01-vision.md](01-vision.md)) | A narrow customer is needed before research and the MVP spec; online sellers fit an Instagram-first product better than walk-in local shops |
| 2026-12-16 | Project docs split into `docs/`; CLAUDE.md is now a short index | Easier to read and update one topic at a time |
| 2026-12-17 | Cloud demo stores everything in **Neon Postgres** (approved; free tier): rows, preview images and raw cache in one database (`files` table), selected by `DATABASE_URL`; laptop and tests keep SQLite. An empty database is filled once from `seed/mb.sqlite` | Streamlit Cloud wipes its disk on restart, so new clients and runs must live outside it; one service instead of a database plus file storage. Previews shrunk to ≤640 px to fit the free tier |
