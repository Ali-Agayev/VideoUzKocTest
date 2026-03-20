# RunPod Serverless Setup Guide

## 🚀 Addım 1: RunPod Account

### 1.1 Qeydiyyat
```bash
1. https://runpod.io-ya gedin
2. "Sign Up" düyməsinə basın
3. Google ilə daxil olun
4. Email təsdiq edin
```

### 1.2 Billing Setup
```bash
1. Settings → Billing
2. "Add Credit Card"
3. Minimum $10 əlavə edin
```

---

## 🐳 Addım 2: Docker Image Hazırlayın

### 2.1 Docker Hub Account
```bash
1. https://hub.docker.com-a gedin
2. Account yaradın
3. Repository yaradın: "videouzkoc-ai"
```

### 2.2 Build və Push
```bash
# Local kompüterdə
cd ai-service

# Docker image build et
docker build -t YOUR_DOCKERHUB_USERNAME/videouzkoc-ai:latest .

# Docker Hub-a push et
docker login
docker push YOUR_DOCKERHUB_USERNAME/videouzkoc-ai:latest
```

---

## ⚙️ Addım 3: RunPod Template Yaradın

### 3.1 Template Settings
```bash
1. RunPod Dashboard → Templates → New Template
2. Template Name: VideoUzKoc-AI
3. Container Image: YOUR_DOCKERHUB_USERNAME/videouzkoc-ai:latest
4. Container Disk: 20 GB
5. Volume Path: /app/models
6. Volume Size: 50 GB (models üçün)
7. Expose HTTP Ports: 8000
8. Environment Variables:
   - PYTHONUNBUFFERED=1
   - CUDA_VISIBLE_DEVICES=0
```

---

## 🎯 Addım 4: Serverless Endpoint Yaradın

### 4.1 Create Endpoint
```bash
1. RunPod Dashboard → Serverless → Endpoints
2. "New Endpoint" düyməsinə basın
3. Name: videouzkoc-ai-production
4. Select Template: VideoUzKoc-AI
5. GPU Types: RTX 3090, RTX 4090 (seçin)
```

### 4.2 Auto-Scaling Config
```json
{
  "workers_min": 0,
  "workers_max": 10,
  "gpu_ids": "RTX 3090,RTX 4090",
  "idle_timeout": 60,
  "execution_timeout": 300,
  "scale_up_delay": 5
}
```

**İzah:**
- `workers_min: 0` → Heç kim yoxdursa 0 GPU (heç nə ödəmirsən)
- `workers_max: 10` → Maksimum 10 GPU paralel
- `idle_timeout: 60` → 60 saniyə boş qalsa GPU bağlanır
- `scale_up_delay: 5` → 5 saniyə gözlə, sonra yeni GPU aç

### 4.3 Get API Key
```bash
1. Settings → API Keys
2. "Create API Key"
3. Copy API Key (saxlayın!)
4. Copy Endpoint ID (saxlayın!)
```

---

## 🔗 Addım 5: Backend Integration

### 5.1 Environment Variables (Main Backend)
```bash
# .env faylına əlavə edin
RUNPOD_API_KEY=your_api_key_here
RUNPOD_ENDPOINT_ID=your_endpoint_id_here
```

### 5.2 Test Request
```python
import requests
import base64

# Image və video-nu base64-ə çevir
with open("test_image.jpg", "rb") as f:
    image_b64 = base64.b64encode(f.read()).decode()

with open("test_video.mp4", "rb") as f:
    video_b64 = base64.b64encode(f.read()).decode()

# RunPod API request
response = requests.post(
    f"https://api.runpod.ai/v2/{RUNPOD_ENDPOINT_ID}/run",
    headers={
        "Authorization": f"Bearer {RUNPOD_API_KEY}"
    },
    json={
        "input": {
            "task": "generate_video",
            "image": image_b64,
            "video": video_b64
        }
    }
)

print(response.json())
```

---

## 💰 Qiymət Hesablama

### Serverless Pricing
```
RTX 3090 (24GB): $0.34/saat
RTX 4090 (24GB): $0.69/saat

Yalnız işlədikdə ödəyirsən!

Misal:
- 100 video/gün × 30 saniyə = 50 dəqiqə/gün
- 50 dəq × 30 gün = 1500 dəq = 25 saat/ay
- 25 saat × $0.34 = $8.5/ay ✅
```

### Auto-Scale Misal
```
1 user  → 1 GPU  → $0.34/saat
5 users → 5 GPU  → $1.70/saat (paralel)
0 users → 0 GPU  → $0/saat ✅
```

---

## 🧪 Test

### Test Endpoint
```bash
curl -X POST https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/run \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{
    "input": {
      "task": "generate_video",
      "image": "base64_encoded_image",
      "video": "base64_encoded_video"
    }
  }'
```

### Expected Response
```json
{
  "id": "job-123456",
  "status": "IN_QUEUE"
}
```

### Check Status
```bash
curl https://api.runpod.ai/v2/YOUR_ENDPOINT_ID/status/job-123456 \
  -H "Authorization: Bearer YOUR_API_KEY"
```

---

## ✅ Checklist

- [ ] RunPod account yaradıldı
- [ ] Credit card əlavə edildi ($10)
- [ ] Docker Hub account yaradıldı
- [ ] Docker image build edildi
- [ ] Docker image push edildi
- [ ] RunPod template yaradıldı
- [ ] Serverless endpoint yaradıldı
- [ ] API key alındı
- [ ] Backend-ə environment variables əlavə edildi
- [ ] Test request göndərildi

---

**Növbəti addım: Backend integration code yazaq!** 🚀
