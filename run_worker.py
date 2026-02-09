#!/usr/bin/env python3
"""
Script to run Celery worker
"""
import os
import sys

# Ensure we can import app modules
sys.path.insert(0, os.path.dirname(__file__))

try:
    from celery import Celery
except ImportError:
    print("\n❌ Error: Missing dependencies")
    print("Please run setup first:")
    print("  PowerShell: .\\setup.ps1")
    print("  Manual: .\\venv\\Scripts\\activate && pip install -r requirements.txt")
    sys.exit(1)

if __name__ == "__main__":
    print("\n🔨 Starting Celery Worker...")
    print("💡 This will process profile generation tasks\n")
    os.system("celery -A app.tasks.celery_app worker --loglevel=info --pool=solo")
