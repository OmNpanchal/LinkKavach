# Cost Guardrails (LinkKavach)

## Rule (mandatory)
No `terraform apply`, no `terraform destroy`, and no paid AWS resource creation without:
1. showing estimated monthly cost/impact
2. getting explicit user confirmation: **"yes"**

## What is safe now
- Local development with Docker Compose / kind / LocalStack: local machine cost only.
- `terraform fmt`, `terraform validate`, `terraform plan`: safe (no resource creation).

## Estimated monthly cost (small MVP)

> Rough estimate. Actual cost depends on region, traffic, logs, NAT data, and instance hours.

| Item | Estimate/month | Notes |
|---|---:|---|
| EKS control plane | $73 | fixed |
| EC2 nodes (app+scanner) | $75-$135 | 2-3 small nodes; scanner spot reduces |
| NAT Gateway | $32 + data processing | can dominate small setups |
| ALB | $16 + LCU | base + traffic |
| CloudWatch | $5-$20 | logs/metrics/retention |
| ECR/SQS/DynamoDB/S3 | $2-$15 | low at MVP |
| CloudFront/WAF/Route53 | $6-$20+ | request/rule dependent |
| **Total** | **~$210-$320/month** | MVP baseline |

## Cost controls
- AWS Budgets with alerts (50/80/100%).
- Use small instances and 1 NAT for dev.
- Use Spot for scanner node group.
- Short CloudWatch log retention in dev.
- S3 lifecycle deletes screenshots after 7 days.
- KEDA scales workers to zero when idle.
- Tag all resources (`project=linkkavach`, `env=dev`).

## Approval checklist before any paid AWS action
- [ ] Cost estimate shown
- [ ] User said clear "yes"
- [ ] Budget/alerts configured
- [ ] Region and instance sizes confirmed
- [ ] Cleanup plan documented
