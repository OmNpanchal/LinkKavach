#!/usr/bin/env bash
set -euo pipefail

echo "[localstack-init] creating SQS queue..."
awslocal sqs create-queue --queue-name linkkavach-scan-queue || true

echo "[localstack-init] creating DynamoDB table..."
awslocal dynamodb create-table \
  --table-name linkkavach-scans-local \
  --attribute-definitions AttributeName=scanId,AttributeType=S \
  --key-schema AttributeName=scanId,KeyType=HASH \
  --billing-mode PAY_PER_REQUEST || true

echo "[localstack-init] creating S3 bucket..."
awslocal s3 mb s3://linkkavach-screenshots-local || true

echo "[localstack-init] applying S3 lifecycle (7 days)..."
cat >/tmp/lifecycle.json <<'JSON'
{
  "Rules": [
    {
      "ID": "expire-screenshots-7-days",
      "Status": "Enabled",
      "Filter": { "Prefix": "screenshots/" },
      "Expiration": { "Days": 7 }
    }
  ]
}
JSON
awslocal s3api put-bucket-lifecycle-configuration --bucket linkkavach-screenshots-local --lifecycle-configuration file:///tmp/lifecycle.json || true

echo "[localstack-init] done."
