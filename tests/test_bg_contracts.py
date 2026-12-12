"""Run every contract case shipped with the BG-derived skills (sound, flawed and malformed inputs with their expected exit code)."""
import glob
import json
import os
import unittest

from helpers import SKILLS, read, run


class Contracts(unittest.TestCase):
    def test_all_contract_runs(self):
        contracts = sorted(glob.glob(os.path.join(SKILLS, "*", "assets", "contract.json")))
        self.assertGreaterEqual(len(contracts), 4)
        total = 0
        for path in contracts:
            skill_dir = os.path.dirname(os.path.dirname(path))
            for case in json.loads(read(path))["runs"]:
                total += 1
                with self.subTest(skill=os.path.basename(skill_dir), tool=case["tool"], args=" ".join(case["args"])):
                    proc = run(os.path.join(skill_dir, case["tool"]), *case["args"], cwd=skill_dir)
                    self.assertEqual(proc.returncode, case["exit"], proc.stdout[-300:] + proc.stderr[-300:])
                    self.assertNotIn("Traceback", proc.stderr)
        self.assertGreaterEqual(total, 50)


if __name__ == "__main__":
    unittest.main()
