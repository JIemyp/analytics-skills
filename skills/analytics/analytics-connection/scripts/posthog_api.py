#!/usr/bin/env python3
"""PostHog API caller: reads (GET, HogQL SELECT) and one guarded write path, `apply`.

Original to this repository. Python 3.9, standard library only.

    export POSTHOG_PROJECT_ID="<from the client card>" POSTHOG_HOST="<from the client card>"
    handoff-with POSTHOG_PERSONAL_API_KEY,POSTHOG_PROJECT_ID,POSTHOG_HOST -- \
        python3 posthog_api.py get /api/projects/@project/feature_flags/
    handoff-with POSTHOG_PERSONAL_API_KEY,POSTHOG_PROJECT_ID,POSTHOG_HOST -- \
        python3 posthog_api.py query "SELECT event, count() FROM events WHERE timestamp >= now() - interval 7 day GROUP BY event"

`@project` in a path is replaced by POSTHOG_PROJECT_ID. POSTHOG_HOST is the PostHog API host
(for example https://eu.posthog.com), NOT a first-party ingestion proxy. `--key-env NAME` (before the
subcommand) reads the API key from another variable, for a client with its own key secret; the
default is POSTHOG_PERSONAL_API_KEY. The id and host come from the client card (export them in the
same shell call as handoff-with).

Writes (`apply`, see skill `analytics-write`; the broker key has full scope, so the guards are here):

    ... python3 posthog_api.py apply plan.json --preview
    ... python3 posthog_api.py apply plan.json --execute --approved-hash <planHash>

plan.json = {"description": "...", "operations": [{"method": "POST|PATCH|DELETE", "path":
"/api/projects/@project/<resource>/[id/]", "body": {...}, "readBackPath": "/api/projects/@project/..."}]}.
Preview GETs each readBackPath, prints before / after / undo per operation and the planHash
(sha256 of the canonical plan JSON), and writes nothing. Execute refuses unless the hash equals
the planHash, runs the operations in order, stops at the first failure and prints the read-back.
Allowlist (explicit, small; anything else is exit 3): hog_functions (HogQL transformations and
destinations), actions, cohorts, annotations, and PATCH of the project settings object
/api/projects/<id>/ with only the ingestion-filtering fields in SETTINGS_FIELDS. At most 25
operations per plan. A yes to one plan never covers another: only the owner's recorded Allow on
this planHash authorizes execute.

Enforced in code: https only; paths must start with /api/projects/<the configured project id>/;
`get` and `query` are the read commands (`query` sends one HogQL statement that must start with
SELECT or WITH, contain no semicolon and none of the write words below); `apply` is the only
write command. The key is never printed.

Exit codes: 0 ok, 1 config or usage, 2 API / network error, 3 refused or bad plan,
4 state unknown (a write was sent but the read-back failed).
If a secret name is refused by the broker, report the check as `unknown` and say which name.
"""
import argparse
import hashlib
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


# PostHog API names (verify against the live API docs before widening this list). Collections are
# /api/projects/<id>/<resource>/ and items /api/projects/<id>/<resource>/<id>/. PostHog soft-deletes
# actions, cohorts, annotations and hog_functions with PATCH {"deleted": true}.
WRITE_RESOURCES = ("hog_functions", "actions", "cohorts", "annotations")
# Project settings fields tied to event ingestion filtering (PATCH /api/projects/<id>/).
SETTINGS_FIELDS = ("test_account_filters", "autocapture_opt_out", "autocapture_exceptions_opt_in",
                   "capture_performance_opt_in", "capture_console_log_opt_in")
WRITE_METHODS = ("POST", "PATCH", "DELETE")
MAX_OPERATIONS = 25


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


