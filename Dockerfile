# Multi-stage build for production-ready container
FROM python:3.11-slim as builder

# Set build arguments
ARG BUILD_DATE
ARG VCS_REF
ARG VERSION=1.0.0

# Labels for container metadata
LABEL maintainer="your.email@example.com" \
      org.label-schema.build-date=$BUILD_DATE \
      org.label-schema.name="Zero-Trust Network Mesh Analyzer" \
      org.label-schema.description="Enterprise-grade Zero-Trust Network Mesh Analyzer for Cisco environments" \
      org.label-schema.url="https://github.com/yourusername/zero-trust-network-mesh-analyzer" \
      org.label-schema.vcs-ref=$VCS_REF \
      org.label-schema.vcs-url="https://github.com/yourusername/zero-trust-network-mesh-analyzer" \
      org.label-schema.vendor="Your Organization" \
      org.label-schema.version=$VERSION \
      org.label-schema.schema-version="1.0"

# Install system dependencies for building
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    g++ \
    libpcap-dev \
    libssl-dev \
    libffi-dev \
    libpq-dev \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements first for better caching
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip setuptools wheel && \
    pip wheel --no-cache-dir --no-deps --wheel-dir /app/wheels -r requirements.txt

# Production stage
FROM python:3.11-slim

# Install runtime dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    libpcap0.8 \
    libssl3 \
    libpq5 \
    tcpdump \
    net-tools \
    iputils-ping \
    traceroute \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN groupadd -r ztna && useradd -r -g ztna -d /app -s /sbin/nologin ztna

# Set working directory
WORKDIR /app

# Copy wheels from builder
COPY --from=builder /app/wheels /wheels
COPY --from=builder /app/requirements.txt .

# Install Python packages
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir --no-index --find-links=/wheels -r requirements.txt && \
    rm -rf /wheels

# Copy application code
COPY --chown=ztna:ztna . /app

# Install the package
RUN pip install --no-cache-dir -e .

# Security: Set appropriate permissions
RUN chmod -R 755 /app && \
    find /app -type d -exec chmod 755 {} \; && \
    find /app -type f -exec chmod 644 {} \;

# Create necessary directories
RUN mkdir -p /app/logs /app/data /app/tmp && \
    chown -R ztna:ztna /app/logs /app/data /app/tmp

# Switch to non-root user
USER ztna

# Environment variables
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONPATH=/app/src:$PYTHONPATH \
    LOG_LEVEL=INFO \
    API_HOST=0.0.0.0 \
    API_PORT=8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:${API_PORT}/health || exit 1

# Expose ports
EXPOSE 8000 9090 6379

# Default command
CMD ["uvicorn", "zero_trust_analyzer.api.server:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "4"]