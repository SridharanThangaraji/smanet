# syntax=docker/dockerfile:1

FROM python:3.12-slim AS base

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libffi-dev \
    libssl-dev \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt requirements.txt
COPY pyproject.toml pyproject.toml
COPY smanet.py smanet.py
COPY src/ src/
COPY smanet_cli/ smanet_cli/
COPY config/ config/
COPY configs/ configs/

RUN pip install --no-cache-dir -r requirements.txt && \ --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir -e .

RUN useradd -m appuser && chown -R appuser /app
USER appuser

# CLI: pass subcommand and args, e.g. docker run smanet server
ENTRYPOINT ["smanet"]
CMD ["--help"]
