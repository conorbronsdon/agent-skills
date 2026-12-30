"""Run the shell recipes in recover and reconcile against real repositories."""
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def recipe(skill, marker):
    text = (ROOT / skill / "SKILL.md").read_text(encoding="utf-8")
    blocks = [b for b in re.findall(r"```bash\n(.*?)```", text, re.S) if marker in b]
    if len(blocks) != 1:
        raise AssertionError(f"{skill}: expected one recipe containing {marker!r}, found {len(blocks)}")
    return blocks[0]


class RecipeTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.repo = self.root / "repo"
        self.env = dict(os.environ, GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)
        subprocess.run(["git", "init", "-qb", "main", str(self.repo)], check=True, env=self.env)
        self.commit("Start", {"app.py": "one = 1\ntwo = 2\n\n\nif one:\n    two = 3\n"})

    def git(self, *args, cwd=None):
        return subprocess.run(["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *args],
                              cwd=cwd or self.repo, env=self.env, check=True,
                              capture_output=True, text=True).stdout

    def commit(self, message, files, cwd=None):
        for name, body in files.items():
            path = (cwd or self.repo) / name
            path.write_bytes(body if isinstance(body, bytes) else body.encode())
        self.git("add", "-A", cwd=cwd)
        self.git("commit", "-qm", message, cwd=cwd)

    def branch(self, name, *changes):
        self.git("checkout", "-qb", name, "main")
        for number, files in enumerate(changes):
            self.commit(f"{name} {number}", files)
        self.git("checkout", "-q", "main")

    def squash(self, name):
        self.git("merge", "--squash", name)
        self.git("commit", "-qm", f"Squash {name}")

    def run_recipe(self, script, base="main"):
        env = dict(self.env, BASE=self.git("rev-parse", base).strip())
        return subprocess.run(["bash", "-c", script], cwd=self.repo, env=env,
                              capture_output=True, text=True).stdout

    def test_landed_branches(self):
        self.branch("landed", {"new.py": "a = 1\n"}, {"new.py": "a = 1\nb = 2\n"})
        self.squash("landed")
        self.commit("Main moves on", {"new.py": "a = 1\nb = 2\nc = 3\n"})
        self.branch("extended", {"other.py": "x = 1\n"})
        self.squash("extended")
        self.git("checkout", "-q", "extended")
        self.commit("After the merge", {"other.py": "x = 1\ny = 2\n"})
        self.git("checkout", "-q", "main")
        self.branch("open", {"app.py": "one = 10\n"})
        self.branch("image", {"logo.bin": b"\0first"})
        self.commit("Different image", {"logo.bin": b"\0second"})
        self.branch("cancelled", {"tmp.py": "t = 1\n"})
        self.git("checkout", "-q", "cancelled")
        self.git("revert", "--no-edit", "HEAD")
        self.git("checkout", "-q", "main")

        self.branch("indented", {"app.py": "one = 1\ntwo = 2\n\n\nif one:\n    two = 3\n    one = 4\n"})
        self.commit("Same text, outside the block",
                    {"app.py": "one = 1\ntwo = 2\n\n\nif one:\n    two = 3\none = 4\n"})
        self.branch("moved", {"placeholder": ""})
        self.git("checkout", "-q", "moved")
        self.git("rm", "-q", "placeholder")
        self.git("mv", "other.py", "renamed.py")
        self.git("commit", "-qm", "Rename")
        self.git("checkout", "-q", "main")
        self.squash("moved")
        self.branch("same-image", {"photo.bin": b"\0photo"})
        self.squash("same-image")

        refs = self.git("for-each-ref")
        output = self.run_recipe(recipe("recover", "LANDED"))
        self.assertEqual(dict(reversed(line.split()) for line in output.splitlines()), {
            "refs/heads/landed": "LANDED",
            "refs/heads/extended": "UNMERGED",
            "refs/heads/open": "UNMERGED",
            "refs/heads/image": "UNMERGED",
            "refs/heads/cancelled": "UNMERGED",
            "refs/heads/indented": "UNMERGED",
            "refs/heads/moved": "LANDED",
            "refs/heads/same-image": "LANDED",
        })
        self.assertEqual(self.git("for-each-ref"), refs)

    def test_commit_held_only_by_a_missing_worktree(self):
        for name in ("spike", "plain"):
            self.git("worktree", "add", "-q", "--detach", str(self.root / name))
        self.commit("Spike", {"spike.py": "s = 1\n"}, cwd=self.root / "spike")
        commit = self.git("rev-parse", "HEAD", cwd=self.root / "spike").strip()
        shutil.rmtree(self.root / "spike")
        script = recipe("recover", "AT RISK")
        self.assertEqual(re.findall(r"^AT RISK (.*)$", self.run_recipe(script), re.M), [commit])
        self.git("branch", "saved", commit)
        self.assertNotIn("AT RISK", self.run_recipe(script))

    def test_removal_keeps_ignored_files(self):
        self.commit("Ignore secrets", {".gitignore": ".env.local\n"})
        script = recipe("recover", "KEPT")
        for name, kept in (("secret", True), ("empty", False), ("dirty", True)):
            with self.subTest(name=name):
                worktree = self.root / f"{name} tree"
                self.git("worktree", "add", "-q", "-b", name, str(worktree))
                if name == "secret":
                    (worktree / ".env.local").write_text("KEY=only copy\n")
                if name == "dirty":
                    (worktree / "notes.txt").write_text("draft\n")
                self.run_recipe(f"worktree='{worktree}'\n{script}")
                self.assertEqual(worktree.exists(), kept)

    def test_uncommitted_only_session_is_listed(self):
        worktree = self.root / "session with spaces"
        self.git("worktree", "add", "-q", "-b", "quiet", str(worktree))
        (worktree / "app.py").write_text("one = 5\n")
        (worktree / "notes.txt").write_text("draft\n")
        output = self.run_recipe(recipe("reconcile", "-- uncommitted"))
        section = output.split(f"{worktree.name} (quiet)", 1)[1]
        self.assertIn(" M app.py", section)
        self.assertIn("+one = 5", section)
        self.assertIn("?? notes.txt", section)

    def test_helper_matches_git_on_nearby_edits(self):
        lines = [f"line {n}\n" for n in range(9)]
        self.commit("Lines", {"list.txt": "".join(lines)})
        for name, index in (("first", 2), ("neighbour", 3), ("distant", 7)):
            edited = lines[:index] + [f"{name}\n"] + lines[index + 1:]
            self.branch(name, {"list.txt": "".join(edited)})
        helper = ROOT / "reconcile/scripts/overlap.py"
        for name, expected, exit_code in (("neighbour", "overlapping", 1), ("distant", "disjoint", 0)):
            with self.subTest(name=name):
                report = subprocess.run([sys.executable, str(helper), "first", name], cwd=self.repo,
                                        env=self.env, check=True, capture_output=True, text=True).stdout
                self.assertEqual(json.loads(report)["shared"][0]["classification"], expected)
                merge = subprocess.run(["git", "merge-tree", "--write-tree", "first", name],
                                       cwd=self.repo, env=self.env, capture_output=True)
                self.assertEqual(merge.returncode, exit_code)

    def test_adjacent_edits_are_reported_as_a_conflict(self):
        self.branch("left", {"app.py": "one = 10\ntwo = 2\n\n\nif one:\n    two = 3\n"})
        self.branch("right", {"app.py": "one = 1\ntwo = 20\n\n\nif one:\n    two = 3\n"})
        script = "left=left right=right\n" + recipe("reconcile", "merge-tree") + 'echo "exit $?"\n'
        output = self.run_recipe(script)
        self.assertIn("\napp.py\n", output)
        self.assertIn("exit 1", output)


if __name__ == "__main__":
    unittest.main()
