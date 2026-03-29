# Content Repurposing System

A production-grade FastAPI application for transforming long-form video/audio content into multiple formats using AI (OpenAI Whisper, GPT-4, and Google Gemini).

## 🎯 Features

- **Video/Audio Upload**: Support for multiple formats (.mp4, .mp3, .wav, .webm, etc.)
- **Transcription**: OpenAI Whisper with segment-level timestamps
- **AI Analysis**: Gemini-powered key moment detection
- **Content Generation**:
  - Blog Posts (multiple styles)
  - Newsletters (engaging formats)
  - Social Media Carousels (LinkedIn, Instagram, Twitter)
  - Platform-optimized Captions (TikTok, Instagram, YouTube)
  - Video Clip Extraction
- **Asynchronous Processing**: Celery + Redis for background jobs
- **Scalable Database**: PostgreSQL with SQLAlchemy ORM
- **RESTful API**: Comprehensive endpoints with OpenAPI documentation
- **Production Ready**: Docker, error handling, logging, monitoring

## 📋 Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    FastAPI Application                      │
├─────────────────────────────────────────────────────────────┤
│  ┌──────────┐  ┌──────────┐  ┌──────────┐  ┌──────────┐   │
│  │ Uploads  │  │ Status   │  │ Generate │  │  Clips   │   │
│  └──────────┘  └──────────┘  └──────────┘  └──────────┘   │
├─────────────────────────────────────────────────────────────┤
│           Services (Transcription, Analysis, Content)        │
├─────────────────────────────────────────────────────────────┤
│                PostgreSQL  │  Redis  │  External APIs       │
└─────────────────────────────────────────────────────────────┘
         │                    │
    Database             ┌─────────────┐
                        │   Celery    │
                        │   Worker    │
                        └─────────────┘
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- PostgreSQL 12+
- Redis 6+
- FFmpeg
- API Keys: OpenAI, Google Gemini

### 1. Clone and Setup

```bash
cd Growth_Brother

# Create virtual environment
python -m venv venv

# Activate (Windows)
venv\Scripts\activate
# Or (Linux/Mac)
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Environment Configuration

```bash
# Copy example config
cp .env.example .env

# Edit .env with your credentials
# Add your API keys:
# - OPENAI_API_KEY=sk-...
# - GEMINI_API_KEY=...
# - DATABASE_URL=postgresql://user:password@localhost:5432/content_repurposing
# - REDIS_URL=redis://localhost:6379/0
```

### 3. Database Setup

```bash
# Create PostgreSQL database
createdb content_repurposing

# Run migrations (using Alembic)
alembic upgrade head

# Or for development (auto-create with SQLite)
# Just set DATABASE_URL=sqlite:///./content_repurposing.db
```

### 4. Start Services

#### Option A: Local Development

```bash
# Terminal 1: API Server
python main.py

# Terminal 2: Redis (if not running)
redis-server

# Terminal 3: Celery Worker
celery -A app.tasks.celery_app worker --loglevel=info

# Terminal 4: Celery Flower (monitoring)
celery -A app.tasks.celery_app flower
```

#### Option B: Docker Compose (Recommended)

```bash
# Build and start all services
docker-compose up -d

# View logs
docker-compose logs -f api

# Stop services
docker-compose down
```

## 📚 API Documentation

Access interactive API docs:

- **Swagger UI**: http://localhost:8000/docs
- **ReDoc**: http://localhost:8000/redoc

### Key Endpoints

#### 1. Upload File

```http
POST /api/v1/uploads
Content-Type: multipart/form-data

file: <video_or_audio_file>

Response:
{
  "job_id": "uuid",
  "status": "pending",
  "file_name": "podcast.mp4",
  "file_size": 123456,
  "created_at": "2024-01-15T10:30:00"
}
```

#### 2. Check Status

```http
GET /api/v1/status/{job_id}

Response:
{
  "job_id": "uuid",
  "status": "completed",
  "progress": 100,
  "file_name": "podcast.mp4",
  "file_size": 123456,
  "duration": 3600.5,
  "created_at": "2024-01-15T10:30:00"
}
```

#### 3. Get Transcript

```http
GET /api/v1/transcripts/{job_id}

