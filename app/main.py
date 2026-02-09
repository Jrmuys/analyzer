from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.profiles import router as profiles_router
from app.core.config import get_settings
import logging

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)

settings = get_settings()

app = FastAPI(
    title="Reddit Analyzer API",
    description="Automated Behavioral Synthesis and Psychometric Profiling Engine",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(profiles_router)


@app.get("/")
async def root():
    return {
        "message": "Reddit Analyzer API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    return {"status": "healthy"}
