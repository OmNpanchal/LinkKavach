FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright

WORKDIR /app

# Playwright/Chromium deps (minimal). Keep image small to reduce export pressure.
RUN apt-get update && apt-get install -y --no-install-recommends \
    ca-certificates fonts-liberation libglib2.0-0 libasound2 libatk-bridge2.0-0 libatk1.0-0 \
    libcups2 libdbus-1-3 libdrm2 libgbm1 libgtk-3-0 libnspr4 libnss3 libx11-xcb1 \
    libxcomposite1 libxdamage1 libxfixes3 libxkbcommon0 libxrandr2 xdg-utils \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
# Only headless shell is needed (worker always launches headless=True, no channel).
# --only-shell skips the full headed Chromium build and ffmpeg: much smaller image.
RUN pip install -r requirements.txt \
    && python -m playwright install --only-shell chromium

COPY src ./src

# Non-root user (scanner must not run as root)
RUN useradd -m -u 10001 scanner \
    && chown -R scanner:scanner /app /opt/ms-playwright
USER scanner

CMD ["python", "-m", "src.main"]
