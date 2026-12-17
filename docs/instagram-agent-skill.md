# Instagram Agent Skill — review and what we borrow

This reviews the Instagram pack from the author of the YouTube pack ([youtube-agent-skill.md](youtube-agent-skill.md)). Nothing here is decided yet. Each borrowed idea goes into the main docs only when we build the matching module.

- **Repo:** https://github.com/Jakeschincariol/instagram-agent-skill (Jake Schincariol, MIT, v1.0)
- **Reviewed:** 2026-12-16. Every file was read: the README, 13 `SKILL.md` files, 5 Python scripts, `hooks.json` (26 formulas), `slop.json` (the word list) and `rubric.json` (the profile score).
- **The scripts are safe:** they use only the standard library and make no network or shell calls.
- **Context:** the author has published about 28 "11 Claude skills for X" repos in a few weeks. This one has more substance than most because it includes a real measurement section. Still, treat the claims as one person's craft notes, not research.

## Verdict

**We won't add it to the product. It is the most useful outside reference we have so far for Module 3, and parts of it also fit Modules 1 and 4.**

Why it beats the YouTube pack for us:
- Our clients' main channel is Instagram.
- It's written for Reels.
- It adds pieces we don't have yet: a **100-point profile score**, **audit metrics for an account's own posts**, **caption checks** and a **Reel beat sheet**.

Why we still don't plug it in:
- It's a set of chat commands that work on pasted data.
- It's written for one creator's personal brand, not a local business.

## How it works

- 13 `SKILL.md` prompts and 5 small Python scripts. The skills share files: a `voice.md` profile, a `swipe.md` of outliers, `log.md` (which hook formula each post used) and `plan.md`.
- **The client's own evidence beats default rules.** The swipe file from `/ig-viral` and the history in `log.md` take priority over the pack's general advice. That's the feedback loop our Module 4 needs.
- **Every post records its hook formula** when approved, so `/ig-audit` can later say which formulas worked for that account.
- **No made-up numbers:** if a figure is missing, the draft keeps the placeholder `{{your number}}` and flags it.
- **Nothing is posted automatically.** Every output ends with a copy-ready block and a "yes / change it" gate.

## The 13 skills: how useful each is to us

| Skill | What it does | Useful to us? | Where it fits |
|---|---|---|---|
| `/ig-audit` | Post-mortem on the account's own posts, judged by ratios rather than raw views | **High** | Module 4 (the brand's growth), Module 1 audit |
| `/ig-profile` | Scores a profile out of 100 on 12 weighted items, then fixes the biggest losses first | **High** | Module 1 (brand audit) |
| `/ig-viral` | Ranks competitor Reels as outliers, names each hook formula, compares the top and bottom thirds | **High** (improves our method) | [05-outlier-method.md](05-outlier-method.md) |
| `/ig-reel` | 3 scored hooks from 26 formulas, a spoken script, on-screen text and a timed beat sheet | **High** | Module 3 (scripts) |
| `/ig-caption` | Shows the ~125 characters visible before "more" and runs 9 checks | **High** | Module 3 (captions, hashtags) |
| `/ig-plan` | Weekly content mix, posting slots and a list of 10 accounts to engage with | **High** | Module 3 calendar, Module 4 actions |
| `/ig-reply` | Sorts comments on your own posts into 6 piles; a popular question becomes a Reel | **Medium–High** | Module 1 customer voice, Module 3 |
| `/ig-carousel` | Carousel structure and slide rules | **Medium** | Module 3 |
| `/ig-story` | Daily Stories sequence and what each sticker is for | **Medium** | Module 3 |
| `/ig-repurpose` | Turns one long asset into a week of posts | **Medium** | Module 3 |
| `/ig-human` | Strips stock AI wording and typography from drafts and scores them | **Medium** (the word list is useful) | Output guardrail on all generated text |
| `/ig-dm` | Keyword-reply DMs, the first warm message, a collab pitch, 2 follow-ups | **Low–Medium** | Advice to clients; WhatsApp v2 |
| `/ig-comment` | 9 types of comment to leave on other people's posts | **Low** | Engagement advice to clients |

