# =============================================================================
# VentureVerse Backend — Multi-Stage Production Dockerfile
# =============================================================================

# Stage 1: Build virtual environment with pinned dependencies
FROM python:3.12-slim AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /build

RUN python -m venv /opt/venv
ENV PATH="/opt/venv/bin:$PATH"

COPY requirements.txt ./
RUN pip install --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Stage 2: Minimal non-root runtime image
FROM python:3.12-slim AS runtime

ARG APP_VERSION=1.0.0
LABEL org.opencontainers.image.title="VentureVerse Backend API" \
      org.opencontainers.image.description="FastAPI + SQLAlchemy 2.x + Gemini AI backend" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.vendor="VentureVerse"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    UVICORN_WORKERS=2

# Apply latest Debian OS security patches and create non-root application user
RUN apt-get update && \
    apt-get upgrade -y --no-install-recommends && \
    rm -rf /var/lib/apt/lists/* && \
    groupadd --gid 10001 appgroup && \
    useradd --uid 10001 --gid appgroup --shell /usr/sbin/nologin --create-home appuser

WORKDIR /app

# Copy pre-built virtualenv and application code (no .env or secrets copied)
COPY --from=builder /opt/venv /opt/venv
COPY --chown=appuser:appgroup alembic.ini ./
COPY --chown=appuser:appgroup alembic ./alembic
COPY --chown=appuser:appgroup app ./app

USER appuser

EXPOSE 8000

HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=4 \
  CMD python -c "import os, urllib.request, sys; port=os.environ.get('PORT', '8000'); sys.exit(0 if urllib.request.urlopen(f'http://127.0.0.1:{port}/api/v1/ready', timeout=3).status == 200 else 1)"

CMD ["sh", "-c", "python -m app.database.bootstrap && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --workers ${UVICORN_WORKERS:-2} --proxy-headers --forwarded-allow-ips='*'"]
