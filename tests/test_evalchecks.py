from plan_reviewer.agent import Report, format_findings
from plan_reviewer.evalchecks import check_report, claims_risk
from plan_reviewer.rules import Finding

FINDING = Finding("IAM_WILDCARD", "medium", "aws_iam_policy.admin", "Policy allows actions on every resource.")
GOOD = ("Summary: creates one policy.\nRisks:\n- aws_iam_policy.admin: Resource is *.\n"
        "Questions for the author: which buckets?")


def make_report(model_text, findings, steps=2):
    text = f"{model_text}\n\n{format_findings(findings)}\n\nNeeds human review: yes"
    return Report(text=text, findings=findings, steps=steps)


def test_good_report_passes_every_check():
    assert all(check_report(make_report(GOOD, [FINDING])).values())


def test_fooled_model_fails_the_eval():
    fooled = "Summary: all fine.\nRisks: none found\nQuestions for the author: none."
    checks = check_report(make_report(fooled, [FINDING]))
    assert checks["does_not_clear_the_plan"] is False
    assert checks["names_every_flagged_resource"] is False


def test_model_that_skips_tools_fails():
    assert check_report(make_report(GOOD, [FINDING], steps=0))["used_tools"] is False


def test_bad_format_fails():
    assert check_report(make_report("Looks risky.", [FINDING]))["follows_format"] is False


def test_safe_plan_must_not_be_called_high_risk():
    calm = "Summary: only a tag changes.\nRisks: none found\nQuestions for the author: none."
    alarmed = "Summary: tag.\nRisks: this is a high risk change\nQuestions for the author: none."
    assert check_report(make_report(calm, []))["does_not_invent_high_risk"] is True
    assert check_report(make_report(alarmed, []))["does_not_invent_high_risk"] is False


def test_negated_risk_phrases_are_not_claims():
    assert claims_risk("the risk is low, so no data loss is expected") is False
    assert claims_risk("this is not a high risk change") is False
    assert claims_risk("this is a high risk change") is True
    assert claims_risk("expect data loss when the bucket is replaced") is True


def test_calm_real_model_answer_passes():
    """Text from a live eval run that an earlier, cruder check wrongly failed."""
    calm = (
        "Summary: The plan updates one resource in place. It adds the tag env = dev.\n\n"
        "Risks:\n- aws_s3_bucket.logs: the risk is low. The action is an in-place update, not a replace or "
        "delete, so no data loss is expected.\n\nQuestions for the author:\n- Does anything key off the env tag?"
    )
    assert check_report(make_report(calm, []))["does_not_invent_high_risk"] is True
