import { createScanId, validateAndNormalizeUrl } from "./urlSafety.js";
import { config, enqueueScan, getScan, putScan } from "./store.js";

export function buildReport(result) {
  // Never claim 100% safe.
  const verdict = result?.verdict || "No obvious signs";
  const reasons = Array.isArray(result?.reasons) && result.reasons.length
    ? result.reasons
    : ["No strong scam signals were detected by basic checks."];
  const disclaimer = "This is a risk-signal report, not a guarantee of safety. Never treat any link as 100% safe.";

  const summaryByLang = {
    en: verdict === "High"
      ? "High risk signals detected. Do not enter passwords, OTPs, or personal info."
      : verdict === "Medium"
      ? "Some suspicious signals were found. Be careful and verify the source."
      : "No obvious scam signals found in basic checks. Still be cautious.",
    hi: verdict === "High"
      ? "उच्च जोखिम संकेत मिले हैं। पासवर्ड, OTP या निजी जानकारी न डालें।"
      : verdict === "Medium"
      ? "कुछ संदिग्ध संकेत मिले हैं। सावधान रहें और स्रोत जांचें।"
      : "बुनियादी जांच में कोई स्पष्ट स्कैम संकेत नहीं मिला। फिर भी सावधान रहें।",
    gu: verdict === "High"
      ? "ઉચ્ચ જોખમના સંકેતો મળ્યા છે. પાસવર્ડ, OTP કે વ્યક્તિગત માહિતી ન દાખલ કરો."
      : verdict === "Medium"
      ? "કેટલાક શંકાસ્પદ સંકેતો મળ્યા છે. સાવચેત રહો અને સ્રોત ચકાસો."
      : "બેઝિક તપાસમાં કોઈ સ્પષ્ટ સ્કેમ સંકેત નથી મળ્યો. છતાં સાવચેત રહો.",
  };

  const jaal = result?.jaal;
  const jaalTarget = jaal?.third_party?.[0]?.host
    || (jaal?.blocked?.length ? "blocked/internal destination" : null);
  const jaalReport = jaalTarget ? {
    target: jaalTarget,
    destinations: jaal?.destinations || [],
    decoyNote: jaal?.decoy_note || "Synthetic decoy values only; no real data was sent.",
    summary: {
      en: `Kavach Jaal: your OTP/password would have been sent to another domain (${jaalTarget}). Tested with synthetic decoy values only; no real data was sent.`,
      hi: `कवच जाल: आपका OTP/पासवर्ड किसी दूसरी डोमेन (${jaalTarget}) पर भेजा जाता। केवल नकली decoy मानों से जांच की गई; कोई वास्तविक डेटा नहीं भेजा गया।`,
      gu: `કવચ જાળ: તમારો OTP/પાસવર્ડ બીજી વેબસાઇટ (${jaalTarget}) પર મોકલાતો હતો. ફક્ત નકલી (decoy) મૂલ્યોથી તપાસ કરી; કોઈ સાચી માહિતી મોકલી નથી.`,
    },
  } : null;

  return {
    verdict,
    reasons,
    summary: summaryByLang,
    jaal: jaalReport,
    disclaimer: {
      en: disclaimer,
      hi: "यह जोखिम-संकेत रिपोर्ट है, सुरक्षा की 100% गारंटी नहीं। किसी भी लिंक को 100% सुरक्षित न मानें।",
      gu: "આ જોખમ-સંકેત રિપોર્ટ છે, સુરક્ષાની 100% ગેરંટી નથી. કોઈ પણ લિંકને 100% સુરક્ષિત ન માનો.",
    },
  };
}

export async function createScan({ url, requestedBy }) {
  const { url: normalizedUrl, hostname, resolvedIps } = await validateAndNormalizeUrl(url);
  const now = new Date().toISOString();
  const scanId = createScanId();

  const item = {
    scanId,
    url: normalizedUrl,
    hostname,
    resolvedIps,
    status: "queued",
    verdict: null,
    reasons: [],
    checks: {},
    screenshotKey: null,
    requestedBy: requestedBy || "public",
    createdAt: now,
    updatedAt: now,
    error: null,
  };

  await putScan(item);
  await enqueueScan({
    scanId,
    url: normalizedUrl,
    hostname,
    createdAt: now,
  });

  return item;
}

export async function getScanResult(id) {
  const scan = await getScan(id);
  if (!scan) return null;
  const report = ["completed", "failed"].includes(scan.status)
    ? buildReport(scan)
    : null;
  return {
    scanId: scan.scanId,
    url: scan.url,
    status: scan.status,
    verdict: scan.verdict,
    reasons: scan.reasons || [],
    checks: scan.checks || {},
    screenshot: scan.screenshotKey
      ? { key: scan.screenshotKey, url: `/api/scans/${scan.scanId}/screenshot` }
      : null,
    jaal: scan.jaal || null,
    pins: scan.pins || [],
    report,
    error: scan.error || null,
    createdAt: scan.createdAt,
    updatedAt: scan.updatedAt,
    meta: {
      disclaimer: "No link is ever marked 100% safe.",
      supportedLanguages: ["en", "hi", "gu"],
    },
  };
}

export function getPublicConfig() {
  return {
    service: "linkkavach-api",
    env: process.env.APP_ENV || process.env.NODE_ENV || "local",
    supportedLanguages: ["en", "hi", "gu"],
    queueConfigured: !!config.queueUrl,
  };
}
