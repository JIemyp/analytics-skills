"""product-analytics: retention analyzer on closed vs open cohorts; taxonomy auditor on first-party names."""
import unittest

from helpers import fixture, rules, run, run_json, skill

RETENTION = skill("product-analytics", "scripts", "retention_cohort_analyzer.py")
TAXONOMY = skill("product-analytics", "scripts", "event_taxonomy_auditor.py")


class Retention(unittest.TestCase):
    def test_closed_cohorts_only_is_clean(self):
        proc = run(RETENTION, fixture("retention_closed_only.json"), "--anchor", "4")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("Trend: stable", proc.stdout)

    def test_open_cohort_with_unobserved_offsets_left_off_is_not_judged(self):
        proc, rep = run_json(RETENTION, fixture("retention_open_cohort_truncated.json"), "--anchor", "4")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(rep["findings"], [])
        self.assertEqual(rep["trend"], "stable")
        self.assertNotIn(4, rep["table"]["2026-11-30"], "the open cohort has no W4 value: it is pending, not zero")

    def test_the_same_open_cohort_zero_filled_looks_like_a_collapse(self):
        proc, rep = run_json(RETENTION, fixture("retention_open_cohort_zero_filled.json"), "--anchor", "4")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(rep["trend"], "deteriorating")
        self.assertTrue(any("2026-11-30" in f["where"] for f in rep["findings"]))

    def test_closed_and_open_differ_only_by_how_the_open_cohort_is_exported(self):
        _, a = run_json(RETENTION, fixture("retention_open_cohort_truncated.json"), "--anchor", "4")
        _, b = run_json(RETENTION, fixture("retention_open_cohort_zero_filled.json"), "--anchor", "4")
        self.assertNotEqual(rules(a), rules(b))


class Taxonomy(unittest.TestCase):
    def test_first_party_names_pass(self):
        proc = run(TAXONOMY, fixture("events_first_party_ok.json"))
        self.assertEqual(proc.returncode, 0, proc.stdout)

    def test_email_property_and_pascal_case_are_flagged(self):
        proc = run(TAXONOMY, fixture("events_pii_and_pascal.json"))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("customer_email", proc.stdout)
        self.assertIn("starts with a capital", proc.stdout)
        # which is why the skill says: never run it on Meta event names such as Purchase / AddToCart


if __name__ == "__main__":
    unittest.main()
