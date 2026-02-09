# Reddit Analyzer - MVP Implementation

Automated Behavioral Synthesis and Psychometric Profiling Engine for Social Media Intelligence

## Overview

This is the MVP implementation of the Reddit Analyzer, focusing on core profiling functionality using Gemini as the hosted LLM.

## Features

- ✅ Reddit API integration with OAuth2 authentication
- ✅ Token bucket rate limiting (100 QPM)
- ✅ Asynchronous task processing with Celery
- ✅ Psychometric profile generation using Gemini
- ✅ 48-hour data retention compliance
- ✅ PostgreSQL storage with async SQLAlchemy

## Architecture

```
FastAPI Backend (Port 8000)
    ↓
Celery Workers (Background tasks)
    ↓
Redis (Message broker)
    ↓
PostgreSQL (Data storage)
    ↓
Reddit API + Gemini API
```

## Setup Instructions

### 1. Prerequisites

- Python 3.11+
- PostgreSQL 14+
- Redis 7+

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
```

Required credentials:
- **Reddit API**: Create an app at https://www.reddit.com/prefs/apps
- **Gemini API**: Get key from https://makersuite.google.com/app/apikey
- **Database**: PostgreSQL connection string
- **Redis**: Redis connection URL

### 4. Initialize Database

```bash
# Create initial migration
alembic revision --autogenerate -m "Initial schema"

# Apply migrations
alembic upgrade head
```

### 5. Run Services

**Terminal 1 - FastAPI Server:**
```bash
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

**Terminal 2 - Celery Worker:**
```bash
celery -A app.tasks.celery_app worker --loglevel=info
```

**Terminal 3 - Redis (if not running as service):**
```bash
redis-server
```

## API Usage

### Create Profile

```bash
POST http://localhost:8000/api/v1/profile
Content-Type: application/json

{
  "username": "example_user"
}
```

Response:
```json
{
  "task_id": "abc-123-def-456",
  "username": "example_user",
  "status": "pending",
  "message": "Profile generation queued"
}
```

### Check Task Status

```bash
GET http://localhost:8000/api/v1/profile/{task_id}
```

Response:
```json
{
  "task_id": "abc-123-def-456",
  "username": "example_user",
  "status": "completed",
  "result": {
    "username": "example_user",
    "profile_id": "xyz-789",
    "summary": "This user demonstrates...",
    "interests": [
      {"topic": "programming", "weight": 0.35},
      {"topic": "gaming", "weight": 0.28}
    ],
    "items_analyzed": 342
  }
}
```

### Get User Profile

```bash
GET http://localhost:8000/api/v1/user/{username}
```

## Database Schema

### Users
- `id` (PK)
- `reddit_id` (t2_*)
- `username`
- `created_at`, `updated_at`

### Profiles
- `id` (PK)
- `user_id` (FK)
- `summary` (Text)
- `ocean_scores` (JSON)
- `interest_cloud` (JSON)
- `created_at`, `expires_at`

### Content
- `id` (PK)
- `user_id` (FK)
- `reddit_fullname` (t1_*, t3_*)
- `content_type` (comment/submission)
- `title`, `body`, `subreddit`
- `created_utc`, `score`
- `ingested_at`, `expires_at`

### TaskStatus
- `id` (PK, Celery task_id)
- `username`
- `status` (pending/in_progress/completed/failed)
- `result` (JSON)
- `error`
- `created_at`, `updated_at`

## Compliance

### 48-Hour Data Retention

The system automatically marks content and profiles with an `expires_at` timestamp set to 48 hours from ingestion. A cleanup job should be scheduled to delete expired data:

```python
# Run daily cleanup
celery -A app.tasks.celery_app beat --loglevel=info
```

### Privacy & Attribution

- All displayed content includes attribution to the original Reddit post
- No content is used for model training (Gemini used for inference only)
- API credentials stored securely in environment variables

## Development Roadmap

### ✅ Phase 1: MVP (Current)
- Basic profiling with Gemini
- Reddit API integration
- Task queue system
- Database storage

### 🔄 Phase 2: Enhanced Analysis (Next)
- Big Five personality scoring
- Advanced topic clustering (QualIT)
- Semantic search with pgvector
- Extractive summarization

### 📋 Phase 3: Visualization (Future)
- Next.js frontend
- Radar charts for personality
- Interest word clouds
- Activity heatmaps
- Real-time streaming UI

## Troubleshooting

### Rate Limit Errors
- Ensure rate limiter is configured correctly
- Check Reddit API quota in response headers
- Tasks will automatically retry with backoff

### Database Connection Issues
- Verify PostgreSQL is running
- Check connection string in `.env`
- Ensure database exists and migrations are applied

### Celery Tasks Not Processing
- Verify Redis is running and accessible
- Check celery worker logs
- Ensure task imports are correct in `celery_app.py`

## License

See design.md for compliance requirements and legal considerations.
