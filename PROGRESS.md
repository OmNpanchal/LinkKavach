# PROGRESS.md — LinkKavach

Last updated: 2026-12-24

## Status legend
- `[ ]` Not started
- `[~]` In progress
- `[x]` Done
- `[!]` Blocked

## Current focus
**VFX UI refresh** — custom cyber background image + animated graphical VFX (glass cards, scanline, particles, mouse glow, rotating rings); user to rebuild `web` and verify.

---

## Phase 0 — Foundation (docs, structure, safety guardrails)
- [x] Create `AGENTS.md` (project summary, stack, security, work rules)
- [x] Create `docs/architecture.md` with Mermaid diagram
- [x] Create `PROGRESS.md` with phased task breakdown
- [x] Propose initial folder structure
- [x] Create base folder structure + placeholder READMEs (`apps/`, `infra/`, `deploy/`, `scripts/`, `docs/`)
- [x] Add `.gitignore` (secrets, node/python/terraform artifacts)
- [x] Add `.env.example` files (no real secrets)
- [x] Add `docs/security-controls.md` (SSRF/blocking rules, sandboxing checklist)
- [x] Add `docs/cost-guardrails.md` (cost-aware workflow, budgets, "ask before paid AWS")
- [x] Decide local-dev approach (Docker Compose + LocalStack for Phase 1; kind+Helm for Phase 2) and documented in README

## Phase 1 — Local MVP skeleton (no cloud spend)
- [x] Define API contract (`POST /scans`, `GET /scans/:id`) in docs/README
- [x] Create minimal Next.js UI (paste URL + result page + EN/HI/GU + disclaimer)
- [x] Create Node.js API (health + scan endpoints + validation + SQS/DynamoDB integration)
- [x] Create Python worker (SQS consumer + URL checks + scoring + screenshot + DynamoDB/S3 writes)
- [x] Add local queue wiring (LocalStack SQS) and implement
- [x] Add DynamoDB local strategy (LocalStack) and implement
- [x] Add S3 local strategy (LocalStack + 7-day lifecycle) and implement
- [x] End-to-end local flow implemented (submit -> queued -> worker -> result); verify with docker compose

## Phase 2 — Scanner MVP (real checks, still local-first)
- [x] Implement URL normalization/validation (block bad schemes/private targets)
- [x] Implement redirect tracing with safety re-checks on every hop
- [x] Implement DNS resolution check + private IP blocking (anti-SSRF)
- [x] Implement SSL/TLS check
- [x] Implement domain age check (best-effort RDAP)
- [x] Implement lookalike domain heuristic
- [x] Implement password/OTP form detection (HTML/Playwright-capable worker)
- [x] Capture screenshot and store in private bucket (local S3 via LocalStack)
- [x] Generate risk score + reasons (High/Medium/No obvious signs)
- [x] Add multilingual report templates (EN/HI/GU) with "not 100% safe" disclaimer
- [x] Add unit tests for URL safety + risk scoring (API + worker)

## Phase 3 — Containerization & local Kubernetes (kind)
- [ ] Write Dockerfile for web (Next.js)
- [ ] Write Dockerfile for API (Node.js)
- [ ] Write Dockerfile for worker (Python + Playwright, hardened)
- [ ] Run containers as non-root and verify
- [ ] Add docker-compose/local run docs for quick smoke test
- [ ] Create kind cluster config
- [ ] Deploy app + worker to kind (manifests/Helm)
- [ ] Add NetworkPolicies in local cluster (baseline)
- [ ] Add resource limits/timeouts/concurrency settings
- [ ] Validate local K8s flow end-to-end

## Phase 4 — CI pipeline (GitHub Actions, no paid AWS)
- [x] Add basic lint/test workflows for web/api/worker
- [x] Add Gitleaks secret scanning
- [x] Add Gitleaks/Checkov CI security scans (image/filesystem scanner omitted by user preference)
- [x] Add Checkov IaC scan
- [ ] Add SonarQube integration plan/config (self-hosted/local option first)
- [x] Add image build pipeline template (manual/OIDC, no paid push by default)
- [x] Add Cosign signing flow (keyless/OIDC template documented)
- [x] Add branch protection/PR checks recommendation in docs/README

