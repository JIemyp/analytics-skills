---
name: ga4-gtm-implementation
description: "Use when planning, reviewing or verifying a client's tracking: the tracking plan, event naming, the ecommerce dataLayer contract with one event_id per purchase, lead-generation events (generate_lead, phone and WhatsApp clicks, qualified lead), GA4 key events and custom definitions, GTM container structure and naming, Consent Mode v2, UTM rules and the validation checklist. Use it before touching tags and when a finding says an event is missing, doubled or carries the wrong value. Building or publishing anything is a change and goes through analytics-write."
metadata:
  upstream: coreyhaines31/marketingskills skills/analytics (SKILL.md, references/ga4-implementation.md, references/gtm-implementation.md), MIT, pinned 64d38bd
---

# GA4 and GTM Implementation

Tracking that provides actionable numbers for marketing and product decisions. Adapted from the upstream `analytics` skill: the tracking plan, naming, GA4, GTM and validation parts. The principles are in `analytics-principles`; the ad-platform conversion rules are in `conversion-tracking-audit`; the proxy and server side is `server-side-tracking`.

## Use When

- Writing or reviewing the tracking plan, an event name or a dataLayer push.
- A finding says an event is missing, duplicated, or carries a wrong value or currency.
- Checking GTM container structure, naming, consent defaults or UTM links.
- Preparing the written plan for a tracking change (the plan goes to `analytics-write`).

## Hard rules

1. You read and plan here. A change to GTM, GA4, Google Ads, Meta, TikTok or PostHog needs a written plan with before, after and undo, an owner decision recorded in the Handoff task, and execution only after his yes: `analytics-write`. GTM changes are built in a workspace and published only after the yes.
2. Reading the live container, the GA4 property and the data is done through the broker only (`analytics-connection`). Never print or store credentials.
3. Fire on confirmed success, never on attempt. A tag firing is not a conversion arriving.

## The client's stack

