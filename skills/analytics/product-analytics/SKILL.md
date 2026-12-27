---
name: product-analytics
description: >
  Product analytics checks for metric trees, event taxonomies and retention
  cohorts. Use when reviewing a North Star and its input metrics, auditing an
  event inventory for naming, PII and gaps, or reading cohort retention tables
  for curve shape and trend. Reads your JSON, exits 0/1/2.
license: MIT + Commons Clause
metadata:
  version: 1.0.0
  author: borghei
  category: product-team
  domain: product-analytics
  updated: 2026-05-27
  tags: [analytics, metrics, north-star, retention, activation, funnel, cohort, instrumentation]
---

# Product Analytics

## Use in Handoff

- The client is a shop or a lead-generation / local-service business, not SaaS. The upstream B2B event catalog and SaaS North Star table were replaced (see `references/`); the metric choice is an owner decision.
- Event names: run `event_taxonomy_auditor.py` only on first-party names (dataLayer, the client's event store, PostHog). Never on Meta or TikTok event names.
- Ecommerce events keep the GA4 recommended names (`view_item`, `add_to_cart`, `begin_checkout`, `purchase`, `refund`).
- Retention: pass cohort counts from a read-only export (`analytics-connection`). A cohort whose window is still open (not every offset observed yet) must have a SHORTER `counts_by_offset` list, never zeros: `retention_cohort_analyzer.py` compares cohorts only at offsets they have all observed. A zero-filled open cohort looks like a collapse and is a false finding (tested in `tests/`).
- Scripts run on Python 3.9, standard library only. Run them as `python3 "${CLAUDE_PLUGIN_ROOT}/skills/analytics/product-analytics/scripts/<script>.py" <json>`; the examples below use the bundled samples under `assets/`.
- Every number in the output still needs its source query, date range and time zone when it goes into a report (`analytics-team-checklist`).

A product analytics skill focused on **decisions from data**, not dashboards.
Covers the metric tree, instrumentation patterns, funnel + retention +
cohort analysis, and the operational rituals that turn measurement into
product changes.

## When to use this skill

- Designing the **North Star metric** and its tree of input metrics
- Auditing **product instrumentation** (events, properties, gaps)
- Building or refreshing an **activation funnel** for a new product or feature
- Designing or analyzing **retention cohorts** (D1/D7/D30/W1/W4/M1/M3)
- Building or refining the **PM analytics dashboard**
- Translating product data into **decisions and roadmap inputs**
- Auditing **dashboards for actionability** (kill the vanity)

## Inputs the advisor expects

- Product type: e-commerce, lead generation / local services, or both (from the client card)
- Current analytics stack of this client (read from the card and the live site; see `analytics-connection`)
- Existing North Star + input metrics
- Current event taxonomy + instrumentation gaps
- Top product questions you can't answer today
- Org expectations: who consumes analytics, at what cadence

## Clarify First

Before designing the metric tree or audit, settle the inputs below. When one is missing or vague and would change the result, ask about it; when it wouldn't, use a sensible default and say which one you used.

- **Product type:** B2B SaaS, consumer, marketplace, etc. (drives the North Star pattern and input metrics).
- **The value moment:** what "delivered value" looks like for a user (defines the North Star and activation event).
- **Current analytics stack and event taxonomy:** whichever of GA4, PostHog and an event store the client has, plus existing events (drives the instrumentation audit and gap list).

Ask about the two or three inputs that matter most for this request, not the whole list. If the user wants a result straight away, produce it and state your assumptions at the top.

## Workflows

### Workflow 1 - Design the metric tree

1. Define the **North Star** (one number that summarizes value delivered).
2. Decompose into **inputs** (drivers of the NS).
3. Add **guardrails / counter-metrics** that catch unintended consequences.
4. Run the reviewer on your candidate tree. It quotes each weak metric and gives a fix; it does not score the tree.

```bash
PA="${CLAUDE_PLUGIN_ROOT}/skills/analytics/product-analytics"
python3 "$PA/scripts/metric_tree_designer.py" "$PA/assets/sample_metric_tree.json"
python3 "$PA/scripts/metric_tree_designer.py" /absolute/path/to/metric_tree.json --format json
```

### Workflow 2 - Audit instrumentation

1. Pull the current event taxonomy and properties (JSON, schema in `--help`).
2. Run the auditor: naming, PII-risk property names, duplicates, missing docs, gaps, client-only critical events.
3. Hand the remediation backlog table it prints to owners.

```bash
PA="${CLAUDE_PLUGIN_ROOT}/skills/analytics/product-analytics"
python3 "$PA/scripts/event_taxonomy_auditor.py" "$PA/assets/flawed_events.json"
```

### Workflow 3 - Analyze retention cohorts

1. Pull retained-user counts per cohort and offset.
2. Run the analyzer for retention rates, curve shape, trend at an anchor offset and below-median cohorts.

```bash
PA="${CLAUDE_PLUGIN_ROOT}/skills/analytics/product-analytics"
python3 "$PA/scripts/retention_cohort_analyzer.py" "$PA/assets/flawed_retention.json" --anchor 4
```

Real output (excerpt, `retention_cohort_analyzer.py assets/flawed_retention.json`):

```
Curve shape: steep_to_zero (cohort 2026-03-23): almost everyone leaves; no durable value found
Trend: deteriorating
2. [warn] cohort 2026-03-23: 2.0% at W8 vs median 10.5%
   rule: cohort retains well below the median (more than 5pp below median (internal heuristic))
   fix: check what changed for cohort 2026-03-23 (channel mix, release, pricing) and segment it
FIX 3 issues
```

### Exit codes and options

| Code | Meaning |
|------|---------|
| 0 | no findings (`PASS`) |
| 1 | findings to act on (`FIX n issues`) |
| 2 | unusable input: missing, empty, invalid JSON, wrong shape (`BLOCKED: reason` on stderr) |

All three tools take the JSON file as a positional argument or `--input` (`-` reads stdin), `--format text|json` (`markdown` and `--json` are aliases), and `--output FILE`. Samples live in `assets/` (`sample_*` exit 0, `flawed_*` exit 1, `malformed_*` exit 2). Thresholds (3-5 inputs, 5pp below median, 3pp trend) are internal heuristics, not published benchmarks.

## Lead generation and local services

Funnel: visit → `form_start` or contact tap → `generate_lead` (accepted form), `phone_click`, `whatsapp_click` → `qualify_lead` → `close_convert_lead` (the last two from the CRM). Event names and their rules are in `ga4-gtm-implementation`.

- Report each step with its own count; a tap is not a received lead.
- Input candidates: visits to service pages, lead rate, share of leads qualified, time to first reply (only if the CRM records it), share of qualified leads won.
- No benchmark is assumed: compare with the client's own earlier closed windows. Steps with no data are `unknown`.

## Decision frameworks

### North Star metric — what makes one good

A good North Star metric:
- **Measures value delivered to the user** (not just usage)
- **Aligns to business outcome** indirectly via clear chain
- **Is a leading indicator** of long-term success
- **Can move week-over-week** (so it can be acted on)
- **Is hard to game** without delivering real value

Common patterns by product type:

| Product type | Common North Star |
|--------------|-------------------|
| Communication / messaging (reference only) | Messages sent per WAU |
| Marketplace (reference only) | Successful transactions per MAU |
| Content (reference only) | Hours of meaningful content consumed |
| E-commerce (candidate) | Repeat orders per active customer per month |
| Lead generation / local services (candidate) | Qualified leads per week |

Don't pick "DAU" or "Revenue" as North Star — they're outputs, not value drivers. For a store where customers return, revenue is the output and repeat purchase is the value signal; the final choice is an owner decision.

### Metric tree structure

A clean metric tree has three layers:

1. **North Star** (1 metric)
2. **Input metrics** (3–5 that combine to produce the NS)
3. **Driver metrics** (per input, 3–5 that move the input)

Plus a **guardrails / counter-metrics** sidebar (3–5 that catch
unintended consequences).

If you have 30 KPIs at the top level, you have no top level.

### The activation question

For any new product or feature, ask: "What does it look like when a user
realizes value from this?"

That's the **activation event**. A clear definition makes:
- Onboarding design — clearer
- Funnel analysis — possible
- Eval of marketing channels — sharper
- Customer success interventions — better-timed

Common mistake: defining activation as "completed signup." Signup is
table stakes; activation is the moment of value.

### Retention curve shapes

| Shape | Diagnosis | Action |
|-------|-----------|--------|
| Power-law smile | Healthy product-market fit | Invest in scale |
| Slow decay then flat | Product-market fit | Investigate the flatline cohort segment |
| Steep then zero | Novelty product | Re-evaluate the value proposition |
| Linear decline | Leaky bucket | Improve retention features |
| Inverted (rising) | Network effects kicking in | Acquire harder |

Read shape before reading numbers.

### Vanity vs actionable metrics

| Metric | Vanity if | Actionable if |
|--------|-----------|---------------|
| DAU / MAU | Tracked alone | Decomposed by segment, action |
| Pageviews | Tracked alone | Tied to conversion funnel |
| Total revenue | Tracked alone | Decomposed by cohort, channel, segment |
| App downloads | Tracked alone | Paired with activation rate |
| Total accounts | Tracked alone | Paired with active accounts |

The test: "If this metric goes up 10% next week, what do we change?"
If you don't have an answer, it's vanity.

## Common engagements

### "Help me design our analytics for the launch"
1. Define activation event and 3–5 input metrics.
2. Spec event taxonomy (event names, properties, user/account context).
3. Pilot dashboards (one for the team, one for execs).
4. Set the review cadence; don't let dashboards rot.

### "Our funnel rate is dropping. What's wrong?"
1. Decompose: which step's conversion dropped?
2. Segment: which user segment is driving it?
3. Cross-check: is the dropping segment newly acquired?
4. Test hypotheses against the data; don't guess.

### "Help me audit our instrumentation"
1. Pull the event inventory (last 30 days, all events fired ≥10x).
2. Tag PII risk, naming inconsistency, gaps.
3. Identify the events that should be fired but aren't.
4. Build the remediation backlog with owners.

## Anti-patterns to avoid

- **More dashboards = more insight.** Usually inverse. Cull aggressively.
- **Confusing event volume for insight.** Tracking everything badly is worse than tracking a few things well.
- **PII in event properties.** Privacy + compliance nightmare.
- **Custom event names per developer.** Naming convention or chaos.
- **No event documentation.** Future you and the next analyst will hate present you.
- **One metric for the whole product.** Different surfaces need different metrics.
- **Vanity North Star.** "Total signups" tells you nothing about value.

## Scope & Limitations

**In Scope:**
- North Star and metric tree design (North Star, inputs, drivers, guardrails), checked by `metric_tree_designer.py` for imbalance, unowned metrics, vanity North Stars and missing guardrails
- Event taxonomy audits with `event_taxonomy_auditor.py` for naming consistency, PII risk, duplication, undocumented events and gaps, with a remediation backlog
- Retention cohort analysis with `retention_cohort_analyzer.py`: retention rates, trend and curve shape (smile, slow decay, leaky bucket, steep, rising)
- Activation definition, vanity versus actionable metric tests, and the reference guides on instrumentation and funnel analysis

**Out of Scope:**
- Building data pipelines, warehouse models or dbt projects
- Designing and analyzing A/B tests (see `ab-testing` and `ab-test-readout`)
- Building BI dashboards in a specific tool
- Legal review of personal data in events

**Important Caveats:**
- The tools have no connection to GA4, PostHog, a database or a warehouse. Event inventories, metric trees and cohort counts are supplied as JSON.
- PII detection matches property names against a keyword list and the declared PII tier. It can miss personal data stored under neutral names.
- Curve-shape and trend labels come from fixed thresholds. They point to where to look and do not prove product-market fit or its absence.

## References

- `references/metric-tree-and-north-star.md` — patterns by product type, tree structure, anti-patterns
- `references/instrumentation-and-event-design.md` — event taxonomy, naming, PII, schema discipline
- `references/cohort-retention-and-funnel-analysis.md` — analysis techniques, segmentation, anti-patterns

## Related skills

- `analytics-connection`: how to export the event inventory and cohort counts
- `ab-testing`, `ab-test-readout`: experiments paired with these metrics
- `data-analyst`: profile the export before computing retention
- `ga4-gtm-implementation`: the event names and dataLayer contract
