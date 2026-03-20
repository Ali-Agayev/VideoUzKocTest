import app.core.safe_printer
import asyncio
import time
import os
import sys
# Force UTF-8
sys.stdout.reconfigure(encoding='utf-8')
# torch removed - AI features disabled
from app.core.config import get_settings
from app.core.queue import queue_manager
from app.schemas.job import JobStatus
# AI Service import moved to lazy loading to prevent Render crash
# from app.services.ai_service import AIService
from app.services.storage_service import LocalStorageService
import imageio_ffmpeg as iff
import subprocess

def process_video(input_path: str, output_path: str, max_duration: int = 30) -> bool:
    try:
        ffmpeg_exe = iff.get_ffmpeg_exe()
        cmd = [
            ffmpeg_exe, "-y", "-i", input_path,
            "-t", str(max_duration),
            "-c:v", "libx264", "-preset", "ultrafast", "-crf", "23",
            "-c:a", "aac", "-b:a", "128k",
            output_path
        ]
        subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        return True
    except Exception as e:
        print(f"[ERROR] process_video failed: {e}")
        return False


settings = get_settings()

# Services
upload_storage = LocalStorageService(settings.UPLOAD_DIR)
result_storage = LocalStorageService(settings.RESULT_DIR)

# Initialize Firebase for Worker (optional - LOCAL MODE skips this)
try:
    import firebase_admin
    from firebase_admin import credentials, firestore
    if not firebase_admin._apps:
        if os.path.exists("serviceAccountKey.json"):
            cred = credentials.Certificate("serviceAccountKey.json")
            firebase_admin.initialize_app(cred)
        else:
            print("[INFO] Worker: serviceAccountKey.json not found. Running without Firebase.")
    db = firestore.client() if firebase_admin._apps else None
except Exception as e:
    print(f"[INFO] Worker: Firebase not available ({e}). Running in LOCAL MODE.")
    db = None
    # Stub firestore so references below don't crash
    class _FsStub:
        SERVER_TIMESTAMP = None
    firestore = _FsStub()

