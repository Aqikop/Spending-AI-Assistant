# Stage 1 (builder): install uv + Python dependencies into /app/.venv
FROM python:3.12-slim AS builder

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv

COPY pyproject.toml uv.lock* ./

# Install production deps; explicitly ensure pydantic-settings is present
# until all branches sync pyproject.toml.
RUN uv sync --no-dev \
    && uv pip install --python /app/.venv/bin/python pydantic-settings


# Stage 2 (runtime): clean slim image with only .venv, backend code, seed data, and prebuilt frontend/dist
FROM python:3.12-slim AS runtime

WORKDIR /app

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

COPY --from=builder /app/.venv /app/.venv
COPY app ./app
COPY data ./data
COPY scripts ./scripts
COPY frontend/dist ./frontend/dist

# Persist SQLite outside /app/data so mounting a Docker volume does not hide data/seed/ or data/recorded/.
RUN mkdir -p /var/lib/momo

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/', timeout=3)" || exit 1

# Seed schema + reference data safely on boot, then run single-worker Uvicorn for SQLite WAL safety.
CMD ["sh", "-c", "python -m scripts.seed && exec uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 1"]
