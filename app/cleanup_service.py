"""
Automatic Video Cleanup Service
Deletes videos older than 2 days to save storage costs
"""

from apscheduler.schedulers.background import BackgroundScheduler
from datetime import datetime, timedelta
from firebase_admin import firestore, storage
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Firebase only if apps exist
import firebase_admin
if len(firebase_admin._apps) > 0:
    db = firestore.client()
    bucket = storage.bucket()
else:
    db = None
    bucket = None

# Configuration
RETENTION_DAYS = 2  # Videos older than this will be deleted

def cleanup_expired_videos():
    """
    Delete videos and jobs older than RETENTION_DAYS
    Runs daily at 3 AM
    """
    if not db or not bucket:
        logger.warning("Firebase not initialized. Cleanup task skipped.")
        return {"success": False, "error": "Firebase not initialized"}
        
    try:
        logger.info("Starting cleanup job...")
        
        # Calculate cutoff date
        cutoff_date = datetime.now() - timedelta(days=RETENTION_DAYS)
        logger.info(f"Deleting videos created before: {cutoff_date}")
        
        # Find expired jobs
        jobs_ref = db.collection('jobs')
        expired_jobs = jobs_ref.where('createdAt', '<', cutoff_date).stream()
        
        deleted_files = 0
        deleted_jobs = 0
        errors = 0
        
        for job in expired_jobs:
            job_data = job.to_dict()
            job_id = job.id
            
            try:
                # Delete from storage if result exists
                if job_data.get('resultPath'):
                    try:
                        blob = bucket.blob(job_data['resultPath'])
                        if blob.exists():
                            blob.delete()
                            deleted_files += 1
                            logger.info(f"Deleted file: {job_data['resultPath']}")
                    except Exception as e:
                        logger.error(f"Failed to delete file {job_data['resultPath']}: {e}")
                        errors += 1
                
                # Delete job from Firestore
                job.reference.delete()
                deleted_jobs += 1
                logger.info(f"Deleted job: {job_id}")
                
            except Exception as e:
                logger.error(f"Failed to process job {job_id}: {e}")
                errors += 1
        
        # Log summary
        logger.info(f"""
        Cleanup completed:
        - Jobs deleted: {deleted_jobs}
        - Files deleted: {deleted_files}
        - Errors: {errors}
        """)
        
        return {
            "success": True,
            "deleted_jobs": deleted_jobs,
            "deleted_files": deleted_files,
            "errors": errors
        }
        
    except Exception as e:
        logger.error(f"Cleanup job failed: {e}")
        return {
            "success": False,
            "error": str(e)
        }

def start_cleanup_scheduler():
    """
    Start the background scheduler for automatic cleanup
    Runs daily at 3:00 AM
    """
    scheduler = BackgroundScheduler()
    
    # Schedule cleanup job
    scheduler.add_job(
        cleanup_expired_videos,
        'cron',
        hour=3,
        minute=0,
        id='cleanup_expired_videos',
        replace_existing=True
    )
    
    scheduler.start()
    logger.info("Cleanup scheduler started - runs daily at 3:00 AM")
    
    return scheduler

# Manual cleanup endpoint (for testing)
def manual_cleanup():
    """
    Manually trigger cleanup (for testing or admin use)
    """
    logger.info("Manual cleanup triggered")
    return cleanup_expired_videos()


if __name__ == "__main__":
    # Test cleanup
    result = manual_cleanup()
    print(f"Cleanup result: {result}")
