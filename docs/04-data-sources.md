# Data sources

| Need | Source | Notes |
|---|---|---|
| Instagram competitor data | **Instagram Graph API — Business Discovery** (official, free) | Gets followers, media and likes/comments of other Business/Creator accounts. You must know the username. Called from our own IG professional account. Rate-limited. |
| Instagram/FB/TikTok/LinkedIn gaps | **Apify** actors (Instagram Profile / Hashtag / Reel scrapers) | Cheap (~$0.3–3 per 1K results). Public data only, no login. Bright Data is an alternative at scale. |
| YouTube | **YouTube Data API v3** (official) | Channels, videos, views, comments, keyword search |
| Local competitor discovery | **Google Places API** | "bakeries in Kochi": businesses, ratings, reviews |
| Search rankings | **SerpApi** or **DataForSEO** | Who ranks for "best X in <city>" |
| Competitor websites | **Firecrawl** or **Jina Reader** | Products, prices, about pages |
| Trends | **Google Trends API** (alpha, apply for access); meanwhile SerpApi/DataForSEO Trends | The official API was still tester-only as of Oct 2026 |
| What's selling | Amazon/Flipkart bestseller scrapers (Apify) | Category bestsellers |
| Ads | **Apify Facebook Ad Library scraper** (approved 2026-12-16) | Competitors' active ads: text, media, start date. The official Meta Ad Library API only covers political/issue ads outside the EU, so it can't be used for Indian product ads. |
| Customer voice | Google Reviews (Places/Apify), YouTube comments, Reddit API | Pain points and wishes |

## Rules
- Use official APIs where they exist. Scrape only **public business data**.
- Every scraping run has a **spend cap**.
- Cache raw data. Never re-scrape what we already have within the freshness window.
- Ask before adding a paid service or changing this strategy.
