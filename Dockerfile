FROM python:3.12-alpine
COPY --from=ghcr.io/astral-sh/uv:0.11 /uv /uvx /bin/

WORKDIR /home/ukwikibot/src
RUN apk add build-base libressl-dev musl-dev libffi-dev curl vim cargo
ENV CRYPTOGRAPHY_DONT_BUILD_RUST=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    PATH="/opt/venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-default-groups --no-cache
COPY . .
CMD ["python", "run.py"]
