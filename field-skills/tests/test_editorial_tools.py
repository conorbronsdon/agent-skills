import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
CHANGE = ROOT / "skills/claim-check/scripts/change.py"
LOCATE = ROOT / "skills/content-repurpose/scripts/locate.py"


class EditorialTools(unittest.TestCase):
    def invoke(self, *args, code=0):
        run = subprocess.run([sys.executable, *args], capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        self.assertNotIn("Traceback", run.stderr)
        return json.loads(run.stdout) if code != 2 else run.stderr

    def test_example_in_clean_install(self):
        with tempfile.TemporaryDirectory(prefix="field skills ") as tmp:
            dest = Path(tmp)
            subprocess.run([sys.executable, ROOT / "install.py", dest, "content-repurpose",
                            "claim-check"], check=True, capture_output=True)
            anchors = self.invoke(dest / LOCATE.relative_to(ROOT / "skills"),
                                  ROOT / "examples/interview.txt", ROOT / "examples/excerpts.json")
            self.assertEqual([r["start"]["line"] for r in anchors["results"]], [2, 4, 6])
            stats = self.invoke(dest / CHANGE.relative_to(ROOT / "skills"),
                                "rates", "4/100", "10/200")
            self.assertEqual(stats["percentage_points"]["exact"], "1")
            self.assertEqual(stats["basis_points"]["exact"], "100")
            self.assertEqual(stats["relative_percent"]["exact"], "25")
            self.assertIn("Denominators differ", stats["notes"][0])

    def test_percent_is_not_proportion(self):
        stats = self.invoke(CHANGE, "percent", "10", "7.5")
        self.assertEqual(stats["percentage_points"]["display"], "-2.50")
        self.assertEqual(stats["basis_points"]["exact"], "-250")
        self.assertEqual(stats["relative_percent"]["exact"], "-25")

    def test_raw_values_and_signs(self):
        for before in ["0", "-50"]:
            stats = self.invoke(CHANGE, "values", before, "10")
            self.assertIsNone(stats["relative_percent"])
            self.assertTrue(stats["notes"])
            self.assertEqual(stats["absolute_change"]["exact"], str(10 - int(before)))

    def test_rates_avoid_double_rounding(self):
        stats = self.invoke(CHANGE, "rates", "1/3", "2/3")
        self.assertEqual(stats["percentage_points"]["exact"], "100/3")
        self.assertEqual(stats["percentage_points"]["display"], "33.33")
        self.assertEqual(stats["relative_percent"]["exact"], "100")
        self.assertFalse(stats["notes"])

    def test_rounding_and_small_change(self):
        stats = self.invoke(CHANGE, "values", "2", "1.995")
        self.assertEqual(stats["absolute_change"]["display"], "-0.01")
        stats = self.invoke(CHANGE, "values", "2", "1.999")
        self.assertEqual(stats["direction"], "decrease")
        self.assertEqual(stats["absolute_change"]["display"], "0.00")
        self.assertTrue(stats["absolute_change"]["rounded"])
        self.assertIn("rounds to zero", stats["notes"][0])

    def test_reject_bad_numbers(self):
        for args in [("rates", "1/0", "2/5"), ("rates", "6/5", "5/5"),
                     ("rates", "1.0/2", "1/2"), ("percent", "5%", "4"),
                     ("values", "1,000", "1000"), ("values", "inf", "3"),
                     ("values", "1", "2", "--places", "10")]:
            self.invoke(CHANGE, *args, code=2)

    def anchors(self, data, rows, *args, code=0):
        with tempfile.TemporaryDirectory() as tmp:
            source, excerpts = Path(tmp) / "source", Path(tmp) / "quotes"
            source.write_bytes(data)
            excerpts.write_text(json.dumps(rows), encoding="utf-8")
            return self.invoke(LOCATE, source, excerpts, *args, code=code)

    def test_utf8_columns_and_crlf(self):
        data = "\ufeffA 📋: café\r\nsecond line".encode()
        report = self.anchors(data, [dict(id="a", quote="café\nsecond", line=1)])
        self.assertEqual(report["sha256"], hashlib.sha256(data).hexdigest())
        row = report["results"][0]
        self.assertEqual(row["start"], {"line": 1, "column": 6})
        self.assertEqual(row["end"], {"line": 2, "column": 6})
        self.assertNotIn("second", str(report))

    def test_ambiguous_and_spliced(self):
        data = b"aaa\nhello there\nhello again"
        rows = [dict(id="repeat", quote="hello"), dict(id="overlap", quote="aa"),
                dict(id="cut", quote="there again"), dict(id="bad-line", quote="hello", line=6)]
        findings = self.anchors(data, rows, code=1)["results"]
        self.assertEqual([r["status"] for r in findings],
                         ["ambiguous", "ambiguous", "missing", "missing"])
        self.assertEqual(findings[0]["second"]["line"], 3)
        resolved = self.anchors(data, [dict(id="repeat", quote="hello", line=3)])
        self.assertEqual(resolved["results"][0]["start"]["line"], 3)

    def test_source_revision(self):
        rows = [dict(id="a", quote="reply")]
        args = ["--expect-sha256", hashlib.sha256(b"reply").hexdigest()]
        self.anchors(b"reply", rows, *args)
        self.assertEqual(self.anchors(b"reply!", rows, *args, code=1)["status"], "source changed")

    def test_bad_rows(self):
        row = dict(id="example", quote="reply")
        for rows in ([], [row, row], [dict(row, line=True)], [dict(row, quote=" ")],
                     [dict(row, lines=2)], [None]):
            self.anchors(b"reply", rows, code=2)
