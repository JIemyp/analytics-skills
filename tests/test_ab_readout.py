"""ab-test-readout: SRM alarm at p < 0.001 on known splits, cross-arm and repeated users, sample size."""
import unittest

from helpers import fixture, rules, run, run_json, skill

TESTER = skill("ab-test-readout", "scripts", "hypothesis_tester.py")
AB = ("abtest", "--group-col", "variant", "--metric-col", "converted", "--unit-col", "user_id", "--expected-split", "50/50")


class Srm(unittest.TestCase):
    def test_srm_alarm_on_known_split_from_counts(self):
        # 50,600 vs 49,400 is 2.4% off a 50/50 plan: chi-square 14.4, p = 0.00015 < 0.001
        proc, rep = run_json(TESTER, "srm", "--counts", "control=50600,test=49400", "--expected-split", "50/50")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(rules(rep), ["SAMPLE_RATIO_MISMATCH"])
        self.assertAlmostEqual(rep["srm"]["chi2"], 14.4, places=1)
        self.assertLess(rep["srm"]["p_value"], 0.001)
        self.assertGreater(rep["srm"]["p_value"], 0.0001)

    def test_ten_percent_imbalance_on_tiny_counts_is_noise(self):
        # 105 vs 95 is 10% off but p = 0.48: the old "about 5%" rule would have flagged it
        proc, rep = run_json(TESTER, "srm", "--counts", "a=105,b=95")
        self.assertEqual(proc.returncode, 0)
        self.assertEqual(rules(rep), [])
        self.assertAlmostEqual(rep["srm"]["p_value"], 0.4795, places=3)

    def test_srm_respects_a_planned_unequal_split(self):
        ok = run(TESTER, "srm", "--counts", "a=9000,b=1000", "--expected-split", "90/10")
        self.assertEqual(ok.returncode, 0, ok.stdout)
        bad = run(TESTER, "srm", "--counts", "a=9000,b=1000", "--expected-split", "50/50")
        self.assertEqual(bad.returncode, 1)

    def test_srm_input_errors_exit_2(self):
        for args in (["--counts", "a=1"], ["--counts", "a=x,b=2"], ["--counts", "a=5,b=0"]):
            self.assertEqual(run(TESTER, "srm", *args).returncode, 2, args)
        self.assertEqual(run(TESTER, "srm", "--counts", "a=5,b=5", "--expected-split", "50/30/20").returncode, 2)

    def test_srm_on_a_per_user_export(self):
        proc, rep = run_json(TESTER, *AB, "--file", fixture("ab_srm_60_40.csv"))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("SAMPLE_RATIO_MISMATCH", rules(rep))
        self.assertEqual(rep["srm"]["observed"], {"control": 600, "treatment": 400})
        self.assertIn("UNRELIABLE", rep["readings"][0])

    def test_clean_export_has_no_findings(self):
        proc, rep = run_json(TESTER, *AB, "--file", fixture("ab_clean_50_50.csv"))
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertEqual(rules(rep), [])
        self.assertGreater(rep["srm"]["p_value"], 0.99)


class Contamination(unittest.TestCase):
    def test_user_in_both_arms(self):
        proc, rep = run_json(TESTER, *AB, "--file", fixture("ab_cross_arm.csv"))
        self.assertEqual(proc.returncode, 1)
        cross = [f for f in rep["findings"] if f["rule"] == "CROSS_ARM_UNITS"]
        self.assertEqual(len(cross), 1)
        self.assertEqual(cross[0]["evidence"]["count"], 5)
        self.assertEqual(cross[0]["severity"], "high")
        self.assertNotIn("SAMPLE_RATIO_MISMATCH", rules(rep), "the arms are balanced: only the leak is the problem")

    def test_repeated_rows_in_one_arm(self):
        proc, rep = run_json(TESTER, *AB, "--file", fixture("ab_repeated_rows.csv"))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("REPEATED_UNITS", rules(rep))


class Sizing(unittest.TestCase):
    def test_sample_size_matches_the_reference_table(self):
        # ab-testing quick table: 3% baseline, +20% relative lift -> about 14k per variant
        proc, rep = run_json(TESTER, "sample-size", "--baseline", "0.03", "--mde", "0.20")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertGreater(rep["sample_size"]["per_group"], 13500)
        self.assertLess(rep["sample_size"]["per_group"], 14500)

    def test_proportion_runs(self):
        proc = run(TESTER, "proportion", "--successes-a", "412", "--trials-a", "5000", "--successes-b", "471", "--trials-b", "5000")
        self.assertEqual(proc.returncode, 0, proc.stdout)


if __name__ == "__main__":
    unittest.main()
