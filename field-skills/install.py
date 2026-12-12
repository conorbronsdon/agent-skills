"""Copy selected skills into an explicit skills directory without replacing existing installations."""
import argparse
import shutil
from pathlib import Path

source = Path(__file__).resolve().parent / "skills"
names = sorted(p.name for p in source.iterdir() if (p / "SKILL.md").is_file())
parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("destination", type=Path, help="e.g. /project/.agents/skills")
parser.add_argument("skills", nargs="*", help="default all: " + ", ".join(names))
parser.add_argument("--dry-run", action="store_true")
args = parser.parse_args()
selected = sorted(set(args.skills or names))
for name in selected:
    if name not in names:
        parser.error(f"unknown skill {name}")
    target = args.destination / name
    if target.exists() or target.is_symlink():
        parser.error(f"already exists {target}")
    if target.resolve().is_relative_to(source):
        parser.error("destination inside collection")
for name in selected:
    target = args.destination / name
    if not args.dry_run:
        shutil.copytree(source / name, target, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    print(target)
