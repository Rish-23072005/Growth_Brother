"""
Status endpoints.
Checks processing status of jobs.
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import ProcessingJob
from app.schemas import JobStatusResponse
from app.core.logging import logger

router = APIRouter(prefix="/status", tags=["status"])


@router.get("/{job_id}", response_model=JobStatusResponse)
async def check_status(
    job_id: str,
    db: Session = Depends(get_db)
):
    """
    Check processing status of a job.
    
    Args:
        job_id: Unique job identifier
        
    Returns:
        JobStatusResponse with current status and progress
    """
    try:
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        
        if not job:
            logger.warning(f"Job not found: {job_id}")
            raise HTTPException(status_code=404, detail="Job not found")
        
        logger.info(
            "Status check",
            extra={
                "job_id": job_id,
                "status": job.status.value,
                "progress": job.progress
            }
        )
        
        return JobStatusResponse(
            job_id=job.id,
            status=job.status,
            progress=job.progress,
            file_name=job.filename,
            file_size=job.file_size,
            duration=job.duration,
            created_at=job.created_at,
            started_at=job.started_at,
            completed_at=job.completed_at,
            error_message=job.error_message
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error checking status: {str(e)}", extra={"job_id": job_id})
        raise HTTPException(status_code=500, detail="Error checking status")
