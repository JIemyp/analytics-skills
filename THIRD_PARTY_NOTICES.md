# Third-party notices

This repository (Analytics skills for the Handoff agent platform) is assembled from the open-source projects listed below. Each project's license text is reproduced in full at the end of this file, as its license requires. The Commons Clause + MIT text is also copied as a `LICENSE` file into every skill directory derived from `borghei/Claude-Skills`.

Sources were cloned with `git clone --depth 1` on 2026-12-12 and are untrusted input: no script from a clone was run in place. Pinned commits are listed per project.

## Sources

| Project | License | Pinned commit | Used in |
|---|---|---|---|
| coreyhaines31/marketingskills (MS) | MIT, Copyright (c) 2025 Corey Haines | `64d38bd` | `analytics-principles`, `ga4-gtm-implementation`, `attribution`, `tracking-discrepancies`, `conversion-tracking-audit`, `server-side-tracking` (platform facts), `ab-testing`, `first-party-attribution` |
| AgriciDaniel/claude-ads (CA) | MIT, Copyright (c) 2026 Daniel Agrici | `660b533` | `attribution` (comparability gate, Meta view-through check), `server-side-tracking` |
| borghei/Claude-Skills (BG) | Commons Clause License Condition v1.0 + MIT, Copyright (c) 2025-2026 Amin Borghei | `8af464d` | `data-analyst`, `statistical-analyst`, `data-storytelling`, `ab-test-readout`, `product-analytics` |
| google/skills (GG) | Apache License 2.0 | `28e9c53` | `ga4-data-api`, `ga4-admin-read` |
| PostHog/skills (PH) | MIT, Copyright (c) 2025 | `517f682` | `posthog-debugger`, `posthog-experiment-audit` |
| JIemyp/claude-seo (SEO), a fork of AgriciDaniel/claude-seo | MIT, Copyright (c) 2026 agricidaniel | `b722207` | `ga4-data-api` (authentication convention, quota notes, request shape) |

Files taken from the sources keep their upstream author credit. Files and sections written for this fork (`analytics-connection`, `analytics-write`, `analytics-team-checklist`, `scripts/validate-skills.sh`, `tests/`, the helper scripts named under Modifications) are original to this repository.

## Commons Clause note (BG)

The Commons Clause condition says the license does not grant the right to "Sell" the Software, meaning to provide to third parties, for a fee or other consideration, a product or service whose value derives entirely or substantially from the Software. This fork is meant for use only inside its owner's own agents (internal business use). Do not resell this repository or a service built mainly on the BG-derived directories. The Commons Clause notice and MIT text must stay with every copy: they are in each BG-derived skill directory as `LICENSE`. This is a plain reading of the license text, not legal advice.

## Apache-2.0 note (GG)

`ga4-data-api` and `ga4-admin-read` are derived from Apache-2.0 material. Per section 4 of the license, they were changed: the `gcloud` enable and login steps, the client-library install guides and every write use case were removed, and a read-only REST helper was added (details under Modifications). No NOTICE file exists upstream.

## Modifications

Changes are listed per upstream project. Skill text was edited throughout (outdated items fixed, client-stack instructions added, Handoff rules added); the list below records what was removed, what code changed, and what was added. Unmodified upstream files keep their upstream wording.

### Code modifications (all scripts run on Python 3.9, standard library only)

