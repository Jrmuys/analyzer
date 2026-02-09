# Windows Setup Guide

## ✅ Installation Complete!

The dependencies have been successfully installed. Follow these steps to get the application running.

---

## Quick Start (Copy & Paste)

### 1. Configure Environment
```powershell
# Copy the example environment file
copy .env.example .env

# Edit .env with your API keys
notepad .env
```

**Required API Keys:**
- **Reddit API**: https://www.reddit.com/prefs/apps
- **Gemini API**: https://makersuite.google.com/app/apikey  

### 2. Activate Virtual Environment
```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Initialize Database (One Time Only)
```powershell
# Ensure PostgreSQL is running first!
alembic revision --autogenerate -m "Initial schema"
alembic upgrade head
```

### 4. Run the Application (3 Terminals)

**Terminal 1 - API Server:**
```powershell
.\venv\Scripts\Activate.ps1
python run_server.py
```

**Terminal 2 - Celery Worker:**
```powershell
.\venv\Scripts\Activate.ps1
python run_worker.py
```

**Terminal 3 - Test the API:**
```powershell
# Health check
curl http://localhost:8000/health

# View API docs
start http://localhost:8000/docs
```

---

## Prerequisites

### Install PostgreSQL
1. Download from: https://www.postgresql.org/download/windows/
2. Install with default settings
3. Create database:
   ```sql
   CREATE DATABASE reddit_analyzer;
   ```

### Install Redis
**Option 1: Using WSL (Recommended)**
```powershell
wsl --install
wsl
sudo apt update
sudo apt install redis-server
redis-server
```

**Option 2: Using Docker**
```powershell
docker run -d -p 6379:6379 redis:latest
```

**Option 3: Windows Build**
Download from: https://github.com/microsoftarchive/redis/releases

---

## Configuration

Edit `.env` file with your credentials:

```env
# Reddit API (from https://reddit.com/prefs/apps)
REDDIT_CLIENT_ID=your_client_id_here
REDDIT_CLIENT_SECRET=your_client_secret_here
REDDIT_USER_AGENT=reddit-analyzer:v1.0.0 (by /u/your_username)

# Gemini API (from https://makersuite.google.com/app/apikey)
GEMINI_API_KEY=your_gemini_api_key_here

# Database (adjust username/password/host as needed)
DATABASE_URL=postgresql://postgres:password@localhost:5432/reddit_analyzer

# Redis
REDIS_URL=redis://localhost:6379/0
```

---

## Testing

### Test the API

1. **Visit Interactive Docs:**
   ```powershell
   start http://localhost:8000/docs
   ```

2. **Create a Profile:**
   ```powershell
   curl -X POST http://localhost:8000/api/v1/profile `
     -H "Content-Type: application/json" `
     -d '{\"username\": \"spez\"}'
   ```

3. **Check Status:**
   ```powershell
   # Replace TASK_ID with the id from previous response
   curl http://localhost:8000/api/v1/profile/TASK_ID
   ```

### Run Tests
```powershell
.\venv\Scripts\Activate.ps1
pytest tests/
```

---

## Troubleshooting

### ❌ "Execution of scripts is disabled"
```powershell
# Run PowerShell as Administrator
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### ❌ "ModuleNotFoundError: No module named 'uvicorn'"
```powershell
# Make sure virtual environment is activated
.\venv\Scripts\Activate.ps1
# Reinstall dependencies
pip install -r requirements.txt
```

### ❌ "alembic: command not found"
```powershell
# Activate virtual environment first
.\venv\Scripts\Activate.ps1
alembic upgrade head
```

### ❌ "Connection to database failed"
```powershell
# Check PostgreSQL is running
pg_isready

# Test connection
psql -U postgres -d reddit_analyzer -c "SELECT 1"

# Check DATABASE_URL in .env matches your PostgreSQL settings
```

### ❌ "Connection to Redis failed"
```powershell
# Check Redis is running
# If using WSL:
wsl redis-cli ping  # Should return "PONG"

# If using Docker:
docker ps  # Should show redis container running
```

---

## Common Commands

### Virtual Environment
```powershell
# Activate
.\venv\Scripts\Activate.ps1

# Deactivate
deactivate
```

### Database
```powershell
# Create migration
alembic revision --autogenerate -m "Description"

# Apply migrations
alembic upgrade head

# Rollback
alembic downgrade -1

# Connect to database
psql -U postgres -d reddit_analyzer
```

### Celery
```powershell
# Start worker
python run_worker.py

# Start scheduler (for cleanup tasks)
celery -A app.tasks.celery_app beat --loglevel=info

# View active tasks
celery -A app.tasks.celery_app inspect active
```

---

## Development Tips

### Use Windows Terminal
Windows Terminal provides better multi-tab support:
1. Install from Microsoft Store
2. Open 3 tabs for: API Server, Celery Worker, Testing

### Auto-activate venv
Add to PowerShell profile:
```powershell
# Edit profile
notepad $PROFILE

# Add this line:
Set-Location C:\Users\jrmuy\Documents\Code\Personal\reddit-analyzer
.\venv\Scripts\Activate.ps1
```

### Hot Reload
The API server automatically reloads when you save code changes!

---

## Next Steps

1. ✅ **Dependencies installed**
2. ⬜ Edit `.env` with your API keys
3. ⬜ Start PostgreSQL and Redis  
4. ⬜ Run database migrations
5. ⬜ Start API server and worker
6. ⬜ Test with a real Reddit username
7. ⬜ Explore the code and customize!

---

## Resources

- **API Documentation**: http://localhost:8000/docs (when running)
- **Project README**: README.md
- **Quick Start Guide**: QUICKSTART.md
- **Implementation Details**: IMPLEMENTATION.md
- **Design Specification**: design.md

---

## Status

✅ **Installation Complete!**

Your virtual environment is ready at: `C:\Users\jrmuy\Documents\Code\Personal\reddit-analyzer\venv`

All dependencies are installed and the API server tested successfully.

**Ready to profile Reddit users!** 🚀
