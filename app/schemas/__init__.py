"""
Pydantic schemas for API request/response validation.
Provides data validation and serialization.
"""
from datetime import datetime
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, Field, ConfigDict
from enum import Enum


class JobStatusEnum(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ContentTypeEnum(str, Enum):
    VIDEO = "video"
    AUDIO = "audio"
    PODCAST = "podcast"


# ==================== Base Schemas ====================

class BaseResponse(BaseModel):
    """Base response schema"""
    success: bool
    message: str
    data: Optional[Dict[str, Any]] = None
    error: Optional[str] = None


# ==================== Upload Schemas ====================

class UploadResponse(BaseModel):
    """Response for upload endpoint"""
    job_id: str = Field(..., description="Unique job identifier")
    status: JobStatusEnum = Field(..., description="Current processing status")
    file_name: str = Field(..., description="Original file name")
    file_size: int = Field(..., description="File size in bytes")
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ==================== Job Status Schemas ====================

class JobStatusResponse(BaseModel):
    """Response for job status check"""
    job_id: str
    status: JobStatusEnum
    progress: int = Field(0, ge=0, le=100)
    file_name: str
    file_size: int
    duration: Optional[float] = None
    created_at: datetime
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    
    model_config = ConfigDict(from_attributes=True)


# ==================== Transcript Schemas ====================

class TranscriptSegment(BaseModel):
    """Single segment from transcript"""
    start: float
    end: float
    text: str
    confidence: Optional[float] = None


class TranscriptResponse(BaseModel):
    """Full transcript response"""
    job_id: str
    transcript_id: str
    full_text: str
    segments: List[TranscriptSegment]
    language: str = "en"
    confidence_score: Optional[float] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ==================== Clip Schemas ====================

class ClipMetadata(BaseModel):
    """Metadata for a detected clip"""
    id: str
    start_time: float = Field(..., description="Start time in seconds")
    end_time: float = Field(..., description="End time in seconds")
    duration: float
    title: str = Field(..., description="Catchy title for the clip")
    hook: str = Field(..., description="Opening line to grab attention")
    description: Optional[str] = None
    engagement_score: float = Field(..., ge=0, le=1)
    originality_score: Optional[float] = None
    keywords: List[str] = Field(default_factory=list)
    platform: Optional[str] = None
    extraction_status: str = "pending"
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


class MomentsDetectionRequest(BaseModel):
    """Request for key moments detection"""
    min_score: float = Field(0.7, ge=0, le=1, description="Minimum engagement score")
    max_moments: int = Field(10, ge=1, le=50)


class MomentsDetectionResponse(BaseModel):
    """Response for key moments"""
    job_id: str
    total_moments: int
    moments: List[ClipMetadata]
    created_at: datetime


class ClipsGenerationRequest(BaseModel):
    """Request for clip generation"""
    platform: str = Field("general", description="Target platform")
    count: int = Field(10, ge=1, le=50)
    min_duration: float = Field(3.0, ge=1)
    max_duration: float = Field(60.0, le=600)


class ClipsGenerationResponse(BaseModel):
    """Response for generated clips"""
    job_id: str
    clips: List[ClipMetadata]
    total_clips: int


class ClipExtractionRequest(BaseModel):
    """Request to extract actual video clips"""
    clip_ids: List[str] = Field(..., min_items=1)
    video_quality: str = Field("high", regex="^(low|medium|high)$")


class ClipExtractionResponse(BaseModel):
    """Response for clip extraction"""
    job_id: str
    status: str
    clip_count: int
    estimated_time_seconds: float


# ==================== Blog Post Schemas ====================

class BlogPostRequest(BaseModel):
    """Request to generate blog post"""
    style: str = Field("professional", regex="^(professional|casual|storytelling|conversational)$")
    include_images: bool = True
    include_timestamps: bool = True
    seo_optimized: bool = True


class BlogPostResponse(BaseModel):
    """Generated blog post response"""
    job_id: str
    blog_id: str
    title: str
    content: str
    excerpt: str
    style: str
    word_count: int
    reading_time_minutes: int
    tags: List[str]
    seo_keywords: List[str]
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ==================== Newsletter Schemas ====================

class NewsletterRequest(BaseModel):
    """Request to generate newsletter"""
    target_audience: Optional[str] = None
    tone: str = Field("professional", regex="^(professional|casual|motivational|humorous)$")
    include_cta: bool = True


class NewsletterResponse(BaseModel):
    """Generated newsletter response"""
    job_id: str
    newsletter_id: str
    subject_line: str
    preview_text: str
    opening_hook: str
    key_points: List[str]
    body_content: str
    call_to_action: str
    ps_line: Optional[str] = None
    word_count: int
    tone: str
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ==================== Carousel Schemas ====================

class SlideContent(BaseModel):
    """Single carousel slide"""
    order: int
    title: str = Field(..., max_length=255)
    points: List[str] = Field(..., max_items=5)
    visual_description: Optional[str] = None


class CarouselRequest(BaseModel):
    """Request to generate carousel"""
    slide_count: int = Field(8, ge=3, le=20)
    platform: str = Field("linkedin", regex="^(linkedin|instagram|twitter|tiktok)$")
    theme: Optional[str] = None
    color_scheme: Optional[str] = None


class CarouselResponse(BaseModel):
    """Generated carousel response"""
    job_id: str
    carousel_id: str
    title: str
    description: Optional[str] = None
    slide_count: int
    platform: str
    slides: List[SlideContent]
    theme: Optional[str] = None
    color_scheme: Optional[str] = None
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ==================== Caption Schemas ====================

class CaptionRequest(BaseModel):
    """Request to generate captions"""
    platforms: List[str] = Field(..., min_items=1)
    include_hashtags: bool = True
    include_mentions: bool = False


class PlatformCaption(BaseModel):
    """Caption for specific platform"""
    platform: str
    text: str
    character_count: int
    hashtags: List[str]
    mention_suggestions: List[str]
    engagement_potential: Optional[float] = None


class CaptionResponse(BaseModel):
    """Generated captions response"""
    job_id: str
    clip_id: str
    captions: List[PlatformCaption]
    created_at: datetime
    
    model_config = ConfigDict(from_attributes=True)


# ==================== Error Schemas ====================

class ErrorResponse(BaseModel):
    """Error response"""
    success: bool = False
    message: str
    error: str
    error_code: Optional[str] = None
    details: Optional[Dict[str, Any]] = None
    
    model_config = ConfigDict(from_attributes=True)


class ValidationError(BaseModel):
    """Validation error details"""
    field: str
    message: str
    value: Optional[Any] = None