Response:
{
  "job_id": "uuid",
  "transcript_id": "uuid",
  "full_text": "Content...",
  "segments": [
    {
      "start": 0.0,
      "end": 5.5,
      "text": "Hello everyone...",
      "confidence": 0.95
    }
  ],
  "language": "en"
}
```

#### 4. Detect Key Moments

```http
POST /api/v1/clips/detect-moments/{job_id}
Content-Type: application/json

{
  "min_score": 0.7,
  "max_moments": 10
}

Response:
{
  "job_id": "uuid",
  "total_moments": 8,
  "moments": [
    {
      "id": "uuid",
      "start_time": 120.5,
      "end_time": 145.3,
      "title": "Mind-blowing insight",
      "hook": "This changed everything...",
      "engagement_score": 0.92,
      "keywords": ["mindset", "growth"]
    }
  ]
}
```

#### 5. Generate Blog Post

```http
POST /api/v1/generate/blog/{job_id}
Content-Type: application/json

{
  "style": "professional"
}

Response:
{
  "job_id": "uuid",
  "blog_id": "uuid",
  "title": "10 Insights from...",
  "content": "Full blog content...",
  "word_count": 1250,
  "reading_time_minutes": 5
}
```

#### 6. Generate Newsletter

```http
POST /api/v1/generate/newsletter/{job_id}
Content-Type: application/json

{
  "tone": "professional"
}

Response:
{
  "job_id": "uuid",
  "newsletter_id": "uuid",
  "subject_line": "5 Key Takeaways...",
  "body_content": "Newsletter content...",
  "call_to_action": "Learn more..."
}
```

#### 7. Generate Carousel

```http
POST /api/v1/generate/carousel/{job_id}
Content-Type: application/json

{
  "slide_count": 8,
  "platform": "linkedin"
}

Response:
{
  "job_id": "uuid",
  "carousel_id": "uuid",
  "slides": [
    {
      "order": 1,
      "title": "First insight",
      "points": ["Point 1", "Point 2"]
    }
  ]
}
```

#### 8. Generate Captions

```http
POST /api/v1/generate/captions/{job_id}/{clip_id}
Content-Type: application/json

{
  "platforms": ["tiktok", "instagram", "youtube"]
}

Response:
{
  "job_id": "uuid",
  "clip_id": "uuid",
  "captions": [
    {
      "platform": "tiktok",
      "text": "Caption text...",
      "hashtags": ["#viral", "#content"],
      "mention_suggestions": ["@creator"]
    }
  ]
}
```

## 🔧 Configuration

### Environment Variables

Key configurations in `.env`:

```env
# API Configuration
API_TITLE=Content Repurposing API
DEBUG=False
ENV=production

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/db

# Services
OPENAI_API_KEY=sk-...
GEMINI_API_KEY=...

# Media Processing
MAX_UPLOAD_SIZE=5368709120  # 5GB
WHISPER_MODEL=base  # tiny, base, small, medium, large
```

### Whisper Model Selection

- **tiny**: Fastest, least accurate (~1 minute audio = 5 seconds processing)
- **base**: Default, good balance (1 minute = 15 seconds)
- **small**: Better accuracy (1 minute = 30 seconds)
- **medium**: High accuracy (1 minute = 1-2 minutes)
- **large**: Best accuracy, slowest (1 minute = 3-5 minutes)

## 📊 Monitoring

### Celery Flower

Monitor background tasks:
http://localhost:5555

### Logs

Logs are stored in `./logs/app.log` with rotation:

- JSON format for production
- Console output for development

### Health Check

```bash
curl http://localhost:8000/health

{
  "status": "healthy",
  "environment": "production",
  "version": "1.0.0"
}
```

## 🧪 Testing

```bash
# Install dev dependencies
pip install -r requirements-dev.txt

# Run tests
pytest

# With coverage
pytest --cov=app

