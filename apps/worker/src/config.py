from __future__ import annotations

import os
from dataclasses import dataclass


def _bool(name: str, default: bool) -> bool:
    val = os.getenv(name)
    if val is None:
        return default
    return val.strip().lower() in {"1", "true", "yes", "y", "on"}


@dataclass(frozen=True)
class Settings:
    app_env: str = os.getenv("APP_ENV", "local")
    log_level: str = os.getenv("LOG_LEVEL", "INFO")
    aws_region: str = os.getenv("AWS_REGION", "us-east-1")
    aws_endpoint_url: str | None = os.getenv("AWS_ENDPOINT_URL")
    sqs_queue_url: str = os.getenv("SQS_QUEUE_URL", "http://localhost:4566/000000000000/linkkavach-scan-queue")
    sqs_queue_name: str = os.getenv("SQS_QUEUE_NAME", "linkkavach-scan-queue")
    ddb_table_scans: str = os.getenv("DDB_TABLE_SCANS", "linkkavach-scans-local")
    s3_bucket: str = os.getenv("S3_SCREENSHOT_BUCKET", "linkkavach-screenshots-local")
    scan_timeout_seconds: int = int(os.getenv("SCAN_TIMEOUT_SECONDS", "15"))
    navigation_timeout_ms: int = int(os.getenv("NAVIGATION_TIMEOUT_MS", "12000"))
    max_redirects: int = int(os.getenv("MAX_REDIRECTS", "5"))
    max_concurrent_scans: int = int(os.getenv("MAX_CONCURRENT_SCANS", "1"))
    playwright_headless: bool = _bool("PLAYWRIGHT_HEADLESS", True)
    block_private_networks: bool = _bool("BLOCK_PRIVATE_NETWORKS", True)
    block_metadata_endpoint: bool = _bool("BLOCK_METADATA_ENDPOINT", True)
    allow_downloads: bool = _bool("ALLOW_DOWNLOADS", False)
    screenshot_ttl_days: int = int(os.getenv("SCREENSHOT_TTL_DAYS", "7"))


settings = Settings()
