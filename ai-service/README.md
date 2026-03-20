# AI Service - RunPod Serverless

LivePortrait + OpenVoice AI service with auto-scaling GPU infrastructure.

**Docker Hub**: https://hub.docker.com/r/agayevali/videouzkoc-ai

## Architecture

```
Frontend → Main Backend → AI Service (RunPod Serverless)
                           ↓
                        0-10 GPUs (Auto-scale)
```

## Features

- ✅ Serverless auto-scaling (0-10 GPUs)
- ✅ Pay only for what you use
- ✅ LivePortrait video generation
- ✅ OpenVoice voice cloning
- ✅ Priority queue system

## Setup

See `SETUP.md` for deployment instructions.
