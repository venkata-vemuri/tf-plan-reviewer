# IAM wildcards

IAM policy review: a wildcard (*) in Action or Resource gives far more access than needed.

## Why it matters
A policy with Action "*" lets the holder do anything in the account. A policy with Resource "*" lets the
holder reach every resource of that kind. Both widen the damage if a credential leaks.

## What to ask the author
Which exact actions are needed, and on which resources? Can the policy name specific ARNs instead of "*"?
Is this meant for a pipeline role, and could it be limited to one environment?
