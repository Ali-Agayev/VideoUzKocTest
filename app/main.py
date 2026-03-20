import app.core.safe_printer
# Trigger reload for robust fix
import uuid
import os
import time
import sys
# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')
from fastapi import FastAPI, UploadFile, File, Form, BackgroundTasks, HTTPException, Depends, Header
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.requests import Request
from typing import Dict, Optional, List
import shutil
import logging
import asyncio
import firebase_admin
from firebase_admin import credentials, auth, firestore
import json

# OpenAI Integration
try:
    from openai import OpenAI
    api_key = os.getenv("OPENAI_API_KEY")
    if api_key:
        openai_client = OpenAI(api_key=api_key)
        print("[INFO] OpenAI client initialized for Vision Audit.")
    else:
        openai_client = None
        print("[WARNING] OPENAI_API_KEY missing. Vision Audit disabled.")
except ImportError:
    openai_client = None
    print("[WARNING] OpenAI library not found. Skipping Vision Audit.")
except Exception as e:
    openai_client = None
    print(f"[WARNING] OpenAI init failed: {e}")

async def analyze_alignment_openai(image_path: str, video_path: str) -> str:
    """Analyze if the source image and video are compatible using GPT-4o Vision"""
    if not openai_client or not os.getenv("OPENAI_API_KEY"):
        return None
    
    try:
        import base64
        import cv2

        # 1. Prepare Source Image
        with open(image_path, "rb") as f:
            img_b64 = base64.b64encode(f.read()).decode()

        # 2. Extract first frame from video
        cap = cv2.VideoCapture(video_path)
        ret, frame = cap.read()
        cap.release()
        
        if not ret: return None
        
        _, buffer = cv2.imencode(".jpg", frame)
        vid_frame_b64 = base64.b64encode(buffer).decode()

        # 3. Call GPT-4o Vision
        prompt = """
        Analyze these two images (1: Source Face, 2: First frame of driving video). 
        
        CRITICAL CHECK 1: Is there a clear human face in Image 1?
        CRITICAL CHECK 2: Is there a clear human face in Image 2?
        If Image 1 has no face, respond ONLY with: 'ERROR: Şəkildə insan üzü tapılmadı. Zəhmət olmasa aydın bir üz şəkli yükləyin.'
        If Image 2 has no face, respond ONLY with: 'ERROR: Videoda insan üzü tapılmadı.'

        ALIGNMENT CHECK:
        Check if the head pose (angle) and facial expression are roughly compatible for AI video animation (LivePortrait).
        If they are very different (e.g. source looking left, video looking right), provide a short advisory tip in Azerbaijani.
        Example: 'Şəkildəki üz bucağı videonun başlanğıcına uyğun deyil. Daha yaxşı nəticə üçün üzünüzü bir az sola çevrilmiş şəkildən istifadə edin.'
        
        If there are no errors and they match well, just say 'SUCCESS'.
        Respond ONLY with the tip, the ERROR, or 'SUCCESS'.
        """

        response = openai_client.chat.completions.create(
            model="gpt-4o",
            messages=[
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_b64}"}},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{vid_frame_b64}"}},
                    ],
                }
            ],
            max_tokens=100,
        )
        
        result = response.choices[0].message.content.strip()
        return None if "SUCCESS" in result.upper() else result
    except Exception as e:
        print(f"[REDACTED LOG] OpenAI alignment check failed: {str(e)}")
        return None

# Initialize Firebase Admin SDK
if not firebase_admin._apps:
    # Try to load from environment variable first (for production)
    service_account_key = os.getenv('FIREBASE_SERVICE_ACCOUNT_KEY')
    
    if service_account_key:
        # Parse JSON from environment variable
        try:
            cred_dict = json.loads(service_account_key)
            cred = credentials.Certificate(cred_dict)
            print("[INFO] Firebase initialized from environment variable")
        except json.JSONDecodeError as e:
            print(f"[ERROR] Failed to parse FIREBASE_SERVICE_ACCOUNT_KEY: {e}")
            raise
    else:
        # Fallback to local file (for development)
        if os.path.exists("serviceAccountKey.json"):
            cred = credentials.Certificate("serviceAccountKey.json")
            print("[INFO] Firebase initialized from local file")
        else:
            cred = None
            print("[CRITICAL] Firebase credentials missing! The app will start but database features will fail.")
    
    if cred:
        options = {
            'storageBucket': os.getenv('FIREBASE_STORAGE_BUCKET', 'videouzkoc.firebasestorage.app')
        }
        firebase_admin.initialize_app(cred, options)

db = firestore.client() if cred else None

