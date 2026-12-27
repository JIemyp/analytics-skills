---
name: posthog-experiment-audit
description: "Use when auditing a client's PostHog experiment before anyone reads its result: experiment and flag configuration, release-condition footguns (URL targeting via person property, exact-match on a path fragment), exposure from $feature_flag_called by $feature_flag_response with a chi-square sample-ratio check at p < 0.001, $feature/<flag-key> on downstream events, $identify on cross-domain handoff, ensure_experience_continuity and the common pitfalls. Read-only, through the PostHog API in analytics-connection."
metadata:
  upstream: PostHog/skills skills/team/customer-success/impersonation-toolkit (frontmatter name experiment-audit), Steps 1-7 and Common pitfalls only, MIT, pinned 517f682
---

# PostHog Experiment Audit

Verify that the experiment is actually collecting variant data, that downstream attribution survives the funnel, and that the metrics measure what the owner thinks they measure. Output is a written report in the Handoff task, grouped by the four standard questions.

Removed from the upstream: the impersonation session, the Django-admin steps, the refusal log and debug log plumbing, the redaction script and everything that needed a PostHog tool server. Replaced: the data path is the PostHog API through `scripts/posthog_api.py` in `analytics-connection`, using only its read commands (`get`, `query`); changes go through `analytics-write`.

## Use When

- A PostHog experiment was launched or is about to be read out.
- The numbers look too good, too bad or empty ("0 exposures").
- Before `ab-test-readout` is run on a PostHog export.

## Step 0: confirm scope

Before anything, run `posthog_api.py get /api/projects/@project/` and check that the returned project id and name are this client's project (`POSTHOG_PROJECT_ID` and `POSTHOG_HOST` from the client card, exported as in `analytics-connection`). If the project is not the expected one, or the call fails (auth, name refused by the broker, no network), report `unknown` with the one-line reason and stop. Do not guess findings from prior knowledge, do not write template content without data behind it, and do not hand the owner prompts to paste elsewhere. If an experiment name was given and the list returns no match, do not substitute a similar name: stop and ask.

## Step 1: pull the experiment config

List with `get /api/projects/@project/experiments/` and pull the full record. Capture:

- Status (running / draft / stopped / paused) and start date.
- Linked feature flag key and ID.
- Variants and traffic split. Variant *names* must match what the site's code reads: bucketing bugs are usually case or typo mismatches.
- Holdout, bucketing key (`device_id` vs `user_id`), and `ensure_experience_continuity`.
- Exposure event: default `$feature_flag_called` or a custom event.
- Primary and secondary metrics. Note action IDs, event names, breakdowns, conversion windows, attribution modes.
- Filter test accounts setting.

## Step 2: pull the feature flag config

For the linked flag (`get /api/projects/@project/feature_flags/<id>/`):

- Release conditions: read each one carefully.
- **Watch for two specific footguns**:
  1. **URL targeting via person property** (`$current_url = ...`): uses the *latest URL the person has been seen on*, not the current page. Stale by definition. Always flag as a problem.
  2. **Exact-match on a path fragment**: `$current_url` is captured as the full URL (`https://host/path`). Exact-matching `/path` will never hit.
- Audience filters (desktop-only, geo, cohort). Verify they use person properties or group properties, not URL.
- Rollout percentage and any super-conditions.
- `ensure_experience_continuity` on the flag (this overrides the experiment-level setting).

## Step 3: verify exposure is happening

Pull `$feature_flag_called` events for the flag key since the experiment start date, with the query tool (HogQL SELECT only).

- Total count. If suspiciously low for the time elapsed, dig.
- Break down by `$feature_flag_response`. It should split close to the planned split between the variant names (for example `control` / `test`).
- **Sample ratio check: chi-square against the planned split, alarm at p < 0.001.** Run it from the counts: `python3 "${CLAUDE_PLUGIN_ROOT}/skills/analytics/ab-test-readout/scripts/hypothesis_tester.py" srm --counts control=<n>,test=<n> --expected-split 50/50`. The upstream rule "imbalance exceeds ~5% with non-trivial volume" was replaced because it is wrong in both directions: 50,600 vs 49,400 is only 2.4% off but has p = 0.00015 (a real mismatch it would miss), and 105 vs 95 is 10% off but has p = 0.48 (noise it would flag).
- If `$feature_flag_response` returns `false` for most events, the user isn't being bucketed into the experiment at all: the release condition is rejecting them. This is the most common cause of "experiment shows 0 exposures."
- Spot-check 5 raw event rows. Note the `$current_url`, `$device_type`, `$feature_flag`, `$feature_flag_response`, and `distinct_id` (report the shape, not the id values).

