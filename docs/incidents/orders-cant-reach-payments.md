# Incident: orders couldn't reach payments on AWS

What happened: every order failed with "payments service unreachable"; the "Orders are failing" alert fired.
Cause: the payments server's security group was changed to allow port 8001 only from 10.0.2.0/24, a range no server is in. Traffic from the shop server was silently dropped.
How we found it: orders' logs in Loki showed "timed out", not 401 or connection refused, so we checked the network; the security group's rules showed the wrong source.
Fix: the rule allows the shop security group again, in Terraform, with a comment explaining why.
Prevention: firewall changes go through a pull request, with terraform plan in the review; rules name security groups, not address ranges, between our own servers.
