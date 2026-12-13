FROM python:3.13-slim

COPY --from=ghcr.io/astral-sh/uv:0.13.13 /uv /bin/uv
ENV UV_PYTHON_DOWNLOADS=never \
    UV_LINK_MODE=copy \
    PYTHONUNBUFFERED=1 \
    TASKFLOW_DATABASE_PATH=/app/data/taskflow.db
WORKDIR /app

COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev \
    && useradd --system --uid 10001 taskflow \
    && mkdir -p /app/data \
    && chown taskflow /app/data

COPY app ./app
COPY frontend ./frontend
COPY scripts ./scripts

USER taskflow
EXPOSE 8000
CMD ["/app/.venv/bin/python", "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
