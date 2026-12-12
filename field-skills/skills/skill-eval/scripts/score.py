"""Compare recorded responses against a frozen case set."""
import argparse
import json
from pathlib import Path


def index(rows, cases=False):
    if not isinstance(rows, list) or (cases and not rows):
        raise ValueError("Expected an array and at least one case")
    result = {}
    for row in rows:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not row["id"].strip():
            raise ValueError("Each record needs a string id")
        key = row["id"]
        if key in result:
            raise ValueError(f"Duplicate id {key}")
        if (cases or "active" in row) and type(row.get("active")) is not bool:
            raise ValueError(f"Expected boolean active for {key}")
        field = "prompt" if cases else "text"
        if not isinstance(row.get(field), str) or (cases and not row[field].strip()):
            raise ValueError(f"Expected {field} for {key}")
        for rule in ("require", "forbid"):
            terms = row.get(rule, [])
            if not isinstance(terms, list) or any(not isinstance(t, str) or not t.strip() for t in terms):
                raise ValueError(f"Invalid {rule} for {key}")
        result[key] = row
    return result


def score(cases, observations):
    expected = index(cases, True)
    actual = index(observations)
    extra = actual.keys() - expected.keys()
    if extra:
        raise ValueError(f"Unknown cases {sorted(extra)}")
    results = {}
    for key, case in expected.items():
        row = actual.get(key)
        if row is None:
            results[key] = ["missing response"]
            continue
        failures = []
        if "active" not in row:
            failures.append("activation unknown")
        elif case["active"] != row["active"]:
            failures.append("missed trigger" if case["active"] else "false activation")
        for rule in ("require", "forbid"):
            for term in case.get(rule, []):
                if (term.casefold() in row["text"].casefold()) != (rule == "require"):
                    failures.append(f"{rule} {term}")
        results[key] = failures
    return dict(total=len(results), passed=sum(not v for v in results.values()), findings=results)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("observations", type=Path)
    args = parser.parse_args()
    try:
        report = score(*(json.loads(p.read_text(encoding="utf-8"))
                         for p in (args.cases, args.observations)))
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    raise SystemExit(int(report["passed"] != report["total"]))
