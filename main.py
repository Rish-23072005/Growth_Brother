"""
Entry point for running the application.
Uvicorn server runner.
"""
import uvicorn
from app.core import get_settings

settings = get_settings()


def run():
    """Run the FastAPI application with Uvicorn"""
    uvicorn.run(
        "app:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower(),
        access_log=not settings.is_production,
        workers=1 if settings.debug else 4
    )


if __name__ == "__main__":
    run()
