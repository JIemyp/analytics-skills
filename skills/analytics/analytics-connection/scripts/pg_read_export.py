#!/usr/bin/env python3
"""Read-only export from the Dashboard database (Supabase) to a CSV file, through psql.

GREESPI script, original to this repository. Python 3.9, standard library only. Needs the
`psql` binary on the runtime (unverified: if it is missing the script says so; report `unknown`).

    handoff-with SUPABASE_DATABASE_URL -- python3 pg_read_export.py \
        --sql "SELECT date_trunc('day', created_at) AS day, count(*) FROM events GROUP BY 1 ORDER BY 1" \
        --out /absolute/path/events_by_day.csv

What it enforces: the first statement of the session is `set default_transaction_read_only = on`;
the SQL must be one SELECT or WITH statement with no semicolon and no write word; the connection
string is read from SUPABASE_DATABASE_URL and is never printed. `--dry-run` prints the command with
the URL masked and needs no secret or psql.

Exit codes: 0 ok, 1 config or usage (including a missing psql), 2 psql failed, 3 refused SQL.
"""
import argparse
import os
import re
import subprocess
import sys

URL_ENV = "SUPABASE_DATABASE_URL"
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


def build_command(sql, out_path):
    copy = "\\copy (" + sql.strip() + ") to '" + out_path.replace("'", "''") + "' csv header"
    return ["psql", "-X", "-v", "ON_ERROR_STOP=1", "-c", "set default_transaction_read_only = on", "-c", copy]


def main(argv=None):
    parser = argparse.ArgumentParser(description="Read-only SQL export to CSV through psql.")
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
    cmd = build_command(args.sql, args.out)
    if args.dry_run:
        print(" ".join(cmd + ["<" + URL_ENV + ">"]))
        return 0
    url = os.environ.get(URL_ENV)
    if not url:
        print("CONFIG ERROR: " + URL_ENV + " is not set; run through: handoff-with " + URL_ENV + " -- ...", file=sys.stderr)
        return 1
    try:
        proc = subprocess.run(cmd + [url], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=300)
    except FileNotFoundError:
        print("CONFIG ERROR: psql is not installed on this runtime; report the Supabase check as `unknown`", file=sys.stderr)
        return 1
    except subprocess.TimeoutExpired:
        print("ERROR: psql timed out after 300 s; narrow the query", file=sys.stderr)
        return 2
    if proc.returncode != 0:
        err = proc.stderr.decode("utf-8", "replace").replace(url, "<" + URL_ENV + ">")
        print("PSQL ERROR: " + err[:1500], file=sys.stderr)
        return 2
    print("wrote " + args.out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
