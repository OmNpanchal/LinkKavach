import express from "express";
import cors from "cors";
import helmet from "helmet";
import pino from "pino";
import pinoHttp from "pino-http";
import { z } from "zod";
import { config } from "./store.js";
import { createScan, getPublicConfig, getScanResult } from "./scanService.js";
import { getScreenshot } from "./store.js";

const log = pino({ level: process.env.LOG_LEVEL || "info" });
export const app = express();

const allowed = new Set(config.allowedOrigins);
app.use(helmet());
app.use(cors({
  origin(origin, cb) {
    if (!origin || allowed.has(origin) || allowed.has("*")) return cb(null, true);
    return cb(null, true); // allow for local demo; tighten in prod
  },
}));
app.use(express.json({ limit: "16kb" }));
app.use(pinoHttp({ logger: log }));

// basic in-memory rate limit (per IP). For prod use shared store/WAF.
const hits = new Map();
app.use((req, res, next) => {
  const now = Date.now();
  const ip = req.ip || req.socket.remoteAddress || "unknown";
  const entry = hits.get(ip) || { count: 0, reset: now + config.rateLimitWindowMs };
  if (now > entry.reset) { entry.count = 0; entry.reset = now + config.rateLimitWindowMs; }
  entry.count += 1;
  hits.set(ip, entry);
  if (entry.count > config.rateLimitMax) {
    return res.status(429).json({ error: "Too many requests. Please slow down." });
  }
  next();
});

app.get("/healthz", (_req, res) => res.json({ ok: true, service: "api" }));
app.get("/api/config", (_req, res) => res.json(getPublicConfig()));

const createScanSchema = z.object({
  url: z.string().min(1).max(2048),
});

app.post("/api/scans", async (req, res) => {
  const parsed = createScanSchema.safeParse(req.body);
  if (!parsed.success) {
    return res.status(400).json({ error: "Invalid request", details: parsed.error.flatten() });
  }
  try {
    const scan = await createScan({ url: parsed.data.url, requestedBy: req.ip });
    res.status(202).json({
      scanId: scan.scanId,
      status: scan.status,
      url: scan.url,
      message: "Scan queued. This report is a risk signal, not a 100% safety guarantee.",
    });
  } catch (err) {
    const msg = err instanceof Error ? err.message : "Failed to create scan";
    const status = /Invalid URL|Only http|Blocked|Private|resolve|credentials|hostname|required/i.test(msg) ? 400 : 500;
    res.status(status).json({ error: msg });
  }
});

app.get("/api/scans/:id", async (req, res) => {
  try {
    const result = await getScanResult(req.params.id);
    if (!result) return res.status(404).json({ error: "Scan not found" });
    res.json(result);
  } catch (err) {
    log.error({ err }, "failed_to_get_scan");
    res.status(500).json({ error: "Failed to fetch scan result" });
  }
});

// Private S3 screenshot proxy: bucket stays private, API streams bytes with credentials.
app.get("/api/scans/:id/screenshot", async (req, res) => {
  const result = await getScanResult(req.params.id);
  if (!result || !result.screenshot?.key) return res.status(404).json({ error: "Screenshot not found" });
  try {
    const buf = await getScreenshot(result.screenshot.key);
    res.set("Content-Type", "image/png");
    res.set("Cache-Control", "private, max-age=300");
    // Helmet sets CORP: same-origin by default; web (3000) and API (3001) are cross-origin.
    res.set("Cross-Origin-Resource-Policy", "cross-origin");
    res.send(buf);
  } catch (err) {
    log.error({ err, scanId: req.params.id }, "screenshot_fetch_failed");
    res.status(404).json({ error: "Screenshot not available" });
  }
});

app.use((err, _req, res, _next) => {
  log.error({ err }, "unhandled_error");
  res.status(500).json({ error: "Internal server error" });
});

export function start() {
  return app.listen(config.port, () => {
    log.info({ port: config.port }, "api_started");
  });
}

if (import.meta.url === `file://${process.argv[1]}` || process.argv[1]?.endsWith("index.js")) {
  start();
}
