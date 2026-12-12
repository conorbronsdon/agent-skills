"""Check the synthetic routing fixtures, never claiming a live model run."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]


class Examples(unittest.TestCase):
    def test_coverage_and_scores(self):
        cases = ROOT / "examples/cases.json"
        observations = ROOT / "examples/observations.json"
        rows = json.loads(cases.read_text(encoding="utf-8"))
        skills = {p.parent.name for p in ROOT.glob("skills/*/SKILL.md")}
        self.assertEqual({row["skill"] for row in rows if row["active"]}, skills)
        self.assertTrue(any(not row["active"] for row in rows))
        self.assertTrue(all(row["criterion"].strip() for row in rows))
        output = subprocess.check_output([
            sys.executable, ROOT / "skills/skill-eval/scripts/score.py",
            cases, observations], text=True)
        self.assertEqual(json.loads(output)["passed"], len(rows))
