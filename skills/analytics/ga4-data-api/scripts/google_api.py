#!/usr/bin/env python3
"""Read-only caller for the GA4 Data API, the GA4 Admin API and the Tag Manager API.

Original to this repository (no upstream code). Python 3.9, standard library only.

Why it exists: agents have no tool servers and no stored keys. The service-account JSON arrives
as the environment variable GOOGLE_SERVICE_ACCOUNT_JSON, injected for ONE command by the broker:

    handoff-with GOOGLE_SERVICE_ACCOUNT_JSON -- python3 google_api.py get <url>
    handoff-with GOOGLE_SERVICE_ACCOUNT_JSON -- python3 google_api.py post <url> --body body.json

What it enforces in code, so a prompt rule is not the only guard:
  * the token is requested with READ-ONLY scopes only (analytics.readonly, tagmanager.readonly);
  * only three Google hosts are reachable;
  * `get` is allowed on those hosts, `post` only for the report and read-search methods in
    POST_ALLOWLIST (runReport, batchRunReports, runRealtimeReport, checkCompatibility, pivot
    reports, runAccessReport, searchChangeHistoryEvents). Anything else is REFUSED, exit 3;
  * there is no PUT, PATCH or DELETE command at all.
A URL may contain the placeholder {GA4_PROPERTY_ID}; it is replaced by the environment variable of
that name (the property id comes from the client card: export it in the same shell call, it is not written in the repository):

    export GA4_PROPERTY_ID="<from the client card>"; handoff-with GOOGLE_SERVICE_ACCOUNT_JSON,GA4_PROPERTY_ID -- python3 google_api.py get \
        'https://analyticsadmin.googleapis.com/v1beta/properties/{GA4_PROPERTY_ID}/keyEvents'

A missing or non-numeric GA4_PROPERTY_ID is a config error (exit 1). The allowlist is checked on the
expanded URL. The secret is never printed. The private key is signed with google-auth when it is importable,
otherwise with the `openssl` binary through a 0600 temp file deleted in a finally block.

Exit codes: 0 ok, 1 config or usage, 2 API / HTTP / network error, 3 refused (not allowed).
`--dry-run` prints what would be sent (method, url, scopes, body size) and needs no credential.
"""
import argparse
import base64
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request

SECRET_ENV = "GOOGLE_SERVICE_ACCOUNT_JSON"
PROPERTY_ENV = "GA4_PROPERTY_ID"
PLACEHOLDER = "{" + PROPERTY_ENV + "}"
SCOPES = (
    "https://www.googleapis.com/auth/analytics.readonly",
    "https://www.googleapis.com/auth/tagmanager.readonly",
)
ALLOWED_HOSTS = ("analyticsdata.googleapis.com", "analyticsadmin.googleapis.com", "tagmanager.googleapis.com")
POST_ALLOWLIST = (
    (ALLOWED_HOSTS[0], re.compile(r"^/v1beta/properties/\d+:(runReport|batchRunReports|runRealtimeReport|checkCompatibility|runPivotReport|batchRunPivotReports)$")),
    (ALLOWED_HOSTS[1], re.compile(r"^/v1(alpha|beta)/(properties|accounts)/\d+:runAccessReport$")),
    (ALLOWED_HOSTS[1], re.compile(r"^/v1(alpha|beta)/accounts/\d+:searchChangeHistoryEvents$")),
)
TOKEN_URL = "https://oauth2.googleapis.com/token"
TIMEOUT = 60


class Refused(Exception):
    pass


class ConfigError(Exception):
    pass


def expand_url(url):
    """Replace {GA4_PROPERTY_ID} with the environment value; ConfigError if it is needed and missing."""
    if PLACEHOLDER not in url:
        return url
    value = os.environ.get(PROPERTY_ENV, "").strip()
    if not value:
        raise ConfigError(PROPERTY_ENV + " is not set (name it in handoff-with next to " + SECRET_ENV + "); status unknown, do not guess an id")
    if not value.isdigit():
        raise ConfigError(PROPERTY_ENV + " must be a numeric property id")
    return url.replace(PLACEHOLDER, value)


def check_url(method, url):
    """Raise Refused unless this method and URL are on the read-only allowlist."""
    parts = urllib.parse.urlsplit(url)
    if parts.scheme != "https" or parts.hostname not in ALLOWED_HOSTS or parts.port not in (None, 443):
        raise Refused("host not allowed: only " + ", ".join(ALLOWED_HOSTS) + " over https")
    if parts.username or parts.password:
        raise Refused("credentials in the URL are not allowed")
    if method == "GET":
        return
    if method == "POST":
        for host, pattern in POST_ALLOWLIST:
            if parts.hostname == host and pattern.match(parts.path):
                return
        raise Refused("POST is allowed only for report and read-search methods; " + parts.path + " is not one of them")
    raise Refused("method " + method + " is not available")


