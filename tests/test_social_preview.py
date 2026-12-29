import importlib.util
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "social-preview/scripts/card.py"
spec = importlib.util.spec_from_file_location("card", SCRIPT)
card = importlib.util.module_from_spec(spec)
spec.loader.exec_module(card)

try:
    card.find_chrome()
    HAVE_CHROME = True
except card.Failure:
    HAVE_CHROME = False

FILL = {"name": "sample", "headline": "Finds the stale copy", "support": "Reads local files",
        "owner": "example", "command": "sample check", "output": "1 stale copy"}


def run(*args, **env):
    return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], capture_output=True,
                          text=True, env=dict(os.environ, **env))


class UsageTests(unittest.TestCase):
    def test_missing_card_and_browser_exit_2(self):
        with tempfile.TemporaryDirectory() as tmp:
            page = Path(tmp) / "a.html"
            self.assertEqual(run("render", page, Path(tmp) / "a.png").returncode, 2)
            page.write_text("<head></head><p>x")
            result = run("render", page, Path(tmp) / "a.png", CHROME="no-such-browser")
            self.assertEqual(result.returncode, 2)
            self.assertIn("no-such-browser", result.stderr)

    def test_ci_has_a_browser(self):
        if os.environ.get("CI"):
            self.assertTrue(HAVE_CHROME, "render tests would be skipped")

    def test_size_limit_leaves_no_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            shot, out = Path(tmp) / "shot.png", Path(tmp) / "out.png"
            shot.write_bytes(b"x" * card.MAX_BYTES)
            with self.assertRaisesRegex(card.Failure, "1 MB limit") as caught:
                card.save(shot, out, False)
            self.assertEqual(caught.exception.code, 1)
            self.assertFalse(out.exists())
            shot.write_bytes(b"x" * (card.MAX_BYTES - 1))
            card.save(shot, out, False)
            self.assertTrue(out.exists())


@unittest.skipUnless(HAVE_CHROME, "needs Chrome")
class RenderTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory(prefix="card test ")
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def render(self, template="proof", *args, **changes):
        text = (ROOT / f"social-preview/assets/{template}.html").read_text(encoding="utf-8")
        for key, value in {**FILL, **changes}.items():
            text = text.replace("{{" + key + "}}", value)
        page = self.dir / "card.html"
        page.write_text(text, encoding="utf-8")
        return run("render", page, self.dir / "out.png", *args)

    def test_renders_exact_size_and_will_not_overwrite(self):
        result = self.render()
        self.assertEqual(result.returncode, 0, result.stderr)
        out = self.dir / "out.png"
        self.assertEqual(card.png_size(out), (1280, 640))
        before = out.read_bytes()
        self.assertEqual(self.render(name="changed").returncode, 2)
        self.assertEqual(out.read_bytes(), before)
        self.assertEqual(self.render("proof", "--force", name="changed").returncode, 0)
        self.assertNotEqual(out.read_bytes(), before)

    def test_rejects_bad_cards_without_writing(self):
        cases = [
            (dict(name='<span style="display:inline-block;width:60px">squeezed</span>'),
             "text spills out of its box: squeezed"),
            (dict(headline="word " * 90), "text outside the safe margin"),
            (dict(support='<span style="display:block;height:40px;overflow:hidden">'
                          '<span style="display:block">one<br>two<br>clipped</span></span>'),
             "text is cut off: clipped"),
            (dict(support='<style>body{width:300px}</style>x', headline="far beyond the narrowed body"),
             "text is cut off: far beyond"),
            (dict(support='<style>.support::before{content:"hidden claim"}</style>x'),
             'text in ::before cannot be measured, put it in the page: "hidden claim"'),
            (dict(support='<i style="background:url(gone.png)">x</i>'),
             "background image did not load: gone.png"),
            (dict(support="{{support}}"), "unfilled placeholder: {{support}}"),
        ]
        for changes, message in cases:
            with self.subTest(message=message):
                result = self.render(**changes)
                self.assertEqual(result.returncode, 1, result.stderr)
                self.assertIn(message, result.stderr)
                self.assertFalse((self.dir / "out.png").exists())

    def test_art_loads_relative_to_the_card(self):
        missing = self.render("art", art="art.png", prompt="none")
        self.assertEqual(missing.returncode, 1)
        self.assertIn("image did not load: art.png", missing.stderr)
        (self.dir / "art.png").write_bytes((ROOT / "docs/social-preview.png").read_bytes())
        self.assertEqual(self.render("art", art="art.png", prompt="none").returncode, 0)

    def test_relative_art_with_any_head_tag(self):
        (self.dir / "art.png").write_bytes((ROOT / "docs/social-preview.png").read_bytes())
        body = '<style>body{background:url(art.png)}</style><img src="art.png" width="300">'
        for number, page in enumerate(['<!DOCTYPE html><html><HEAD lang="en"></HEAD>' + body, body]):
            with self.subTest(page=page):
                (self.dir / "card.html").write_text(page)
                result = run("render", self.dir / "card.html", self.dir / f"{number}.png")
                self.assertEqual(result.returncode, 0, result.stderr)

    def test_sheet_tiles_cards(self):
        source = ROOT / "docs/social-preview.png"
        out = self.dir / "new folder" / "sheet.png"
        result = run("sheet", out, source, source, source, source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(card.png_size(out), (1280, 520))


if __name__ == "__main__":
    unittest.main()
