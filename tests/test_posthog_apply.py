"""posthog_api.py apply: preview writes nothing, hash gate, execute with read-back, allowlist, no key in output (mocked HTTP)."""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
from unittest import mock

from helpers import skill

SPEC = importlib.util.spec_from_file_location("posthog_api", skill("analytics-connection", "scripts", "posthog_api.py"))
ph = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ph)

KEY = "phx_TESTKEY_NOT_REAL"
ENV = {"POSTHOG_PERSONAL_API_KEY": KEY, "POSTHOG_PROJECT_ID": "999999", "POSTHOG_HOST": "https://eu.posthog.test"}
PLAN = {"description": "rename annotation, create cohort", "operations": [
    {"method": "PATCH", "path": "/api/projects/@project/annotations/7/", "body": {"content": "new"},
     "readBackPath": "/api/projects/@project/annotations/7/"},
    {"method": "POST", "path": "/api/projects/@project/cohorts/", "body": {"name": "c1", "groups": []},
     "readBackPath": "/api/projects/@project/cohorts/?search=c1"},
]}


class FakeHttp:
    def __init__(self, fail_on=None):
        self.calls = []
        self.fail_on = fail_on

    def __call__(self, method, url, key, body=None):
        self.calls.append((method, url, body))
        assert key == KEY
        if self.fail_on and method == self.fail_on:
            return 500, "boom"
        if method == "GET":
            return 200, json.dumps({"content": "old", "url": url})
        return 200, json.dumps({"id": 1})


def apply(plan, *flags, fake=None):
    fake = fake or FakeHttp()
    with tempfile.TemporaryDirectory() as tmp:
        path = os.path.join(tmp, "plan.json")
        with open(path, "w") as handle:
            json.dump(plan, handle)
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, ENV), mock.patch.object(ph, "request", fake), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = ph.main(["apply", path] + list(flags))
    return code, out.getvalue(), err.getvalue(), fake


