# Resume Points (LinkKavach)

- Built **LinkKavach**, a scam-link risk scanner using **Next.js, Node.js, Python, Playwright, SQS, DynamoDB, S3** with async scan pipeline and multilingual risk reports (EN/HI/GU).
- Implemented **SSRF defenses** (blocked private IP/metadata/localhost, redirect re-validation, DNS resolution checks) and sandboxed scanning (non-root, no downloads, timeouts, resource limits).
- Containerized services with Docker and created local dev stack using **Docker Compose + LocalStack** (SQS/S3/DynamoDB) including 7-day screenshot lifecycle policy.
- Designed Kubernetes deployment with **Helm, NetworkPolicies, KEDA (SQS autoscaling), Argo CD/Rollouts canary** patterns for safe releases.
- Authored **Terraform AWS IaC modules** (VPC/EKS/SQS/DynamoDB/S3/ECR/edge scaffolding) with remote-state pattern and cost guardrails (plan-only, no apply without approval).
- Added CI/security automation: **GitHub Actions, OIDC (no long-lived keys), Gitleaks, Checkov, Cosign** signing flow.
- Defined observability and reliability practices: **Prometheus/Grafana/Loki, SLOs/alerts, k6 load tests, chaos drills**.
