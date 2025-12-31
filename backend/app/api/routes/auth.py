"""
Authentication Routes
Register, login, and JWT token management
"""
from datetime import datetime, timedelta
from typing import Optional
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pydantic import BaseModel, EmailStr
from jose import jwt
from passlib.context import CryptContext

from app.api.deps import get_db, get_current_user
from app.db.models import User, Profile
from app.config import settings


router = APIRouter()
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# =============================================================================
# SCHEMAS
# =============================================================================

class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: Optional[str] = None


class UserResponse(BaseModel):
    id: str
    email: str
    full_name: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in: int
    user: UserResponse


class UserUpdate(BaseModel):
    full_name: Optional[str] = None
    email: Optional[EmailStr] = None


# =============================================================================
# HELPERS
# =============================================================================

def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def create_access_token(user_id: str, expires_delta: Optional[timedelta] = None) -> str:
    expire = datetime.utcnow() + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode = {"sub": user_id, "exp": expire}
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# =============================================================================
# ROUTES
# =============================================================================

@router.post("/register", response_model=Token, status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: AsyncSession = Depends(get_db),
):
    """
    Register a new user account
    """
    # Check if email already exists
    result = await db.execute(
        select(User).where(User.email == user_data.email)
    )
    if result.scalar_one_or_none():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered",
        )
    
    # Create user
    user = User(
        id=uuid4(),
        email=user_data.email,
        password_hash=hash_password(user_data.password),
    )
    db.add(user)
    await db.flush()  # Flush to get user.id
    
    # Create profile if full_name is provided
    full_name = None
    if user_data.full_name:
        # Split full_name into first_name and last_name
        name_parts = user_data.full_name.strip().split(maxsplit=1)
        first_name = name_parts[0] if name_parts else ""
        last_name = name_parts[1] if len(name_parts) > 1 else ""
        
        profile = Profile(
            user_id=user.id,
            first_name=first_name,
            last_name=last_name,
            email=user_data.email,
        )
        db.add(profile)
        full_name = user_data.full_name
    
    await db.commit()
    await db.refresh(user)
    
    # Generate token
    access_token = create_access_token(str(user.id))
    
    return Token(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse(
            id=str(user.id),
            email=user.email,
            full_name=full_name,
            created_at=user.created_at,
        ),
    )


@router.post("/login", response_model=Token)
async def login(
    form_data: OAuth2PasswordRequestForm = Depends(),
    db: AsyncSession = Depends(get_db),
):
    """
    Login with email and password
    """
    # Find user with profile relationship loaded
    result = await db.execute(
        select(User)
        .options(selectinload(User.profile))
        .where(User.email == form_data.username)
    )
    user = result.scalar_one_or_none()
    
    if not user or not verify_password(form_data.password, user.password_hash):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )
    
    # Generate token
    access_token = create_access_token(str(user.id))
    
    # Get full_name from profile if it exists
    full_name = None
    if user.profile:
        full_name = f"{user.profile.first_name} {user.profile.last_name}".strip()
    
    return Token(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse(
            id=str(user.id),
            email=user.email,
            full_name=full_name,
            created_at=user.created_at,
        ),
    )


@router.get("/me", response_model=UserResponse)
async def get_current_user_info(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get current authenticated user info
    """
    # Load profile relationship
    await db.refresh(current_user, ["profile"])
    
    # Get full_name from profile if it exists
    full_name = None
    if current_user.profile:
        full_name = f"{current_user.profile.first_name} {current_user.profile.last_name}".strip()
    
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        full_name=full_name,
        created_at=current_user.created_at,
    )


@router.patch("/me", response_model=UserResponse)
async def update_current_user(
    update_data: UserUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update current user info
    """
    # Load profile relationship
    await db.refresh(current_user, ["profile"])
    
    if update_data.full_name is not None:
        # Update or create profile
        if current_user.profile:
            # Split full_name into first_name and last_name
            name_parts = update_data.full_name.strip().split(maxsplit=1)
            current_user.profile.first_name = name_parts[0] if name_parts else ""
            current_user.profile.last_name = name_parts[1] if len(name_parts) > 1 else ""
        else:
            # Create new profile
            name_parts = update_data.full_name.strip().split(maxsplit=1)
            profile = Profile(
                user_id=current_user.id,
                first_name=name_parts[0] if name_parts else "",
                last_name=name_parts[1] if len(name_parts) > 1 else "",
                email=current_user.email,
            )
            db.add(profile)
    
    if update_data.email is not None:
        # Check if new email already exists
        result = await db.execute(
            select(User).where(
                User.email == update_data.email,
                User.id != current_user.id,
            )
        )
        if result.scalar_one_or_none():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Email already in use",
            )
        current_user.email = update_data.email
        # Update profile email if it exists
        if current_user.profile:
            current_user.profile.email = update_data.email
    
    await db.commit()
    await db.refresh(current_user, ["profile"])
    
    # Get full_name from profile if it exists
    full_name = None
    if current_user.profile:
        full_name = f"{current_user.profile.first_name} {current_user.profile.last_name}".strip()
    
    return UserResponse(
        id=str(current_user.id),
        email=current_user.email,
        full_name=full_name,
        created_at=current_user.created_at,
    )


@router.post("/refresh", response_model=Token)
async def refresh_token(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Refresh access token
    """
    # Load profile relationship
    await db.refresh(current_user, ["profile"])
    
    # Get full_name from profile if it exists
    full_name = None
    if current_user.profile:
        full_name = f"{current_user.profile.first_name} {current_user.profile.last_name}".strip()
    
    access_token = create_access_token(str(current_user.id))
    
    return Token(
        access_token=access_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse(
            id=str(current_user.id),
            email=current_user.email,
            full_name=full_name,
            created_at=current_user.created_at,
        ),
    )
