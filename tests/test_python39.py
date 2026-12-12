"""The runtime python3 is 3.9: every kept script must parse and run on it, standard library only."""
import ast
import glob
import json
import os
import sys
import unittest

from helpers import REPO, SKILLS, read, run


class Python39(unittest.TestCase):
    def test_interpreter_is_the_documented_runtime(self):
        self.assertEqual(sys.version_info[:2], (3, 9), "run the suite with /usr/bin/python3 (3.9)")

    def test_every_python_file_parses(self):
        files = glob.glob(os.path.join(SKILLS, "**", "*.py"), recursive=True) + glob.glob(os.path.join(REPO, "tests", "*.py"))
        self.assertGreater(len(files), 20)
        for path in files:
            with self.subTest(path=os.path.relpath(path, REPO)):
                ast.parse(read(path), path)

    def test_no_third_party_imports(self):
        import importlib.util
        import sysconfig
        stdlib_dir = sysconfig.get_paths()["stdlib"]
        local = {os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(SKILLS, "**", "*.py"), recursive=True)}
        optional = {"google", "playwright"}  # imported inside try/except ImportError: optional by design
        for path in glob.glob(os.path.join(SKILLS, "**", "*.py"), recursive=True):
            for node in ast.walk(ast.parse(read(path))):
                names = []
                if isinstance(node, ast.Import):
                    names = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                    names = [node.module.split(".")[0]]
                for n in names:
                    if n in local or n in optional or n == "__future__":
                        continue
                    spec = importlib.util.find_spec(n)
                    self.assertIsNotNone(spec, "%s imports unknown module %s" % (path, n))
                    origin = getattr(spec, "origin", None)
                    ok = origin in (None, "built-in", "frozen") or origin.startswith(stdlib_dir)
                    self.assertTrue(ok, "%s imports non-stdlib module %s (%s)" % (os.path.relpath(path, REPO), n, origin))

    def test_the_two_upstream_f_string_files_now_run(self):
        # query_optimizer.py: the cartesian-join rewrite is the code path that held the f-string backslash
        proc = run(os.path.join(SKILLS, "data-analyst", "scripts", "query_optimizer.py"),
                   "--sql", "select order_id from orders o, customers c", "--format", "json")
        self.assertEqual(proc.returncode, 1, proc.stderr)
        report = json.loads(proc.stdout)
        cart = [f for f in report["findings"] if f["rule"] == "CARTESIAN_JOIN"]
        self.assertTrue(cart)
        self.assertIn("JOIN customers c ON <condition>", cart[0]["fix"])
        # finding_checker.py: the read-line with the quoted title is the f-string that held the backslash
        proc = run(os.path.join(SKILLS, "data-storytelling", "scripts", "finding_checker.py"),
                   os.path.join(SKILLS, "data-storytelling", "assets", "sample_story_draft.md"),
                   "--data", os.path.join(SKILLS, "data-storytelling", "assets", "sample_survey.csv"),
                   "--design", "observational")
        self.assertEqual(proc.returncode, 0, proc.stderr)
        self.assertNotIn("Traceback", proc.stderr)


if __name__ == "__main__":
    unittest.main()
