"""
Transcript endpoints.
Retrieves and manages transcripts.
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import ProcessingJob, Transcript
from app.schemas import TranscriptResponse, TranscriptSegment
from app.core.logging import logger

router = APIRouter(prefix="/transcripts", tags=["transcripts"])


@router.get("/{job_id}", response_model=TranscriptResponse)
async def get_transcript(
    job_id: str,
    db: Session = Depends(get_db)
):
    """
    Get full transcript for a job.
    
    Args:
        job_id: Unique job identifier
        
    Returns:
        TranscriptResponse with full text and segments
    """
    try:
        # Verify job exists
        job = db.query(ProcessingJob).filter(ProcessingJob.id == job_id).first()
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        # Get transcript
        transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found. Processing may still be in progress.")
        
        # Extract segments
        segments = []
        for seg_data in transcript.raw_json.get("segments", []):
            segments.append(
                TranscriptSegment(
                    start=seg_data.get("start", 0),
                    end=seg_data.get("end", 0),
                    text=seg_data.get("text", ""),
                    confidence=seg_data.get("confidence")
                )
            )
        
        logger.info(
            "Transcript retrieved",
            extra={"job_id": job_id, "segments": len(segments)}
        )
        
        return TranscriptResponse(
            job_id=job_id,
            transcript_id=transcript.id,
            full_text=transcript.full_text,
            segments=segments,
            language=transcript.language,
            confidence_score=transcript.confidence_score,
            created_at=transcript.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving transcript: {str(e)}", extra={"job_id": job_id})
        raise HTTPException(status_code=500, detail="Error retrieving transcript")
