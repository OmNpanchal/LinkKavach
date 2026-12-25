# Demo Script (LinkKavach)

## 1-minute pitch
"LinkKavach suspicious links ne isolated browser ma scan kare chhe ane risk signals ape chhe. Ame koi link ne 100% safe nathi kehta - only evidence-based risk report ape chhe English, Hindi, Gujarati ma."

## Live demo flow
1. Start local stack:
   ```bash
   docker compose up --build
   ```
2. Open web: http://localhost:3000
3. Paste URL: `https://example.com` -> submit.
4. Show result:
   - verdict (`No obvious signs` / Medium / High)
   - reasons
   - screenshot
   - disclaimer (not 100% safe)
5. Show unsafe blocking:
   ```bash
   curl -X POST http://localhost:3001/api/scans -H "Content-Type: application/json" -d '{"url":"http://169.254.169.254/latest/meta-data"}'
   ```
   Expected: 400 blocked/private IP.
6. Show LocalStack resources:
   ```bash
   docker exec -it linkkavach-localstack awslocal dynamodb scan --table-name linkkavach-scans-local
   docker exec -it linkkavach-localstack awslocal s3 ls s3://linkkavach-screenshots-local --recursive
   ```

## Architecture talking points
- Async pipeline: API -> SQS -> worker.
- Scanner isolation: non-root, limits, no downloads, SSRF blocking.
- Private screenshots + 7-day retention.
- GitOps-ready (Helm/Argo), KEDA scaling, Terraform IaC (plan-only).
