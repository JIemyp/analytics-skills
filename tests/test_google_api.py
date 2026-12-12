"""google_api.py: read-only allowlist, dry-run, token signing (no network, synthetic key generated at run time)."""
import base64
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import read, run, skill

SCRIPT = skill("ga4-data-api", "scripts", "google_api.py")
DATA = "https://analyticsdata.googleapis.com/v1beta/properties/123456789"
ADMIN = "https://analyticsadmin.googleapis.com/v1beta"
sys.path.insert(0, os.path.dirname(SCRIPT))
import google_api  # noqa: E402


class Allowlist(unittest.TestCase):
    def refused(self, method, url):
        with self.assertRaises(google_api.Refused):
            google_api.check_url(method, url)

    def test_reports_and_reads_are_allowed(self):
        for method, url in (
            ("POST", DATA + ":runReport"), ("POST", DATA + ":batchRunReports"), ("POST", DATA + ":checkCompatibility"),
            ("POST", ADMIN + "/accounts/123:searchChangeHistoryEvents"), ("POST", "https://analyticsadmin.googleapis.com/v1alpha/properties/9:runAccessReport"),
            ("GET", ADMIN + "/properties/123456789/keyEvents"), ("GET", "https://tagmanager.googleapis.com/tagmanager/v2/accounts"),
            ("GET", DATA + "/metadata"),
        ):
            google_api.check_url(method, url)

    def test_writes_are_refused(self):
        self.refused("POST", ADMIN + "/properties/123456789/keyEvents")                 # create a key event
        self.refused("POST", ADMIN + "/properties/123456789/customDimensions")
        self.refused("POST", ADMIN + "/properties/123456789/dataStreams/1/measurementProtocolSecrets")
        self.refused("POST", ADMIN + "/properties/123456789:submitUserDeletionRequest")
        self.refused("POST", "https://tagmanager.googleapis.com/tagmanager/v2/accounts/1/containers/2/workspaces/3/tags")
        self.refused("POST", "https://tagmanager.googleapis.com/tagmanager/v2/accounts/1/containers/2/versions/4:publish")
        for method in ("PUT", "PATCH", "DELETE"):
            self.refused(method, ADMIN + "/properties/123456789")

    def test_other_hosts_and_tricks_are_refused(self):
        self.refused("GET", "https://evil.example.com/v1beta/properties/1")
        self.refused("GET", "http://analyticsdata.googleapis.com/v1beta/properties/1/metadata")
        self.refused("GET", "https://analyticsdata.googleapis.com@evil.example.com/x")
        self.refused("GET", "https://analyticsdata.googleapis.com:8443/v1beta/properties/1/metadata")
        self.refused("POST", DATA + ":runReport/../keyEvents")

    def test_cli_exit_codes(self):
        body = os.path.join(tempfile.gettempdir(), "greespi_body_%d.json" % os.getpid())
        with open(body, "w") as handle:
            handle.write('{"metrics": []}')
        try:
            ok = run(SCRIPT, "--dry-run", "post", DATA + ":runReport", "--body", body)
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads(ok.stdout)["scopes"], [
                "https://www.googleapis.com/auth/analytics.readonly", "https://www.googleapis.com/auth/tagmanager.readonly"])
            refused = run(SCRIPT, "--dry-run", "post", ADMIN + "/properties/123456789/keyEvents", "--body", body)
            self.assertEqual(refused.returncode, 3)
            self.assertIn("REFUSED", refused.stderr)
        finally:
            os.unlink(body)

    def test_property_placeholder_is_filled_from_the_environment(self):
        body = os.path.join(tempfile.gettempdir(), "greespi_body_ph_%d.json" % os.getpid())
        with open(body, "w") as handle:
            handle.write('{"metrics": []}')
        url = "https://analyticsdata.googleapis.com/v1beta/properties/{GA4_PROPERTY_ID}:runReport"
        try:
            ok = run(SCRIPT, "--dry-run", "post", url, "--body", body, env={"GA4_PROPERTY_ID": "123456789"})
            self.assertEqual(ok.returncode, 0, ok.stderr)
            self.assertEqual(json.loads(ok.stdout)["url"], DATA + ":runReport")
            missing = run(SCRIPT, "--dry-run", "post", url, "--body", body)
            self.assertEqual(missing.returncode, 1)
            self.assertIn("GA4_PROPERTY_ID", missing.stderr)
            for bad in ("12/../9", "abc", " "):
                self.assertEqual(run(SCRIPT, "--dry-run", "post", url, "--body", body, env={"GA4_PROPERTY_ID": bad}).returncode, 1, bad)
            # the allowlist still judges the expanded URL: a write path with the placeholder is refused
            refused = run(SCRIPT, "--dry-run", "post", ADMIN + "/properties/{GA4_PROPERTY_ID}/keyEvents", "--body", body,
                          env={"GA4_PROPERTY_ID": "123456789"})
            self.assertEqual(refused.returncode, 3)
            # a URL without the placeholder needs no variable
            plain = run(SCRIPT, "--dry-run", "get", "https://tagmanager.googleapis.com/tagmanager/v2/accounts")
            self.assertEqual(plain.returncode, 0, plain.stderr)
        finally:
            os.unlink(body)

    def test_scopes_are_read_only(self):
        for scope in google_api.SCOPES:
            self.assertTrue(scope.endswith(".readonly"))
        self.assertNotIn("edit", " ".join(google_api.SCOPES))


