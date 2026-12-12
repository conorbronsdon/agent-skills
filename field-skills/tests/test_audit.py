import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


AUDIT = Path(__file__).resolve().parents[1] / "skills/skill-audit/scripts/audit.py"


class Audit(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="skill audit ")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.src = self.root / "source"
        self.dest = self.root / "install"
        self.saved = self.root / "baseline.json"

    def package(self, name="example", body="", header=None):
        path = self.src / name / "SKILL.md"
        path.parent.mkdir(parents=True, exist_ok=True)
        if header is None:
            header = f"name: {name}\ndescription: Example"
        path.write_text(f"---\n{header}\n---\n{body}\n", encoding="utf-8")
        return path

    def audit(self, *args, code=0):
        run = subprocess.run([sys.executable, AUDIT, *args], capture_output=True, text=True)
        self.assertEqual(run.returncode, code, run.stderr + run.stdout)
        self.assertNotIn("Traceback", run.stderr)
        return json.loads(run.stdout) if code != 2 else run.stderr

    def test_examples_are_not_references(self):
        self.package(body="""````md
```
[example](no.md)
```
````
  ~~~md
[bad](missing)
  ~~~
`[inline](fake)` [real](real.md)
""")
        self.assertEqual(len(self.audit(self.src, code=1)["issues"]), 1)
        (self.src / "example/real.md").touch()
        self.audit(self.src)

    def test_destinations(self):
        path = self.package(body=r"""[1](<my guide.md> "Title") ![2](dir%20name.png#image)
[3](nested(1).md) [4](escaped\(2\).md) [5](https://example.org) [6](#ok)""")
        self.assertEqual(len(self.audit(self.src, code=1)["issues"]), 4)
        for name in ["my guide.md", "dir name.png", "nested(1).md", "escaped(2).md"]:
            (path.parent / name).touch()
        self.audit(self.src)

    def test_invalid_links(self):
        self.package(body="[bad](a%00b) [out](../../elsewhere) [utf](%ff)")
        issues = self.audit(self.src, code=1)["issues"]
        self.assertEqual(len(issues), 3)
        self.assertIn("Outside scan root", issues[1])

    def test_empty_or_ambiguous_header(self):
        for field in ("description: # empty", "description: ''", "description: >",
                      "description: hello\nname: extra", "description: ok\ndescription: ok"):
            with self.subTest(field=field):
                self.package(header="name: example\n" + field)
                self.assertIn("Check frontmatter", self.audit(self.src, code=1)["issues"][0])
        self.package(header="name: 'example' # name\ndescription: >-\n  A useful test")
        self.audit(self.src)

    def test_compare_across_roots(self):
        for name in ("one", "two", "three"):
            self.package(name)
        shutil.copytree(self.src, self.dest)
        self.saved.write_text(json.dumps(self.audit(self.src)))
        args = (self.dest, "--baseline", self.saved)
        self.assertEqual(self.audit(*args)["comparison"]["unchanged"], ["one", "three", "two"])
        (self.dest / "two/extra").write_text("custom")
        (self.dest / "one/SKILL.md").unlink()
        (self.dest / "four").mkdir()
        (self.dest / "four/SKILL.md").write_text("---\nname: four\ndescription: New\n---")
        self.assertEqual(self.audit(*args, code=1)["comparison"], {
            "added": ["four"], "missing": ["one"], "changed": ["two"],
            "unchanged": ["three"], "ambiguous": []})

    def test_duplicates_are_ambiguous(self):
        self.package()
        self.saved.write_text(json.dumps(self.audit(self.src)))
        shutil.copytree(self.src, self.dest)
        result = self.audit(self.src, self.dest, "--baseline", self.saved, code=1)
        self.assertEqual(result["comparison"]["ambiguous"], ["example"])

    def test_incomplete_symlink_inventory(self):
        self.package()
        (self.src / "linked").symlink_to(self.src / "example", target_is_directory=True)
        (self.src / "example/script").symlink_to(self.root / "other")
        result = self.audit(self.src, code=1)
        self.assertEqual(len(result["packages"]), 1)
        self.assertEqual(len(result["issues"]), 2)
        self.assertTrue(all("Skipped symlink" in s for s in result["issues"]))

    def test_invalid_baselines(self):
        self.package()
        row = self.audit(self.src)["packages"][0]
        for data in ([], {}, {"issues": ["gap"], "packages": [row]},
                     {"issues": [], "packages": [row, row]},
                     {"issues": [], "packages": [{"name": "test", "sha256": "bad"}]}):
            self.saved.write_text(json.dumps(data))
            self.audit(self.src, "--baseline", self.saved, code=2)
