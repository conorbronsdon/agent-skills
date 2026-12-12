"""Read-only skill inventory. Python 3.9+, standard library."""
import argparse
import hashlib
import json
import os
import re
from pathlib import Path
from urllib.parse import unquote, urlsplit


def files(root, skipped=None):
    def fail(error):
        raise error

    for directory, dirs, names in os.walk(root, onerror=fail):
        dirs[:] = sorted(d for d in dirs if d not in {".git", "__pycache__", "node_modules", ".venv"})
        regular = set(names)
        for name in sorted(names + dirs):
            entry = Path(directory) / name
            if entry.is_symlink():
                if skipped is not None:
                    skipped.add(str(entry))
                continue
            if name in regular:
                yield entry


def fingerprint(root):
    digest = hashlib.sha256()
    for path in files(root):
        if path.is_symlink() or not path.is_file():
            continue
        digest.update(os.fsencode(path.relative_to(root).as_posix()) + b"\0")
        content = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(65536), b""):
                content.update(block)
        digest.update(content.digest())
    return digest.hexdigest()


def links(body):
    """Inline destinations, including angle-delimited names and one nested pair."""
    fence = None
    for line in body.splitlines():
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{%d,}" % len(fence) + r"[ \t]*", line):
                fence = None
            continue
        match = re.match(r" {0,3}(`{3,}|~{3,})", line)
        if match:
            fence = match[1]
            continue
        line = re.sub(r"(?<!`)(`+)(?!`).*?(?<!`)\1(?!`)", "", line)
        for match in re.finditer(
                r"""\]\(\s*(?:<([^>]+)>|((?:\\.|[^()\s\\]|\([^()]*\))+))"""
                r"""(?:\s+(?:"[^"]*"|'[^']*'|\([^()]*\)))?\s*\)""", line):
            yield re.sub(r"\\([() #])", r"\1", match[1] or match[2])


def check_links(body, path, root, issues):
    for link in links(body):
        if link.startswith(("#", "/", "?")) or re.match(r"^[A-Za-z][A-Za-z0-9+.-]*:", link):
            continue
        try:
            dest = unquote(urlsplit(link).path, errors="strict")
            target = (path.parent / dest).resolve()
            if not target.is_relative_to(root):
                issues.append(f"Outside scan root {path} {link}")
            elif not target.exists():
                issues.append(f"Missing link {path} {link}")
        except (ValueError, OSError, RuntimeError) as exc:
            issues.append(f"Invalid link {path} {link} ({exc})")


def header_name(header, path, issues):
    names = re.findall(r"(?m)^name:[ \t]*(.*)$", header)
    desc = re.findall(r"(?m)^description:[ \t]*(.*)$", header)
    name = re.fullmatch(r"""(['"]?)([a-z0-9]+(?:-[a-z0-9]+)*)\1(?:[ \t]+#.*)?[ \t]*""",
                        names[0]) if len(names) == 1 else None
    value = desc[0].strip() if len(desc) == 1 else ""
    if re.fullmatch(r"[>|][+-]?(?:\s+#.*)?", value):
        block = re.search(r"(?m)^description:.*\n((?:[ \t]+.*(?:\n|$)|\n)*)", header)
        value = block[1].strip() if block else ""
    if (not name or len(name[2]) > 64 or not value or value.startswith("#")
            or re.fullmatch(r"""(['"])\s*\1(?:\s+#.*)?""", value)):
        issues.append(f"Check frontmatter {path}")
    return name[2] if name else path.parent.name


def audit(roots):
    issues, packages, seen = [], [], set()
    resolved, skipped = set(), set()
    for entry in roots:
        try:
            resolved.add(entry.resolve())
        except (OSError, RuntimeError) as exc:
            issues.append(f"Invalid root {entry} {exc}")
    for root in sorted(resolved):
        if not root.is_dir():
            issues.append(f"Missing directory {root}")
            continue
        try:
            paths = [p for p in files(root, skipped) if p.name == "SKILL.md"]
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
            key = header_name(header, path, issues)
            packages.append(dict(name=key, path=str(path), sha256=digest))
            check_links(parts[2] if header else text, path, root, issues)
    for entry in sorted(skipped):
        issues.append(f"Skipped symlink {entry}")
    groups = {}
    for item in packages:
        groups.setdefault(item["name"], []).append(item["sha256"])
    for name, hashes in groups.items():
        if len(hashes) > 1:
            kind = "Divergent" if len(set(hashes)) > 1 else "Identical"
            issues.append(f"{kind} copies of {name}")
    return dict(packages=packages, issues=issues)


def compare(result, baseline):
    """Match by skill name across hosts. Never guess which duplicate is active."""
    if (not isinstance(baseline, dict) or not isinstance(baseline.get("packages"), list)
            or baseline.get("issues") != [] or not baseline["packages"]):
        raise ValueError("baseline must be a nonempty, clean audit report")
    before = {}
    for item in baseline["packages"]:
        if (not isinstance(item, dict) or not isinstance(item.get("name"), str)
                or not item["name"] or item["name"] in before
                or not isinstance(item.get("sha256"), str)
                or not re.fullmatch(r"[a-f0-9]{64}", item["sha256"])):
            raise ValueError("invalid or duplicate baseline package")
        before[item["name"]] = item["sha256"]
    after = {}
    for item in result["packages"]:
        after.setdefault(item["name"], []).append(item["sha256"])
    groups = {k: [] for k in ("added", "missing", "changed", "unchanged", "ambiguous")}
    for name in sorted(before.keys() | after.keys()):
        if name not in after:
            kind = "missing"
        elif len(after[name]) > 1:
            kind = "ambiguous"
        elif name not in before:
            kind = "added"
        elif before[name] == after[name][0]:
            kind = "unchanged"
        else:
            kind = "changed"
        groups[kind].append(name)
    return groups


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("roots", nargs="+", type=Path)
    parser.add_argument("--baseline", type=Path, help="clean audit JSON from the expected installation")
    args = parser.parse_args()
    result = audit(args.roots)
    failed = bool(result["issues"])
    if args.baseline:
        try:
            baseline = json.loads(args.baseline.read_text(encoding="utf-8-sig"))
            changes = compare(result, baseline)
        except (OSError, ValueError) as exc:
            parser.error(f"cannot compare baseline: {exc}")
        result["comparison"] = changes
        failed |= any(names for kind, names in changes.items() if kind != "unchanged")
    print(json.dumps(result, indent=2))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
