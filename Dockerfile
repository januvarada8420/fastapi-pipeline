# ============================================================
# FastAPI Backend — Dockerfile
# ============================================================

# Base image — slim Python to keep image size small
FROM python:3.12-slim

# PYTHONDONTWRITEBYTECODE=1 — prevents Python writing .pyc files (keeps image clean)
# PYTHONUNBUFFERED=1        — forces stdout/stderr straight to terminal (see logs instantly)
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1

# Set working directory inside the container
WORKDIR /app

# Copy requirements first (Docker caches this layer — faster rebuilds when only code changes)
COPY requirments.txt .

# Upgrade pip then install dependencies (--no-cache-dir keeps image size small)
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirments.txt

# Copy only the main application file (avoid copying venv, .env, __pycache__)
COPY main.py .

# Security: create a non-root user so the app does not run as root inside the container
# --create-home → create home directory
# --uid 10001   → fixed UID (not 0/root)
RUN useradd --create-home --uid 10001 appuser && chown -R appuser:appuser /app

# Switch to the non-root user for all subsequent commands
USER appuser

# Expose port 8000 so it can be accessed outside the container
EXPOSE 8000

# HEALTHCHECK — Docker periodically runs this to know if the container is healthy
# --interval=30s  → check every 30 seconds
# --timeout=5s    → fail if no response within 5 seconds
# --start-period=15s → give the app 15 seconds to start before first check
# --retries=3     → mark unhealthy after 3 consecutive failures
HEALTHCHECK --interval=30s --timeout=5s --start-period=15s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8000/')"

# Start FastAPI with uvicorn (single worker — use gunicorn in production for multi-worker)
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]
