"""posthog-debugger: static page check against a local server, masked token, proxy-host comparison, debug false positive."""
import http.server
import json
import os
import shutil
import subprocess
import threading
import unittest

from helpers import read, run, skill

SCRIPT = skill("posthog-debugger", "scripts", "ph_page_check.py")
INSPECT_JS = skill("posthog-debugger", "scripts", "ph_inspect.js")
TOKEN = "phc" + "_" + "ABCDEFGHIJKLMNOPQRSTUVWX"  # built in two parts so the secret scan does not flag the fixture
PAGE = ("<html><head><script>!function(){}();posthog.init('%s', {api_host: 'https://t.proxy-example.test', debug: true});</script>"
        "<script src='https://www.googletagmanager.com/gtm.js?id=GTM-TESTABC'></script>"
        "<script>fbq('init','1');ttq.load('X');</script></head><body>shop</body></html>") % TOKEN


class Handler(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        body = PAGE.encode()
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def log_message(self, *args):
        pass


class StaticCheck(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.HTTPServer(("127.0.0.1", 0), Handler)
        cls.url = "http://127.0.0.1:%d/" % cls.server.server_address[1]
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def check(self, *extra):
        proc = run(SCRIPT, "--url", self.url, "--format", "json", *extra)
        return proc, (json.loads(proc.stdout) if proc.stdout.strip() else None)

    def by_name(self, rep):
        return {r["check"]: r for r in rep["results"]}

    def test_finds_posthog_gtm_and_tags_and_masks_the_token(self):
        proc, rep = self.check("--expected-host", "t.proxy-example.test")
        self.assertEqual(proc.returncode, 0, proc.stdout)
        res = self.by_name(rep)
        self.assertEqual(res["posthog_present_in_html"]["status"], "pass")
        self.assertIn("GTM-TESTABC", res["gtm_containers"]["evidence"])
        self.assertIn("meta pixel", res["other_tags_in_html"]["evidence"])
        self.assertIn("tiktok pixel", res["other_tags_in_html"]["evidence"])
        self.assertNotIn(TOKEN, proc.stdout, "the full token must never be printed")
        self.assertIn("phc_ABCD...", proc.stdout)

    def test_wrong_proxy_host_is_a_fail(self):
        proc, rep = self.check("--expected-host", "other-host.test")
        self.assertEqual(proc.returncode, 1)
        self.assertEqual(self.by_name(rep)["api_host_is_expected_proxy"]["status"], "fail")

    def test_without_an_expected_host_it_is_unknown_not_pass(self):
        proc, rep = self.check()
        self.assertEqual(self.by_name(rep)["api_host_is_expected_proxy"]["status"], "unknown")

    def test_browser_part_is_unknown_when_not_requested_or_not_installed(self):
        _, rep = self.check()
        self.assertEqual(self.by_name(rep)["browser_inspection"]["status"], "unknown")
        _, rep = self.check("--browser")
        status = self.by_name(rep)["browser_inspection"]["status"]
        self.assertIn(status, ("unknown", "pass"))  # pass only on a machine that really has Playwright and a browser

    def test_unreachable_page_exits_2(self):
        proc = run(SCRIPT, "--url", "http://127.0.0.1:9/")
        self.assertEqual(proc.returncode, 2)

    def test_statuses_are_plain_words_without_emojis(self):
        proc = run(SCRIPT, "--url", self.url)
        self.assertTrue(all(ord(c) < 128 for c in proc.stdout))


@unittest.skipUnless(shutil.which("node"), "node not available to run ph_inspect.js")
class InspectScript(unittest.TestCase):
    def inspect(self, search, debug=True, hostname="shop.example.test"):
        driver = r"""
const vm = require('vm'), fs = require('fs');
const js = fs.readFileSync(process.argv[1], 'utf8');
const cfg = {token: '%s', api_host: 'https://t.proxy-example.test', debug: %s, autocapture: true, capture_pageview: true, persistence: 'localStorage+cookie'};
const ph = {config: cfg, get_distinct_id: () => 'anon-id', has_opted_out_capturing: () => false, version: '1.0'};
const sandbox = {window: {location: {search: process.argv[2], hostname: process.argv[3]}, __POSTHOG_INSTANCES__: undefined}, posthog: ph, URLSearchParams};
sandbox.window.posthog = ph;
console.log(JSON.stringify(vm.runInNewContext(js, sandbox)));
""" % (TOKEN, "true" if debug else "false")
        proc = subprocess.run(["node", "-e", driver, INSPECT_JS, search, hostname], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stderr)
        return json.loads(proc.stdout)

    def test_debug_added_by_this_run_is_not_a_production_finding(self):
        out = self.inspect("?__posthog_debug=true")
        self.assertFalse([i for i in out["issues"] if "debug" in i], out["issues"])
        self.assertTrue([u for u in out["unknown"] if "this run added" in u], out["unknown"])

    def test_debug_left_on_by_the_site_is_a_finding(self):
        out = self.inspect("")
        self.assertTrue([i for i in out["issues"] if "debug mode is enabled in production" in i], out["issues"])

    def test_token_is_masked_and_internal_fields_are_unknown_not_failures(self):
        out = self.inspect("")
        self.assertNotIn("ABCDEFGHIJKLMNOPQRSTUVWX", json.dumps(out))
        self.assertTrue(out["token"].startswith("phc_ABCD..."))
        self.assertTrue([u for u in out["unknown"] if "__POSTHOG_INSTANCES__" in u])
        self.assertFalse([i for i in out["issues"] if "instances" in i.lower()])


if __name__ == "__main__":
    unittest.main()
