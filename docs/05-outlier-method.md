# Core method — Reel/Content Outlier Research

Adapted from the hadibuilds.com/research guide (Claude + Apify). It powers Module 3 (content strategy) and weekly tracking.

## Steps
1. **Pick accounts:** ~5 accounts in the niche and language, similar size or slightly larger (found via related profiles or a hashtag).
2. **Pull reels cheaply:** 30 reels per account (~150), **no transcripts**, spend cap ~$0.50.
3. **Score outliers:**
   - `typical_views` = median views per account, **excluding pinned reels and reels < 7 days old**
   - `outlier_score` = reel views ÷ that account's `typical_views`
4. **Read the winners:** re-scrape **only the top 10 by score, with transcripts** (cap ~$1).
5. **Extract formats:** for each winner, record the hook, format, 4–6 beat structure, length and why it was shareable.
6. **Adapt:** 2–3 named fill-in-the-blank format templates → 3 scripts (30–45s) for the client, with 3 hook options each, in the client's language.

## Output table
`account | link | views | typical views | score | date | caption opener`

## Key numbers
- Cost: **under $1 per full run**.
- Copy **structure, never wording**. Run an originality check against competitor transcripts.

## Known limits
- No private accounts, no share counts, no visual analysis (numbers, captions and transcripts only).
- The "why it worked" judgment is our value-add (AI plus the human strategist).
