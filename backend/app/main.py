"""
Dynamic Resume Engine - Main Application
FastAPI application with all routes and middleware
"""
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
import os

from app.config import settings
from app.db.database import init_db, close_db


@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Application lifespan events
    """
    # Startup
    # Create generated files directory
    os.makedirs(settings.GENERATED_FILES_DIR, exist_ok=True)
    
    # Initialize database (create tables if needed)
    await init_db()  # Create tables on startup
    
    yield
    
    # Shutdown
    await close_db()


# Create FastAPI app
app = FastAPI(
    title=settings.APP_NAME,
    version=settings.VERSION,
    description="AI-powered resume tailoring engine with LLM optimization",
    lifespan=lifespan,
)

# CORS middleware
# Default origins for development
default_origins = [
    "http://localhost:3000",
    "http://localhost:5173",
    "http://127.0.0.1:3000",
    "http://127.0.0.1:5173",
]

# Merge with settings (if provided)
cors_origins = list(set(default_origins + (settings.CORS_ORIGINS if isinstance(settings.CORS_ORIGINS, list) else [])))

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Mount static files for generated PDFs
if os.path.exists(settings.GENERATED_FILES_DIR):
    app.mount(
        "/files",
        StaticFiles(directory=settings.GENERATED_FILES_DIR),
        name="files",
    )


# =============================================================================
# ROUTES
# =============================================================================

from app.api.routes import auth, profiles, experiences, jobs, generate

# Include routers
app.include_router(auth.router, prefix="/api/auth", tags=["Authentication"])
app.include_router(profiles.router, prefix="/api/profiles", tags=["Profiles"])
app.include_router(experiences.router, prefix="/api/experiences", tags=["Experiences"])
app.include_router(jobs.router, prefix="/api/jobs", tags=["Job Descriptions"])
app.include_router(generate.router, prefix="/api/generate", tags=["Generation"])


# =============================================================================
# HEALTH CHECK
# =============================================================================

@app.get("/health")
async def health_check():
    """
    Health check endpoint
    """
    return {
        "status": "healthy",
        "version": settings.VERSION,
    }


@app.get("/")
async def root():
    """
    Root endpoint with API info
    """
    return {
        "name": settings.APP_NAME,
        "version": settings.VERSION,
        "docs": "/docs",
        "redoc": "/redoc",
    }
