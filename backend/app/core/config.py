from pydantic_settings import BaseSettings, SettingsConfigDict
from pydantic import field_validator
from typing import List
import json


class Settings(BaseSettings):
    # App
    APP_NAME: str = "Resume Builder"
    DEBUG: bool = True
    API_V1_PREFIX: str = "/api/v1"
    
    # Database
    DATABASE_URL: str
    
    # API Keys
    OPENAI_API_KEY: str
    ANTHROPIC_API_KEY: str = ""
    
    # Security
    SECRET_KEY: str
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    
    # Redis
    REDIS_URL: str = "redis://localhost:6379"
    
    # CORS - accepts JSON array string (e.g., '["http://localhost:3000"]') or comma-separated string
    CORS_ORIGINS: List[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from JSON array string or comma-separated string."""
        if v is None:
            return ["http://localhost:3000", "http://localhost:5173"]
        if isinstance(v, str):
            v = v.strip()
            if not v:  # Empty string
                return ["http://localhost:3000", "http://localhost:5173"]
            # Try parsing as JSON first
            if v.startswith('[') and v.endswith(']'):
                try:
                    return json.loads(v)
                except json.JSONDecodeError:
                    pass
            # Parse as comma-separated string
            origins = [origin.strip() for origin in v.split(',') if origin.strip()]
            return origins if origins else ["http://localhost:3000", "http://localhost:5173"]
        if isinstance(v, list):
            return v
        return ["http://localhost:3000", "http://localhost:5173"]
    
    # LaTeX
    LATEX_COMPILER: str = "pdflatex"
    TEMP_DIR: str = "/tmp/resume_builder"
    
    # Embeddings
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    EMBEDDING_DIMENSIONS: int = 1536
    
    model_config = SettingsConfigDict(
        env_file=".env",
        case_sensitive=True,
        json_schema_extra={
            "CORS_ORIGINS": {
                "env": "CORS_ORIGINS"
            }
        }
    )


settings = Settings()
