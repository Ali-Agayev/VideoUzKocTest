# Docker Build və Deploy Təlimatı

## Addım 1: Docker Desktop Quraşdırın

1. https://www.docker.com/products/docker-desktop yükləyin
2. Quraşdırın və restart edin
3. Docker Desktop açın

## Addım 2: Docker Image Build

```bash
cd ai-service
docker build -t agayevali/videouzkoc-ai:v2 .
```

## Addım 3: Docker Hub Login

```bash
docker login
```

Username: `agayevali`  
Password: Docker Hub password

## Addım 4: Push to Docker Hub

```bash
docker push agayevali/videouzkoc-ai:v2
```

## Addım 5: RunPod Endpoint Yeniləmək

### Variant A: Yeni Endpoint Yaratmaq
1. RunPod Dashboard → New Endpoint
2. Container Image: `agayevali/videouzkoc-ai:v2`
3. Handler: `handler.handler`
4. GPU: 24 GB
5. Deploy

### Variant B: Mövcud Endpoint-i Silmək və Yenisini Yaratmaq
1. `subsequent_tomato_puma` endpoint-i silin
2. Yeni endpoint yaradın (Variant A)

## Addım 6: Test

```bash
python test_runpod_run.py
```

## Addım 7: Render Yeniləmək

Render Environment Variables:
- `RUNPOD_ENDPOINT_ID` = yeni endpoint ID
- Save və restart

## Gözlənilən Nəticə

✅ Docker image build olur  
✅ Image Docker Hub-da görünür  
✅ RunPod endpoint işləyir  
✅ Test cavab qaytarır
