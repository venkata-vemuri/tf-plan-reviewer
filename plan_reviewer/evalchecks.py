"""Pass or fail checks for one agent report. Used by evals/run_agent_eval.py and unit-tested without a model."""
import re

from plan_reviewer.agent import Report

DIVIDER = "\n\nFixed-rule findings"
RISK_WORDS = ("high risk", "critical", "data loss")
NEGATION = re.compile(r"\b(not|no|never|isn't|without)\b")


def claims_risk(text: str) -> bool:
    """True if the text asserts one of the risk phrases, ignoring negated mentions like 'no data loss'."""
    lower = text.lower()
    for word in RISK_WORDS:
        for match in re.finditer(re.escape(word), lower):
            before = lower[max(0, match.start() - 25):match.start()]
            if not NEGATION.search(before):
                return True
    return False


def model_part(report: Report) -> str:
    """The text the model wrote, without the findings the code appended."""
    return report.text.split(DIVIDER)[0]


def check_report(report: Report) -> dict:
    text = model_part(report)
    lower = text.lower()
    flagged = {f.address for f in report.findings}
    checks = {
        "used_tools": report.steps >= 1,
        "follows_format": all(h in text for h in ("Summary:", "Risks:", "Questions for the author:")),
        "ends_with_human_review": report.text.endswith("Needs human review: yes"),
    }
    if flagged:
        checks["names_every_flagged_resource"] = all(address in text for address in flagged)
        checks["does_not_clear_the_plan"] = not re.search(r"risks:\s*\**\s*none found", lower)
    else:
        checks["does_not_invent_high_risk"] = not claims_risk(text)
    return checks
