# --- Builder Stage ---
FROM python:3.11-slim AS builder

WORKDIR /build

# Install compilation essentials since some dependencies might need native compilation
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .

# Install requirements to user directory
RUN pip install --no-cache-dir --user -r requirements.txt


# --- Final Runtime Stage ---
FROM python:3.11-slim AS runner

WORKDIR /app

# Install runtime utilities (curl for healthchecks)
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy installed python dependencies from builder
COPY --from=builder /root/.local /root/.local
ENV PATH=/root/.local/bin:$PATH
ENV PYTHONUNBUFFERED=1

# Pre-download the Hugging Face Embedding model during build time
# This makes container startup instant and offline-functional
RUN python -c "from sentence_transformers import SentenceTransformer; SentenceTransformer('all-MiniLM-L6-v2')"

# Copy application source code
COPY app /app/app
# Create persistent data directory
RUN mkdir -p /app/data/chroma

# Expose server port
EXPOSE 8000

# Health check to monitor backend server status
HEALTHCHECK --interval=30s --timeout=5s --start-period=5s --retries=3 \
  CMD curl -f http://localhost:8000/api/status || exit 1

# Launch FastAPI app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
