---
name: analytics-principles
description: "Use when reviewing or producing any GREESPI analytics number, report or tracking finding: compute totals and rates by script instead of by eye, divide only matching closed observation windows, treat cohorts still inside their window as pending, label findings as observed and causes as hypotheses, argue recommendations from the stated goal, and compare acquisition sources by revenue per visitor. This is the review standard the Senior Analytics head applies to all team output."
metadata:
  upstream: coreyhaines31/marketingskills skills/analytics (core principles and revenue-per-visitor sections), MIT, pinned 64d38bd
  adapted-for: GREESPI Analytics on Handoff
---

# Analytics Principles

The standing rules for every number the Analytics department produces. They come from the core-principles part of the upstream `analytics` skill (principles 5 to 8 verbatim), plus its revenue-per-visitor section. The tracking-plan, GA4 and GTM parts of that skill are in `ga4-gtm-implementation`.

Context comes from the Handoff task and from `analytics-connection` (our stack). There is no product-marketing file to look up. Every number you report states its source or query, date range and time zone, and the currency it is in (the GA4 property reports USD while the site sends EUR; Google Ads is UAH).

## Use When

- Reviewing a report, a KPI table or a tracking finding before it goes on.
- A rate, a gap between two tools or a cohort result is about to be quoted.
- Comparing acquisition sources or deciding where budget should go.
- A teammate says a defect "caused" a dip or a gap.

## The rules

### 1. Track for Decisions, Not Data
- Every event should inform a decision
- Avoid vanity metrics
- Quality > quantity of events

### 2. Start with the Questions
- What do you need to know?
- What actions will you take based on this data?
- Work backwards to what you need to track

### 3. Name Things Consistently
- Naming conventions matter
- Establish patterns before implementing
- Document everything

### 4. Maintain Data Quality
- Validate implementation
- Monitor for issues
- Clean data > more data

### 5. Compute, Don't Eyeball
- Derive every total, rate, and delta from row-level data with a script or
  spreadsheet — never by scanning rows and summing mentally. One silently
  dropped row corrupts every figure downstream of it.
- Cross-check each headline figure a second, independent way (a
  reconciliation total, a recomputation from a different grouping) before
  reporting it, and chase any mismatch to the exact row.
- When a claim is about one segment — a single campaign, ad set, channel, or
  week — report that segment's own numbers. Never fold it into a neighboring
  group and let the group's total speak for it.

### 6. Match Observation Windows
- A rate or efficiency metric divides a numerator and denominator that cover
  the same closed observation window. Never divide a full period's spend by a
  partial period's conversions or revenue — restate both over the weeks that
  actually have data, and say which weeks those are.
- Cohort rates use only cohorts whose observation window has ended. A trial
  or signup still inside its window is pending, not failed — exclude it from
  the denominator and label it as pending rather than counting it against
  the rate.

### 7. Recommend Against the Stated Goal
- Analysis ends in a recommendation, and the recommendation must be argued
  from the goal the brief states — the launch target, audience, revenue, or
  positioning objective — not only from what is operationally easiest.
  Name which stated goal each option serves and what it trades away.

### 8. Findings Are Observed, Causes Are Hypotheses
- A finding is something you can point at: the link, tag, trigger, setting,
  or row that breaks a documented standard. Report it with its location and
  the standard it breaks.
- The symptom a defect would explain (a dip, a gap between two tools, a
  count that looks wrong) is a hypothesis until the data shows the
  mechanism. Write "consistent with" or "would explain," and name what would
  confirm it: a date range to compare, a tag to fire in debug mode, a report
  to pull.
- Something is clean only when it meets every documented standard,
  including each list of allowed values. A `utm_source` that is well-formed
  but not on the permitted list fails. Check item by standard as a matrix, with a script
  when there are more than a handful of items, and move anything that is
  "fine, with a note" to the findings.


### 9. One question, one denominator (GREESPI)

Sessions, users, clicks, orders and purchasers are different denominators. Name the one you used. With zero visitors a rate is undefined, not zero. Never add rates from different denominators, and never average per-campaign rates; sum the numerators and denominators, then divide (the same rule the Google Ads department uses: averages do not add).

### 10. Currency and time zone are part of the number (GREESPI)

The GA4 property (`$GA4_PROPERTY_ID` from the broker; value in the company SERVICES.md) reports in USD, the site sends EUR, Google Ads reports in UAH. Do not compare or add figures across them without a documented rate and date. Day boundaries differ by system (property time zone, ad-account time zone, UTC in Supabase); line them up before comparing two dates.

---

## Revenue per Visitor by Source

Show this beside conversion rate when comparing acquisition sources:

**Revenue per visitor (RPV) for a source = revenue linked to that source's visitor cohort ÷ unique visitors in that cohort.** Count visitors who did not buy in the denominator. Choose one visitor identity and source rule (for example, first-touch acquisition source), document them, and keep unknown sources visible. Sessions, clicks, and purchasers are different denominators. With zero visitors, report the rate as undefined.

Use a fixed follow-up window such as revenue collected within 30 days of each visitor's first visit. Compare only acquisition cohorts with complete follow-up; show newer cohorts as pending. Join payments once, subtract refunds within the defined window, exclude tax/pass-through amounts consistently, and use one currency or a documented conversion method. State the policy for later refunds. Do not divide all-time customer revenue by this month's new visitors.

| Source (illustrative, same 30-day window) | Visitors | Buyers | Buyer conversion rate | Net revenue | RPV |
|---|---:|---:|---:|---:|---:|
| A | 1,000 | 50 | 5% | $2,500 | $2.50 |
| B | 1,000 | 20 | 2% | $4,000 | $4.00 |

Source B converts fewer visitors but produces more revenue per visitor. RPV equals buyer conversion rate × revenue per buyer for this matched cohort; repeat purchases belong in revenue per buyer, not an assumed single-order value.

**Decision rule:** when conversion rate and RPV disagree, investigate order value, repeat purchases, refunds, and customer mix before favoring the higher conversion rate. Use RPV with acquisition cost per visitor and contribution margin to test a budget change; a higher RPV alone does not imply higher profit or incremental impact. Show cohort counts and uncertainty, especially when a few large buyers dominate. Hand disputes about which touch deserves credit to **attribution**.

Include source, cohort dates, follow-up window, visitors, buyers, conversion rate, revenue, RPV, and acquisition cost in the view. Reconcile summed cohort revenue to the backend total for those same visitors and window; explain exclusions and identity gaps.

---

## What this skill does not do

It does not set up tracking (`ga4-gtm-implementation`, `conversion-tracking-audit`), choose attribution models (`attribution`), or run tests (`ab-testing`, `ab-test-readout`, `statistical-analyst`). It is the standard those outputs are checked against, and `analytics-team-checklist` turns it into the acceptance list.
