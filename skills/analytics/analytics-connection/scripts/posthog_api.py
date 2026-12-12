#!/usr/bin/env python3
"""Read-only PostHog API caller (GET, and HogQL SELECT through the query endpoint).

GREESPI script, original to this repository. Python 3.9, standard library only.

    handoff-with POSTHOG_PERSONAL_API_KEY,POSTHOG_PROJECT_ID,POSTHOG_HOST -- \
        python3 posthog_api.py get /api/projects/@project/feature_flags/
    handoff-with POSTHOG_PERSONAL_API_KEY,POSTHOG_PROJECT_ID,POSTHOG_HOST -- \
        python3 posthog_api.py query "SELECT event, count() FROM events WHERE timestamp >= now() - interval 7 day GROUP BY event"

`@project` in a path is replaced by POSTHOG_PROJECT_ID. POSTHOG_HOST is the PostHog API host
(for example https://eu.posthog.com), NOT the first-party ingestion proxy of greespi.com.

Enforced in code: https only; paths must start with /api/projects/<the configured project id>/;
`get` is the only other method; `query` sends one HogQL statement that must start with SELECT or
WITH, contain no semicolon and none of the write words below; the personal API key should be a
read-only key (a prompt rule alone is not a guard: ask the owner for a read-only scope).
The key is never printed.

Exit codes: 0 ok, 1 config or usage, 2 API / network error, 3 refused.
If a secret name is refused by the broker, report the check as `unknown` and say which name.
"""
import argparse
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request

KEY_ENV, PROJECT_ENV, HOST_ENV = "POSTHOG_PERSONAL_API_KEY", "POSTHOG_PROJECT_ID", "POSTHOG_HOST"
TIMEOUT = 60
WRITE_WORDS = re.compile(r"\b(insert|update|delete|drop|alter|create|truncate|attach|detach|optimize|grant|revoke|system|kill)\b", re.I)


class Refused(Exception):
    pass


class ConfigError(Exception):
    pass


def check_sql(sql):
    text = sql.strip()
    if not re.match(r"^(select|with)\b", text, re.I):
        raise Refused("only SELECT or WITH queries are allowed")
    if ";" in text:
        raise Refused("one statement only: no semicolon")
    word = WRITE_WORDS.search(re.sub(r"'[^']*'", "''", text))  # ignore words inside string literals
    if word:
        raise Refused("write keyword in query: " + word.group(1))


def resolve_path(path, project_id):
    path = path.replace("@project", project_id)
    parts = urllib.parse.urlsplit(path)
    if parts.scheme or parts.netloc:
        raise Refused("give a path starting with /api/projects/, not a full URL")
    prefix = "/api/projects/" + project_id + "/"
    if not parts.path.startswith(prefix) or ".." in parts.path:
        raise Refused("path must start with " + prefix)
    return path


def config():
    missing = [n for n in (KEY_ENV, PROJECT_ENV, HOST_ENV) if not os.environ.get(n)]
    if missing:
        raise ConfigError("missing " + ", ".join(missing) + " (report `unknown` if the broker refused a name)")
    host = os.environ[HOST_ENV].rstrip("/")
    if not host.startswith("https://"):
        raise ConfigError(HOST_ENV + " must be an https URL")
    project = os.environ[PROJECT_ENV].strip()
    if not project.isdigit():
        raise ConfigError(PROJECT_ENV + " must be a numeric project id")
    return os.environ[KEY_ENV], project, host


def request(method, url, key, body=None):
    headers = {"Authorization": "Bearer " + key}
    data = None
    if body is not None:
        data = json.dumps(body).encode()
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, method=method, headers=headers)
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.read().decode("utf-8", "replace")
    except urllib.error.HTTPError as exc:
        return exc.code, exc.read().decode("utf-8", "replace")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only PostHog API caller.")
    parser.add_argument("--dry-run", action="store_true", help="print the request; no key needed, no network")
    sub = parser.add_subparsers(dest="command")
    g = sub.add_parser("get")
    g.add_argument("path")
    q = sub.add_parser("query")
    q.add_argument("sql")
    args = parser.parse_args(argv)
    if not args.command:
        parser.print_help()
        return 1
    try:
        if args.dry_run:
            project = os.environ.get(PROJECT_ENV, "0000")
            host = os.environ.get(HOST_ENV, "https://example.invalid").rstrip("/")
            key = None
        else:
            key, project, host = config()
        if args.command == "get":
            url = host + resolve_path(args.path, project)
            method, body = "GET", None
        else:
            check_sql(args.sql)
            url = host + "/api/projects/" + project + "/query/"
            method, body = "POST", {"query": {"kind": "HogQLQuery", "query": args.sql}}
        if args.dry_run:
            print(json.dumps({"method": method, "url": url, "body": body}))
            return 0
        status, text = request(method, url, key, body)
        if status >= 400:
            print("API ERROR HTTP %d: %s" % (status, text[:1500]), file=sys.stderr)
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
