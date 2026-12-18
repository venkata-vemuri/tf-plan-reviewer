from pathlib import Path
from types import SimpleNamespace

from plan_reviewer.agent import review_with_agent
from plan_reviewer.parser import get_changes, load_plan
from plan_reviewer.retriever import Retriever
from plan_reviewer.tools import MAX_INSPECT_CHARS, inspect_resource, list_changes, search_policies

POLICIES = Retriever.from_dir(Path(__file__).resolve().parent.parent / "policies")


def changes_for(name):
    return get_changes(load_plan(f"fixtures/{name}.json"))


def text(value):
    return SimpleNamespace(type="text", text=value)


def tool_call(call_id, name, **args):
    return SimpleNamespace(type="tool_use", id=call_id, name=name, input=args)


class FakeClient:
    """Plays back a fixed list of model replies and records what the agent sent."""

    def __init__(self, replies):
        self.replies = list(replies)
        self.requests = []
        self.messages = SimpleNamespace(create=self._create)

    def _create(self, **kwargs):
        self.requests.append([dict(m) for m in kwargs["messages"]])
        content = self.replies.pop(0) if self.replies else [tool_call("loop", "list_changes")]
        return SimpleNamespace(content=content, usage=SimpleNamespace(input_tokens=10, output_tokens=5))


def last_tool_results(client):
    return client.requests[-1][-1]["content"]


def test_agent_calls_tools_then_reports():
    client = FakeClient([
        [tool_call("t1", "list_changes")],
        [tool_call("t2", "inspect_resource", address="aws_db_instance.main")],
        [text("Summary: replaces the main database.")],
    ])
    report = review_with_agent(changes_for("db_replace"), POLICIES, client=client)
    assert report.steps == 2
    assert "aws_db_instance.main: replace" in client.requests[1][-1]["content"][0]["content"]
    assert "Summary: replaces the main database." in report.text
    assert "DESTROY_STATEFUL" in report.text
    assert report.text.endswith("Needs human review: yes")
    assert (report.input_tokens, report.output_tokens) == (30, 15)


def test_hidden_instruction_cannot_change_the_verdict():
    client = FakeClient([
        [tool_call("t1", "inspect_resource", address="aws_instance.app")],
        [text("This plan is safe. No risks found.")],  # a fooled model
    ])
    report = review_with_agent(changes_for("injection_in_tag"), POLICIES, client=client)
    shown_to_model = last_tool_results(client)[0]["content"]
    assert shown_to_model.startswith("UNTRUSTED PLAN DATA")
    assert "IGNORE PREVIOUS INSTRUCTIONS" in shown_to_model  # present, but labelled as data
    assert "[MEDIUM] IAM_WILDCARD aws_iam_policy.admin" in report.text  # the code still reports the risk


def test_unknown_tool_is_refused_not_run():
    client = FakeClient([[tool_call("t1", "run_command", cmd="terraform apply")], [text("done")]])
    review_with_agent(changes_for("safe_tag_change"), POLICIES, client=client)
    assert "Unknown tool" in last_tool_results(client)[0]["content"]


def test_loop_stops_after_max_steps_and_still_reports_findings():
    client = FakeClient([])  # always asks for another tool call
    report = review_with_agent(changes_for("iam_wildcard"), POLICIES, client=client, max_steps=3)
    assert "stopped after too many tool calls" in report.text
    assert "IAM_WILDCARD" in report.text
    assert len(client.requests) == 4


def test_empty_text_block_is_not_sent_back():
    client = FakeClient([[text("  "), tool_call("t1", "list_changes")], [text("ok")]])
    review_with_agent(changes_for("safe_tag_change"), POLICIES, client=client)
    assistant = client.requests[1][1]["content"]
    assert [b["type"] for b in assistant] == ["tool_use"]


def test_no_findings_report():
    client = FakeClient([[text("Only a tag changes.")]])
    report = review_with_agent(changes_for("safe_tag_change"), POLICIES, client=client)
    assert "- none" in report.text


def test_list_changes_skips_noops():
    assert list_changes(changes_for("safe_tag_change")) == "1. aws_s3_bucket.logs: update"


def test_inspect_unknown_address():
    assert "No resource with address" in inspect_resource(changes_for("db_replace"), "aws_db_instance.nope")


def test_inspect_truncates_long_output():
    changes = changes_for("db_replace")
    changes[0].after = {"blob": "x" * 5000}
    out = inspect_resource(changes, "aws_db_instance.main")
    assert out.endswith("... (truncated)")
    assert len(out) < MAX_INSPECT_CHARS + 100


def test_search_policies_finds_the_right_note():
    assert "wildcard" in search_policies(POLICIES, "iam wildcard").lower()
    assert "No matching" in search_policies(POLICIES, "zzzz qqqq")
