#!/usr/bin/env python3
"""Render and check social preview cards with headless Chrome.

  card.py render CARD.html OUT.png [--size 1280x640] [--force]
  card.py sheet  OUT.png CARD.png [CARD.png ...] [--force]

`render` measures the page before saving it: text must stay in the safe margin
and inside its own box, and images must load. OUT may be .png or .jpg; .jpg
needs Pillow. `sheet` tiles cards at thumbnail size. Exit 1 means the card
failed a check, 2 means bad usage or a missing tool.
"""
import argparse
from contextlib import contextmanager
import html
import json
import os
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import tempfile

MARGIN = 40
MAX_BYTES = 1_000_000  # GitHub asks for under 1 MB

MEASURE = """<script>addEventListener('load', async () => {
  await document.fonts.ready;
  const W = %d, H = %d, M = %d, out = [];
  const walk = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  const root = document.documentElement, rootClips = getComputedStyle(root).overflow !== 'visible';
  for (let n; n = walk.nextNode();) {
    const p = n.parentElement;
    if (!n.data.trim() || p.closest('script,style')) continue;
    const s = getComputedStyle(p);
    if (s.visibility === 'hidden' || s.display === 'none') continue;
    const r = document.createRange(); r.selectNodeContents(n);
    let box = p;
    while (getComputedStyle(box).display === 'inline' && box.parentElement) box = box.parentElement;
    // Glyph boxes are taller than a tight line-height, so allow part of a line.
    const slack = parseFloat(s.fontSize) * 0.4;
    const b = box.getBoundingClientRect(), label = n.data.trim().slice(0, 50);
    for (const t of r.getClientRects()) {
      if (!t.width) continue;
      if (t.left < M || t.top < M || t.right > W - M || t.bottom > H - M) {
        out.push('text outside the safe margin: ' + label); break; }
      if (t.right > b.right + 1 || t.bottom > b.bottom + slack) {
        out.push('text spills out of its box: ' + label); break; }
      let cut = false;
      for (let a = box; a && a !== root; a = a.parentElement) {
        // The body's own overflow moves to the viewport unless the root sets one.
        if (a === document.body && !rootClips) continue;
        if (getComputedStyle(a).overflow === 'visible') continue;
        const c = a.getBoundingClientRect();
        cut = cut || t.left < c.left - 1 || t.right > c.right + 1 || t.top < c.top - slack || t.bottom > c.bottom + slack;
      }
      if (cut) { out.push('text is cut off: ' + label); break; }
    }
  }
  for (const i of document.images)
    if (!i.complete || !i.naturalWidth) out.push('image did not load: ' + i.getAttribute('src'));
  for (const e of document.querySelectorAll('*'))
    for (const pseudo of [null, '::before', '::after']) {
      const words = pseudo && getComputedStyle(e, pseudo).content.replace(/^(none|normal)$|url\\([^)]*\\)/g, '');
      if (words && /[\\p{L}\\p{N}]/u.test(words))
        out.push('text in ' + pseudo + ' cannot be measured, put it in the page: ' + words.slice(0, 50));
      for (const [, url] of getComputedStyle(e, pseudo).backgroundImage.matchAll(/url\\("([^"]*)"\\)/g)) {
        const loaded = await new Promise(done => {
          const i = new Image(); i.onload = () => done(true); i.onerror = () => done(false); i.src = url; });
        if (!loaded) { out.push('background image did not load: ' + url.split('/').pop().slice(0, 80)); }
      }
    }
  const left = document.documentElement.outerHTML.match(/\\{\\{[^{}]*\\}\\}/g);
  if (left) out.push('unfilled placeholder: ' + [...new Set(left)].join(' '));
  const e = document.createElement('pre'); e.id = 'card-report';
  e.textContent = JSON.stringify({problems: out}); document.body.append(e);
});</script>"""


class Failure(Exception):
    def __init__(self, message, code=2):
        super().__init__(message)
        self.code = code


def find_chrome():
    chosen = os.environ.get("CHROME")
    if chosen:
        found = shutil.which(chosen)
        if not found:
            raise Failure(f"CHROME does not point to a program: {chosen}")
        return found
    names = ["google-chrome", "google-chrome-stable", "chromium", "chromium-browser", "chrome", "msedge"]
    paths = ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
             "/Applications/Chromium.app/Contents/MacOS/Chromium",
             "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge"]
    for base in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
        if os.environ.get(base):
            paths += [os.path.join(os.environ[base], "Google/Chrome/Application/chrome.exe"),
                      os.path.join(os.environ[base], "Microsoft/Edge/Application/msedge.exe")]
    for name in names + paths:
        found = shutil.which(name)
        if found:
            return found
    raise Failure("Chrome, Chromium or Edge is required; set CHROME to its path")


def chrome(page, size, work, *extra):
    command = [find_chrome(), "--headless", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
               "--force-device-scale-factor=1", "--blink-settings=preferredColorScheme=1",
               "--virtual-time-budget=10000", "--run-all-compositor-stages-before-draw",
               f"--user-data-dir={work / 'profile'}", f"--window-size={size[0]},{size[1]}",
               *extra, page.as_uri()]
    try:
        return subprocess.run(command, capture_output=True, timeout=90).stdout.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        raise Failure("Chrome timed out")


