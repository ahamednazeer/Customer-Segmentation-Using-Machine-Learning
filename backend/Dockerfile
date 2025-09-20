# syntax=docker/dockerfile:1
FROM python:3.11-slim

# Set working directory
WORKDIR /app

# Install system dependencies with platform-specific optimizations
RUN apt-get update && apt-get install -y \
    gcc \
    g++ \
    build-essential \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy requirements first for better caching
COPY pyproject.toml ./

# Install Python dependencies (just the dependencies, not the package itself yet)
RUN pip install --no-cache-dir --upgrade pip

# Copy application code
COPY src/ ./src/

# Now install the package in editable mode
RUN pip install --no-cache-dir -e .

# Create non-root user for security
RUN groupadd -r appuser && useradd -r -g appuser appuser

# Create necessary directories and set permissions
RUN mkdir -p data uploads exports && \
    chown -R appuser:appuser /app

# Switch to non-root user
USER appuser

# Set environment variables
ENV PYTHONPATH=/app
ENV CS_DB_URL=sqlite:///./data/app.db
ENV CS_UPLOAD_DIR=./uploads
ENV CS_EXPORT_DIR=./exports

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=30s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# Run the application
CMD ["python", "-m", "src.app"]