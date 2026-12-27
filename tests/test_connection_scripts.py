"""posthog_api.py and pg_read_export.py: read-only guards, dry-run, no secret in output (no network, stub psql)."""
import json
import os
import stat
import tempfile
import unittest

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

    def test_key_env_names_the_variable_that_must_be_set(self):
        env = dict(PH_ENV)
        missing = run(POSTHOG, "--key-env", "CLIENT_PH_KEY", "query", "SELECT 1", env=env)
        self.assertEqual(missing.returncode, 1, "the default key must not stand in for the named one")
        self.assertIn("CLIENT_PH_KEY", missing.stderr)
        value = run(POSTHOG, "--key-env", "phx_TESTKEY_NOT_REAL", "query", "SELECT 1", env=env)
        self.assertEqual(value.returncode, 1)


class PgReadExport(unittest.TestCase):
    URL = "postgresql://user:" + "SECRETPASS" + "@db.example.test:5432/postgres"  # split so the secret scan does not flag the fixture

    def test_dry_run_masks_the_url_and_sets_read_only_first(self):
        proc = run(PG, "--dry-run", "--env", "SUPABASE_DATABASE_URL", "--sql", "SELECT count(*) FROM events", "--out", "/abs/x.csv")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("<SUPABASE_DATABASE_URL>", proc.stdout)
        self.assertLess(proc.stdout.index("default_transaction_read_only = on"), proc.stdout.index("copy"))

    def test_write_statements_are_refused(self):
        for sql in ("DELETE FROM events", "SELECT 1; DROP TABLE events", "UPDATE events SET x = 1", "SELECT * FROM events FOR UPDATE",
                    "WITH x AS (DELETE FROM events RETURNING *) SELECT * FROM x", "SELECT 1 \\! ls", "SELECT pg_sleep(1) ; SELECT 2"):
            proc = run(PG, "--dry-run", "--env", "SUPABASE_DATABASE_URL", "--sql", sql, "--out", "/abs/x.csv")
            self.assertEqual(proc.returncode, 3, sql)

    def test_real_run_uses_psql_with_read_only_session_and_never_leaks_the_url(self):
        workdir = tempfile.mkdtemp(prefix="agency_psql_")
        log = os.path.join(workdir, "argv.log")
        stub = os.path.join(workdir, "psql")
        with open(stub, "w") as handle:
            handle.write('#!/bin/sh\nfor a in "$@"; do printf "%s\\n" "$a" >> "' + log + '"; done\n'
                         'echo "connection to $(eval echo \\${$#}) failed" >&2\nexit 2\n')
        os.chmod(stub, os.stat(stub).st_mode | stat.S_IEXEC)
        proc = run(PG, "--env", "SUPABASE_DATABASE_URL", "--sql", "SELECT 1", "--out", "/abs/x.csv",
                   env={"SUPABASE_DATABASE_URL": self.URL, "PATH": workdir + ":/usr/bin:/bin"})
        self.assertEqual(proc.returncode, 2)
        self.assertNotIn("SECRETPASS", proc.stdout + proc.stderr, "the connection string must be masked in errors")
        args = read(log).split("\n")
        self.assertEqual(args[args.index("-c") + 1], "set default_transaction_read_only = on")
        self.assertEqual([a for a in args if a][-1], self.URL)

    def test_missing_secret_and_missing_psql(self):
        self.assertEqual(run(PG, "--env", "SUPABASE_DATABASE_URL", "--sql", "SELECT 1", "--out", "/abs/x.csv").returncode, 1)
        proc = run(PG, "--env", "SUPABASE_DATABASE_URL", "--sql", "SELECT 1", "--out", "/abs/x.csv", env={"SUPABASE_DATABASE_URL": self.URL, "PATH": "/nonexistent"})
        self.assertEqual(proc.returncode, 1)
        self.assertIn("unknown", proc.stderr)
        self.assertEqual(run(PG, "--sql", "SELECT 1", "--out", "relative.csv", "--env", "SUPABASE_DATABASE_URL", "--dry-run").returncode, 1)

    def test_env_name_is_required_and_the_agency_database_is_never_a_default(self):
        env = {"SUPABASE_DATABASE_URL": self.URL}
        for extra in ((), ("--dry-run",), ("--env", "")):
            proc = run(PG, *extra, "--sql", "SELECT 1", "--out", "/abs/x.csv", env=env)
            self.assertEqual(proc.returncode, 1, extra)
            self.assertIn("--env", proc.stderr)
            self.assertNotIn("SECRETPASS", proc.stdout + proc.stderr)
        proc = run(PG, "--env", "CLIENT_DB_URL", "--sql", "SELECT 1", "--out", "/abs/x.csv", env=env)
        self.assertEqual(proc.returncode, 1, "another database's URL must not be used")
        self.assertIn("CLIENT_DB_URL is not set", proc.stderr)
        bad = run(PG, "--env", self.URL, "--sql", "SELECT 1", "--out", "/abs/x.csv")
        self.assertEqual(bad.returncode, 1)
        self.assertNotIn("SECRETPASS", bad.stdout + bad.stderr, "a value passed as a name is not echoed")

    def test_the_named_variable_is_the_one_used_and_masked(self):
        proc = run(PG, "--dry-run", "--env", "CLIENT_DB_URL", "--sql", "SELECT 1", "--out", "/abs/x.csv")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertIn("<CLIENT_DB_URL>", proc.stdout)


if __name__ == "__main__":
    unittest.main()
