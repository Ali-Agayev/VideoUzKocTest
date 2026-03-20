# Lightweight Barebones API Dockerfile (for Render.com / Railway)
# NO AI MODELS, NO PYTORCH, NO OPENCV.
# Just FastAPI, Firebase, and system FFMPEG.

FROM python:3.10-slim

# Set working directory
WORKDIR /app

# Install system dependencies (ffmpeg is required for basic video processing)
RUN apt-get update && apt-get install -y \
    ffmpeg \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements first to leverage Docker cache
COPY requirements.txt .

# Install Python dependencies (FastAPI, Uvicorn, Firebase)
RUN pip install --no-cache-dir -r requirements.txt

# Copy the rest of the application code
COPY . .

# Expose port (Render sets PORT environment variable dynamically)
EXPOSE 8000

# Start FastAPI server
CMD uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}