# Specific test file
pytest tests/test_uploads.py -v
```

## 📦 Deployment

### Docker Deployment

```bash
# Build image
docker build -f Dockerfile.prod -t content-repurposing:latest .

# Push to registry
docker tag content-repurposing:latest myregistry/content-repurposing:latest
docker push myregistry/content-repurposing:latest

# Run container
docker run -p 8000:8000 \
  -e DATABASE_URL=postgresql://... \
  -e REDIS_URL=redis://... \
  -e OPENAI_API_KEY=... \
  -e GEMINI_API_KEY=... \
  content-repurposing:latest
```

### Production Checklist

- [ ] Update `.env` with production values
- [ ] Set `DEBUG=False`
- [ ] Use PostgreSQL (production database)
- [ ] Configure Redis with persistence
- [ ] Set up HTTPS/SSL
- [ ] Configure CORS_ORIGINS for your domain
- [ ] Enable monitoring (Flower, logs)
- [ ] Set up backups
- [ ] Configure secrets management (AWS Secrets, HashiCorp Vault)
- [ ] Run database migrations
- [ ] Test all endpoints

## 🐛 Troubleshooting

### FFmpeg Not Found

```bash
# Windows: Install via chocolatey
choco install ffmpeg

# Linux (Ubuntu/Debian)
sudo apt-get install ffmpeg

# macOS
brew install ffmpeg
```

### PostgreSQL Connection Error

```bash
# Check PostgreSQL is running
sudo service postgresql status

# Or use SQLite for development
DATABASE_URL=sqlite:///./content_repurposing.db
```

### Redis Connection Error

```bash
# Start Redis
redis-server

# Or with Docker
docker run -d -p 6379:6379 redis:7
```

### Celery Worker Not Processing

```bash
# Check queue
celery -A app.tasks.celery_app inspect active

# Purge queue
celery -A app.tasks.celery_app purge

# Start worker with verbose logging
celery -A app.tasks.celery_app worker --loglevel=debug
```

## 📈 Performance Tips

1. **Use medium Whisper model** for best quality/speed balance
2. **Scale Celery workers** based on CPU cores
3. **Enable PostgreSQL connection pooling** via SQLAlchemy
4. **Use Redis persistence** for task reliability
5. **Archive old jobs** to keep database lean
6. **Enable gzip compression** for API responses
7. **Use CDN** for serving generated content

## 🔐 Security

- Environment variables for sensitive data
- Input validation on all endpoints
- SQL injection prevention (SQLAlchemy)
- CORS configuration
- Trusted host middleware
- File upload size limits
- Error message obfuscation in production

## 📝 Project Structure

```
Growth_Brother/
├── app/
│   ├── api/v1/
│   │   └── endpoints/
│   │       ├── uploads.py
│   │       ├── status.py
│   │       ├── transcripts.py
│   │       ├── clips.py
│   │       └── content_generation.py
│   ├── services/
│   │   ├── transcription_service.py
│   │   ├── analysis_service.py
│   │   └── content_generation_service.py
│   ├── models/
│   ├── schemas/
│   ├── tasks/
│   ├── utils/
│   ├── core/
│   │   ├── config.py
│   │   └── logging.py
│   └── db/
├── migrations/
├── logs/
├── uploads/
├── main.py
├── requirements.txt
├── docker-compose.yml
├── Dockerfile
└── README.md
```

## 🤝 Contributing

1. Create feature branch
2. Write tests
3. Follow code style (black, isort)
4. Commit with clear messages
5. Push and create PR

## 📄 License

MIT License - See LICENSE file

## 📧 Support

For issues and questions:

- Check documentation
- Review logs in `./logs/app.log`
- Check Celery Flower for task status
- Check API docs at `/docs`

## 🎓 Learning Resources

- [FastAPI Documentation](https://fastapi.tiangolo.com/)
- [Celery Documentation](https://docs.celeryproject.org/)
- [OpenAI API](https://platform.openai.com/docs/)
- [Google Generative AI](https://ai.google.dev/)
- [SQLAlchemy ORM](https://docs.sqlalchemy.org/)