There is no default stack. Read the client card (container, account ids) and detect what the live site runs (`analytics-connection`): a site dataLayer, GTM, GA4 (`GA4_PROPERTY_ID`; its currency may differ from the site's), a server side or first-party proxy, PostHog, an own event store, Meta Pixel and CAPI, TikTok. Each is optional; a missing one is `not_applicable`. The examples below are e-commerce; lead generation has its own section.

## Tracking plan framework

```
Event Name | Category | Properties | Trigger | Notes
---------- | -------- | ---------- | ------- | -----
```

| Type | Examples |
|------|----------|
| Pageviews | Automatic, enhanced with metadata |
| User actions | Button clicks, form submissions |
| System events | Order confirmed, refund |
| Key events | Purchase, sign-up (what GA4 used to call conversions) |

One table maps each GA4 recommended name to the matching name in PostHog and in the client's event store, where it has them. Keep it in the task or a document, not in memory.

### Event naming

- Lowercase with underscores. Specific names (`cta_hero_clicked` beats `button_clicked`). Put context in properties, not in the name. No spaces or special characters. Document decisions.
- **Keep provider-defined names for automatic and recommended events** (GA4 `click`, `view_search_results`, `purchase`). Map internal business names explicitly; naming a custom event does not make the provider collect it.
- **Ecommerce uses the GA4 recommended names everywhere** (dataLayer, GA4, event store, PostHog): `view_item_list`, `view_item`, `add_to_cart`, `remove_from_cart`, `begin_checkout`, `add_shipping_info`, `add_payment_info`, `purchase`, `refund`. Custom ecommerce names (`product_viewed`, `product_added_to_cart`, `purchase_completed`) contradict the rule above and were dropped from this copy (the upstream `event-library.md` is not imported).
- Meta and TikTok standard events (`Purchase`, `AddToCart`, `SubmitForm`) are platform names with their own case rules. Do not lint them with a snake_case rule.

### The ecommerce dataLayer contract

```javascript
dataLayer.push({ ecommerce: null });   // clear before every ecommerce push
dataLayer.push({
  event: 'purchase',
  ecommerce: {
    event_id: 'ord-T12345',     // created ONCE, here. Copied unchanged by the Meta pixel tag and by the server copy (CAPI)
    transaction_id: 'T12345',   // GA4 deduplicates a purchase on this
    value: 99.99,               // decide once if value includes tax and shipping; apply it on every sender
    currency: 'EUR',            // an example: use the client's currency
    items: [{ item_id: 'SKU123', item_name: 'Product Name', price: 99.99, quantity: 1 }]
  }
});
```

- The `event_id` is created once, at the push, before any sender reads it. A tag that makes its own random id (as one popular open-source Meta template does) can never be matched by a server copy.
- Value and currency come from the application data layer as numbers. Do not parse them from displayed text: `parseFloat('$1,234.56')` is `1`. A missing or invalid amount means skip the monetary event and diagnose it; reserve `0` for an explicitly free item.
- Item ids must match the merchant feed (parent vs variant ids break the join silently).
- Refunds: GA4 has a standard `refund` event keyed on `transaction_id`. Google Ads supports conversion adjustments; Meta documents no refund mechanism. A store that adjusts one side and not the other shows structurally different ROAS (see `tracking-discrepancies`).

### Lead generation and local services

| Moment | Event | Kind of name | Fire when |
|---|---|---|---|
| Form accepted | `generate_lead` | GA4 recommended | the success branch of the form handler or the thank-you state, not the submit click |
| Phone link tapped | `phone_click` | custom | a `tel:` link click: intent, not an answered call |
| WhatsApp link tapped | `whatsapp_click` | custom | a WhatsApp link click: intent, not a received message |
| Lead accepted as qualified | `qualify_lead` | GA4 recommended | the CRM status changes (sent from the CRM or server side, not the page) |
| Lead being worked / rejected | `working_lead`, `disqualify_lead` | GA4 recommended | CRM status |
| Lead became / did not become a customer | `close_convert_lead`, `close_unconvert_lead` | GA4 recommended | CRM status |

- `form_start` and `form_submit` are GA4 enhanced measurement events collected automatically; a submit is not an accepted lead, so do not make `form_submit` the lead key event.
- One lead id and one `event_id`, created once; pixel and server copies reuse it (Meta `Lead`).
- `value` and `currency` only when the owner or the CRM gives a lead value; never invent one.
- Which of these are key events is decided per client and written in the tracking plan.

### Properties

Use consistent property names; do not duplicate automatic properties; **no personal data in properties, user properties, UTMs or user ids** (no email, phone, name). Identify by an internal id.

## GA4 essentials

Details in `references/ga4-implementation.md`: data streams, enhanced measurement event names, recommended events, key events and counting method, custom definitions, audiences, DebugView, data quality filters, cross-domain, Ads link.

- A GA4 "conversion" is now a **key event** (Admin, Events, Mark as key event; API field `keyEvents`).
- Event data retention is 2 months by default and 14 months at most on a standard property. Read the real setting with `ga4-admin-read`.
- Read the property currency and compare it with what the site sends: say which one a figure is in.

## GTM essentials

Details in `references/gtm-implementation.md`: container structure, naming (`[Type] - [Description] - [Detail]`), dataLayer patterns, tag configurations, preview, workspaces and versioning, consent, tag sequencing.

- The base tag is the **Google tag** (fires on Initialization), not the old "GA4 Configuration" tag type.
- Consent Mode v2 needs all **four** parameters with a default and an update: `analytics_storage`, `ad_storage`, `ad_user_data`, `ad_personalization`. Never rely on an unset consent type: Google treats it as granted.
- Workspaces for every change; preview the workspace; publish only after the owner's recorded yes.
- Reading a published container: `https://www.googletagmanager.com/gtm.js?id=GTM-...` is public; the GTM API read through the broker shows paused tags and unpublished work (`conversion-tracking-audit`).

## UTM rules

| Parameter | Purpose | Example |
|---|---|---|
| utm_source | Traffic source | google, newsletter |
| utm_medium | Marketing medium | cpc, email, social |
| utm_campaign | Campaign name | spring-sale |
| utm_content | Differentiate versions | hero-cta |
| utm_term | Paid search keywords | running-shoes |

- **Lowercase everything.** GA4 treats `Instagram` and `instagram` as two sources, and the split never merges back.
- Hyphens between words; no spaces, underscores or `+`. One spelling per source. Keep allowed values in one shared list and build links from it.
- **No personal data** in a UTM: it lands in analytics reports and referrer logs.
- Specific but short: `blog-footer-cta`, not `cta1`.
- Test the final URL: shorteners and redirects can drop or double parameters. Click the live link and check the landing URL before a campaign ships. Redirects that strip `gclid` or `fbclid` lose attribution silently.
- AI-assistant visits (chatgpt.com, perplexity.ai and others) arrive with a referrer or arrive as direct; a GA4 channel group rule can collect the known ones. Treat that channel as a floor. A channel group is a GA4 setting change (`analytics-write`).

## Debugging and validation

| Tool | Use for |
|---|---|
| GA4 DebugView | Real-time event monitoring (needs `debug_mode`) |
| GTM Preview mode | Test triggers in a workspace before publish |
| GA4 Data API (`ga4-data-api`) | Confirm event counts arrived, by event name and date, without a browser |

Checklist before a tracking change is called done:

- [ ] Events fire on the correct triggers, once
- [ ] Property values populate correctly (value, currency, ids)
- [ ] No duplicate events (two containers, a trigger firing twice, a refresh)
- [ ] The same `event_id` appears on the pixel event and the server event
- [ ] Works across browsers and mobile
- [ ] Key events record
- [ ] No personal data leaks
- [ ] Consent behaves: with consent denied, ad tags do not send

If a check fails, go back before delivering: fix the tag, trigger or push, retest, and rerun the whole checklist, since a trigger change can create duplicates elsewhere. List any check you could not run as `unknown`; never as pass.

| Issue | Check |
|---|---|
| Events not firing | Trigger config, container loaded, consent state |
| Wrong values | Variable path, dataLayer structure, timing |
| Duplicate events | Multiple containers, trigger firing twice |
| Value in the wrong currency | The currency in the push, the GA4 property currency, the ad account currency |

## Privacy and consent

- Cookie consent is required in the EU and UK: wait for consent, and respect denial for every sender (browser and server).
- No personal data in analytics properties. Hashing is not consent.
- Only collect what you need; data retention is set deliberately.

## Output: tracking plan document

```markdown
# <client domain> Tracking Plan
## Overview
- Client type: [e-commerce | lead generation | both]
- Tools the client has: [GTM container | GA4 (`GA4_PROPERTY_ID`) | server side or proxy | PostHog (`POSTHOG_PROJECT_ID`) | event store | CRM]; the rest `not_applicable`
- Last updated: [date]
## Events
| Event name (GA4) | Event store / PostHog name | Properties | Trigger | Notes |
## Custom dimensions
| Name | Scope | Parameter |
## Key events
| Key event | Event | Counting |
```

## What changed from the upstream (outdated items fixed)

| Upstream | Here |
|---|---|
| "Mark as conversion" | "Mark as key event" |
| Tag type "Google Analytics: GA4 Configuration" | "Google tag", fires on Initialization |
| Consent example with two parameters | Four parameters, default and update |
| "Similar audiences" as an export option | Removed: retired in 2023 |
| Retention "2 months default, 14 months max" for every property | Standard properties only; read the setting |
| `event-library.md` custom ecommerce names | Dropped; GA4 recommended names |

## Related skills

- `analytics-write`, `analytics-connection`, `analytics-team-checklist`
- `conversion-tracking-audit`, `server-side-tracking`, `tracking-discrepancies`
- `ga4-data-api`, `ga4-admin-read`
