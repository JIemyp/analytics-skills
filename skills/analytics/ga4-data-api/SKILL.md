---
name: ga4-data-api
description: "Use when you need GA4 numbers for a client (the property in `GA4_PROPERTY_ID`, from the client card): KPI and channel reports, event counts to verify that tracking arrives, purchases, leads and revenue by day, checking that a dimension and metric can be queried together. Read-only REST calls through the broker with a service account, no cloud CLI and no client library. Covers request shape, getMetadata, checkCompatibility, pagination, thresholding and (other) rows, property time zone and currency, and quota."
license: Apache-2.0
metadata:
  upstream: google/skills skills/analytics/google-analytics-data-api-basics (Apache-2.0, 28e9c53), merged with the authentication convention and quota notes of JIemyp/claude-seo seo-google (MIT, b722207)
---

# GA4 Data API (read-only)

Derived from `google/skills` (Apache License 2.0). Changed from the upstream: the cloud-CLI enable and interactive-login steps, the client-library install guides and the language references were removed; a read-only REST helper was added; the "enable the API" step is not an agent action (it is a change to a Cloud project: raise it as a plan under `analytics-write` if a call says the API is disabled). See `THIRD_PARTY_NOTICES.md`.

## Use When

- A report needs KPI numbers from GA4: sessions, users, key events, purchases, revenue, by date, channel, page or event.
- A tracking change must be verified by event counts (did `purchase` or `generate_lead` arrive, how many, since when).
- You need to check that a dimension and a metric can be used together before building a report.

Not for GA4 configuration (use `ga4-admin-read`), and never for changes.

## The command

```bash
GA="${CLAUDE_PLUGIN_ROOT}/skills/analytics/ga4-data-api/scripts/google_api.py"
export GA4_PROPERTY_ID="<from the client card>"; handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 "$GA" post \
  'https://analyticsdata.googleapis.com/v1beta/properties/{GA4_PROPERTY_ID}:runReport' --body /absolute/path/request.json
```

- `GOOGLE_SERVICE_ACCOUNT_JSON` is the service-account JSON content from the broker. Never print it, never write it to a file, never paste it. `GA4_PROPERTY_ID` is the client's property id, taken from the client card and exported in the same shell call (`analytics-connection`); `google_api.py` replaces the `{GA4_PROPERTY_ID}` placeholder in a URL with it and exits 1 if it is missing.
- The helper signs a token with the **read-only** scope only, reaches only the Google analytics and Tag Manager hosts, and refuses every POST that is not a report or read-search method (exit 3, `REFUSED`). Exit codes: 0 ok, 1 config, 2 API error, 3 refused. `--dry-run` shows the request without a credential.
- If the broker refuses the name or the call returns 403 (the account has no Viewer role on the property), report the check as `unknown`, name what was refused, and ask the owner. Do not try another credential.

## A report request

The example counts `purchase`; for a lead client filter on `generate_lead`.

```json
{
  "dimensions": [{"name": "date"}, {"name": "eventName"}],
  "metrics": [{"name": "eventCount"}],
  "dateRanges": [{"startDate": "2026-12-01", "endDate": "2026-12-10"}],
  "dimensionFilter": {"filter": {"fieldName": "eventName", "stringFilter": {"matchType": "EXACT", "value": "purchase"}}},
  "orderBys": [{"dimension": {"dimensionName": "date"}}],
  "limit": 1000,
  "returnPropertyQuota": true
}
```

Use valid API names from the [Data API schema](https://developers.google.com/analytics/devguides/reporting/data/v1/api-schema). Commonly used dimensions: `date` (YYYYMMDD), `eventName`, `city`, `country`, `deviceCategory`, `pageTitle`, `sessionSource`, `sessionMedium`, `sessionDefaultChannelGroup`. Commonly used metrics: `activeUsers`, `eventCount`, `sessions`, `screenPageViews`, `totalRevenue`, `keyEvents`. Always prefer `v1beta`. More request shapes, filters and the quota table are in `references/data-api-reference.md`.

Check a combination before building on it: `POST .../properties/{GA4_PROPERTY_ID}:checkCompatibility` with `dimensions` and `metrics`; see the schema with `GET .../v1beta/properties/{GA4_PROPERTY_ID}/metadata`. Some dimensions and metrics cannot be queried together (an `INVALID_ARGUMENT` error about incompatible fields is the sign); an example is `itemName` with some session-scoped metrics.

## Accuracy rules (the upstream skill says nothing on these)

1. **Pagination.** A response has `rowCount` (total) and returns at most `limit` rows. If `rowCount` is larger than the rows you received, page with `offset`, or the totals you add up are partial.
2. **Totals from a separate query.** Compute a site-wide total with a query that has no dimensions (or read `totals`/`metricAggregations`), not by summing a dimensioned report: thresholding and `(other)` rows can drop or fold rows.
3. **Thresholding and `(other)`.** Low-volume rows may be withheld or folded into `(other)`. If `(other)` or `(not set)` is a visible share of a row set, say so next to the number.
4. **Time zone and currency are the property's.** `date` follows the property time zone. Revenue is in the property currency, which may differ from the site's and the ad account's: say which one a number is in and never compare across them without a documented rate.
5. **Lag.** Data for the last day or two can still change. Use closed days (the last 3 days are provisional; see `tracking-discrepancies`).
6. **Quota.** Set `returnPropertyQuota: true` and read the returned quota at run time. The numbers in the reference file are from a second-hand note and were not verified.
7. **Sampling and PII.** Do not request user-level or personal data; `userId`-like dimensions are not for reports.
8. **Every number you report carries**: the property id, the request (or its saved JSON), the date range, the time zone, the currency.

## Related skills

- `ga4-admin-read`: key events, custom definitions, retention, links, change history (read-only).
- `ga4-gtm-implementation`: event names and the dataLayer contract.
- `tracking-discrepancies`, `analytics-principles`, `analytics-connection`.