def b64url(data):
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def build_signing_input(sa, now, scopes=SCOPES):
    header = {"alg": "RS256", "typ": "JWT"}
    claims = {"iss": sa["client_email"], "scope": " ".join(scopes), "aud": sa.get("token_uri") or TOKEN_URL,
              "iat": now, "exp": now + 3600}
    return (b64url(json.dumps(header, separators=(",", ":")).encode()) + "."
            + b64url(json.dumps(claims, separators=(",", ":")).encode()))


def sign_with_openssl(private_key_pem, message):
    """RS256 signature through the openssl binary; the key touches disk only as a 0600 temp file."""
    fd, path = tempfile.mkstemp(prefix="sa-", suffix=".pem")
    try:
        os.fchmod(fd, 0o600)
        with os.fdopen(fd, "w") as handle:
            handle.write(private_key_pem)
        proc = subprocess.run(["openssl", "dgst", "-sha256", "-sign", path], input=message.encode(),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=30)
        if proc.returncode != 0:
            raise ConfigError("openssl could not sign with the service-account key")
        return proc.stdout
    except FileNotFoundError:
        raise ConfigError("neither google-auth nor the openssl binary is available to sign the token")
    finally:
        try:
            os.unlink(path)
        except OSError:
            pass


def sign_jwt(sa, now=None):
    now = int(now if now is not None else time.time())
    signing_input = build_signing_input(sa, now)
    try:  # preferred: google-auth, when the runtime has it
        from google.auth import crypt  # type: ignore
        signer = crypt.RSASigner.from_string(sa["private_key"])
        signature = signer.sign(signing_input.encode())
    except ImportError:
        signature = sign_with_openssl(sa["private_key"], signing_input)
    return signing_input + "." + b64url(signature)


def load_service_account():
    raw = os.environ.get(SECRET_ENV)
    if not raw:
        raise ConfigError(SECRET_ENV + " is not set; run through: handoff-with " + SECRET_ENV + " -- python3 google_api.py ...")
    try:
        sa = json.loads(raw)
    except ValueError:
        raise ConfigError(SECRET_ENV + " is not valid JSON (it must be the JSON content, not a path)")
    for key in ("client_email", "private_key"):
        if not isinstance(sa, dict) or not sa.get(key):
            raise ConfigError(SECRET_ENV + " has no " + key)
    return sa


def http(method, url, headers=None, data=None):
    req = urllib.request.Request(url, data=data, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def get_token():
    sa = load_service_account()
    body = urllib.parse.urlencode({"grant_type": "urn:ietf:params:oauth:grant-type:jwt-bearer",
                                   "assertion": sign_jwt(sa)}).encode()
    status, text = http("POST", sa.get("token_uri") or TOKEN_URL,
                        {"Content-Type": "application/x-www-form-urlencoded"}, body)
    if status != 200:
        raise ConfigError("token request failed (HTTP %d); the account may lack the scope or the key is invalid" % status)
    return json.loads(text)["access_token"]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only Google analytics API caller (see the module docstring).")
    parser.add_argument("--dry-run", action="store_true", help="print what would be sent; no credential, no network")
    sub = parser.add_subparsers(dest="command")
    g = sub.add_parser("get", help="GET an allowed Google API URL")
    g.add_argument("url")
    p = sub.add_parser("post", help="POST a report request to an allowed method")
    p.add_argument("url")
    p.add_argument("--body", required=True, help="JSON file, or - for stdin")
    sub.add_parser("check", help="report whether the secret name is present (never its value)")
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 1
    try:
        if args.command == "check":
            present = bool(os.environ.get(SECRET_ENV))
            print("%s present: %s" % (SECRET_ENV, "yes" if present else "no"))
            if present:
                sa = load_service_account()
                print("service account: " + sa["client_email"].split("@")[0][:3] + "***@" + sa["client_email"].split("@")[-1])
            return 0 if present else 1
        method = "GET" if args.command == "get" else "POST"
        args.url = expand_url(args.url)
        check_url(method, args.url)
        data = None
        if method == "POST":
            text = sys.stdin.read() if args.body == "-" else open(args.body, encoding="utf-8").read()
            json.loads(text)  # must be valid JSON
            data = text.encode("utf-8")
        if args.dry_run:
            print(json.dumps({"method": method, "url": args.url, "scopes": list(SCOPES),
                              "body_bytes": len(data or b"")}))
            return 0
        token = get_token()
        headers = {"Authorization": "Bearer " + token}
        if data is not None:
            headers["Content-Type"] = "application/json"
        status, text = http(method, args.url, headers, data)
        if status >= 400:
            print("API ERROR HTTP %d: %s" % (status, text[:2000]), file=sys.stderr)
            return 2
        print(text)
        return 0
    except Refused as exc:
        print("REFUSED: " + str(exc), file=sys.stderr)
        return 3
    except ConfigError as exc:
        print("CONFIG ERROR: " + str(exc), file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print("ERROR: " + exc.__class__.__name__ + ": " + str(exc)[:300], file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
