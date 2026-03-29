"""
Upload endpoints.
Handles file uploads and initial processing.
"""
from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from sqlalchemy.orm import Session
from uuid import uuid4
from app.db import get_db
from app.models import ProcessingJob, ContentType, JobStatus
from app.schemas import UploadResponse
from app.utils import save_upload_file, is_video_file, is_audio_file
from app.tasks import process_content_task
from app.core.logging import logger

router = APIRouter(prefix="/uploads", tags=["uploads"])


@router.post("/", response_model=UploadResponse)
async def upload_file(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):
    """
    Upload media file (video or audio) for processing.
    
    Accepted formats:
    - Video: .mp4, .webm, .avi, .mov
    - Audio: .mp3, .wav, .aac, .flac
    
    Returns:
        UploadResponse with job_id and status
    """
    try:
        # Generate job ID
        job_id = str(uuid4())
        
        # Validate and save file
        file_path, file_size = await save_upload_file(file, job_id)
        
        # Determine content type
        if is_video_file(file.filename):
            content_type = ContentType.VIDEO
        elif is_audio_file(file.filename):
            content_type = ContentType.AUDIO
        else:
            raise ValueError(f"Unsupported file type: {file.filename}")
        
        # Create job record
        job = ProcessingJob(
            id=job_id,
            filename=file.filename,
            file_path=file_path,
            file_size=file_size,
            content_type=content_type,
            status=JobStatus.PENDING
        )
        
        db.add(job)
        db.commit()
        db.refresh(job)
        
        # Start background processing
        process_content_task.delay(job_id, file_path, content_type.value)
        
        logger.info(
            "File uploaded successfully",
            extra={
                "job_id": job_id,
                "filename": file.filename,
                "size": file_size,
                "content_type": content_type.value
            }
        )
        
        return UploadResponse(
            job_id=job_id,
            status=JobStatus.PENDING,
            file_name=file.filename,
            file_size=file_size,
            created_at=job.created_at
        )
    
    except ValueError as e:
        logger.error(f"Upload validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail="Error uploading file")
