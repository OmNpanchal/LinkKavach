#!/usr/bin/env bash
set -euo pipefail
URL_TO_SCAN="${1:-https://example.com}"
API="http://localhost:3001"

echo "Creating scan for $URL_TO_SCAN"
RESP=$(curl -s -X POST "$API/api/scans" -H "Content-Type: application/json" -d "{\"url\":\"$URL_TO_SCAN\"}")
echo "$RESP"
SCAN_ID=$(echo "$RESP" | python -c "import sys,json; print(json.load(sys.stdin)['scanId'])")
echo "Scan ID: $SCAN_ID"

for i in $(seq 1 30); do
  sleep 2
  R=$(curl -s "$API/api/scans/$SCAN_ID")
  STATUS=$(echo "$R" | python -c "import sys,json; print(json.load(sys.stdin).get('status'))")
  echo "Status: $STATUS"
  if [ "$STATUS" = "completed" ] || [ "$STATUS" = "failed" ]; then
    echo "$R"
    exit 0
  fi
 done
echo "Timed out waiting for scan"
exit 1
