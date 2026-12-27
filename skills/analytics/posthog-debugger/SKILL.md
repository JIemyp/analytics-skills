---
name: posthog-debugger
description: "Use when checking how PostHog is installed and behaving on a client's page: whether the snippet is present, which api_host it talks to (the client's first-party proxy, if it has one, or PostHog cloud), the masked project token, bundled or global install, which PostHog endpoints the page calls, consent opt-out state and whether tags such as GTM, Meta and TikTok are on the page. Runs with headless Playwright when it exists, otherwise with a plain page fetch plus the PostHog API. Read-only."
metadata:
  upstream: PostHog/skills skills/team/customer-success/posthog-debugger, MIT, pinned 517f682
---

# PostHog Debugger

Inspect and debug the PostHog implementation on a page. Read-only: never modify anything, never submit a form, never place an order.

Changes against the upstream skill (all deliberate):

| Upstream | Here |
|---|---|
| Needs a browser-automation tool server | None of those exist for our agents. The check runs with headless Playwright **if installed** (optional), otherwise with a plain page fetch (`curl` or `scripts/ph_page_check.py`) plus the PostHog API. Without a browser the browser-only checks are `unknown`, never `pass` |
| Always appends `?__posthog_debug=true`, then reports "debug mode is enabled in production" | The check skips that finding when this run added the parameter itself (a self-inflicted false positive). The parameter is optional |
| Any `api_host` is acceptable | The expected `api_host` depends on the client: its first-party proxy host if it has one (read it from the client card, the container or the task), otherwise the cloud host of its project (`POSTHOG_HOST` region). A standard `*.i.posthog.com` host is a finding only when the client is meant to use a proxy |
| Report prints the full project token | Mask it: the first 8 characters and the length |
| Status emojis | Plain statuses: `pass`, `fail`, `unknown`, `not_applicable` |
| Internal fields (`posthog._requestQueue`, `window.__POSTHOG_INSTANCES__`) treated as stable | Unverified in current posthog-js. If absent, the check is `unknown`, never a failure |
| 70-tool detection list | Reduced to a common tag set: GTM, GA4, Meta Pixel, TikTok Pixel, Google Ads tag, consent platform; anything else is reported by host only |

## Use When

- Asked how PostHog is implemented on a client's page, or whether it is tracking. A client without PostHog is `not_applicable`.
- Events are missing in the PostHog project (`POSTHOG_PROJECT_ID` from the client card) and the page side must be ruled in or out.
- Preparing a plan for a PostHog change (the plan goes to `analytics-write`).

## Critical rules

