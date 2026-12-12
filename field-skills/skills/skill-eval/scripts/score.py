"""Export blind prompts and compare recorded responses against frozen cases."""
import argparse
from collections import Counter
import hashlib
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
        if "skill" in row:
            if not isinstance(row["skill"], str) or not row["skill"].strip():
                raise ValueError(f"Expected a skill name for {key}")
            if row.get("active") is not True:
                raise ValueError(f"A skill name requires active=true for {key}")
        field = "prompt" if cases else "text"
        if not isinstance(row.get(field), str) or (cases and not row[field].strip()):
            raise ValueError(f"Expected {field} for {key}")
        for rule in ("require", "forbid"):
            terms = row.get(rule, [])
            if not isinstance(terms, list) or any(not isinstance(t, str) or not t.strip() for t in terms):
                raise ValueError(f"Invalid {rule} for {key}")
        result[key] = row
    return result


def opaque_id(case):
    # Bind a response to this exact case including the frozen expectations.
    content = json.dumps(case, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return "case-" + hashlib.sha256(content).hexdigest()[:24]


def prompts(cases):
    return [{"id": opaque_id(case), "prompt": case["prompt"]}
            for case in index(cases, cases=True).values()]


def observations(expected, rows):
    """Accept legacy ids or blind ids, rejecting collisions and mixed duplicates."""
    aliases = {opaque_id(case): key for key, case in expected.items()}
    if len(aliases) != len(expected) or aliases.keys() & expected.keys():
        raise ValueError("Ambiguous case ids")
    actual = {}
    for key, row in index(rows).items():
        canonical = aliases.get(key, key)
        if canonical not in expected:
            raise ValueError(f"Unknown or obsolete case {key}")
        if canonical in actual:
            raise ValueError(f"Duplicate response for {canonical}")
        actual[canonical] = row
    return actual


def route(case, row):
    if "active" not in row:
        return "activation unknown"
    if case["active"] != row["active"]:
        return "missed trigger" if case["active"] else "false activation"
    if "skill" in case:
        if "skill" not in row:
            return "skill unknown"
        if row["skill"] != case["skill"]:
            return "wrong skill"
    return "correct"


def score(cases, rows):
    expected = index(cases, cases=True)
    actual = observations(expected, rows)
    results, routing = {}, Counter()
    for key, case in expected.items():
        row = actual.get(key)
        if row is None:
            results[key] = ["missing response"]
            routing["missing response"] += 1
            continue
        failures = []
        outcome = route(case, row)
        routing[outcome] += 1
        if outcome == "wrong skill":
            failures.append(f"wrong skill: expected {case['skill']}, got {row['skill']}")
        elif outcome != "correct":
            failures.append(outcome)
        text = row["text"].casefold()
        if not text.strip():
            failures.append("empty response")
        for rule in ("require", "forbid"):
            for term in case.get(rule, []):
                if (term.casefold() in text) != (rule == "require"):
                    failures.append(f"{rule} {term}")
        results[key] = failures
    return dict(total=len(results), passed=sum(not v for v in results.values()),
                routing=dict(routing),
                findings=results)


def compare(previous, current):
    old, new = previous["findings"], current["findings"]
    return dict(previous_passed=previous["passed"],
                regressed=[k for k in new if new[k] and not old[k]],
                improved=[k for k in new if not new[k] and old[k]],
                still_failing=[k for k in new if new[k] and old[k]])


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("observations", type=Path, nargs="?")
    parser.add_argument("--baseline", type=Path, help="earlier observations for the same cases")
    parser.add_argument("--prompts-only", action="store_true", help="export id and prompt only")
    args = parser.parse_args()
    try:
        cases = read(args.cases)
        if args.prompts_only:
            if args.observations or args.baseline:
                parser.error("prompt export does not take observations")
            print(json.dumps(prompts(cases), indent=2, ensure_ascii=False))
            return 0
        if not args.observations:
            parser.error("supply observations or use --prompts-only")
        report = score(cases, read(args.observations))
        if args.baseline:
            report["comparison"] = compare(score(cases, read(args.baseline)), report)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    return int(report["passed"] != report["total"])


if __name__ == "__main__":
    raise SystemExit(main())
