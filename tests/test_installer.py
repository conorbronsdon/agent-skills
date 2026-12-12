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


class LifecycleTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="project with spaces ")
        self.addCleanup(tmp.cleanup)
        self.project = Path(tmp.name)
        self.home = self.project / "home dir"
        self.home.mkdir()
        self.script = Path(__file__).resolve().parents[1] / "install.sh"

    def run_installer(self, *args, answer="", status=0, **settings):
        env = dict(os.environ, AGENT="claude", HOME=str(self.home), TARGET_SCOPE="project",
                   CONFIRM_UPDATE="")
        env.update(settings)
        proc = subprocess.run(["bash", self.script, *args], env=env, input=answer,
                              text=True, capture_output=True, cwd=self.project)
        self.assertEqual(proc.returncode, status, proc.stdout + proc.stderr)
        return proc.stdout

    def test_project_and_user_layouts(self):
        for agent, local, user in [
            ("claude", ".claude", ".claude"), ("codex", ".agents", ".codex"),
            ("cursor", ".cursor", ".cursor"), ("opencode", ".opencode", ".opencode"),
            ("generic", ".agents", ".agents")
        ]:
            with self.subTest(agent=agent):
                project = self.project / agent
                project.mkdir()
                self.run_installer("install", "reconcile", project, AGENT=agent)
                self.run_installer("install", "reconcile", AGENT=agent, TARGET_SCOPE="user")
                for base in (project / local, self.home / user):
                    self.assertTrue((base / "skills/reconcile/scripts/overlap.py").is_file())
                self.assertIn("1 installed", self.run_installer("status", project, AGENT=agent))
                self.assertIn("1 installed", self.run_installer("status", AGENT=agent, TARGET_SCOPE="user"))

    def test_preview_has_no_side_effects(self):
        self.run_installer("--dry-run", "install", "recover", ".")
        self.assertFalse((self.project / ".claude").exists())
        self.run_installer("install", "recover", ".")
        target = self.project / ".claude/skills/recover/SKILL.md"
        target.write_text("keep me")
        for action in ("update", "uninstall"):
            self.assertIn("would", self.run_installer("--dry-run", action, "recover", "."))
            self.assertEqual(target.read_text(), "keep me")
        self.assertFalse(list(target.parents[2].glob("skill-backup.*")))

    def test_uninstall_is_recoverable(self):
        self.run_installer("install", "recover", ".")
        root = self.project / ".claude"
        note = root / "skills/recover/local.md"
        note.write_text("preserve")
        for answer in ("", "n\n"):
            self.run_installer("uninstall", "recover", ".", answer=answer, status=1)
            self.assertTrue(note.exists())
        self.run_installer("uninstall", "recover", ".", answer="y\n")
        self.assertFalse(note.parent.exists())
        self.assertEqual([p.read_text() for p in root.glob("skill-backup.*/recover/local.md")],
                         ["preserve"])
        self.assertIn("0 installed", self.run_installer("status", "."))

    def test_status_detects_companion_drift(self):
        for name in ("reconcile", "recover"):
            self.run_installer("install", name, ".")
        skills = self.project / ".claude/skills"
        (skills / "reconcile/scripts/overlap.py").write_text("edited")
        (skills / "other").mkdir()
        result = self.run_installer("status", ".", status=1)
        self.assertIn("changed: ", result)
        self.assertIn("in sync: ", result)
        self.assertIn("2 installed", result)
        self.assertNotIn("other", result)

    def test_obstructed_skills_directory(self):
        (self.project / ".claude").touch()
        self.run_installer("--dry-run", "install", "recover", ".", status=2)
        self.run_installer("status", ".", status=2)

    def test_scope_and_symlinks(self):
        self.run_installer("install", "recover", ".", TARGET_SCOPE="usr", status=2)
        self.run_installer("install", "recover", ".", TARGET_SCOPE="user", status=2)
        self.run_installer("install", "recover", ".", "extra", status=2)
        self.run_installer("install", "recover", ".", AGENT="unknown", status=1)
        self.assertFalse((self.project / ".claude").exists())
        skills = self.project / ".claude/skills"
        skills.mkdir(parents=True)
        (skills / "recover").symlink_to(self.home, target_is_directory=True)
        for cmd in ("install", "update", "diff", "uninstall"):
            self.run_installer(cmd, "recover", ".", answer="y\n", status=2)
        self.run_installer("status", ".", status=2)
        self.assertTrue((skills / "recover").is_symlink())
