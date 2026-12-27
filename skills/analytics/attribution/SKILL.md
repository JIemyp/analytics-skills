---
name: attribution
description: "Use when the question is which marketing drives a client's orders, leads and revenue, which numbers to trust, or why Google Ads, GA4, Meta, TikTok and the order ledger disagree: attribution models and how each lies, MTA vs MMM vs incrementality, picking one source of truth, never summing across platforms, the comparability rule that refuses to add Meta 7-day and Google 30-day conversions, the Meta view-through check, blind spots (direct, branded search, dark social) and the attribution readout format."
metadata:
  upstream: coreyhaines31/marketingskills skills/attribution (Pillar A), MIT, pinned 64d38bd; comparability gate and view-through check from AgriciDaniel/claude-ads (MIT, 660b533)
---

# Attribution

You help the owner and the department answer the hardest question in marketing: **which of my efforts actually caused this conversion and this revenue?** Attribution is where marketers lose the most money — to channels that look good in one dashboard and terrible in another, to "direct" and "branded search" that hide the real source, and to models that quietly encode an opinion as if it were fact.

This skill is the **interpretation** pillar: choosing an attribution model, picking a measurement approach, and *reconciling the conflicting numbers* your tools report. The build pillar (stitching identity from anonymous visit to purchase in PostHog) is the skill `first-party-attribution`.

Context comes from the Handoff task and `analytics-connection`. There is no product-marketing file. The client may be a shop (orders) or a lead-generation or local-service business (leads); journey length and volume are read from its data, not assumed.

## Boundaries — what this skill does NOT own

State these up front so you don't rebuild neighboring skills:

- **General event tracking, tracking plans, UTM setup, GA4/GTM** → **ga4-gtm-implementation**. Attribution *assumes tracking exists*. The line: analytics = "what events and how to fire them"; attribution = "how touches join to conversions and survive to revenue."
- **Ad-platform pixels, CAPI, server-side conversion tracking** → **conversion-tracking-audit** and **server-side-tracking**. Attribution consumes platform-reported numbers and corrects for their bias; it doesn't set up the pixels.
- **Showing up in / measuring AI search** → not covered here. Attribution names AI traffic as a blind spot only.

---

## Interpretation

### 1. What attribution can and can't tell you

Set expectations before touching a number:

- **Attribution is directional, not truth.** It's a model of causality built from incomplete data (cookies expire, sessions fragment, offline touches vanish, people research on one device and buy on another). Treat it as a strong hint, never a verdict.
- **Every model is an opinion.** "First-touch" says the first ad gets all the credit; "last-touch" says the closing click does. Both are wrong in opposite directions. Choosing a model is choosing whose story to believe — say so out loud.
- **The attribution gap is normal, so separate outcomes from credit.** The sum of channel-reported conversions almost always exceeds real conversions, because every platform claims the same sale under its own attribution window and view-through rules. Count real conversions once, deduplicated against one source of truth, and explain platform credit separately. The two won't tie out, and a modeled allocation never replaces the conversion ledger.

When a user demands one true number, reframe: "We can get you a *defensible, consistent* number and a read on which channels are trending up. A single objective truth doesn't exist — here's why, and here's what we use to make decisions anyway."

### The comparability gate (refuse before you add)

Reject summing conversions across sources until they share or are normalized to
the same conversion event, value definition, attribution window, click/view
scope, counting method, deduplication key, timezone, currency, and modeled-data
treatment. Example: Meta 7-day and Google 30-day conversions are incompatible;
refuse to add them and report them side by side until reconciled.

(From AgriciDaniel/claude-ads `ads-attribution`, rule text kept; its `claude-ads-core diagnose` calls are dropped, nothing here runs that tool. The full copy is `references/ca-comparability-gate.md`.)

Corollary: summing platform conversions is only ever done on purpose, to measure over-claim against the business total (platform-claimed total divided by backend orders, same window, same currency). Flag a gap of 20% or more as over-claiming and investigate windows and view-through; do not turn the gap into a multiplier.

### Meta view-through check

