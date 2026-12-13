# The image CI builds on every PR: wraithd with its dev tools (pytest, ruff), ready to run tests and evals.
FROM python:3.12-slim

# uv, the same tool CI and local dev use, copied in from its official image
COPY --from=ghcr.io/astral-sh/uv:0.13.5 /uv /uvx /bin/

WORKDIR /app
ENV UV_LINK_MODE=copy \
    UV_COMPILE_BYTECODE=1

# 1. Dependencies only: this layer is cached until pyproject.toml or uv.lock change
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-install-project

# 2. The project itself (code changes rebuild only from here)
COPY . .
RUN uv sync --locked

ENV PATH="/app/.venv/bin:$PATH"
CMD ["wraithd", "--help"]
