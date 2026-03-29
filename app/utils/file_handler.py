"""
File handling utilities.
Handles upload, validation, and cleanup.
"""
import os
import shutil
from pathlib import Path
from typing import Tuple
from fastapi import UploadFile
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()


async def save_upload_file(upload_file: UploadFile, job_id: str) -> Tuple[str, int]:
    """
    Save uploaded file to disk.
    
    Args:
        upload_file: FastAPI UploadFile object
        job_id: Unique job identifier
        
    Returns:
        Tuple of (file_path, file_size)
        
    Raises:
        ValueError: If file extension not allowed
    """
    # Validate extension
    file_ext = Path(upload_file.filename).suffix.lower()
    if file_ext not in settings.allowed_extensions:
        raise ValueError(
            f"File extension {file_ext} not allowed. "
            f"Allowed: {', '.join(settings.allowed_extensions)}"
        )
    
    # Create file path
    safe_filename = f"{job_id}_{upload_file.filename}"
    file_path = settings.upload_directory / safe_filename
    
    try:
        # Write file in chunks
        file_size = 0
        with open(file_path, "wb") as f:
            while chunk := await upload_file.read(settings.chunk_size):
                file_size += len(chunk)
                
                # Check file size limit
                if file_size > settings.max_upload_size:
                    file_path.unlink()
                    raise ValueError(
                        f"File size {file_size} exceeds maximum "
                        f"{settings.max_upload_size} bytes"
                    )
                
                f.write(chunk)
        
        logger.info(
            "File saved successfully",
            extra={
                "job_id": job_id,
                "filename": upload_file.filename,
                "size": file_size,
                "path": str(file_path)
            }
        )
        
        return str(file_path), file_size
    
    except Exception as e:
        if file_path.exists():
            file_path.unlink()
        logger.error(
            f"Error saving file: {str(e)}",
            extra={"job_id": job_id, "filename": upload_file.filename}
        )
        raise


def delete_file(file_path: str) -> None:
    """
    Delete file from disk.
    
    Args:
        file_path: Path to file to delete
    """
    try:
        if os.path.exists(file_path):
            os.remove(file_path)
            logger.info(f"File deleted: {file_path}")
    except Exception as e:
        logger.warning(f"Error deleting file {file_path}: {str(e)}")


def cleanup_job_files(job_id: str) -> None:
    """
    Clean up all temporary files for a job.
    
    Args:
        job_id: Job identifier
    """
    temp_dir = settings.temp_directory / job_id
    if temp_dir.exists():
        try:
            shutil.rmtree(temp_dir)
            logger.info(f"Cleaned up job files: {job_id}")
        except Exception as e:
            logger.warning(f"Error cleaning up job files {job_id}: {str(e)}")


def get_file_extension(filename: str) -> str:
    """Get file extension"""
    return Path(filename).suffix.lower()


def is_video_file(filename: str) -> bool:
    """Check if file is video"""
    video_extensions = [".mp4", ".webm", ".avi", ".mov", ".mkv"]
    return get_file_extension(filename) in video_extensions


def is_audio_file(filename: str) -> bool:
    """Check if file is audio"""
    audio_extensions = [".mp3", ".wav", ".aac", ".flac", ".m4a"]
    return get_file_extension(filename) in audio_extensions
