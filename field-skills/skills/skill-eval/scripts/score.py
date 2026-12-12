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
        if cases and "criterion" in row and (not isinstance(row["criterion"], str)
                                                or not row["criterion"].strip()):
            raise ValueError(f"Invalid criterion for {key}")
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


def review_id(case, text):
    content = (opaque_id(case) + "\n" + text).encode("utf-8")
    return "review-" + hashlib.sha256(content).hexdigest()[:24]


def review_sheet(cases, runs):
    """One row per distinct answer to a frozen case, without trace or run labels."""
    expected = index(cases, cases=True)
    if not all(case.get("criterion") for case in cases):
        raise ValueError("Every case needs a criterion for human review")
    sheet = {}
    for rows in runs:
        for key, row in observations(expected, rows).items():
            case = expected[key]
            token = review_id(case, row["text"])
            sheet[token] = dict(id=token, prompt=case["prompt"], text=row["text"],
                                criterion=case["criterion"], decision=None, reason="")
    return [sheet[token] for token in sorted(sheet)]


def review_decisions(sheet, reviews):
    if not isinstance(reviews, list):
        raise ValueError("Expected a review array")
    allowed = {row["id"]: row for row in sheet}
    decisions = {}
    for row in reviews:
        if not isinstance(row, dict) or not isinstance(row.get("id"), str):
            raise ValueError("Invalid review row")
        token = row["id"]
        if token not in allowed or token in decisions:
            raise ValueError(f"Unknown, stale or duplicate review {token}")
        original = allowed[token]
        if set(row) != set(original) or any(row[k] != original[k]
                                            for k in ("prompt", "text", "criterion")):
            raise ValueError(f"Edited review evidence for {token}")
        decision, reason = row["decision"], row["reason"]
        if decision not in ("pass", "fail", None) or not isinstance(reason, str):
            raise ValueError(f"Expected pass, fail or null and a text reason for {token}")
        if decision is not None and not reason.strip():
            raise ValueError(f"Missing review reason for {token}")
        decisions[token] = decision
    return decisions


INCOMPLETE = {"missing response", "activation unknown", "skill unknown", "review pending"}


def repeated(reports):
    """Incomplete traces or reviews do not demonstrate a behavior change."""
    groups = {k: [] for k in ("always_passed", "always_failed", "mixed", "incomplete")}
    for key in reports[0]["findings"]:
        failures = [r["findings"][key] for r in reports]
        if any(INCOMPLETE.intersection(f) for f in failures):
            bucket = "incomplete"
        elif all(failures):
            bucket = "always_failed"
        elif any(failures):
            bucket = "mixed"
        else:
            bucket = "always_passed"
        groups[bucket].append(key)
    return dict(runs=len(reports), **groups)


def score(cases, rows, decisions=None):
    expected = index(cases, cases=True)
    actual = observations(expected, rows)
    results, routing, reviews = {}, Counter(), Counter()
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
        if decisions is not None:
            decision = decisions.get(review_id(case, row["text"]))
            reviews[decision or "pending"] += 1
            if decision != "pass":
                failures.append("review failed" if decision == "fail" else "review pending")
        results[key] = failures
    return dict(total=len(results), passed=sum(not v for v in results.values()),
                routing=dict(routing),
                reviews=dict(reviews) if decisions is not None else None,
                findings=results)


def compare(previous, current):
    old, new = previous["findings"], current["findings"]
    incomplete = [k for k in new if INCOMPLETE.intersection(old[k] + new[k])]
    excluded = set(incomplete)
    paired = [k for k in new if k not in excluded]
    return dict(previous_passed=previous["passed"], incomplete=incomplete,
                regressed=[k for k in paired if new[k] and not old[k]],
                improved=[k for k in paired if not new[k] and old[k]],
                still_failing=[k for k in paired if new[k] and old[k]])


def unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError(f"Duplicate JSON field {key}")
        result[key] = value
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"), object_pairs_hook=unique_object)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cases", type=Path)
    parser.add_argument("observations", type=Path, nargs="?")
    runs = parser.add_mutually_exclusive_group()
    runs.add_argument("--baseline", type=Path, help="earlier observations for the same cases")
    runs.add_argument("--repeat", action="append", type=Path, help="another run of the same revision")
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--prompts-only", action="store_true", help="export id and prompt only")
    mode.add_argument("--review-sheet", action="store_true", help="export answers for criterion review")
    mode.add_argument("--reviews", type=Path, help="enforce decisions in a completed review sheet")
    args = parser.parse_args()
    try:
        cases = read(args.cases)
        if args.prompts_only:
            if args.observations or args.baseline or args.repeat:
                parser.error("prompt export does not take observations")
            print(json.dumps(prompts(cases), indent=2, ensure_ascii=False))
            return 0
        if not args.observations:
            parser.error("supply observations or use --prompts-only")
        paths = [args.observations] + (args.repeat or [])
        if args.repeat and len({p.resolve() for p in paths}) != len(paths):
            parser.error("repeat runs need distinct observation files")
        if args.baseline:
            paths.append(args.baseline)
        inputs = [read(path) for path in paths]
        decisions = None
        if args.review_sheet or args.reviews:
            sheet = review_sheet(cases, inputs)
            if args.review_sheet:
                print(json.dumps(sheet, indent=2, ensure_ascii=False))
                return 0
            decisions = review_decisions(sheet, read(args.reviews))
        reports = [score(cases, rows, decisions) for rows in inputs]
        report = reports[0]
        if args.baseline:
            report["comparison"] = compare(reports[1], report)
        elif args.repeat:
            report = dict(stability=repeated(reports), reports=reports)
    except (OSError, ValueError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2))
    evaluated = reports[:1] if args.baseline else reports
    return int(any(r["passed"] != r["total"] for r in evaluated))


if __name__ == "__main__":
    raise SystemExit(main())
