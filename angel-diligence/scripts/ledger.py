#!/usr/bin/env python3
"""Check a local public-claim ledger. Emit only opaque IDs, counts and review flags."""
import argparse
from calendar import monthrange
from datetime import date
import json
from pathlib import Path
import re
import sys
from urllib.parse import urlsplit


def unique(pairs):
    result = dict(pairs)
    if len(result) != len(pairs):
        raise ValueError("duplicate JSON key")
    return result


def iso(value):
    if isinstance(value, str):
        try:
            parsed = date.fromisoformat(value)
            if parsed.isoformat() == value:
                return parsed
        except ValueError:
            pass
    raise ValueError("expected YYYY-MM-DD")


def read(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique)
    except (OSError, ValueError, RecursionError):
        raise ValueError("expected readable JSON with unique keys") from None
    if not isinstance(data, list):
        raise ValueError("expected an array of public claims")
    return data


def check_fields(row, fields, label):
    if (not isinstance(row, dict) or set(row) != set(fields) or
            any(not isinstance(row[k], str) or not row[k].strip()
                for k in fields if k != "sources")):
        raise ValueError(f"{label}: expected " + ", ".join(fields))


def check(rows, today):
    year, month = divmod(today.year * 12 + today.month - 7, 12)
    cutoff = date(year, month + 1, min(today.day, monthrange(year, month + 1)[1]))
    claims, report = {}, {}
    for number, row in enumerate(rows, 1):
        label = f"claim {number}"
        check_fields(row, ["id", "value", "definition", "as_of", "status", "disproof", "sources"], label)
        key = row["id"]
        if not re.fullmatch(r"C[0-9]{1,8}", key) or key in claims:
            raise ValueError(f"{label}: expected a unique C-number")
        status, sources = row["status"], row["sources"]
        if status not in ("claimed", "verified", "unknown") or not isinstance(sources, list):
            raise ValueError(f"{key}: invalid status or source list")
        if not sources and status != "unknown":
            raise ValueError(f"{key}: missing sources")
        stamp = iso(row["as_of"])
        if stamp > today:
            raise ValueError(f"{key}: claim after report date")
        flags = set()
        if stamp < cutoff:
            flags.add("old_claim")
        groups, urls, evidence = {}, set(), []
        for index, source in enumerate(sources, 1):
            label = f"{key} source {index}"
            check_fields(source, ["url", "owner", "group", "basis", "published", "fetched"], label)
            group, basis, url = source["group"].strip(), source["basis"], source["url"]
            if basis not in ("company", "independent", "unresolved"):
                raise ValueError(f"{label}: invalid basis")
            if groups.setdefault(group, basis) != basis:
                raise ValueError(f"{label}: conflicting basis within an origin group")
            try:
                link = urlsplit(url)
                if link.scheme not in ("https", "http") or not link.hostname or any(c.isspace() for c in url):
                    raise ValueError
            except ValueError:
                raise ValueError(f"{label}: expected HTTP(S) URL") from None
            if url in urls:
                raise ValueError(f"{label}: URL already counted for this claim")
            urls.add(url)
            fetched = iso(source["fetched"])
            if fetched > today:
                raise ValueError(f"{label}: fetched after report date")
            if source["published"] == "undated":
                flags.add("undated_source")
            else:
                published = iso(source["published"])
                if published > fetched:
                    raise ValueError(f"{label}: publication after access")
                if published < cutoff:
                    flags.add("old_source")
            evidence.append((group, basis, url, source["owner"], source["published"]))
        independent = list(groups.values()).count("independent")
        if status == "verified" and not independent:
            raise ValueError(f"{key}: verified requires independent evidence")
        if status == "claimed" and "company" not in groups.values():
            raise ValueError(f"{key}: claimed requires company evidence")
        if len(groups) < len(sources):
            flags.add("shared_origin")
        if status == "unknown":
            flags.add("unresolved")
        claims[key] = (row["definition"], row["value"], stamp, status, sorted(evidence), row["disproof"])
        report[key] = dict(origins=len(groups), independent=independent, flags=sorted(flags))
    return claims, report


def compare(old, new):
    changes = {}
    for key in sorted(old.keys() | new.keys()):
        if key not in old:
            changes[key] = ["new"]
        elif key not in new:
            changes[key] = ["missing"]
        else:
            fields = ("definition", "value", "as_of", "status", "evidence", "disproof")
            changes[key] = [k for k, a, b in zip(fields, old[key], new[key]) if a != b] or ["unchanged"]
    return changes


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("ledger", type=Path)
    parser.add_argument("--as-of", required=True, type=iso)
    parser.add_argument("--previous", type=Path)
    args = parser.parse_args()
    try:
        current, review = check(read(args.ledger), args.as_of)
        result = {"review": review}
        if args.previous:
            previous, _ = check(read(args.previous), args.as_of)
            result["changes"] = compare(previous, current)
        print(json.dumps(result, indent=2))
    except ValueError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
