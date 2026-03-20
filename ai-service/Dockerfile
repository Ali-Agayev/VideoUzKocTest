# Production Dockerfile for RunPod Serverless
# Minimal image with only RunPod handler

FROM pytorch/pytorch:2.1.0-cuda11.8-cudnn8-runtime

WORKDIR /app

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy handler
COPY handler.py .

# Expose port (RunPod handles this automatically)
EXPOSE 8000

# Run handler
CMD ["python", "handler.py"]
