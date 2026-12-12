"""Guard coverage of the adapted skills using the same manifest parser as CI."""
import os
import sys
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
TOOL = Path(os.environ.get("CONTEXT_DRIFT_DIR", ROOT.parent / "context-drift"))
sys.path.insert(0, str(TOOL))
import ssot_check as sc


class DriftTests(unittest.TestCase):
    def setUp(self):
        self.manifest = sc.load_manifest(ROOT / ".ssot.yaml")
        self.entries = self.manifest["vendored"]

    def test_provenance_coverage(self):
        marked = {p.relative_to(ROOT).as_posix() for p in ROOT.glob("*/SKILL.md")
                  if "<!-- x-source:" in p.read_text(encoding="utf-8")}
        adapted = {e["file"] for e in self.entries if "sha256" in e["upstream"]}
        self.assertEqual(marked, adapted)
        self.assertEqual(len(marked), 5)
        pairs = {(e["file"], e["upstream"]["repo"], e["upstream"]["file"])
                 for e in self.entries}
        self.assertEqual(len(pairs), len(self.entries))
        for operation in ("start", "end", "update", "today"):
            self.assertIn(("session-management/SKILL.md", "agent-workspace",
                           f"skills/{operation}/SKILL.md"), pairs)
        self.assertIn(("skill-creator/reference.md", "agent-skill-builder",
                       "references/claude-code-frontmatter.md"), pairs)

        self.assertIn(("reconcile/scripts/overlap.py", "agent-workspace",
                       "skills/reconcile/scripts/overlap.py"), pairs)

    def test_local_pins_and_reasons(self):
        for entry in self.entries:
            with self.subTest(name=entry["name"]):
                self.assertTrue(entry.get("note"))
                body = (ROOT / entry["file"]).read_text(encoding="utf-8")
                self.assertEqual(sc._sha(body), entry["sha256"])
                if entry["file"].endswith(("reference.md", ".py")):
                    self.assertNotIn("sha256", entry["upstream"])
