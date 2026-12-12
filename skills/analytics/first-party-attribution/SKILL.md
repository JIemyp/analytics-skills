---
name: first-party-attribution
description: "Use when the question is whether GREESPI conversions join back to the anonymous visit that started them in PostHog: the identify gap, first-touch properties ($initial_utm_*, $initial_referrer), the anonymity guard that fails closed, referrer exclusions, cross-subdomain stitching between greespi.com and impact.greespi.com, and how to verify the identity merge from the API. Audit and verification are read-only; any change is a plan under analytics-write."
metadata:
  upstream: coreyhaines31/marketingskills skills/attribution references/first-party-tracking.md (build track), MIT, pinned 64d38bd
  adapted-for: GREESPI Analytics on Handoff
---

# First-Party Attribution (identity merge in PostHog)

First-party attribution is one idea: **join anonymous browsing to the eventual conversion.** A visitor arrives anonymously and gets an anonymous `distinct_id` with first-touch properties stamped on their events. At the conversion (sign-up, confirmed purchase) the site calls `identify()` with a stable id, which merges the anonymous history into a known person. Every conversion can then be broken down by first-touch channel.

The full runbook is `references/first-party-tracking.md`. This skill is the interpretation of it for our stack. The model-level question (which channel deserves credit) is `attribution`.

## Use When

- The first-touch breakdown of purchases looks wrong (mostly "Direct", or our own hosts as the source).
- You need to check that a purchase person joined its anonymous visit.
- Someone proposes to carry an id across a boundary (a redirect, a second host, a hosted page).
- A change to identify calls, referrer exclusions or cookies is being planned.

## The rules

1. **Audit before you build.** Check the live data first (Step 0 in the reference): do person profiles carry `$initial_utm_source` and `$initial_referring_domain`; does `purchase` break down cleanly by channel; is identity keyed by a UUID or by something personal; does the journey survive greespi.com to impact.greespi.com. Only the specific conversions that are genuinely un-joined need work.
2. **When identity is ambiguous, send nothing.** Quote: "when identity is ambiguous, send nothing. A missing journey is a data gap; a wrong merge is corruption." Only ever carry the anonymous id across a boundary, never the identified one. Our identity is a UUID, so test that the current `distinct_id` still equals `$device_id` instead of looking for an `@`.
3. **No personal data.** Identify by an internal customer UUID. No email, phone or name as `distinct_id` or as a person property. (The upstream used the email; GREESPI does not.)
4. **First-touch data quality is the cheapest big win.** Redirects overwrite the true first touch and inflate "Direct" and "Referral". Exclude OAuth and payment redirect hosts and our own hosts (greespi.com, impact.greespi.com) from referrer classification. That is a PostHog project setting change: a plan under `analytics-write`.
5. **Expect near-zero numbers until the stitch is verified.** Before the cross-subdomain stitch is confirmed, first-party attribution reads almost nothing. Never overwrite a higher-confidence source with a heuristic; label fallbacks with a lower-confidence basis.
6. **Config check.** Many tools default to last-touch. First-party attribution wants first-touch: build the insight on `$initial_*` explicitly.
7. **Label what you did not check.** The key facts (is `$identify` called at purchase; does the proxy preserve `$anon_distinct_id`) are `unknown` until read from the API or the proxy payloads.

## How to check (read-only)

Use the PostHog read route in `analytics-connection` (`scripts/posthog_api.py`, HogQL `SELECT` only). Examples of the questions, each with its date range and time zone:

- `purchase` events per `properties.$initial_utm_source` for the last closed 30 days.
- Share of `purchase` persons whose `$initial_referring_domain` is one of our own hosts.
- Count of persons whose properties contain an email-shaped value (it must be 0; if not, report it, do not delete it).

The verification checklist is at the end of `references/first-party-tracking.md`.

## Related skills

- `attribution`: which touch gets credit, the readout format.
- `posthog-debugger`: the page-side check of the PostHog snippet and the proxy host.
- `analytics-write`, `analytics-connection`.
