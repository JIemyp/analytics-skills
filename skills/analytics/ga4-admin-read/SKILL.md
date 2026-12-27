---
name: ga4-admin-read
description: "Use when you need to read how a client's GA4 property is configured, without changing it: account and property summaries, key events, custom dimensions and metrics, data retention, data streams, Google Ads and other product links, and the account change history. Read-only REST calls through the broker. Use it to confirm a tracking change took effect or to find who changed what and when. Never for changes."
license: Apache-2.0
metadata:
  upstream: google/skills skills/analytics/google-analytics-admin-api-basics (Apache-2.0, 28e9c53), read-only calls only
---

# GA4 Admin API, read only

Derived from `google/skills` (Apache License 2.0). Changed from the upstream: **every write use case was removed** (creating or editing properties, conversion events, key events, custom definitions, data streams, Measurement Protocol secrets, links, access bindings, user-deletion requests), together with the cloud-CLI enable and login steps, the elevated edit scope, and the client-library guides. What is left is the read side. See `THIRD_PARTY_NOTICES.md`.

Any change to GA4 is a change: a written plan with before, after and undo, an owner decision recorded in the Handoff task, and execution only after his yes (`analytics-write`). This skill cannot do it: the helper requests a read-only scope and refuses every non-read method.

## Use When

- Confirming what the property currently has: key events, custom dimensions, retention, streams, links.
- Verifying that an approved change took effect (read the state back and compare with the plan's "after").
- Finding out who changed a setting and when (change history).

## Commands

```bash
GA="${CLAUDE_PLUGIN_ROOT}/skills/analytics/ga4-data-api/scripts/google_api.py"
B=https://analyticsadmin.googleapis.com/v1beta
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON -- python3 "$GA" get "$B/accountSummaries"
# property id from the client card; this export and the calls below go in one shell call
export GA4_PROPERTY_ID="<from the client card>"
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 "$GA" get "$B/properties/{GA4_PROPERTY_ID}"
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 "$GA" get "$B/properties/{GA4_PROPERTY_ID}/keyEvents"
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 "$GA" get "$B/properties/{GA4_PROPERTY_ID}/customDimensions"
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 "$GA" get "$B/properties/{GA4_PROPERTY_ID}/customMetrics"
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 "$GA" get "$B/properties/{GA4_PROPERTY_ID}/dataRetentionSettings"
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 "$GA" get "$B/properties/{GA4_PROPERTY_ID}/dataStreams"
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 "$GA" get "$B/properties/{GA4_PROPERTY_ID}/googleAdsLinks"
# change history: POST of a SEARCH (a read), account id from accountSummaries
handoff-with GOOGLE_SERVICE_ACCOUNT_JSON -- python3 "$GA" post "$B/accounts/<ACCOUNT_ID>:searchChangeHistoryEvents" --body /absolute/path/search.json
```

Exit codes: 0 ok, 1 config, 2 API error, 3 refused. If a call is refused or returns 403 (no access for this account), report `unknown` with the call named; do not try another credential.

## What is readable (read-only use cases from the upstream list)

- Account summaries (accounts and their child properties).
- Property settings, including display name, time zone and currency (check the name against the client card first).
- Data retention settings (event data: 2 months by default, 14 months at most on a standard property).
- Key events (the API name for what used to be called conversion events; the old conversion-events methods are deprecated).
- Custom dimensions and custom metrics (scope, parameter name).
- Data streams and their measurement ids (not the Measurement Protocol secrets: do not read or print secrets).
- Google Ads links and other product links.
- Account change history (who, when, what).
- v1alpha-only read areas (audiences, channel groups, calculated metrics, event create rules, BigQuery links, access bindings) exist on the alpha surface; use them only when a task needs one and say the surface is alpha.

## Rules

1. Read, then record: put the JSON you read (with its date) in the task. A claim about configuration that has no read behind it is `unknown`.
2. Never print, store or paste a Measurement Protocol secret, an access binding email list or a service-account key.
3. A discrepancy between the plan's "after" and what you read is a finding; do not fix it. Report it.
4. The Admin API has its own quotas; do not loop. One read per question.

## Related skills

- `ga4-data-api`: report data and the shared helper script.
- `ga4-gtm-implementation`: what the configuration should be.
- `analytics-write`: the only route for changes.
