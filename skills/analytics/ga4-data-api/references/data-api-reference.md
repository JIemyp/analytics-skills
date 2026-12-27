# GA4 Data API v1beta Reference (request shapes and quotas)

From the SEO department's `ga4-data-api.md` reference (JIemyp/claude-seo, MIT), edited for this fork: the client-library example and the SEO-only dimension list were removed; calls are plain REST through `scripts/google_api.py`. Quota numbers below are from that file and were not re-verified: read the live values from `propertyQuota` (set `returnPropertyQuota: true`).

## Overview

The Google Analytics Data API v1beta provides programmatic access to GA4 report data. Our use is KPI and event-count verification for the client's GA4 property (`GA4_PROPERTY_ID` from the client card).

**Base URL:** `https://analyticsdata.googleapis.com/v1beta`

## Key Methods

| Method | Description |
|--------|-------------|
| `properties.runReport` | Run a standard report |
| `properties.batchRunReports` | Up to 5 reports in one call |
| `properties.runRealtimeReport` | Last 30 minutes of data |
| `properties.getMetadata` | Available dimensions and metrics |
| `properties.checkCompatibility` | Verify dimension/metric combinations |

## runReport Request

```json
{
  "property": "properties/123456789",
  "dimensions": [
    { "name": "date" },
    { "name": "landingPage" }
  ],
  "metrics": [
    { "name": "sessions" },
    { "name": "totalUsers" }
  ],
  "dateRanges": [
    { "startDate": "28daysAgo", "endDate": "yesterday" }
  ],
  "dimensionFilter": {
    "filter": {
      "fieldName": "sessionDefaultChannelGroup",
      "stringFilter": {
        "matchType": "EXACT",
        "value": "Paid Search"
      }
    }
  },
  "orderBys": [
    { "metric": { "metricName": "sessions" }, "desc": true }
  ],
  "limit": 100,
  "returnPropertyQuota": true
}
```

## Dimensions used most

| Dimension | Description |
|-----------|-------------|
| `date` | Date in YYYYMMDD format (property time zone) |
| `eventName` | Name of the event |
| `sessionSource`, `sessionMedium`, `sessionDefaultChannelGroup` | Traffic source, medium, channel grouping |
| `pagePath`, `landingPage`, `fullPageUrl`, `hostName` | Page and host |
| `country`, `deviceCategory` | Audience cuts |
| `transactionId`, `itemName` | Ecommerce (check compatibility first) |

## Metrics used most

| Metric | Description |
|--------|-------------|
| `sessions` | Number of sessions |
| `totalUsers` | Total unique users |
| `newUsers` | First-time users |
| `activeUsers` | Users with engagement |
| `screenPageViews` | Page views |
| `bounceRate` | Bounce rate (0-1, multiply by 100 for %) |
| `averageSessionDuration` | Avg duration in seconds |
| `engagementRate` | Engaged session rate (0-1) |
| `keyEvents` | Key events (replaced the deprecated `conversions`) |
| `purchaseRevenue`, `totalRevenue`, `transactions` | Revenue in the PROPERTY currency, which may differ from what the site sends |
| `eventCount` | Total event count |

## Filter Expressions

### String Filter

```json
{
  "filter": {
    "fieldName": "sessionDefaultChannelGroup",
    "stringFilter": {
      "matchType": "EXACT",
      "value": "Paid Search"
    }
  }
}
```

Match types: `EXACT`, `BEGINS_WITH`, `ENDS_WITH`, `CONTAINS`, `FULL_REGEXP`, `PARTIAL_REGEXP`

### Combining Filters

```json
{
  "andGroup": {
    "expressions": [
      { "filter": { "fieldName": "country", "stringFilter": { "matchType": "EXACT", "value": "US" }}},
      { "filter": { "fieldName": "deviceCategory", "stringFilter": { "matchType": "EXACT", "value": "mobile" }}}
    ]
  }
}
```

Also supports `orGroup` and `notExpression`.

## Date Range Shortcuts

| Value | Meaning |
|-------|---------|
| `today` | Current day |
| `yesterday` | Previous day |
| `NdaysAgo` | N days ago (e.g., `28daysAgo`) |
| `YYYY-MM-DD` | Specific date |

Up to 4 date ranges per request (for period-over-period comparison).

## Token-Based Quotas

| Quota | Limit | Scope |
|-------|-------|-------|
| Daily tokens | 25,000 | Per property per project |
| Hourly tokens | 5,000 | Per property per project |
| Concurrent requests | 10 | Per property per project |
| Hourly tokens (project-wide) | 1,250 | Per project per property per hour |

Set `returnPropertyQuota: true` to monitor consumption. Simple reports cost ~1-10 tokens; complex ones up to ~100.

## Authentication

- Scope: `https://www.googleapis.com/auth/analytics.readonly` (read-only; `scripts/google_api.py` asks for nothing broader).
- The service account needs the **Viewer** role on the property (GA4 Admin, Property Access Management). Whether the account behind `GOOGLE_SERVICE_ACCOUNT_JSON` has it on the property is checked with a single `runReport`: a 403 means it does not, and the answer is `unknown` plus "ask the owner to grant Viewer", never a workaround.