class Apply(unittest.TestCase):
    def test_preview_writes_nothing_and_hash_is_stable(self):
        code, out, err, fake = apply(PLAN, "--preview")
        self.assertEqual(code, 0, err)
        self.assertEqual({c[0] for c in fake.calls}, {"GET"})
        data = json.loads(out)
        self.assertEqual(data["planHash"], ph.plan_hash(PLAN))
        reordered = {"operations": PLAN["operations"], "description": PLAN["description"]}
        self.assertEqual(ph.plan_hash(reordered), data["planHash"])
        op = data["operations"][0]
        self.assertEqual(op["before"], {"content": "old"})
        self.assertEqual(op["after"], {"content": "new"})
        self.assertIn("old", op["undo"])
        self.assertIn("999999", fake.calls[0][1])
        self.assertEqual(apply(PLAN, "--preview")[1], out)

    def test_execute_with_wrong_hash_is_refused_and_writes_nothing(self):
        code, out, err, fake = apply(PLAN, "--execute", "--approved-hash", "0" * 64)
        self.assertEqual(code, 3)
        self.assertIn("REFUSED", err)
        self.assertEqual(fake.calls, [])
        self.assertEqual(apply(PLAN, "--execute")[0], 3)

    def test_execute_with_right_hash_applies_in_order_and_reads_back(self):
        code, out, err, fake = apply(PLAN, "--execute", "--approved-hash", ph.plan_hash(PLAN))
        self.assertEqual(code, 0, err)
        self.assertEqual([c[0] for c in fake.calls], ["PATCH", "GET", "POST", "GET"])
        self.assertEqual(fake.calls[0][2], {"content": "new"})
        results = json.loads(out)["results"]
        self.assertEqual(len(results), 2)
        self.assertEqual(results[0]["readBack"]["content"], "old")  # the live read-back is reported as is

    def test_execute_stops_at_first_failure(self):
        code, out, err, fake = apply(PLAN, "--execute", "--approved-hash", ph.plan_hash(PLAN), fake=FakeHttp(fail_on="PATCH"))
        self.assertEqual(code, 2)
        self.assertEqual([c[0] for c in fake.calls], ["PATCH"])
        self.assertIn("STOPPED", err)

    def test_non_allowlisted_paths_are_refused_with_exit_3(self):
        bad = [
            ("PATCH", "/api/projects/@project/feature_flags/5/", {"active": False}),
            ("POST", "/api/projects/@project/insights/", {"name": "x"}),
            ("PATCH", "/api/projects/@project/hog_functions/abc/../../feature_flags/5/", {"a": 1}),
            ("PATCH", "/api/projects/123/annotations/7/", {"content": "x"}),
            ("PATCH", "/api/organizations/@current/", {"name": "x"}),
            ("PUT", "/api/projects/@project/annotations/7/", {"content": "x"}),
            ("PATCH", "/api/projects/@project/", {"name": "renamed"}),
            ("PATCH", "/api/projects/@project/", {"test_account_filters": [], "name": "x"}),
            ("POST", "/api/projects/@project/annotations/7/", {"content": "x"}),
            ("PATCH", "/api/projects/@project/annotations/", {"content": "x"}),
        ]
        for method, path, body in bad:
            plan = {"operations": [{"method": method, "path": path, "body": body, "readBackPath": "/api/projects/@project/annotations/"}]}
            code, out, err, fake = apply(plan, "--preview")
            self.assertEqual(code, 3, (method, path))
            self.assertEqual(fake.calls, [], path)
        plan = {"operations": [{"method": "PATCH", "path": "/api/projects/@project/annotations/7/", "body": {"content": "x"},
                                "readBackPath": "/api/projects/@project/feature_flags/"}]}
        self.assertEqual(apply(plan, "--preview")[0], 3)

    def test_allowed_settings_and_hog_function(self):
        plan = {"operations": [
            {"method": "PATCH", "path": "/api/projects/@project/", "body": {"test_account_filters": []}, "readBackPath": "/api/projects/@project/"},
            {"method": "PATCH", "path": "/api/projects/@project/hog_functions/abc-1/", "body": {"enabled": False}, "readBackPath": "/api/projects/@project/hog_functions/abc-1/"},
        ]}
        self.assertEqual(apply(plan, "--preview")[0], 0)

    def test_key_never_appears_in_output(self):
        for flags in (("--preview",), ("--execute", "--approved-hash", ph.plan_hash(PLAN)), ("--execute", "--approved-hash", "bad")):
            _, out, err, _ = apply(PLAN, *flags)
            self.assertNotIn(KEY, out + err)
            self.assertNotIn("TESTKEY", out + err)

    def test_key_env_selects_the_key_and_the_default_stays(self):
        for flags, env_name in (([], "POSTHOG_PERSONAL_API_KEY"), (["--key-env", "CLIENT_PH_KEY"], "CLIENT_PH_KEY")):
            env = {env_name: KEY, "POSTHOG_PROJECT_ID": "999999", "POSTHOG_HOST": "https://eu.posthog.test"}
            fake, out = FakeHttp(), io.StringIO()  # FakeHttp asserts the key it receives
            with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(ph, "request", fake), contextlib.redirect_stdout(out):
                self.assertEqual(ph.main(flags + ["get", "/api/projects/@project/cohorts/"]), 0, env_name)
            self.assertEqual(len(fake.calls), 1)
            self.assertNotIn(KEY, out.getvalue())

    def test_dry_run_needs_no_key_and_no_network(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "plan.json")
            with open(path, "w") as handle:
                json.dump(PLAN, handle)
            out = io.StringIO()
            with mock.patch.dict(os.environ, {}, clear=True), mock.patch.object(ph, "request", side_effect=AssertionError("network")), contextlib.redirect_stdout(out):
                self.assertEqual(ph.main(["--dry-run", "apply", path, "--preview"]), 0)
        self.assertEqual(json.loads(out.getvalue())["planHash"], ph.plan_hash(PLAN))


if __name__ == "__main__":
    unittest.main()
