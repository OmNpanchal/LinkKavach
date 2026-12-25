from __future__ import annotations

import re
import socket
import ssl
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any
from urllib.parse import urljoin, urlparse

from .url_safety import UnsafeUrlError, resolve_and_validate_host, validate_url

SUSPICIOUS_TLDS = {".zip", ".mov", ".top", ".xyz", ".click", ".country", ".gq", ".tk", ".ml", ".cf"}
BRANDS = ["google", "facebook", "instagram", "whatsapp", "telegram", "paypal", "apple", "microsoft", "sbi", "hdfc", "icici", "paytm"]
RISKY_WORDS = ["login", "verify", "secure", "update", "account", "password", "otp", "bonus", "free", "gift", "bank", "kyc"]


def _domain_age_days(domain: str) -> tuple[int | None, str]:
    """
    Best-effort RDAP lookup. Returns (age_days, note).
    No guarantee; if lookup fails we return None.
    """
    try:
        import requests  # lazy import

        resp = requests.get(f"https://rdap.org/domain/{domain}", timeout=3)
        if resp.status_code != 200:
            return None, "Domain age lookup unavailable"
        data = resp.json()
        events = data.get("events", [])
        created = None
        for ev in events:
            if ev.get("eventAction") in {"registration", "registered"}:
                created = ev.get("eventDate")
                break
        if not created:
            return None, "Domain creation date not found"
        dt = datetime.fromisoformat(created.replace("Z", "+00:00"))
        days = (datetime.now(timezone.utc) - dt).days
        return days, "Domain age checked"
    except Exception:
        return None, "Domain age lookup failed"


def _ssl_info(hostname: str) -> dict[str, Any]:
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((hostname, 443), timeout=3) as sock:
            with ctx.wrap_socket(sock, server_hostname=hostname) as ssock:
                cert = ssock.getpeercert()
                not_after = cert.get("notAfter")
                expiry = None
                days_left = None
                if not_after:
                    expiry_dt = datetime.strptime(not_after, "%b %d %H:%M:%S %Y %Z").replace(tzinfo=timezone.utc)
                    expiry = expiry_dt.isoformat()
                    days_left = (expiry_dt - datetime.now(timezone.utc)).days
                return {"valid": True, "expiry": expiry, "days_left": days_left, "note": "TLS certificate valid"}
    except Exception as e:
        return {"valid": False, "expiry": None, "days_left": None, "note": f"TLS check failed: {e.__class__.__name__}"}


def _lookalike_score(hostname: str) -> dict[str, Any]:
    host = hostname.lower()
    labels = host.split(".")
    sld = labels[-2] if len(labels) >= 2 else host
    tld = "." + labels[-1] if labels else ""
    reasons = []
    score = 0

    # leet-ish substitutions
    normalized = sld.replace("0", "o").replace("1", "l").replace("3", "e").replace("@", "a").replace("$", "s")
    for brand in BRANDS:
        if brand in sld and sld != brand:
            score += 2
            reasons.append(f"Domain contains brand name '{brand}' with extra text")
        if brand in normalized and normalized != brand and brand not in sld:
            score += 3
            reasons.append(f"Domain looks like '{brand}' using character substitutions")
        if normalized == brand and sld != brand:
            score += 3
            reasons.append(f"Domain may impersonate '{brand}'")

    if tld in SUSPICIOUS_TLDS:
        score += 1
        reasons.append(f"Suspicious TLD: {tld}")

    if len(sld) > 20:
        score += 1
        reasons.append("Unusually long domain name")
    if sld.count("-") >= 2:
        score += 1
        reasons.append("Domain has many hyphens")
    if re.search(r"\d{4,}", sld):
        score += 1
        reasons.append("Domain contains long number sequence")

    risky_hits = [w for w in RISKY_WORDS if w in host]
    if risky_hits:
        score += 1
        reasons.append(f"Risky keywords in domain: {', '.join(risky_hits[:4])}")

    return {"score": score, "reasons": reasons}


def _safe_get(url: str, max_redirects: int, timeout: int) -> dict[str, Any]:
    # Manual redirect handling so we can validate every hop.
    import requests  # lazy import

    current = url
    chain = []
    for _ in range(max_redirects + 1):
        v = validate_url(current)  # checks scheme/host/private IP/DNS
        parsed = urlparse(v["url"])
        # Resolve again right before request (DNS rebinding mitigation)
        resolve_and_validate_host(parsed.hostname or "")

        resp = requests.get(
            v["url"],
            allow_redirects=False,
            timeout=min(timeout, 8),
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 LinkKavach/0.1"},
            stream=True,
        )
        chain.append({"url": v["url"], "status": resp.status_code})
        if resp.is_redirect or resp.is_permanent_redirect:
            loc = resp.headers.get("Location")
            resp.close()
            if not loc:
                break
            next_url = urljoin(v["url"], loc)
            # Validate next URL before following
            validate_url(next_url)
            current = next_url
            continue
        # read limited body
        content = b""
        for chunk in resp.iter_content(chunk_size=8192):
            content += chunk
            if len(content) > 300_000:
                break
        resp.close()
        return {
            "final_url": v["url"],
            "status": resp.status_code,
            "headers": dict(resp.headers),
            "content": content[:300_000],
            "chain": chain,
        }
    raise UnsafeUrlError(f"Too many redirects (>{max_redirects})")