| File | Change | Reason |
|---|---|---|
| `skills/analytics/data-analyst/scripts/query_optimizer.py` (BG) | The cartesian-join rewrite built a regex with a backslash inside an f-string expression (`rf'\b{a}\.'`). The regex is now built in a small helper `join_condition(alias)` before the f-string | `SyntaxError: f-string expression part cannot include a backslash` on Python below 3.12; the runtime `python3` is 3.9. Behaviour is unchanged |
| `skills/analytics/data-storytelling/scripts/finding_checker.py` (BG) | The read line built `'"' + title + '"'` inside an f-string expression. The quoted title is now computed into `title_txt` first | Same SyntaxError on Python below 3.12. Behaviour is unchanged |
| `skills/analytics/statistical-analyst/scripts/test_impl.py` (BG) | The Newcombe interval took its z value from a table of three alphas (0.10, 0.05, 0.01) and silently fell back to 1.96 for any other alpha. It now uses `norm_ppf(1 - alpha / 2)`; `norm_ppf` is imported from `stats_core` | An adjusted alpha such as 0.0125 (Bonferroni over 4 comparisons) got a 95% interval |
| `skills/analytics/statistical-analyst/scripts/run_test.py` (BG) | (1) The test is run at the adjusted alpha (`alpha / comparisons`), so the interval and the significance verdict use the same threshold. (2) The verdict for a significant result no longer says that a "negligible" or "small" Cohen label means the result should be ignored; it says to compare the interval with the smallest effect worth acting on. (3) The printed label names the real level (for example `98.75% CI`) | Upstream built the interval at the unadjusted alpha while testing at the adjusted one; its sample (8.24% vs 9.42%) was labelled "negligible" at h = 0.04 against its own reference file |
| `skills/analytics/ab-test-readout/scripts/hypothesis_tester.py` (BG, from `data-scientist`) | The sample-ratio block of `abtest` was moved unchanged into a function `srm_check(counts, expected_split)`. A new `srm --counts A=n,B=n [--expected-split 50/50]` subcommand and a `cmd_srm` handler run it on bare counts. The verdict function reports `PASS: arm sizes are consistent...` for an SRM-only result. CLI help and docstring list the new command | PostHog and ad-platform exposure counts have no per-user file; the chi-square SRM check at p < 0.001 had to be runnable from counts |
| `skills/analytics/ab-test-readout/scripts/stats_lib.py` (BG) | Docstring only | Names the new skill |
| `skills/analytics/ab-test-readout/` (BG) | Only `hypothesis_tester.py` and `stats_lib.py` kept; the ML scripts (`feature_selector.py`, `model_evaluator.py`, `experiment_tracker.py`), the CSV assets and `assets/contract.json` of `data-scientist` were not imported; `SKILL.md` was rewritten for the A/B parts | Not needed by the Analytics roles |
| `skills/analytics/data-analyst/SKILL.md`, cohort and growth SQL (BG) | Cohort: `EXTRACT(MONTH FROM AGE(...))` replaced by `EXTRACT(YEAR FROM AGE(...)) * 12 + EXTRACT(MONTH FROM AGE(...))`. Growth: `/ prev_revenue` replaced by `/ NULLIF(prev_revenue, 0)`. A closed-cohort rule was added | Month 13 read as month 1; the growth SQL failed the skill's own `UNGUARDED_DIVISION` rule |
| `skills/analytics/data-analyst/SKILL.md`, `statistical-analyst/SKILL.md`, `data-storytelling/SKILL.md`, `product-analytics/SKILL.md` (BG) | Command paths rewritten to `${CLAUDE_PLUGIN_ROOT}/skills/analytics/...`; links to other BG skills removed; a "Use in Handoff" block added; the B2B SaaS event catalog and North Star table in `product-analytics/references` replaced by an e-commerce and lead-generation catalog and an owner-decision note | Platform paths; no SaaS content |

### New code (original to this repository, not derived from the sources)

| File | What it does |
|---|---|
| `skills/analytics/ga4-data-api/scripts/google_api.py` | Read-only caller for the GA4 Data API, GA4 Admin API and Tag Manager API from `GOOGLE_SERVICE_ACCOUNT_JSON`. Read-only scopes, three hosts, POST only for report and read-search methods, token signed with google-auth or the `openssl` binary |
| `skills/analytics/analytics-connection/scripts/posthog_api.py` | Read-only PostHog API caller: GET under the configured project, one HogQL SELECT through the query endpoint; `--key-env NAME` picks the key variable |
| `skills/analytics/analytics-connection/scripts/pg_read_export.py` | Read-only SQL export from a Postgres database (variable named by the required `--env`) through `psql`, with `set default_transaction_read_only = on` first and a SELECT-only guard |
| `skills/analytics/posthog-debugger/scripts/ph_page_check.py` | Static page check for the PostHog install plus an optional headless Playwright mode |
| `skills/analytics/posthog-debugger/scripts/ph_inspect.js` | In-page inspection adapted from the JavaScript snippets of PostHog/skills `posthog-debugger` (MIT): masked token, no debug false positive when the run added the parameter, internal fields reported as unknown when absent |