## Phase 5 — Terraform & AWS foundation (plan-only until explicit "yes")
> ⚠️ **Cost gate:** Before any `terraform apply` or AWS resource creation, show estimated monthly cost and get clear user "yes".

- [ ] Define AWS account/bootstrap prerequisites (Budgets, OIDC role) in docs
- [ ] Terraform: remote state backend design (S3 + DynamoDB lock) — cost shown before create
- [ ] Terraform: VPC, subnets, routing, NAT strategy (cost-aware)
- [ ] Terraform: ECR repos
- [ ] Terraform: EKS cluster + app node group + scanner node group
- [ ] Terraform: IRSA roles (API/worker least privilege)
- [ ] Terraform: SQS queue + DLQ
- [ ] Terraform: DynamoDB table(s)
- [ ] Terraform: S3 private screenshot bucket + 7-day lifecycle + encryption
- [ ] Terraform: ALB, ACM, Route 53, CloudFront, WAF
- [ ] Terraform: Secrets Manager, CloudWatch, Budgets/alerts
- [ ] `terraform plan` review for each module (no apply without "yes")

## Phase 6 — EKS deployment & GitOps
- [ ] Configure GitHub Actions OIDC to AWS (no long-lived keys)
- [ ] Push images to ECR (only after cost/approval)
- [ ] Helm charts for web/api/worker
- [ ] Argo CD install/config (GitOps)
- [ ] Argo Rollouts for safe deployments
- [ ] KEDA scaling for worker based on SQS depth
- [ ] Karpenter provisioning (cost-aware limits)
- [ ] NetworkPolicies + pod security hardening on EKS
- [ ] Secret wiring via Secrets Manager/IRSA

## Phase 7 — Observability, performance, resilience
- [ ] Structured logs + correlation/scan IDs
- [ ] CloudWatch dashboards/alarms
- [ ] Prometheus + Grafana metrics
- [ ] Loki log aggregation
- [ ] k6 load tests (API + queue/worker throughput)
- [ ] AWS FIS experiments (controlled, approved)
- [ ] Runbooks: incident response, rollback, queue backlog, scanner failures

## Phase 8 — Hardening & launch readiness
- [ ] End-to-end security review (SSRF, sandbox escape paths, metadata access)
- [ ] Rate limiting/WAF tuning
- [ ] Data retention/privacy review (7-day screenshots, logs)
- [ ] Cost review and rightsizing
- [ ] Backup/recovery checks for DynamoDB/config
- [ ] Final documentation and demo script

---

## Task log (append newest on top)
### 2026-12-24
- **Done:** Major UI/VFX redesign with custom background.
  - `apps/web/public/kavach-bg.svg` *(new)*: custom cyber-shield background (deep navy, holographic shield, hex/grid, neon beams, particles) — no external dependency.
  - `apps/web/src/app/page.jsx`: VFX layers (background art, moving grid, scanline sweep, mouse-follow glow, floating particles, rotating neon rings), "LIVE THREAT SHIELD" hero, glass cards, risk-high/medium glow states.
  - `apps/web/src/app/globals.css`: dark glassmorphism theme, neon gradients, animated buttons/progress/badges/pins, hover transitions, responsive + `prefers-reduced-motion`.
- **Why:** User asked for a background picture and a more graphical/animated UI.
- **Verification:** `npm run build` (web) succeeded.
- **Next:** User runs `docker compose up -d --build web` and hard-refreshes http://localhost:3000.

### 2026-12-24
- **Done:** Nishaan pins now appear on form pages too (e.g. `https://httpbin.org/forms/post` previously had 0 pins because it has no password/OTP/external-form/coercion text).
  - `apps/worker/src/pins.py`: added `form_field` label for editable `form input/textarea` (email, phone, text), element dedupe via `seen`, and expanded coercion keywords (`verify`, `account`, `bank`).
  - `apps/web/src/app/page.jsx` + `globals.css`: EN/HI/GU legend labels + blue styling for `form_field`.
  - `apps/worker/tests/test_pins.py` + `docs/architecture.md` updated.