1. Ask for the exact URL if the task did not give one. Public pages only. If a page needs a login, do not log in: say `unknown` for that page.
2. Check several signals: scripts in the HTML, the init call, network requests, the window object. PostHog can be bundled, inline, or loaded by GTM, so a static fetch that finds nothing is `unknown`, not `fail`.
3. Never modify anything. Never send test events to production on your own: that needs the owner's recorded yes (`analytics-write`).
4. Report plainly, with masked tokens and no personal data (do not copy a visitor's distinct id).

## Procedure

### 1. Static check (always possible)

```bash
PD="${CLAUDE_PLUGIN_ROOT}/skills/analytics/posthog-debugger/scripts"
python3 "$PD/ph_page_check.py" --url https://<client domain>/ --expected-host <the client's proxy host, if it has one>
```

It fetches the HTML (a read), finds PostHog script sources, the `posthog.init` token (masked) and `api_host`, the GTM container ids and other tag markers, and compares the `api_host` host with `--expected-host`. Exit 0 no fail, 1 at least one fail, 2 fetch error. `--format json` for a machine copy; `--html-file` analyses a saved page offline.

### 2. Browser check (optional, only if Playwright is installed)

```bash
python3 "$PD/ph_page_check.py" --url https://<client domain>/ --expected-host <host> --browser
```

If `playwright` or a browser is missing the script reports `browser_inspection unknown` and continues. With a browser it loads the page headless, collects the PostHog network hosts (paths `/e/`, `/capture/`, `/s/`, `/flags/`, `/decide/`, `/batch/`, `/array/phc_*`), and runs `scripts/ph_inspect.js` in the page. That script reports whether `posthog` is on `window` (or bundled via `_POSTHOG_REMOTE_CONFIG`), version, masked token, `api_host`, autocapture and pageview settings, opt-out state, and issues:

- PostHog not found / bundled (not an error by itself).
- Multiple instances (only when the internal list is exposed; otherwise `unknown`).
- Not fully initialized; visitor opted out (consent state); autocapture disabled.
- Debug mode enabled by the site in production (skipped when this run added `?__posthog_debug`).

### 3. Interpreting what you see

- **Module loaded is not feature enabled.** A `[PostHog.js] [Surveys] Surveys loaded successfully` line followed by `isSurveysEnabled: false` means the module loaded and the feature is off. Report both columns, not one.
- **Standard hosts:** `us.i.posthog.com` is US cloud, `eu.i.posthog.com` is EU cloud, `app.posthog.com` is legacy (US). A custom domain is a proxy or self-hosted. Where the client is meant to use a proxy, a standard host is a `fail` against the expected host, once that host is known; without a proxy the check is not a fail.
- **Custom proxy detection:** requests with PostHog paths (`/flags/`, `/array/phc_`), `phc_` tokens in request URLs or bodies, PostHog headers.
- **Endpoints:** `/e/` or `/capture/` events; `/s/` session recording; `/flags/` or `/decide/` feature flags; `/batch/` batched events; `/array/phc_*/config.js` remote config (bundled installs).
- **Is it tracking?** Compare the page side with the data side: use `posthog_api.py query` (read-only) in `analytics-connection` to count recent events by name for the project. A page that loads PostHog while the project receives nothing points at the proxy or consent; the reverse points at a tag that fires without the snippet being in the HTML. Label each conclusion a hypothesis until a request or a row confirms it.
- **Consent:** denied consent means PostHog should not capture (or should capture cookieless, per the client's setup, which is `unknown` until read). An opted-out state in a headless visit is not a site defect.

### 4. Common questions

| Question | Do |
|---|---|
| How is PostHog implemented here? | Steps 1 and 2, then the summary below |
| Is tracking working? | Step 1/2 plus the API event counts; report `unknown` for what could not be reached |
| Which events are tracked? | Autocapture setting, network paths, then HogQL counts by event for a date range |
| Is session recording enabled? | `/s/` requests and the recording config |
| Which flags are active? | `get /api/projects/@project/feature_flags/` (names and rollout, no personal data) |
| EU or US cloud? | `api_host` table above |

## Summary format (plain text)

```
PostHog implementation summary: <url>, <date and time zone>

Status: installed / installed (bundled) / not found in HTML / unknown
Implementation type: global window.posthog / bundled / custom proxy / unknown
Configuration:
  version: <v or unknown>
  api_host: <host> (<cloud US | cloud EU | custom proxy | self-hosted | unknown>); expected: <host or unknown>  -> pass|fail|unknown
  project token: <first 8 characters... (N chars)>
  persistence: <localStorage | cookie | memory | unknown>
Features (module loaded -> feature enabled): autocapture, session recording, surveys, heatmaps, feature flags, web vitals
Network activity: events endpoint, recording, flags endpoint
Other tags on the page: GTM <ids>, GA4, Meta Pixel, TikTok Pixel, Google Ads tag, consent platform
Issues found: <list or none>
Not checked: <list; never empty>
```

## Related skills

- `first-party-attribution`: identity merge and first-touch data.
- `posthog-experiment-audit`: flag and experiment wiring.
- `server-side-tracking`: the proxy path behind `api_host`.
- `analytics-connection`: the PostHog API route (this skill only reads; changes go through `analytics-write`).
