FROM python:3.15.3-slim-bookworm@sha256:703fe652e2a2e47adbeaad9e7513221004a80f013c7c2e01a5ddccf2854c43cc

LABEL org.opencontainers.image.source="https://github.com/pulsecrawl/PulseCrawl" \
      org.opencontainers.image.description="PulseCrawl local workspace scheduler" \
      org.opencontainers.image.licenses="AGPL-3.0-only"

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /opt/pulsecrawl
COPY . /opt/pulsecrawl/package
RUN python -m pip install --no-cache-dir --upgrade "pip==26.2.1" \
    && python -m pip install --no-cache-dir \
      --constraint /opt/pulsecrawl/package/requirements-workspace.txt \
      '/opt/pulsecrawl/package[workspace]'

RUN useradd --create-home --uid 10001 pulsecrawl \
    && mkdir -p /workspace \
    && chown pulsecrawl:pulsecrawl /workspace
USER pulsecrawl

ENTRYPOINT ["pulsecrawl"]
CMD ["--workspace", "/workspace", "schedule", "start"]
