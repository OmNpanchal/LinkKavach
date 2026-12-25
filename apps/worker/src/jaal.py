"""Kavach Jaal: synthetic-decoy credential exfiltration trace.

Fills only clearly synthetic values into credential/OTP fields of a scanned page,
records where a submit/fetch/XHR would send them, and ABORTS the request so no
decoy data ever leaves the isolated browser. All destinations are re-checked
against the same SSRF/private-IP/metadata rules as the scanner.
"""
from __future__ import annotations

import ipaddress
import uuid
from typing import Any
from urllib.parse import urlsplit, urlunsplit

from .url_safety import UnsafeUrlError, _is_blocked_ip, resolve_and_validate_host

MAX_RECORDS = 5


def make_decoy(scan_id: str) -> dict[str, str]:
    tag = uuid.uuid4().hex[:8]
    return {
        "email": f"kavach-{tag}@invalid.test",
        "password": f"Kavach!{tag}",
        "otp": "000000",
        "phone": "0000000000",
        "label": "Synthetic decoy values only; no real user data was used.",
    }


def sanitize_url(raw: str) -> str:
    """Strip query and fragment so decoy values never appear in stored evidence."""
    try:
        p = urlsplit(raw)
        return urlunsplit((p.scheme, p.netloc, (p.path or "/")[:200], "", ""))
    except Exception:
        return ""


def classify_destination(raw_url: str, method: str, page_host: str) -> dict[str, Any]:
    parsed = urlsplit(raw_url)
    host = (parsed.hostname or "").lower()
    blocked = False
    reason: str | None = None

    if parsed.scheme not in {"http", "https"} or not host:
        blocked, reason = True, "Non-http(s) submission target blocked"
    else:
        try:
            ipaddress.ip_address(host)
            if _is_blocked_ip(host):
                blocked, reason = True, "Private/internal IPs are not allowed"
        except ValueError:
            try:
                resolve_and_validate_host(host)
            except UnsafeUrlError as exc:
                blocked, reason = True, str(exc)

    same_origin = bool(host and page_host and host == page_host.lower())
    return {
        "url": sanitize_url(raw_url),
        "host": host,
        "method": method.upper(),
        "same_origin": same_origin,
        "third_party": bool(host and not same_origin and not blocked),
        "blocked": blocked,
        "reason": reason,
    }


def fill_decoys(page: Any, decoy: dict[str, str]) -> int:
    try:
        return int(page.evaluate(
            """(decoy) => {
              const fields = Array.from(document.querySelectorAll('input, textarea'));
              let count = 0;
              for (const el of fields) {
                if (count >= 8) break;
                if (el.disabled || el.readOnly) continue;
                const type = (el.type || 'text').toLowerCase();
                const attrs = [el.name, el.id, el.placeholder, el.getAttribute('autocomplete'), type]
                  .join(' ').toLowerCase();
                let val = null;
                if (type === 'password') val = decoy.password;
                else if (/otp|one-time|one time|2fa|verification|passcode/.test(attrs)) val = decoy.otp;
                else if (type === 'email' || attrs.includes('email')) val = decoy.email;
                else if (type === 'tel' || /phone|mobile/.test(attrs)) val = decoy.phone;
                if (val !== null) {
                  el.value = val;
                  el.dispatchEvent(new Event('input', { bubbles: true }));
                  el.dispatchEvent(new Event('change', { bubbles: true }));
                  count++;
                }
              }
              return count;
            }""",
            decoy,
        ))
    except Exception:
        return 0


def run_jaal(page: Any, scan_id: str, base_url: str) -> dict[str, Any]:
    decoy = make_decoy(scan_id)
    filled = fill_decoys(page, decoy)
    page_host = urlsplit(base_url).hostname or ""
    records: list[dict[str, Any]] = []

    def _intercept(route: Any, request: Any) -> None:
        method = (request.method or "GET").upper()
        post = request.post_data or ""
        is_submit = (
            method in {"POST", "PUT", "PATCH", "DELETE"}
            or decoy["email"] in post
            or decoy["otp"] in post
            or decoy["password"] in post
        )
        if not is_submit:
            try:
                route.continue_()
            except Exception:
                pass
            return
        if len(records) < MAX_RECORDS:
            records.append(classify_destination(request.url, method, page_host))
        # Always abort: decoy never leaves the isolated browser.
        try:
            route.abort()
        except Exception:
            pass

    triggered = False
    try:
        page.route("**/*", _intercept)
        triggered = bool(page.evaluate(
            """() => {
              const filled = Array.from(document.querySelectorAll('input, textarea'))
                .find(el => el.value && /kavach-|000000|Kavach!/.test(el.value));
              if (!filled) return false;
              const form = filled.closest('form');
              if (form) {
                try { form.requestSubmit(); } catch (e) { form.submit(); }
                return true;
              }
              const btn = Array.from(document.querySelectorAll('button, input[type=submit]'))
                .find(b => /submit|verify|login|continue|otp/i.test(
                  ((b.textContent || '') + ' ' + (b.value || '') + ' ' + (b.type || ''))));
              if (btn) { btn.click(); return true; }
              return false;
            }"""
        ))
        page.wait_for_timeout(800)
    except Exception:
        triggered = False
    finally:
        try:
            page.unroute("**/*", _intercept)
        except Exception:
            pass

    seen: set[tuple[str, str]] = set()
    deduped: list[dict[str, Any]] = []
    for rec in records:
        key = (rec["url"], rec["method"])
        if key not in seen:
            seen.add(key)
            deduped.append(rec)

    return {
        "decoy_used": True,
        "decoy_note": decoy["label"] + " Outbound submits were recorded and aborted.",
        "filled_fields": filled,
        "triggered": triggered,
        "destinations": deduped[:MAX_RECORDS],
        "third_party": [r for r in deduped if r["third_party"]][:MAX_RECORDS],
        "blocked": [r for r in deduped if r["blocked"]][:MAX_RECORDS],
    }
