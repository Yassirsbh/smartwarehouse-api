FROM python:3.12-slim

COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /bin/

RUN apt-get update && apt-get install -y \
    netcat-openbsd \
    postgresql-client \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /usr/src

COPY pyproject.toml uv.lock README.md ./
COPY ./project ./project/

ENV UV_PROJECT_ENVIRONMENT=/usr/src/.venv

RUN uv sync --frozen --no-cache --no-install-project

COPY docker/app/entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

WORKDIR /usr/src/project

ENV PYTHONPATH=/usr/src/project

ENTRYPOINT ["/entrypoint.sh"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--reload"]
