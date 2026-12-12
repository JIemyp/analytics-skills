## TikTok diagnostic reference (from the upstream other-platforms file; the other platforms were removed)

#### Pixel anatomy
- Global `ttq`; script `analytics.tiktok.com/i18n/pixel/events.js`
- `ttq.load('<id>')`, `ttq.page()`, `ttq.track('SubmitForm'|'Lead'|'Contact')`
- Advanced matching: `ttq.identify({email, phone_number})`

#### Click ID
- `ttclid` → first-party `ttclid` cookie. `_ttp` browser ID. TikTok pixel cookies expire 13 months. ttclid strongest Events API match signal, _ttp second. Same strip risks as fbclid.

#### Failure modes
- **T1. Base code missing / wrong ID** (VERY COMMON)
- **T2. "Code not installed in header"** (COMMON): loads too late, queued events dropped
- **T3. Lead fires at wrong moment / missing params** (COMMON): redirect race, GTM selector issues
- **T4. "First-party cookies not found"** (OCCASIONAL): disabled in pixel settings
- **T5. Advanced Matching format errors** (COMMON): email lowercase, phone E.164, else silently useless
- **T6. Consent/ad-blocker suppression** (VERY COMMON): typically 10–30% loss, depending on audience
- **T7. Dedup misconfigured Pixel vs Events API** (COMMON): dedup on event_id + name within 48h window
- **T8. Events API auth/payload failures** (COMMON): expired token, malformed timestamps, unhashed PII
- **T9. SPA navigation untracked** (COMMON): call ttq.page() on route changes
- **T10. Legacy/misspelled event names** (OCCASIONAL)

#### Events API
Pixel code + self-serve access token . event_id mirrored with pixel; email SHA-256 lowercased; phone SHA-256 E.164; raw IP+UA; ttclid from URL/cookie. Test tooling: TikTok Pixel Helper extension, Test Events tab, Diagnostics tab.


### Meta and TikTok cheatsheet

| | Meta | TikTok |
|---|---|---|
| Script host | connect.facebook.net | analytics.tiktok.com |
| Beacon | facebook.com/tr | analytics.tiktok.com |
| Global | fbq | ttq |
| Click ID to cookie | fbclid to _fbc (90d; ITP 24h/7d) | ttclid to ttclid (13mo) |
| Browser ID | _fbp (90d) | _ttp (13mo) |
| Dedup key | event_name + event_id | event_id + name, 48h window |
| Server-side | CAPI (token, hashed em/ph, event_id) | Events API (token, em/ph, ttclid) |
| Test tool | Test Events + Meta Ads Data Advisor | Test Events + Pixel Helper |

Universal checks every audit: consent banner (accept vs decline test); ad-blocker attrition (measure the account's own gap); redirect-before-beacon race; iframe embeds; SPA routes; missing base tag on the confirmation page; duplicate installs; wrong account or ID; testing hygiene (incognito, real ad clicks, 24h lags).
