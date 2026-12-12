import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SKILL = Path(__file__).resolve().parents[1] / "angel-diligence"
EXAMPLE = SKILL / "examples/public-ledger.json"


class PublicLedgerTests(unittest.TestCase):
    def setUp(self):
        self.rows = json.loads(EXAMPLE.read_text(encoding="utf-8"))

    def invoke(self, previous=False, raw=None):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "current.json"
            path.write_text(raw if raw is not None else json.dumps(self.rows), encoding="utf-8")
            args = [sys.executable, str(SKILL / "scripts/ledger.py"), path, "--as-of", "2026-12-01"]
            if previous:
                args += ["--previous", EXAMPLE]
            result = subprocess.run(args, text=True, capture_output=True)
            for detail in ("example.org", "Vendor", "Pilot team", "invoices", "Traceback"):
                self.assertNotIn(detail, result.stdout + result.stderr)
            return result

    def test_example(self):
        review = json.loads(self.invoke().stdout)["review"]
        self.assertEqual(review["C1"], dict(origins=1, independent=0,
                         flags=["old_claim", "old_source", "shared_origin"]))
        self.assertEqual(review["C2"]["independent"], 1)
        self.assertEqual(review["C3"]["flags"], ["unresolved"])

    def test_mirrors_cannot_verify_claim(self):
        self.rows[0]["status"] = "verified"
        self.assertIn("independent evidence", self.invoke().stderr)
        self.rows[0]["sources"][1]["basis"] = "independent"
        self.assertIn("conflicting basis", self.invoke().stderr)

    def test_dates_and_unknowns(self):
        row = self.rows[1]
        row["as_of"] = "2026-06-01"
        source = row["sources"][0]
        source["published"] = "undated"
        self.assertEqual(json.loads(self.invoke().stdout)["review"]["C2"]["flags"], ["undated_source"])
        source["fetched"] = "2026-12-02"
        self.assertIn("after report", self.invoke().stderr)
        source.update(fetched="2026-11-29", published="2026-11-30")
        self.assertIn("after access", self.invoke().stderr)

    def test_previous_ignores_order_and_refetch(self):
        self.rows[0]["sources"].reverse()
        self.rows[0]["sources"][0]["fetched"] = "2026-11-30"
        self.rows[1].update(definition="Paid customers", value="Unknown", status="unknown")
        self.rows[2]["id"] = "C4"
        self.rows.reverse()
        self.assertEqual(json.loads(self.invoke(True).stdout)["changes"], {
            "C1": ["unchanged"], "C2": ["definition", "value", "status"],
            "C3": ["missing"], "C4": ["new"],
        })

    def test_rejects_duplicate_keys_claims_sources_and_unexpected_fields(self):
        for raw in ('[{"id": "C1", "id": "C2"}]', '[null]', '{}'):
            self.assertEqual(self.invoke(raw=raw).returncode, 1)
        self.rows.append(self.rows[0])
        self.assertIn("unique C-number", self.invoke().stderr)
        self.rows.pop()
        item = self.rows[0]
        item["sources"].append(item["sources"][0])
        self.assertIn("already counted", self.invoke().stderr)
        item["private"] = "Vendor"
        self.assertEqual(self.invoke().returncode, 1)

    def test_missing_evidence(self):
        self.rows[1]["sources"] = []
        self.assertIn("missing sources", self.invoke().stderr)
