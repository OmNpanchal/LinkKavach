# SLOs and Alerts (LinkKavach)

## Service Level Objectives (initial)

### API
- **Availability SLO:** 99.5% monthly for `GET /healthz` and scan submission endpoint.
- **Latency SLO:** 95% of `POST /api/scans` responses < 500ms (excluding worker scan time).
- **Error budget:** 0.5% per month.

### Worker/Scan pipeline
- **Scan completion SLO:** 95% of scans complete within 60 seconds.
- **Queue freshness SLO:** 95% of messages processed within 30 seconds of enqueue.
- **Failure rate SLO:** < 2% failed scans (excluding invalid/blocked URLs).

## Key metrics
- `http_requests_total`, `http_request_duration_seconds` (API)
- `scans_submitted_total`, `scans_completed_total`, `scans_failed_total`
- `scan_duration_seconds` histogram
- `sqs_queue_depth` (ApproximateNumberOfMessagesVisible)
- `worker_poll_errors_total`

## Alerts (Prometheus/Alertmanager examples)
- **API down:** `up{job="linkkavach-api"} == 0` for 2m (critical)
- **High 5xx rate:** 5xx > 5% for 5m (warning/critical)
- **High latency:** p95 latency > 1s for 10m (warning)
- **Queue backlog:** SQS visible messages > 100 for 10m (warning)
- **Worker stuck:** no completed scans in 15m while queue depth > 0 (critical)
- **High scan failures:** failed/total > 10% for 10m (warning)

## Alert routing
- Critical: PagerDuty/Slack + on-call
- Warning: Slack channel

## Runbook links
- `docs/runbooks/api-down.md`
- `docs/runbooks/queue-backlog.md`
- `docs/runbooks/scanner-failures.md`
