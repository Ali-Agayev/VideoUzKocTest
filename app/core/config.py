from pydantic_settings import BaseSettings
from functools import lru_cache

class Settings(BaseSettings):
    APP_NAME: str = "VideoUzKoc API"
    REDIS_URL: str = "redis://localhost:6379/0"
    
    # Path settings
    UPLOAD_DIR: str = "storage/uploads"
    RESULT_DIR: str = "storage/results"
    
    # Worker settings
    IDLE_TIMEOUT: int = 300  # 5 minutes idle shutdown
    
    class Config:
        env_file = ".env"
        extra = "ignore"

@lru_cache()
def get_settings():
    return Settings()
