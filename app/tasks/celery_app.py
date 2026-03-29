"""
Celery configuration and task queue setup.
Handles background job processing.
"""
from celery import Celery
from app.core.config import get_settings

settings = get_settings()

# Initialize Celery
celery_app = Celery(
    "content_repurposing",
    broker=settings.celery_broker_url,
    backend=settings.celery_result_backend
)

# Celery configuration
celery_app.conf.update(
    task_serializer="json",
    accept_content=["json"],
    result_serializer="json",
    timezone="UTC",
    enable_utc=True,
    task_track_started=True,
    task_time_limit=settings.processing_timeout,
    task_soft_time_limit=settings.processing_timeout - 60,
    worker_prefetch_multiplier=4,
    worker_max_tasks_per_child=1000,
)


@celery_app.task(bind=True, max_retries=settings.max_retries)
def process_content_task(
    self,
    job_id: str,
    file_path: str,
    content_type: str
) -> dict:
    """
    Background task to process uploaded content.
    
    Args:
        job_id: Unique job identifier
        file_path: Path to uploaded file
        content_type: Type of content (video/audio)
        
    Returns:
        Dict with processing results
    """
    from app.db import SessionLocal
    from app.models import ProcessingJob, JobStatus
    from app.utils import extract_audio_from_video, get_media_duration
    from app.services import TranscriptionService
    from app.core.logging import logger
    
    db = SessionLocal()
    
    try:
        logger.info("Starting content processing task", extra={"job_id": job_id})
        
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if not job:
            raise ValueError(f"Job not found: {job_id}")
        
        # Update status to processing
        job.status = JobStatus.PROCESSING
        job.started_at = __import__('datetime').datetime.utcnow()
        db.commit()
        
        # Step 1: Extract audio if video
        audio_path = file_path
        if content_type == "video":
            logger.info("Extracting audio from video", extra={"job_id": job_id})
            audio_path = extract_audio_from_video(file_path)
            job.progress = 20
            db.commit()
        
        # Step 2: Get media duration
        logger.info("Getting media duration", extra={"job_id": job_id})
        duration = get_media_duration(audio_path)
        job.duration = duration
        job.progress = 30
        db.commit()
        
        # Step 3: Transcribe
        logger.info("Transcribing audio", extra={"job_id": job_id})
        transcript = __import__('asyncio').run(
            TranscriptionService.transcribe_audio(audio_path, job_id, db)
        )
        job.progress = 70
        db.commit()
        
        # Update final status
        job.status = JobStatus.COMPLETED
        job.completed_at = __import__('datetime').datetime.utcnow()
        job.progress = 100
        db.commit()
        
        logger.info(
            "Content processing completed",
            extra={"job_id": job_id, "transcript_id": transcript.id}
        )
        
        return {
            "job_id": job_id,
            "status": "completed",
            "transcript_id": transcript.id,
            "duration": duration
        }
    
    except Exception as e:
        logger.error(
            f"Error processing content: {str(e)}",
            extra={"job_id": job_id, "attempt": self.request.retries}
        )
        
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if job:
            if self.request.retries < self.max_retries:
                job.progress = 0
                db.commit()
                db.close()
                raise self.retry(exc=e, countdown=settings.retry_delay)
            else:
                job.status = JobStatus.FAILED
                job.error_message = str(e)
                db.commit()
        
        raise
    
    finally:
        db.close()


@celery_app.task(bind=True, max_retries=settings.max_retries)
def extract_clips_task(
    self,
    job_id: str,
    clip_ids: list,
    video_path: str
) -> dict:
    """
    Background task to extract video clips.
    
    Args:
        job_id: Job identifier
        clip_ids: List of clip IDs to extract
        video_path: Path to source video
        
    Returns:
        Dict with extraction results
    """
    from app.db import SessionLocal
    from app.models import Clip
    from app.utils import extract_video_clip
    from app.core.logging import logger
    from pathlib import Path
    
    db = SessionLocal()
    
    try:
        logger.info(
            "Starting clip extraction",
            extra={"job_id": job_id, "clip_count": len(clip_ids)}
        )
        
        extracted_paths = []
        
        for idx, clip_id in enumerate(clip_ids):
            clip = db.query(Clip).filter(Clip.id == clip_id).first()
            if not clip:
                logger.warning(f"Clip not found: {clip_id}")
                continue
            
            try:
                # Generate output path
                output_dir = Path(settings.upload_dir) / job_id / "clips"
                output_dir.mkdir(parents=True, exist_ok=True)
                output_path = output_dir / f"clip_{clip.id}.mp4"
                
                # Extract clip
                logger.info("Extracting clip", extra={"clip_id": clip_id})
                extract_video_clip(
                    video_path,
                    str(output_path),
                    clip.start_time,
                    clip.duration,
                    quality="high"
                )
                
                # Update clip status
                clip.extracted_file_path = str(output_path)
                clip.extraction_status = "completed"
                extracted_paths.append(str(output_path))
                
            except Exception as e:
                logger.error(
                    f"Error extracting clip: {str(e)}",
                    extra={"clip_id": clip_id}
                )
                clip.extraction_status = "failed"
            
            finally:
                db.commit()
                progress = int((idx + 1) / len(clip_ids) * 100)
        
        logger.info(
            "Clip extraction completed",
            extra={"job_id": job_id, "extracted": len(extracted_paths)}
        )
        
        return {
            "job_id": job_id,
            "extracted_count": len(extracted_paths),
            "paths": extracted_paths
        }
    
    except Exception as e:
        logger.error(
            f"Clip extraction failed: {str(e)}",
            extra={"job_id": job_id}
        )
        
        if self.request.retries < self.max_retries:
            db.close()
            raise self.retry(exc=e, countdown=settings.retry_delay)
        raise
    
    finally:
        db.close()
