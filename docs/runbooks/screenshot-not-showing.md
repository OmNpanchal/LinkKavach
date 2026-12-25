# Runbook — Screenshot not showing in UI

Screenshot path: `Playwright capture (worker)` → `private S3 (LocalStack/real AWS)` → `GET /api/scans/:id/screenshot (API proxy)` → `<img>` in Next.js UI (port 3000 → API 3001).

## Fixes already applied
- **Worker S3 path-style:** `_boto("s3")` sets `s3={"addressing_style": "path"}` whenever `AWS_ENDPOINT_URL` is set, so uploads go to `http://localstack:4566/linkkavach-screenshots-local/...` instead of a nonexistent `linkkavach-screenshots-local.localstack` host.
- **API S3 path-style:** `S3Client` uses `forcePathStyle: true` when `AWS_ENDPOINT_URL` is set.
- **Helmet CORP:** `/api/scans/:id/screenshot` sets `Cross-Origin-Resource-Policy: cross-origin`; Helmet's default `same-origin` blocked the image because web (`:3000`) and API (`:3001`) are cross-origin.
- **Diagnostics:** worker logs `screenshot captured bytes=... pins=...`, `screenshot uploaded key=...`, `screenshot upload failed ...`, or `browser evidence failed ...`.

## Verify step by step
```powershell
cd D:\linkkavach
docker compose up -d --build api worker web
```
Submit a fresh scan at http://localhost:3000 with `https://example.com`, then:

```powershell
docker compose logs --tail=50 worker
```
| Log line | Meaning |
|---|---|
| `screenshot captured bytes=...` | Chromium capture OK |
| `screenshot uploaded key=...` | Private S3 upload OK |
| `browser evidence failed ... error=...` | Chromium launch/navigation failed (check missing shared libs / shm) |
| `screenshot upload failed ... error=...` | S3 path/credentials issue |

Direct proxy check (replace `<scanId>`):
```powershell
powershell -Command "(Invoke-WebRequest http://localhost:3001/api/scans/<scanId>/screenshot).StatusCode"
```
`200` with `Content-Type: image/png` and `Cross-Origin-Resource-Policy: cross-origin` = proxy OK.
`404` = `screenshotKey` missing in DynamoDB or object missing in S3.

## If UI still shows "No screenshot available."
Worker did not store `screenshotKey`. Check `browser evidence failed` / `screenshot upload failed` above.

## If UI shows a broken image icon
`data.screenshot.url` exists but browser blocked/failed the fetch. Check `screenshot_fetch_failed` in `docker compose logs --tail=30 api` and confirm the `Cross-Origin-Resource-Policy: cross-origin` header in the direct proxy check.

## If scan is slow / stuck
- Worker now uses `domcontentloaded` with `commit` fallback, blocks `media/font` (and `image` in Jaal), lower timeouts (`SCAN_TIMEOUT_SECONDS=15`, `NAVIGATION_TIMEOUT_MS=12000`), RDAP/SSL 3s, DNS resolve 3s.
- Heavy SPA pages (e.g. large JS apps behind bot protection) can still be slow. Check:
```powershell
docker compose logs --tail=60 worker
docker compose logs --tail=30 api
```
