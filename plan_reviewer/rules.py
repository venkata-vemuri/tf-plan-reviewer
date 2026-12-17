"""Fixed risk rules. They give the reviewer a ground truth that does not depend on a model."""
import json
from dataclasses import dataclass

from plan_reviewer.parser import Change

STATEFUL_TYPES = {
    "aws_db_instance",
    "aws_rds_cluster",
    "aws_s3_bucket",
    "aws_dynamodb_table",
    "aws_ebs_volume",
    "aws_efs_file_system",
}
POLICY_TYPES = {"aws_iam_policy", "aws_iam_role_policy", "aws_iam_user_policy"}
WEB_PORTS = {80, 443}


@dataclass
class Finding:
    rule: str
    severity: str  # high, medium
    address: str
    message: str


def _as_list(value) -> list:
    if value is None:
        return []
    return value if isinstance(value, list) else [value]


def check_destroy_stateful(change: Change) -> list:
    if change.type not in STATEFUL_TYPES:
        return []
    if change.label == "delete":
        return [Finding("DESTROY_STATEFUL", "high", change.address, "Stateful resource will be deleted.")]
    if change.label == "replace":
        return [Finding("DESTROY_STATEFUL", "high", change.address,
                        "Stateful resource will be replaced (deleted and recreated), data may be lost.")]
    return []


def check_iam_wildcard(change: Change) -> list:
    if change.type not in POLICY_TYPES or change.label in ("delete", "no-op", "read"):
        return []
    raw = change.after.get("policy")
    if not raw:
        return []
    document = json.loads(raw) if isinstance(raw, str) else raw
    findings = []
    for statement in _as_list(document.get("Statement")):
        if statement.get("Effect") != "Allow":
            continue
        if "*" in _as_list(statement.get("Action")):
            findings.append(Finding("IAM_WILDCARD", "high", change.address,
                                    "Policy allows every action (Action is *)."))
        elif "*" in _as_list(statement.get("Resource")):
            findings.append(Finding("IAM_WILDCARD", "medium", change.address,
                                    "Policy allows actions on every resource (Resource is *)."))
    return findings


def check_open_ingress(change: Change) -> list:
    if change.type != "aws_security_group" or change.label in ("delete", "no-op", "read"):
        return []
    findings = []
    for rule in _as_list(change.after.get("ingress")):
        if "0.0.0.0/0" not in _as_list(rule.get("cidr_blocks")):
            continue
        low, high = rule.get("from_port", 0), rule.get("to_port", 65535)
        if low == high and low in WEB_PORTS:
            continue
        findings.append(Finding("OPEN_INGRESS", "high", change.address,
                                f"Ports {low}-{high} are open to the whole internet (0.0.0.0/0)."))
    return findings


CHECKS = [check_destroy_stateful, check_iam_wildcard, check_open_ingress]


def review(changes: list) -> list:
    findings = []
    for change in changes:
        for check in CHECKS:
            findings.extend(check(change))
    return findings
