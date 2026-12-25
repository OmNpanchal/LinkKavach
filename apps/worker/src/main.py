from __future__ import annotations

import base64
import io
import json
import os
import time
import traceback
from datetime import datetime, timezone
from typing import Any

import boto3
from botocore.config import Config

from .analyzer import _analyze_html, _domain_age_days, _lookalike_score, _safe_get, _ssl_info, score_risk
from .config import settings
from .jaal import run_jaal
from .pins import collect_pins
from .url_safety import validate_url


def _boto(service: str):
    cfg_kwargs: dict[str, Any] = {"retries": {"max_attempts": 5, "mode": "standard"}}
    # LocalStack/custom endpoint needs path-style S3 (bucket in URL path, not subdomain).
    if service == "s3" and settings.aws_endpoint_url:
        cfg_kwargs["s3"] = {"addressing_style": "path"}
    return boto3.client(
        service,
        region_name=settings.aws_region,
        endpoint_url=settings.aws_endpoint_url,
        aws_access_key_id=os.getenv("AWS_ACCESS_KEY_ID", "test"),
        aws_secret_access_key=os.getenv("AWS_SECRET_ACCESS_KEY", "test"),
        config=Config(**cfg_kwargs),
    )


sqs = _boto("sqs")
ddb = _boto("dynamodb")
s3 = _boto("s3")

_cached_queue_url: str | None = None


def queue_url() -> str:
    """Resolve the real queue URL (handles LocalStack init race / account-id mismatch)."""
    global _cached_queue_url
    if _cached_queue_url:
        return _cached_queue_url
    last_err: Exception | None = None
    for _ in range(10):
        try:
            resp = sqs.get_queue_url(QueueName=settings.sqs_queue_name)
            _cached_queue_url = resp["QueueUrl"]
            print(f"[worker] resolved queue_url={_cached_queue_url}")
            return _cached_queue_url
        except Exception as e:
            last_err = e
            time.sleep(2)
    raise RuntimeError(f"SQS queue '{settings.sqs_queue_name}' not available: {last_err}")


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def ddb_update(scan_id: str, status: str, **fields: Any) -> None:
    names = {"#s": "status", "#u": "updatedAt"}
    values = {":s": {"S": status}, ":u": {"S": now_iso()}}
    sets = ["#s = :s", "#u = :u"]
    i = 0
    for k, v in fields.items():
        i += 1
        nk = f"#k{i}"
        vk = f":v{i}"
        names[nk] = k
        sets.append(f"{nk} = {vk}")
        values[vk] = _to_attr(v)
    ddb.update_item(
        TableName=settings.ddb_table_scans,
        Key={"scanId": {"S": scan_id}},
        UpdateExpression="SET " + ", ".join(sets),
        ExpressionAttributeNames=names,
        ExpressionAttributeValues=values,
    )


def _to_attr(v: Any):
    if v is None:
        return {"NULL": True}
    if isinstance(v, bool):
        return {"BOOL": v}
    if isinstance(v, (int, float)):
        return {"N": str(v)}
    if isinstance(v, str):
        return {"S": v}
    if isinstance(v, list):
        return {"L": [_to_attr(x) for x in v]}
    if isinstance(v, dict):
        return {"M": {str(k): _to_attr(val) for k, val in v.items()}}
    return {"S": str(v)}


