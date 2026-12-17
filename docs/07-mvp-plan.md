# MVP plan & progress

Tick items off as they're done. Add a date when you tick one.

## Agency pitch demo — build by 2026-12-21 (pitch that week)
A working tool, half-built is fine. For each of the agency's clients it shows what competitors advertise, which ads are winning and 5 new ad ideas.
- [x] D1. Client form: name, type (mall / online seller / physical store), city, category, Facebook page, Instagram handle, **3–5 competitors entered by hand**
- [x] D2. `sources/apify.py` adapter: caching, cost log, spend cap per run
- [x] D3. Competitor ads: active Meta ads per competitor page (Apify Ad Library scraper)
- [x] D4. Competitor organic: recent Instagram posts and Reels (Apify), outlier score ([05-outlier-method.md](05-outlier-method.md))
- [x] D5. Scoring: days each ad has been running, number of copies of the same ad (signs of a winner)
- [x] D6. Analysis (Claude): hook, angle, offer, format and CTA for each winning ad; patterns and gaps across competitors
- [x] D7. Report page (Streamlit) + download: competitor ad overview, winning ads with links, offers seen, **5 ad ideas with scripts, each citing the ad or Reel it came from**
- [ ] D8. Weekly re-run showing what changed: new ads, stopped ads, new offers *(built; not yet tested on a second real run. "New offers" not built)*
- [ ] D9. Run it on 3 sample clients (one mall, one online seller, one physical store) for the pitch

D1–D7 done 2026-12-17. First live test (Plum vs Mamaearth, Minimalist): 4 min, $0.89 ($0.68 Apify, $0.20 Claude).

Not in the demo: automatic competitor discovery, chat, logins, payments, Google Places.

## Step 0 — Validate (no code)
- [ ] Run the research method by hand for 2–3 brands that fit the target customer (Claude + Apify)
- [ ] Interview 10–15 founders about willingness to pay

## MVP — in scope
- [ ] 1. Onboarding form (brand, category, city, goals, budget, language)
- [ ] 2. Competitor discovery (Google Places + SerpApi + Instagram hashtag/related profiles)
- [ ] 3. Competitor profile collection (Business Discovery + Apify + YouTube API)
- [ ] 4. Outlier reel research pipeline ([05-outlier-method.md](05-outlier-method.md))
- [ ] 5. LLM-generated **Research Report**: audit, competitors, customer voice, positioning, content plan + scripts
- [ ] 6. Chat assistant grounded in the client's report data
- [ ] 7. Weekly re-run, plus a "what to do next" summary

## Out of scope (later)
WhatsApp, voice, influencer finder, payments polish. (Ad tracking and multi-client moved into the agency demo.)
