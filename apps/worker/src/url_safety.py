from __future__ import annotations

import ipaddress
import socket
from concurrent.futures import ThreadPoolExecutor, TimeoutError as FuturesTimeoutError
from urllib.parse import urlparse

BLOCKED_HOSTNAMES = {"localhost", "metadata.google.internal"}
METADATA_IP = "169.254.169.254"


class UnsafeUrlError(ValueError):
    pass


def _is_blocked_ip(ip: str) -> bool:
    addr = ipaddress.ip_address(ip)
    if str(addr) == METADATA_IP:
        return True
    return (
        addr.is_private
        or addr.is_loopback
        or addr.is_link_local
        or addr.is_reserved
        or addr.is_multicast
        or addr.is_unspecified
    )


def normalize_url(raw: str) -> str:
    if not raw or not raw.strip():
        raise UnsafeUrlError("URL is required")
    value = raw.strip()
    parsed = urlparse(value if "://" in value else f"https://{value}")
    if parsed.scheme not in {"http", "https"}:
        raise UnsafeUrlError("Only http/https URLs are allowed")
    if not parsed.hostname:
        raise UnsafeUrlError("URL hostname is required")
    if parsed.username or parsed.password:
        raise UnsafeUrlError("URLs with credentials are not allowed")
    return parsed._replace(fragment="").geturl()


def resolve_and_validate_host(hostname: str) -> list[str]:
    host = hostname.lower().strip(".")
    if host in BLOCKED_HOSTNAMES or host.endswith(".localhost") or host.endswith(".local"):
        raise UnsafeUrlError("Blocked hostname")

    # Literal IP
    try:
        ipaddress.ip_address(host)
        if _is_blocked_ip(host):
            raise UnsafeUrlError("Private/internal IPs are not allowed")
        return [host]
    except ValueError:
        pass

    try:
        with ThreadPoolExecutor(max_workers=1) as ex:
            infos = ex.submit(socket.getaddrinfo, host, None).result(timeout=3)
    except (socket.gaierror, FuturesTimeoutError, OSError) as exc:
        raise UnsafeUrlError("Could not resolve hostname") from exc

    ips = sorted({info[4][0] for info in infos})
    if not ips:
        raise UnsafeUrlError("Could not resolve hostname")
    for ip in ips:
        if _is_blocked_ip(ip):
            raise UnsafeUrlError("Hostname resolves to private/internal IP (blocked)")
    return ips


def validate_url(raw: str) -> dict:
    normalized = normalize_url(raw)
    parsed = urlparse(normalized)
    ips = resolve_and_validate_host(parsed.hostname or "")
    return {"url": normalized, "hostname": parsed.hostname, "resolved_ips": ips}