### Multi-client adaptation (this fork)

The skills read the stack and account ids from the client card and the live site; every part is optional. Lead-generation and local-service parts were added to `ga4-gtm-implementation`, `conversion-tracking-audit`, `product-analytics`, `server-side-tracking`, `attribution` and `tracking-discrepancies`. Code: `pg_read_export.py` requires `--env NAME`; `posthog_api.py` accepts `--key-env NAME`.

### Content removed from the sources (the "common stripping")

- Every product-marketing file lookup and every "Tool Integrations" or MCP table (MS, all skills).
- Vendor and partner promotion, partner-disclosure rules, vendor prices and case studies, and the instruction to fetch and follow an external install contract (MS `server-side.md`).
- MS `conversion-tracking`: `assets/` (all detector snippets and GTM recipes), `scripts/` (`build_recipe.py`, `check_recipes.py`), the per-tool form and booking catalog, the store-platform sections, the setup instructions for ad platforms we do not run, the `server-side.md` and `ecommerce-platforms.md` files other than the shared mechanics. MS `analytics/references/event-library.md` (custom ecommerce names). MS `attribution/references/demo-attribution.md` and the B2B and blended playbooks.
- MS `attribution`: the tools table (CRM, visitor de-anonymization, pipeline vendors), the B2B demo-form guidance, and the CRM last-mile and account-rollup steps of the first-party runbook.
- BG: `product-team/ab-test-setup` was not imported at all (its p-value reading contradicts the other statistics skills); `data-scientist` ML tools (above).
- CA: every `claude-ads-core diagnose` call; the unrelated platform rows of `conversion-tracking.md`.
- GG: the cloud-CLI enable and login steps, the edit scope, every write use case (including user-deletion requests), and the client-library install references for all languages.
- PH: the impersonation session, the refusal and debug logs, the redaction script, the Django-admin steps, everything that needed the PostHog MCP server, the 70-tool detection list, status emojis, and the full-token output.

## License texts

### MIT License: coreyhaines31/marketingskills

```text
MIT License

Copyright (c) 2025 Corey Haines

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### MIT License: AgriciDaniel/claude-ads

```text
MIT License

Copyright (c) 2026 Daniel Agrici (AgriciDaniel)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### MIT License: PostHog/skills

```text
MIT License

Copyright (c) 2025

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### MIT License: JIemyp/claude-seo

```text
MIT License

Copyright (c) 2026 agricidaniel

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

### Commons Clause License Condition v1.0 + MIT: borghei/Claude-Skills

```text
Commons Clause License Condition v1.0 + MIT

The Software is provided to you by the Licensor under the License, as
defined below, subject to the following condition.

Without limiting other conditions in the License, the grant of rights under
the License will not include, and the License does not grant to you, the
right to Sell the Software.

For purposes of the foregoing, "Sell" means practicing any or all of the
rights granted to you under the License to provide to third parties, for a
fee or other consideration (including without limitation fees for hosting or
consulting/support services related to the Software), a product or service
whose value derives, entirely or substantially, from the functionality of
the Software. Any license notice or attribution required by the License must
also include this Commons Clause License Condition notice.

Software: Claude Skills Library
License: MIT
Licensor: Amin Borghei (borghei)

---

MIT License

Copyright (c) 2025-2026 Amin Borghei

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, and distribute copies of the Software,
and to permit persons to whom the Software is furnished to do so, subject to
the following conditions:

The above copyright notice, this permission notice, and the Commons Clause
condition shall be included in all copies or substantial portions of the
Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.

---

PLAIN LANGUAGE SUMMARY (not a legal substitute):

  You CAN:
    - Use this software freely in open-source projects
    - Use this software for personal, educational, and internal business use
    - Modify, fork, and distribute the software
    - Use the Python tools and skills in your own workflows

  You CANNOT:
    - Sell this software or substantially similar copies of it
    - Repackage these skills as a paid product or service
    - Offer a commercial hosted service whose primary value comes from this software
    - Remove the license or attribution notices

  You MUST:
    - Include this license in any copies or distributions
    - Give attribution to the original project
```

### Apache License 2.0: google/skills

