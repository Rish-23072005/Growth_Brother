"""
Core configuration management for the application.
Handles environment variables and application settings.
"""
from functools import lru_cache
from pathlib import Path
from pydantic_settings import BaseSettings
from pydantic import Field, validator


class Settings(BaseSettings):
    """Application settings from environment variables"""
    
    # API Configuration
    api_title: str = Field("Content Repurposing API", alias="API_TITLE")
    api_version: str = Field("1.0.0", alias="API_VERSION")
    debug: bool = Field(False, alias="DEBUG")
    environment: str = Field("production", alias="ENV")
    
    # Database Configuration
    database_url: str = Field("postgresql://user:password@db:5432/growth_brother", alias="DATABASE_URL")
    
    # Redis Configuration
    redis_url: str = Field("redis://redis:6379/0", alias="REDIS_URL")
    
    # API Keys
    openai_api_key: str = Field(..., alias="OPENAI_API_KEY")
    gemini_api_key: str = Field(..., alias="GEMINI_API_KEY")
    
    # File Upload
    max_upload_size: int = Field(5_368_709_120, alias="MAX_UPLOAD_SIZE")  # 5GB
    allowed_extensions: str = Field(".mp4,.mp3,.wav,.webm,.avi,.mov", alias="ALLOWED_EXTENSIONS")
    upload_dir: str = Field("/app/uploads", alias="UPLOAD_DIR")
    
    # Celery Configuration
    celery_broker_url: str = Field("redis://redis:6379/1", alias="CELERY_BROKER_URL")
    celery_result_backend: str = Field("redis://redis:6379/2", alias="CELERY_RESULT_BACKEND")
    
    # Processing
    chunk_size: int = Field(1024, alias="CHUNK_SIZE")
    temp_dir: str = Field("/app/temp", alias="TEMP_DIR")
    processing_timeout: int = Field(3600, alias="PROCESSING_TIMEOUT")
    
    # Logging
    log_level: str = Field("INFO", alias="LOG_LEVEL")
    log_file: str = Field("/app/logs/app.log", alias="LOG_FILE")
    
    # CORS
    cors_origins: list = Field(
        ["http://localhost:3000", "http://localhost:8000"],
        alias="CORS_ORIGINS"
    )
    
    # Whisper
    whisper_model: str = Field("base", alias="WHISPER_MODEL")
    
    # Pagination
    page_size: int = Field(20, alias="PAGE_SIZE")
    
    # Retry Policy
    max_retries: int = Field(3, alias="MAX_RETRIES")
    retry_delay: int = Field(5, alias="RETRY_DELAY")
    
    class Config:
        env_file = ".env"
        case_sensitive = False
        extra = "allow"
    
    @validator("allowed_extensions")
    def parse_extensions(cls, v):
        if isinstance(v, str):
            return [ext.strip() for ext in v.split(",")]
        return v
    
    @property
    def upload_directory(self) -> Path:
        """Get upload directory as Path object"""
        path = Path(self.upload_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def temp_directory(self) -> Path:
        """Get temp directory as Path object"""
        path = Path(self.temp_dir)
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def log_directory(self) -> Path:
        """Get log directory as Path object"""
        path = Path(self.log_file).parent
        path.mkdir(parents=True, exist_ok=True)
        return path
    
    @property
    def is_production(self) -> bool:
        """Check if running in production"""
        return self.environment == "production"
    
    @property
    def is_development(self) -> bool:
        """Check if running in development"""
        return self.environment == "development"


@lru_cache()
def get_settings() -> Settings:
    """
    Get cached settings instance.
    Uses LRU cache to avoid re-parsing environment variables.
    """
    return Settings()
