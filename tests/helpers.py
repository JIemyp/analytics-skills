"""Shared helpers for the GREESPI Analytics skill tests. Python 3.9, standard library only."""
import json
import os
import subprocess
import sys

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = os.path.join(REPO, "skills", "analytics")
FIXTURES = os.path.join(REPO, "tests", "fixtures")


def read(path):
    with open(path, encoding="utf-8") as handle:
        return handle.read()


def skill(name, *parts):
    return os.path.join(SKILLS, name, *parts)


def fixture(name):
    return os.path.join(FIXTURES, name)


def run(script, *args, env=None, cwd=None, stdin=None, timeout=120):
    """Run a script with the interpreter that runs the tests (the point: it must be 3.9)."""
    full_env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHONDONTWRITEBYTECODE": "1"}
    if env:
        full_env.update(env)
    return subprocess.run([sys.executable, script] + list(args), capture_output=True, text=True,
                          env=full_env, cwd=cwd, input=stdin, timeout=timeout)


def run_json(script, *args, **kw):
    proc = run(script, *args, "--format", "json", **kw)
    try:
        return proc, json.loads(proc.stdout)
    except ValueError:
        raise AssertionError("not JSON (exit %d): %s%s" % (proc.returncode, proc.stdout[:300], proc.stderr[:300]))


def rules(report):
    return [f["rule"] for f in report.get("findings", [])]
