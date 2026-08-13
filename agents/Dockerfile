FROM python:3.14-slim AS builder

WORKDIR /build
COPY pyproject.toml ./
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir --target=/build/deps .

FROM python:3.14-slim

RUN groupadd --gid 1000 appuser && useradd --uid 1000 --gid appuser --shell /bin/bash --create-home appuser

WORKDIR /app
COPY --from=builder /build/deps /usr/local/lib/python3.12/site-packages
COPY src ./src

ENV PYTHONPATH=/app/src \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1

USER appuser

# No EXPOSE / HEALTHCHECK — this is a Service Bus queue consumer with no
# HTTP server (see worker.py and container-apps.bicep agentsApp, which
# deliberately omits ingress and probes for the same reason).
CMD ["python", "-m", "worker"]
