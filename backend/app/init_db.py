"""
Initialize database with tables and pgvector extension
"""
import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from sqlalchemy import text
from app.core.database import engine, Base
from app.models.models import (
    BulletPoint,
    JobDescription,
    Resume,
    ResumeBullet,
    Application,
    UserProfile
)


def init_db():
    """Initialize database"""
    print("Creating database tables...")
    
    # Enable pgvector extension
    with engine.connect() as conn:
        try:
            conn.execute(text("CREATE EXTENSION IF NOT EXISTS vector"))
            conn.commit()
            print("✓ pgvector extension enabled")
        except Exception as e:
            print(f"Warning: Could not enable pgvector: {e}")
    
    # Create all tables
    Base.metadata.create_all(bind=engine)
    print("✓ Database tables created")
    
    print("\nDatabase initialized successfully!")
    print("\nNext steps:")
    print("1. Start the backend: uvicorn app.main:app --reload")
    print("2. Visit http://localhost:8000/docs for API documentation")


if __name__ == "__main__":
    init_db()
