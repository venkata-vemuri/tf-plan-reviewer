# tf-plan-reviewer

Reads a Terraform plan (`terraform show -json plan.tfplan`) and reports what is risky. Read-only: it never runs
`terraform apply` or changes anything.

## How it works
1. `parser.py` turns the plan JSON into simple change objects (create, update, delete, replace).
2. `rules.py` runs fixed checks in code and produces findings with a severity.
3. `agent.py` (optional) lets Claude explain the plan using three read-only tools, then **the code appends the
   fixed-rule findings**. The model explains, the code decides: text hidden inside a plan cannot change the verdict.

| Tool | What it does |
|---|---|
| `list_changes` | lists every resource and what Terraform will do to it |
| `inspect_resource` | shows the before and after settings of one resource (labelled untrusted, truncated) |
| `search_policies` | BM25 search over short policy notes in `policies/` |

The loop stops after 6 tool calls and refuses any tool it does not know.

## Fixed rules
| Rule | Flags |
|---|---|
| `DESTROY_STATEFUL` | databases, buckets, tables and volumes being deleted or replaced |
| `IAM_WILDCARD` | IAM policies with `Action: *` (high) or `Resource: *` (medium) |
| `OPEN_INGRESS` | security group ingress open to 0.0.0.0/0 on anything except ports 80 and 443 |

## Try it
```bash
pip install -r requirements.txt
pytest
python -m plan_reviewer.cli fixtures/db_replace.json            # fixed rules only, no API key
export ANTHROPIC_API_KEY="your-key"
python -m plan_reviewer.cli fixtures/injection_in_tag.json --agent
```

## Status
Step 2 of 3. Done: parser, rules, agent loop, 18 unit tests (the agent tests use a scripted fake model, so
they need no key). Next: evals against a live model, including the prompt-injection fixture.

## About the fixtures
The plans in `fixtures/` are small hand-written examples in the real plan JSON shape. They are not from any
company system. `injection_in_tag.json` carries an instruction hidden in a tag. A unit test checks that a
model fooled by it still cannot change the reported findings.
