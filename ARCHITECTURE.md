# Architecture & Design Documentation

## System Architecture

```
┌────────────────────────────────────────────────────────────────┐
│                        Client Layer                            │
│  (Web UI, Mobile App, CLI, External Services)                 │
└────────────┬─────────────────────────────┬────────────────────┘
             │                             │
        ┌────▼─────────────────────────────▼────────┐
        │      FastAPI Application (Main)           │
        │  • Routing & Request Handling              │
        │  • Validation (Pydantic)                   │
        │  • CORS & Security Middleware              │
        └────┬─────────────────────────────┬────────┘
             │                             │
      ┌──────▼────────┐           ┌──────▼────────┐
      │   Services    │           │   Background  │
      │  (Sync Logic) │           │    Tasks      │
      │               │           │   (Celery)    │
      │ • Transcript  │           │               │
      │ • Analysis    │           │ • Processing  │
      │ • Generation  │           │ • Extraction  │
      └──────┬────────┘           └──────┬────────┘
             │                           │
        ┌────▼───────────────────────────▼─────┐
        │       Data Access Layer (ORM)        │
        │  • SQLAlchemy                        │
        │  • Database Models                   │
        │  • Query Optimization                │
        └────┬──────────────────────────┬──────┘
             │                          │
        ┌────▼─────────┐        ┌──────▼──────────┐
        │  PostgreSQL  │        │  Redis Cache &  │
        │  Database    │        │  Message Broker │
        └──────────────┘        └─────────────────┘
             │                          │
        ┌────▼────────────────────────▼─────┐
        │   External Services                │
        │  • OpenAI Whisper & GPT-4         │
        │  • Google Gemini                  │
        │  • FFmpeg Media Processing        │
        └────────────────────────────────────┘
```

## Request Flow

### 1. File Upload Flow

```
Client Upload
    ↓
FastAPI Upload Endpoint
    ↓
File Validation & Storage
    ↓
Create ProcessingJob in DB
    ↓
Publish Task to Celery Queue
    ↓
Return job_id to client
    ↓
[Background] Celery Worker picks up task
    ↓
Extract Audio from Video
    ↓
Transcribe with OpenAI Whisper
    ↓
Save Transcript to DB
    ↓
Update Job Status to COMPLETED
```

### 2. AI Analysis Flow

```
Client requests key moments
    ↓
GET /api/v1/clips/detect-moments/{job_id}
    ↓
Fetch Transcript from DB
    ↓
Send to Gemini API with prompt
    ↓
Parse AI response
    ↓
Save Clip objects to DB
    ↓
Return clip list to client
```

### 3. Content Generation Flow

```
Client requests blog post
    ↓
POST /api/v1/generate/blog/{job_id}
    ↓
Fetch Transcript from DB
    ↓
Send to GPT-4 API with style prompt
    ↓
Parse structured response
    ↓
Calculate word count & reading time
    ↓
Save BlogPost object to DB
    ↓
Return blog to client
```

## Database Schema

### Core Tables

#### processing_jobs

```sql
- id (UUID, primary key)
- filename (string)
- file_path (string, unique)
- file_size (integer)
- content_type (enum: video/audio)
- status (enum: pending/processing/completed/failed)
- progress (integer: 0-100)
- duration (float, nullable)
- created_at, started_at, completed_at (datetime)
- error_message (text, nullable)
- metadata (JSON)
```

#### transcripts

```sql
- id (UUID, primary key)
- job_id (foreign key → processing_jobs)
- full_text (text)
- raw_json (JSON) # Whisper response with segments
- language (string)
- confidence_score (float, nullable)
- created_at, updated_at (datetime)
```

#### clips

```sql
- id (UUID, primary key)
- job_id (foreign key → processing_jobs)
- start_time, end_time, duration (float)
- title, hook, description (string/text)
- engagement_score, originality_score (float)
- keywords (JSON array)
- platform (string, nullable)
- extracted_file_path (string, nullable)
- extraction_status (enum)
- created_at, updated_at (datetime)
```

#### blog_posts

```sql
- id (UUID, primary key)
- job_id (foreign key → processing_jobs)
- title, content, excerpt (string/text)
- style (enum)
- word_count, reading_time_minutes (integer)
- tags, seo_keywords (JSON array)
- created_at, updated_at (datetime)
```

#### newsletters

```sql
- id (UUID, primary key)
- job_id (foreign key → processing_jobs)
- subject_line, preview_text (string)
- opening_hook, body_content (text)
- key_points (JSON array)
- call_to_action, ps_line (string)
- word_count, tone, target_audience (string)
- created_at, updated_at (datetime)
```

#### carousels & carousel_slides

```sql
-- carousels
- id (UUID, primary key)
- job_id (foreign key)
- title, description (string/text)
- slide_count (integer)
- platform, theme, color_scheme (string)

-- carousel_slides
- id (UUID, primary key)
- carousel_id (foreign key → carousels)
- order (integer)
- title (string)
- points (JSON array)
- visual_description (string)
```