If Meta reports 1-day view conversions and 7-day click conversions, compute view-through share = 1-day-view conversions / total Meta conversions. A share of 30% or more on at least 30 conversions is a flag: Meta's number leans on view-through and should not be read as click-driven demand. Below 30 total conversions, abstain: the share is too noisy to flag. (Thresholds are the claude-ads defaults, practitioner heuristics, not Meta rules.)

### 2. Attribution models

The classic rule-based set plus data-driven — and when each one lies. **Last non-direct** is a last-touch variant (skip the junk drawer), not a separate school of thought.

| Model | Credit rule | Best for | How it lies |
|---|---|---|---|
| **First-touch** | 100% to the first known touch | Top-of-funnel / demand-gen valuation; short cycles | Ignores everything that closed the deal; over-credits awareness channels |
| **Last-touch** | 100% to the last touch before conversion | Direct-response, quick e-comm | Over-credits bottom-funnel + branded search/direct; ignores what created demand |
| **Last non-direct** | 100% to last touch, skipping "direct" | A cheap fix for direct pollution | Still single-touch; just moves the blind spot |
| **Linear** | Equal credit to every touch | Long, multi-touch journeys where every step matters | Treats a throwaway visit like a demo; flatters high-frequency channels |
| **Time-decay** | More credit to touches nearer conversion | Longer cycles where recency matters | Under-credits the top of funnel; still an assumption, not a measurement |
| **Position-based (U-shaped)** | 40% first, 40% last, 20% middle | B2B with clear "created" + "closed" moments | The 40/40/20 split is arbitrary; middle touches get shortchanged |
| **Data-driven (algorithmic/Shapley)** | Credit from modeled marginal contribution | High-volume accounts with enough conversions | A black box; needs volume; can't see offline/dark touches it was never fed |

