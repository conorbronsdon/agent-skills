#!/usr/bin/env python3
"""Locate verbatim excerpts in a local UTF-8 source without printing its text."""
import argparse
from bisect import bisect_right
import hashlib
import json
from pathlib import Path
import re


def normalize(text):
    return text.replace("\r\n", "\n").replace("\r", "\n")


def locate(source, rows):
    if not isinstance(rows, list) or not rows:
        raise ValueError("expected a non-empty array of excerpts")
    text = normalize(source)
    starts = [0] + [i + 1 for i, char in enumerate(text) if char == "\n"]

    def position(offset):
        number = bisect_right(starts, offset)
        return dict(line=number, column=offset - starts[number - 1] + 1)

    results, ids = [], set()
    for index, row in enumerate(rows, 1):
        if not isinstance(row, dict) or set(row) - {"id", "quote", "line"}:
            raise ValueError(f"row {index} needs id, quote and optionally line")
        key, quote = row.get("id"), row.get("quote")
        if not isinstance(key, str) or not key.strip() or key in ids:
            raise ValueError(f"row {index} needs a unique nonempty id")
        ids.add(key)
        if not isinstance(quote, str) or not quote.strip():
            raise ValueError(f"row {index} needs a nonempty verbatim quote")
        quote = normalize(quote)
        first, limit = 0, len(text)
        if "line" in row:
            line = row["line"]
            if type(line) is not int or line < 1:
                raise ValueError(f"row {index} needs a positive starting line number")
            if line > len(starts):
                results.append(dict(id=key, status="missing"))
                continue
            first = starts[line - 1]
            if line < len(starts):
                limit = starts[line]
        start = text.find(quote, first)
        if start < 0 or start >= limit:
            results.append(dict(id=key, status="missing"))
            continue
        second = text.find(quote, start + 1)
        if 0 <= second < limit:
            results.append(dict(id=key, status="ambiguous", first=position(start),
                                second=position(second)))
            continue
        results.append(dict(id=key, status="located", start=position(start),
                            end=position(start + len(quote) - 1)))
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("excerpts", type=Path, help="local JSON array of {id, quote, line?}")
    parser.add_argument("--expect-sha256", help="require this exact source revision")
    args = parser.parse_args()
    try:
        data = args.source.read_bytes()
        digest = hashlib.sha256(data).hexdigest()
        if args.expect_sha256 is not None:
            if not re.fullmatch("[0-9a-fA-F]{64}", args.expect_sha256):
                raise ValueError("expected 64 hexadecimal characters for the source digest")
            if digest != args.expect_sha256.lower():
                print(json.dumps(dict(status="source changed", sha256=digest)))
                return 1
        source = data.decode("utf-8-sig")
        rows = json.loads(args.excerpts.read_text(encoding="utf-8-sig"))
        results = locate(source, rows)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(dict(sha256=digest, results=results), indent=2))
    return int(any(row["status"] != "located" for row in results))


if __name__ == "__main__":
    raise SystemExit(main())
