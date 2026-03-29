"""
AI Analysis service.
Handles content analysis using Gemini and GPT.
"""
import json
from typing import List, Dict
import json5
import openai
import google.generativeai as genai
from sqlalchemy.orm import Session
from app.models import Clip, Transcript
from app.core.config import get_settings
from app.core.logging import logger

settings = get_settings()
openai.api_key = settings.openai_api_key
genai.configure(api_key=settings.gemini_api_key)


class AnalysisService:
    """Service for AI-powered content analysis"""
    
    @staticmethod
    async def detect_key_moments(
        transcript: Transcript,
        job_id: str,
        db: Session,
        min_score: float = 0.7,
        max_moments: int = 10
    ) -> List[Clip]:
        """
        Detect key moments in transcript using Gemini.
        
        Args:
            transcript: Transcript object
            job_id: Job ID
            db: Database session
            min_score: Minimum engagement score (0-1)
            max_moments: Maximum moments to detect
            
        Returns:
            List of Clip objects
        """
        try:
            logger.info(
                "Detecting key moments",
                extra={"job_id": job_id, "min_score": min_score}
            )
            
            model = genai.GenerativeModel('gemini-1.5-pro')
            
            prompt = f"""
            Analyze this transcript and identify the top {max_moments} most engaging moments 
            that would make great short-form content clips.
            
            For each moment, identify:
            - start_time (in seconds, from transcript segments)
            - end_time (in seconds)
            - title (catchy, 5-8 words, suitable for social media)
            - hook (first sentence to grab attention, max 100 chars)
            - engagement_score (0-1, how viral/engaging)
            - keywords (list of hashtags and topics)
            
            Return ONLY a valid JSON array. Each object must have all fields.
            Example: [{{
                "start_time": 12.5,
                "end_time": 45.3,
                "title": "Mind-blowing productivity hack",
                "hook": "This one trick changed everything for me...",
                "engagement_score": 0.92,
                "keywords": ["productivity", "tips", "motivation"]
            }}]
            
            Transcript with segments:
            {json.dumps(transcript.raw_json.get('segments', [])[:20])}
            
            Full text: {transcript.full_text[:5000]}
            """
            
            response = model.generate_content(prompt)
            
            # Parse response
            response_text = response.text.strip()
            
            # Try to extract JSON from response
            if "```json" in response_text:
                response_text = response_text.split("```json")[1].split("```")[0]
            elif "```" in response_text:
                response_text = response_text.split("```")[1].split("```")[0]
            
            moments_data = json5.loads(response_text)
            
            # Create Clip objects
            clips = []
            for moment in moments_data:
                if moment.get('engagement_score', 0) < min_score:
                    continue
                
                clip = Clip(
                    job_id=job_id,
                    start_time=float(moment['start_time']),
                    end_time=float(moment['end_time']),
                    duration=float(moment['end_time']) - float(moment['start_time']),
                    title=moment['title'],
                    hook=moment['hook'],
                    engagement_score=float(moment['engagement_score']),
                    keywords=moment.get('keywords', [])
                )
                
                db.add(clip)
                clips.append(clip)
            
            db.commit()
            
            logger.info(
                "Key moments detected",
                extra={"job_id": job_id, "count": len(clips)}
            )
            
            return clips
        
        except Exception as e:
            logger.error(
                f"Key moment detection failed: {str(e)}",
                extra={"job_id": job_id}
            )
            raise
    
    @staticmethod
    async def generate_clip_suggestions(
        transcript: Transcript,
        job_id: str,
        platform: str = "general",
        count: int = 10
    ) -> List[Dict]:
        """
        Generate platform-specific clip suggestions using GPT.
        
        Args:
            transcript: Transcript object
            job_id: Job ID
            platform: Target platform (tiktok, instagram, youtube_shorts)
            count: Number of suggestions
            
        Returns:
            List of clip suggestions
        """
        try:
            platform_configs = {
                "tiktok": {
                    "max_duration": 60,
                    "hook_style": "fast, trendy, entertaining",
                    "audience": "Gen Z, entertainment-focused"
                },
                "instagram": {
                    "max_duration": 90,
                    "hook_style": "aesthetic, inspirational, relatable",
                    "audience": "Instagram users, visual-focused"
                },
                "youtube_shorts": {
                    "max_duration": 60,
                    "hook_style": "informative, clear, engaging",
                    "audience": "YouTube audience, knowledge-seekers"
                },
                "linkedin": {
                    "max_duration": 180,
                    "hook_style": "professional, insightful, business-focused",
                    "audience": "Professionals, B2B"
                }
            }
            
            config = platform_configs.get(platform, platform_configs["general"])
            
            logger.info(
                "Generating clip suggestions",
                extra={"job_id": job_id, "platform": platform, "count": count}
            )
            
            response = openai.ChatCompletion.create(
                model="gpt-4-turbo-preview",
                messages=[
                    {
                        "role": "system",
                        "content": f"""You are a viral content strategist specializing in {platform}.
                        Create clips that are:
                        - Max {config['max_duration']} seconds
                        - Hook style: {config['hook_style']}
                        - Target audience: {config['audience']}
                        Return ONLY a valid JSON array with fields: title, description, hook, estimated_score"""
                    },
                    {
                        "role": "user",
                        "content": f"""Find the top {count} clip moments in this transcript for {platform}:
                        
                        {transcript.full_text[:3000]}"""
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.7
            )
            
            content = response.choices[0].message.content
            data = json.loads(content)
            
            logger.info(
                "Clip suggestions generated",
                extra={"job_id": job_id, "platform": platform, "count": len(data)}
            )
            
            return data
        
        except Exception as e:
            logger.error(
                f"Clip suggestion generation failed: {str(e)}",
                extra={"job_id": job_id, "platform": platform}
            )
            raise
