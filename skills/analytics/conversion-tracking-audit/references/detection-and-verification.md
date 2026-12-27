# Detection and verification: static signatures, dynamic checks, codebase greps

Extract (sections B, C, D and the ecommerce moment) of the upstream conversion-moments reference. The per-tool form catalog, the shipped detector snippets and the rows for ad platforms we do not run were removed.

### B. Static detection signatures (grep fetched HTML + inline JS)

| Technology | Grep for | Notes |
|---|---|---|
| gtag.js | `googletagmanager.com/gtag/js?id=` ; `gtag('config'` ; `window.dataLayer` | `G-` GA4 only, `AW-` Google Ads. Cookies: _ga, _gcl_au, _gcl_aw |
| Google Ads conversion | `AW-` ; `gtag('event', 'conversion'` ; `'send_to': 'AW-` | AW- config with NO send_to event anywhere = remarketing only; conversion may exist only in GTM |
| GTM | `GTM-` ; `googletagmanager.com/gtm.js?id=` ; noscript `ns.html?id=` | GTM present ≠ conversion tag present (see B.2) |
| Meta Pixel | `connect.facebook.net/en_US/fbevents.js` ; `fbq('init'` ; `fbq('track'` ; `facebook.com/tr?id=` | Only Lead/custom events = conversions; bare PageView isn't. Cookies _fbp, _fbc |
| TikTok | `analytics.tiktok.com/i18n/pixel/events.js` ; `ttq.load(` ; `ttq.track(` | Cookie _ttp |
| Cookiebot | `consent.cookiebot.com/uc.js` ; `data-cbid=` | CMPs may block tags pre-consent |
| OneTrust | `cdn.cookielaw.org` ; `otSDKStub.js` ; `OptanonWrapper` | Cookie OptanonConsent |
| CookieYes | `cdn-cookieyes.com/client_data/` | |
| Other CMPs | `app.usercentrics.eu` ; `cmp.osano.com` ; `app.termly.io/embed` ; `complianz` ; `klaro` | |
| Consent Mode | `gtag('consent', 'default'` ; `'ad_storage'` | denied default + no CMP wiring = silent loss |
| sGTM (server-side GTM) | `gtm.js`/`/gtag/js` loaded from NON-Google domain (a first-party subdomain); `server_container_url` ; `transport_url` ; custom loader = own-domain script with randomized path (a first-party proxy, if the client has one: confirm its host from the page, do not assume) | Runtime cookie FPID = strong sGTM signal; GA hits to `<subdomain>/g/collect` |
| Other analytics | `cdn.segment.com` ; `plausible.io/js` ; `posthog` ; `static.hotjar.com` ; `clarity.ms/tag` | Context |
| Attribution capture | hidden inputs named `utm_source`/`gclid` in forms; third-party attribution-capture scripts | Attribution-capture attempt |

#### B.1 What static fetch CANNOT tell you
1. Whether events actually fire on submit (wiring, races, JS errors)
2. Whether consent banner blocks tags for unconsented users
3. What's inside GTM - until you fetch the container (B.2)
4. Tags injected server-side per page (fetch /thank-you variants too)
5. Server-side conversions (CAPI, offline uploads) - invisible; look for sGTM signals or ask for codebase

#### B.2 Reading the GTM container WITHOUT account access
The container is a public JS file: fetch `https://www.googletagmanager.com/gtm.js?id=GTM-XXXXXXX`. It embeds `{"resource":{"macros":[...], "tags":[...], "predicates":[...], "rules":[...]}}` - the full config. Greps:
- `"function":"__awct"` → Google Ads conversion tag EXISTS; nearby `vtp_conversionId`/`vtp_conversionLabel` = exact AW-id/label
- `__gaawe` GA4 event tag; `__gaawc`/`__googtag` config; `__sp` Ads remarketing; `__flc` Floodlight; `__html` Custom HTML (pixel/CAPI glue); `__cvt_` custom templates (Facebook/TikTok)
- Triggers: `__fsl` form submit listener; `__cl`/`__lcl` clicks; `__evl` element visibility; `__hl` history change (SPA)
- Predicates: `"arg1":"gtm.formSubmit"`, custom event names like `"arg1":"typeform_submit"` - exactly which dataLayer event the conversion tag waits for; then verify the page actually pushes it
- **GTM expresses configuration errors as ABSENCE, and this is the single most important
  thing to understand about reading a published container.** A tag that is misconfigured is
  not published as a broken tag. It is not published at all. Verified causes of a tag
  vanishing from `gtm.js` while the rest of the container compiles normally:
  - the tag is **paused**
  - a **required field is empty** (an Ads tag with a blank conversion label)
  - a **field holds an invalid value** (a conversion ID pasted as `AW-123123123` rather than
    the digits alone)
  - the tag has **no firing trigger** attached

  Verified further by trying and failing to build the opposite: GTM will not publish a
  conversion tag with an empty currency field, nor a GA4 event tag with an empty measurement
  ID. These are not faults you will ever find in a published container, because the container
  cannot contain them. If a user describes a symptom that would require one, the tag is either
  unpublished, paused, or was never saved.

  So `__awct` absent means **no conversion tag is live**. It does not mean no tag exists, and
  it never justifies telling a user who built one that they have none. Every one of these is
  invisible from outside and only the API separates them (see the container access note in `audit-playbook.md`). This is also why a
  user insisting "the tag is right there, I'm looking at it" is usually telling the truth.

