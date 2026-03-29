"""
Media processing utilities.
Handles audio extraction, video operations.
"""
import subprocess
from pathlib import Path
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()


def extract_audio_from_video(video_path: str, output_format: str = "mp3") -> str:
    """
    Extract audio from video using FFmpeg.
    
    Args:
        video_path: Path to video file
        output_format: Output audio format (mp3, wav, aac)
        
    Returns:
        Path to extracted audio file
        
    Raises:
        RuntimeError: If ffmpeg command fails
    """
    input_path = Path(video_path)
    output_path = input_path.parent / f"{input_path.stem}.{output_format}"
    
    try:
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-vn',  # No video
            '-acodec', f'lib{output_format}' if output_format == 'mp3' else output_format,
            '-q:a', '5',  # Quality
            '-y',  # Overwrite
            str(output_path)
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=600,
            check=False
        )
        
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg error: {result.stderr.decode()}")
        
        logger.info(f"Audio extracted: {output_path}")
        return str(output_path)
    
    except subprocess.TimeoutExpired:
        raise RuntimeError("Audio extraction timeout")
    except Exception as e:
        logger.error(f"Error extracting audio: {str(e)}")
        raise


def get_media_duration(media_path: str) -> float:
    """
    Get media duration using FFprobe.
    
    Args:
        media_path: Path to media file
        
    Returns:
        Duration in seconds
    """
    try:
        cmd = [
            'ffprobe',
            '-v', 'error',
            '-show_entries', 'format=duration',
            '-of', 'default=noprint_wrappers=1:nokey=1:noprint_wrappers=1',
            media_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=30,
            check=True
        )
        
        duration = float(result.stdout.decode().strip())
        logger.info(f"Media duration: {duration}s for {media_path}")
        return duration
    
    except Exception as e:
        logger.warning(f"Error getting media duration: {str(e)}")
        return 0.0


def extract_video_clip(
    input_path: str,
    output_path: str,
    start_time: float,
    duration: float,
    quality: str = "high"
) -> str:
    """
    Extract video clip from source video.
    
    Args:
        input_path: Source video path
        output_path: Output video path
        start_time: Start time in seconds
        duration: Duration in seconds
        quality: Video quality (low, medium, high)
        
    Returns:
        Path to extracted clip
        
    Raises:
        RuntimeError: If extraction fails
    """
    quality_settings = {
        "low": {"crf": "28", "preset": "fast"},
        "medium": {"crf": "23", "preset": "medium"},
        "high": {"crf": "18", "preset": "slow"}
    }
    
    settings_map = quality_settings.get(quality, quality_settings["high"])
    
    try:
        cmd = [
            'ffmpeg',
            '-i', input_path,
            '-ss', str(start_time),
            '-t', str(duration),
            '-c:v', 'libx264',
            '-crf', settings_map['crf'],
            '-preset', settings_map['preset'],
            '-c:a', 'aac',
            '-b:a', '128k',
            '-y',
            output_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=600,
            check=False
        )
        
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg error: {result.stderr.decode()}")
        
        logger.info(f"Clip extracted: {output_path}")
        return output_path
    
    except subprocess.TimeoutExpired:
        raise RuntimeError("Clip extraction timeout")
    except Exception as e:
        logger.error(f"Error extracting clip: {str(e)}")
        raise


def create_video_thumbnail(video_path: str, output_path: str, timestamp: float = 0) -> str:
    """
    Create thumbnail from video at specific timestamp.
    
    Args:
        video_path: Path to video file
        output_path: Path to save thumbnail
        timestamp: Timestamp to capture (seconds)
        
    Returns:
        Path to thumbnail
    """
    try:
        cmd = [
            'ffmpeg',
            '-i', video_path,
            '-ss', str(timestamp),
            '-vframes', '1',
            '-vf', 'scale=320:-1',
            '-y',
            output_path
        ]
        
        result = subprocess.run(
            cmd,
            capture_output=True,
            timeout=30,
            check=False
        )
        
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg error: {result.stderr.decode()}")
        
        logger.info(f"Thumbnail created: {output_path}")
        return output_path
    
    except Exception as e:
        logger.warning(f"Error creating thumbnail: {str(e)}")
        raise
