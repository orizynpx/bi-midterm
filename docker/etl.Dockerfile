FROM ghcr.io/astral-sh/uv:python3.15-trixie-slim

# git is available for dbt deps packages that are installed from Git.
RUN apt-get update && apt-get install -y --no-install-recommends \
    git \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    DBT_PROJECT_DIR=/app/dbt_project \
    DBT_PROFILES_DIR=/app/dbt_project \
    PATH="/app/.venv/bin:$PATH"

# Install the pipeline runtime dependencies
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

CMD ["python", "-m", "pipelines.flows.etl_pipeline"]