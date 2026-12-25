# LinkKavach

LinkKavach ek public scam-link checker chhe. User suspicious URL paste kare, system isolated scanner ma URL open kare, ane risk report (English/Hindi/Gujarati) + screenshot ape.  
**Important:** koi pan link ne `100% safe` nathi kevatu.

## What is included (full project scaffold)

- **Phase 1 (local, Docker Compose):** Next.js web + Node.js API + Python Playwright worker + LocalStack (SQS/S3/DynamoDB) + tests.
- **Kavach Jaal (કવચ જાળ):** Synthetic-decoy credential/OTP exfiltration trace — fills only fake values into credential fields, records where a form would send them, aborts every outbound submit, and shows the destination in EN/HI/GU.
- **Kavach Nishaan (કવચ નિશાન):** Animated proof pins on the screenshot marking the exact password/OTP field, external form, or pressure text; click any reason or legend chip to spotlight its location.
- **Phase 2 (local K8s):** kind config + Helm chart + NetworkPolicies + KEDA ScaledObject.
- **Phase 3 (AWS IaC):** Terraform modules (VPC/EKS/ECR/SQS/DynamoDB/S3/edge/IAM) + remote state example. **Plan only; no apply. Cost estimate included.**
- **Phase 4 (CI/CD):** GitHub Actions (CI, Gitleaks/Checkov hooks, OIDC deploy template) + Argo CD app + canary rollout template.
- **Phase 5 (Security/Observability):** security controls doc, Prometheus/Grafana/Loki manifests, alert rules, SLOs.
- **Phase 6 (Testing/Docs):** k6 load test, chaos test scripts, demo script, resume points, interview Q&A.

## Architecture

See `docs/architecture.md`.

Flow:
`Next.js -> Node.js API -> SQS -> Python+Playwright worker -> DynamoDB + private S3 screenshots (7-day lifecycle)`

## Security guardrails (built in)

- URL validation blocks non-http(s), credentials, localhost/private IPs/link-local/metadata IP (`169.254.169.254`).
- Worker re-validates URL and checks redirects manually (SSRF-safe redirect handling) + DNS/host validation.
- Scanner runs as **non-root** container user.
- No downloads (`ALLOW_DOWNLOADS=false`).
- Timeouts/limits configured (scan timeout, nav timeout, max redirects, rate limit).
- Kavach Jaal uses synthetic decoy values only (`@invalid.test`, `000000`), records & aborts every outbound submit, re-checks SSRF on every destination, and never stores query strings/decoy tokens in evidence.
- Screenshot bucket is private; lifecycle deletes screenshots after 7 days.
- Report always includes disclaimer; never says “100% safe”.

## Prerequisites

### Local (minimum for Phase 1)
- Docker Desktop (with Docker Compose)
- Node.js 20+ (for local tests; optional if only Docker)
- Python 3.10+ (for local tests; optional if only Docker)

### Optional (later phases)
- kind, kubectl, helm
- terraform
- k6

> Note: On this machine Docker/kind/terraform may not be installed. Use the commands below on a machine with Docker.

## Phase 1 — Run locally with Docker Compose (recommended)

### 1) Create local env files (optional)
Examples are already provided (`.env.example`). Docker Compose sets needed env vars, so this is optional.

### 2) Start everything
```bash
docker compose up --build
```

This starts:
- LocalStack (SQS, S3, DynamoDB) on `localhost:4566`
- API on `localhost:3001`
- Worker (background scanner)
- Web on `localhost:3000`

One-shot `localstack-init` container auto-creates (Windows-safe, no chmod needed):
- SQS queue: `linkkavach-scan-queue`
- DynamoDB table: `linkkavach-scans-local`
- S3 bucket: `linkkavach-screenshots-local` (7-day lifecycle rule for `screenshots/`)

### 3) Open the app
- Web UI: http://localhost:3000
- API health: http://localhost:3001/healthz

### 4) Test a scan (UI)
1. Open http://localhost:3000
2. Paste a URL (example: `https://example.com`)
3. Click **Scan Link**
4. Wait for worker result (status changes to completed)
5. See verdict/reasons/screenshot. Disclaimer will always show (no 100% safe).

### 5) Test via API (curl)
```bash
curl -X POST http://localhost:3001/api/scans \
  -H "Content-Type: application/json" \
  -d '{"url":"https://example.com"}'
```

Copy `scanId` from response, then:
```bash
curl http://localhost:3001/api/scans/<scanId>
```

### 6) Verify LocalStack resources (optional)
```bash
docker exec -it linkkavach-localstack awslocal sqs list-queues
docker exec -it linkkavach-localstack awslocal dynamodb scan --table-name linkkavach-scans-local
docker exec -it linkkavach-localstack awslocal s3 ls s3://linkkavach-screenshots-local --recursive
```

### 7) Stop
```bash
docker compose down
```

### Docker build troubleshooting (containerd panic / SIGBUS)
If `docker compose up --build` fails while exporting `worker` with
`panic detected in containerd` / `signal SIGBUS` / `error reading from server: EOF`,
this is a Docker Desktop / containerd metadata issue, not an app bug.
Follow `docs/runbooks/docker-containerd-crash.md`.

