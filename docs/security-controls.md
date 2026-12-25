# Security Controls (LinkKavach)

This document defines mandatory controls for scanning untrusted URLs.

## 1) Never trust scanned content
- All URLs are untrusted input.
- Scanner runs in isolated worker container.
- Result is risk-signal only. **Never mark any URL "100% safe".**

## 2) SSRF / internal network protection (must-have)
Block these targets on:
- initial URL submission
- every redirect hop
- DNS resolution before request

Blocked:
- `localhost`, `*.localhost`, `*.local`
- private IPv4: `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`
- loopback: `127.0.0.0/8`, `::1`
- link-local: `169.254.0.0/16`, `fe80::/10`
- metadata IP: `169.254.169.254`
- multicast/reserved/unspecified ranges
- any hostname resolving to private/internal IP (DNS rebinding defense)

Implementation:
- API validates URL before queueing (`apps/api/src/urlSafety.js`)
- Worker validates again before scan (`apps/worker/src/url_safety.py`)
- Worker uses manual redirect handling and validates each `Location`

## 3) Scanner sandboxing
- Run Playwright worker as **non-root** user.
- Separate node group in EKS for scanner pods (Terraform/Helm design).
- Drop Linux capabilities, `no-new-privileges`.
- Read-only root filesystem where possible.
- Resource limits (CPU/memory), process timeout, navigation timeout.
- No file downloads (`ALLOW_DOWNLOADS=false`).
- No persistent credentials mounted.

## 4) Network policies (K8s)
- Default deny ingress/egress for scanner namespace/workload.
- Allow egress only:
  - DNS to cluster DNS
  - HTTP/HTTPS to public internet (via egress policy/proxy design)
- Deny egress to cluster pod/service CIDRs and cloud metadata endpoint.
- API/web only allow required ports.

## 5) Data protection
- Screenshots stored in private S3 bucket only.
- S3 block public access + encryption.
- Lifecycle rule: delete screenshots after 7 days.
- DynamoDB stores metadata/results only (no secrets).

## 6) App/API controls
- Rate limiting on scan submission.
- Input validation (URL length/format/scheme).
- Request timeout.
- CORS restricted in prod.
- Structured logs, no secrets/tokens in logs.
- **Kavach Jaal (decoy trace):** only synthetic decoy values (`@invalid.test`, `000000`), Playwright `route` records submit targets and **aborts all outbound submits**; every destination is re-validated with the same SSRF/private-IP/metadata rules; query strings and fragments are stripped before storing evidence.

## 7) Supply chain / CI security
- Gitleaks secret scan.
- Checkov Terraform scan.
- SonarQube/SAST (planned integration).
- Cosign image signing.
- GitHub Actions OIDC (no long-lived AWS keys).

## 8) Abuse controls
- Max redirects limit.
- Max scan duration.
- Concurrency limit per worker.
- Queue-based processing (SQS) with DLQ.
- WAF + CloudFront rate limiting in AWS.

## 9) Verification checklist
- [ ] Private IP URL rejected (`http://127.0.0.1`)
- [ ] Metadata URL rejected (`http://169.254.169.254`)
- [ ] Redirect to private IP rejected
- [ ] Download attempt not saved
- [ ] Scanner pod runs as non-root
- [ ] Screenshot object is private and expires by lifecycle rule
