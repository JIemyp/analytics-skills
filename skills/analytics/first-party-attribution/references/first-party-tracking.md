# First-Party Attribution: the identity-merge runbook (this fork's adaptation)

How to check and, if the owner approves a change, stitch attribution yourself on a site you control. Adapted from the upstream marketingskills build track; the core method (closing the `identify()` gap so conversions join anonymous browsing history) is adapted from Tessa Kriesel's PostHog attribution approach as credited upstream.

This fork's removals: the third-party booking-tool stitch (a calendar tool example, with its link decorator and webhook handler), the CRM "last mile" step, the B2B account rollup and the other-stack table. The client's facts come from the client card and the live site: the PostHog project (`POSTHOG_PROJECT_ID`), whether events go through a first-party proxy, and which hosts the site has. **Identify by an internal customer id (a UUID), never by an email.** The upstream used the email as the id and put `email` on the person; the rule here is no personal data in properties, so the email-based examples were replaced by the UUID variant. Everything below that changes the live site, the proxy or PostHog is a change: written plan, owner decision, `analytics-write`. Auditing is read-only.

## The one idea

First-party attribution joins **anonymous browsing** to the **eventual conversion**:

```
anonymous visitor          identify() at conversion         breakdown
─────────────────          ────────────────────────         ─────────
distinct_id = anon_uuid    identify(customer_uuid)           conversion event
$initial_utm_source=...  → merges anon history        →     by $initial_utm_source
$initial_referrer=...      into person(customer_uuid)      = "where do customers come from"
```

Everything below serves that join. If `identify()` never fires, every customer looks like they appeared from nowhere — that's *the gap*.

## Step 0 — Audit before you build

The most expensive mistake is rebuilding attribution that already works. Some sites already `identify()` at signup or first purchase and already carry first-touch on person profiles. **Check the live data first:**

- Do person profiles carry `$initial_utm_source` / `$initial_referring_domain`?
- Does a conversion event (`sign_up`, `purchase`) break down *cleanly* by channel, or is everything "Direct"?
- Is identity keyed by **email** or by an internal **UUID**? (This changes every guard below.)
- Does cross-subdomain stitching work (between the client's hosts, if more than one)?

Only instrument the **specific conversions that are genuinely un-joined**. Don't touch what works.

## Step 1 — Identify at each real conversion

At every conversion moment, call `identify()` with a stable id, and set person properties:

```js
// Identify by the internal customer id (a UUID). Never an email, and no email on the person.
export function identifyCustomer(customerId) {
  window.posthog?.identify(customerId);
}
```

With `person_profiles: 'identified_only'`, this is the moment the person is created and their first-touch props are stamped. Fire it on sign-up and on the confirmed purchase — any moment you learn who the anonymous visitor actually is.

## Step 3 — The guardrails (do not skip)

### Anonymity guard — fail closed

Only ever smuggle the *anonymous* id. After `identify()`, the current `distinct_id` becomes the user's email/UUID — leaking that into a third-party URL, or merging on it in the webhook, folds unrelated people together and leaks PII.

With a UUID identity the `@` check is useless: an identified UUID would pass it and leak. Test that the current `distinct_id` still equals the `device_id` (calling `identify()` changes `distinct_id` but leaves `device_id` as it was):

```js
// UUID-identity variant: only anonymous when distinct_id still == device_id.
function isAnonymous(posthog) {
  const did = posthog.get_distinct_id?.();
  const dev = posthog.get_property?.("$device_id");
  if (!did || !dev) return false;   // ambiguous → treat as identified, send nothing
  return did === dev;
}
```

The rule in one line: **when identity is ambiguous, send nothing.** A missing journey is a data gap; a wrong merge is corruption.

### First-touch data quality — the cheapest big win

Redirects overwrite the true first touch, inflating "Direct"/"Referral" and hiding real acquisition. Exclude these from referrer/channel classification (usually a *settings* change in the analytics tool, not code):

- **OAuth / checkout redirects:** `accounts.google.com`, and any hosted payment page the site redirects through
- **Self / subdomain referrals:** the client's own domains
- **Dev/internal traffic:** `localhost`, `127.0.0.1`, test accounts

This is the **highest-trust-per-effort** fix in the whole runbook — no deploy, immediate accuracy gain. Do it first.

### Cross-subdomain stitching

Hosts of one client that a journey crosses must share **one analytics project** and a **cross-subdomain cookie** (PostHog's `cross_subdomain_cookie` default handles subdomains of one registrable domain). Verify the journey survives the handoff, or every signup looks like it started at the app.

**Expect near-zero numbers until the stitch is verified in prod — don't panic.** (Production note from Tessa Kriesel.) Before the cross-subdomain stitch is confirmed live, first-party attribution reads *basically nothing* — journeys break at the handoff and everything looks like direct. It flips from ~0 to real numbers the week the stitch actually ships. Two things get you through that window:

- **A campaign-window heuristic fallback.** When a signup has no linked journey, attribute it to the campaign/channel that was live during its signup window — but only when **date + landing page + active UTMs uniquely narrow it to one source**. With overlapping campaigns, evergreen ads, email sends, branded/direct demand, or a shared landing page, the window can't isolate the cause — mark those `unknown` / low-confidence rather than falsely crediting whatever was live. Used narrowly, it's a real signal while the stitch stabilizes and beats a blank; used bluntly, it manufactures false attribution.
- **Backfill only the pre-stitch records that are actually missing a source.** Many pre-stitch signups already have verified or self-reported attribution — **never overwrite a higher-confidence source with the heuristic.** Backfill only the blanks (campaign-window or self-reported), tag them as such, and keep the heuristic-backfilled history visually separate from verified trends so you don't read a cliff on launch day as a real shift.

Mark these fallback-attributed conversions with a lower-confidence `basis` (label its `basis`) so you never confuse a heuristic guess with a verified journey.

## Step 4 — Report

- **Config check:** many tools default to *last-touch* (PostHog's Marketing Analytics scene does). First-party attribution wants first-touch — build insights on `$initial_*` explicitly, or switch the default.
- **The payoff insight:** conversion event broken down by `$initial_utm_source` / `$initial_referring_domain` — "where does every signup/booking come from."
- **Channel → revenue:** conversion event by channel, joined to revenue/MRR person properties. Note: some tools compute revenue props *at ingest* (person-on-events), so historical events may read 0 — use the persons table for current MRR, or tier by plan.
- **Track your own coverage:** the `journey_linked: false` rate tells you how many conversions bypassed the stitch. Watch it after launch.
- **Store the full touch path, not just `$initial_*`.** (Refinement from Tessa Kriesel.) First-touch alone lets you break conversions down by *first* channel — but it can't run the multi-touch models from the interpretation track (SKILL.md §2: position-based, linear, time-decay). If you also persist the **ordered sequence of touches** per person (channel + timestamp for each, e.g. an events-table query or a `touch_path` array on the person), the build track *feeds* the interpretation track: you can now score the same journey six ways on your own data instead of only reading about the models. This is what makes Pillar A and the build track shake hands — capture first-touch to ship, capture the full path to model.

## Verification checklist (read-only, through the PostHog API in `analytics-connection`)

- A recent `purchase` person has the original `$initial_utm_source` / `$initial_referring_domain`, not the checkout or login host.
- A `purchase` event's person carries one UUID, not an email; no person property holds an email, phone or name.
- The first-touch breakdown of `purchase` is not dominated by "Direct" or by our own hosts (a sign of the redirect and self-referral problem above).
- A journey that started on one of the client's hosts and continued on another keeps one person (same `distinct_id`).
- Any change to make these true is a plan for `analytics-write`, not an edit.