@unittest.skipUnless(shutil.which("openssl"), "openssl binary not available")
class Signing(unittest.TestCase):
    def test_token_signature_verifies_and_key_is_not_left_on_disk(self):
        workdir = tempfile.mkdtemp(prefix="greespi_sig_")
        try:
            key = os.path.join(workdir, "k.pem")
            pub = os.path.join(workdir, "p.pem")
            subprocess.run(["openssl", "genrsa", "-out", key, "2048"], check=True, capture_output=True)
            subprocess.run(["openssl", "rsa", "-in", key, "-pubout", "-out", pub], check=True, capture_output=True)
            sa = {"client_email": "reader@example-project.iam.gserviceaccount.com", "private_key": read(key)}
            before = set(os.listdir(tempfile.gettempdir()))
            jwt = google_api.sign_jwt(sa, now=1_700_000_000)
            after = set(os.listdir(tempfile.gettempdir()))
            self.assertEqual([n for n in after - before if n.startswith("sa-")], [], "temp key file must be deleted")
            header, claims, signature = jwt.split(".")
            pad = lambda s: s + "=" * (-len(s) % 4)  # noqa: E731
            payload = json.loads(base64.urlsafe_b64decode(pad(claims)))
            self.assertEqual(payload["iss"], sa["client_email"])
            self.assertEqual(payload["exp"] - payload["iat"], 3600)
            self.assertEqual(payload["scope"], " ".join(google_api.SCOPES))
            sig_file = os.path.join(workdir, "sig.bin")
            msg_file = os.path.join(workdir, "msg.txt")
            with open(sig_file, "wb") as h:
                h.write(base64.urlsafe_b64decode(pad(signature)))
            with open(msg_file, "w") as h:
                h.write(header + "." + claims)
            check = subprocess.run(["openssl", "dgst", "-sha256", "-verify", pub, "-signature", sig_file, msg_file], capture_output=True, text=True)
            self.assertEqual(check.returncode, 0, check.stdout + check.stderr)
            self.assertIn("Verified OK", check.stdout)
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    def test_openssl_route_signs_correctly_and_cleans_up(self):
        """sign_jwt prefers google-auth when it is importable; the runtime may not have it, so test the openssl route itself."""
        workdir = tempfile.mkdtemp(prefix="greespi_ossl_")
        try:
            key, pub = os.path.join(workdir, "k.pem"), os.path.join(workdir, "p.pem")
            subprocess.run(["openssl", "genrsa", "-out", key, "2048"], check=True, capture_output=True)
            subprocess.run(["openssl", "rsa", "-in", key, "-pubout", "-out", pub], check=True, capture_output=True)
            before = set(os.listdir(tempfile.gettempdir()))
            message = google_api.build_signing_input({"client_email": "r@example.test"}, 1_700_000_000)
            signature = google_api.sign_with_openssl(read(key), message)
            self.assertEqual([n for n in set(os.listdir(tempfile.gettempdir())) - before if n.startswith("sa-")], [])
            sig_file, msg_file = os.path.join(workdir, "s.bin"), os.path.join(workdir, "m.txt")
            with open(sig_file, "wb") as h:
                h.write(signature)
            with open(msg_file, "w") as h:
                h.write(message)
            check = subprocess.run(["openssl", "dgst", "-sha256", "-verify", pub, "-signature", sig_file, msg_file], capture_output=True, text=True)
            self.assertIn("Verified OK", check.stdout)
            with self.assertRaises(google_api.ConfigError):
                google_api.sign_with_openssl("not a key", message)
            self.assertEqual([n for n in set(os.listdir(tempfile.gettempdir())) - before if n.startswith("sa-")], [], "temp key file is removed even on failure")
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    def test_check_command_never_prints_the_key(self):
        workdir = tempfile.mkdtemp(prefix="greespi_chk_")
        try:
            key = os.path.join(workdir, "k.pem")
            subprocess.run(["openssl", "genrsa", "-out", key, "2048"], check=True, capture_output=True)
            secret = read(key)
            sa = json.dumps({"client_email": "reader@example-project.iam.gserviceaccount.com", "private_key": secret})
            proc = run(SCRIPT, "check", env={"GOOGLE_SERVICE_ACCOUNT_JSON": sa})
            self.assertEqual(proc.returncode, 0, proc.stderr)
            self.assertNotIn("PRIVATE KEY", proc.stdout + proc.stderr)
            self.assertNotIn("reader@", proc.stdout, "email is masked")
            missing = run(SCRIPT, "check")
            self.assertEqual(missing.returncode, 1)
        finally:
            shutil.rmtree(workdir, ignore_errors=True)

    def test_missing_or_bad_secret_is_a_config_error(self):
        body = os.path.join(tempfile.gettempdir(), "greespi_b_%d.json" % os.getpid())
        with open(body, "w") as handle:
            handle.write("{}")
        try:
            self.assertEqual(run(SCRIPT, "post", DATA + ":runReport", "--body", body).returncode, 1)
            bad = run(SCRIPT, "post", DATA + ":runReport", "--body", body, env={"GOOGLE_SERVICE_ACCOUNT_JSON": "/not/json/but/a/path"})
            self.assertEqual(bad.returncode, 1)
            self.assertIn("valid JSON", bad.stderr)
        finally:
            os.unlink(body)


if __name__ == "__main__":
    unittest.main()
