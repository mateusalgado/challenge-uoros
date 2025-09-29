# Dockerfile for SDTI - Software-Defined Tax Intelligence

FROM python:3.11-slim

# Metadata
LABEL maintainer="SDTI Team"
LABEL description="Software-Defined Tax Intelligence Platform"
LABEL version="1.0.0"

# Environment variables
ENV PYTHONPATH=/app/src
ENV PYTHONUNBUFFERED=1
ENV SDTI_ENV=production

# Install system dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    unixodbc-dev \
    unixodbc \
    libpq-dev \
    && rm -rf /var/lib/apt/lists/*

# Create non-root user
RUN useradd --create-home --shell /bin/bash sdti

# Set working directory
WORKDIR /app

# Copy dependency files
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY src/ ./src/
COPY config/config.yaml .
COPY examples/ ./examples/

# Create necessary directories
RUN mkdir -p logs data

# Set permissions
RUN chown -R sdti:sdti /app

# Switch to non-root user
USER sdti

# Expose API port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Default command
CMD ["python", "-m", "uvicorn", "src.api.server:app", "--host", "0.0.0.0", "--port", "8000"]
