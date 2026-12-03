# syntax=docker/dockerfile:1
# Imagem única compartilhada pelos dois serviços (API e coletor): mesmo código,
# comandos diferentes — uma build, um artefato, menos divergência entre eles.

# ── base ─────────────────────────────────────────────────────────────────────
FROM python:3.12-slim AS base
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    TZ=America/Sao_Paulo
WORKDIR /app

# ── builder: dependências em um virtualenv isolado ───────────────────────────
FROM base AS builder
RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY pyproject.toml ./
COPY src ./src

RUN python -m venv /opt/venv \
    && /opt/venv/bin/pip install --upgrade pip setuptools wheel \
    && /opt/venv/bin/pip install .

# ── runtime: apenas o venv e o necessário para executar ──────────────────────
FROM base AS runtime
ENV PATH="/opt/venv/bin:$PATH"

COPY --from=builder /opt/venv /opt/venv
COPY alembic.ini ./
COPY migrations ./migrations
COPY src ./src
COPY docker/entrypoint.sh /usr/local/bin/entrypoint.sh

RUN chmod +x /usr/local/bin/entrypoint.sh \
    && useradd --create-home --shell /usr/sbin/nologin app \
    && chown -R app:app /app
USER app

ENTRYPOINT ["entrypoint.sh"]
CMD ["uvicorn", "api_demo.presentation.main:app", "--host", "0.0.0.0", "--port", "8000"]

# ── dev: dependências de teste + suíte, usado por `make test` ────────────────
FROM runtime AS dev
USER root
# pyproject.toml também serve de configuração do pytest/ruff dentro do container.
COPY pyproject.toml ./
RUN /opt/venv/bin/pip install ".[dev]"
COPY tests ./tests
RUN chown -R app:app /app
USER app
ENTRYPOINT ["entrypoint.sh"]
CMD ["pytest"]
