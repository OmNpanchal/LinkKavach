"""Kavach Nishaan: visual proof pins mapped onto the scanned screenshot.

Collects normalized viewport coordinates (% of 1366x768 viewport) for the exact
DOM elements that raised risk signals, so the UI can highlight them over the
capture. No external calls, strictly capped, read-only DOM inspection.
"""
from __future__ import annotations

from typing import Any

_JS_COLLECT_PINS = r"""() => {
  const out = [];
  const seen = new Set();
  const vw = window.innerWidth || 1366;
  const vh = window.innerHeight || 768;
  const push = (el, label, text) => {
    if (out.length >= 6 || seen.has(el)) return;
    seen.add(el);
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4 || r.bottom < 0 || r.right < 0) return;
    const x = Math.max(0, Math.min(100, (r.left / vw) * 100));
    const y = Math.max(0, Math.min(100, (r.top / vh) * 100));
    const w = Math.max(1, Math.min(100 - x, (r.width / vw) * 100));
    const h = Math.max(1, Math.min(100 - y, (r.height / vh) * 100));
    if (y >= 100 || x >= 100) return;
    out.push({ label, x: +x.toFixed(2), y: +y.toFixed(2), w: +w.toFixed(2), h: +h.toFixed(2), text: String(text || '').slice(0, 80) });
  };
  for (const el of document.querySelectorAll('input[type=password]')) push(el, 'password', 'Password field');
  for (const el of document.querySelectorAll('input, textarea')) {
    const attrs = [el.name, el.id, el.placeholder, el.type, el.getAttribute('autocomplete')].join(' ').toLowerCase();
    if (/otp|one-time|one time|2fa|verification|passcode/.test(attrs)) push(el, 'otp', 'OTP / verification input');
  }
  // Any editable form field (email, phone, text) — shows exactly where decoys were filled.
  for (const el of document.querySelectorAll('form input, form textarea')) {
    const type = (el.type || 'text').toLowerCase();
    if (['hidden', 'submit', 'button', 'checkbox', 'radio', 'file', 'image', 'reset'].includes(type)) continue;
    if (el.disabled || el.readOnly) continue;
    push(el, 'form_field', el.name || el.placeholder || type);
  }
  for (const form of document.querySelectorAll('form')) {
    const action = form.getAttribute('action') || '';
    let external = false;
    try { external = !!action && new URL(action, location.href).hostname !== location.hostname; } catch (e) {}
    if (external) push(form.querySelector('button, input[type=submit]') || form, 'external_form', 'Form submits to another domain');
  }
  for (const el of document.querySelectorAll('h1,h2,h3,p,span,label,button')) {
    if (el.children.length > 2) continue;
    const t = (el.textContent || '').trim();
    if (/urgent|verify|suspended|kyc|blocked|prize|lottery|otp|account|bank|તાત્કાલિક|બ્લોક|અકાઉન્ટ|अकाउंट|ब्लॉक|तत्काल/i.test(t)) push(el, 'coercion', t);
  }
  return out;
}"""


def collect_pins(page: Any) -> list[dict[str, Any]]:
    try:
        pins = page.evaluate(_JS_COLLECT_PINS)
        if isinstance(pins, list):
            return [p for p in pins[:6] if isinstance(p, dict) and {"label", "x", "y", "w", "h"} <= set(p)]
    except Exception:
        pass
    return []
