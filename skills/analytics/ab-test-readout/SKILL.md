---
name: ab-test-readout
description: >-
  Use before reading the result of any A/B test or experiment export: checks the experiment
  before the lift (sample-ratio mismatch with a chi-square alarm at p < 0.001, users in more than
  one arm, users with several rows), then runs the two-proportion or Welch test, and sizes a
  planned test. Use it for a client's site tests, PostHog experiments and Google Ads experiment
  exports, whenever someone asks "did the variant win?".
license: MIT + Commons Clause
metadata:
  upstream: borghei/Claude-Skills data-analytics/data-scientist (hypothesis_tester.py, stats_lib.py, abtest and sample-size parts only)
  note: adapted for Handoff
---

# A/B Test Readout

Derived from `borghei/Claude-Skills` (Commons Clause + MIT; the `LICENSE` in this folder travels with it). Only the A/B hygiene and sizing parts of the upstream `data-scientist` skill are kept. The machine-learning tools (feature selection, model evaluation, experiment tracker) are not part of this Analytics skill set and were left out.

## What it does

The readout checks the experiment before the result: sample-ratio mismatch (chi-square against the planned split, alarm at p < 0.001), users in more than one arm, users with several rows. Any of those makes the verdict `FIX` and marks the result *UNRELIABLE*.

Hand it a per-user export, and get told whether the result can be trusted before you read the lift. Example from the upstream sample (planned 50/50 split, 3,795 rows, 35 users in both arms):

```
FIX 3 issue(s) before using this result
Sample ratio check: observed {'control': 2000, 'treatment': 1795}, expected [1897.5, 1897.5], chi-square 11.074, p=0.0009

1. [high] CROSS_ARM_UNITS
   Problem:  35 user_id(s) appear in more than one arm, e.g. 'u11468' in control (line 54), treatment (line 2290)
   Fix:      Assignment leaked. Drop these 35 units from every arm (or keep only their first exposure) and find the bucketing bug before trusting any result.
```

The "significant" lift in that run is not believable until the bucketing bug is fixed.

## Use When

- A test finished and someone asks whether to ship the variant.
- A PostHog experiment, a site test or a Google Ads experiment export has arm counts or a per-user file.
- A test is being planned and needs a sample size and a duration.
- Anyone wants only the sample-ratio check from two arm counts (`srm` command).

## Rules (all are checks, not preferences)

1. SRM before verdict. Run the check first; if it alarms, nothing below it is read. The alarm level is chi-square p < 0.001. The rule "imbalance over about 5%" is wrong in both directions: 50,600 vs 49,400 (a 2.4% imbalance) has p = 0.00015 and is a real mismatch; 105 vs 95 (a 10% imbalance) has p = 0.48 and is noise.
2. One row per unit of assignment. Several sessions per user counted as independent rows shrink the p-value.
3. A user in two arms means assignment leaked. Drop those users from every arm and find the bucketing bug.
4. Report the interval from `statistical-analyst` (`run_test.py`, Newcombe interval, adjusted for the number of comparisons), not the interval printed here. This script's interval is a Wald interval fixed at 95% even when significance uses the Bonferroni-adjusted alpha; use its p-value and hygiene findings, and take the reported interval from `statistical-analyst`.
5. "Not significant" is not "no effect". Say what the interval still allows.
6. Do not extend a finished fixed-horizon test until it becomes significant (see `ab-testing`).
7. Every number in the readout carries its source query or export name, date range and time zone.

## Commands

Run from any directory with absolute paths; the script is standard library only and runs on Python 3.9.

```bash
AB="${CLAUDE_PLUGIN_ROOT}/skills/analytics/ab-test-readout/scripts"
# 1. Hygiene + test on a per-user export (CSV with a variant column, a 0/1 or numeric outcome, a user id)
python3 "$AB/hypothesis_tester.py" abtest --file /abs/path/export.csv --group-col variant --metric-col converted --unit-col user_id --expected-split 50/50
# 2. Only the sample-ratio check, from counts (PostHog exposure counts, ad-platform arm sizes)
python3 "$AB/hypothesis_tester.py" srm --counts control=50600,test=49400 --expected-split 50/50
# 3. Two-proportion z test from counts (then take the interval from statistical-analyst)
python3 "$AB/hypothesis_tester.py" proportion --successes-a 412 --trials-a 5000 --successes-b 471 --trials-b 5000
# 4. Sample size for a planned test
python3 "$AB/hypothesis_tester.py" sample-size --baseline 0.08 --mde 0.10 --daily-traffic 4000
```

`srm` is a fork addition (see `THIRD_PARTY_NOTICES.md`). Other subcommands (`ttest`, `chi-square`) are upstream and work on CSV files.

Exit codes: 0 the test ran and nothing undermines it; 1 a finding must be fixed before the result is used (SRM, cross-arm units, repeated units, small counts, underpowered plan); 2 unusable input (one `BLOCKED:` line on stderr). `--format json` returns the same report.

## Getting the export

The script reads a file. Export the per-user rows from the source of the test through `analytics-connection` (PostHog API or a read-only export from the client's database, where it has one), attach the query and date range to the task, then run the command on the file. If the export contains emails or other personal data, drop those columns before the file is attached.

## Troubleshooting

| Problem | Likely cause | Resolution |
|---|---|---|
| SAMPLE_RATIO_MISMATCH on a test that "looks fine" | Units lost or duplicated in one arm (redirects, bot filters, late assignment) | Do not read the result; find the leak, re-run on a clean window |
| `--expected-split` rejected | Parts do not match the number of arms | Give one weight per arm, for example `34/33/33` |
| Underpowered plan | The traffic you can get is below `sample-size` | Say so before the test starts; a longer run or a bigger effect is the choice, not a smaller sample |

## Related skills

- `ab-testing`: hypothesis, metric tiers, p-value wording, planning.
- `statistical-analyst`: the interval to report, test selection, review.
- `posthog-experiment-audit`: flag and exposure wiring for PostHog experiments.
- `analytics-team-checklist`: SRM before verdict is a checklist line.
