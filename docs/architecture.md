# LinkKavach — Architecture (v1)

## Goal
User paste karela suspicious link ne **isolated scanner** ma safely open karvu, evidence collect karvu, ane risk report aapvo (English/Hindi/Gujarati).  
**No "100% safe" claim.**

## Extra signal — Kavach Jaal (કવચ જાળ)
When a scanned page has forms, the worker fills only synthetic decoy values (`@invalid.test`, `000000`) in an isolated browser page, intercepts form/fetch/XHR submits, records the intended credential/OTP destination, **aborts every outbound submit**, and surfaces the destination in EN/HI/GU with a `High` risk boost when third-party or blocked.

## Extra signal — Kavach Nishaan (કવચ નિશાન)
During the clean Playwright capture the worker records viewport-relative `%` coordinates of the exact DOM elements behind risk signals (password/OTP fields, any form input where decoys are filled, external forms, coercion text) and stores them with the result. The UI overlays animated pins on the screenshot so a reason can be clicked to highlight its spot. Capture is viewport-sized (`full_page=False`) so pins align with the PNG; max 6 pins, read-only DOM inspection, no external calls.

## High-level architecture

```mermaid
flowchart LR
    U[User Browser] -->|Paste URL| CF[CloudFront + WAF]
    CF --> WEB[Next.js Web App]
    WEB -->|POST /scan| ALB[ALB]
    ALB --> API[Node.js API on EKS]

    API -->|Validate URL\nRate limit\nCreate scan job| DDB[(DynamoDB\nScan Jobs/Results)]
    API -->|Enqueue job| SQS[(SQS Queue)]

    SQS -->|Poll jobs| WORKER[Python + Playwright Worker\nIsolated Scanner Pod]
    WORKER -->|Fetch URL in sandboxed browser\nCollect signals + screenshot| TARGET[Target Website]

    WORKER -->|Store screenshot| S3[(Private S3 Bucket\nLifecycle: delete after 7 days)]
    WORKER -->|Update status/result| DDB

    WEB -->|GET /scan/:id| ALB
    ALB --> API
    API -->|Read result| DDB
    API -->|Return report + signed/controlled image access| WEB

    subgraph AWS_Infra[AWS Infrastructure]
      CF
      ALB
      subgraph VPC[VPC]
        subgraph EKS[EKS Cluster]
          subgraph APP_NG[App Node Group]
            WEB
            API
          end
          subgraph SCAN_NG[Scanner Node Group - isolated]
            WORKER
          end
          NP[NetworkPolicies\n+ security controls]
        end
        SQS
        DDB
        S3
      end
      R53[Route 53 + ACM]
      SM[Secrets Manager]
      CW[CloudWatch]
      BUD[AWS Budgets]
    end

    R53 --> CF
    SM --> API
    SM --> WORKER
    API --> CW
    WORKER --> CW
```

## Scan flow (step-by-step)
1. **Submit:** User Next.js UI ma URL paste kare.
2. **API validation:** Node.js API URL format check kare, rate limit apply kare, scan ID create kare.
3. **Queue:** API job SQS ma push kare; DynamoDB ma status `queued` store kare.
4. **Worker processing:** Python worker SQS message le, isolated Playwright container ma URL open kare.
5. **Safety checks during browse:**
   - private IP / localhost / metadata endpoint block
   - redirects ane DNS re-resolution pachhi pan same block rules
   - no downloads, timeout/resource limits
6. **Evidence collection:** screenshot + signals (domain age, redirects, SSL, lookalike, password/OTP form).
7. **Store:** screenshot private S3 ma; result DynamoDB ma `completed/failed` status sathe.
8. **Report:** UI API thi result fetch kare ane English/Hindi/Gujarati ma report batave.

## Risk decision model (v1)
Output levels:
- **High** — strong scam indicators (multiple red flags)
- **Medium** — suspicious signals present, but not conclusive
- **No obvious signs** — no major red flags found in basic checks (**not safe guarantee**)

Report ma hamesha:
- reasons/evidence list
- checked timestamp
- disclaimer: "This is a risk signal report, not a guarantee of safety."

## Security architecture notes
- **Isolation:** scanner pods separate EKS node group ma.
- **Pod security:** non-root, read-only filesystem (where possible), dropped capabilities, seccomp.
- **Network control:** NetworkPolicies + egress restrictions; only required DNS/HTTP(S) access.
- **SSRF protection:** block private ranges and metadata IP before request and on every redirect/DNS change.
- **Data protection:** S3 private, encrypted, 7-day lifecycle for screenshots.
- **Secrets:** Secrets Manager + IRSA; no secrets in git.
- **Edge protection:** CloudFront + WAF + rate limiting.

## DevOps/Delivery (planned)
- **CI:** GitHub Actions (OIDC) for lint/test/build/scan (Gitleaks, Checkov, SonarQube), image sign (Cosign), push to ECR.
- **CD:** Argo CD + Helm; progressive delivery via Argo Rollouts.
- **Scaling:** KEDA (SQS depth) for workers, Karpenter for nodes.
- **Observability:** CloudWatch, Prometheus, Grafana, Loki.
- **Resilience/Performance:** k6 load tests, AWS FIS experiments (controlled).

## Out of scope for this first task
- No application code implementation yet.
- No Terraform apply/destroy.
- No paid AWS resource creation.
