# ─────────────────────────────────────────────────────────
#  AI Face Recognition Attendance System
#  Dockerfile — Python 3.11 + dlib + face_recognition
# ─────────────────────────────────────────────────────────

FROM python:3.11-slim

# Metadata
LABEL maintainer="AI Attendance System"
LABEL version="1.0.0"
LABEL description="AI Face Recognition Attendance System"

# Set environment variables
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

# Install system dependencies required by dlib, OpenCV, and face_recognition
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    cmake \
    g++ \
    gcc \
    libboost-python-dev \
    libboost-thread-dev \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    libatlas-base-dev \
    libopenblas-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy and install Python dependencies first (layer caching)
COPY requirements.txt .
RUN pip install --upgrade pip setuptools wheel && \
    pip install dlib && \
    pip install -r requirements.txt

# Copy application code
COPY . .

# Create required directories
RUN mkdir -p images static

# Expose port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=30s --retries=3 \
    CMD curl -f http://localhost:8000/health || exit 1

# Run with uvicorn
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]
