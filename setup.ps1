# Setup script for Windows
# Run this to set up the project

Write-Host "Reddit Analyzer - Setup Script" -ForegroundColor Green
Write-Host "================================" -ForegroundColor Green
Write-Host ""

# Check if venv exists
if (!(Test-Path "venv")) {
    Write-Host "[1/4] Creating virtual environment..." -ForegroundColor Yellow
    python -m venv venv
} else {
    Write-Host "[1/4] Virtual environment exists" -ForegroundColor Green
}

# Install dependencies
Write-Host "[2/4] Installing dependencies..." -ForegroundColor Yellow
.\venv\Scripts\python.exe -m pip install --upgrade pip --quiet
.\venv\Scripts\python.exe -m pip install -r requirements.txt --quiet
Write-Host "[2/4] Dependencies installed" -ForegroundColor Green

# Check for .env file
if (!(Test-Path ".env")) {
    Write-Host "[3/4] Creating .env file from template..." -ForegroundColor Yellow
    Copy-Item ".env.example" ".env"
    Write-Host "[3/4] .env file created - PLEASE EDIT IT with your API keys!" -ForegroundColor Red
} else {
    Write-Host "[3/4] .env file exists" -ForegroundColor Green
}

# Database info
Write-Host "[4/4] Database setup" -ForegroundColor Yellow
Write-Host "      Run these commands after setting up PostgreSQL and Redis:" -ForegroundColor Cyan
Write-Host "      .\venv\Scripts\activate" -ForegroundColor Cyan
Write-Host "      alembic revision --autogenerate -m 'Initial schema'" -ForegroundColor Cyan
Write-Host "      alembic upgrade head" -ForegroundColor Cyan
Write-Host ""

Write-Host "Setup complete!" -ForegroundColor Green
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Edit .env file with your API keys" -ForegroundColor White
Write-Host "2. Ensure PostgreSQL is running" -ForegroundColor White
Write-Host "3. Ensure Redis is running" -ForegroundColor White
Write-Host "4. Run: .\venv\Scripts\activate" -ForegroundColor White
Write-Host "5. Run: alembic upgrade head" -ForegroundColor White
Write-Host "6. Run: python run_server.py (Terminal 1)" -ForegroundColor White
Write-Host "7. Run: python run_worker.py (Terminal 2)" -ForegroundColor White