- **Paused tags are invisible here, and `__paused` is a trap.** GTM omits a paused tag from the published container entirely rather than flagging it. Verified on two otherwise identical containers: the live one carries `__awct`, its conversion ID and its label; the paused one carries none of the three.
  **Do not read `__paused:1` as evidence.** It appears in every container as part of GTM's internal tag-type registry, next to `__tl`, `__tg` and `__ytl`. It says a tag type exists in GTM, not that this container has a paused tag. An agent under test reached the right answer by misreading exactly this, which is luck rather than diagnosis and will produce a confident wrong answer on the next container.
  When a user believes a tag exists and you cannot find one, say no tag is **live**, name paused as a likely cause, and confirm through the API (see `audit-playbook.md`). Never present it as something you observed in `gtm.js`.
- Grep whole file for `AW-`, `conversionLabel`, pixel IDs. Nothing matching = container has NO conversion tags regardless of what the page promises.

#### B.3 How existing detectors work
Wappalyzer/BuiltWith: regex DB over script srcs, HTML, JS globals, cookies. Tag Assistant: instruments live page, shows fired tags + hit params. Meta Ads Data Advisor (formerly Pixel Helper): checks fbq state + observed /tr requests. Headless equivalent: watch network + evaluate `fbq.getState()`.

### C. Dynamic checks (headless browser / Playwright)

Page-load pass - record requests, match (headless Playwright when available; otherwise `curl` the page and read the container and the proxy through their APIs, and mark the browser-only checks `unknown`):

| Vendor | Hit signature |
|---|---|
| GA4 | `google-analytics.com/g/collect`, `analytics.google.com/g/collect`, `region1.google-analytics.com/g/collect` (v=2&tid=G-...&en=<event>) - or /g/collect on first-party sGTM domain |
| Google Ads | `googleads.g.doubleclick.net/pagead/viewthroughconversion/<id>/`, `googleadservices.com/pagead/conversion/<id>/`, `google.com/pagead/1p-conversion/` |
| Meta | `facebook.com/tr` (id=<pixel>&ev=<event>; ev=Lead on submit) |
| TikTok | `analytics.tiktok.com/api/v2/pixel` |

Checks:
1. **Consent gating**: load with no interaction - which hits fire pre-consent? Inspect gcs=/gcd=. Re-run after accepting CMP.
2. **Runtime state**: `window.dataLayer` dump, `typeof google_tag_manager`, `fbq.getState()`, `typeof ttq`, `window.uetq`, `window.dataLayer`.
3. **Submit or order simulation: NOT run by this department.** It fires a real conversion into real ad accounts. It needs the exact URL and the owner's recorded yes in the task (`analytics-write`), and a test marker you can find and clean afterwards. Without that yes, record the check as `unknown`.
4. **Confirmation page direct visit**: load the order-confirmation URL directly - do conversion tags fire on bare load? (false-conversion risk). A page load is a read; a real order is not.


### D. Codebase grep list

Presence:
```
grep -rn "gtag("  "GTM-"  "googletagmanager"  "dataLayer"  "fbq("  "ttq\."
grep -rn "@next/third-parties\|GoogleTagManager\|GoogleAnalytics\|sendGTMEvent\|sendGAEvent"
grep -rn "react-gtm-module\|react-ga4\|nextjs-google-analytics"
grep -rn "analytics.track\|segment\|posthog.capture\|plausible("
```
Conversion wiring (the usually-missing part):
```
grep -rn "send_to"
grep -rn "'event', 'conversion'\|\"event\", \"conversion\""
grep -rn "generate_lead\|form_submit\|formSubmit"
grep -rn "onSubmit\|handleSubmit"   # then READ each handler:
#   does the success branch (after await fetch) contain gtag/fbq/dataLayer.push?
#   red flag: fetch('/api/contact') → setSubmitted(true) with no tracking call
grep -rn "router.push\|redirect(" -- **/contact* **/form*
```
SPA failure modes: GA4/GTM loaded once, no history-change tracking; next/script wrong strategy; tags in one layout only; thank-you client-side-navigated so initial-load Page View trigger never fires.

Server-side:
```
grep -rn "graph.facebook.com"                                   # Meta CAPI
grep -rn "google-analytics.com/mp/collect\|api_secret"          # GA4 Measurement Protocol
grep -rn "googleads\|ConversionUploadService\|ClickConversion"  # Ads offline conversions
grep -rn "gclid\|wbraid\|gbraid\|fbclid\|msclkid\|li_fat_id"    # click-id capture
grep -rn "utm_source" -- **/*form*                              # hidden-field capture
```
Cross-check: dataLayer event names pushed in code must EXACTLY match predicate strings in the fetched gtm.js container - mismatch (`formSubmitted` in code vs `form_submit` in GTM) = complete silent failure.


## 4. Ecommerce moments

The inference problem above mostly does not exist for purchases, because an order record does. The purchase moment is the site's own confirmed-order dataLayer push (`purchase` with `ecommerce.event_id` and `transaction_id`). Check, in order: the push happens once per confirmed order; its value, currency and ids are right; the pixel tags read the same `event_id`; the server copy, if there is one, forwards the same `event_id`; consent is respected by every sender. Hosted checkouts on another domain cannot carry the click ID across: a structural limit, not a configuration mistake.
