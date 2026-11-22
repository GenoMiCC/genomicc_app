# syntax=docker/dockerfile:1
FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app

# Install runtime dependencies before copying the app.
COPY pyproject.toml uv.lock ./
RUN --mount=from=ghcr.io/astral-sh/uv:0.13.7,source=/uv,target=/bin/uv \
    uv sync --locked --no-dev --no-cache --no-python-downloads \
    && useradd --create-home --uid 10001 portal

ENV PATH="/app/.venv/bin:${PATH}"

COPY app/app.py ./app.py
COPY app/pages/ ./pages/
COPY app/src/ ./src/
COPY app/metadata/ ./metadata/
COPY app/file_storage/ ./file_storage/
COPY app/data/example/ ./data/example/

USER portal
EXPOSE 8501

HEALTHCHECK --interval=30s --timeout=5s --start-period=15s \
    CMD ["python", "-c", "from urllib.request import urlopen; urlopen('http://127.0.0.1:8501/_stcore/health', timeout=3).close()"]

CMD ["python", "-m", "streamlit", "run", "app.py", "--server.address=0.0.0.0", "--server.port=8501", "--server.headless=true"]
