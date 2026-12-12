"""statistical-analyst: self-tests against published values, the adjusted-alpha interval fix, the verdict text fix."""
import json
import unittest

from helpers import run, skill

RUN_TEST = skill("statistical-analyst", "scripts", "run_test.py")
EXPERIMENT = skill("statistical-analyst", "assets", "sample_experiment.json")


def result(*extra):
    proc = run(RUN_TEST, "--input", EXPERIMENT, "--format", "json", *extra)
    return proc, json.loads(proc.stdout)


class SelfTests(unittest.TestCase):
    def test_distribution_selftest(self):
        proc = run(skill("statistical-analyst", "scripts", "stats_core.py"), "--selftest")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("18/18 passed", proc.stdout)

    def test_test_impl_selftest(self):
        proc = run(skill("statistical-analyst", "scripts", "test_impl.py"), "--selftest")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("6/6 passed", proc.stdout)


class AdjustedInterval(unittest.TestCase):
    def test_interval_widens_with_comparisons(self):
        _, one = result()
        _, four = result("--comparisons", "4")
        self.assertEqual(four["adjusted_alpha"], 0.0125)
        self.assertLess(four["ci"][0], one["ci"][0])
        self.assertGreater(four["ci"][1], one["ci"][1])
        self.assertEqual(one["p_value"], four["p_value"], "only the interval and the threshold change, not the p-value")

    def test_interval_and_verdict_agree(self):
        # p = 0.0376 is significant at 0.05 but not at 0.0125; the interval must then span zero
        _, four = result("--comparisons", "4")
        self.assertFalse(four["significant"])
        self.assertLess(four["ci"][0], 0)
        _, one = result()
        self.assertTrue(one["significant"])
        self.assertGreater(one["ci"][0], 0)

    def test_printed_label_names_the_real_level(self):
        proc = run(RUN_TEST, "--input", EXPERIMENT, "--comparisons", "4")
        self.assertIn("98.75% CI", proc.stdout)


class VerdictText(unittest.TestCase):
    def test_no_negligible_so_ignore_it_verdict(self):
        _, one = result()
        self.assertEqual(one["effect_size"]["reading"], "negligible")  # Cohen's h = 0.04 for a 14% relative lift
        self.assertNotIn("trivial differences", one["verdict"])
        self.assertIn("smallest effect worth acting on", one["verdict"])
        self.assertIn("convention, not a business threshold", one["verdict"])


if __name__ == "__main__":
    unittest.main()
