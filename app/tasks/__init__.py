"""Tasks package"""
from app.tasks.celery_app import celery_app, process_content_task, extract_clips_task

__all__ = ["celery_app", "process_content_task", "extract_clips_task"]