def _analyze_html(content: bytes, base_url: str) -> dict[str, Any]:
    from bs4 import BeautifulSoup  # lazy import

    html = content.decode("utf-8", errors="ignore")
    soup = BeautifulSoup(html, "html.parser")
    forms = soup.find_all("form")
    password_inputs = soup.find_all("input", {"type": "password"})
    otp_like = []
    for inp in soup.find_all("input"):
        attrs = " ".join([
            str(inp.get("name", "")),
            str(inp.get("id", "")),
            str(inp.get("placeholder", "")),
            str(inp.get("aria-label", "")),
            str(inp.get("type", "")),
            str(inp.get("autocomplete", "")),
        ]).lower()
        if any(k in attrs for k in ["otp", "one-time", "one time", "2fa", "verification code", "passcode"]):
            otp_like.append(attrs[:80])
    external_forms = []
    parsed_base = urlparse(base_url)
    for form in forms:
        action = form.get("action") or ""
        action_url = urljoin(base_url, action)
        action_host = urlparse(action_url).hostname
        if action_host and parsed_base.hostname and action_host.lower() != parsed_base.hostname.lower():
            external_forms.append(action_url)
    title = (soup.title.string or "").strip() if soup.title and soup.title.string else ""
    return {
        "title": title[:120],
        "form_count": len(forms),
        "password_input_count": len(password_inputs),
        "otp_input_count": len(otp_like),
        "external_form_count": len(external_forms),
        "external_form_actions": external_forms[:3],
        "text_sample": soup.get_text(" ", strip=True)[:300].lower(),
    }


def score_risk(url: str, page: dict[str, Any], ssl_info: dict[str, Any], domain_age_days: int | None, lookalike: dict[str, Any]) -> dict[str, Any]:
    reasons: list[str] = []
    score = 0
    parsed = urlparse(page.get("final_url") or url)
    host = (parsed.hostname or "").lower()

    # Redirects
    chain = page.get("chain", [])
    redirect_count = max(0, len(chain) - 1)
    if redirect_count >= 2:
        score += 2
        reasons.append(f"Multiple redirects detected ({redirect_count})")
    elif redirect_count == 1:
        score += 1
        reasons.append("URL redirects once before final page")

    # SSL
    if parsed.scheme == "http":
        score += 2
        reasons.append("Final page uses HTTP (not HTTPS)")
    elif not ssl_info.get("valid"):
        score += 2
        reasons.append("TLS/SSL certificate check failed")
    else:
        reasons.append("TLS certificate appears valid")

    # Domain age
    if domain_age_days is not None:
        if domain_age_days < 30:
            score += 3
            reasons.append(f"Domain is very new ({domain_age_days} days old)")
        elif domain_age_days < 180:
            score += 2
            reasons.append(f"Domain is relatively new ({domain_age_days} days old)")
        else:
            reasons.append(f"Domain age: {domain_age_days} days")
    else:
        reasons.append("Domain age could not be confirmed")

    # Lookalike
    score += min(4, int(lookalike.get("score", 0)))
    reasons.extend(lookalike.get("reasons", []))

    # HTML signals
    html = page.get("html", {})
    if html.get("password_input_count", 0) > 0:
        score += 2
        reasons.append("Password input field detected")
    if html.get("otp_input_count", 0) > 0:
        score += 3
        reasons.append("OTP/verification code input detected")
    if html.get("external_form_count", 0) > 0:
        score += 2
        reasons.append("Form submits to a different domain")
    if html.get("form_count", 0) > 0 and (html.get("password_input_count", 0) > 0 or html.get("otp_input_count", 0) > 0):
        score += 1
        reasons.append("Credential/OTP form present on scanned page")

    # Suspicious keywords in page text
    text = html.get("text_sample", "")
    hits = [w for w in ["urgent", "verify now", "suspended", "kyc", "blocked", "prize", "lottery", "otp"] if w in text]
    if hits:
        score += 1
        reasons.append(f"Suspicious page text keywords: {', '.join(hits[:4])}")

    # Cap / classify
    if score >= 7:
        verdict = "High"
    elif score >= 3:
        verdict = "Medium"
    else:
        verdict = "No obvious signs"

    # De-duplicate reasons while preserving order
    seen = set()
    deduped = []
    for r in reasons:
        if r not in seen:
            deduped.append(r)
            seen.add(r)

    return {
        "verdict": verdict,
        "score": score,
        "reasons": deduped[:12],
        "evidence": {
            "final_url": page.get("final_url"),
            "redirect_count": redirect_count,
            "hostname": host,
            "domain_age_days": domain_age_days,
            "tls_valid": bool(ssl_info.get("valid")),
            "password_input_count": html.get("password_input_count", 0),
            "otp_input_count": html.get("otp_input_count", 0),
        },
    }
