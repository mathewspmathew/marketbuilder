# YouTube Agent Skill — review and what we borrow

Notes on an outside tool, written so we can decide what to reuse. Nothing here is decided yet. Each
borrowed idea goes into the main docs only when we build the matching module.

- **Page:** https://hadibuilds.com/resources/youtube-agent-skill (Hadi Azeez's review, updated 13 Oct 2026)
- **Repo:** https://github.com/Jakeschincariol/youtube-agent-skill (Jake Schincariol, v1.0.0, MIT)
- **Reviewed:** 2026-12-16. Every file in the repo was read: the README, 11 `SKILL.md` files, 6 Python scripts, `hooks.json` and the voice template.

## Verdict

**We won't add it to the product. We'll borrow ideas from it.**

- It helps **one creator run their own YouTube channel**. Our users are small brands, and most of their content goes on Instagram Reels.
- It's a set of chat commands that work on pasted data. It can't be plugged into our LangGraph pipeline or our `sources/` adapter layer.
- It adds **no new data source**. It suggests `yt-dlp` to collect data. We use the official YouTube Data API v3 ([04-data-sources.md](04-data-sources.md)).
- The useful parts are its **rules and checklists**: hook formulas, caption checks, a brand voice profile, comment sorting and output formats. We can rewrite these as prompts inside our own nodes.

## How it works

- Each skill is a `SKILL.md` prompt. Six skills also come with a small Python script that uses only the standard library. The scripts make **no network calls**, need no API key and have no dependencies.
- Three rules repeat in every skill. All three are worth copying:
  1. Read the user's **voice file** first. If there isn't one, write it from 3 of the user's own videos.
  2. **Never invent a number, result or source.** If a figure is missing, ask for it or write the line without it. This matches our rule that advice must reference data.
  3. **Gate:** nothing is published automatically. Every output ends with a block to copy and the question *"ship it, or change it?"* This matches our "AI-powered, human-guided" idea.

## The 11 skills: how useful each is to us

