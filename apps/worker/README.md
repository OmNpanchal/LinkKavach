# Worker (Python + Playwright)

Isolated scanner worker for LinkKavach.

Planned responsibilities:
- Consume scan jobs from SQS
- Open URL in Playwright (isolated container)
- Run safety checks (domain age, redirects, SSL, lookalike, password/OTP forms)
- Block private IPs/metadata endpoint (including redirects/DNS changes)
- Save screenshot to private S3 (7-day retention)
- Store result in DynamoDB

Security: non-root, no downloads, strict timeouts/resource limits.
