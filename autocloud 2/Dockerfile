# ── Builder stage ──────────────────────────────────────────────────────────────
FROM python:3.12-slim AS builder

WORKDIR /build

# Install build deps
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential libpq-dev curl && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir --prefix=/install -r requirements.txt

# ── Runtime stage ──────────────────────────────────────────────────────────────
FROM python:3.12-slim AS runtime

# Security: non-root user (NIST AC-6)
RUN addgroup --system autocloud && adduser --system --ingroup autocloud autocloud

WORKDIR /app
RUN pip install --no-cache-dir setuptools
# Copy installed packages
COPY --from=builder /install /usr/local

# Copy app source
COPY --chown=autocloud:autocloud . .

# Terraform binary (for terraform engine)
RUN apt-get update && apt-get install -y curl unzip \


&& curl -sSL https://releases.hashicorp.com/terraform/1.9.0/terraform_1.9.0_linux_amd64.zip \
    -o /tmp/tf.zip && \
    apt-get update && apt-get install -y unzip && \
    unzip /tmp/tf.zip -d /usr/local/bin && \
    rm /tmp/tf.zip && apt-get remove -y unzip && \
    rm -rf /var/lib/apt/lists/*

USER autocloud

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=10s --retries=3 \
    CMD curl -f http://localhost:8000/healthz || exit 1

CMD ["gunicorn", "app.main:app", \
     "-k", "uvicorn.workers.UvicornWorker", \
     "--workers", "4", \
     "--bind", "0.0.0.0:8000", \
     "--timeout", "120", \
     "--graceful-timeout", "30", \
     "--access-logfile", "-", \
     "--error-logfile", "-"]
