import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).resolve().parents[1] / "skills/skill-eval/scripts/score.py"


class Reviews(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.case = dict(id="claim-check", prompt="Check this headline.", criterion="Preserve scope.",
                         require=["verified"], active=True, skill="claim-check")
        self.good = dict(id="claim-check", text="Verified for this sample.", active=True,
                         skill="claim-check")
        self.bad = dict(self.good, text="Verified for everyone.")
        self.cases = self.write("cases", [self.case])
        self.current = self.write("current", [self.good])

    def write(self, name, rows):
        path = self.root / name
        path.write_text(json.dumps(rows))
        return path

    def run_cli(self, *args, code=0):
        result = subprocess.run([sys.executable, SCRIPT, self.cases, self.current, *args],
                                capture_output=True, text=True)
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return json.loads(result.stdout) if code != 2 else result.stderr

    def test_blind_review_and_evidence_binding(self):
        sheet = self.run_cli("--review-sheet")
        row = sheet[0]
        self.assertEqual(set(row), {"id", "text", "prompt", "criterion", "decision", "reason"})
        self.assertNotIn("claim-check", str(sheet))
        row.update(decision="pass", reason="The sample is named.")
        path = self.write("sheet", sheet)
        result = self.run_cli("--reviews", path)
        self.assertEqual(result["reviews"], {"pass": 1})
        self.write("current", [self.bad])
        self.run_cli("--reviews", path, code=2)
        self.write("current", [self.good])
        self.write("cases", [dict(self.case, criterion="Check a different aspect.")])
        self.run_cli("--reviews", path, code=2)

    def test_human_decision_changes_grade(self):
        self.write("current", [self.bad])
        self.assertEqual(self.run_cli()["passed"], 1)
        sheet = self.run_cli("--review-sheet")
        sheet[0].update(decision="fail", reason="Overgeneralizes the sample.")
        result = self.run_cli("--reviews", self.write("r", sheet), code=1)
        self.assertEqual(result["findings"]["claim-check"], ["review failed"])

    def test_pass_cannot_override_routing(self):
        self.write("current", [dict(self.good, skill="decision-review")])
        sheet = self.run_cli("--review-sheet")
        sheet[0].update(decision="pass", reason="Wording is accurate.")
        result = self.run_cli("--reviews", self.write("r", sheet), code=1)
        self.assertEqual(result["routing"], {"wrong skill": 1})

    def test_blank_or_missing_decision(self):
        for sheet in ([], self.run_cli("--review-sheet")):
            result = self.run_cli("--reviews", self.write("r", sheet), code=1)
            self.assertEqual(result["reviews"], {"pending": 1})

    def test_invalid_decisions(self):
        row = self.run_cli("--review-sheet")[0]
        for changes in (dict(text="edited"), dict(prompt="new"), dict(decision=True),
                        dict(decision="pass", reason=" "), dict(skill="unexpected")):
            self.run_cli("--reviews", self.write("r", [dict(row, **changes)]), code=2)
        self.run_cli("--reviews", self.write("r", [row, row]), code=2)

    def test_duplicate_json_field_rejected(self):
        self.current.write_text('[{"id":"claim-check","text":"one","text":"two"}]')
        self.assertIn("Duplicate JSON field", self.run_cli(code=2))

    def test_repeat_mixed_and_incomplete(self):
        other = self.write("second", [dict(self.good, text="Unsupported.")])
        report = self.run_cli("--repeat", other, code=1)
        self.assertEqual(report["stability"]["mixed"], ["claim-check"])
        self.write("third", [])
        report = self.run_cli("--repeat", other, "--repeat", self.root / "third", code=1)
        self.assertEqual(report["stability"]["incomplete"], ["claim-check"])
        self.assertEqual(report["stability"]["mixed"], [])
        self.assertEqual(len(report["reports"]), 3)
        self.run_cli("--repeat", self.current, code=2)

    def test_shared_review_for_identical_answers(self):
        other = self.write("second", [self.good])
        sheet = self.run_cli("--repeat", other, "--review-sheet")
        self.assertEqual(len(sheet), 1)
        sheet[0].update(decision="pass", reason="Within scope.")
        report = self.run_cli("--repeat", other, "--reviews", self.write("r", sheet))
        self.assertEqual(report["stability"]["always_passed"], ["claim-check"])

    def test_baseline_checked_with_same_sheet(self):
        before = self.write("before", [self.bad])
        sheet = self.run_cli("--baseline", before, "--review-sheet")
        self.assertEqual(len(sheet), 2)
        for row in sheet:
            row.update(decision="pass" if "sample" in row["text"] else "fail", reason="Scope.")
        result = self.run_cli("--baseline", before, "--reviews", self.write("r", sheet))
        self.assertEqual(result["comparison"]["improved"], ["claim-check"])

    def test_missing_baseline_is_not_improvement(self):
        result = self.run_cli("--baseline", self.write("empty", []))
        self.assertEqual(result["comparison"]["improved"], [])
        self.assertEqual(result["comparison"]["incomplete"], ["claim-check"])