- **Why:** User saw no pins on a form-only page; visual proof should cover every field where Jaal fills a decoy, not just credential fields.
- **Verification:** Worker `10 passed`, Web `npm run build` succeeded.
- **Next:** User rebuilds `worker web`, scans `https://httpbin.org/forms/post` (blue pins on email/phone/textarea) and `https://the-internet.herokuapp.com/login` (red password pin).

### 2026-12-24
- **Done:** Fixed screenshot not showing (definitive 3 root causes).
  - `apps/worker/src/main.py` + `apps/api/src/store.js`: forced **path-style S3 addressing** for custom `AWS_ENDPOINT_URL` (`addressing_style=path` / `forcePathStyle: true`) — LocalStack S3 otherwise resolves `linkkavach-screenshots-local.localstack:4566` and fails DNS.
  - `apps/api/src/index.js`: screenshot proxy sets `Cross-Origin-Resource-Policy: cross-origin` (Helmet's default `same-origin` blocked `<img>` from web `:3000` to API `:3001`).
  - `apps/worker/src/main.py`: explicit `screenshot uploaded` / `screenshot upload failed` logs; upload failure no longer fails the whole scan.
  - New `docs/runbooks/screenshot-not-showing.md`; `PROGRESS.md` updated.
- **Why:** Screenshot capture can succeed yet never be visible if either S3 upload/read uses virtual-host style or the browser blocks the cross-origin PNG via CORP.
- **Verification:** Worker `10 passed`, API `7 passed`. User to run `docker compose up -d --build api worker web`, fresh scan `https://example.com`, check worker `screenshot captured` + `screenshot uploaded`, and proxy status `200`.
- **Next:** Confirm visible screenshot + Nishaan pins in UI.

### 2026-12-24
- **Done:** UI polish + **Kavach Nishaan (કવચ નિશાન)** — animated proof pins on screenshot.
  - `apps/worker/src/pins.py` *(new)*: `collect_pins()` reads viewport-relative `%` boxes (max 6) for password/OTP inputs, external forms, and urgency/coercion text; read-only DOM inspection, no external calls.
  - `apps/worker/src/main.py`: viewport screenshot (`full_page=False`) keeps pins aligned with PNG; pins collected during clean capture and stored in DynamoDB (`pins`).
  - `apps/api/src/scanService.js`: exposes `pins` on scan result.
  - `apps/web/src/app/page.jsx`: full animated redesign — gradient shield, EN/HI/GU pill switcher, spinner + progress stepper + skeleton loader, staggered reason cards, animated verdict badge, and **Nishaan** pins with clickable reason→pin focus, legend chips, and dim/highlight states.
  - `apps/web/src/app/globals.css`: animations (`enter`, `float`, `spin`, `slide`, `pulse`, `pop`, `pinIn`, `pinGlow`), floating orbs, responsive + `prefers-reduced-motion` support.
  - New `apps/worker/tests/test_pins.py` (2 tests); `README.md`, `docs/architecture.md`, `PROGRESS.md` updated.
- **Why:** Animated, clean UI plus visual proof of *exactly where* the risk appears on the page — different from text-only verdicts or decoy traces.
- **Verification:** Worker `10 passed`, API `7 passed`, `npm run build` (web) succeeded.
- **Next:** User runs `docker compose up -d --build api worker web`, scans `https://httpbin.org/forms/post`, checks `screenshot captured bytes=... pins=...` in worker log and clicks a reason to spotlight the pin.

### 2026-12-24
- **Done:** Added **Kavach Jaal (કવચ જાળ)** — synthetic-decoy credential/OTP exfiltration trace.
  - New `apps/worker/src/jaal.py`: `make_decoy()` (synthetic `@invalid.test`/`000000`), `sanitize_url()` (drops query/fragment), `classify_destination()` (SSRF/private-IP/metadata re-check + same-origin vs third-party), `fill_decoys()`, `run_jaal()` (Playwright `route` records submit targets and **aborts every outbound submit**).
  - `apps/worker/src/main.py`: single Playwright session does clean screenshot then optional Jaal (when forms exist); `High` boost (score ≥8) + reason + `jaal` field stored in DynamoDB; `form_count` added to `form_signals`.
  - `apps/api/src/scanService.js`: `report.jaal` EN/HI/GU summary + top-level `jaal`; disclaimer unchanged ("never 100% safe").
  - `apps/web/src/app/page.jsx` + `globals.css`: Jaal panel with destination list + decoy note in EN/HI/GU.
  - Tests: new `apps/worker/tests/test_jaal.py` (4 tests), new `apps/api/test/scanService.test.js` (2 tests); docs updated (`README.md`, `docs/security-controls.md`, `docs/architecture.md`).
- **Why:** Users deserve proof of *where their OTP would have gone*, not just "password field detected" — without ever sending real data.
- **Verification:** `python -m pytest -q` => 8 passed; `npm test` (api) => 7 passed; `npm run build` (web) => success.
- **Next:** User runs `docker compose up -d --build api worker web`, scans a page with a form (e.g. `https://httpbin.org/forms/post`), and checks the Jaal panel / worker log `jaal ... destinations=`.

### 2026-12-24
- **Done:** Fixed screenshot not showing (two root causes + diagnostics).
  - `apps/api/src/index.js` + `apps/api/src/store.js`: replaced redirect to raw LocalStack S3 URL (private bucket → browser 403) with authenticated **backend proxy** using new `@aws-sdk/client-s3` dependency (`getScreenshot()` → `GET /api/scans/:id/screenshot` streams PNG with `Content-Type: image/png`). Bucket remains private.
  - `apps/worker/src/main.py`: `capture_screenshot()` now logs exact failure reason or captured byte size (was silently swallowing all exceptions), adds `--disable-dev-shm-usage`/`--disable-gpu`, closes browser in `finally`.
  - `apps/worker/Dockerfile`: added `libglib2.0-0` for Chromium headless shell.
- **Why:** Screenshot could fail either at Chromium launch (silent except) or at browser fetch of private S3 object (403). Both paths now fixed/observable.
- **Verification:** `node --check src/index.js; node --check src/store.js; npm test` => 5 passed; `python -m py_compile src/main.py; python -m pytest -q` => 4 passed.
- **Next:** User rebuilds `api` + `worker`, runs a fresh scan, checks `docker compose logs worker` for `screenshot captured` and opens `http://localhost:3001/api/scans/<scanId>/screenshot`.

### 2026-12-24
- **Done:** Local stack running (UI + API verified by user). Fixed stale `scanId` display in `apps/web/src/app/page.jsx`: `submit()` now clears previous `scanId` before a new request, so a failed submission (e.g. `Could not resolve hostname`) no longer shows an old Scan ID.
- **Why:** `setError` was cleared on submit but `scanId` was not, leaving previous scan visible alongside a new error.
- **Verification:** Rebuild `web` (`docker compose up -d --build web`), hard-refresh http://localhost:3000, submit an unresolvable URL and confirm no stale Scan ID appears.
- **Next:** Smoke test with resolvable public URLs (`https://example.com`, `https://httpbin.org/redirect/2`).

### 2026-12-24
- **Done:** Fixed `localstack unhealthy / dependency failed to start` on Windows after strict healthcheck. Root cause: bind-mounted `scripts/localstack-init.sh` in LocalStack `ready.d` lacked executable bit on Windows (`Permission denied`), so queue/table/bucket were never created.
  - `docker-compose.yml`: replaced `ready.d` hook with one-shot `localstack-init` service running `bash /init.sh` with `AWS_ENDPOINT_URL=http://localstack:4566`; `api`/`worker` depend on `localstack-init: service_completed_successfully`; localstack healthcheck back to service-ready checks.
  - Updated `docs/runbooks/docker-containerd-crash.md` and `README.md`.
- **Why:** Windows host bind mounts do not preserve POSIX `+x`, and LocalStack init hooks require executable scripts. Running the same init script via `bash` in a one-shot container is portable and deterministic.
- **Verification:** All 3 images built successfully in user's run; compose config checked. User to run `docker compose down; docker compose up -d --build` and verify `localstack-init` logs.
- **Next:** Smoke test + SSRF check.

### 2026-12-24
- **Done:** Fixed runtime `QueueDoesNotExist` on worker SQS polling after build succeeded.
  - `docker-compose.yml`: localstack healthcheck now verifies queue/table/bucket exist (`get-queue-url`, `describe-table`, `head-bucket`); added `SQS_QUEUE_NAME` to api + worker.
  - `apps/worker/src/main.py`: `queue_url()` resolves real URL via `sqs.get_queue_url` with 10×2s retry, cached; used in `poll_once()` and startup.
  - `apps/api/src/store.js`: `resolveQueueUrl()` via `GetQueueUrlCommand` with fallback, used in `enqueueScan()`.
  - Updated `docs/runbooks/docker-containerd-crash.md` with post-build troubleshooting section.
- **Why:** Old healthcheck passed before `localstack-init.sh` finished creating resources, and hardcoded account-id URL can mismatch LocalStack's queue URL.
- **Verification:** `python -m py_compile src/config.py src/main.py; python -m pytest -q` => 4 passed; `node --check src/store.js; npm test` => 5 passed. Docker runtime verification on user's machine next.
- **Next:** `docker compose up -d --build` then `.\scripts\smoke-test.ps1 -Url "https://example.com"`.

### 2026-12-24
- **Done:** Fixed worker build error `error: unknown option '--no-progress'` from Playwright 1.49.1 CLI. Removed `--no-progress`, kept `--only-shell chromium`. Updated `docs/runbooks/docker-containerd-crash.md`.
- **Why:** `--no-progress` is not a valid flag for `playwright install` in 1.49.1 (containerd panic from earlier run is resolved after Docker restart).
- **Verification:** User to run `docker compose up --build`; `pip install` already succeeded in their log, so only the Chromium headless-shell download step remains.
- **Next:** Verify full stack with `docker compose up --build` + smoke test.

### 2026-12-24
- **Done:** Removed Trivy completely per user preference: deleted `trivy-fs` job from `.github/workflows/security-scan.yml`, `Trivy image scan` step from `.github/workflows/release-images.yml`, and all Trivy mentions from `AGENTS.md`, `README.md`, `PROGRESS.md`, `.github/workflows/README.md`, `docs/security-controls.md`, `docs/architecture.md`, `docs/resume-points.md`.
- **Why:** User does not want to use Trivy. Gitleaks, Checkov, SonarQube (planned), Cosign, and OIDC checks remain unchanged.
- **Verification:** Case-insensitive search for `trivy|travy` across repo returned 0 matches; remaining workflows keep `gitleaks` + `checkov` jobs and `build -> push -> cosign sign` steps.
- **Next:** Continue with Docker Compose build verification on user's Docker Desktop machine.

### 2026-12-24
- **Done:** Addressed `docker compose up --build` worker export failure (`containerd panic / SIGBUS` in bbolt metadata).
  - `apps/worker/Dockerfile`: install only `chromium-headless-shell` via `--only-shell --no-progress chromium`, fixed `PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright`, chown browser path to non-root `scanner`, removed unused `wget`.
  - `apps/worker/requirements.txt`: trimmed to runtime deps only; `pytest` moved to new `apps/worker/requirements-dev.txt`.
  - `docker-compose.yml`: added `shm_size: "512m"` for worker Chromium stability.
  - Added `docs/runbooks/docker-containerd-crash.md` (host recovery steps) and linked it from `README.md`.
- **Why:** Root cause is Docker Desktop/containerd bbolt corruption, not app code. Smaller worker image lowers export/unpack pressure and avoids repeat crashes; runbook gives safe host recovery order (restart -> prune -> WSL shutdown -> reset as last resort).
- **Verification:** `cd apps/worker && $env:PYTHONPATH='.'; python -m pytest -q` => 4 passed. Docker not installed in this shell, so compose build must be verified on user's Docker Desktop machine.
- **Next (user):** Restart Docker Desktop, run `$env:BUILDX_NO_DEFAULT_ATTESTATIONS="1"; docker builder prune -f; docker compose up --build`, then smoke test per `docs/runbooks/docker-containerd-crash.md`.

### 2026-12-24
- **Done:** Built full LinkKavach project scaffold (Phase 1-6 deliverables): Next.js web, Node.js API, Python Playwright worker, Docker Compose + LocalStack, tests, Helm/kind/KEDA/NetworkPolicies manifests, Terraform AWS modules (plan-only), GitHub Actions (CI/security/OIDC release template), Argo CD/canary, observability/SLO docs+manifests, k6/chaos, README/demo/resume/interview docs.
- **Why:** User requested full project end-to-end with run steps; implemented local-first, security-first version.
- **Verification:** `cd apps/api && npm test` (pass), `cd apps/worker && $env:PYTHONPATH='.'; python -m pytest -q` (4 passed), `cd apps/web && npm run build` (pass), `python -m py_compile apps/worker/src/*.py` (pass), `node --check` on API files (pass). Docker/kind/terraform not installed on this machine, so compose/kind/terraform plan not executed here (commands provided).
- **Next:** Run Docker Compose smoke test on a Docker-enabled machine; then run kind deploy; then `terraform plan` (no apply) after cost review + explicit "yes".


### 2026-12-24
- **Done:** Added `.env.example` files (root, `apps/web`, `apps/api`, `apps/worker`) with placeholder/local-only values.
- **Why:** Developers ne required config keys no idea male, pan real secrets commit na karva pade.
- **Verification:** Run `Get-ChildItem -Recurse -Filter .env.example | Select-Object FullName` and confirm 4 files exist; open them and verify only placeholder values (no real tokens/passwords).
- **Next:** Add `docs/security-controls.md` (SSRF/blocking rules, sandboxing checklist).

### 2026-12-24
- **Done:** Added root `.gitignore` for secrets/env files, Node/Next, Python, Playwright, Terraform, and local artifacts.
- **Why:** Accidentally secrets (`.env`, keys) ya junk files git ma na jay e mate safety guardrail jaruri chhe.
- **Verification:** Run `Get-Content .\.gitignore | Select-String "env|tfstate|node_modules|__pycache__|.terraform"` and confirm patterns exist; ensure `.env.example` is NOT ignored by pattern rules.
- **Next:** Add `.env.example` files (no real secrets).

### 2026-12-24
- **Done:** Created base folder structure + placeholder READMEs (`apps/`, `infra/terraform/`, `deploy/`, `scripts/`, `docs/runbooks/`, `.github/workflows/`).
- **Why:** Repo layout pehlathi clear hoy to next tasks (local app, Docker, Terraform, CI/CD) organized rite thai shake.
- **Verification:** Run `Get-ChildItem -Recurse -Directory .\apps,.\infra,.\deploy,.\scripts,.\.github,.\docs` and confirm folders exist; open README files to confirm purpose.
- **Next:** Add `.gitignore` (secrets + Node/Python/Terraform artifacts).

### 2026-12-24
- **Done:** Created initial foundation docs (`AGENTS.md`, `docs/architecture.md`, `PROGRESS.md`) and proposed folder structure.
- **Why:** Project ne clear direction, security guardrails, ane small-step execution plan male.
- **Verification:** Open the three files and confirm they match the requested flow, stack, security rules, and "no paid AWS without yes" rule.
- **Next:** Create base folder structure + placeholder READMEs.