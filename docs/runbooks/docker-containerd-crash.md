# Runbook: Docker `containerd` panic / SIGBUS during `docker compose up --build`

## Symptoms (observed)
- `service containerd failed: panic detected in containerd: unexpected fault address ...`
- `fatal error: fault [signal SIGBUS: bus error ...]`
- Stack trace in `go.etcd.io/bbolt/internal/common.(*Page).FastCheck(...)`
- `api` and `web` images build fine; `worker` fails near `exporting to image` / `unpacking` with:
  `failed to solve: Unavailable: error reading from server: EOF`

## Diagnosis (simple meaning)
Aa **app code error nathi**. Docker daemon / containerd ni internal metadata database (`bbolt`) corrupt hoy evu lagay chhe, or disk/WSL2 virtual disk/memory pressure ne karan mmap page fault aavyo chhe.

`worker` image ma Playwright + Chromium hovathi image large hoy chhe, etle export/unpack time daemon crash thay chhe.

## Code-side mitigation (already applied)
- `apps/worker/Dockerfile`: `python -m playwright install --only-shell chromium` — headless shell matra install thay chhe (full headed Chromium + ffmpeg nahi), ethi image size khub ochhi thay chhe. Note: Playwright 1.49 ma `--no-progress` option nathi, etle e use nahi karvu.
- `apps/worker/requirements.txt`: runtime matra `boto3`, `requests`, `beautifulsoup4`, `playwright`; unused `fastapi/uvicorn/pydantic/dotenv/pytest` remove karyu (`pytest` now `requirements-dev.txt` ma).
- `docker-compose.yml`: worker ne `shm_size: "512m"` (Chromium stability).

Ena pachi pan j daemon crash thay to neeche na Docker recovery steps follow karo.

## Safety note
- Project files (`D:\linkkavach`) delete nahi thava joiye.
- Recovery commands Docker state (images/containers/volumes/build cache) affect kari shake.
- `localstack-data` volume ma local dev data hoy; reset karo to eni data pan jay.

---

## Step 1 — Check disk and Docker state (read-only)

PowerShell ma:

```powershell
Get-PSDrive C
docker system df
docker info
```

Healthy target:
- `C:` par kam thi kam **20 GB free** (better 30 GB+).
- `docker info` clean run thavu joiye (no panic).

Jo free space ochhu hoy to pehla space free karo (Step 3), pachi build retry karo.

---

## Step 2 — Restart Docker Desktop gracefully (least destructive)

1. Docker Desktop tray icon -> **Restart** (best option).
2. Jo tray unavailable hoy:
   ```powershell
   Stop-Process -Name "Docker Desktop" -Force
   Start-Process "$env:ProgramFiles\Docker\Docker\Docker Desktop.exe"
   ```
3. Verify:
   ```powershell
   docker version
   docker info
   ```

---

## Step 3 — Clear build cache (does not delete project files)

```powershell
docker builder prune -f
```

Jo pan purano cache corrupt hoy:
```powershell
docker builder prune -af
```

Retry worker build with BuildKit attestations disabled (smaller export):

```powershell
$env:BUILDX_NO_DEFAULT_ATTESTATIONS = "1"
cd D:\linkkavach
docker compose build worker --progress=plain
```

Jo success thay:
```powershell
docker compose up --build
```

---

## Step 4 — Reset WSL2 / Docker VM (if containerd still panics)

```powershell
wsl --shutdown
```

Pachi Docker Desktop start karo ane verify:

```powershell
docker version
docker info
```

Then retry:

```powershell
$env:BUILDX_NO_DEFAULT_ATTESTATIONS = "1"
cd D:\linkkavach
docker compose build worker --progress=plain
```

---

## Step 5 — Full Docker Desktop data reset (last resort)

> ⚠️ Aa step Docker images, containers, volumes, build cache badhu delete kare chhe (LocalStack local data pan jay). Project code safe rahe.

Docker Desktop UI:
- **Troubleshoot** -> **Clean / Purge data** (or **Reset to factory defaults**).

Alternative CLI (only if Docker daemon starts):
```powershell
docker system prune -a --volumes -f
```

Pachi fresh build:
```powershell
$env:BUILDX_NO_DEFAULT_ATTESTATIONS = "1"
cd D:\linkkavach
docker compose up --build
```

---

## Step 6 — Verify full local stack

```powershell
cd D:\linkkavach
docker compose ps
```

Expected: `linkkavach-localstack`, `linkkavach-api`, `linkkavach-worker`, `linkkavach-web` running/healthy.

Health check:

```powershell
Invoke-RestMethod http://localhost:3001/healthz
```

Smoke test:

```powershell
.\scripts\smoke-test.ps1 -Url "https://example.com"
```

SSRF block test:

```powershell
$body = @{ url = "http://169.254.169.254/latest/meta-data" } | ConvertTo-Json
try { Invoke-RestMethod -Method Post -Uri "http://localhost:3001/api/scans" -ContentType "application/json" -Body $body }
catch { $_.Exception.Response.StatusCode.value__ }
```

Expected: `400`.

---

## Post-build runtime issue: `QueueDoesNotExist`

If build succeeds but worker logs repeat:
`botocore.errorfactory.QueueDoesNotExist: The specified queue does not exist`

Cause: LocalStack `ready.d/init.sh` had not finished creating the SQS queue when worker started (old healthcheck only checked that AWS APIs respond, not that resources exist), or the hardcoded account-id in `SQS_QUEUE_URL` did not match the queue created by LocalStack.

Fix already applied:
- `docker-compose.yml`: added a **one-shot `localstack-init` service** that runs `scripts/localstack-init.sh` via `bash /init.sh` against `http://localstack:4566`. This avoids the Windows bind-mount executable-bit problem (`Permission denied` in LocalStack `ready.d` hooks) and CRLF issues. `api`/`worker` wait for `localstack-init` to complete (`service_completed_successfully`); `SQS_QUEUE_NAME` added.
- `apps/worker/src/main.py` + `apps/api/src/store.js`: resolve the real queue URL via `GetQueueUrl` (with retry in worker) instead of trusting the hardcoded URL.

Apply and verify:
```powershell
cd D:\linkkavach
docker compose down
docker compose up -d --build
docker compose logs localstack-init
docker exec linkkavach-localstack awslocal sqs get-queue-url --queue-name linkkavach-scan-queue
docker compose logs --tail=30 worker
```

---

## Prevention tips

- Keep at least 20–30 GB free disk for Docker + Playwright images.
- Avoid repeated `docker compose up --build` while daemon is panicking; restart/reset first.
- Use `$env:BUILDX_NO_DEFAULT_ATTESTATIONS = "1"` for large local images.
- If WSL2 VHD grows too big, consider Docker Desktop -> Troubleshoot -> compact/recreate WSL disk after backing up local Docker data.
- Run `chkdsk C: /scan` if disk filesystem errors repeat.
