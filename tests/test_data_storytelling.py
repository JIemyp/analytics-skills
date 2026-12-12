"""data-storytelling: the number checker catches a percentage-point vs percent mix-up."""
import unittest

from helpers import fixture, rules, run, run_json, skill

NUMBERS = skill("data-storytelling", "scripts", "number_checker.py")
FINDINGS = skill("data-storytelling", "scripts", "finding_checker.py")


class NumberChecker(unittest.TestCase):
    def test_percent_vs_percentage_points_is_caught(self):
        proc, rep = run_json(NUMBERS, fixture("results.csv"), fixture("draft_mixup.md"))
        self.assertEqual(proc.returncode, 1)
        mix = [f for f in rep["findings"] if f["rule"] == "pct-vs-pp"]
        self.assertTrue(mix, rules(rep))
        self.assertIn("percentage points", mix[0]["problem"])
        self.assertIn("0.9", mix[0]["problem"])

    def test_the_correct_wording_passes_and_gives_a_ledger(self):
        proc = run(NUMBERS, fixture("results.csv"), fixture("draft_correct.md"))
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS", proc.stdout)

    def test_unusable_inputs_exit_2_with_one_line(self):
        proc = run(NUMBERS, fixture("nope.csv"), fixture("draft_correct.md"))
        self.assertEqual(proc.returncode, 2)
        self.assertIn("BLOCKED", proc.stderr)


class FindingChecker(unittest.TestCase):
    def test_topic_title_and_causal_verbs(self):
        proc, rep = run_json(FINDINGS, skill("data-storytelling", "assets", "flawed_story_draft.md"),
                             "--data", skill("data-storytelling", "assets", "flawed_survey.csv"))
        self.assertEqual(proc.returncode, 1)
        self.assertTrue(set(rules(rep)) & {"title-not-a-finding", "causal-language", "small-n-no-caveat"}, rules(rep))


if __name__ == "__main__":
    unittest.main()
