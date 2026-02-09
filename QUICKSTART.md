# Quick Start Guide

## Prerequisites Setup

### 1. Install PostgreSQL (if not installed)
Download from: https://www.postgresql.org/download/windows/

Create database:
```sql
CREATE DATABASE reddit_analyzer;
```

### 2. Install Redis (if not installed)
Download from: https://github.com/microsoftarchive/redis/releases

Or use Docker:
```bash
docker run -d -p 6379:6379 redis:latest
```

### 3. Get API Credentials

#### Reddit API
1. Go to https://www.reddit.com/prefs/apps
2. Click "Create App" or "Create Another App"
3. Fill in:
   - Name: reddit-analyzer
   - App type: script
   - Redirect URI: http://localhost:8000
4. Copy the client ID (under app name) and secret

#### Gemini API
1. Go to https://makersuite.google.com/app/apikey
2. Click "Create API Key"
3. Copy the API key

## Installation

### 1. Clone/Navigate to Project
```bash
cd reddit-analyzer
```

### 2. Create Virtual Environment
```bash
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac
```

### 3. Install Dependencies
```bash
pip install -r requirements.txt
```

### 4. Configure Environment
```bash
cp .env.example .env
```

Edit `.env` with your credentials:
```env
REDDIT_CLIENT_ID=your_client_id_here
REDDIT_CLIENT_SECRET=your_client_secret_here
REDDIT_USER_AGENT=reddit-analyzer:v1.0.0 (by /u/your_username)

GEMINI_API_KEY=your_gemini_api_key_here

DATABASE_URL=postgresql://postgres:password@localhost:5432/reddit_analyzer
REDIS_URL=redis://localhost:6379/0
```

### 5. Initialize Database
```bash
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

## Running the Application

You need **3 terminal windows**:

### Terminal 1: FastAPI Server
```bash
python run_server.py
```
Or:
```bash
uvicorn app.main:app --reload
```

Server runs at: http://localhost:8000
API docs at: http://localhost:8000/docs

### Terminal 2: Celery Worker
```bash
python run_worker.py
```
Or:
```bash
celery -A app.tasks.celery_app worker --loglevel=info --pool=solo
```

### Terminal 3: Celery Beat (optional, for scheduled cleanup)
```bash
celery -A app.tasks.celery_app beat --loglevel=info
```

## Testing the API

### Method 1: Using the Browser
1. Open http://localhost:8000/docs
2. Try the `/api/v1/profile` POST endpoint
3. Enter a Reddit username (e.g., "spez")
4. Get the task_id from response
5. Use `/api/v1/profile/{task_id}` GET endpoint to check status

### Method 2: Using curl
```bash
# Create profile
curl -X POST http://localhost:8000/api/v1/profile \
  -H "Content-Type: application/json" \
  -d "{\"username\": \"spez\"}"

# Check status (replace TASK_ID with actual ID)
curl http://localhost:8000/api/v1/profile/TASK_ID

# Get user profile
curl http://localhost:8000/api/v1/user/spez
```

### Method 3: Using Python
```python
import requests
import time

# Create profile
response = requests.post(
    "http://localhost:8000/api/v1/profile",
    json={"username": "spez"}
)
task_id = response.json()["task_id"]
print(f"Task ID: {task_id}")

# Poll for completion
while True:
    status_response = requests.get(
        f"http://localhost:8000/api/v1/profile/{task_id}"
    )
    status = status_response.json()["status"]
    print(f"Status: {status}")
    
    if status == "completed":
        print("Profile:", status_response.json()["result"])
        break
    elif status == "failed":
        print("Error:", status_response.json()["error"])
        break
    
    time.sleep(2)
```

## Verification

### Check Health
```bash
curl http://localhost:8000/health
# Should return: {"status": "healthy"}
```

### Check Logs
- FastAPI: Watch Terminal 1 for API requests
- Celery: Watch Terminal 2 for task execution
- Database: Check PostgreSQL logs if issues occur

## Troubleshooting

### "Connection refused" errors
- Ensure PostgreSQL is running
- Ensure Redis is running
- Check connection strings in .env

### "Rate limit" errors
- This is normal if testing with many requests
- Tasks will automatically retry
- Wait a few minutes between large requests

### "No module named 'app'" errors
- Ensure you're in the project root directory
- Ensure virtual environment is activated
- Try: `export PYTHONPATH=.` (Linux/Mac) or `set PYTHONPATH=.` (Windows)

### Celery not picking up tasks
- Verify Redis is running: `redis-cli ping` (should return PONG)
- Restart celery worker
- Check that both API server and worker are using same Redis URL

## Next Steps

1. ✅ Test with a real Reddit username
2. ✅ Review generated profiles in the API response
3. ✅ Check database for stored data
4. 📋 Implement frontend (Phase 3)
5. 📋 Add advanced analytics (Phase 2)

## Support

For issues, check:
- README.md for architecture details
- design.md for specifications
- FastAPI docs at /docs for API reference
