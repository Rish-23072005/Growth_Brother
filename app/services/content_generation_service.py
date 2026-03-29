"""
Content generation service.
Handles generation of blog posts, newsletters, carousels, and captions.
"""
import json
from typing import List
import openai
import google.generativeai as genai
from sqlalchemy.orm import Session
from app.models import BlogPost, Newsletter, Carousel, CarouselSlide, Caption, Clip
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()
openai.api_key = settings.openai_api_key
genai.configure(api_key=settings.gemini_api_key)


class ContentGenerationService:
    """Service for generating various content formats"""
    
    @staticmethod
    async def generate_blog_post(
        transcript_text: str,
        job_id: str,
        db: Session,
        style: str = "professional"
    ) -> BlogPost:
        """
        Generate blog post from transcript using GPT-4.
        
        Args:
            transcript_text: Full transcript text
            job_id: Job ID
            db: Database session
            style: Writing style (professional, casual, storytelling)
            
        Returns:
            BlogPost model instance
        """
        try:
            logger.info(
                "Generating blog post",
                extra={"job_id": job_id, "style": style}
            )
            
            style_prompts = {
                "professional": "formal, business-focused, structured with clear sections",
                "casual": "conversational, friendly, relatable tone",
                "storytelling": "narrative-driven, engaging, with personal anecdotes",
                "conversational": "like talking to a friend, easy to read"
            }
            
            style_description = style_prompts.get(style, style_prompts["professional"])
            
            response = openai.ChatCompletion.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {
                        "role": "system",
                        "content": f"""You are an expert content writer. Write a blog post that is:
                        - {style_description}
                        - Well-structured with headers and subheaders
                        - Include key takeaways section
                        - Include a strong conclusion
                        - SEO-optimized with keywords naturally integrated
                        
                        Return JSON with fields: title, content, excerpt (150 chars), tags, seo_keywords"""
                    },
                    {
                        "role": "user",
                        "content": f"""Convert this transcript into a blog post:
                        
                        {transcript_text[:4000]}"""
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            
            blog_data = json.loads(response.choices[0].message.content)
            
            # Calculate reading time
            words = len(blog_data['content'].split())
            reading_time = max(1, words // 200)
            
            blog_post = BlogPost(
                job_id=job_id,
                title=blog_data['title'],
                content=blog_data['content'],
                excerpt=blog_data.get('excerpt', ''),
                style=style,
                word_count=words,
                reading_time_minutes=reading_time,
                tags=blog_data.get('tags', []),
                seo_keywords=blog_data.get('seo_keywords', [])
            )
            
            db.add(blog_post)
            db.commit()
            db.refresh(blog_post)
            
            logger.info(
                "Blog post generated",
                extra={"job_id": job_id, "blog_id": blog_post.id}
            )
            
            return blog_post
        
        except Exception as e:
            logger.error(
                f"Blog generation failed: {str(e)}",
                extra={"job_id": job_id}
            )
            raise
    
    @staticmethod
    async def generate_newsletter(
        transcript_text: str,
        key_points: List[str],
        job_id: str,
        db: Session,
        tone: str = "professional"
    ) -> Newsletter:
        """
        Generate newsletter content using Gemini.
        
        Args:
            transcript_text: Full transcript text
            key_points: Key points from analysis
            job_id: Job ID
            db: Database session
            tone: Tone of newsletter
            
        Returns:
            Newsletter model instance
        """
        try:
            logger.info(
                "Generating newsletter",
                extra={"job_id": job_id, "tone": tone}
            )
            
            model = genai.GenerativeModel('gemini-1.5-pro')
            
            prompt = f"""
            Create an engaging newsletter from this content.
            
            Structure:
            - subject_line: (catchy, under 60 chars)
            - preview_text: (under 200 chars, shows in email preview)
            - opening_hook: (compelling 2-3 sentences)
            - key_points: (list of 3-5 bullet points, max 50 chars each)
            - body_content: (engaging main content)
            - call_to_action: (compelling CTA)
            - ps_line: (optional surprise fact or bonus)
            
            Tone: {tone}
            
            Key insights from content: {', '.join(key_points[:5])}
            
            Content: {transcript_text[:3000]}
            
            Return ONLY valid JSON with all fields.
            """
            
            response = model.generate_content(prompt)
            newsletter_data = json.loads(response.text)
            
            # Calculate word count
            body_words = len(newsletter_data['body_content'].split())
            
            newsletter = Newsletter(
                job_id=job_id,
                subject_line=newsletter_data['subject_line'],
                preview_text=newsletter_data['preview_text'],
                opening_hook=newsletter_data['opening_hook'],
                key_points=newsletter_data.get('key_points', []),
                body_content=newsletter_data['body_content'],
                call_to_action=newsletter_data['call_to_action'],
                ps_line=newsletter_data.get('ps_line'),
                word_count=body_words,
                tone=tone
            )
            
            db.add(newsletter)
            db.commit()
            db.refresh(newsletter)
            
            logger.info(
                "Newsletter generated",
                extra={"job_id": job_id, "newsletter_id": newsletter.id}
            )
            
            return newsletter
        
        except Exception as e:
            logger.error(
                f"Newsletter generation failed: {str(e)}",
                extra={"job_id": job_id}
            )
            raise
    
    @staticmethod
    async def generate_carousel(
        transcript_text: str,
        job_id: str,
        db: Session,
        slide_count: int = 8,
        platform: str = "linkedin"
    ) -> Carousel:
        """
        Generate carousel slides for social media.
        
        Args:
            transcript_text: Full transcript text
            job_id: Job ID
            db: Database session
            slide_count: Number of slides to generate
            platform: Target platform
            
        Returns:
            Carousel model instance
        """
        try:
            logger.info(
                "Generating carousel",
                extra={"job_id": job_id, "slides": slide_count, "platform": platform}
            )
            
            response = openai.ChatCompletion.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {
                        "role": "system",
                        "content": f"""Create {slide_count} carousel slides for {platform}.
                        Each slide should have:
                        - title: (max 6 words)
                        - points: (2-3 bullet points, max 15 words each)
                        - visual_description: (what image/visual would go here)
                        
                        Make it visually engaging and easy to read.
                        Return JSON array with 'slides' field containing slide objects."""
                    },
                    {
                        "role": "user",
                        "content": f"Create carousel content from: {transcript_text[:3000]}"
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.8
            )
            
            carousel_data = json.loads(response.choices[0].message.content)
            
            carousel = Carousel(
                job_id=job_id,
                title=f"Carousel - {transcript_text.split()[0:5]}",
                slide_count=slide_count,
                platform=platform
            )
            
            db.add(carousel)
            db.flush()
            
            # Add slides
            for idx, slide_data in enumerate(carousel_data.get('slides', [])[:slide_count]):
                slide = CarouselSlide(
                    carousel_id=carousel.id,
                    order=idx + 1,
                    title=slide_data.get('title', ''),
                    points=slide_data.get('points', []),
                    visual_description=slide_data.get('visual_description')
                )
                db.add(slide)
            
            db.commit()
            db.refresh(carousel)
            
            logger.info(
                "Carousel generated",
                extra={"job_id": job_id, "carousel_id": carousel.id, "slides": slide_count}
            )
            
            return carousel
        
        except Exception as e:
            logger.error(
                f"Carousel generation failed: {str(e)}",
                extra={"job_id": job_id}
            )
            raise
    
    @staticmethod
    async def generate_captions(
        clip: Clip,
        job_id: str,
        db: Session,
        platforms: List[str] = None
    ) -> List[Caption]:
        """
        Generate platform-optimized captions for a clip.
        
        Args:
            clip: Clip object
            job_id: Job ID
            db: Database session
            platforms: List of platforms to generate captions for
            
        Returns:
            List of Caption objects
        """
        if platforms is None:
            platforms = ["tiktok", "instagram", "youtube"]
        
        try:
            logger.info(
                "Generating captions",
                extra={"job_id": job_id, "clip_id": clip.id, "platforms": platforms}
            )
            
            captions = []
            
            for platform in platforms:
                response = openai.ChatCompletion.create(
                    model="gpt-4-turbo-preview",
                    messages=[
                        {
                            "role": "system",
                            "content": f"""Generate a caption for {platform}.
                            Include relevant hashtags and @ mentions suggestions.
                            Keep it engaging and platform-native.
                            Return JSON with: text, hashtags, mention_suggestions"""
                        },
                        {
                            "role": "user",
                            "content": f"""Create caption for this clip:
                            Title: {clip.title}
                            Hook: {clip.hook}
                            Keywords: {', '.join(clip.keywords)}"""
                        }
                    ],
                    response_format={"type": "json_object"},
                    temperature=0.7
                )
                
                caption_data = json.loads(response.choices[0].message.content)
                
                caption = Caption(
                    job_id=job_id,
                    clip_id=clip.id,
                    platform=platform,
                    text=caption_data['text'],
                    character_count=len(caption_data['text']),
                    hashtags=caption_data.get('hashtags', []),
                    mention_suggestions=caption_data.get('mention_suggestions', [])
                )
                
                db.add(caption)
                captions.append(caption)
            
            db.commit()
            
            logger.info(
                "Captions generated",
                extra={"job_id": job_id, "clip_id": clip.id, "count": len(captions)}
            )
            
            return captions
        
        except Exception as e:
            logger.error(
                f"Caption generation failed: {str(e)}",
                extra={"job_id": job_id, "clip_id": clip.id}
            )
            raise
