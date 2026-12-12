"""Read-only skill inventory. Python 3.9+, standard library."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def files(root):
    def fail(error):
        raise error

    for directory, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = sorted(d for d in dirs if d not in {".git", "__pycache__", "node_modules", ".venv"})
        for name in sorted(names):
            yield Path(directory) / name


def fingerprint(root):
    digest = hashlib.sha256()
    for path in files(root):
        if path.is_symlink() or not path.is_file():
            continue
        digest.update(path.relative_to(root).as_posix().encode() + b"\0")
        content = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(65536), b""):
                content.update(block)
        digest.update(content.digest())
    return digest.hexdigest()


def audit(roots):
    issues, packages, seen = [], [], set()
    for root in sorted(set(p.resolve() for p in roots)):
        if not root.is_dir():
            issues.append(f"Missing directory {root}")
            continue
        try:
            paths = [p for p in files(root) if p.name == "SKILL.md"]
            if not paths:
                issues.append(f"No skills in {root}")
        except OSError as exc:
            issues.append(str(exc))
            continue
        for path in paths:
            if path in seen:
                continue
            seen.add(path)
            if path.is_symlink() or not path.is_file():
                issues.append(f"Skipped nonregular entry {path}")
                continue
            try:
                text = path.read_text(encoding="utf-8-sig")
                digest = fingerprint(path.parent)
            except (OSError, UnicodeError) as exc:
                issues.append(f"{path} {exc}")
                continue
            parts = re.split(r"(?m)^---[ \t]*$", text, maxsplit=2)
            header = parts[1] if len(parts) == 3 and not parts[0] else ""
            name = re.search(r"""(?m)^name:[ \t]*['"]?([a-z0-9-]+)['"]?[ \t]*(?:#.*)?$""", header)
            if not name or not re.search(r"(?m)^description:[ \t]*\S", header):
                issues.append(f"Check frontmatter {path}")
            key = name[1] if name else path.parent.name
            packages.append(dict(name=key, path=str(path), sha256=digest))
            for link in re.findall(r"\]\(([^\s)]+)\)", text):
                if link.startswith(("#", "/", "<")) or re.match(r"^[a-zA-Z][\w+.-]*:", link):
                    continue
                target = (path.parent / unquote(urlsplit(link).path)).resolve()
                if not target.is_relative_to(root):
                    issues.append(f"Outside scan root {path} {link}")
                elif not target.exists():
                    issues.append(f"Missing link {path} {link}")
    groups = {}
    for item in packages:
        groups.setdefault(item["name"], []).append(item["sha256"])
    for name, hashes in groups.items():
        if len(hashes) > 1:
            kind = "Divergent" if len(set(hashes)) > 1 else "Identical"
            issues.append(f"{kind} copies of {name}")
    return dict(packages=packages, issues=issues)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path)
    result = audit(parser.parse_args().roots)
    print(json.dumps(result, indent=2))
    raise SystemExit(int(bool(result["issues"])))