@contextmanager
def workdir():
    # Chrome can hold its profile open for a moment on Windows, so ignore leftovers.
    path = tempfile.mkdtemp(prefix="card-")
    try:
        yield Path(path)
    finally:
        shutil.rmtree(path, ignore_errors=True)


def png_size(path):
    data = path.read_bytes()[:24]
    if data[:8] != b"\x89PNG\r\n\x1a\n" or len(data) < 24:
        raise Failure(f"not a PNG: {path}")
    return struct.unpack(">II", data[16:24])


def screenshot(page, size, work):
    shot = work / "shot.png"
    chrome(page, size, work, f"--screenshot={shot}")
    if not shot.is_file():
        raise Failure("Chrome did not write a screenshot")
    if png_size(shot) != size:
        raise Failure(f"expected {size[0]}x{size[1]}, got {png_size(shot)}", 1)
    return shot


def save(shot, out, force):
    if out.exists() and not force:
        raise Failure(f"{out} exists; pass --force to replace it")
    out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() in (".jpg", ".jpeg"):
        try:
            from PIL import Image
        except ImportError:
            raise Failure("JPEG output needs Pillow; use a .png path instead")
        converted = shot.with_suffix(".jpg")
        with Image.open(shot) as image:
            image.convert("RGB").save(converted, quality=92)
        shot = converted
    if shot.stat().st_size >= MAX_BYTES:
        raise Failure(f"{shot.stat().st_size} bytes is over GitHub's 1 MB limit; simplify the art or use .jpg", 1)
    shutil.copyfile(shot, out)


def render(args):
    match = re.fullmatch(r"(\d{3,4})x(\d{3,4})", args.size)
    if not match:
        raise Failure("--size looks like 1280x640")
    size = (int(match[1]), int(match[2]))
    source = args.card.resolve()
    if not source.is_file():
        raise Failure(f"no such file: {args.card}")
    text = source.read_text(encoding="utf-8-sig")
    base = f'<base href="{html.escape(source.parent.as_uri())}/">'
    with workdir() as work:
        page = work / "card.html"
        # A base tag right after the doctype lands in the head, however the page writes its own.
        doctype = re.match(r"\s*(<!doctype[^>]*>)?", text, re.I).end()
        page.write_text(text[:doctype] + base + text[doctype:], encoding="utf-8")
        probe = work / "probe.html"
        probe.write_text(page.read_text(encoding="utf-8") + MEASURE % (*size, MARGIN), encoding="utf-8")
        found = re.search(r'<pre id="card-report">(.*?)</pre>', chrome(probe, size, work, "--dump-dom"), re.S)
        if not found:
            raise Failure("could not measure the card in Chrome")
        problems = json.loads(html.unescape(found[1]))["problems"]
        if problems:
            raise Failure("\n".join(problems), 1)
        save(screenshot(page, size, work), args.out, args.force)
    print(f"wrote {args.out} ({size[0]}x{size[1]}, {args.out.stat().st_size // 1024} KB)")


def sheet(args):
    for card in args.cards:
        if not card.is_file():
            raise Failure(f"no such file: {card}")
    columns = min(3, len(args.cards))
    rows = -(-len(args.cards) // columns)
    tiles = "".join(f'<figure><img src="{html.escape(c.resolve().as_uri())}"><figcaption>'
                    f"{html.escape(c.resolve().parent.parent.name + ' / ' + c.name)}</figcaption></figure>" for c in args.cards)
    # Headless windows narrower than about 500px are cropped, so keep a floor.
    size = (max(500, columns * 420 + 20), rows * 250 + 20)
    with workdir() as work:
        page = work / "sheet.html"
        page.write_text('<!doctype html><meta charset="utf-8"><style>body{margin:10px;background:#fff;display:grid;'
                        f"grid-template-columns:repeat({columns},420px);font:14px sans-serif}}figure{{margin:10px;height:230px}}"
                        "img{width:400px;height:200px;object-fit:contain;background:#ddd}</style>" + tiles, encoding="utf-8")
        shot = screenshot(page, size, work)
        if args.out.exists() and not args.force:
            raise Failure(f"{args.out} exists; pass --force to replace it")
        args.out.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(shot, args.out)
    print(f"wrote {args.out}")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    commands = parser.add_subparsers(dest="command", required=True)
    one = commands.add_parser("render")
    one.add_argument("card", type=Path)
    one.add_argument("out", type=Path)
    one.add_argument("--size", default="1280x640")
    one.set_defaults(run=render)
    many = commands.add_parser("sheet")
    many.add_argument("out", type=Path)
    many.add_argument("cards", type=Path, nargs="+")
    many.set_defaults(run=sheet)
    for sub in (one, many):
        sub.add_argument("--force", action="store_true", help="replace an existing output")
    args = parser.parse_args(argv)
    try:
        args.run(args)
    except Failure as error:
        print(error, file=sys.stderr)
        return error.code
    return 0


if __name__ == "__main__":
    sys.exit(main())
