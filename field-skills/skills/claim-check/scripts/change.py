#!/usr/bin/env python3
"""Compare like-for-like values, percentages or event counts. No network."""
import argparse
from fractions import Fraction
import json
import re


def parse(kind, text):
    if kind == "rates":
        if not re.fullmatch(r"[0-9]{1,40}/[0-9]{1,40}", text):
            raise ValueError("rates need integer events/total pairs, e.g. 8/200")
        count, total = map(int, text.split("/"))
        if not total or count > total:
            raise ValueError("each rate needs 0 <= events <= total and a positive total")
        return Fraction(100 * count, total), total
    if not re.fullmatch(r"[+-]?(?:[0-9]{1,40}(?:\.[0-9]{1,40})?|\.[0-9]{1,40})", text):
        raise ValueError("use a plain decimal without commas, units or a percent sign")
    return Fraction(text), None


def display(number, places):
    """Round half away from zero once, retaining an exact value for review."""
    factor = 10 ** places
    units = int(abs(number) * factor + Fraction(1, 2))
    whole, part = divmod(units, factor)
    value = str(whole) + (f".{part:0{places}d}" if places else "")
    if number < 0 and units:
        value = "-" + value
    return {"exact": str(number), "display": value,
            "rounded": Fraction(units, factor) != abs(number)}


def change(kind, before, after, places):
    first, old_total = parse(kind, before)
    last, new_total = parse(kind, after)
    delta = last - first
    notes = []
    report = dict(kind=kind, inputs=[before, after],
                  unit="percent" if kind != "values" else "source units",
                  before=display(first, places), after=display(last, places),
                  direction="increase" if delta > 0 else "decrease" if delta < 0 else "flat")
    if kind == "values":
        report["absolute_change"] = display(delta, places)
    else:
        report["percentage_points"] = display(delta, places)
        report["basis_points"] = display(delta * 100, places)
    if old_total != new_total:
        notes.append("Denominators differ. Check population, coverage and observation windows.")
    report["relative_percent"] = display(delta * 100 / first, places) if first > 0 else None
    if first == 0:
        notes.append("Relative change is undefined from zero.")
    elif first < 0:
        notes.append("Negative baseline. Report the signed change in original units.")
    if delta and display(delta, places)["display"] == display(Fraction(0), places)["display"]:
        notes.append("The change rounds to zero. Increase precision or report a bound.")
    return dict(report, notes=notes)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kind", choices=["values", "percent", "rates"])
    parser.add_argument("before")
    parser.add_argument("after")
    parser.add_argument("--places", type=int, choices=range(10), default=2)
    args = parser.parse_args()
    try:
        report = change(args.kind, args.before, args.after, args.places)
    except ValueError as error:
        parser.error(str(error))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