| Skill | What it does | Useful to us? | Where it fits |
|---|---|---|---|
| `/yt-viral` | Ranks videos by views ÷ the channel's median views, and tags each title with a hook formula | **High** (confirms our method and adds small fixes) | [05-outlier-method.md](05-outlier-method.md) |
| `/yt-script` | 5 hooks from 21 formulas, scored; keeps the best 2; writes the script beat by beat | **High** | Module 3 (hooks, scripts) |
| `/yt-comment` | Sorts comments into 4 piles with counts, drafts replies and picks one to pin | **High** | Module 1 (customer voice) |
| `/yt-package` | Checks a title and thumbnail as one pair | **Medium** (rules transfer to Reel captions and cover text) | Module 3 |
| `/yt-plan` | A week sized to the hours you have: 1 main video, 1 cheap video, 3 Shorts | **Medium** | Module 3 calendar, Module 4 actions |
| `/yt-audit` | Reviews a channel and ends with **one** fix | **Medium** (good output format) | Module 1 report, Module 4 weekly report |
| `/yt-shorts` | Finds clips that work on their own inside a long video | **Medium** | Module 3 (turning long videos into Reels) |
| `/yt-seo` | Description, a few tags and 3 searches the video should win | **Low–Medium** | Module 3 (keywords) |
| `/yt-retention` | Reads a YouTube Studio retention export | **Later** (needs the client's own analytics) | v2, once clients connect their accounts |
| `/yt-edit` | Turns a transcript into a list of cuts | **None** (video editing is not our job) | — |
| `/yt-chapters` | Writes chapters from a transcript | **None** | — |

## What we borrow, in detail

### 1. Outlier method (compared with ours)

`swipe.py` uses the same core idea as [05-outlier-method.md](05-outlier-method.md): each video's views ÷ its own channel's **median** views.

| | Their version | Our version |
|---|---|---|
| Baseline | Median of all collected videos | Median, **leaving out pinned posts and posts under 7 days old** (ours is better) |
| Minimum sample | **Skips a channel with fewer than 4 videos** and says so | Not stated (**borrow this**) |
| Cut-off | Default 1.5×; the docs suggest 2.0× | No cut-off; top 10 by score |
| Extra step | Tags each outlier's title with one of the 21 hook formulas, then **counts the formulas across all outliers** | Not done (**borrow this**) |
| Data collection | `yt-dlp` or pasted lists | Official APIs and Apify with spend caps (keep ours) |

Their warning, which we should repeat in reports: *the formula tag describes the title's words, not why the video got its views.*

### 2. Hook formula library (21)

A YouTube hook is the first 15 seconds. It has 3 jobs: **confirm what the title promised, raise a question the viewer can't answer yet, and prove the payoff exists.** A hook that only does the third job is a summary, and viewers leave.

Their 5 rules:
1. Confirm the title in the first sentence.
2. Make one promise, not two.
3. Be specific, not big ("400 to 200,000 in seven months" beats "massive growth").
4. If you promised something, show it within 20 seconds.
5. Never open with who you are or ask people to subscribe.

| # | Formula | Shape | Fails when |
|---|---|---|---|
| 1 | The Statistic | A number the viewer didn't know, stated plainly, then what it means | The number is vague or can't be checked |
| 2 | Someone Else's Result | A named person's result, then how they got it | The number is invented or the person isn't named |
| 3 | The Mistake | The mistake the viewer is probably making right now | The mistake isn't common, or can't be checked in a second |
| 4 | Contrarian Flip | State the usual advice, then reject it | No evidence follows within 15 seconds |
| 5 | The Reveal | Promise to show something specific, then show it | The reveal comes too late |
| 6 | The Superlative | The best, worst or fastest of a category | You don't name what it beat |
| 7 | The Clock | The payoff arrives within a stated time | The time stated isn't true |
| 8 | I Tried It | A first-person experiment with a real cost | There's no real time, money or risk |
| 9 | The Question | The exact question the viewer would search for | It's your question, not the viewer's |
| 10 | Before and After | Two states with one cut between them | There's nothing to show visually |
| 11 | The Teardown | Take a real thing apart in public | It's only one example (an anecdote) |
| 12 | The Stack | Two named tools combined for one result | The result doesn't actually need both tools |
| 13 | The Warning | A cost the viewer is about to pay | The cost is small (then it's a lie) |
| 14 | The List | A counted list, with the count in the first line | The count is off, or the items overlap |
| 15 | The Receipt | Show the proof first, explain second | The proof is described, not shown |
| 16 | The Insider | Information from inside a system | You claim access you don't have |
| 17 | The Impossible Claim | Something that sounds untrue, then proof | The proof doesn't start within 20 seconds |
| 18 | The Comparison | Two named options, one winner | You don't name the loser |
| 19 | The Origin | Where a result really came from | It's used more than once on the same channel |
| 20 | The Deadline | Something changes on a date | The date isn't real or can't be checked |
| 21 | The Direct Address | Name the exact viewer in the first 6 words | The audience is too broad ("if you make videos") |

**Adapting it for us:** the examples are written for YouTubers. Rewrite them for local brands (bakery, salon, clothing, cafe). Formulas 2, 3, 9, 10, 15 and 21 suit small brands best. Formulas 12 and 16 rarely fit.

### 3. Hook scoring (use the idea, not the code)

`hookscore.py` gives each hook **5 scores from 0 to 100**:
- **Specificity:** numbers, names and dates
- **Address:** "you", especially in the first 6 words
- **Stakes:** what it costs the viewer
- **Curiosity:** an open question
- **Brevity:** 9–24 words is best, which is under 10 seconds when spoken at about 150 words per minute

**Final score = 0.6 × the average of the 5 + 0.4 × the lowest one.** This "weakest link" weighting is worth copying: one dead property sinks the hook, and a plain average would hide it. The score maps to a label: STRONG (72 or more), WORKABLE (55–71) or WEAK (under 55). Each result also names the weakest property and a one-line fix for it.

**Don't reuse the code.** It's simple regex. The author's own test on 74 hooks shows it can spot bad hooks, but **it can barely tell a creator's hits from their misses.** Our version: an LLM scores the same 5 properties, explains each score, and ties hook choices to that client's outlier data.

### 4. Caption and cover-text checks (from `title.py`)

Their YouTube rules:
- Titles get cut off at about **60 characters** on desktop and about **40** on the mobile feed.
- **The thumbnail must not repeat the title.** Use different words for the same promise.
- **At most 3 words on the thumbnail.**
- **A number, name or date beats any adjective.** It flags vague words such as amazing, ultimate, secret and best.
- **At most 2 all-caps words.**
- **No filler in the first 3 words.**
- Write 10 titles, check them all, keep the best 2.

For us: apply the same checks to **Reel cover text and caption openers**. The cut-off length for Instagram captions still needs checking before we hard-code it.

### 5. Script structure (shortened for 30–45 second Reels)

Their long-video structure:

| Part | Time | What happens |
|---|---|---|
| Hook | 0–15s | |
| The turn | 0:15–0:45 | Say what the video will do in one sentence. No intro, no subscribe pitch. |
| Body | | One idea per beat, with `[ON SCREEN: ...]` on every beat |
| Payoff | | Deliver what was promised, and say you are delivering it |
| Close | | **One** ask |

Output: the 2 best hooks with scores, the script, a runtime estimate at 150 words per minute, and which formula the winning hook used and why. For Reels: hook 0–3s, turn 3–8s, 3–5 beats with on-screen notes, one call to action. This fits the 4–6 beat structure in 05.

### 6. Brand voice profile (from `templates/voice.md`)

Their sections:
- **Who I'm talking to** (one specific person)
- **How I actually talk** (transcripts of the best videos)
- **Words I never use**
- **Words I do use**
- **What I will not claim**
- **My format**

For us: build one **brand voice profile per client** during onboarding, from 3 of their best posts. Add:
- city
- price position

Every content node reads it. "What I will not claim" becomes a list of claims the brand can't back up, and the model must refuse to write them.

### 7. Comment sorting → Customer voice

Their 4 piles, counted before any reply is written:
1. **Questions** (repeated questions become next content topics)
2. **Corrections**
3. **Praise**
4. **Bait** (never reply)

Their reply rules:
- Under 30 words, with the answer in the first sentence.
- No emoji unless the brand uses them.
- Never promise anything the brand hasn't agreed to.
- Pin the question most people share.

For us, run this on competitors' comments and reviews from the API, and change the piles for brands:
- **Questions**
- **Complaints**
- **Buying intent** ("price?", "where to buy?", "do you deliver to X?")
- **Wishes**
- **Praise**
- **Noise**

The counts feed customer-voice insights, and each insight links to the comments behind it.

### 8. Weekly plan shape (from `/yt-plan`)

- **Ask about capacity first:** how many hours the brand has, and what is already half-made.
- **Per week:** 1 main piece, 1 cheap piece (built from something that already exists, such as a reply to last week's top comment), and 3 short clips cut from the main piece. That's 3 posting days, not 7.
- The best day comes from the account's own analytics, not a guess.
- **Output table:** day | format | working title | the one-sentence promise | what already exists. End with the hours it costs and **what to drop first if the week goes wrong.**

### 9. Report format (from `/yt-audit` and `/yt-retention`)

- **Lead with the single biggest fix and what to do this week**, not a list of 20.
- Name **3 things already working**, specific ones, so the client doesn't break them.
- Name **what NOT to do yet**, and why.
- Don't open with praise the data doesn't support.

This fits the Module 1 report summary. It's also a good template for the top of the Module 4 "What to do next" report, above the 3–5 actions.

### 10. Reels from a brand's long videos (from `/yt-shorts`)

Pick 20–55 second spans that:
- **open on a complete thought**,
- **contain a turn** (a claim, then something that complicates or proves it), and
- **end on a clear line**, not a trail-off.

For each clip:
- write a **new first line**,
- add **on-screen text for the first 2 seconds that differs from the spoken line**,
- add a **loop point** (the last line sets up the first), and
- note what gets cropped when going from 16:9 to vertical.

### 11. Search text and hashtags (from `/yt-seo`)

- The first 2 lines of a description are the only ones people read.
- **The query test:** write the 3 searches the post should win, then check that the title or caption opener contains their words.
- Tags and hashtags are a weak signal. Use them for spellings and names, not as a strategy.

For us: apply this to YouTube descriptions and Google Business posts. Keep hashtag advice modest.

### Later (v2)

**Retention reading** from `retention.py`:
- **Hook leak**, the share of viewers lost in the first 30 seconds: under 25% is healthy, 25–40% is leaking, and over 40% is severe.
- **Cliffs:** single sharp drops of more than 0.8 points, shown with what was being said at that moment.
- **Slide:** the steady loss through the middle, which is a pacing problem.
- The fix: the hook leak is always about the script, and a slide is fixed by cutting.

This needs the client's own YouTube Analytics or Instagram Insights, so it only makes sense once clients connect their accounts.

## What we skip

- `/yt-edit` and `/yt-chapters`: video editing is out of scope.
- Using `yt-dlp` to collect data: it breaks our official-API-first rule.
- Any auto-publishing: we only advise.

## Cautions

- **Weak evidence.** The hook score was tested on 74 hooks. The viral ranking example on the page is a single sample of 59 videos. Only 4 of the 6 tools were run by the reviewer. Don't call these formulas "proven".
- **The examples are YouTube-creator specific**, so all of them need rewriting for brands.
- **Licence:** MIT. If we copy any file (for example `hooks.json`) word for word, we must keep the copyright notice. Better to rewrite in our own words and credit the source.
- The README mentions **separate Instagram and LinkedIn packs** by the same author. The Instagram one is reviewed in [instagram-agent-skill.md](instagram-agent-skill.md) and fits us better. Its 26 Reel hook formulas replace the 21 YouTube ones listed here.

## Next steps (not yet decided)

- [ ] Add "at least 4 posts per account" and "count hook formulas across the outliers" to [05-outlier-method.md](05-outlier-method.md)
- [ ] Write our own hook library: the 21 shapes, rewritten for local brands
- [ ] Design an LLM hook scorer: 5 properties, weakest-link weighting, and reasons tied to the client's data
- [ ] Add a brand voice profile to onboarding (Module 1)
- [ ] Use the brand-specific comment piles for Customer voice
- [x] Review the same author's Instagram pack → [instagram-agent-skill.md](instagram-agent-skill.md)