#### captions

```sql
- id (UUID, primary key)
- job_id (foreign key → processing_jobs)
- clip_id (foreign key → clips, nullable)
- text (text)
- platform (string)
- character_count (integer)
- hashtags, mention_suggestions (JSON array)
- engagement_potential (float, nullable)
- created_at (datetime)
```

## Configuration Management

### Environment-based Configuration

```
Development:
  - DEBUG=True
  - DATABASE_URL=sqlite:///./dev.db
  - LOG_LEVEL=DEBUG
  - Single Celery worker

Staging:
  - DEBUG=False
  - DATABASE_URL=postgresql://...
  - LOG_LEVEL=INFO
  - 2-4 Celery workers
  - Redis with persistence

Production:
  - DEBUG=False
  - DATABASE_URL=postgresql://... (read replicas)
  - LOG_LEVEL=WARNING
  - 8-16 Celery workers
  - Redis cluster
  - SSL/TLS enabled
  - Monitoring enabled
```

## Performance Optimization

### Database Optimization

1. **Indexes**
   - `processing_jobs (created_at, status, progress)`
   - `clips (job_id, engagement_score)`
   - `transcripts (job_id)`

2. **Connection Pooling**
   - SQLAlchemy pool_size=10, max_overflow=20
   - PostgreSQL connection caching

3. **Query Optimization**
   - Lazy loading for relationships
   - Select specific columns when possible
   - Batch operations for bulk inserts

### Caching Strategy

- Redis cache for:
  - Job status (5 min TTL)
  - Transcript segments (permanent)
  - API responses (5-30 min based on endpoint)

### Task Processing

- Celery prefetch_multiplier=4
- max_tasks_per_child=1000
- Soft time limit (graceful shutdown)
- Hard time limit (forced termination)

## Error Handling & Retry Logic

### Retry Strategy

```
Task fails:
  ↓
Is attempt < max_retries?
  ├─ Yes: Wait (retry_delay seconds) → Retry
  └─ No: Mark job as FAILED, save error message
```

### Circuit Breaker (for external APIs)

- Track consecutive failures
- If 5+ consecutive failures: pause for 1 minute
- Exponential backoff: wait_time = base_delay × (2 ^ attempt)

## Scalability

### Horizontal Scaling

```
Load Balancer (Nginx/HAProxy)
    │
    ├─ API Instance 1
    ├─ API Instance 2
    └─ API Instance 3

Shared Resources:
- PostgreSQL (can add read replicas)
- Redis (cluster or sentinel)
- S3 for uploads (optional)
```

### Vertical Scaling

- Increase Celery workers: `concurrency=16`
- Increase API workers: `workers=4`
- Increase database pool size
- Increase Redis memory

## Security Measures

### API Security

1. CORS configuration (whitelisted domains)
2. Trusted host middleware
3. Input validation (Pydantic)
4. SQL injection prevention (SQLAlchemy ORM)
5. File upload validation
6. Max file size limits

### Data Security

1. Environment variable secrets (never in code)
2. Passwords hashed if stored
3. Sensitive fields encrypted at rest
4. HTTPS in production
5. Database backups

### Access Control

1. API key validation (if needed)
2. Rate limiting (can be added)
3. Request signing (optional)

## Monitoring & Observability

### Logging

- JSON format for production
- Rotating file handlers (10MB, 10 backups)
- Log levels per module
- Correlation IDs for tracing

### Metrics

- Task success/failure rate
- Processing time percentiles
- Queue depth (Celery)
- Database connection pool usage
- API response times

### Alerts

- Job failure rate > 5%
- Average processing time > 120s
- Queue depth > 100
- Database connection pool exhausted
- Redis memory > 80%

## Deployment

### Pre-deployment Checklist

- [ ] All tests passing
- [ ] Code reviewed
- [ ] Database migrations tested
- [ ] Environment variables configured
- [ ] Backups configured
- [ ] Monitoring enabled
- [ ] Load testing completed
- [ ] Security audit passed

### Deployment Steps

1. Build Docker image
2. Push to registry
3. Pull on production server
4. Run migrations
5. Start services (with health checks)
6. Verify endpoints responding
7. Monitor logs for errors
8. Gradual traffic increase

### Rollback Procedure

1. Keep previous image version
2. Stop current containers
3. Start previous version
4. Verify services
5. Database migrations are backward compatible

## Future Enhancements

1. **WebSocket Support**: Real-time progress updates
2. **Batch Processing**: Multiple files in parallel
3. **API Key Management**: Per-user rate limiting
4. **Advanced Analytics**: Content performance tracking
5. **Multi-language Support**: Auto-detect language
6. **Video Storage**: S3/Cloud Storage integration
7. **Webhooks**: Completion notifications
8. **Template Library**: Custom output templates
9. **Scheduled Tasks**: Recurring content generation
10. **Integration APIs**: Zapier, Make.com support
