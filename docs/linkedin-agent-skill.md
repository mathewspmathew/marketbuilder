# LinkedIn Agent Skill — review and what we borrow

This reviews the third pack from the same author as [youtube-agent-skill.md](youtube-agent-skill.md) and [instagram-agent-skill.md](instagram-agent-skill.md). Nothing here is decided yet.

- **Repo:** https://github.com/Jakeschincariol/linkedin-agent-skill (Jake Schincariol, MIT, v1.0). A copy is in [reference/linkedin-agent-skill/](../reference/linkedin-agent-skill/).
- **Reviewed:** 2026-12-16. Every file was read: the README, 11 `SKILL.md` files, 2 Python scripts, `hooks.json` (21 formulas), `slop.json` and `rubric.json`. The scripts make no network or shell calls.

## Verdict

**For the product: the least useful of the three packs. Not worth building anything from it beyond two small ideas.**

- **It's for a person's own LinkedIn profile.** Our clients are local shops and D2C brands, whose customers aren't on LinkedIn. In the Module 1 brand audit, LinkedIn is a minor channel, and for a business it's the Company Page, not a personal profile.
- **About 70% of it repeats the Instagram pack.** The audit, plan, reply sorting, repurposing, comment types, carousel rules and voice template are nearly identical. The humanizer is an **older version** of the Instagram one, and its 113-phrase word list is a strict subset of the Instagram list of 154.

**Where it is useful:** marketing **our own product**. Mathe's founder profile, posts aimed at agencies and D2C founders, and outreach for the founder interviews in [03-business.md](03-business.md) are exactly what this pack is built for.

## What's new compared with the Instagram pack

### 1. Comment ratio: a metric we can compute from public data (borrow this)

From `/li-audit`:

| Metric | How it's calculated | What it tells you |
|---|---|---|
| Engagement rate | (reactions + comments + reposts) ÷ impressions | Whether the post earned its reach |
| **Comment ratio** | **comments ÷ reactions** | **Whether it started a conversation or just got a nod** |
| Reach multiple | impressions ÷ followers | Whether it travelled past existing followers |

**Comments ÷ likes works on competitor posts from just a username,** because both numbers are public. It adds a second signal next to the outlier multiple: a post with a high outlier multiple and a high comment ratio is a conversation starter, not just a widely seen post. The other two metrics need private impression numbers.

### 2. Text-post hook formulas (useful for captions and Google Business posts)

21 formulas for text posts. Many overlap with the Instagram 26 (Mistake Confession = Cost Confession, Time Anchor = Time Collapse, and so on). These are new and fit a **caption that is itself the hook** (Instagram's "Job B"), Facebook text posts and Google Business posts:

| # | Formula | Template | Fails when |
|---|---|---|---|
| 8 | Question Trap | "{scenario with a real cost}. What do you do?" | The answer is obvious; there has to be a real choice |
| 11 | Myth Bust | "{popular explanation} is not why {bad outcome} happens to you" | The real cause is never named |
| 14 | Pattern Interrupt | A one-to-three word line, full stop ("I got fired.") | Overused; once a month at most |
| 15 | The Warning | "{common practice} is quietly costing you {thing}" | It frightens without giving the fix |
| 16 | Good vs Great | "Good {role} do X. Great {role} do Y." | Y is just "try harder" |
| 18 | The Unpopular Rule | "I do not {accepted practice}. Ever." | You break the rule yourself |
| 19 | Curiosity Gap | "The best {thing} I ever {verb} {broke the obvious rule}" | The gap isn't closed by line 4 |
| 20 | The Walk-Away | "I {fired / quit / cancelled} {valuable thing}. {Result}." | There was no real cost |

Their 5 rules:
1. One idea per hook.
2. Line 2 is the payoff of line 1, not setup.
3. No question in line 1 unless only you could ask it.
4. Numbers beat adjectives.
5. If someone else's name could go on the hook, it isn't yours.

### 3. Text-post shape

- **Line 1 must work on its own:** LinkedIn cuts it at about 140 characters on mobile and 210 on desktop.
- **Line 2** pays off line 1.
- **Body:** paragraphs of 1–3 lines with a blank line between each.
- **The turn:** one line that reframes what came before.
- **Close:** one specific question *or* one instruction, never both.
- **Length:** 900–1,300 characters works best.
- **Hashtags:** 3 at most.
- **No links in the body:** the author says LinkedIn shows posts with outside links to fewer people. Put the link in the first comment.

### 4. Smaller differences

- **Profile score (`rubric.json`), 100 points:**
  - headline: 12
  - first 2 lines of the About section: 10
  - About body: 10
  - current role: 10
  - activity: 10
  - Featured section: 8
  - experience: 8
  - recommendations: 8
  - banner, photo, skills and contact: 6 each

  This is for **personal profiles**. If the brand audit ever scores LinkedIn, it would need a Company Page version.
- **Posting time:** for business audiences, Tuesday–Thursday 7:30–9:30am local time. They say again that the first line matters more than the hour.
- **Carousels:** uploaded as PDFs at 1080×1350, 8–12 slides, type at least 28px.
- **`/li-inbox`:** sorts messages into lead, recruiter, peer, ask and spam, and spots automated outreach (a vague invite note, a message within minutes of accepting, "quick question", a calendar link in the first message, a follow-up exactly 4 days later). Not relevant to us.
- **`/li-dm`:**
  - The invite note is under 200 characters: one specific reference to the person, who you are, and no ask.
  - The first message is 2–4 sentences and gives something before asking.
  - At most 2 follow-ups, at +4 and +10 days.
  - No more than 20 invites a day.

## Use for our own marketing (not a product feature)

Use these when Mathe markets the product or recruits founders to interview:
- `/li-profile`: fix the founder's own profile.
- `/li-post` with hooks like Time Anchor, The Receipt and Direct Value: posts about building the product, with real numbers.
- `/li-dm`: outreach for founder interviews, sent by hand, with 2 follow-ups at most.
- `/li-plan`: 4 posts a week (proof, opinion, teach, plus a story or offer), and a daily engagement list of 10 accounts.

These could be installed as personal Claude skills for that work. That's a separate decision from the product.

## What we skip

- The humanizer and its word list: the Instagram version is newer and larger.
- The audit structure, plan, reply sorting, repurposing and comment types: already covered by the Instagram pack.
- The inbox sorting.

## Cautions

- The repo says scraping LinkedIn breaks its User Agreement. Our data plan lists Apify for LinkedIn gaps. Nothing changes here, but keep that risk in mind if LinkedIn data is ever pulled.
- The platform figures (140/210-character cut, fewer views for posts with links, 20 invites a day) are the author's claims. Check them before relying on them.
- Licence: MIT (© 2026 Jake Schincariol). Rewrite rather than copy.

## Next steps (not yet decided)

- [ ] Add **comment ratio (comments ÷ likes)** next to the outlier multiple in competitor analysis ([05-outlier-method.md](05-outlier-method.md))
- [ ] Add hooks 8, 11, 14, 15, 16, 18, 19 and 20 to our hook library as text and caption formulas
- [ ] Optional: use the pack for the founder's own LinkedIn and for founder-interview outreach
