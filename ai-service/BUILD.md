# RunPod Serverless - Docker Build & Push Guide

## 🐳 Docker Image Build

### Addım 1: Docker Desktop Açın
```bash
# Windows-da Docker Desktop açın
# Və ya terminal-da yoxlayın:
docker --version
```

### Addım 2: Build Image
```bash
cd C:\Users\user\Desktop\VideoUzKoc\ai-service

# Build image
docker build -t agayevali/videouzkoc-ai:latest .
```

**Gözlənilən vaxt**: 5-10 dəqiqə (ilk dəfə)

### Addım 3: Docker Hub Login
```bash
docker login
# Username: agayevali
# Password: Docker Hub password-unuz
```

### Addım 4: Push to Docker Hub
```bash
docker push agayevali/videouzkoc-ai:latest
```

**Gözlənilən vaxt**: 3-5 dəqiqə

---

## ✅ Verification

### Check Docker Hub
```
https://hub.docker.com/r/agayevali/videouzkoc-ai
```

Image görünməlidir!

---

## 🚀 RunPod Template

### Template Settings
```
Container Image: agayevali/videouzkoc-ai:latest
Container Disk: 20 GB
Volume Size: 50 GB
Expose HTTP Ports: 8000
```

---

**İndi bu komandaları run edək!** 🚀
