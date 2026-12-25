import test from "node:test";
import assert from "node:assert/strict";
import { isPrivateIp, normalizeUrl, validateAndNormalizeUrl } from "../src/urlSafety.js";
import { buildReport } from "../src/scanService.js";

test("normalizeUrl adds https and strips hash", () => {
  const u = normalizeUrl("example.com/path#frag");
  assert.equal(u.toString(), "https://example.com/path");
});

test("normalizeUrl rejects non-http schemes and credentials", () => {
  assert.throws(() => normalizeUrl("file:///etc/passwd"), /Only http\/https/);
  assert.throws(() => normalizeUrl("ftp://example.com"), /Only http\/https/);
  assert.throws(() => normalizeUrl("https://user:pass@example.com"), /credentials/);
});

test("isPrivateIp blocks private and metadata IPs", () => {
  assert.equal(isPrivateIp("127.0.0.1"), true);
  assert.equal(isPrivateIp("10.0.0.5"), true);
  assert.equal(isPrivateIp("192.168.1.1"), true);
  assert.equal(isPrivateIp("172.16.0.1"), true);
  assert.equal(isPrivateIp("169.254.169.254"), true); // metadata
  assert.equal(isPrivateIp("8.8.8.8"), false);
  assert.equal(isPrivateIp("::1"), true);
});

test("validateAndNormalizeUrl blocks localhost and private/metadata targets", async () => {
  await assert.rejects(() => validateAndNormalizeUrl("http://localhost:8080"), /Blocked hostname/);
  await assert.rejects(() => validateAndNormalizeUrl("http://127.0.0.1"), /Blocked IP address|Private\/internal/);
  await assert.rejects(() => validateAndNormalizeUrl("http://169.254.169.254/latest/meta-data"), /Blocked IP address|Private\/internal/);
});

test("buildReport never claims 100% safe and includes languages", () => {
  const report = buildReport({ verdict: "No obvious signs", reasons: [] });
  assert.equal(report.verdict, "No obvious signs");
  assert.match(report.disclaimer.en.toLowerCase(), /not a guarantee of safety/);
  assert.ok(report.summary.en);
  assert.ok(report.summary.hi);
  assert.ok(report.summary.gu);
  assert.ok(report.disclaimer.gu.includes("100%"));
});
