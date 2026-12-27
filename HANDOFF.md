# Handoff adaptation

Analytics skills for the Handoff agent platform, for a company with several clients (stack and account ids come from each client card). Not a fork of one repository: skills were imported from six projects (list and pinned commits in THIRD_PARTY_NOTICES.md), adapted, and three department-wide skills were written on the pattern of the Google Ads fork (`google-ads-connection`, `google-ads-write`, `google-ads-team-checklist`). Only `skills/analytics/` exists. Upstream credit stays in THIRD_PARTY_NOTICES.md and, for the Commons Clause material, in the `LICENSE` file of each derived folder.

## Setup command

None. Every script is Python 3.9 standard library only, and nothing needs installing. Two optional runtime dependencies are used when present and reported `unknown` when absent: the `psql` binary (`pg_read_export.py`) and headless Playwright (`ph_page_check.py --browser`). `google_api.py` signs its token with google-auth if importable, otherwise with the `openssl` binary.

## Secrets (names only; values are injected per command by `handoff-with`)

Account ids (`GA4_PROPERTY_ID`, `POSTHOG_PROJECT_ID`, `POSTHOG_HOST`, `GOOGLE_ADS_CUSTOMER_ID`, GTM container) are not stored secrets: they come from the client card and are passed as `export NAME="<from the client card>"; handoff-with <keys and names> -- ...` in one shell call.

Whether the broker holds each name is `unknown` until a first call. If the broker refuses a name, the agent reports the check as `unknown`, names the refused secret and stops; it never tries another credential.

