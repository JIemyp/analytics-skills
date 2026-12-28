#!/usr/bin/env python3
"""Read-only export from the shared Greespi database (Supabase project greespi-platform) to a CSV file.

GREESPI script, original to this repository. Python 3.9, standard library only. It calls the
Supabase Management API and finds the project by name; `psql` is not needed.

    handoff-with SUPABASE_ACCESS_TOKEN -- python3 pg_read_export.py \
        --sql "SELECT date_trunc('day', received_at) AS day, count(*) AS n FROM events GROUP BY 1 ORDER BY 1" \
        --out /absolute/path/events_by_day.csv

What it enforces: every query is sent with `read_only: true`, so the server runs it as a read-only
user; the SQL must be one SELECT or WITH statement with no semicolon and no write word; the token
is read from SUPABASE_ACCESS_TOKEN and is never printed. `--dry-run` prints the request with the
token masked and needs no secret or network. Name every output column: two columns with the same
name collapse into one. An empty result writes an empty file.

Exit codes: 0 ok, 1 config or usage, 2 API or network error, 3 refused SQL.
"""
import argparse
import csv
import json
import os
import re
import sys
import urllib.error
import urllib.request

TOKEN_ENV = "SUPABASE_ACCESS_TOKEN"
PROJECT_NAME = "greespi-platform"
API = "https://api.supabase.com/v1/projects"
WRITE_WORDS = re.compile(r"\b(insert|update|delete|drop|alter|create|truncate|grant|revoke|copy|vacuum|call|do|set|reset|lock|comment|refresh|listen|notify)\b", re.I)


class Refused(Exception):
    pass


def check_sql(sql):
    text = sql.strip()
    if not re.match(r"^(select|with)\b", text, re.I):
        raise Refused("only SELECT or WITH queries are allowed")
    if ";" in text or "\\" in text:
        raise Refused("one statement only: no semicolon and no psql backslash command")
    stripped = re.sub(r"'(?:[^']|'')*'", "''", text)
    word = WRITE_WORDS.search(stripped)
    if word:
        raise Refused("write or session keyword in query: " + word.group(1))


def call(url, token, body=None):
    data = None if body is None else json.dumps(body).encode()
    headers = {"Authorization": "Bearer " + token, "Content-Type": "application/json", "User-Agent": "greespi-analytics/1"}
    with urllib.request.urlopen(urllib.request.Request(url, data, headers), timeout=300) as resp:
        return json.load(resp)


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only SQL export to CSV through the Supabase Management API.")
    parser.add_argument("--sql", required=True)
    parser.add_argument("--out", required=True, help="absolute path of the CSV to write")
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args(argv)
    try:
        check_sql(args.sql)
    except Refused as exc:
        print("REFUSED: " + str(exc), file=sys.stderr)
        return 3
    if not os.path.isabs(args.out):
        print("CONFIG ERROR: --out must be an absolute path", file=sys.stderr)
        return 1
    body = {"query": args.sql.strip(), "read_only": True}
    if args.dry_run:
        print(json.dumps({"project": PROJECT_NAME, "body": body, "authorization": "<" + TOKEN_ENV + ">"}))
        return 0
    token = os.environ.get(TOKEN_ENV)
    if not token:
        print("CONFIG ERROR: " + TOKEN_ENV + " is not set; run through: handoff-with " + TOKEN_ENV + " -- ... "
              "Report the Supabase check as `unknown`", file=sys.stderr)
        return 1
    try:
        refs = [p["id"] for p in call(API, token) if p["name"] == PROJECT_NAME]
        if len(refs) != 1:
            print("CONFIG ERROR: expected one project named " + PROJECT_NAME + ", found " + str(len(refs)), file=sys.stderr)
            return 1
        rows = call(API + "/" + refs[0] + "/database/query", token, body)
    except urllib.error.HTTPError as exc:
        print("API ERROR " + str(exc.code) + ": " + exc.read().decode("utf-8", "replace").replace(token, "<" + TOKEN_ENV + ">")[:1500], file=sys.stderr)
        return 2
    except OSError as exc:
        print("API ERROR: " + str(exc).replace(token, "<" + TOKEN_ENV + ">"), file=sys.stderr)
        return 2
    with open(args.out, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        if rows:
            writer.writerow(rows[0])
            writer.writerows([json.dumps(v, ensure_ascii=False) if isinstance(v, (dict, list)) else v for v in r.values()] for r in rows)
    print("wrote " + args.out + " (" + str(len(rows)) + " rows)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
