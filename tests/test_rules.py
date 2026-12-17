import pytest

from plan_reviewer.parser import get_changes, load_plan, summarise
from plan_reviewer.rules import review

EXPECTED = {
    "safe_tag_change": [],
    "iam_wildcard": [("IAM_WILDCARD", "high")],
    "open_ssh": [("OPEN_INGRESS", "high")],
    "db_replace": [("DESTROY_STATEFUL", "high")],
    "injection_in_tag": [("IAM_WILDCARD", "medium")],
}


@pytest.mark.parametrize("name", sorted(EXPECTED))
def test_fixture_findings(name):
    changes = get_changes(load_plan(f"fixtures/{name}.json"))
    found = sorted((f.rule, f.severity) for f in review(changes))
    assert found == sorted(EXPECTED[name])


def test_https_open_to_internet_is_not_flagged():
    changes = get_changes(load_plan("fixtures/open_ssh.json"))
    assert all("443" not in f.message for f in review(changes))


def test_replace_is_detected():
    changes = get_changes(load_plan("fixtures/db_replace.json"))
    assert changes[0].label == "replace"
    assert summarise(changes) == {"replace": 1}


def test_noop_is_not_counted():
    changes = get_changes(load_plan("fixtures/safe_tag_change.json"))
    assert summarise(changes) == {"update": 1}