def capture_screenshot_and_jaal(url: str, scan_id: str, enable_jaal: bool = False) -> tuple[bytes | None, dict | None, list[dict]]:
    """One Playwright session: clean screenshot + Nishaan pins, then optional Jaal trace."""
    try:
        from playwright.sync_api import sync_playwright
    except Exception as e:
        print(f"[worker] playwright import failed: {e.__class__.__name__}: {e}")
        return None, None, []

    shot: bytes | None = None
    jaal: dict | None = None
    pins: list[dict] = []
    try:
        with sync_playwright() as p:
            browser = p.chromium.launch(
                headless=settings.playwright_headless,
                args=["--disable-dev-shm-usage", "--disable-gpu"],
            )
            try:
                # 1) Clean screenshot (before any decoy interaction)
                context = browser.new_context(
                    accept_downloads=settings.allow_downloads,
                    java_script_enabled=True,
                    viewport={"width": 1366, "height": 768},
                )
                try:
                    page = context.new_page()
                    page.set_default_navigation_timeout(settings.navigation_timeout_ms)
                    page.set_default_timeout(settings.navigation_timeout_ms)
                    # Speed: block heavy media/fonts; keep document/scripts/styles/images for screenshot.
                    page.route("**/*", lambda route, req: route.abort() if req.resource_type in {"media", "font"} else route.continue_())
                    try:
                        page.goto(url, wait_until="domcontentloaded", timeout=settings.navigation_timeout_ms)
                    except Exception:
                        # SPA/slow pages: commit is enough to capture visible risk signals.
                        page.goto(url, wait_until="commit", timeout=settings.navigation_timeout_ms)
                    page.wait_for_timeout(700)
                    # Viewport capture keeps %-based Nishaan pins aligned with the image.
                    try:
                        shot = page.screenshot(full_page=False, type="png", timeout=5000)
                    except Exception:
                        shot = page.screenshot(full_page=False, type="png", timeout=5000, animations="disabled")
                    pins = collect_pins(page)
                    print(f"[worker] screenshot captured bytes={len(shot)} pins={len(pins)} url={url}")
                finally:
                    context.close()

                # 2) Kavach Jaal on a fresh page (synthetic decoy, record & abort)
                if enable_jaal:
                    jcontext = browser.new_context(
                        accept_downloads=False,
                        java_script_enabled=True,
                        viewport={"width": 1366, "height": 768},
                    )
                    try:
                        jpage = jcontext.new_page()
                        jpage.set_default_navigation_timeout(min(8000, settings.navigation_timeout_ms))
                        jpage.set_default_timeout(min(4000, settings.navigation_timeout_ms))
                        jpage.route("**/*", lambda route, req: route.abort() if req.resource_type in {"media", "font", "image"} else route.continue_())
                        try:
                            jpage.goto(url, wait_until="domcontentloaded", timeout=min(8000, settings.navigation_timeout_ms))
                        except Exception:
                            jpage.goto(url, wait_until="commit", timeout=min(5000, settings.navigation_timeout_ms))
                        jaal = run_jaal(jpage, scan_id, url)
                        print(f"[worker] jaal scanId={scan_id} destinations={len(jaal['destinations'])} third_party={len(jaal['third_party'])}")
                    finally:
                        jcontext.close()
            finally:
                browser.close()
    except Exception as e:
        print(f"[worker] browser evidence failed url={url} error={e.__class__.__name__}: {e}")
    return shot, jaal, pins


def capture_screenshot(url: str) -> bytes | None:
    shot, _, _ = capture_screenshot_and_jaal(url, "local", enable_jaal=False)
    return shot


def scan_url(url: str) -> dict[str, Any]:
    v = validate_url(url)
    final = v["url"]
    parsed = __import__("urllib.parse").parse.urlparse(final)
    hostname = parsed.hostname or ""

    ssl_info = _ssl_info(hostname) if parsed.scheme == "https" else {"valid": False, "expiry": None, "days_left": None, "note": "No TLS (HTTP)"}
    age_days, age_note = _domain_age_days(hostname)
    lookalike = _lookalike_score(hostname)

    page_fetch = _safe_get(final, max_redirects=settings.max_redirects, timeout=min(10, settings.scan_timeout_seconds))
    html = _analyze_html(page_fetch.get("content", b""), page_fetch.get("final_url", final))
    page_fetch["html"] = html

    result = score_risk(final, page_fetch, ssl_info, age_days, lookalike)
    result["checks"] = {
        "domain_age": {"days": age_days, "note": age_note},
        "redirects": {"count": result["evidence"]["redirect_count"], "chain": page_fetch.get("chain", [])},
        "ssl": ssl_info,
        "lookalike": lookalike,
        "form_signals": {
            "form_count": html.get("form_count", 0),
            "password_input_count": html.get("password_input_count", 0),
            "otp_input_count": html.get("otp_input_count", 0),
            "external_form_count": html.get("external_form_count", 0),
        },
        "page": {"title": html.get("title"), "final_url": page_fetch.get("final_url")},
    }
    result["final_url"] = page_fetch.get("final_url", final)
    result["normalized_url"] = final
    return result


