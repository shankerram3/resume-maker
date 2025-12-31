"""
Application Configuration
Uses Pydantic Settings for environment variable management
"""
import json
import os
from typing import Optional
from pydantic import Field, field_validator, model_validator
from pydantic_settings import BaseSettings


def get_default_database_url() -> str:
    """Get default database URL using current system user"""
    username = os.getenv('USER', os.getenv('USERNAME', 'postgres'))
    return f"postgresql+asyncpg://{username}@localhost:5432/resume_engine"


class Settings(BaseSettings):
    """
    Application settings with environment variable support
    """
    # Application
    APP_NAME: str = "Dynamic Resume Engine"
    DEBUG: bool = False
    VERSION: str = "1.0.0"
    
    # Database
    # Default to current system user for local development (Homebrew PostgreSQL)
    # Can be overridden with DATABASE_URL environment variable
    DATABASE_URL: str = Field(default="")
    
    @model_validator(mode='after')
    def set_database_url_default(self):
        """Set default DATABASE_URL if not provided via environment variable"""
        if not self.DATABASE_URL:
            self.DATABASE_URL = get_default_database_url()
        return self
    DATABASE_POOL_SIZE: int = 5
    DATABASE_MAX_OVERFLOW: int = 10
    
    # Security
    SECRET_KEY: str = "your-secret-key-change-in-production"
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24 * 7  # 7 days
    
    # OpenAI
    OPENAI_API_KEY: str = ""
    DEFAULT_LLM_MODEL: str = "gpt-4o-mini"
    EMBEDDING_MODEL: str = "text-embedding-3-small"
    
    # File Storage
    GENERATED_FILES_DIR: str = "./generated"
    LATEX_TEMPLATES_DIR: str = "./app/templates"
    
    # Rate Limiting
    RATE_LIMIT_PER_MINUTE: int = 60
    
    # CORS
    CORS_ORIGINS: list[str] = ["http://localhost:3000", "http://localhost:5173"]
    
    @field_validator('CORS_ORIGINS', mode='before')
    @classmethod
    def parse_cors_origins(cls, v):
        """Parse CORS_ORIGINS from comma-separated string or JSON array"""
        if isinstance(v, list):
            return v
        if isinstance(v, str):
            # Try JSON first
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    return parsed
            except (json.JSONDecodeError, TypeError):
                pass
            # Fall back to comma-separated
            return [origin.strip() for origin in v.split(',') if origin.strip()]
        return v
    
    class Config:
        env_file = ".env"
        case_sensitive = True


def get_settings() -> Settings:
    """
    Get settings instance
    Note: Cache removed to allow runtime configuration changes
    """
    return Settings()


settings = get_settings()
