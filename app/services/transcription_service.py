"""
Transcription service.
Handles audio transcription with Whisper.
"""
import openai
from typing import Dict, List, Optional
from sqlalchemy.orm import Session
from app.models import Transcript
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()
openai.api_key = settings.openai_api_key


class TranscriptionService:
    """Service for handling audio transcription"""
    
    @staticmethod
    async def transcribe_audio(
        audio_path: str,
        job_id: str,
        db: Session,
        language: str = "en"
    ) -> Transcript:
        """
        Transcribe audio file using OpenAI Whisper.
        
        Args:
            audio_path: Path to audio file
            job_id: Job ID for tracking
            db: Database session
            language: Language code (default: en)
            
        Returns:
            Transcript model instance
        """
        try:
            logger.info(
                "Starting transcription",
                extra={"job_id": job_id, "audio_path": audio_path}
            )
            
            # Open and transcribe
            with open(audio_path, "rb") as audio_file:
                response = openai.Audio.transcribe(
                    model="whisper-1",
                    file=audio_file,
                    language=language,
                    response_format="verbose_json",
                    timestamp_granularities=["segment"]
                )
            
            # Extract full text and segments
            full_text = response.get("text", "")
            segments = response.get("segments", [])
            
            logger.info(
                "Transcription completed",
                extra={
                    "job_id": job_id,
                    "text_length": len(full_text),
                    "segments": len(segments)
                }
            )
            
            # Create Transcript record
            transcript = Transcript(
                job_id=job_id,
                full_text=full_text,
                raw_json=response,
                language=language,
                confidence_score=response.get("confidence")
            )
            
            db.add(transcript)
            db.commit()
            db.refresh(transcript)
            
            logger.info(
                "Transcript saved to database",
                extra={"job_id": job_id, "transcript_id": transcript.id}
            )
            
            return transcript
        
        except Exception as e:
            logger.error(
                f"Transcription failed: {str(e)}",
                extra={"job_id": job_id}
            )
            raise
    
    @staticmethod
    def get_transcript_by_job(job_id: str, db: Session) -> Optional[Transcript]:
        """Get transcript for a job"""
        return db.query(Transcript).filter(Transcript.job_id == job_id).first()
    
    @staticmethod
    def get_transcript_segments(transcript_id: str, db: Session) -> List[Dict]:
        """Extract segments from transcript"""
        transcript = db.query(Transcript).filter(Transcript.id == transcript_id).first()
        if transcript:
            return transcript.raw_json.get("segments", [])
        return []
    
    @staticmethod
    def get_transcript_text_at_time(
        transcript: Transcript,
        start_time: float,
        end_time: float
    ) -> str:
        """
        Get transcript text for a specific time range.
        
        Args:
            transcript: Transcript object
            start_time: Start time in seconds
            end_time: End time in seconds
            
        Returns:
            Text within time range
        """
        segments = transcript.raw_json.get("segments", [])
        text_parts = []
        
        for segment in segments:
            seg_start = segment.get("start", 0)
            seg_end = segment.get("end", 0)
            
            # Check if segment overlaps with time range
            if seg_start < end_time and seg_end > start_time:
                text_parts.append(segment.get("text", ""))
        
        return " ".join(text_parts).strip()
