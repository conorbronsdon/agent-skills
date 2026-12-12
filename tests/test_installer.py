import os
from pathlib import Path
import subprocess
import tempfile
import unittest


class InstallerTests(unittest.TestCase):
    def test_update_preserves_local_copy(self):
        root = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory(prefix="user home ") as home:
            def run(action, confirm=""):
                env = dict(os.environ, HOME=home, TARGET_SCOPE="user",
                           AGENT="codex", CONFIRM_UPDATE=confirm)
                return subprocess.run(["bash", root / "install.sh", action, "recover"],
                                      env=env, capture_output=True, text=True)

            target = Path(home) / ".codex/skills/recover/SKILL.md"
            self.assertEqual(run("install").returncode, 0)
            original = target.read_bytes()
            target.write_text("local note")
            self.assertEqual(run("diff").returncode, 1)
            self.assertEqual(run("update").returncode, 1)
            self.assertEqual(target.read_text(), "local note")
            self.assertEqual(run("update", "yes").returncode, 0)
            self.assertEqual(target.read_bytes(), original)
            backups = list(target.parents[2].glob("skill-backup.*/recover/SKILL.md"))
            self.assertEqual([p.read_text() for p in backups], ["local note"])
            self.assertEqual(run("diff").returncode, 0)