```text

                                 Apache License
                           Version 2.0, January 2004
                        http://www.apache.org/licenses/

   TERMS AND CONDITIONS FOR USE, REPRODUCTION, AND DISTRIBUTION

   1. Definitions.

      "License" shall mean the terms and conditions for use, reproduction,
      and distribution as defined by Sections 1 through 9 of this document.

      "Licensor" shall mean the copyright owner or entity authorized by
      the copyright owner that is granting the License.

      "Legal Entity" shall mean the union of the acting entity and all
      other entities that control, are controlled by, or are under common
      control with that entity. For the purposes of this definition,
      "control" means (i) the power, direct or indirect, to cause the
      direction or management of such entity, whether by contract or
      otherwise, or (ii) ownership of fifty percent (50%) or more of the
      outstanding shares, or (iii) beneficial ownership of such entity.

      "You" (or "Your") shall mean an individual or Legal Entity
      exercising permissions granted by this License.

      "Source" form shall mean the preferred form for making modifications,
      including but not limited to software source code, documentation
      source, and configuration files.

      "Object" form shall mean any form resulting from mechanical
      transformation or translation of a Source form, including but
      not limited to compiled object code, generated documentation,
      and conversions to other media types.

      "Work" shall mean the work of authorship, whether in Source or
      Object form, made available under the License, as indicated by a
      copyright notice that is included in or attached to the work
      (an example is provided in the Appendix below).

      "Derivative Works" shall mean any work, whether in Source or Object
      form, that is based on (or derived from) the Work and for which the
      editorial revisions, annotations, elaborations, or other modifications
      represent, as a whole, an original work of authorship. For the purposes
      of this License, Derivative Works shall not include works that remain
      separable from, or merely link (or bind by name) to the interfaces of,
      the Work and Derivative Works thereof.

      "Contribution" shall mean any work of authorship, including
      the original version of the Work and any modifications or additions
      to that Work or Derivative Works thereof, that is intentionally
      submitted to Licensor for inclusion in the Work by the copyright owner
      or by an individual or Legal Entity authorized to submit on behalf of
      the copyright owner. For the purposes of this definition, "submitted"
      means any form of electronic, verbal, or written communication sent
      to the Licensor or its representatives, including but not limited to
      communication on electronic mailing lists, source code control systems,
      and issue tracking systems that are managed by, or on behalf of, the
      Licensor for the purpose of discussing and improving the Work, but
      excluding communication that is conspicuously marked or otherwise
      designated in writing by the copyright owner as "Not a Contribution."

      "Contributor" shall mean Licensor and any individual or Legal Entity
      on behalf of whom a Contribution has been received by Licensor and
      subsequently incorporated within the Work.

   2. Grant of Copyright License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      copyright license to reproduce, prepare Derivative Works of,
      publicly display, publicly perform, sublicense, and distribute the
      Work and such Derivative Works in Source or Object form.

   3. Grant of Patent License. Subject to the terms and conditions of
      this License, each Contributor hereby grants to You a perpetual,
      worldwide, non-exclusive, no-charge, royalty-free, irrevocable
      (except as stated in this section) patent license to make, have made,
      use, offer to sell, sell, import, and otherwise transfer the Work,
      where such license applies only to those patent claims licensable
      by such Contributor that are necessarily infringed by their
      Contribution(s) alone or by combination of their Contribution(s)
      with the Work to which such Contribution(s) was submitted. If You
      institute patent litigation against any entity (including a
      cross-claim or counterclaim in a lawsuit) alleging that the Work
      or a Contribution incorporated within the Work constitutes direct
      or contributory patent infringement, then any patent licenses
      granted to You under this License for that Work shall terminate
      as of the date such litigation is filed.

   4. Redistribution. You may reproduce and distribute copies of the
      Work or Derivative Works thereof in any medium, with or without
      modifications, and in Source or Object form, provided that You
      meet the following conditions:

      (a) You must give any other recipients of the Work or
          Derivative Works a copy of this License; and

      (b) You must cause any modified files to carry prominent notices
          stating that You changed the files; and

      (c) You must retain, in the Source form of any Derivative Works
          that You distribute, all copyright, patent, trademark, and
          attribution notices from the Source form of the Work,
          excluding those notices that do not pertain to any part of
          the Derivative Works; and

      (d) If the Work includes a "NOTICE" text file as part of its
          distribution, then any Derivative Works that You distribute must
          include a readable copy of the attribution notices contained
          within such NOTICE file, excluding those notices that do not
          pertain to any part of the Derivative Works, in at least one
          of the following places: within a NOTICE text file distributed
          as part of the Derivative Works; within the Source form or
          documentation, if provided along with the Derivative Works; or,
          within a display generated by the Derivative Works, if and
          wherever such third-party notices normally appear. The contents
          of the NOTICE file are for informational purposes only and
          do not modify the License. You may add Your own attribution
          notices within Derivative Works that You distribute, alongside
          or as an addendum to the NOTICE text from the Work, provided
          that such additional attribution notices cannot be construed
          as modifying the License.

      You may add Your own copyright statement to Your modifications and
      may provide additional or different license terms and conditions
      for use, reproduction, or distribution of Your modifications, or
      for any such Derivative Works as a whole, provided Your use,
      reproduction, and distribution of the Work otherwise complies with
      the conditions stated in this License.

   5. Submission of Contributions. Unless You explicitly state otherwise,
      any Contribution intentionally submitted for inclusion in the Work
      by You to the Licensor shall be under the terms and conditions of
      this License, without any additional terms or conditions.
      Notwithstanding the above, nothing herein shall supersede or modify
      the terms of any separate license agreement you may have executed
      with Licensor regarding such Contributions.

   6. Trademarks. This License does not grant permission to use the trade
      names, trademarks, service marks, or product names of the Licensor,
      except as required for reasonable and customary use in describing the
      origin of the Work and reproducing the content of the NOTICE file.

   7. Disclaimer of Warranty. Unless required by applicable law or
      agreed to in writing, Licensor provides the Work (and each
      Contributor provides its Contributions) on an "AS IS" BASIS,
      WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or
      implied, including, without limitation, any warranties or conditions
      of TITLE, NON-INFRINGEMENT, MERCHANTABILITY, or FITNESS FOR A
      PARTICULAR PURPOSE. You are solely responsible for determining the
      appropriateness of using or redistributing the Work and assume any
      risks associated with Your exercise of permissions under this License.

   8. Limitation of Liability. In no event and under no legal theory,
      whether in tort (including negligence), contract, or otherwise,
      unless required by applicable law (such as deliberate and grossly
      negligent acts) or agreed to in writing, shall any Contributor be
      liable to You for damages, including any direct, indirect, special,
      incidental, or consequential damages of any character arising as a
      result of this License or out of the use or inability to use the
      Work (including but not limited to damages for loss of goodwill,
      work stoppage, computer failure or malfunction, or any and all
      other commercial damages or losses), even if such Contributor
      has been advised of the possibility of such damages.

   9. Accepting Warranty or Additional Liability. While redistributing
      the Work or Derivative Works thereof, You may choose to offer,
      and charge a fee for, acceptance of support, warranty, indemnity,
      or other liability obligations and/or rights consistent with this
      License. However, in accepting such obligations, You may act only
      on Your own behalf and on Your sole responsibility, not on behalf
      of any other Contributor, and only if You agree to indemnify,
      defend, and hold each Contributor harmless for any liability
      incurred by, or claims asserted against, such Contributor by reason
      of your accepting any such warranty or additional liability.

   END OF TERMS AND CONDITIONS

   APPENDIX: How to apply the Apache License to your work.

      To apply the Apache License to your work, attach the following
      boilerplate notice, with the fields enclosed by brackets "[]"
      replaced with your own identifying information. (Don't include
      the brackets!)  The text should be enclosed in the appropriate
      comment syntax for the file format. We also recommend that a
      file or class name and description of purpose be included on the
      same "printed page" as the copyright notice for easier
      identification within third-party archives.

   Copyright [yyyy] [name of copyright owner]

   Licensed under the Apache License, Version 2.0 (the "License");
   you may not use this file except in compliance with the License.
   You may obtain a copy of the License at

       http://www.apache.org/licenses/LICENSE-2.0

   Unless required by applicable law or agreed to in writing, software
   distributed under the License is distributed on an "AS IS" BASIS,
   WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
   See the License for the specific language governing permissions and
   limitations under the License.
```

