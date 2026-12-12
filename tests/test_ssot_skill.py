"""Exercise the standalone skill's literal examples against fictional local inputs."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import textwrap
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "ssot-check"
TEXT = (SKILL / "SKILL.md").read_text(encoding="utf-8")
sys.path.insert(0, str(os.environ.get("CONTEXT_DRIFT_DIR", ROOT.parent / "context-drift")))
import ssot_check as sc


class SsotSkillTests(unittest.TestCase):
    def test_template_types_and_copies(self):
        template = TEXT.split("```yaml\n", 1)[1].split("```", 1)[0]
        manifest = sc.parse_manifest(template)
        self.assertFalse(sc.validate_manifest(manifest))
        example = SKILL / "examples/cot-production-discovery/proposed-ssot.yaml"
        self.assertFalse(sc.validate_manifest(sc.load_manifest(example)))
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp) / "repo"
            files = {
                "outputs/episodes/README.md": "Total Episodes: **12**",
                "sponsorship/media-kit.md": "12 published episodes, 1234 newsletter subscribers",
                "sponsorship/pricing.md": "Single episode: $1,200",
                "analytics/goals.md": "Substack subscribers: 1,234",
                "business-plan.md": "1,234 Substack subscribers",
                "../cot-sponsor-page/index.html":
                    '<span class="stat-episodes">12</span><div data-price-single="$1200">',
            }
            for name, body in files.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(body, encoding="utf-8")
            result = sc.check(str(root), manifest, strict=True)
            self.assertEqual(result["exit_code"], 0, result)
            (root / "sponsorship/media-kit.md").write_text(
                "13 published episodes, 1234 newsletter subscribers", encoding="utf-8")
            result = sc.check(str(root), manifest, strict=True)
            self.assertEqual(result["facts"][0]["copies"][0]["direction"], "canonical_suspect")

    def test_cached_mirror_never_guesses_from_other_branches(self):
        snippet = textwrap.dedent(TEXT.split("```bash\n", 1)[1].split("```", 1)[0])
        with tempfile.TemporaryDirectory(prefix="sibling repo ") as tmp:
            env = dict(os.environ, S=tmp, FILE="page one.md",
                       GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1")

            def git(*args):
                return subprocess.check_output(["git", "-C", tmp, *args], text=True, env=env).strip()

            def mirror():
                return subprocess.run(["bash", "-c", snippet], text=True, env=env,
                                      capture_output=True)

            git("init", "-q", "-b", "main")
            git("config", "user.name", "Example")
            git("config", "user.email", "example@example.org")
            path = Path(tmp) / env["FILE"]
            path.write_text("original", encoding="utf-8")
            git("add", "--", path.name)
            git("commit", "-qm", "original")
            commit = git("rev-parse", "HEAD")
            git("update-ref", "refs/remotes/origin/aaa-test", commit)
            self.assertNotEqual(mirror().returncode, 0)
            git("update-ref", "refs/remotes/origin/main", commit)
            git("symbolic-ref", "refs/remotes/origin/HEAD", "refs/remotes/origin/main")
            path.write_text("uncommitted", encoding="utf-8")
            result = mirror()
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(result.stdout.startswith(commit + " "))
            self.assertTrue(result.stdout.endswith("original"))
            self.assertEqual(path.read_text(encoding="utf-8"), "uncommitted")
            self.assertFalse((Path(tmp) / ".git/FETCH_HEAD").exists())
