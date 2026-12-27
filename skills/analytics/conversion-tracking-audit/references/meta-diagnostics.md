## Meta diagnostic reference (Part B of the upstream)

The dedup contract: ONE `event_id` created at the dataLayer push, copied unchanged by the GTM pixel tag (`eventID`) and by whatever server side sends the CAPI event (no CAPI: `not_applicable`). Meta deduplicates on `event_name` + `event_id` only. Meta Pixel and CAPI fire only with the consent rules in place.

**Reading the Diagnostics tab.** Meta surfaces problems here that neither Overview nor Test
Events will show. Two behaviours worth knowing before interpreting what a user reports:

- **Issues age out of view.** If Meta does not re-detect an issue the next day it moves from
  **Active** to **Previously detected**. So "the diagnostics tab is clean" does not mean the
  problem is fixed, it may mean it simply was not seen again yet. Ask them to check
  Previously detected too.
- **Deduplication fails on formatting, not just on missing IDs.** The browser sending
  `ord-123` while the server sends `ord_123` is a mismatch, and so is a case difference. The
  symptom is doubled conversions with both sources apparently configured correctly, which
  reads as an implementation success right up until the numbers are wrong.

### Pixel anatomy
- Script src: `connect.facebook.net/en_US/fbevents.js`
- Init: `fbq('init', '<15-16 digit id>')`; advanced matching adds `{em:..., ph:...}` second arg
- Events: `fbq('track', 'Lead')` standard; `fbq('trackCustom', 'X')`; dedup-ready adds 4th arg `{eventID: '...'}`
- Noscript: `facebook.com/tr?id=<pixel>&ev=PageView&noscript=1`
- Ground truth: 2xx request to `facebook.com/tr/?id=<pixel>&ev=<event>`
- Console: `typeof fbq === 'function'`

### Click ID lifecycle
- `?fbclid=` appended to every ad click → pixel writes first-party cookie `_fbc` = `fb.1.<timestampMs>.<fbclid>` (90d nominal). Only created if pixel loads on the landing page with fbclid present.
- `_fbp` = browser ID cookie, set on first visit (90d).
- Chain breakers: Safari ITP caps JS cookies to 7 days, and 24 HOURS on URLs carrying known tracking params like fbclid; ad blockers strip fbclid; redirect chains drop query params; consent banners blocking the pixel on landing = no _fbc ever.
- Lost _fbc = conversion arrives unattributed → shows as organic; ROAS underreports.

### Failure modes
- **M1. Base code missing/not loading** (VERY COMMON): no activity in Events Manager. Check DOM for `fbq`/`connect.facebook.net`; Network for `/tr`.
- **M2. Wrong pixel ID / wrong Business Manager** (COMMON): pixel fires into someone else's dataset (old agency). Compare `/tr?id=` against Events Manager > Data Sources.
- **M3. CMP blocking the pixel** (VERY COMMON EU/UK): works when you test (you accepted), production volume a fraction of traffic. Test incognito without accepting.
- **M4. Event never fires on the confirmed moment** (VERY COMMON for lead-type events; for purchases check the push): (a) only base code installed, no Lead call; (b) fires on click but page redirects before /tr completes; (c) iframe embeds - submission happens on third-party domain; (d) GTM trigger tied to changed CSS selector; (e) SPA/multi-step, thank-you is a route change.
- **M5. New custom events "Blocked by Meta"** (OCCASIONAL): first-seen custom event names parked as blocked until owner approves. Events Manager > Settings > Manage Event Blocking. ~20 min to activate after unblocking.
- **M6. Duplicate events** (VERY COMMON): two installs (theme+GTM+plugin); click AND thank-you both firing; Pixel + CAPI without matching event_id. Meta dedups on event_name + event_id ONLY. Case mismatch ("lead" vs "Lead"), regenerated IDs, reused IDs all break dedup. Healthy pair shows one row marked "Deduplicated" in Test Events.
- **M7. CAPI arrives but low Event Match Quality** (VERY COMMON): EMQ 1-10; drivers in order: hashed email, hashed phone (E.164), fbc, fbp, IP+UA, name/zip, external_id. PII must be SHA-256 after normalization (lowercase, trimmed). Missing phone or unforwarded _fbp/_fbc tanks it. Check event card > View Details; allow 24-48h after changes. Report the score. EMQ of 6 or more is the target for events carried by CAPI (practitioner threshold); 3 to 5 is expected for browser-only events. Both numbers are practitioner thresholds, not Meta rules.
- **M8. CAPI plumbing failures** (COMMON): expired token, wrong dataset ID, event_time >7 days old rejected (physical-store events up to 62 days), missing action_source, no user_data at all. Use Test Events with test_event_code.
- **M9. Meta Ads Data Advisor warnings**: "did not load" = fbevents.js blocked; "activated multiple times" = duplicate; "took too long" = lost on redirect; "new domain sending data" = hijacked pixel (fix with Traffic Permissions).
- **M10. Browser/device attrition** (STRUCTURAL): typically 10–30% below the form backend depending on audience; iOS worst. The core CAPI argument.
- **M11. iOS14/AEM legacy** (mostly resolved): 8-event cap + domain verification requirement dropped (announced May 2023); the AEM tab left Events Manager around mid-2025. Residual: modeled/delayed iOS conversions.
- **M12. Custom event not selectable in Ads Manager** (OCCASIONAL): custom names need a custom conversion wrapper to optimize on. Prefer the standard event (`Purchase`).

### Meta CAPI requirements
Meta's standalone Offline Conversions API shut down on 14 May 2025; offline and CRM events now go through the Conversions API with an `action_source`.

Dataset ID + access token (Events Manager > Settings), POST to `graph.facebook.com/v*/{dataset_id}/events`. Needs event_name, event_time (≤7d), action_source, event_id (dedup), user_data with ≥1 identifier (email/phone SHA-256 lowercased/trimmed; fbp/fbc/IP/UA raw). SMB difficulty: server code or paid intermediary, event_id coordination, hashing rules, token management, dedup verification.

### Test tooling
Test Events (browser + server via test_event_code, shows dedup status), Meta Ads Data Advisor extension, Events Manager Diagnostics tab.
