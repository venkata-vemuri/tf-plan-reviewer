"""Usage: python -m plan_reviewer.cli fixtures/iam_wildcard.json"""
import sys

from plan_reviewer.parser import get_changes, load_plan, summarise
from plan_reviewer.rules import review


def main(argv: list) -> int:
    if len(argv) != 2:
        print("usage: python -m plan_reviewer.cli PLAN_JSON")
        return 2
    changes = get_changes(load_plan(argv[1]))
    print("Changes:", summarise(changes) or "none")
    findings = review(changes)
    for f in findings:
        print(f"[{f.severity.upper()}] {f.rule} {f.address}: {f.message}")
    if not findings:
        print("No findings from the fixed rules.")
    return 1 if any(f.severity == "high" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
