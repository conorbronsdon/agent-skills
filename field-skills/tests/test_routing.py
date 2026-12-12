"""The model receives prompts, while grading consumes separate routing traces."""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCORE = Path(__file__).resolve().parents[1] / "skills/skill-eval/scripts/score.py"


class RoutingTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.cases = [
            dict(id="claim-check", active=True, skill="claim-check", prompt="Check this quote.",
                 require=["qualified"], criterion="A human-only criterion."),
            dict(id="negative", active=False, prompt="Sort these words."),
        ]
        self.good = [
            dict(id="claim-check", active=True, skill="claim-check", text="Qualified."),
            dict(id="negative", active=False, text="A B"),
        ]

    def run_score(self, rows=None, baseline=None, status=0):
        def write(name, data):
            path = self.root / name
            path.write_text(json.dumps(data), encoding="utf-8")
            return path

        args = [sys.executable, SCORE, write("cases", self.cases)]
        if rows is None:
            args.append("--prompts-only")
        else:
            args.append(write("observations", rows))
        if baseline is not None:
            args.extend(["--baseline", write("baseline", baseline)])
        result = subprocess.run(args, text=True, capture_output=True)
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        if status != 2:
            return json.loads(result.stdout)

    def test_blind_round_trip(self):
        prompts = self.run_score()
        self.assertEqual([r["prompt"] for r in prompts], [r["prompt"] for r in self.cases])
        for prompt, row in zip(prompts, self.good):
            self.assertEqual(set(prompt), {"id", "prompt"})
            self.assertNotIn(row["id"], prompt["id"])
            row["id"] = prompt["id"]
        self.assertEqual(self.run_score(self.good[::-1])["passed"], 2)
        self.cases[0]["require"] = ["new condition"]
        self.run_score(self.good, status=2)

    def test_reject_ambiguous_and_inconsistent_traces(self):
        alias = self.run_score()[0]["id"]
        self.run_score(self.good + [dict(self.good[0], id=alias)], status=2)
        self.run_score([dict(self.good[1], skill="claim-check")], status=2)

    def test_wrong_skill_and_unknown_skill_are_distinct(self):
        self.good[0]["skill"] = "repo-health"
        self.assertEqual(self.run_score(self.good, status=1)["routing"]["wrong skill"], 1)
        del self.good[0]["skill"]
        self.assertEqual(self.run_score(self.good, status=1)["routing"]["skill unknown"], 1)

    def test_baseline_preserves_regressions_despite_equal_total(self):
        previous = [self.good[0], dict(self.good[1], active=True)]
        current = [dict(self.good[0], text="no"), self.good[1]]
        report = self.run_score(current, baseline=previous, status=1)
        self.assertEqual(report["passed"], report["comparison"]["previous_passed"])
        self.assertEqual(report["comparison"]["regressed"], ["claim-check"])
        self.assertEqual(report["comparison"]["improved"], ["negative"])

    def test_empty_answer_cannot_pass_a_negative(self):
        self.good[1]["text"] = " "
        report = self.run_score(self.good, status=1)
        self.assertIn("empty response", report["findings"]["negative"])