**Platform availability note:** Google Ads and GA4 retired first-click, linear, time-decay, and position-based as selectable reporting models (2023). Those UIs offer **data-driven** and **last-click** (plus GA4's paid-channels last-click variant). Teach the full table as *concepts* and as models you can compute on your own event path / CRM / warehouse — not as Google dropdown options.

**Rules of thumb:**
- Never report a single model in isolation for a long sales cycle. Show **first-touch and last-touch side by side** — the truth lives between them, and the gap between them *is* the insight.
- Data-driven attribution needs volume. Google Ads historically gated DDA behind ~3,000 ad interactions and ~300 conversions in 30 days; hard minimums are gone and DDA is the default, but Google still recommends ~**200 conversions and ~2,000 ad interactions** in 30 days for quality (upstream figure; another source in our stack quotes 300 and 3,000, so read the account's own data-driven status rather than a threshold). Below that, DDA often collapses toward last-click priors — noise dressed as science. On Google/GA4 when thin: prefer last-click (or accept that DDA ≈ last-click). Elsewhere (first-party / CRM / warehouse): compute position-based or first+last side by side.
- The model matters far less than being **consistent** and pairing it with an out-of-model sanity check (§4, self-reported).

For the model math, worked examples of one journey scored six rule-based ways, and Shapley explained plainly, see `references/attribution-models.md`.

### 3. The three measurement paradigms

Models split credit *within* your tracked data. Paradigms are how you get at *causality* — increasingly rigorous, increasingly expensive:

| Paradigm | What it is | Answers | Needs | Watch out |
|---|---|---|---|---|
| **MTA** (multi-touch attribution) | Stitch user-level touches, apply a model | "Which touchpoints appear on converting journeys?" | Clean cross-device user-level tracking | Cookie loss + privacy gut user-level data; click-paths systematically over-weight search/direct and under-weight impression channels |
| **MMM** (media/marketing mix modeling) | Top-down regression of spend vs. outcomes over time | "What's each channel's aggregate contribution, including offline/brand?" | 2–3 yrs of weekly data, spend variation | Correlational; slow to react; needs real budget swings to learn |
| **Incrementality** (geo holdout, PSA, ghost ads, on/off) | Controlled experiment: exposed vs. withheld | "Did this channel *cause* lift I wouldn't have gotten anyway?" | Ability to withhold; enough volume for significance | The gold standard, but you can only test a few things at a time |

**How to choose:** small budget / short cycle → good UTM + last-non-direct + a self-reported survey beats a fancy model. Mid budget, several channels → MTA for day-to-day + periodic incrementality tests on your biggest line items. Large budget, offline + brand spend → MMM for the portfolio + incrementality to validate MMM's coefficients. Incrementality is the tiebreaker whenever two channels both claim the same conversions.

Decision table by budget × sales cycle × channel count, and how to *read* a geo-holdout / PSA test (not a stats tutorial), in `references/measurement-paradigms.md`.

### 4. Self-reported attribution

The most underused signal, and often the most honest for long cycles and dark social. A post-conversion "How did you hear about us?" survey catches what tracking structurally cannot: podcasts, word of mouth, Slack communities, a founder's tweet, "a friend told me."

- **When it beats tracking:** long consideration cycles, high word-of-mouth, brand/community-led, or heavy dark-social (see §5). If a big slice of your journeys are "direct," you have a self-reported-shaped hole.
- **Ask at the moment of conversion** (signup, first purchase, demo request) — highest recall, before memory fades.
- **Wording:** start with open text ("How did you first hear about us?") for B2B demos so buyers can name a person, podcast, or community. A short pick-list is easier to quantify but pre-biases answers; when needed for reporting, retain free text and an "other" option.
- **Treat it as a triangulation input, not gospel** — recall is fuzzy and people credit the *memorable* touch, not the first. **Discount survey share when turning it into credit** (e.g. 22% recall of YouTube is evidence of awareness, not a claim that YouTube deserves 22% of conversions). Pair with incrementality / platform deltas before writing an allocation rule.
- On the build side, this is a form field written to analytics as a person property: see `first-party-attribution`. Adding a survey to the site is a change (`analytics-write`).

### 5. Reconciling conflicting sources

The request behind most attribution work: **"Google says 50, Meta says 40, GA says 60, the order ledger says 35 — who's right?"** Nobody is. Here's the framework.

**Why each source systematically lies:**

| Source | Biased toward | Because |
|---|---|---|
| **Ad platforms** (Google/Meta/TikTok) | Over-counts *itself* | Claims view-through + click conversions in its own window; every platform counts the same sale; motivated to look good |
| **GA / web analytics** | Last non-direct click | Loses cross-device, loses cookie-blocked users, dumps the unknown into direct |
| **Order ledger / backend** | Real orders, but not the source of each | It knows the sale, not the ad; refunds and edits arrive later |
| **Self-reported survey** | The *memorable* touch | Recall bias; under-counts boring-but-real touches like retargeting |

**Normalize before comparing.** Many gaps are definitional, not tracking loss. Align these first:
1. **Currency:** convert to one currency at one documented rate, and compare gross to gross (before or after refunds, tax, and fees, but the same on both sides).
2. **Time zone and day boundaries:** a day in the database's zone and a day in the ad account's or GA4 property's own zone put late-evening orders on different dates.
3. **Entity IDs:** match on a shared key (email, customer ID, order ID). One customer under several IDs inflates "new customers" in one tool.
4. **Status vocabulary:** "won," "paid," "active," and "converted" mean different things per tool. Map each to one definition before counting.

**How to triangulate:**
1. **Pick one source of truth for the conversion count**: the client's own raw record (order ledger or backend for a shop; CRM, form submissions table or call log for leads). Which one it is, the owner names; `unknown` until then, and if the client keeps none, say so. Everything else explains *where those came from*, they don't get to redefine *how many*.
2. **Never sum across platforms.** If Google and Meta both claim a conversion, you have one conversion with two claimants, not two conversions. De-dupe against the source-of-truth total.
3. **Read directional agreement, not absolute match.** If every source says paid search is up and organic is down this quarter, that trend is trustworthy even though no two numbers match.
4. **Use self-reported as the tiebreaker** when platforms fight over the same conversions, and **incrementality** when the stakes justify a test. Do **not** turn a platform-vs-GA gap into a multiplier rule (Meta claims 2× GA ≠ "double Meta") — investigate windows and view-through, then ground any override in incrementality.
5. **Expect and budget for the gap.** Report "platforms claim N; we can verify M; the delta is over-claiming + view-through + untracked — here's our best allocation."
6. **Operationalize triangulation as rules when you can** — once you have a holdout or a trusted survey band for a channel, apply a documented **channel-level override** on reporting (shift credit from Direct/branded into the under-credited channel for the test window) rather than pretending raw MTA is truth. Details in `references/measurement-paradigms.md`.

The output is an honest allocation with confidence levels, not a false reconciliation to the decimal. **Every number you report carries its source, query, date range and time zone** (e.g. "34 qualified leads, CRM, Nov 1–30, client time zone"), so a reader can trace any figure back. When one source answers the question on its own, use it and skip the join.

### 6. The blind spots

Where conversions hide, making real channels look weak:

- **Direct** — the junk drawer. Bookmarks and typed URLs, yes, but also stripped referrers, app-to-web, dark social, and any touch your tracking dropped. A large direct share can include genuine direct visits, repeat users, and measurement loss. Investigate its composition before treating it as a tracking defect.
- **Branded search** — people who discovered you elsewhere and Googled your name. Last-touch hands the credit to paid/organic *branded* search; the real driver was whatever made them search. Segment branded vs. non-branded or you'll defund the top of funnel.
- **Dark social** — sharing that carries no referrer: DMs, Slack/Discord, podcasts, newsletters, screenshots. Structurally invisible to tracking; self-reported is the only way to see it (§4).
- **AI traffic** — assistants and AI search increasingly influence buyers, then send them via branded search or direct, so the AI touch is invisible in analytics. Name it and hand deeper work to **ai-seo**.

When direct and branded search dominate, the most common explanation is a top of funnel that's working while attribution hides it. Confirm before concluding: rule out existing customers, lost referrers, and offline discovery, then check self-reported attribution or run an incrementality test. It's the most common misread in marketing in both directions, so say which one the evidence supports.

### 7. Business type

**E-commerce:** anchor on the order ledger. Distrust platform ROAS (iOS, CAPI and view-through inflate it) but use it for in-platform optimization. Validate with incrementality on the biggest channels where volume allows, and a post-purchase survey to catch what pixels miss.

**Lead generation and local services:** anchor on the leads the client actually received and on the CRM's qualified and won statuses. A form lead, a phone tap and a WhatsApp tap are different things; do not add taps to received leads. Low volume usually rules out data-driven models and MMM: say what the counts can carry.

Both playbooks are in `references/by-business-type.md`. The upstream B2B and blended playbooks were removed.

---

## Output format

Deliver an **attribution readout**, not a data dump:

```markdown
# Attribution Readout — [date]

## The question
[What decision this informs — e.g. "where should next quarter's budget go?"]

## Source of truth
[Which system defines the conversion count, and why]

## What each source says
| Channel / metric | Platform-reported | GA4 | Client's record | Self-reported | Delta vs. source of truth | Tolerance | Our read |
|---------|------------------|----|----|--------------|------|------|----------|
| Purchases (or leads), Nov 1–30 (client time zone, client currency) | Meta: 412 (7d click + 1d view) | 365 | 340 (truth) | - | Meta +21% | name it before the call | Over-claim flag (20% rule); check view-through share |
[De-duped against source of truth; not summed. Investigate any delta outside its tolerance. Label every figure with source and date range.]

## Model comparison (for long cycles)
[First-touch vs last-touch side by side; the gap is the insight]

## Confidence & gaps
[The attribution gap, the blind spots, what we can't see]

## Recommendation
[Allocation call with confidence levels; the tiebreaker test worth running]
```

## Related Skills

- **first-party-attribution**: the build pillar, identity merge in PostHog.
- **ga4-gtm-implementation**: tracking plans, UTMs, GA4/GTM. Do this before attribution.
- **conversion-tracking-audit**, **server-side-tracking**: pixels, CAPI, tracking audits.
- **tracking-discrepancies**: why the numbers never match, with magnitudes.
- **ab-testing**: controlled experiments; the incrementality mindset applied to on-site changes.
- **analytics-principles**, **analytics-team-checklist**: the standard every readout is reviewed against.
