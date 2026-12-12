"""scripts/validate-skills.sh passes on the repo and fails on each kind of violation it exists to catch."""
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

from helpers import REPO

SCRIPT = os.path.join(REPO, "scripts", "validate-skills.sh")


def validate(root):
    env = {"PATH": os.environ.get("PATH", "/usr/bin:/bin"), "PYTHON": sys.executable}
    if os.environ.get("FORBIDDEN_IDS_FILE"):
        env["FORBIDDEN_IDS_FILE"] = os.environ["FORBIDDEN_IDS_FILE"]
    return subprocess.run(["bash", os.path.join(root, "scripts", "validate-skills.sh")], capture_output=True, text=True, env=env)


class Validator(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="greespi_validate_")
        shutil.copytree(os.path.join(REPO, "skills"), os.path.join(self.root, "skills"), ignore=shutil.ignore_patterns("__pycache__"))
        os.makedirs(os.path.join(self.root, "scripts"))
        shutil.copy(SCRIPT, os.path.join(self.root, "scripts", "validate-skills.sh"))
        os.makedirs(os.path.join(self.root, "tests"))

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def inject(self, text, skill="analytics-principles", filename="SKILL.md"):
        path = os.path.join(self.root, "skills", "analytics", skill, filename)
        with open(path, "a", encoding="utf-8") as handle:
            handle.write("\n" + text + "\n")

    def assert_fails(self, needle):
        proc = validate(self.root)
        self.assertEqual(proc.returncode, 1, proc.stdout[-600:])
        self.assertIn(needle, proc.stdout)

    def test_repo_passes(self):
        proc = validate(self.root)
        self.assertEqual(proc.returncode, 0, proc.stdout[-1500:])
        self.assertIn("RESULT: PASS (20 skills, 9 checks)", proc.stdout)

    def test_missing_name_or_description_or_when_to_use(self):
        path = os.path.join(self.root, "skills", "analytics", "analytics-principles", "SKILL.md")
        original = open(path, encoding="utf-8").read()
        for broken, needle in (
            (original.replace("name: analytics-principles", "name: other-name", 1), "differs from folder"),
            ("---\nname: analytics-principles\n---\n# x\n", "no description"),
            ("---\nname: analytics-principles\ndescription: Does things.\n---\n# x\n", "does not say when to use"),
            ("# no frontmatter at all\n", "no YAML frontmatter"),
        ):
            with open(path, "w", encoding="utf-8") as handle:
                handle.write(broken)
            with self.subTest(needle=needle):
                self.assert_fails(needle)

    def test_mcp_tool_names_and_mcp_instructions(self):
        self.inject("Call mcp__posthog__query to read events.")
        self.assert_fails("mcp__ tool names present")

    def test_mcp_instruction_without_tool_name(self):
        self.inject("Use the PostHog MCP server to run the query.")
        self.assert_fails("MCP mentioned as something to use")

    def test_a_no_mcp_statement_is_allowed(self):
        self.inject("Agents have no MCP servers.")
        self.assertEqual(validate(self.root).returncode, 0)

    def test_cloud_cli_and_edit_scope(self):
        self.inject("Run gcloud auth login first.")
        self.assert_fails("gcloud present")
        self.tearDown(); self.setUp()
        self.inject("Request the analytics" + ".edit scope.")
        self.assert_fails("analytics.edit present")

    def test_store_platform_linkedin_and_wordpress_setup(self):
        for word in ("Shop" + "ify", "Woo" + "Commerce", "Linked" + "In", "Word" + "Press"):
            self.tearDown(); self.setUp()
            self.inject("## %s setup\n\nSteps." % word)
            with self.subTest(word=word):
                self.assert_fails("present")

    def test_non_public_identifiers(self):
        # fake values only; the real list lives outside the repo (FORBIDDEN_IDS_FILE)
        import tempfile
        fd, ids = tempfile.mkstemp(suffix="-forbidden-ids.txt")
        with os.fdopen(fd, "w") as handle:
            handle.write("111222333\n555-666-7777\n")
        os.environ["FORBIDDEN_IDS_FILE"] = ids
        try:
            for value in ("111222333", "555-666-7777"):
                self.tearDown(); self.setUp()
                self.inject("id: " + value)
                self.assert_fails("non-public identifier")
                self.tearDown(); self.setUp()
                self.inject("id: " + value, skill="analytics-principles", filename="notes.md")
                self.assert_fails("non-public identifier")
        finally:
            os.environ.pop("FORBIDDEN_IDS_FILE", None)
            os.unlink(ids)

    def test_secret_looking_strings(self):
        samples = {
            "private key": "-----BEGIN " + "PRIVATE KEY-----\nMIIE",
            "aws key": "AK" + "IA" + "A" * 16,
            "google api key": "AI" + "za" + "A" * 35,
            "token": "ph" + "x_" + "a" * 30,
            "db url": "postgresql://user:" + "hunter2" + "@db.example.test:5432/postgres",
            "jwt": "ey" + "J" + "a" * 20 + "." + "b" * 20 + "." + "c" * 10,
            "bearer": "Bearer " + "a" * 40,
        }
        for label, value in samples.items():
            self.tearDown(); self.setUp()
            self.inject("config: " + value)
            with self.subTest(secret=label):
                self.assert_fails("secret-looking string present")

    def test_masked_examples_are_not_secrets(self):
        self.inject("Token example: phc_ABCD... (24 chars). Connection: postgresql://<SUPABASE_DATABASE_URL>.")
        self.assertEqual(validate(self.root).returncode, 0)

    def test_python_that_does_not_parse(self):
        path = os.path.join(self.root, "skills", "analytics", "data-analyst", "scripts", "broken.py")
        with open(path, "w") as handle:
            handle.write("def f(:\n")
        self.assert_fails("does not parse")

    def test_missing_commons_clause_license(self):
        os.unlink(os.path.join(self.root, "skills", "analytics", "product-analytics", "LICENSE"))
        self.assert_fails("product-analytics: LICENSE missing")


if __name__ == "__main__":
    unittest.main()
