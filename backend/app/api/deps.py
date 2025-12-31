"""
API Dependencies
Provides dependency injection for database sessions, auth, and services
"""
from typing import AsyncGenerator, Optional

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from jose import JWTError, jwt

from app.db.database import async_session_maker
from app.db.models import User
from app.core.llm import LLMClient
from app.config import settings


# Security scheme
security = HTTPBearer(auto_error=False)


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """
    Provide database session for request
    """
    async with async_session_maker() as session:
        try:
            yield session
        finally:
            await session.close()


async def get_current_user(
    db: AsyncSession = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> User:
    """
    Validate JWT token and return current user
    """
    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Could not validate credentials",
        headers={"WWW-Authenticate": "Bearer"},
    )
    
    if not credentials:
        raise credentials_exception
    
    try:
        payload = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        user_id: str = payload.get("sub")
        if user_id is None:
            raise credentials_exception
    except JWTError:
        raise credentials_exception
    
    from sqlalchemy import select
    from uuid import UUID
    
    result = await db.execute(
        select(User).where(User.id == UUID(user_id))
    )
    user = result.scalar_one_or_none()
    
    if user is None:
        raise credentials_exception
    
    return user


async def get_current_user_optional(
    db: AsyncSession = Depends(get_db),
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security),
) -> Optional[User]:
    """
    Get current user if authenticated, None otherwise
    """
    if not credentials:
        return None
    
    try:
        return await get_current_user(db, credentials)
    except HTTPException:
        return None


def get_llm_client() -> LLMClient:
    """
    Provide LLM client instance
    """
    return LLMClient(
        api_key=settings.OPENAI_API_KEY,
        default_model=settings.DEFAULT_LLM_MODEL,
    )


# =============================================================================
# DEVELOPMENT/TESTING DEPENDENCIES
# =============================================================================

async def get_mock_user(
    db: AsyncSession = Depends(get_db),
) -> User:
    """
    For development: return first user or create one
    """
    from sqlalchemy import select
    
    result = await db.execute(select(User).limit(1))
    user = result.scalar_one_or_none()
    
    if not user:
        # Create a test user
        from uuid import uuid4
        user = User(
            id=uuid4(),
            email="dev@example.com",
            password_hash="not_a_real_hash",
        )
        db.add(user)
        await db.commit()
        await db.refresh(user)
    
    return user
