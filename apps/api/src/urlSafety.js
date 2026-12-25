import crypto from "node:crypto";
import dns from "node:dns/promises";
import net from "node:net";

const BLOCKED_HOSTNAMES = new Set(["localhost", "metadata.google.internal"]);
const BLOCKED_IPV4 = ["169.254.169.254", "127.0.0.1", "0.0.0.0"];
const BLOCKED_IPV6 = ["::1", "::"];

function isPrivateIpv4(ip) {
  const parts = ip.split(".").map(Number);
  if (parts.length !== 4 || parts.some((n) => Number.isNaN(n) || n < 0 || n > 255)) return true;
  const [a, b] = parts;
  if (a === 10) return true;
  if (a === 127) return true;
  if (a === 0) return true;
  if (a === 169 && b === 254) return true; // link-local + metadata
  if (a === 172 && b >= 16 && b <= 31) return true;
  if (a === 192 && b === 168) return true;
  if (a === 100 && b >= 64 && b <= 127) return true; // CGNAT
  if (a === 192 && b === 0 && parts[2] === 2) return true; // TEST-NET-1
  if (a >= 224) return true; // multicast/reserved
  return false;
}

function isPrivateIpv6(ip) {
  const normalized = ip.toLowerCase();
  if (BLOCKED_IPV6.includes(normalized)) return true;
  if (normalized.startsWith("fc") || normalized.startsWith("fd")) return true; // ULA
  if (normalized.startsWith("fe8") || normalized.startsWith("fe9") || normalized.startsWith("fea") || normalized.startsWith("feb")) return true; // link-local
  if (normalized === "::ffff:127.0.0.1") return true;
  // IPv4-mapped
  const v4Mapped = normalized.match(/^::ffff:(\d+\.\d+\.\d+\.\d+)$/);
  if (v4Mapped) return isPrivateIpv4(v4Mapped[1]);
  return false;
}

export function isPrivateIp(ip) {
  const kind = net.isIP(ip);
  if (kind === 4) return isPrivateIpv4(ip);
  if (kind === 6) return isPrivateIpv6(ip);
  return true;
}

export function normalizeUrl(input) {
  if (typeof input !== "string" || !input.trim()) {
    throw new Error("URL is required");
  }
  const trimmed = input.trim();
  const withScheme = /^[a-zA-Z][a-zA-Z0-9+.-]*:/.test(trimmed) ? trimmed : `https://${trimmed}`;
  let url;
  try {
    url = new URL(withScheme);
  } catch {
    throw new Error("Invalid URL format");
  }
  if (!["http:", "https:"].includes(url.protocol)) {
    throw new Error("Only http/https URLs are allowed");
  }
  if (!url.hostname) throw new Error("URL hostname is required");
  if (url.username || url.password) throw new Error("URLs with credentials are not allowed");
  url.hash = "";
  return url;
}

export async function assertPublicHostname(hostname) {
  const lower = hostname.toLowerCase();
  if (BLOCKED_HOSTNAMES.has(lower) || lower.endsWith(".localhost") || lower.endsWith(".local")) {
    throw new Error("Blocked hostname");
  }
  if (BLOCKED_IPV4.includes(lower) || BLOCKED_IPV6.includes(lower)) {
    throw new Error("Blocked IP address");
  }
  const ipKind = net.isIP(lower);
  if (ipKind) {
    if (isPrivateIp(lower)) throw new Error("Private/internal IPs are not allowed");
    return [lower];
  }

  let records;
  try {
    records = await dns.lookup(lower, { all: true, verbatim: true });
  } catch {
    throw new Error("Could not resolve hostname");
  }
  if (!records.length) throw new Error("Could not resolve hostname");
  for (const rec of records) {
    if (isPrivateIp(rec.address)) {
      throw new Error("Hostname resolves to a private/internal IP (blocked)");
    }
  }
  return records.map((r) => r.address);
}

export async function validateAndNormalizeUrl(input) {
  const url = normalizeUrl(input);
  const resolvedIps = await assertPublicHostname(url.hostname);
  return { url: url.toString(), hostname: url.hostname, resolvedIps };
}

export function createScanId() {
  return crypto.randomUUID();
}