from app.core.config import get_settings
from app.core.queue import queue_manager
from app.schemas.job import Job, JobStatus, JobResponse
from app.services.storage_service import LocalStorageService
import threading
from app.worker import Worker
from app.cleanup_service import start_cleanup_scheduler

settings = get_settings()
app = FastAPI(title=settings.APP_NAME)

# CORS - Allow frontend domains
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "https://videouzkoc.web.app",
        "https://videouzkoc.firebaseapp.com",
        "https://videouzkoc.onrender.com",
        "https://videouzkoc-production.up.railway.app",
        "http://localhost:5173",  # Local development
        "http://localhost:3000",  # Alternative local port
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
async def health_check():
    return {"status": "ok", "message": "VideoUzKoc API is running"}

# Static Files
# app.mount("/static", StaticFiles(directory="frontend"), name="static") # Commented out for local dev or point to frontend-react/dist if built
if os.path.exists("frontend-react/dist"):
    app.mount("/static", StaticFiles(directory="frontend-react/dist"), name="static")
app.mount("/results", StaticFiles(directory=settings.RESULT_DIR), name="results")

# Services
upload_storage = LocalStorageService(settings.UPLOAD_DIR)
result_storage = LocalStorageService(settings.RESULT_DIR)

# Rate Limiter
user_requests: Dict[str, list] = {}
RATE_LIMIT_SECONDS = 60
MAX_REQUESTS_PER_MINUTE = 20

# Worker Lifecycle Management
worker_instance = None
worker_thread = None

@app.on_event("startup")
async def startup_event():
    global worker_instance, worker_thread
    print("[INFO] Starting Background Worker...")
    worker_instance = Worker()
    # Run worker in a separate thread so it doesn't block the API
    worker_thread = threading.Thread(target=worker_instance.run, daemon=True)
    worker_thread.start()
    
    # Start cleanup scheduler
    print("[INFO] Starting Cleanup Scheduler...")
    start_cleanup_scheduler()
    print("[INFO] Cleanup scheduler started - runs daily at 3:00 AM")

@app.on_event("shutdown")
async def shutdown_event():
    global worker_instance
    if worker_instance:
        print("[INFO] Stopping Background Worker...")
        worker_instance.is_running = False

async def check_rate_limit(request: Request):
    client_ip = request.client.host if request.client else "unknown"
    now = time.time()
    if client_ip not in user_requests:
        user_requests[client_ip] = []
    
    user_requests[client_ip] = [req_time for req_time in user_requests[client_ip] if now - req_time < RATE_LIMIT_SECONDS]
    
    if len(user_requests[client_ip]) >= MAX_REQUESTS_PER_MINUTE:
        raise HTTPException(status_code=429, detail="Rate limit ald.")
    
    user_requests[client_ip].append(now)

MAX_FILE_SIZE = 100 * 1024 * 1024 

async def validate_file_size(file: UploadFile):
    size = 0
    # Read in chunks to avoid loading entire file into memory
    while chunk := await file.read(1024 * 1024): # Read 1MB chunks
        size += len(chunk)
        if size > MAX_FILE_SIZE:
            raise HTTPException(status_code=413, detail="Fayl ox bykdr (Max 100MB).")
    await file.seek(0) # Reset file pointer to the beginning for subsequent reads

async def get_current_user(authorization: str = Header(None)):
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authentication credentials")
    
    token = authorization.split("Bearer ")[1]
    try:
        decoded_token = auth.verify_id_token(token)
        uid = decoded_token['uid']
        
        user_ref = db.collection('users').document(uid)
        user_doc = user_ref.get()
        
        if not user_doc.exists:
             user_ref.set({
                 'uid': uid,
                 'email': decoded_token.get('email', ''),
                 'credits': 3,
                 'createdAt': firestore.SERVER_TIMESTAMP
             })
             return {"uid": uid, "credits": 3}
        
        user_data = user_doc.to_dict()
        return user_data
        
    except Exception as e:
        logging.error(f"Authentication error: {str(e)}")
        raise HTTPException(status_code=401, detail="Invalid token")

@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    print(f"[CRITICAL ERROR] {type(exc).__name__}: {str(exc)}")
    import traceback
    traceback.print_exc()
    return JSONResponse(
        status_code=500,
        content={"detail": f"Server xətası: {str(exc)}", "type": type(exc).__name__}
    )

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    print(f"[HTTP ERROR] Status: {exc.status_code}, Detail: {exc.detail}")
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail}
    )

