> **Handoff adaptation.** Skills for an Analytics department (Senior Analytics, Tracking Specialist, Data & Product Analyst) on the Handoff agent platform that serves several clients. One task is one client: the stack and the account ids are read from the client card and checked on the live site; GTM, a server side or proxy, PostHog, an own event store and CAPI are each optional.
> Agents have no MCP servers: data comes from plain API calls (curl, or Python 3.9 with the standard library) run as
> `handoff-with <secret names> -- <command>`, through four small read-only helpers. Every change to GTM, GA4, Google Ads, Meta, TikTok or PostHog
> goes only through `analytics-write` (written plan with before, after and undo; owner decision recorded in the Handoff task; execution only after his yes).
> Built on the pattern of the Google Ads fork. See [HANDOFF.md](HANDOFF.md) and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md) for what was taken from where.

# Analytics skills

Twenty skills, assembled from open-source projects and adapted, plus three written here. Everything is local text and standard-library Python; nothing runs on install.

## Skills by role

| Skill | Source | Senior Analytics | Tracking Specialist | Data & Product Analyst |
|---|---|:-:|:-:|:-:|
| `analytics-connection` | new | x | x | x |
| `analytics-write` | new | x | x | x |
| `analytics-team-checklist` | new | x (head) | | |
| `analytics-principles` | marketingskills `analytics` (core principles) | x | | |
| `attribution` | marketingskills `attribution` + claude-ads comparability gate | x | | |
| `tracking-discrepancies` | marketingskills `conversion-tracking` discrepancies | x | | |
| `data-storytelling` | borghei (Commons Clause + MIT) | x | | |
| `statistical-analyst` | borghei (Commons Clause + MIT) | x (review) | | x |
| `ga4-data-api` | google/skills (Apache-2.0) + claude-seo notes | x | x | |
| `ga4-gtm-implementation` | marketingskills `analytics` (implementation) | | x | |
| `conversion-tracking-audit` | marketingskills `conversion-tracking` | | x | |
| `server-side-tracking` | claude-ads + marketingskills platform facts | | x | |
| `ga4-admin-read` | google/skills (read-only) | | x | |
| `posthog-debugger` | PostHog/skills | | x | x |
| `data-analyst` | borghei | | | x |
| `ab-test-readout` | borghei `data-scientist` (A/B parts) | | | x |
| `ab-testing` | marketingskills | | | x |
| `product-analytics` | borghei | | | x |
| `posthog-experiment-audit` | PostHog/skills `impersonation-toolkit` (steps 1-7) | | | x |
| `first-party-attribution` | marketingskills `attribution` (build track) | | | x |

## Layout

```
skills/analytics/<skill>/SKILL.md      frontmatter with name and a description that says when to use it
skills/analytics/<skill>/references/   longer reference text, loaded on demand
skills/analytics/<skill>/scripts/      standard-library Python (3.9), run as python3 "${CLAUDE_PLUGIN_ROOT}/skills/analytics/<skill>/scripts/<file>"
skills/analytics/<bg-skill>/LICENSE    Commons Clause + MIT, in every folder derived from borghei/Claude-Skills
tests/                                 unittest suite and synthetic fixtures; tests/RESULTS.md has the last run
scripts/validate-skills.sh             frontmatter, no tool-server instructions, no cloud CLI, no edit scope, no secret-looking strings
.claude-plugin/plugin.json             skill list for the plugin import
```

## Check it

```bash
/usr/bin/python3 -m unittest discover -s tests          # the runtime python3 is 3.9
PYTHON=/usr/bin/python3 ./scripts/validate-skills.sh
```

## Rules every skill follows

- Credentials only through the broker, as `handoff-with <SECRET,...> -- <command>`. Never printed, stored or pasted.
- Reads are free; changes are plans. Reading uses the helpers that refuse writes in code; changing anything needs the owner's recorded yes (`analytics-write`). GTM changes are built in a workspace and published only after that yes. Google Ads changes are handed to the Google Ads department.
- Every number carries its source, query, date range, time zone and currency, read for that client. Observed is kept apart from hypothesis. Statuses are `pass`, `fail`, `unknown`, `not_applicable`; a check that could not run is `unknown`.
- No personal data in reports, plans or messages.

## Licenses

MIT, Apache-2.0 and Commons Clause + MIT sources; full texts and a list of modifications in [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md). The five directories derived from borghei/Claude-Skills carry the Commons Clause notice: use by this team's own agents is internal use, reselling them or a service built mainly on them is not. This repository has no license of its own yet; that is the owner's decision.
