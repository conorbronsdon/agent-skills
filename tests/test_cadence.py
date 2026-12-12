import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "guest-circuit"
HEADER = "recording_id,original_date,url,review\n"


class CadenceTests(unittest.TestCase):
    def invoke(self, path, day="2026-10-31"):
        return subprocess.run([sys.executable, str(SKILL / "scripts/cadence.py"), path,
                               "--as-of", day], capture_output=True, text=True)

    def sheet(self, rows, day="2026-10-31"):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "episode list.csv"
            path.write_text(HEADER + rows, encoding="utf-8-sig")
            return self.invoke(path, day)

    def test_example(self):
        result = self.invoke(SKILL / "examples/coverage.csv")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), {
            "as_of": "2026-10-31", "recordings": 3, "reviewed": 2,
            "lead_rows": 1, "passages": 1, "last_6_months": 1,
            "last_12_months": 2, "last_18_months": 2,
        })

    def test_leap_day_and_repeat(self):
        rows = ("a,2024-02-29,https://example.org/1,passages\n"
                "a,2024-02-29,https://example.org/2,listing\n"
                "b,2024-02-28,https://example.org/3,notes\n")
        summary = json.loads(self.sheet(rows, "2024-08-31").stdout)
        self.assertEqual(summary["last_6_months"], 1)
        self.assertEqual(summary["passages"], 1)
        self.assertEqual(summary["recordings"], 2)

    def test_no_hits(self):
        self.assertEqual(json.loads(self.sheet("").stdout)["recordings"], 0)

    def test_inconsistent_data_fails_without_printing_sources(self):
        first = "a,2025-10-31,https://example.org/private,notes\n"
        for row in ("b,2025-10-31,https://example.org/private,notes",
                    "a,2025-09-30,https://example.org/other,notes",
                    "b,2026-11-01,https://example.org/other,listing",
                    "b,2025-02-29,https://example.org/other,notes",
                    "b,2026-01-01,https://example.org/other,lead",
                    "b,2026-01-01,private,notes", "short,row"):
            with self.subTest(row=row):
                result = self.sheet(first + row)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertNotIn("private", result.stderr)
                self.assertIn("line 3", result.stderr)
