# Chaos Tests (safe/local)

These are **safe local chaos drills**. No AWS FIS run without cost/approval.

## 1) Kill worker during scan
```bash
docker compose up --build -d
# submit a scan
curl -X POST http://localhost:3001/api/scans -H "Content-Type: application/json" -d '{"url":"https://example.com"}'
# kill worker
docker kill linkkavach-worker
# restart worker
docker compose up -d worker
```
Expected: message may retry (SQS visibility timeout) or scan fails gracefully; system recovers.

## 2) Simulate LocalStack outage
```bash
docker stop linkkavach-localstack
# submit scan (should fail with 500/clear error)
curl -X POST http://localhost:3001/api/scans -H "Content-Type: application/json" -d '{"url":"https://example.com"}'
docker start linkkavach-localstack
```
Expected: API returns error; recovers after LocalStack returns.

## 3) High load (k6)
```bash
k6 run tests/k6/scan-load.js
```
Expected: API rate-limits or queues requests; no crash.

## 4) Kubernetes pod delete (kind)
```bash
kubectl delete pod -l app=linkkavach-worker -n linkkavach
```
Expected: pod recreated by Deployment; queue processing resumes.

## AWS FIS (Phase 6 / production only)
Only run with explicit approval and cost/safety review.
Examples: pod delete, CPU stress on worker nodes, AZ impairment simulation.