def config(key_env=KEY_ENV):
    if not re.match(r"^[A-Za-z_][A-Za-z0-9_]*$", key_env):
        raise ConfigError("--key-env takes the NAME of an environment variable, not a value")
    missing = [n for n in (key_env, PROJECT_ENV, HOST_ENV) if not os.environ.get(n)]
    if missing:
        raise ConfigError("missing " + ", ".join(missing) + " (report `unknown` if the broker refused a name)")
    host = os.environ[HOST_ENV].rstrip("/")
    if not host.startswith("https://"):
        raise ConfigError(HOST_ENV + " must be an https URL")
    project = os.environ[PROJECT_ENV].strip()
    if not project.isdigit():
        raise ConfigError(PROJECT_ENV + " must be a numeric project id")
    return os.environ[key_env], project, host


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


class StateUnknown(Exception):
    pass


def canonical(plan):
    return json.dumps(plan, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def plan_hash(plan):
    return hashlib.sha256(canonical(plan).encode("utf-8")).hexdigest()


def load_plan(path):
    try:
        with open(path, encoding="utf-8") as handle:
            plan = json.load(handle)
    except (OSError, ValueError) as exc:
        raise Refused("cannot read plan: " + exc.__class__.__name__)
    ops = plan.get("operations") if isinstance(plan, dict) else None
    if not isinstance(ops, list) or not ops:
        raise Refused("plan needs a non-empty operations list")
    if len(ops) > MAX_OPERATIONS:
        raise Refused("at most %d operations per plan" % MAX_OPERATIONS)
    return plan


def check_operation(op, project, index):
    """Validate one operation; returns (method, resolved path, body, resolved readBackPath)."""
    label = "operation %d: " % (index + 1)
    if not isinstance(op, dict):
        raise Refused(label + "must be an object")
    method = str(op.get("method", "")).upper()
    if method not in WRITE_METHODS:
        raise Refused(label + "method must be one of " + "/".join(WRITE_METHODS))
    path = resolve_path(str(op.get("path", "")), project)
    parts = urllib.parse.urlsplit(path)
    if parts.query or parts.fragment:
        raise Refused(label + "no query string in an operation path")
    rest = parts.path[len("/api/projects/" + project + "/"):].strip("/")
    segments = rest.split("/") if rest else []
    body = op.get("body")
    if body is not None and not isinstance(body, dict):
        raise Refused(label + "body must be an object")
    if not segments:  # project settings object
        if method != "PATCH":
            raise Refused(label + "project settings accept PATCH only")
        extra = sorted(set(body or {}) - set(SETTINGS_FIELDS))
        if not body or extra:
            raise Refused(label + "settings fields outside the allowlist: " + (", ".join(extra) or "empty body"))
    else:
        if segments[0] not in WRITE_RESOURCES or len(segments) > 2 or not all(re.match(r"^[A-Za-z0-9_-]+$", x) for x in segments):
            raise Refused(label + "path not in the write allowlist (" + ", ".join(WRITE_RESOURCES) + ", project settings)")
        has_id = len(segments) == 2
        if (method == "POST") == has_id:
            raise Refused(label + ("POST goes to the collection path" if has_id else "PATCH and DELETE need an item id"))
        if method != "DELETE" and not body:
            raise Refused(label + "body required")
    if not path.endswith("/"):
        raise Refused(label + "path must end with /")
    rb = op.get("readBackPath")
    if not rb:
        raise Refused(label + "readBackPath is required")
    rb = resolve_path(str(rb), project)
    rb_segments = urllib.parse.urlsplit(rb).path[len("/api/projects/" + project + "/"):].strip("/").split("/")
    if rb_segments != [""] and rb_segments[0] not in WRITE_RESOURCES:
        raise Refused(label + "readBackPath not in the allowlist")
    return method, path, body, rb


def preview_operation(op, current):
    """before / after / undo for one operation, from the live read of its readBackPath."""
    method, body = op["method"].upper(), op.get("body") or {}
    if method == "POST":
        return {"before": None, "after": body,
                "undo": "PATCH the created item (id in the execute response) with {\"deleted\": true}"}
    if method == "DELETE":
        return {"before": current, "after": "deleted",
                "undo": "recreate from BEFORE (may not be restorable; prefer PATCH {\"deleted\": true})"}
    cur = current if isinstance(current, dict) else {}
    return {"before": {k: cur.get(k) for k in body}, "after": body,
            "undo": "PATCH the same path with the BEFORE values: " + canonical({k: cur.get(k) for k in body})}


def get_json(host, path, key):
    status, text = request("GET", host + path, key)
    if status >= 400:
        raise StateUnknown("GET %s -> HTTP %d" % (path, status))
    try:
        return json.loads(text)
    except ValueError:
        return text[:1500]


def apply_plan(args, key, project, host):
    plan = load_plan(args.plan)
    checked = [check_operation(op, project, i) for i, op in enumerate(plan["operations"])]
    digest = plan_hash(plan)
    if args.execute and args.approved_hash != digest:
        raise Refused("approved hash does not match the plan (planHash %s): the plan changed, run --preview again and ask the owner" % digest)
    if args.dry_run:
        print(json.dumps({"planHash": digest, "operations": [{"method": m, "url": host + p, "body": b, "readBack": host + rb} for m, p, b, rb in checked]}))
        return 0
    if not args.execute:
        out = []
        for op, (method, path, body, rb) in zip(plan["operations"], checked):
            try:
                current = get_json(host, rb, key)
            except StateUnknown as exc:
                print("API ERROR: " + str(exc), file=sys.stderr)
                return 2
            out.append(dict({"method": method, "path": path}, **preview_operation(op, current)))
        print(json.dumps({"mode": "preview", "planHash": digest, "description": plan.get("description"), "operations": out}, indent=2))
        return 0
    results = []
    for n, (method, path, body, rb) in enumerate(checked, 1):
        status, text = request(method, host + path, key, body)
        if status >= 400:
            print("API ERROR operation %d HTTP %d: %s\nSTOPPED: operations before this one were applied: %s" % (n, status, text[:1500], json.dumps(results)), file=sys.stderr)
            return 2
        try:
            read_back = get_json(host, rb, key)
        except StateUnknown as exc:
            print("STATE UNKNOWN operation %d was sent but the read-back failed (%s); re-read before anything else, do not re-run" % (n, exc), file=sys.stderr)
            return 4
        results.append({"operation": n, "method": method, "path": path, "http": status, "readBack": read_back})
    print(json.dumps({"mode": "execute", "planHash": digest, "results": results}, indent=2))
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description="PostHog API caller: reads, and guarded writes through apply.")
    parser.add_argument("--dry-run", action="store_true", help="print the request; no key needed, no network")
    parser.add_argument("--key-env", default=KEY_ENV, help="name of the variable holding the API key (default: %(default)s)")
    sub = parser.add_subparsers(dest="command")
    g = sub.add_parser("get")
    g.add_argument("path")
    q = sub.add_parser("query")
    q.add_argument("sql")
    a = sub.add_parser("apply", help="preview or execute an approved plan (writes)")
    a.add_argument("plan")
    mode = a.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", action="store_true")
    mode.add_argument("--execute", action="store_true")
    a.add_argument("--approved-hash")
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
            key, project, host = config(args.key_env)
        if args.command == "apply":
            if args.execute and not args.approved_hash:
                raise Refused("--execute needs --approved-hash <planHash>")
            return apply_plan(args, key, project, host)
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
    except StateUnknown as exc:
        print("STATE UNKNOWN: " + str(exc), file=sys.stderr)
        return 4
    except ConfigError as exc:
        print("CONFIG ERROR: " + str(exc), file=sys.stderr)
        return 1
    except (OSError, ValueError) as exc:
        print("ERROR: " + exc.__class__.__name__ + ": " + str(exc)[:300], file=sys.stderr)
        return 2


if __name__ == "__main__":
    sys.exit(main())
