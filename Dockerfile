# syntax=docker/dockerfile:1

# ==============================================================================
# Stage 1: Build Static Tailwind CSS
# ==============================================================================
FROM node:20-slim AS css-builder

WORKDIR /app

COPY package*.json ./
RUN npm ci || npm install

COPY tailwind.config.js ./
COPY static ./static
COPY templates ./templates
COPY apps ./apps

RUN npm run build:css

# ==============================================================================
# Stage 2: Python Virtualenv & Static Collection
# ==============================================================================
FROM python:3.12-slim AS builder

ENV UV_PYTHON_PREFERENCE=system \
    UV_PYTHON_DOWNLOADS=never \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev

COPY . .
COPY --from=css-builder /app/static/css/output.css ./static/css/output.css

RUN DJANGO_SECRET_KEY=compile-time-placeholder \
    uv run python manage.py collectstatic --noinput

# ==============================================================================
# Stage 3: Production Rootless Runtime Container
# ==============================================================================
FROM python:3.12-slim AS runner

WORKDIR /app

RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    ca-certificates \
    && rm -rf /var/lib/apt/lists/*

RUN useradd -u 10001 -m appuser

COPY --from=builder --chown=appuser:appuser /app /app

RUN mkdir -p /app/data && \
    chown -R appuser:appuser /app/data && \
    chmod +x /app/docker-entrypoint.sh

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://127.0.0.1:8000/healthz/ || exit 1

USER appuser

ENTRYPOINT ["./docker-entrypoint.sh"]
