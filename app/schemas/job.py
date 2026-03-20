from datetime import datetime, timezone
from enum import Enum
from typing import Optional
from pydantic import BaseModel, ConfigDict

class JobStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"

class JobBase(BaseModel):
    image_id: str
    video_id: str
    paste_back: bool = False
    bbox: Optional[list] = None
    src_timestamp: Optional[float] = 0.0
    voice_clone: bool = False
    user_id: Optional[str] = None

class JobCreate(JobBase):
    pass

class Job(JobBase):
    id: str
    status: JobStatus = JobStatus.PENDING
    result_url: Optional[str] = None
    processed_video_id: Optional[str] = None
    external_id: Optional[str] = None
    progress: Optional[str] = None
    quality_tip: Optional[str] = None
    error: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    # Konfiqurasiya: glck Firestore inteqrasiyas n datetime-lar rahatladrr
    model_config = ConfigDict(from_attributes=True)

    def update_timestamp(self):
        self.updated_at = datetime.now(timezone.utc)

class JobResponse(BaseModel):
    job_id: str
