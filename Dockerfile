FROM python:3.12-slim

# Keep Python lean and unbuffered so logs stream to the container runtime.
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# Put a TLS-terminating reverse proxy (Caddy/nginx) in front of this port.
EXPOSE 8080

# One worker: the SQLite store, in-memory sessions, presence, and settings
# cache all assume a single process. Scale by partitioning if ever needed.
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8080", "--workers", "1"]
