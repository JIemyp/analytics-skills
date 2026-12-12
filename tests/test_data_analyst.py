"""data-analyst: profiler exit codes, SQL linter, and the two SQL fixes in SKILL.md."""
import os
import re
import unittest

from helpers import fixture, read, rules, run, run_json, skill

PROFILER = skill("data-analyst", "scripts", "data_profiler.py")
LINTER = skill("data-analyst", "scripts", "query_optimizer.py")


class Profiler(unittest.TestCase):
    def test_exit_0_on_sound_export(self):
        proc = run(PROFILER, fixture("orders_sound.csv"))
        self.assertEqual(proc.returncode, 0, proc.stdout)
        self.assertIn("PASS", proc.stdout)

    def test_exit_1_on_flawed_export_and_names_the_problems(self):
        proc, rep = run_json(PROFILER, fixture("orders_flawed.csv"))
        self.assertEqual(proc.returncode, 1)
        found = set(rules(rep))
        self.assertTrue({"DUPLICATE_KEY", "INVALID_DATE", "PLACEHOLDER_NULLS", "LABEL_VARIANTS"} <= found, found)

    def test_exit_2_on_missing_and_empty_file(self):
        missing = run(PROFILER, fixture("does_not_exist.csv"))
        self.assertEqual(missing.returncode, 2)
        self.assertIn("BLOCKED", missing.stderr)
        empty = os.path.join(os.environ.get("TMPDIR", "/tmp"), "greespi_empty_%d.csv" % os.getpid())
        open(empty, "w").close()
        try:
            self.assertEqual(run(PROFILER, empty).returncode, 2)
        finally:
            os.unlink(empty)


class SqlLinter(unittest.TestCase):
    def test_equals_null_is_caught(self):
        proc, rep = run_json(LINTER, fixture("query_null.sql"))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("EQUALS_NULL", rules(rep))
        self.assertEqual([f for f in rep["findings"] if f["rule"] == "EQUALS_NULL"][0]["severity"], "high")

    def test_unguarded_division_is_caught_and_nullif_passes(self):
        proc, rep = run_json(LINTER, fixture("query_unguarded_division.sql"))
        self.assertEqual(proc.returncode, 1)
        self.assertIn("UNGUARDED_DIVISION", rules(rep))
        self.assertEqual(run(LINTER, fixture("query_ok.sql")).returncode, 0)

    def test_skill_sql_examples_pass_the_linter_that_the_skill_demands(self):
        """SKILL.md says its SQL must pass query_optimizer.py (exit 0). The upstream growth SQL did not."""
        text = read(skill("data-analyst", "SKILL.md"))
        blocks = re.findall(r"```sql\n(.*?)```", text, re.S)
        growth = [b for b in blocks if "growth_pct" in b]
        cohort = [b for b in blocks if "months_since" in b]
        self.assertTrue(growth and cohort)
        self.assertIn("NULLIF(prev_revenue, 0)", growth[0])
        self.assertIn("EXTRACT(YEAR FROM AGE(order_month, cohort_month)) * 12", cohort[0])
        for name, block in (("growth", growth[0]), ("cohort", cohort[0])):
            with self.subTest(sql=name):
                proc, rep = run_json(LINTER, "--sql", block)
                bad = [f for f in rep["findings"] if f["severity"] in ("high", "medium") and f["rule"] != "UNION_VS_UNION_ALL"]
                self.assertEqual(bad, [], bad)

    def test_old_cohort_expression_is_gone(self):
        text = read(skill("data-analyst", "SKILL.md"))
        self.assertNotIn("EXTRACT(MONTH FROM AGE(order_month, cohort_month)) AS months_since", text)
        self.assertNotIn("/ prev_revenue * 100", text)


if __name__ == "__main__":
    unittest.main()
