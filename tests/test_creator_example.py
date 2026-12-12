"""Check the exact skill-creator example with the same validator as CI."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
BUILDER = Path(os.environ.get("VALIDATOR_DIR", ROOT.parent / "agent-skill-builder")).resolve()


class CreatorExampleTests(unittest.TestCase):
    def test_standalone_example(self):
        text = (ROOT / "skill-creator/SKILL.md").read_text(encoding="utf-8")
        example = text.split("```markdown\n", 1)[1].split("```", 1)[0]
        self.assertIn("$ARGUMENTS", example)
        with tempfile.TemporaryDirectory() as folder:
            skill = Path(folder) / "meeting-recap"
            skill.mkdir()
            (skill / "SKILL.md").write_text(example, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, BUILDER / "scripts/validate_skill.py", "--strict",
                 "--profile", "claude-code", skill], cwd=folder, text=True,
                capture_output=True,
            )
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
