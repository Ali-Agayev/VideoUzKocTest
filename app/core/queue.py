import json
try:
    import redis
    REDIS_AVAILABLE = True
except ImportError:
    REDIS_AVAILABLE = False
    redis = None
import os
import glob
import time
import sys
# Force UTF-8 encoding for Windows console
sys.stdout.reconfigure(encoding='utf-8')

from datetime import datetime, timezone
from typing import Optional
from app.core.config import get_settings
from app.schemas.job import Job, JobStatus

settings = get_settings()

class QueueManager:
    def __init__(self):
        self.mode = "redis"
        self.queue_dir = "storage/queue"
        self.job_store_dir = "storage/jobs"
        
        # Ensure directories exist for file mode
        os.makedirs(self.queue_dir, exist_ok=True)
        os.makedirs(self.job_store_dir, exist_ok=True)

        if not REDIS_AVAILABLE:
            self.mode = "file"
            print("[WARNING] Redis not installed. Using File-based Queue mode.")
            return

        # Force File mode on Render if REDIS_URL is default/localhost
        # This prevents connection timeouts calling localhost on a cloud container
        if os.getenv('RENDER') or "localhost" in settings.REDIS_URL:
             self.mode = "file"
             print("[INFO] Render/Localhost detected. Forcing File-based Queue mode.")
             return

        try:
            # Redis connection attempt
            self.redis = redis.from_url(settings.REDIS_URL, decode_responses=True, socket_connect_timeout=1)
            self.redis.ping()
            self.queue_key = "video_jobs_queue"
            self.job_prefix = "job:"
            print("[INFO] Redis connection successful.")
        except (redis.exceptions.ConnectionError, redis.exceptions.TimeoutError, Exception) as e:
            self.mode = "file"
            print(f"[WARNING] Redis connection failed ({str(e)}). Switching to File-based Queue mode.")

    def enqueue_job(self, job: Job):
        """Job-u nvbey lav edir"""
        job_data = job.model_dump_json()
        
        if self.mode == "redis":
            self.redis.set(f"{self.job_prefix}{job.id}", job_data)
            self.redis.rpush(self.queue_key, job.id)
        else:
            # File mode: Save job data and creating a queue file
            # 1. Save Job Data
            with open(os.path.join(self.job_store_dir, f"{job.id}.json"), "w", encoding='utf-8') as f:
                f.write(job_data)
            
            # 2. Add to Queue (filename allows sorting by time)
            # Format: timestamp_jobid.task
            timestamp = int(time.time() * 1000)
            with open(os.path.join(self.queue_dir, f"{timestamp}_{job.id}.task"), "w", encoding='utf-8') as f:
                f.write(job.id)

    def get_job(self, job_id: str) -> Optional[Job]:
        """Job statusunu oxuyur"""
        if self.mode == "redis":
            data = self.redis.get(f"{self.job_prefix}{job_id}")
            if data:
                return Job.model_validate_json(data)
            return None
        else:
            # File mode
            path = os.path.join(self.job_store_dir, f"{job_id}.json")
            if os.path.exists(path):
                with open(path, "r", encoding='utf-8') as f:
                    data = f.read()
                return Job.model_validate_json(data)
            return None

    def update_job_status(self, job_id: str, status: JobStatus, result_url: str = None, error: str = None):
        """Job statusunu yenilyir"""
        job = self.get_job(job_id)
        if job:
            job.status = status
            if result_url:
                job.result_url = result_url
            if error:
                job.error = error
            job.update_timestamp()
            
            # Save updated job
            job_data = job.model_dump_json()
            if self.mode == "redis":
                self.redis.set(f"{self.job_prefix}{job_id}", job_data)
            else:
                with open(os.path.join(self.job_store_dir, f"{job_id}.json"), "w", encoding='utf-8') as f:
                    f.write(job_data)
            return job
        return None

    def update_job_progress(self, job_id: str, progress: str):
        """Job-un progressini (kadr sayini) yenileyir"""
        job = self.get_job(job_id)
        if job:
            job.progress = progress
            job_data = job.model_dump_json()
            if self.mode == "redis":
                self.redis.set(f"{self.job_prefix}{job_id}", job_data)
            else:
                with open(os.path.join(self.job_store_dir, f"{job_id}.json"), "w", encoding='utf-8') as f:
                    f.write(job_data)
            return job
        return None

    def dequeue_job(self, timeout=0) -> Optional[str]:
        """Nvbdn i gtrr"""
        if self.mode == "redis":
            item = self.redis.blpop(self.queue_key, timeout=timeout)
            if item:
                return item[1]
            return None
        else:
            # File mode: polling
            # Simulate blocking with loop if timeout > 0
            start_time = time.time()
            while True:
                files = sorted(glob.glob(os.path.join(self.queue_dir, "*.task")))
                if files:
                    task_file = files[0] # Oldest
                    try:
                        with open(task_file, "r") as f:
                            job_id = f.read().strip()
                        os.remove(task_file) # Remove from queue
                        return job_id
                    except:
                        pass # File might be locked or gone
                
                if timeout == 0:
                    break
                
                if (time.time() - start_time) > timeout:
                    break
                
                time.sleep(1) # Wait a bit before retry in polling
            return None

# Global instance
queue_manager = QueueManager()
