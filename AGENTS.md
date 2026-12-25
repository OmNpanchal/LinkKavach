# AGENTS.md — LinkKavach

## Project summary
**LinkKavach** ek public scam-link checker chhe.

- User suspicious link paste kare chhe.
- System isolated container ma link open kare chhe (Playwright browser).
- User ne screenshot + risk report male chhe **English, Hindi, ane Gujarati** ma.
- **Important rule:** koi pan link ne kyarey "100% safe" nathi kevanu. Result hamesha risk-signals par based hovu joiye.

## Product flow
`Next.js (UI) -> Node.js API -> SQS queue -> Python + Playwright worker(s) -> DynamoDB (result metadata) + private S3 (screenshots, 7-day delete)`

Worker checks:
- Domain age
- Redirects
- SSL/TLS
- Lookalike domain
- Password / OTP form signals

Risk output:
- `High`
- `Medium`
- `No obvious signs` (but not "safe")
- Always include reasons/evidence

## Stack (planned)
**App:** Next.js, Node.js API, Python workers, Playwright  
**Data:** DynamoDB (results), S3 private bucket (screenshots)  
**Messaging:** SQS  
**Infra (AWS):** VPC, EKS, ECR, ALB, CloudFront, WAF, Route 53, ACM, Secrets Manager, IRSA, CloudWatch, Budgets  
**Delivery/Platform:** Docker, kind (local K8s), Terraform, Helm, GitHub Actions (OIDC), Argo CD, Argo Rollouts, KEDA, Karpenter  
**Security/Quality:** SonarQube, Checkov, Gitleaks, Cosign  
**Observability/Testing:** Prometheus, Grafana, Loki, k6, AWS FIS

## Security rules (non-negotiable)
- Scanner pods **non-root** hova joiye ane **separate node group** par run thava joiye.
- Kubernetes NetworkPolicies lagavu.
- Private/internal targets block karva: localhost, RFC1918/private IPs, link-local, and **cloud metadata endpoint** (169.254.169.254).
  - Aa block **initial URL, redirects, ane DNS resolution changes** pachhi pan apply thavu joiye.
- No file downloads from scanned pages.
- Strict timeouts, resource limits, concurrency limits, and rate limiting.
- Screenshots private S3 ma store; public access nahi. 7-day lifecycle deletion.
- Secrets kyarey code/git ma commit nahi. Use Secrets Manager / K8s secrets via secure flow.
- Logs ma sensitive data (full secrets, tokens) print nahi.

## Work rules (how we will work)
1. **One small task at a time.** Ek task complete thay pachi j next.
2. **Update `PROGRESS.md` after each task** (status, notes, next step).
3. Har task pachhi simple **Gujarati-English mix** ma samjavvu: "shu karyu" ane "kem karyu".
4. **Run tests/checks** jyare applicable hoy, ane mane clear steps batavva: "hu aa rite verify kari shakish".
5. **Never commit secrets** (API keys, passwords, tokens, cert private keys, `.env` secrets).
6. **Never run `terraform apply` or `terraform destroy`, and never create paid AWS resources** without:
   - estimated cost / billing impact batavya vagar
   - mari clear "**yes**" confirmation vagar
7. App code pahela infra/docs foundation strong rakhvi. Risky/security-related changes ma extra caution.

## Repo conventions (initial)
- Docs: `docs/`
- IaC: `infra/terraform/`
- K8s manifests/Helm: `deploy/`
- App services (later): `apps/web`, `apps/api`, `apps/worker`
- Scripts: `scripts/`
- CI/CD: `.github/workflows/`

## Definition of done (for small tasks)
- Change nano ane focused hoy.
- Relevant doc/file update thay.
- Verification step clear hoy.
- `PROGRESS.md` updated hoy.