# The following was accidentally left with an 'if' from previous tool call
async def stream_to_disk(file: UploadFile, storage: LocalStorageService) -> str:
    """Stream file chunk by chunk to disk to save RAM and handle large mobile uploads"""
    safe_filename = file.filename.encode('ascii', 'ignore').decode('ascii')
    file_id = f"{uuid.uuid4()}_{safe_filename}"
    file_path = storage.get_file_path(file_id)
    
    # Debug logging for mobile troubleshooting
    print(f"[DEBUG] Receiving upload: {file.filename}, Type: {file.content_type}, UID: {file_id}")
    
    size = 0
    try:
        with open(file_path, "wb") as buffer:
            while chunk := await file.read(1024 * 1024): # 1MB chunks
                size += len(chunk)
                if size > MAX_FILE_SIZE:
                    raise HTTPException(status_code=413, detail=f"Fayl çox böyükdür (Max {MAX_FILE_SIZE//(1024*1024)}MB).")
                buffer.write(chunk)
    except Exception as e:
        if os.path.exists(file_path):
            os.remove(file_path)
        raise e
        
    print(f"[INFO] Upload success: {file.filename}, Size: {size} bytes")
    return file_id

# ============= HEALTH ENDPOINT =============

@app.get("/health")
async def health_check():
    """Health check endpoint for keep-alive pings"""
    return {"status": "healthy", "timestamp": time.time()}

# ============= STATIC ROUTES =============

# NOTE: The root `/` health check is already defined above at line 158.
# The old 'frontend/' static file routes were removed - they tried to serve frontend/index.html
# which does not exist in production (React app is on Firebase, not served by this API).

@app.post("/upload/image")
async def upload_image(request: Request, file: UploadFile = File(...)):
    await check_rate_limit(request)
    
    # Robust MIME type check for mobile (some send application/octet-stream)
    is_image = file.content_type.startswith("image/")
    is_video = file.content_type.startswith("video/")
    is_octet = file.content_type == "application/octet-stream"
    
    # Fallback to extension check if octet-stream
    if is_octet:
        ext = os.path.splitext(file.filename)[1].lower()
        if ext in ['.jpg', '.jpeg', '.png', '.webp', '.mp4', '.mov', '.avi']:
            is_image = True # Or just allow it
            
    if not (is_image or is_video):
        print(f"[REJECT] Invalid type: {file.content_type} for file {file.filename}")
        raise HTTPException(status_code=400, detail="Yalnız şəkil və ya video fayllar qəbul edilir.")
    
    file_id = await stream_to_disk(file, upload_storage)
    return {"image_id": file_id}

@app.post("/upload/video")
async def upload_video(request: Request, file: UploadFile = File(...)):
    await check_rate_limit(request)
    
    is_video = file.content_type.startswith("video/")
    is_octet = file.content_type == "application/octet-stream"
    
    if is_octet:
        ext = os.path.splitext(file.filename)[1].lower()
        if ext in ['.mp4', '.mov', '.avi', '.mkv', '.webm']:
            is_video = True
            
    if not is_video:
        print(f"[REJECT] Invalid video type: {file.content_type} for file {file.filename}")
        raise HTTPException(status_code=400, detail="Yalnız video fayllar qəbul edilir.")
    
    file_id = await stream_to_disk(file, upload_storage)
    return {"video_id": file_id}

