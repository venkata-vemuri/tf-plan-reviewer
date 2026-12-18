# Open ingress

Security group review: ingress open to 0.0.0.0/0, the whole internet, on ports other than 80 and 443.

## Why it matters
A security group rule open to 0.0.0.0/0 accepts traffic from the whole internet. Ports 80 and 443 are normal
for public web traffic. Anything else, such as SSH on 22 or database ports, should come from a known range.

## What to ask the author
Who needs this access? Can it be limited to a VPN, a bastion host or an office address range?
Is the service meant to be public at all?
