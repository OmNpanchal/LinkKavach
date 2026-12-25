# Runbook: API Down

## Symptoms
- `/healthz` failing
- 5xx on `POST /api/scans`

## Checks
1. `docker compose ps` (local) or `kubectl get pods -n linkkavach`
2. API logs: `docker logs linkkavach-api --tail=200`
3. Check LocalStack/AWS dependencies (SQS/DynamoDB endpoint reachability)

## Mitigation
- Restart API container/pod
- If dependency outage, restore LocalStack/AWS connectivity
- Roll back recent deployment (Argo Rollouts/Helm rollback)
