# RunPod Dockerfile (Root Level)
# v11.10.0 - ULTIMATE IMPORT FIX
# Forces mandatory rebuild of all layers

FROM pytorch/pytorch:2.1.0-cuda11.8-cudnn8-runtime

# Force cache break
ENV REBUILD_VERSION="v11.10.0-final"
ENV DEBIAN_FRONTEND=noninteractive

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y libgl1-mesa-glx libglib2.0-0 ffmpeg && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY ai-service/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy everything from root
COPY . .

# Explicitly copy liveportrait_lib to root for easier pathing
RUN cp -r app/utils/liveportrait_src /app/liveportrait_lib || true

# Add __init__.py files everywhere to be safe
RUN find /app -type d -exec touch {}/__init__.py \;

# Set PYTHONPATH
ENV PYTHONPATH="${PYTHONPATH}:/app:/app/app:/app/liveportrait_lib"

# Run handler
CMD [ "python3", "-u", "handler.py" ]
