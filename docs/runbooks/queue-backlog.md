# Runbook: Queue Backlog

## Symptoms
- SQS visible messages growing
- Scans stuck in `queued`

## Checks
1. Worker running? `docker logs linkkavach-worker --tail=200`
2. Queue depth: `awslocal sqs get-queue-attributes --queue-url <url> --attribute-names ApproximateNumberOfMessagesVisible`
3. Worker errors/timeouts

## Mitigation
- Restart worker
- Increase worker replicas (KEDA/Helm)
- Check blocked URLs causing repeated slow scans
- Inspect DLQ for poison messages