Quick retry after restarting Docker Desktop:
```powershell
$env:BUILDX_NO_DEFAULT_ATTESTATIONS = "1"
docker builder prune -f
docker compose build worker --progress=plain
docker compose up --build
```

## Local tests (no Docker required)

### API tests (Node)
```bash
cd apps/api
npm test
```

### Worker tests (Python)
```bash
cd apps/worker
pip install -r requirements-dev.txt
python -m pytest -q
```

## Phase 2 — Local kind + Helm + NetworkPolicies + KEDA

> Requires: Docker, kind, kubectl, helm

```bash
# create cluster
kind create cluster --name linkkavach --config deploy/k8s/kind-cluster.yaml

# build images locally
docker build -t linkkavach-api:local ./apps/api
docker build -t linkkavach-web:local ./apps/web
docker build -t linkkavach-worker:local ./apps/worker

# load into kind
kind load docker-image linkkavach-api:local --name linkkavach
kind load docker-image linkkavach-web:local --name linkkavach
kind load docker-image linkkavach-worker:local --name linkkavach

# install KEDA (for SQS autoscaling)
helm repo add kedacore https://kedacore.github.io/charts
helm repo update
helm install keda kedacore/keda -n keda --create-namespace

# deploy app
kubectl create namespace linkkavach
helm upgrade --install linkkavach deploy/helm/linkkavach -n linkkavach -f deploy/helm/linkkavach/values-local.yaml

# apply network policies
kubectl apply -f deploy/k8s/base/networkpolicies.yaml -n linkkavach

# check
kubectl get pods -n linkkavach
kubectl port-forward svc/linkkavach-web 3000:3000 -n linkkavach
kubectl port-forward svc/linkkavach-api 3001:3001 -n linkkavach
```

## Phase 3 — Terraform (AWS) **PLAN ONLY (NO APPLY)**

> **IMPORTANT (cost/safety):** Do **NOT** run `terraform apply` or `terraform destroy`. Do **NOT** create paid AWS resources without reviewing cost and giving clear "yes".

### Estimated monthly cost (rough, ap-south-1/us-east-1 style; varies by region/usage)

| Resource | Rough monthly estimate | Notes |
|---|---:|---|
| EKS control plane | ~$73 | fixed per cluster |
| 2x app nodes (t3.medium) | ~$60-75 | on-demand; less with SPOT |
| 1-2x scanner nodes (t3.medium/large, SPOT) | ~$15-60 | depends on scans; Karpenter can reduce |
| NAT Gateway (1) | ~$32 + data | main cost driver for small setups |
| ALB | ~$16 + LCU | low traffic still has base cost |
| SQS + DynamoDB + S3 | ~$1-10 | low for MVP usage |
| CloudWatch logs/metrics | ~$5-20 | depends on retention/volume |
| ECR | ~$1-5 | image storage |
| WAF + CloudFront + Route53 | ~$6-20+ | WAF/requests vary |
| **Total MVP (small)** | **~$210-$320/month** | can be lower with fewer NAT/AZs and aggressive spot |

**How to reduce cost (dev):** 1 NAT only, small nodes, SPOT for workers, low log retention, destroy non-prod when idle (but only after explicit "yes"; never automatic).

### Plan-only commands
```bash
cd infra/terraform/envs/dev
terraform init
terraform fmt -recursive
terraform validate
terraform plan
```

Remote state backend example is in `infra/terraform/backend.hcl.example` (do not create backend resources without approval).

## Phase 4 — GitHub Actions (OIDC) + scanning/signing + Argo CD canary

Workflows are in `.github/workflows/`:
- `ci.yml` - tests/build
- `security-scan.yml` - Gitleaks/Checkov (CI scanners)
- `release-images.yml` - build/push/sign (OIDC to AWS ECR; requires repo secrets/vars; no long-lived AWS keys)

Argo CD + canary:
- `deploy/argocd/application.yaml`
- `deploy/helm/linkkavach/templates/rollout-worker.yaml` (Argo Rollout canary example)

## Phase 5 — Security checks, Prometheus, Grafana, Loki, alerts, SLOs

- Security controls: `docs/security-controls.md`
- Observability manifests: `deploy/k8s/observability/`
- SLOs/alerts: `docs/slos-and-alerts.md`

## Phase 6 — k6, chaos, demo, resume, interview

- k6: `tests/k6/scan-load.js`
- chaos: `tests/chaos/` (safe local scripts/manifests)
- demo script: `docs/demo-script.md`
- resume points: `docs/resume-points.md`
- interview Q&A: `docs/interview-questions.md`

## Repo structure

```text
apps/
  web/      Next.js UI
  api/      Node.js API
  worker/   Python + Playwright scanner
deploy/
  helm/     Helm chart
  k8s/      kind + network policies + observability
  argocd/   GitOps manifests
infra/
  terraform/ modules + envs (plan only)
scripts/    localstack init / helpers
tests/      k6 / chaos
docs/       architecture, security, SLOs, demo, interview
```

## Important safety note
This tool gives **risk signals only**. A link with "No obvious signs" can still be malicious. Never mark any link 100% safe.
