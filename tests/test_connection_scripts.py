"""posthog_api.py and pg_read_export.py: read-only guards, dry-run, no secret in output (no network, stub API)."""
import json
import os
import runpy
import tempfile
import unittest
from unittest import mock

from helpers import read, run, skill

POSTHOG = skill("analytics-connection", "scripts", "posthog_api.py")
PG = skill("analytics-connection", "scripts", "pg_read_export.py")
PH_ENV = {"POSTHOG_PERSONAL_API_KEY": "phx_TESTKEY_NOT_REAL", "POSTHOG_PROJECT_ID": "999999", "POSTHOG_HOST": "https://eu.posthog.test"}


class PostHogApi(unittest.TestCase):
    def test_select_is_allowed_and_targets_the_project(self):
        proc = run(POSTHOG, "--dry-run", "query", "SELECT event, count() FROM events GROUP BY event", env=PH_ENV)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["url"], "https://eu.posthog.test/api/projects/999999/query/")
        self.assertEqual(out["body"]["query"]["kind"], "HogQLQuery")
        self.assertNotIn("TESTKEY", proc.stdout, "the key is never printed")

    def test_write_sql_is_refused(self):
        for sql in ("DELETE FROM events", "SELECT 1; DROP TABLE events", "ALTER TABLE events DELETE WHERE 1", "INSERT INTO events VALUES (1)"):
            proc = run(POSTHOG, "--dry-run", "query", sql, env=PH_ENV)
            self.assertEqual(proc.returncode, 3, sql)
            self.assertIn("REFUSED", proc.stderr)

    def test_word_inside_a_string_literal_is_not_a_write(self):
        proc = run(POSTHOG, "--dry-run", "query", "SELECT count() FROM events WHERE properties.note = 'delete me'", env=PH_ENV)
        self.assertEqual(proc.returncode, 0, proc.stderr)

    def test_get_is_confined_to_the_configured_project(self):
        ok = run(POSTHOG, "--dry-run", "get", "/api/projects/@project/feature_flags/", env=PH_ENV)
        self.assertEqual(ok.returncode, 0, ok.stderr)
        self.assertIn("/api/projects/999999/feature_flags/", ok.stdout)
        for path in ("/api/projects/999/feature_flags/", "/api/organizations/@current/", "https://evil.test/api/projects/999999/x", "/api/projects/999999/../../users/@me/"):
            self.assertEqual(run(POSTHOG, "--dry-run", "get", path, env=PH_ENV).returncode, 3, path)

    def test_missing_secret_names_are_a_config_error(self):
        proc = run(POSTHOG, "query", "SELECT 1")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("POSTHOG_PERSONAL_API_KEY", proc.stderr)
        self.assertIn("unknown", proc.stderr)


class PgReadExport(unittest.TestCase):
    TOKEN = "sbp_" + "TESTTOKEN_NOT_REAL"

    def test_dry_run_masks_the_token_and_is_read_only(self):
        proc = run(PG, "--dry-run", "--sql", "SELECT count(*) AS n FROM events", "--out", "/abs/x.csv", env={"SUPABASE_ACCESS_TOKEN": self.TOKEN})
        self.assertEqual(proc.returncode, 0, proc.stderr)
        out = json.loads(proc.stdout)
        self.assertEqual(out["project"], "greespi-platform")
        self.assertIs(out["body"]["read_only"], True)
        self.assertNotIn("TESTTOKEN", proc.stdout)

    def test_write_statements_are_refused(self):
        for sql in ("DELETE FROM events", "SELECT 1; DROP TABLE events", "UPDATE events SET x = 1", "SELECT * FROM events FOR UPDATE",
                    "WITH x AS (DELETE FROM events RETURNING *) SELECT * FROM x", "SELECT 1 \\! ls", "SELECT pg_sleep(1) ; SELECT 2"):
            proc = run(PG, "--dry-run", "--sql", sql, "--out", "/abs/x.csv")
            self.assertEqual(proc.returncode, 3, sql)

    def test_query_goes_to_the_named_project_read_only(self):
        out = os.path.join(tempfile.mkdtemp(prefix="greespi_pg_"), "x.csv")
        module = runpy.run_path(PG)
        calls = []

        def fake(url, token, body=None):
            calls.append((url, body))
            if body is None:
                return [{"id": "oldref", "name": "greespi-dashboard"}, {"id": "newref", "name": "greespi-platform"}]
            return [{"day": "2026-12-28", "n": 3}]

        with mock.patch.dict(module["main"].__globals__, {"call": fake}), mock.patch.dict(os.environ, {"SUPABASE_ACCESS_TOKEN": self.TOKEN}):
            self.assertEqual(module["main"](["--sql", "SELECT 1", "--out", out]), 0)
        self.assertTrue(calls[1][0].endswith("/newref/database/query"))
        self.assertIs(calls[1][1]["read_only"], True)
        self.assertEqual(read(out).splitlines(), ["day,n", "2026-12-28,3"])

    def test_missing_secret_and_relative_path(self):
        proc = run(PG, "--sql", "SELECT 1", "--out", "/abs/x.csv")
        self.assertEqual(proc.returncode, 1)
        self.assertIn("unknown", proc.stderr)
        self.assertEqual(run(PG, "--sql", "SELECT 1", "--out", "relative.csv", "--dry-run").returncode, 1)


if __name__ == "__main__":
    unittest.main()
