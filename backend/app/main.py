from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api import upload

app = FastAPI(
    title="Resume Maker API",
    description="AI-powered resume builder with PDF upload and extraction",
    version="1.0.0"
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(upload.router, prefix="/api", tags=["upload"])

@app.get("/")
async def root():
    return {
        "message": "Resume Maker API",
        "version": "1.0.0",
        "endpoints": {
            "upload": "/api/upload",
            "health": "/health"
        }
    }

@app.get("/health")
async def health():
    return {"status": "ok"}