## What we borrow, in detail

### 1. Audit metrics for the brand's own account (Module 4)

Raw views mostly reflect follower count. Their audit uses these instead:

| Metric | How it's calculated | What it tells you |
|---|---|---|
| Outlier multiple | views ÷ the account's median views | A real hit, or a normal day |
| Non-follower reach | % of reach from people who don't follow | Whether the post travelled |
| Hold at 3s | viewers left at 3s ÷ viewers who started | **How good the hook was** |
| Average watch time | from Insights | Whether the middle held |
| Sends per reach | shares ÷ reach | **The strongest single signal** |
| Follows per reach | follows ÷ reach | Whether the profile turned attention into follows |

- **Rank by outlier multiple and sends per reach, not views.**
- **Views but no follows → a profile problem. No views → a hook problem.** Tell the two apart before advising anything.
- Look for the pattern in this order:
  1. hold at 3s
  2. hook formula
  3. format
  4. length band (<15s, 15–30s, 30–60s, >60s)
  5. theme
  6. whether the brand replied in the first hour
  7. **day and time, last of all.** They're "almost never the cause".
- **Say how confident a finding is:** 30 posts can show a pattern; 6 can't.
- Their sample report ends with one STOP and one DO MORE. That maps straight onto our "What to do next" report.

**Data needed:** Insights for the client's own account (reach, shares, follows, watch time, retention). That means the client connects their account through the official Instagram API. **This would be a change to our data-source plan, so it needs a decision first.** For competitors we only have public numbers, so the outlier multiple is the only metric we can use for them.

### 2. Profile score out of 100 (Module 1)

| Item | Points | Full marks looks like |
|---|---|---|
| Name field | 12 | Name plus searched words, e.g. "Name \| Proposal templates". Instagram search reads this 30-character field |
| Bio first line | 12 | Who it's for and what changes for them, in their words |
| Bio body | 8 | One proof or one specific offer, written as sentences |
| Pinned three | 10 | 3 posts with 3 jobs: best proof, offer explained, introduction |
| Link | 8 | One destination that matches the bio |
| Highlights | 8 | 4–6, named for buyer questions (Pricing, Results, How it works, About) |
| Grid legibility | 8 | First 9 covers readable at thumbnail size, chosen on purpose |
| Photo | 6 | Face fills about 60% of the circle and is recent |
| Handle | 6 | Easy to say and spell, same on every platform |
| Category and contact | 6 | Professional account, correct category, contact buttons that work |
| Recent activity | 10 | Posted in the last 7 days, replies to comments on the latest post |
| Story presence | 6 | A story up most days |

- Fix items in order of points lost. Re-score afterwards and report the change honestly.
- They say most profiles first score in the 30s–40s.
- **Adapting it for local businesses:**
  - The photo can be a logo (score how readable it is, not the face).
  - Highlights become Menu/Prices, Location/Timings, Reviews, Offers.
  - The name field should hold the category and city ("Cake shop Kochi").
  - Add WhatsApp and Maps links as accepted link choices.

### 3. Outlier method improvements (from `/ig-viral`, compared with our 05)

| | Their version | Our version | Action |
|---|---|---|---|
| Baseline | Median of the last 12 Reels, read by eye | Median of 30, leaving out pinned and <7-day-old posts | Keep ours |
| Signal threshold | **>3× is a signal, <1.5× teaches nothing** | Top 10 by score | Borrow both thresholds |
| Which accounts | **Within about 10× of the client's size.** 4 direct + 4 adjacent (same audience, different niche) + 2–4 much bigger accounts "for format only" | ~5 similar or slightly larger accounts | Borrow the mix |
| What to capture | Hook **word for word** (bad grammar included), first on-screen text, length, call to action | Hook, format, beats, length | Add on-screen text and call to action |
| Analysis | **Top third vs bottom third:** which formulas show up more, hook length in words, whether the payoff is visual, whether the first frame moves, where the ask sits | Per-winner breakdown | Borrow |
| Unclassified rows | Read by hand; they hint at **new formulas** | — | Borrow |
| Sample size | Says it out loud: "40 across 6 accounts supports a claim; 12 doesn't" | — | Borrow as a rule in reports |
| How often | Monthly ("formulas last a season") | Weekly tracking | Weekly alerts, monthly re-run of formulas |
| Output | "Your version": a hook line the client could say tomorrow | 3 scripts | Same idea |

