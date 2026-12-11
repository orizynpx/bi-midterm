FROM python:3.15-slim-trixie

COPY --from=ghcr.io/astral-sh/uv:0.13.14 /uv /uvx /bin/

WORKDIR /app

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/app/.venv/bin:$PATH"

# Install only the seeder dependency group for optimal layer caching
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project --only-group seeder

CMD ["python", "scripts/seed_all.py"]