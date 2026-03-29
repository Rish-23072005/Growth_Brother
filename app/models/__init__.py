"""
Database models for content repurposing system.
Defines all entities for the application.
"""
from datetime import datetime
from enum import Enum
from sqlalchemy import Column, String, Integer, Float, DateTime, Text, JSON, Enum as SQLEnum, ForeignKey, Index
from sqlalchemy.orm import relationship
from uuid import uuid4
from app.db import Base


class JobStatus(str, Enum):
    """Job processing status"""
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"


class ContentType(str, Enum):
    """Type of content"""
    VIDEO = "video"
    AUDIO = "audio"
    PODCAST = "podcast"


class ProcessingJob(Base):
    """
    Represents a content processing job.
    Tracks the entire lifecycle of uploaded content.
    """
    __tablename__ = "processing_jobs"
    __table_args__ = (
        Index("idx_user_created", "created_at"),
        Index("idx_status", "status"),
    )
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    
    # File information
    filename = Column(String(255), nullable=False)
    file_path = Column(String(500), nullable=False, unique=True)
    file_size = Column(Integer, nullable=False)  # in bytes
    content_type = Column(SQLEnum(ContentType), nullable=False)
    
    # Processing status
    status = Column(SQLEnum(JobStatus), default=JobStatus.PENDING, nullable=False, index=True)
    progress = Column(Integer, default=0)  # 0-100
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    
    # Metadata
    duration = Column(Float, nullable=True)  # in seconds
    error_message = Column(Text, nullable=True)
    metadata = Column(JSON, default={}, nullable=False)
    
    # Relationships
    transcripts = relationship("Transcript", back_populates="job", cascade="all, delete-orphan")
    clips = relationship("Clip", back_populates="job", cascade="all, delete-orphan")
    blog_posts = relationship("BlogPost", back_populates="job", cascade="all, delete-orphan")
    newsletters = relationship("Newsletter", back_populates="job", cascade="all, delete-orphan")
    carousels = relationship("Carousel", back_populates="job", cascade="all, delete-orphan")
    generated_captions = relationship("Caption", back_populates="job", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<ProcessingJob(id={self.id}, status={self.status}, filename={self.filename})>"


class Transcript(Base):
    """
    Stores full transcript with timestamps.
    Can be updated with refined versions.
    """
    __tablename__ = "transcripts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id = Column(String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Transcript data
    full_text = Column(Text, nullable=False)
    raw_json = Column(JSON, nullable=False)  # Whisper response with timestamps
    
    # Metadata
    language = Column(String(10), default="en")
    confidence_score = Column(Float, nullable=True)  # Average confidence
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    job = relationship("ProcessingJob", back_populates="transcripts")
    
    def __repr__(self):
        return f"<Transcript(id={self.id}, job_id={self.job_id})>"


class Clip(Base):
    """
    Represents an identified clip/moment opportunity.
    Contains metadata for clip extraction.
    """
    __tablename__ = "clips"
    __table_args__ = (
        Index("idx_job_score", "job_id", "engagement_score"),
    )
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id = Column(String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Timing
    start_time = Column(Float, nullable=False)
    end_time = Column(Float, nullable=False)
    duration = Column(Float, nullable=False)
    
    # Content
    title = Column(String(255), nullable=False)
    hook = Column(String(500), nullable=False)  # Opening line to grab attention
    description = Column(Text, nullable=True)
    
    # Scoring & Keywords
    engagement_score = Column(Float, nullable=False)  # 0-1
    originality_score = Column(Float, nullable=True)  # 0-1
    keywords = Column(JSON, default=[], nullable=False)  # List of keywords/hashtags
    
    # Platform optimization
    platform = Column(String(50), nullable=True)  # tiktok, instagram, youtube_shorts, etc.
    platform_metadata = Column(JSON, default={}, nullable=False)
    
    # Processing
    extracted_file_path = Column(String(500), nullable=True)
    extraction_status = Column(String(50), default="pending")  # pending, processing, completed, failed
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    job = relationship("ProcessingJob", back_populates="clips")
    captions_list = relationship("Caption", back_populates="clip", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Clip(id={self.id}, title={self.title[:30]}, score={self.engagement_score})>"


class BlogPost(Base):
    """
    Generated blog post from transcript.
    Supports different writing styles.
    """
    __tablename__ = "blog_posts"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id = Column(String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Content
    title = Column(String(255), nullable=False)
    content = Column(Text, nullable=False)
    excerpt = Column(String(500), nullable=False)
    
    # Metadata
    style = Column(String(50), default="professional")  # professional, casual, storytelling, etc.
    word_count = Column(Integer, nullable=False)
    reading_time_minutes = Column(Integer, nullable=False)
    tags = Column(JSON, default=[], nullable=False)
    seo_keywords = Column(JSON, default=[], nullable=False)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    job = relationship("ProcessingJob", back_populates="blog_posts")
    
    def __repr__(self):
        return f"<BlogPost(id={self.id}, title={self.title[:40]})>"


class Newsletter(Base):
    """
    Generated newsletter content.
    Includes subject line, opening, key points, CTA.
    """
    __tablename__ = "newsletters"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id = Column(String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Content
    subject_line = Column(String(255), nullable=False)
    preview_text = Column(String(200), nullable=False)
    opening_hook = Column(Text, nullable=False)
    key_points = Column(JSON, default=[], nullable=False)  # List of bullet points
    body_content = Column(Text, nullable=False)
    call_to_action = Column(String(500), nullable=False)
    ps_line = Column(String(500), nullable=True)
    
    # Metadata
    word_count = Column(Integer, nullable=False)
    target_audience = Column(String(100), nullable=True)
    tone = Column(String(50), default="professional")
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    job = relationship("ProcessingJob", back_populates="newsletters")
    
    def __repr__(self):
        return f"<Newsletter(id={self.id}, subject={self.subject_line[:40]})>"


class CarouselSlide(Base):
    """Single slide in a carousel post"""
    __tablename__ = "carousel_slides"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    carousel_id = Column(String(36), ForeignKey("carousels.id", ondelete="CASCADE"), nullable=False)
    
    # Content
    order = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    points = Column(JSON, default=[], nullable=False)  # Bullet points
    visual_description = Column(String(500), nullable=True)
    
    # Relationship
    carousel = relationship("Carousel", back_populates="slides")


class Carousel(Base):
    """
    Generated carousel/slides content.
    Multiple slides optimized for LinkedIn, Instagram, etc.
    """
    __tablename__ = "carousels"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id = Column(String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Content
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    slide_count = Column(Integer, nullable=False)
    
    # Metadata
    platform = Column(String(50), default="linkedin")  # linkedin, instagram, twitter
    theme = Column(String(100), nullable=True)
    color_scheme = Column(String(100), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationship
    job = relationship("ProcessingJob", back_populates="carousels")
    slides = relationship("CarouselSlide", back_populates="carousel", cascade="all, delete-orphan")
    
    def __repr__(self):
        return f"<Carousel(id={self.id}, slides={self.slide_count}, platform={self.platform})>"


class Caption(Base):
    """
    Platform-optimized captions for clips.
    Multiple versions for different platforms.
    """
    __tablename__ = "captions"
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id = Column(String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    clip_id = Column(String(36), ForeignKey("clips.id", ondelete="CASCADE"), nullable=True)
    
    # Content
    text = Column(Text, nullable=False)
    
    # Platform
    platform = Column(String(50), nullable=False)  # tiktok, instagram, youtube, twitter
    character_count = Column(Integer, nullable=False)
    hashtags = Column(JSON, default=[], nullable=False)
    mention_suggestions = Column(JSON, default=[], nullable=False)
    
    # Metadata
    engagement_potential = Column(Float, nullable=True)  # 0-1
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    
    # Relationship
    job = relationship("ProcessingJob", back_populates="generated_captions")
    clip = relationship("Clip", back_populates="captions_list")
    
    def __repr__(self):
        return f"<Caption(id={self.id}, platform={self.platform})>"


class ProcessingLog(Base):
    """
    Detailed processing logs for debugging and monitoring.
    """
    __tablename__ = "processing_logs"
    __table_args__ = (
        Index("idx_job_timestamp", "job_id", "created_at"),
    )
    
    id = Column(String(36), primary_key=True, default=lambda: str(uuid4()))
    job_id = Column(String(36), ForeignKey("processing_jobs.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Log content
    level = Column(String(20), nullable=False)  # INFO, WARNING, ERROR, DEBUG
    stage = Column(String(100), nullable=False)  # upload, extract, transcribe, analyze, generate
    message = Column(Text, nullable=False)
    details = Column(JSON, default={}, nullable=False)
    
    # Timestamp
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False, index=True)
    
    def __repr__(self):
        return f"<ProcessingLog(job_id={self.job_id}, level={self.level}, stage={self.stage})>"
