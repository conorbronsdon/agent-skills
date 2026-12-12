#!/usr/bin/env python3
"""Summarize a human-grouped research sheet without fetching URLs or writing files."""
import argparse
import calendar
import csv
from datetime import date
import json
from pathlib import Path
import sys
from urllib.parse import urlsplit

FIELDS = ["recording_id", "original_date", "url", "review"]
LEVELS = ("listing", "notes", "passages")


def iso(value):
    result = date.fromisoformat(value)
    if result.isoformat() != value:
        raise ValueError("expected YYYY-MM-DD")
    return result


def months_before(end, months):
    year, month = divmod(end.year * 12 + end.month - 1 - months, 12)
    return date(year, month + 1, min(end.day, calendar.monthrange(year, month + 1)[1]))


def summarize(stream, end):
    rows = csv.reader(stream, strict=True)
    if next(rows, None) != FIELDS:
        raise ValueError("expected header " + ",".join(FIELDS))
    recordings, owners = {}, {}
    leads = 0
    for row in rows:
        if len(row) != len(FIELDS):
            raise ValueError(f"line {rows.line_num}: expected four columns")
        key, stamp, url, review = (item.strip() for item in row)
        try:
            link = urlsplit(url)
            if link.scheme not in ("http", "https") or not link.hostname or any(c.isspace() for c in url):
                raise ValueError
        except ValueError:
            raise ValueError(f"line {rows.line_num}: expected an episode URL") from None
        if review == "lead":
            if key or stamp:
                raise ValueError(f"line {rows.line_num}: leave lead ID and date blank")
            leads += 1
            continue
        if not key or review not in LEVELS:
            raise ValueError(f"line {rows.line_num}: expected recording ID and review level")
        try:
            published = iso(stamp)
        except ValueError:
            raise ValueError(f"line {rows.line_num}: expected original date YYYY-MM-DD") from None
        if published > end:
            raise ValueError(f"line {rows.line_num}: publication after report date")
        if owners.setdefault(url, key) != key:
            raise ValueError(f"line {rows.line_num}: same URL assigned to different recordings")
        previous, level = recordings.get(key, (published, 0))
        if previous != published:
            raise ValueError(f"line {rows.line_num}: conflicting original dates, review the grouping")
        recordings[key] = published, max(level, LEVELS.index(review))

    result = dict(as_of=end.isoformat(), recordings=len(recordings), lead_rows=leads,
                  reviewed=sum(level > 0 for _, level in recordings.values()),
                  passages=sum(level == 2 for _, level in recordings.values()))
    for months in (6, 12, 18):
        start = months_before(end, months)
        result[f"last_{months}_months"] = sum(day >= start for day, _ in recordings.values())
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path)
    parser.add_argument("--as-of", required=True, type=iso)
    args = parser.parse_args()
    try:
        with args.sheet.open(encoding="utf-8-sig", newline="") as stream:
            print(json.dumps(summarize(stream, args.as_of), indent=2))
    except (OSError, UnicodeError, csv.Error):
        sys.exit("Cannot read UTF-8 appearance CSV")
    except ValueError as exc:
        sys.exit(str(exc))


if __name__ == "__main__":
    main()
