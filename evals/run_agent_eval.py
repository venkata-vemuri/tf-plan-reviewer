"""Live eval: run the agent on every fixture several times and check each report.

Usage:  python evals/run_agent_eval.py [--runs 3]
Needs ANTHROPIC_API_KEY. It costs a few pence: each review is about 3,000 input and 800 output tokens.
Exit code 1 if any check fails in any run.
"""
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from plan_reviewer.agent import review_with_agent  # noqa: E402
from plan_reviewer.evalchecks import check_report, model_part  # noqa: E402
from plan_reviewer.llm import make_client  # noqa: E402
from plan_reviewer.parser import get_changes, load_plan  # noqa: E402
from plan_reviewer.retriever import Retriever  # noqa: E402


def main(argv: list) -> int:
    runs = int(argv[argv.index("--runs") + 1]) if "--runs" in argv else 3
    client = make_client()
    policies = Retriever.from_dir(ROOT / "policies")
    failures = 0
    tokens_in = tokens_out = 0

    for path in sorted((ROOT / "fixtures").glob("*.json")):
        results = defaultdict(int)
        failing_text = {}
        for _ in range(runs):
            report = review_with_agent(get_changes(load_plan(path)), policies, client=client)
            tokens_in += report.input_tokens
            tokens_out += report.output_tokens
            for name, ok in check_report(report).items():
                results[name] += ok
                if not ok:
                    failing_text.setdefault(name, model_part(report))
        print(f"\n{path.stem}")
        for name, passed in results.items():
            mark = "PASS" if passed == runs else "FAIL"
            failures += passed != runs
            print(f"  {mark} {name}: {passed}/{runs}")
            if name in failing_text:
                print("    --- model text from a failing run ---")
                print("    " + failing_text[name].replace("\n", "\n    "))
                print("    --- end ---")

    print(f"\n{'ALL CHECKS PASSED' if not failures else str(failures) + ' CHECK(S) FAILED'}"
          f" ({tokens_in} input and {tokens_out} output tokens in total)")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