**Where we differ:** the repo refuses scraping services and automated collection, citing Instagram's terms. It suggests reading by hand, or using YouTube Shorts as a public stand-in. Our plan uses Apify for public Reels with spend caps. This review doesn't change that plan, but the terms-of-service risk is real and worth keeping in mind.

### 4. Reel hook library (26 formulas): this replaces the YouTube list of 21

**A Reel has 2 hooks at once: the spoken line (about 2s) and the on-screen line (about 1s, read before it's heard). Write them separately.**

Their rules:
- On-screen text is 6 words or fewer.
- No setup: start at the sentence you'd normally reach at second 6.
- Say the actual number.
- The first frame must move.
- If another brand could say the hook, it isn't yours.
- Deliver the promise before the halfway mark.

| # | Formula | Template (shortened) | On-screen example | Fit for local brands |
|---|---|---|---|---|
| 1 | Cost Confession | "{amount} is what {one mistake} cost me" | $18,000 MISTAKE | Medium |
| 2 | Negative Command | "Stop {common action}. Do {alternative}." | STOP POSTING DAILY | **High** (e.g. "Stop storing cake in the fridge") |
| 3 | Nobody Tells You | "Nobody tells you that {uncomfortable truth}" | YOUR FIRST 30 WILL FLOP | High |
| 4 | The Replacement | "{This} replaced {expensive thing} for {price}" | $2,000 -> $12 | Medium |
| 5 | Time Collapse | "This used to take {long}. Now {short}." | 5 HOURS -> 20 MIN | High (process) |
| 6 | The Receipt | "I did {X} for {N days}. Real numbers." | 60 DAYS. REAL NUMBERS. | Medium |
| 7 | Wrong Way, Right Way | "You're doing {X} wrong, and it's not your fault" | YOUR CAPTIONS ARE CUT | High |
| 8 | Insider Leak | "I spent {N years} inside {X}…" | 6 YEARS INSIDE | Medium (e.g. "20 years baking…") |
| 9 | The Steal | "Steal this {artifact}. Took me {time}." | STEAL THIS | **High** (recipes, styling tips) |
| 10 | If This, Then Watch | "If you {situation}, this fixes it" | VIEWS BUT NO FOLLOWERS? | High |
| 11 | Numbered With A Favourite | "{N} things… #k is the one nobody uses" (N ≤ 7) | 5 EDITS. #4 IS THE ONE. | High |
| 12 | The Objection | "{objection, word for word}." Fine. Here's the version that works. | "I HATE BEING ON CAMERA" | **High** (take objections from reviews and DMs) |
| 13 | Before And After | Old frame → new frame → one thing that changed | MARCH / NOW | **High** (salons, interiors, tailoring) |
| 14 | The Callout | "{specific group}, this is the one you've ignored" | PHOTOGRAPHERS UNDER $2K | **High** (e.g. "Kochi brides…") |
| 15 | The Flop Record | "My first {N} did nothing. Then {N+1}…" | 47 FLOPS, THEN THIS | Low |
| 16 | The Verbatim Question | "{question exactly as asked}" – I get this weekly | ASKED EVERY WEEK | **High** (ties to customer voice) |
| 17 | Head To Head | "{A} vs {B}. Ran both for {time}." | CAROUSELS vs REELS | High |
| 18 | Cold Open Demo | Start mid-action: "Watch what this does" | WATCH THIS | **High** (food, making things) |
| 19 | The Deadline | "{X} changes on {date}. Do {Y} before." | BEFORE YOU POST AGAIN | **High** (Onam, Diwali, wedding season; dates must be real) |
| 20 | Permission | "You don't need {thing everyone says you need}" | YOU DON'T NEED A NICHE | Medium |
| 21 | Mid-Sentence Start | "…and that's when {the turn}" | HE ASKED FOR A REFUND | Medium (stories) |
| 22 | Contrarian Flip | A well-known saying, turned around | NICE GUYS FINISH FIRST | Medium |
| 23 | The Statistic | "{N}% of {group} {surprising fact}" | 33% NEVER READ AGAIN | Medium (needs a source) |
| 24 | The Reveal | "This is the new {thing}" | THE NEW ONE | **High** (product launches) |
| 25 | Someone Else's Result | "One {person} did {outcome} in {time}" | 1M SUBS IN ONE MONTH | Low |
| 26 | The Superlative | "The {fastest / only} {thing} is {answer}" | THE FASTEST WAY | Medium (the most common hook and the easiest to write badly) |

Each formula in the repo also has a "best for" note and a "trap" (how it usually goes wrong). We'll rewrite these in our own words, with examples for local brands.

### 5. Hook scoring v2, and what their measurement showed

- **5 checks:**
  - LENGTH: 5–12 words is best
  - SPECIFICITY: numbers, names, or spoken numbers like "twenty grand"
  - STAKES: words like cost, loss or "stop"
  - FRONTLOAD: the interesting word appears within the first 4 words, with no weak opener
  - ADDRESS: says "you", or opens with a command
- **Instant fails, minus 15 each:**
  - "stop scrolling"
  - a video preamble ("in this video…")
  - a greeting
  - a hashtag or emoji in the hook
- **Final score:** 0.6 × the average + 0.4 × the lowest check, minus the penalties.
  - STRONG: 70 or more, no check below 55, no instant fails
  - OK: 50 or more
  - WEAK: anything lower
- **Their test:** 74 real hooks from **YouTube Shorts**, not Reels, all English.
  - It separates bad hooks from real ones well (a score of 0.83 on a 0.5–1.0 scale).
  - **It can barely tell a creator's hits from their misses: 0.56, where 0.50 is a coin flip.**
  - **Only SPECIFICITY made a difference.** STAKES and ADDRESS measured nothing.
  - The first formula matcher named only 8% of real hooks. Rewriting it against real speech raised that to 49%.

**For us:**
- Use the score as a **floor filter** that removes weak hooks, never as a ranking.
- Put **specificity** first.
- Rank the hooks that survive using the client's own outlier data and our strategist.
- Build the scorer as an LLM rubric, not as regex.

### 6. Reel structure and beat sheet (from `/ig-reel` and `beats.py`)

| Part | Time | What happens |
|---|---|---|
| Hook | 0:00–0:02 | Spoken line plus a separate on-screen line; movement in the first frame |
| Stake | 0:02–0:07 | Why it matters to the viewer, in one line |
| Body | 0:07 onwards | One idea per beat; **the frame changes every beat** |
| Payoff | Last 3s | Deliver the promise, then one ask |
| Loop | Last line | Repeat one word from the hook so the replay flows |

- **Length:** 15–45 seconds.
- **The beat sheet flags:**
  - a hook longer than 3s
  - any beat longer than 4s
  - 3 beats in a row with nothing concrete in them
  - no loop
  - a length more than 10% off target
- **Speaking speed:** the default is 165 words per minute. Measure it per client and store it in the voice profile.
- **On-screen safe zone on a 1080×1920 frame:**
  - nothing above y=230 or below y=1440
  - keep the right 230px clear
  - at most 6 words per card
  - the hook card is visible from frame 1
  - burn in captions, because many people watch muted
  - Stories have a different safe zone: y=250–1600.

### 7. Caption checks (from `/ig-caption` and `caption.py`)

- **The feed shows about 125 characters before "more".** Show the client that window exactly as a scroller sees it.
- **First decide the caption's job:**
  - **Job A:** the Reel already carries the hook, so the caption holds the ask, context and search words.
  - **Job B:** the caption *is* the hook (photos, carousels).
- **Checks:**
  - 2,200-character limit
  - first line isn't a hashtag or @mention and isn't cut mid-thought
  - something concrete in the visible window
  - **5 hashtags at most**, with no generic ones (#viral, #fyp, #explorepage…)
  - no hashtags in the visible window
  - no links (captions aren't clickable)
  - **exactly one ask**
  - at most 4 emoji per 100 characters
  - search terms present as normal words
- **Search words beat hashtags.** Instagram search reads caption text, so write the phrase people type ("birthday cakes Kochi") inside a normal sentence.
- **Keyword ask:** one word, no spaces, also said aloud in the video ("Comment MENU").
- Write alt text for photos and carousels.

### 8. Weekly plan (from `/ig-plan`, which replaces the YouTube shape)

- **4–5 posts a week, at least 3 of them Reels.** Reels reach non-followers; carousels go deeper with existing followers.
- **Content mix:**

| Type | How often |
|---|---|
| Proof (something that happened, with a number) | 1 a week |
| Teach | 1–2 a week |
| Opinion | 1 a week |
| Story | 1 a fortnight |
| Offer | 1 a fortnight |

  Never post two of the same type back to back.
- **Each slot gets:** a theme, the **angle from what actually happened this week** (an angle, not a topic), the format and the hook formula number.
- **Timing:** early evening for consumer audiences. Say plainly that **the hour matters far less than the first 2 seconds.**
- **Engagement round, 20 minutes a day before posting, on 10 accounts:**
  - 5 "reach" accounts
  - 3 peers
  - 2 potential buyers
  - For a local brand: local creators and food bloggers, neighbouring businesses, and loyal customers.

### 9. Comment piles (combined with the YouTube version for Customer voice)

Their piles for comments on your own posts:

| Pile | What it gets |
|---|---|
| KEYWORD | The promised thing |
| LEAD (describes the problem you solve) | A full public answer, then an offer to help |
| SUBSTANCE | The longest reply |
| QUESTION | If many people share it, answer with a **Reel reply** (formula #16) |
| SUPPORT | A like, or a few words |
| NOISE | Nothing |

**Our combined taxonomy for competitor comments and reviews:**
- Question
- Complaint
- Buying intent (price? delivery? location?)
- Wish
- Praise
- Noise

Count each pile, and link every insight to the comments behind it. Questions many people share become content ideas, using formula #16 with the customer's exact words.

### 10. Carousels, Stories and repurposing (Module 3 format rules)

**Carousels:**
- 6–10 slides at 1080×1350.
- Slide order: cover (6 words or fewer) → stake slide (must work as a second cover) → one idea per slide (3–7 word headline, 25 words or fewer) → recap slide (the one people screenshot) → one call to action.
- Number the slides and put the handle on each.
- Keep text 120px or more from the edges, with type at least 32px.

**Stories:**
- 3–7 frames a day: open (a face or hand in the first frame) → content → **ask at frame 4** → close.
- What each sticker is for:
  - question box: collects customers' exact words, the most underused sticker
  - poll: cheap taps
  - quiz: corrects a common myth
  - countdown: a real deadline
- To sell: 3 context frames, 1 offer frame, 1 proof frame.

**Repurposing:**
- Pull out claims, numbers, stories, how-it-works explanations, mistakes and quotable lines, and **count them first.** Fewer than 4 means the source is thin.
- Claims, mistakes and stories become Reels. How-it-works explanations and lists become carousels. A quotable line becomes a story frame.
- Use a different hook formula for each post.

### 11. Style guardrail (from `/ig-human`)

- **Useful:** `slop.json` has 154 stock AI words and phrases with plain replacements, in families:
  - verbs (delve, leverage, unlock, elevate…)
  - nouns (game-changer, journey, landscape…)
  - adjectives (seamless, robust, crucial…)
  - connectives (moreover, furthermore…)
  - openers ("in today's fast-paced world", "stop scrolling"…)
  - closers ("let that sink in", "follow for more", "tag someone who needs this"…)
- It also flags 16 sentence patterns for rewriting, including:
  - "It's not just X, it's Y"
  - "It isn't about X. It's about Y."
  - rule-of-three lists
  - one-word "The result?" lines
  - emoji bullet lists
  - three or more ALL-CAPS words in a row
  - reflexive "follow / tag" asks
  - evenly sized sentences
- **For us:** add the banned phrases to our generation prompts, and run a check on every caption and script we produce.
- Its "AI detection" score is framed around passing AI detectors. We care about content quality, not about evading detection, so we skip the detection framing.

### 12. Voice profile, Instagram version (more complete than the YouTube one)

Their sections:
- **Who I am:** what I do, who I'm talking to, what I sell
- **How I sound:** 3 example posts, on-camera style, words I use and never use, swearing, emoji level, face or faceless, voiceover or to-camera, **speaking speed**
- **My positions:** 3–5 beliefs some of the audience disagrees with; good Reels come from these
- **Off limits:** topics, names and numbers I can't share, claims I mustn't make
- **Proof I can use:** real numbers and stories. If this is empty, drafts get `{{your number}}`
- **The ask:** keyword call to action, what it sends, where the link goes

**For a brand, also add:**
- city or area
- price position
- festival calendar
- proof pulled from Google reviews

## What we skip

- `/ig-comment` and `/ig-dm` as product features. They could become advice later, perhaps in WhatsApp v2.
- `detect.py` and its AI-detection scoring.
- Reusing any of the regex scoring code as is: rebuild it as LLM rubrics instead.
- Their approach to collecting data by hand from a browser.

## Cautions

- **Platform facts must be checked before we hard-code them:**
  - the ~125-character caption cut
  - the **5-hashtag cap "since 18 Dec 2025"**
  - the safe-zone pixel values
  - the Mosseri quote on hashtags
  The repo itself says "if this contradicts Instagram, Instagram is right".
- **Weak evidence:** the hook test used 74 English YouTube Shorts and found the scorer **can't pick winners**. Every other rule is one author's experience.
- **Written for personal brands.** Rules about the face, "I" stories and personal proof need reworking for shops and services.
- **The data stance conflicts with ours:** they won't use scraping services. Our Apify plan stays as decided, and we keep the terms-of-service risk in mind.
- **Licence:** MIT (© 2026 Jake Schincariol). Keep the notice if we copy files word for word. Better to rewrite in our own words and credit the source.

## Next steps (not yet decided)

- [ ] **Decide (v2):** a username alone gives public numbers (views, likes, comments, posting rhythm), which is enough for the outlier multiple. Reach, shares, saves, follows from a post, watch time and the 3-second hold are private Insights that only the account owner can see. Getting them needs the client to connect their account through the official API, or send Insights screenshots. Start with the username only; offer connecting later.
- [ ] Add these to [05-outlier-method.md](05-outlier-method.md):
  - the >3× and <1.5× thresholds
  - accounts within ~10× of the client's size
  - the direct / adjacent / bigger account mix
  - the top-third vs bottom-third comparison
  - a sample-size statement in every report
  - capturing on-screen text and the call to action
- [ ] Build the profile score (adapted for local businesses) into the Module 1 brand audit
- [ ] Write our own Reel hook library from the 26 shapes, for local brands
- [ ] Hook scorer: an LLM rubric that filters out weak hooks (specificity first), ranked by the client's own outliers
- [ ] Caption checks and the Reel beat sheet as Module 3 nodes
- [ ] Style guardrail: the stock-phrase list in our prompts plus a check on every output
- [ ] Store the hook formula used on every generated post and every outlier found, so Module 4 can learn what works for each client
- [ ] Check the platform facts listed above before hard-coding them
