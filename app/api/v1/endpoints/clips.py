"""
Clip endpoints.
Detects key moments and generates clip suggestions.
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import ProcessingJob, Transcript, Clip
from app.schemas import (
    MomentsDetectionRequest,
    MomentsDetectionResponse,
    ClipMetadata,
    ClipsGenerationRequest,
    ClipsGenerationResponse,
    ClipExtractionRequest,
    ClipExtractionResponse
)
from app.services import AnalysisService
from app.tasks import extract_clips_task
from app.core.logging import logger

router = APIRouter(prefix="/clips", tags=["clips"])


@router.post("/detect-moments/{job_id}", response_model=MomentsDetectionResponse)
async def detect_key_moments(
    job_id: str,
    request: MomentsDetectionRequest,
    db: Session = Depends(get_db)
):
    """
    Detect key moments using AI analysis.
    
    Args:
        job_id: Unique job identifier
        request: Detection parameters
        
    Returns:
        List of detected moments as clips
    """
    try:
        # Verify job and transcript exist
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not available")
        
        # Detect moments
        moments = await AnalysisService.detect_key_moments(
            transcript=transcript,
            job_id=job_id,
            db=db,
            min_score=request.min_score,
            max_moments=request.max_moments
        )
        
        # Convert to response format
        clip_list = [
            ClipMetadata(
                id=clip.id,
                start_time=clip.start_time,
                end_time=clip.end_time,
                duration=clip.duration,
                title=clip.title,
                hook=clip.hook,
                description=clip.description,
                engagement_score=clip.engagement_score,
                originality_score=clip.originality_score,
                keywords=clip.keywords,
                platform=clip.platform,
                extraction_status=clip.extraction_status,
                created_at=clip.created_at
            )
            for clip in moments
        ]
        
        logger.info(
            "Key moments detected",
            extra={"job_id": job_id, "count": len(clip_list)}
        )
        
        return MomentsDetectionResponse(
            job_id=job_id,
            total_moments=len(clip_list),
            moments=clip_list,
            created_at=__import__('datetime').datetime.utcnow()
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error detecting moments: {str(e)}",
            extra={"job_id": job_id}
        )
        raise HTTPException(status_code=500, detail="Error detecting moments")


@router.post("/generate/{job_id}", response_model=ClipsGenerationResponse)
async def generate_clips(
    job_id: str,
    request: ClipsGenerationRequest,
    db: Session = Depends(get_db)
):
    """
    Generate platform-specific clip suggestions.
    
    Args:
        job_id: Unique job identifier
        request: Generation parameters
        
    Returns:
        List of clip suggestions
    """
    try:
        # Verify transcript exists
        transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        # Generate suggestions
        suggestions = await AnalysisService.generate_clip_suggestions(
            transcript=transcript,
            job_id=job_id,
            platform=request.platform,
            count=request.count
        )
        
        logger.info(
            "Clips generated",
            extra={
                "job_id": job_id,
                "platform": request.platform,
                "count": len(suggestions)
            }
        )
        
        return ClipsGenerationResponse(
            job_id=job_id,
            clips=suggestions,
            total_clips=len(suggestions)
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error generating clips: {str(e)}",
            extra={"job_id": job_id}
        )
        raise HTTPException(status_code=500, detail="Error generating clips")


@router.post("/extract/{job_id}", response_model=ClipExtractionResponse)
async def extract_clips(
    job_id: str,
    request: ClipExtractionRequest,
    db: Session = Depends(get_db)
):
    """
    Extract actual video clips.
    
    Args:
        job_id: Unique job identifier
        request: Extraction parameters
        
    Returns:
        Extraction status
    """
    try:
        # Verify job exists
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Verify clips exist
        clips = db.query(Clip).filter(Clip.id.in_(request.clip_ids)).all()
        if not clips:
            raise HTTPException(status_code=404, detail="No clips found")
        
        # Start extraction task
        extract_clips_task.delay(
            job_id,
            request.clip_ids,
            job.file_path
        )
        
        # Estimate time
        total_duration = sum(clip.duration for clip in clips)
        estimated_time = int(total_duration * 1.5)  # Rough estimate
        
        logger.info(
            "Clip extraction started",
            extra={"job_id": job_id, "clip_count": len(request.clip_ids)}
        )
        
        return ClipExtractionResponse(
            job_id=job_id,
            status="extracting",
            clip_count=len(request.clip_ids),
            estimated_time_seconds=estimated_time
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error extracting clips: {str(e)}",
            extra={"job_id": job_id}
        )
        raise HTTPException(status_code=500, detail="Error extracting clips")
