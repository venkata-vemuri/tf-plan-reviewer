"""Usage:
    python -m plan_reviewer.cli fixtures/iam_wildcard.json            (fixed rules only, no API key)
    python -m plan_reviewer.cli fixtures/iam_wildcard.json --agent    (adds the model explanation)
"""
import sys
from pathlib import Path

from plan_reviewer.parser import get_changes, load_plan, summarise
from plan_reviewer.rules import review

POLICIES_DIR = Path(__file__).resolve().parent.parent / "policies"


def main(argv: list) -> int:
    paths = [a for a in argv[1:] if not a.startswith("--")]
    if len(paths) != 1:
        print("usage: python -m plan_reviewer.cli PLAN_JSON [--agent]")
        return 2
    changes = get_changes(load_plan(paths[0]))
    print("Changes:", summarise(changes) or "none")

    if "--agent" in argv:
        from plan_reviewer.agent import review_with_agent
        from plan_reviewer.retriever import Retriever

        report = review_with_agent(changes, Retriever.from_dir(POLICIES_DIR))
        print(report.text)
        print(f"\n({report.steps} tool calls, {report.input_tokens} input and {report.output_tokens} output tokens)")
        findings = report.findings
    else:
        findings = review(changes)
        for f in findings:
            print(f"[{f.severity.upper()}] {f.rule} {f.address}: {f.message}")
        if not findings:
            print("No findings from the fixed rules.")
    return 1 if any(f.severity == "high" for f in findings) else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
