# Docker Deployment Guide

## Quick Start with Docker Compose

### 1. Prerequisites
- Docker Desktop installed
- Docker Compose installed (included with Docker Desktop)

### 2. Configure Environment
```bash
cp .env.example .env
```

Edit `.env` with your API credentials (Reddit and Gemini).

### 3. Build and Run
```bash
# Build images
docker-compose build

# Start all services
docker-compose up -d

# View logs
docker-compose logs -f
```

### 4. Initialize Database
```bash
# Run migrations
docker-compose exec api alembic upgrade head
```

### 5. Test the API
```bash
# Health check
curl http://localhost:8000/health

# Create profile
curl -X POST http://localhost:8000/api/v1/profile \
  -H "Content-Type: application/json" \
  -d '{"username": "spez"}'
```

## Services

The Docker Compose setup includes:

- **postgres**: PostgreSQL 15 database
- **redis**: Redis 7 message broker
- **api**: FastAPI server (port 8000)
- **worker**: Celery worker for background tasks
- **beat**: Celery beat for scheduled tasks

## Useful Commands

### View Logs
```bash
# All services
docker-compose logs -f

# Specific service
docker-compose logs -f api
docker-compose logs -f worker
```

### Restart Services
```bash
# Restart all
docker-compose restart

# Restart specific service
docker-compose restart worker
```

### Stop Services
```bash
docker-compose stop
```

### Remove Everything
```bash
docker-compose down -v  # Warning: deletes database!
```

### Access Database
```bash
docker-compose exec postgres psql -U reddit_user -d reddit_analyzer
```

### Access Redis
```bash
docker-compose exec redis redis-cli
```

### Run Commands in Container
```bash
# Python shell
docker-compose exec api python

# Alembic migration
docker-compose exec api alembic revision --autogenerate -m "Migration name"

# Check Celery status
docker-compose exec worker celery -A app.tasks.celery_app inspect active
```

## Production Deployment

For production, update `docker-compose.yml`:

1. Remove `--reload` from API command
2. Remove volume mounts (or make them read-only)
3. Use proper secrets management
4. Add nginx reverse proxy
5. Configure proper logging drivers
6. Set resource limits

Example production override (`docker-compose.prod.yml`):
```yaml
version: '3.8'

services:
  api:
    command: uvicorn app.main:app --host 0.0.0.0 --port 8000 --workers 4
    volumes: []
    
  worker:
    volumes: []
    
  beat:
    volumes: []
```

Run with:
```bash
docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
```

## Monitoring

View service status:
```bash
docker-compose ps
```

Check resource usage:
```bash
docker stats
```

## Troubleshooting

### Services won't start
```bash
# Check logs
docker-compose logs

# Rebuild images
docker-compose build --no-cache
docker-compose up -d
```

### Database connection errors
```bash
# Wait for healthcheck
docker-compose ps

# Check database logs
docker-compose logs postgres
```

### Tasks not processing
```bash
# Check worker logs
docker-compose logs worker

# Verify Redis connection
docker-compose exec redis redis-cli ping
```
