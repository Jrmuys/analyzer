#!/usr/bin/env python3
"""
Script to run the FastAPI development server
"""
import sys
import os

# Ensure we can import app modules
sys.path.insert(0, os.path.dirname(__file__))

try:
    import uvicorn
    from app.core.config import get_settings
except ImportError as e:
    print("\n❌ Error: Missing dependencies")
    print("Please run setup first:")
    print("  PowerShell: .\\setup.ps1")
    print("  Manual: .\\venv\\Scripts\\activate && pip install -r requirements.txt")
    sys.exit(1)

if __name__ == "__main__":
    settings = get_settings()
    print(f"\n🚀 Starting Reddit Analyzer API on http://{settings.api_host}:{settings.api_port}")
    print(f"📚 API docs: http://localhost:{settings.api_port}/docs\n")
    uvicorn.run(
        "app.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True
    )