| Names | Use | Script |
|---|---|---|
| `GOOGLE_SERVICE_ACCOUNT_JSON` | GA4 Data and Admin API reads, GTM API read. JSON content, not a path | `ga4-data-api/scripts/google_api.py` |
| the secret named in the client card | That client's database, read-only use (`--env NAME`, required); always `set default_transaction_read_only = on`. `SUPABASE_DATABASE_URL` is the agency's own database, never a client's | `analytics-connection/scripts/pg_read_export.py` |
| `AGENCY_ADS_SERVICE_ACCOUNT_JSON,AGENCY_ADS_DEVELOPER_TOKEN,GOOGLE_ADS_CUSTOMER_ID` | Google Ads reads (the Google Ads department's `gads` tool) | not in this repository |
| `POSTHOG_PERSONAL_API_KEY`, `POSTHOG_PROJECT_ID`, `POSTHOG_HOST` | PostHog API reads. Exact casing may differ from these names. `POSTHOG_HOST` is the API host, not the ingestion proxy. Another key secret: `--key-env NAME` | `analytics-connection/scripts/posthog_api.py` |

## Helper scripts and exit codes

| Script | Allows | Refuses (exit 3) |
|---|---|---|
| `google_api.py get|post|check` | GET on three Google hosts; POST only for `runReport`, `batchRunReports`, `runRealtimeReport`, `checkCompatibility`, pivot reports, `runAccessReport`, `searchChangeHistoryEvents`. Read-only scopes only | any other host or POST; PUT, PATCH, DELETE do not exist |
| `posthog_api.py get|query` | GET under `/api/projects/<configured id>/`; one HogQL SELECT or WITH statement | other paths, other projects, writes, semicolons |
| `pg_read_export.py` | one SELECT or WITH statement, exported to CSV by `psql` after `set default_transaction_read_only = on` | write or session keywords, semicolons, backslash commands |
| `ph_page_check.py` | a plain page fetch; optional Playwright | (read only by construction) |

Exit codes: 0 ok, 1 config or usage (missing secret, missing `psql`), 2 API, network or `psql` error, 3 refused. `ph_page_check.py`: 0 no fail, 1 a `fail` found, 2 page not fetched. Every script has `--dry-run` or an offline mode and never prints a secret.

## What a "recorded owner decision" means here

`analytics-write` mirrors `google-ads-write`: plan (before, after, undo, effect, risk) in the task, owner decision in Handoff quoted in the task, execution only after that yes, drift check against BEFORE, read-back with a status per item (`verified`, `failed`, `partial`, `unknown`). Differences from the Ads pattern: there is no hash-checked CLI for GTM or GA4 (the credential is used read-only), so execution is by the owner from exact steps unless he records a write credential in the decision; GTM is built in a workspace and published only after the yes for the publish; Google Ads changes go to the Google Ads department's own `google-ads-write`.

## Changes

| Where | What | Why |
|---|---|---|
| all imported skills | Product-marketing lookups, tool and MCP tables, vendor promotion, external install-contract fetches removed; commands rewritten to the broker; `description` says when to use the skill | Common stripping, report section 3 |
| `ga4-gtm-implementation` | Six outdated items fixed: "conversion" to "key event", "GA4 Configuration" to "Google tag", two to four consent parameters, "Similar audiences" removed, retention scoped to standard properties, custom ecommerce event names dropped; currency in examples read from the client; `event_id` created once at the dataLayer push and copied by the pixel tag | Report 2.1; the upstream Meta template made a random id inside the tag, which no server can match |
| `conversion-tracking-audit` | Rules, audit playbook, Google Ads and Meta diagnostics, TikTok part, shared ecommerce mechanics, detection and verification; real test conversions and GTM publishing need the owner's yes; container read through the API | Report 3.2 |
| `server-side-tracking` | CA checklist and event contract, MS dedup facts for Meta and TikTok | Report 2.5 |
| `attribution`, `first-party-attribution` | Interpretation and build tracks split; CA comparability gate and Meta view-through check; identity by UUID, not email | Report 2.6, 2.1 |
| `ab-testing`, `ab-test-readout`, `statistical-analyst`, `posthog-experiment-audit` | SRM added to planning; chi-square p < 0.001 everywhere; the unadjusted-interval and Cohen-label bugs fixed; `srm` command | Report 2.7 |
| `data-analyst` | Cohort and growth SQL fixed; closed-cohort rule; two f-string syntax errors fixed (Python 3.9) | Report 2.8, 0.3 |
| `product-analytics` | E-commerce and lead-generation event catalog and North Star candidates; auditor only on first-party names | Report 2.9 |
| `posthog-debugger` | No tool server; Playwright optional; debug false positive fixed; token masked; expected proxy host where there is one; no emojis | Report 2.10 |
| `ga4-data-api`, `ga4-admin-read` | Cloud-CLI steps, edit scope, all writes and client-library guides removed; read-only REST helper; pagination, thresholding, time zone and currency rules | Report 2.2 |
| `analytics-connection`, `analytics-write`, `analytics-team-checklist` | New | Report 3 |
| multi-client adaptation | Stack and ids from the client card and the live site, every part optional; lead-generation parts; `--env` (required) and `--key-env` | One department serves many clients |
| `tests/`, `scripts/validate-skills.sh` | New | Verification |

## Not applied or still open

See the final report of the build (also summarized in tests/RESULTS.md): items that could not be verified here are `unknown` in the skills, not guessed.

- The `psql` binary and Playwright on the agent runtime, GTM read access to each client's container, Viewer on each client's GA4 property for the account behind `GOOGLE_SERVICE_ACCOUNT_JSON`, a read-only PostHog key, and the exact secret names are `unknown` until a first run.
- For each client: how a server side (if any) forms `event_id`, whether the GTM Meta and TikTok tags reuse it, and whether a GA4-imported and a native Ads conversion are both Primary are `unknown` until read; the skills say how.
- No proxy host is recorded here; `posthog-debugger` takes it as `--expected-host`.

## Merging upstream later

Pinned commits are in THIRD_PARTY_NOTICES.md (`64d38bd` marketingskills, `660b533` claude-ads, `8af464d` borghei, `28e9c53` google/skills, `517f682` PostHog/skills, `b722207` claude-seo). To update a source: diff its pinned commit against the new one for the paths in the "Used in" column, re-apply the stripping, and re-run both checks (`unittest` and `validate-skills.sh`). Re-check after any update: the two f-string cases and any new 3.10+ syntax (the suite parses every file on 3.9), the SQL examples against the linter, the GA4 names (key event, Google tag, four consent parameters), the Meta dedup rule text, and that no tool-server or cloud-CLI instruction came back. The Commons Clause `LICENSE` must stay in every borghei-derived folder.
