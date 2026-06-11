# =============================================================================
# Stage 1: Builder — install Python dependencies
# =============================================================================
FROM python:3.11-slim AS builder

WORKDIR /build

# Install build deps
RUN apt-get update && apt-get install -y --no-install-recommends gcc && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --upgrade pip && \
    pip install --prefix=/install --no-cache-dir -r requirements.txt

# =============================================================================
# Stage 2: Runtime — lean production image
# =============================================================================
FROM python:3.11-slim AS runtime

LABEL org.opencontainers.image.title="AI Fraud Detection Risk Engine"
LABEL org.opencontainers.image.description="FastAPI REST API for real-time transaction fraud scoring"
LABEL org.opencontainers.image.source="https://github.com/your-username/ai-fraud-detection-system"

WORKDIR /app

# Copy installed packages from builder
COPY --from=builder /install /usr/local

# Copy application source (data/models not included — mount at runtime)
COPY app/       ./app/
COPY src/       ./src/
COPY scripts/   ./scripts/
COPY main.py    ./main.py

# Create directories that the app will write to at runtime
RUN mkdir -p reports models data/raw

# Non-root user for security
RUN addgroup --gid 1001 appgroup && \
    adduser --uid 1001 --gid 1001 --no-create-home --disabled-password appuser && \
    chown -R appuser:appgroup /app
USER appuser

# Expose the FastAPI port
EXPOSE 8000

# Health check — the /health endpoint is safe to poll without a model loaded
HEALTHCHECK --interval=30s --timeout=5s --start-period=10s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/health')"

# Start the server using the production bootstrap script
CMD ["bash", "scripts/start_backend_prod.sh"]
