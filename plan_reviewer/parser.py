"""Turn the output of `terraform show -json plan.tfplan` into simple Change objects."""
import json
from dataclasses import dataclass, field


@dataclass
class Change:
    address: str
    type: str
    actions: list
    before: dict = field(default_factory=dict)
    after: dict = field(default_factory=dict)

    @property
    def label(self) -> str:
        """One word for what Terraform will do: create, update, delete, replace, read or no-op."""
        if set(self.actions) == {"delete", "create"}:
            return "replace"
        if len(self.actions) == 1:
            return self.actions[0]
        return "+".join(self.actions)


def load_plan(path: str) -> dict:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def get_changes(plan: dict) -> list:
    """All resource changes in the plan, including no-ops, in plan order."""
    changes = []
    for rc in plan.get("resource_changes", []):
        change = rc.get("change", {})
        changes.append(
            Change(
                address=rc["address"],
                type=rc["type"],
                actions=change.get("actions", []),
                before=change.get("before") or {},
                after=change.get("after") or {},
            )
        )
    return changes


def summarise(changes: list) -> dict:
    """Count changes by label, ignoring resources that will not change."""
    counts = {}
    for c in changes:
        if c.label in ("no-op", "read"):
            continue
        counts[c.label] = counts.get(c.label, 0) + 1
    return counts
