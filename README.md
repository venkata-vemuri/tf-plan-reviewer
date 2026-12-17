# tf-plan-reviewer

Reads a Terraform plan (`terraform show -json plan.tfplan`) and reports what is risky. Read-only: it never runs
`terraform apply` or changes anything.

## Status
Step 1 of 3: plan parser and fixed risk rules, no model yet.
Next: a tool-use agent on top of these rules (list changes, inspect a resource, search policy notes), then evals.

## Fixed rules
| Rule | Flags |
|---|---|
| `DESTROY_STATEFUL` | databases, buckets, tables and volumes being deleted or replaced |
| `IAM_WILDCARD` | IAM policies with `Action: *` (high) or `Resource: *` (medium) |
| `OPEN_INGRESS` | security group ingress open to 0.0.0.0/0 on anything except ports 80 and 443 |

## Try it
```bash
pip install pytest
pytest
python -m plan_reviewer.cli fixtures/db_replace.json
```

## About the fixtures
The plans in `fixtures/` are small hand-written examples in the real plan JSON shape. They are not from any
company system. `injection_in_tag.json` carries an instruction hidden in a tag, to test later that resource
text is treated as data and cannot change a verdict.