def handle_message(msg: dict[str, Any]) -> None:
    body = json.loads(msg["Body"])
    scan_id = body["scanId"]
    url = body["url"]
    print(f"[worker] processing scanId={scan_id} url={url}")
    ddb_update(scan_id, "processing", startedAt=now_iso())

    try:
        result = scan_url(url)
        screenshot_key = None
        final_url = result.get("final_url") or url
        signals = result["checks"]["form_signals"]
        jaal_enabled = bool(
            signals.get("password_input_count", 0)
            or signals.get("otp_input_count", 0)
            or signals.get("external_form_count", 0)
            or signals.get("form_count", 0)
        )
        shot, jaal, pins = capture_screenshot_and_jaal(final_url, scan_id, enable_jaal=jaal_enabled)
        if shot:
            screenshot_key = f"screenshots/{scan_id}.png"
            try:
                s3.put_object(
                    Bucket=settings.s3_bucket,
                    Key=screenshot_key,
                    Body=shot,
                    ContentType="image/png",
                    Metadata={"scanId": scan_id},
                )
                print(f"[worker] screenshot uploaded key={screenshot_key} bytes={len(shot)}")
            except Exception as e:
                print(f"[worker] screenshot upload failed key={screenshot_key} error={e.__class__.__name__}: {e}")
                screenshot_key = None
        if jaal:
            result["checks"]["jaal"] = jaal
            result["jaal"] = jaal
            if jaal.get("third_party") or jaal.get("blocked"):
                target = (
                    jaal["third_party"][0].get("host")
                    if jaal.get("third_party")
                    else jaal["blocked"][0].get("reason")
                )
                result["verdict"] = "High"
                result["score"] = max(int(result["score"]), 8)
                result["reasons"].insert(
                    0,
                    f"Kavach Jaal: credential/OTP form would send data to a different or blocked destination ({target})",
                )
        ddb_update(
            scan_id,
            "completed",
            verdict=result["verdict"],
            score=result["score"],
            reasons=result["reasons"],
            checks=result["checks"],
            evidence=result.get("evidence", {}),
            pins=pins,
            jaal=result.get("jaal"),
            screenshotKey=screenshot_key,
            finalUrl=final_url,
            completedAt=now_iso(),
        )
        print(f"[worker] completed scanId={scan_id} verdict={result['verdict']}")
    except Exception as e:
        err = f"{e.__class__.__name__}: {e}"
        print(f"[worker] failed scanId={scan_id} error={err}")
        traceback.print_exc()
        ddb_update(scan_id, "failed", error=err, completedAt=now_iso())


def poll_once(wait_seconds: int = 10) -> int:
    url = queue_url()
    resp = sqs.receive_message(
        QueueUrl=url,
        MaxNumberOfMessages=1,
        WaitTimeSeconds=wait_seconds,
        VisibilityTimeout=max(30, settings.scan_timeout_seconds + 20),
    )
    msgs = resp.get("Messages", [])
    for msg in msgs:
        try:
            handle_message(msg)
        finally:
            sqs.delete_message(QueueUrl=url, ReceiptHandle=msg["ReceiptHandle"])
    return len(msgs)


def main() -> None:
    print("[worker] starting LinkKavach worker")
    print(f"[worker] queue={settings.sqs_queue_url} table={settings.ddb_table_scans} bucket={settings.s3_bucket}")
    queue_url()
    while True:
        try:
            n = poll_once()
            if n == 0:
                time.sleep(1)
        except KeyboardInterrupt:
            print("[worker] stopping")
            return
        except Exception:
            traceback.print_exc()
            time.sleep(3)


if __name__ == "__main__":
    main()