class Worker:
    def __init__(self):
        self.ai_service = None
        self.last_activity = time.time()
        self.is_running = True

    def _load_model_if_needed(self):
        """Model ykl deyils yklyir"""
        if self.ai_service is None:
            print("[INFO] [Worker] Model yuklenir (Cold Start)...")
            # Lazy import AIService only when actually needed
            from app.services.ai_service import AIService
            self.ai_service = AIService()
            print("[SUCCESS] [Worker] Model hazirdir.")
        self.last_activity = time.time()

    def _unload_model_if_idle(self):
        """Idle vaxt keibs modeli yaddadan silir"""
        if self.ai_service and (time.time() - self.last_activity > settings.IDLE_TIMEOUT):
            print(f"[INFO] [Worker] {settings.IDLE_TIMEOUT}s hereketsizlik. Model silinir (Scale-to-zero)...")
            del self.ai_service
            self.ai_service = None
            # torch.cuda removed - AI disabled
            print("[INFO] Model unloaded (AI disabled)")

    def _unload_model_force(self):
        """Force unload model immediately"""
        if self.ai_service:
            print("[INFO] [Worker] Is bitdi. Model derhal silinir...")
            del self.ai_service
            self.ai_service = None
            # torch.cuda removed - AI disabled
            import gc
            gc.collect()
            print("[SUCCESS] Model force unloaded (AI disabled)")

    def process_job(self, job_id: str):
        """Job-u emal edir"""
        print(f"[INFO] [Worker] Is goturuldu: {job_id}")
        
        # 1. Job mlumatn oxu
        job = queue_manager.get_job(job_id)
        if not job:
            print("[ERROR] Job tapilmadi Redis-de.")
            return

        # 2. Status update -> PROCESSING
        queue_manager.update_job_status(job_id, JobStatus.PROCESSING)
        
        try:
            # 3. Model Load
            self._load_model_if_needed()
            
            # 4. Fayl yollarn hazrla
            img_path = upload_storage.get_file_path(job.image_id)
            raw_vid_path = upload_storage.get_file_path(job.video_id)
            
            # 5. Video Pre-processing (API-dn bura kd)
            processed_vid_path = upload_storage.get_file_path(f"proc_{job.video_id}.mp4")
            
            # gr hl process olunmaybsa et
            if not os.path.exists(processed_vid_path):
                print("[INFO] Video trimm edilir...")
                success = process_video(raw_vid_path, processed_vid_path, max_duration=30)
                if not success:
                    raise Exception("FFmpeg processing failed")
            
            # 6. Inference
            out_filename = f"{job_id}.mp4"
            out_path = result_storage.get_file_path(out_filename)
            
            def update_progress(progress_str: str):
                queue_manager.update_job_status(job_id, JobStatus.PROCESSING)
                job = queue_manager.get_job(job_id)
                if job:
                    job.progress = progress_str
                    queue_manager.update_job_progress(job_id, progress_str)

            def store_external_id(ext_id: str):
                job = queue_manager.get_job(job_id)
                if job:
                    job.external_id = ext_id
                    queue_manager.update_job_status(job_id, JobStatus.PROCESSING) # Triggers save

            # Sync wrapper for async run_inference
            # QUALITY v8.5: Pass retargeting options to AIService
            def check_is_cancelled():
                j = queue_manager.get_job(job_id)
                return j.status == JobStatus.CANCELLED if j else False

            asyncio.run(self.ai_service.run_inference(
                img_path, 
                processed_vid_path, 
                out_path, 
                paste_back_enabled=job.paste_back, 
                manual_bbox=job.bbox, 
                src_timestamp=job.src_timestamp, 
                voice_clone=job.voice_clone, 
                eye_retargeting=True, 
                lip_retargeting=True, 
                vivid_multiplier=1.3,
                driving_multiplier=1.0,
                on_progress=update_progress,
                on_job_started=store_external_id,
                check_cancelled=check_is_cancelled
            ))
            
            # Voice Cloning Step via RunPod
            if job.voice_clone:
                print("[INFO] [Worker] Səs klonlama aktivdir. Şəkil və videodan səs çıxarılır...")
                
                # We need simple local FFmpeg to extract audio only, 
                # no heavy AI operations happen here.
                
                job_id = job.id
                src_audio = os.path.join(settings.UPLOAD_DIR, f"src_audio_{job_id}.wav")
                drv_audio = os.path.join(settings.UPLOAD_DIR, f"drv_audio_{job_id}.wav")
                cloned_audio = os.path.join(settings.UPLOAD_DIR, f"cloned_audio_{job_id}.wav")
                
                # Extract reference voice from Image/Video 1
                ffmpeg_exe = iff.get_ffmpeg_exe()
                subprocess.run([ffmpeg_exe, "-y", "-i", img_path, "-vn", "-acodec", "pcm_s16le", "-ar", "22050", "-ac", "1", src_audio], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                # Extract speech from Driving Video 2
                subprocess.run([ffmpeg_exe, "-y", "-i", processed_vid_path, "-vn", "-acodec", "pcm_s16le", "-ar", "22050", "-ac", "1", drv_audio], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                
                if os.path.exists(src_audio) and os.path.getsize(src_audio) > 1000:
                    update_progress("Səs lokal olaraq klonlanır...")
                    try:
                        # Forward to local AI Service
                        asyncio.run(self.ai_service.clone_voice(drv_audio, src_audio, cloned_audio))
                        
                        if os.path.exists(cloned_audio):
                            print(f"[INFO] [Worker] Səs klonlama uğurlu. Videoya birləşdirilir...")
                            # Final Merge (Cloned Audio + Video)
                            ffmpeg_exe = iff.get_ffmpeg_exe()
                            final_out = out_path.replace(".mp4", "_final.mp4")
                            merge_cmd = [
                                ffmpeg_exe, "-y", 
                                "-i", out_path,     # Generated Video
                                "-i", cloned_audio, # Cloned Audio
                                "-map", "0:v:0",    # Take Video from generated
                                "-map", "1:a:0",    # Take Audio from cloned
                                "-c:v", "copy", "-c:a", "aac", "-b:a", "128k", "-shortest",
                                final_out
                            ]
                            subprocess.run(merge_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                            
                            if os.path.exists(final_out):
                                os.remove(out_path)
                                os.rename(final_out, out_path)
                                print(f"[SUCCESS] [Worker] Səs klonlanmış video hazır: {out_path}")
                        else:
                            print("[ERROR] [Worker] Cloned audio faylı RunPod-dan qayıtmadı.")
                    except Exception as ve:
                        print(f"[ERROR] [Worker] RunPod səs klonlama xətası: {ve}")
                    finally:
                        # Clean temp audio
                        for f in [src_audio, drv_audio, cloned_audio]:
                            if os.path.exists(f): os.remove(f)
                else:
                    print(f"[WARNING] [Worker] Source audio ({src_audio}) tapilmadi və ya çox qısadır. Klonlama ləğv edildi.")
            
            # 7. Success
            result_url = f"/result/{job_id}"
            queue_manager.update_job_status(job_id, JobStatus.COMPLETED, result_url=result_url)
            print(f"[SUCCESS] [Worker] Is bitdi: {job_id}")

        except Exception as e:
            print(f"[ERROR] [Worker] Xeta: {e}")
            queue_manager.update_job_status(job_id, JobStatus.FAILED, error=str(e))
        
        finally:
             if job_id and job:
                # Firestore-a yaz (History ucun) - only if db is available
                if db is not None:
                    try:
                        doc_ref = db.collection('generations').document(job_id)
                        doc_ref.set({
                            'id': job_id,
                            'userId': job.user_id,
                            'status': queue_manager.get_job(job_id).status,
                            'resultUrl': queue_manager.get_job(job_id).result_url,
                            'error': queue_manager.get_job(job_id).error,
                            'qualityTip': job.quality_tip,
                            'createdAt': firestore.SERVER_TIMESTAMP,
                            'completedAt': firestore.SERVER_TIMESTAMP
                        }, merge=True)
                    except Exception as e:
                         print(f"[ERROR] Firestore history update failed: {e}")
                else:
                    print(f"[INFO] [Worker] LOCAL MODE: Skipping Firestore history write for job {job_id}")

    def run(self):
        print("[INFO] [Worker] Ise basladi (Waiting for jobs)...")
        while self.is_running:
            try:
                # Redis BLPOP with timeout allows us to check idle timeout periodically
                job_id = queue_manager.dequeue_job(timeout=5)
                
                if job_id:
                    self.process_job(job_id)
                    # Use idle timeout instead of immediate forced unload
                    print(f"[INFO] [Worker] Is bitdi: {job_id}. Model yaddasda qalir (idle timeout gozlenilir).")
                else:
                    # Timeout bitdi, i yoxdur -> Idle check
                    self._unload_model_if_idle()
                    
            except KeyboardInterrupt:
                print("\n[STOP] Worker dayandirilir...")
                self.is_running = False
            except Exception as e:
                print(f"[WARNING] Worker Loop Error: {e}")
                time.sleep(1)

if __name__ == "__main__":
    worker = Worker()
    worker.run()