## Step 4: verify downstream attribution

For each metric event (add to cart, begin checkout, purchase):

- Pull sample rows and confirm they carry the `$feature/<flag-key>` property with a real variant value (`control` or `test`), not `false` or missing.
- Action-based metrics: check the action filters. If the variant renders different DOM IDs, the action must match all of them or one variant will artificially show 0 events. Action URL filters should match the production page, not a dev preview.
- Metric scoping: if the metric is too broad (for example "any `$pageview` containing `/checkout`"), it will credit both variants for global traffic regardless of source. Suggest scoping by `$feature/<flag-key>` property or session entry pathname.

## Step 5: verify identity continuity

Cross-host handoff (between two of the client's hosts, or site to a hosted payment or booking page) is where attribution usually dies.

- Pick 5 to 10 users who reached the final funnel step (`purchase`). Pull their event timeline.
- Confirm they have a prior `$feature_flag_called` event with a real variant value.
- Confirm `$identify` fires on the handoff. If users never have an `$identify` event, the anonymous device profile never stitches to the known user, and variant attribution is dead even with a perfectly fired flag.
- Confirm bucketing key + `ensure_experience_continuity` settings together don't cause re-bucketing. `device_id` bucketing without continuity means the same user on a new device looks fresh.

## Step 6: downstream conversion metric

The primary conversion often lives downstream (the confirmed `purchase` and the order ledger, or the accepted lead and the CRM).

- Search the event schema for the expected event name (`purchase`, or `generate_lead` for a lead client; the dataLayer name and the PostHog name should match, see `ga4-gtm-implementation`).
- If it is not present, check the warehouse sources through the API (`get /api/projects/@project/external_data_sources/`).
- Recommend the cleaner path: the client's server side, if it has one, sends the confirmed conversion. Easier than warehouse joins, faster signal, no schema fragility. Any such change is a plan under `analytics-write`.

## Step 7: common pitfalls to call out (regardless of what you found)

The setup almost always has one of these:

- Person-property URL targeting (always wrong for this use case)
- Exact-match operators on full-URL person properties (never hit)
- Action metrics tied to dev URLs/selectors that won't fire on prod
- Global metrics ("any purchase") that credit both variants equally
- Missing `$identify` on the cross-host handoff
- `device_id` bucketing without `ensure_experience_continuity` leading to re-bucketing across sessions
- Default 14-day conversion window too short for downstream conversion events
- Internal/test user filter not configured, so QA traffic skews early days
- Sanity check exposure within 24h of launch: a 50/50 that shows <10 events in a week is a wiring bug, not a power problem

## Output format

Group the report by the four standard questions. Lead with the worst finding. Statuses are `pass`, `fail`, `unknown`, `not_applicable`; no emojis.

```
[Experiment name]: audit findings

[One-paragraph TL;DR of the headline finding. Be direct.]

(a) Does the config look correct?
[Verdict + specific issues with evidence: event counts, sample values, the query and date range]

(b) How to verify attribution (once issues are fixed)
[Concrete steps that can be re-run]

(c) What to change about attribution
[Numbered action list in priority order. Each item specific enough to act on. Each change
is a plan for analytics-write: before, after, undo.]

(d) Common pitfalls to watch for
[Subset of step 7's checklist relevant to this setup.]

Bottom line: [one or two sentences: the single most important fix that unblocks the experiment]
```

## Rules

- **Read-only.** Do not create insights, dashboards, actions, experiments, flags or modify any config. Changing a flag or experiment is a change: `analytics-write`.
- **No prompt-passing.** Do not hand the owner prompts or checklists to run elsewhere in place of the audit. If the audit cannot be done, say `unknown` and why.
- **No fabrication.** If the experiment cannot be found or the data is empty, say so. Do not invent findings to fill the template.
- **Cite real numbers.** Every claim about exposure counts, sample ratios or event volumes must come from a query you ran in this session, with its date range and time zone.
- **Surface ambiguity.** If a setting could be intentional (for example a short conversion window because conversion happens fast), note both interpretations and ask the owner to confirm.
- **No personal data.** Do not copy distinct ids, emails or raw person properties into the report; report shapes and counts. Mask project tokens (`phc_` plus the first four characters).
