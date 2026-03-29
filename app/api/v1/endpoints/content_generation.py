"""
Content generation endpoints.
Generate blog posts, newsletters, carousels, and captions.
"""
from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from app.db import get_db
from app.models import Transcript, Clip
from app.schemas import (
    BlogPostRequest,
    BlogPostResponse,
    NewsletterRequest,
    NewsletterResponse,
    CarouselRequest,
    CarouselResponse,
    SlideContent,
    CaptionRequest,
    CaptionResponse,
    PlatformCaption
)
from app.services import ContentGenerationService
from app.core.logging import logger

router = APIRouter(prefix="/generate", tags=["content-generation"])


@router.post("/blog/{job_id}", response_model=BlogPostResponse)
async def generate_blog(
    job_id: str,
    request: BlogPostRequest,
    db: Session = Depends(get_db)
):
    """
    Generate a blog post from transcript.
    
    Args:
        job_id: Unique job identifier
        request: Generation parameters
        
    Returns:
        Generated blog post
    """
    try:
        # Verify transcript exists
        transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        # Generate blog
        blog = await ContentGenerationService.generate_blog_post(
            transcript_text=transcript.full_text,
            job_id=job_id,
            db=db,
            style=request.style
        )
        
        logger.info(
            "Blog generated",
            extra={"job_id": job_id, "blog_id": blog.id, "style": request.style}
        )
        
        return BlogPostResponse(
            job_id=job_id,
            blog_id=blog.id,
            title=blog.title,
            content=blog.content,
            excerpt=blog.excerpt,
            style=blog.style,
            word_count=blog.word_count,
            reading_time_minutes=blog.reading_time_minutes,
            tags=blog.tags,
            seo_keywords=blog.seo_keywords,
            created_at=blog.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error generating blog: {str(e)}",
            extra={"job_id": job_id}
        )
        raise HTTPException(status_code=500, detail="Error generating blog")


@router.post("/newsletter/{job_id}", response_model=NewsletterResponse)
async def generate_newsletter(
    job_id: str,
    request: NewsletterRequest,
    db: Session = Depends(get_db)
):
    """
    Generate newsletter content.
    
    Args:
        job_id: Unique job identifier
        request: Generation parameters
        
    Returns:
        Generated newsletter
    """
    try:
        # Verify transcript exists
        transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        # Get key points from clips
        clips = db.query(Clip).filter(Clip.job_id == job_id).all()
        key_points = [clip.hook for clip in clips[:5]]
        
        # Generate newsletter
        newsletter = await ContentGenerationService.generate_newsletter(
            transcript_text=transcript.full_text,
            key_points=key_points,
            job_id=job_id,
            db=db,
            tone=request.tone
        )
        
        logger.info(
            "Newsletter generated",
            extra={"job_id": job_id, "newsletter_id": newsletter.id}
        )
        
        return NewsletterResponse(
            job_id=job_id,
            newsletter_id=newsletter.id,
            subject_line=newsletter.subject_line,
            preview_text=newsletter.preview_text,
            opening_hook=newsletter.opening_hook,
            key_points=newsletter.key_points,
            body_content=newsletter.body_content,
            call_to_action=newsletter.call_to_action,
            ps_line=newsletter.ps_line,
            word_count=newsletter.word_count,
            tone=newsletter.tone,
            created_at=newsletter.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error generating newsletter: {str(e)}",
            extra={"job_id": job_id}
        )
        raise HTTPException(status_code=500, detail="Error generating newsletter")


@router.post("/carousel/{job_id}", response_model=CarouselResponse)
async def generate_carousel(
    job_id: str,
    request: CarouselRequest,
    db: Session = Depends(get_db)
):
    """
    Generate carousel slides.
    
    Args:
        job_id: Unique job identifier
        request: Generation parameters
        
    Returns:
        Generated carousel with slides
    """
    try:
        # Verify transcript exists
        transcript = db.query(Transcript).filter(Transcript.job_id == job_id).first()
        if not transcript:
            raise HTTPException(status_code=404, detail="Transcript not found")
        
        # Generate carousel
        carousel = await ContentGenerationService.generate_carousel(
            transcript_text=transcript.full_text,
            job_id=job_id,
            db=db,
            slide_count=request.slide_count,
            platform=request.platform
        )
        
        # Format slides
        slides = [
            SlideContent(
                order=slide.order,
                title=slide.title,
                points=slide.points,
                visual_description=slide.visual_description
            )
            for slide in carousel.slides
        ]
        
        logger.info(
            "Carousel generated",
            extra={
                "job_id": job_id,
                "carousel_id": carousel.id,
                "platform": request.platform,
                "slides": request.slide_count
            }
        )
        
        return CarouselResponse(
            job_id=job_id,
            carousel_id=carousel.id,
            title=carousel.title,
            description=carousel.description,
            slide_count=carousel.slide_count,
            platform=carousel.platform,
            slides=slides,
            theme=carousel.theme,
            color_scheme=carousel.color_scheme,
            created_at=carousel.created_at
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error generating carousel: {str(e)}",
            extra={"job_id": job_id}
        )
        raise HTTPException(status_code=500, detail="Error generating carousel")


@router.post("/captions/{job_id}/{clip_id}", response_model=CaptionResponse)
async def generate_captions(
    job_id: str,
    clip_id: str,
    request: CaptionRequest,
    db: Session = Depends(get_db)
):
    """
    Generate platform-optimized captions for a clip.
    
    Args:
        job_id: Unique job identifier
        clip_id: Clip identifier
        request: Generation parameters
        
    Returns:
        Generated captions for multiple platforms
    """
    try:
        # Verify clip exists
        clip = db.query(Clip).filter(
            Clip.id == clip_id,
            Clip.job_id == job_id
        ).first()
        
        if not clip:
            raise HTTPException(status_code=404, detail="Clip not found")
        
        # Generate captions
        captions = await ContentGenerationService.generate_captions(
            clip=clip,
            job_id=job_id,
            db=db,
            platforms=request.platforms
        )
        
        # Format response
        platform_captions = [
            PlatformCaption(
                platform=caption.platform,
                text=caption.text,
                character_count=caption.character_count,
                hashtags=caption.hashtags,
                mention_suggestions=caption.mention_suggestions,
                engagement_potential=caption.engagement_potential
            )
            for caption in captions
        ]
        
        logger.info(
            "Captions generated",
            extra={
                "job_id": job_id,
                "clip_id": clip_id,
                "platforms": len(request.platforms)
            }
        )
        
        return CaptionResponse(
            job_id=job_id,
            clip_id=clip_id,
            captions=platform_captions,
            created_at=__import__('datetime').datetime.utcnow()
        )
    
    except HTTPException:
        raise
    except Exception as e:
        logger.error(
            f"Error generating captions: {str(e)}",
            extra={"job_id": job_id, "clip_id": clip_id}
        )
        raise HTTPException(status_code=500, detail="Error generating captions")
