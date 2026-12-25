# Runbook: Scanner Failures

## Symptoms
- Scan status `failed`
- Worker exceptions in logs

## Checks
1. Worker logs for stack traces
2. Playwright/browser launch errors
3. DNS/redirect blocking false positives
4. S3/DynamoDB write permissions

## Mitigation
- Retry scan
- Fix parsing/scoring bug and add test
- For browser issues, rebuild worker image
- For permission issues, verify IAM/IRSA (AWS) or LocalStack env (local)