@app.post("/generate", response_model=JobResponse)
async def generate(
    request: Request, 
    image_id: str, 
    video_id: str, 
    paste_back: bool = Form(False), 
    bbox: Optional[str] = Form(None), 
    src_timestamp: float = Form(0.0), 
    voice_clone: bool = Form(False),
    reference_frame_index: Optional[int] = Form(None),
    user: dict = Depends(get_current_user)
):
    await check_rate_limit(request)
    
    # Check credits
    if user.get('credits', 0) < 1:
        raise HTTPException(status_code=402, detail="Insufficient credits")

    # Parse bbox if provided
    parsed_bbox = None
    if bbox:
        try:
            import json
            parsed_bbox = json.loads(bbox) # Expects [x1, y1, x2, y2]
        except:
             print(f"[WARNING] BBox parse xetasi: {bbox}")

    try:
        from datetime import datetime, timezone
        now = datetime.now(timezone.utc)
        
        # 0. OpenAI Vision Audit (Expert Pilot) - DEACTIVATED BY USER REQUEST
        quality_tip = None
        # try:
        #     img_path = upload_storage.get_file_path(image_id)
        #     vid_path = upload_storage.get_file_path(video_id)
        #     if os.path.exists(img_path) and os.path.exists(vid_path):
        #         quality_tip = await analyze_alignment_openai(img_path, vid_path)
        #         if quality_tip:
        #             if "ERROR:" in quality_tip:
        #                 print(f"[PREVENT] Job blocked by AI Audit: {quality_tip}")
        #                 raise HTTPException(status_code=400, detail=quality_tip.replace("ERROR: ", ""))
        #             print(f"[QUALITY ALERT] Tip for job {image_id}: {quality_tip}")
        # except HTTPException:
        #     raise
        # except Exception as e:
        #     print(f"[REDACTED LOG] Vision Audit error: {str(e)}")

        # Yeni Job yaradılır
        job_id = str(uuid.uuid4())
        job = Job(
            id=job_id,
            image_id=image_id,
            video_id=video_id,
            paste_back=paste_back,
            bbox=parsed_bbox,
            src_timestamp=src_timestamp,
            voice_clone=voice_clone,
            reference_frame_index=reference_frame_index,
            user_id=user['uid'],
            quality_tip=quality_tip,
            created_at=now,
            updated_at=now
        )
        
        # Deduct credit (optimistic)
        try:
            user_ref = db.collection('users').document(user['uid'])
            user_ref.update({'credits': firestore.Increment(-1)})
        except Exception as e:
            logging.error(f"Failed to deduct credit: {str(e)}")

        # Queue-ya göndər
        queue_manager.enqueue_job(job)
        
        return {"job_id": job_id}

    except Exception as e:
        print(f"[ERROR] Generate Error: {str(e)}")
        # Manually return JSONResponse to ensure CORS headers are attached
        return JSONResponse(
            status_code=500,
            content={"detail": f"Internal Server Error: {str(e)}"},
            headers={
                "Access-Control-Allow-Origin": "*",
                "Access-Control-Allow-Methods": "*",
                "Access-Control-Allow-Headers": "*"
            }
        )

@app.get("/history")
async def get_history(user: dict = Depends(get_current_user)):
    """Fetch user's generation history from Firestore"""
    try:
        generations_ref = db.collection('generations')
        query = generations_ref.where('userId', '==', user['uid']).order_by('createdAt', direction=firestore.Query.DESCENDING).limit(50)
        docs = query.stream()
        
        history = []
        for doc in docs:
            data = doc.to_dict()
            # Convert timestamp to ISO string for JSON
            if 'createdAt' in data and data['createdAt']:
                try:
                    data['createdAt'] = data['createdAt'].isoformat()
                except:
                    pass
            if 'completedAt' in data and data['completedAt']:
                try:
                    data['completedAt'] = data['completedAt'].isoformat()
                except:
                    pass
            history.append(data)
            
        return history
    except Exception as e:
        print(f"[REDACTED LOG] History fetch error: {str(e)}")
        raise HTTPException(status_code=500, detail="Failed to fetch history")

@app.get("/status/{job_id}")
async def get_status(job_id: str):
    job = queue_manager.get_job(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job taplmad.")
    return job

@app.post("/cancel/{job_id}")
async def cancel_job(job_id: str):
    job = queue_manager.get_job(job_id)
    if not job:
        # Check Firebase just in case it escaped local queue (e.g. restart)
        try:
            db.collection("jobs").document(job_id).update({
                "status": "cancelled",
                "updatedAt": firestore.SERVER_TIMESTAMP
            })
            return {"status": "cancelled"}
        except:
            raise HTTPException(status_code=404, detail="Job tapılmadı.")
    
    # Kill on RunPod if it was handed off
    if job.external_id:
        try:
            from app.services.ai_service import ai_service
            await ai_service.cancel_on_runpod(job.external_id)
            print(f"[INFO] Cancelled RunPod job: {job.external_id}")
        except Exception as e:
            print(f"[WARN] RunPod cancel failed: {e}")

    # Update local status
    queue_manager.update_job_status(job_id, JobStatus.CANCELLED)
    
    # Update Firebase for frontend monitoring
    try:
        db.collection("jobs").document(job_id).set({
            "status": "cancelled",
            "progress": 0,
            "updatedAt": firestore.SERVER_TIMESTAMP
        }, merge=True)
    except Exception as e:
        print(f"[WARN] Firebase sync error during cancel: {e}")

    return {"status": "cancelled"}

@app.get("/result/{job_id}")
async def get_result(job_id: str):
    job = queue_manager.get_job(job_id)
    if not job or job.status != JobStatus.COMPLETED:
        raise HTTPException(status_code=404, detail="Ntic hazr deyil.")
    
    # result_url might be absolute or relative, here we serve the file
    # Assuming the result is filename in result storage
    filename = f"{job_id}.mp4"
    if not result_storage.exists(filename):
         raise HTTPException(status_code=404, detail="Fayl fiziki olaraq taplmad.")
         
    return FileResponse(result_storage.get_file_path(filename))
