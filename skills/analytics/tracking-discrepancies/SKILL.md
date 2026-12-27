---
name: tracking-discrepancies
description: "Use when two numbers for a client disagree: GA4 vs Google Ads, Meta or TikTok vs Google, a platform vs the client's own raw record (order ledger, CRM, form submissions, event store), or when setting expectations at the end of a tracking change. Says which gaps are normal (10 to 30 percent Ads vs GA4), which need investigation (over 40 percent, a direction flip, a sudden change, a platform reading zero), why they happen, and the refund asymmetry between Google Ads, GA4 and Meta."
metadata:
  upstream: coreyhaines31/marketingskills skills/conversion-tracking references/discrepancies.md, MIT, pinned fcf1c83 (vendor claims removed)
  note: client-agnostic, the stack comes from the client card
---

# Tracking Discrepancies

Why GA4, Google Ads, Meta, TikTok, PostHog and the client's own raw record never match, how big a gap is normal, and what to do before calling a gap a bug. The full reference is `references/discrepancies.md`; load it for any discrepancy question.

## Use When

- Someone says "GA4 and Google Ads don't match" or "Meta says more than Google".
- A platform reads zero, or a gap changed suddenly.
- You are setting expectations at the end of a tracking change.
- A report quotes two platforms side by side and someone wants to add them.

## The verdict rules (apply before reporting anything)

- **10-30% Ads-vs-GA4 gap is normal.** Investigate when: gap >40%, direction flips, gap changes suddenly, or one platform reads zero.
- GA4 and Google Ads never match. Reasons a perfect setup still diverges: click-date vs conversion-date bookkeeping, attribution model scope, view-through and cross-device, counting rules (Every vs One), separate consent modeling, processing lag, time zone and currency.
- **Recent data lies.** Conversions post against click dates and lag; never judge the last three days of anything. Three days is the minimum when lag is unknown; use the account's own lag data when it exists (the Google Ads department reads `conversion_lag_bucket`), and treat seven days as the safer default when the lag is unknown, saying that you chose it.
- **Thresholds trigger triage, not verdicts.** Before comparing two numbers, line up the conversion action, date basis, time zone, attribution window, currency and campaign scope. Site, GA4 property and ad account may use different currencies: a currency mismatch is a gap that is not a bug.
- **A GA4 key event imported into Google Ads AND the native Ads tag both Primary for the same purchase can double count (up to 2x).** Report it with the evidence (order ids, a test purchase). Which one to demote is an owner decision; the change belongs to the Google Ads department after his recorded yes (`analytics-write`). The upstream default is to keep the native tag Primary (faster, supports enhanced conversions and view-through) and make the import Secondary.
- Meta max window is 7-day click and 1-day view; Google Ads is 1 to 90 days click (default 30). A day-10 purchase exists for Google and not for Meta. Never add them (see `attribution`, comparability gate).
- **Refund asymmetry.** Google Ads supports conversion adjustments (restate, retract). GA4 has a `refund` event keyed on `transaction_id`. Meta documents no refund mechanism. A store that adjusts one and not the other shows structurally higher Meta ROAS, and on any high-return store every platform's ROAS is overstated by roughly the refund rate. "Are refunds adjusted anywhere?" is an audit question.
- Consent: a hard-blocking banner or a broken Consent Mode v2 (missing `ad_user_data` / `ad_personalization`) can collapse Ads conversions while clicks continue. Consent denial is not recovered by server-side sending and must not be.

## What to reconcile with

The client's own raw record where it exists: order ledger for a shop; CRM, form submissions table or call log for lead generation; an event store if the client has one. Without it, say so: the source of truth is `unknown` until the owner names it. A lead business compares leads received and leads accepted (qualified) separately; a click on a phone or WhatsApp link is not a call or a message received.

## Output format for a discrepancy finding

```markdown
**Gap:** <platform A figure> vs <platform B figure>, <date range>, <time zone>, <currency>
**Same definition?** conversion action / window / counting / currency: <yes or what differs>
**Within the normal band?** <yes: 10-30% / no: why>
**Observed:** <what you saw, with the query or screen>
**Hypothesis (consistent with):** <mechanism> ; **would confirm:** <check>
**What I could not check:** <list, never empty>
```

## Related skills

- `attribution`: never sum across platforms; one source of truth.
- `conversion-tracking-audit`: how to audit when the gap is outside the band.
- `analytics-principles`: observed vs hypothesis, matching windows.
