"""
Profile Routes
CRUD operations for user profiles, education, skills, certifications
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status, Body
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pydantic import BaseModel, HttpUrl, Field, model_validator
from pydantic.config import ConfigDict

from app.api.deps import get_db, get_current_user
from app.db.models import User, Profile, Education, Skill, Certification, Achievement


router = APIRouter()


# =============================================================================
# SCHEMAS
# =============================================================================

class ProfileBase(BaseModel):
    full_name: Optional[str] = None
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    email: Optional[str] = None
    headline: Optional[str] = None
    summary: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin_url: Optional[str] = None
    github_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    website_url: Optional[str] = None


class ProfileCreate(ProfileBase):
    pass


class ProfileUpdate(ProfileBase):
    """All fields optional for updates"""
    pass


class ProfileResponse(ProfileBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class EducationBase(BaseModel):
    institution: str
    degree: str
    field_of_study: str
    start_date: datetime
    end_date: Optional[datetime] = None
    gpa: Optional[float] = None
    honors: Optional[str] = None
    coursework: Optional[List[str]] = None
    description: Optional[str] = None


class EducationCreate(EducationBase):
    pass


class EducationResponse(EducationBase):
    id: str
    user_id: str

    class Config:
        from_attributes = True


# =============================================================================
# HELPER FUNCTIONS
# =============================================================================

def education_to_response(education: Education) -> EducationResponse:
    """Convert Education model to EducationResponse schema"""
    # Convert dates to datetime for response
    start_date_dt = datetime.combine(education.start_date, datetime.min.time()) if education.start_date else None
    end_date_dt = datetime.combine(education.end_date, datetime.min.time()) if education.end_date else None
    
    # Convert honors array to string if single item, or join if multiple
    honors_str = None
    if education.honors:
        honors_str = education.honors[0] if len(education.honors) == 1 else ", ".join(education.honors)
    
    return EducationResponse(
        id=str(education.id),
        user_id=str(education.user_id),
        institution=education.institution,
        degree=education.degree,
        field_of_study=education.field_of_study,
        start_date=start_date_dt,
        end_date=end_date_dt,
        gpa=float(education.gpa) if education.gpa else None,
        coursework=education.relevant_coursework,
        honors=honors_str,
        description=None,  # Not stored in model
    )


class SkillBase(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")
    name: Optional[str] = None
    category: Optional[str] = None  # e.g., "Programming Languages", "Frameworks", "Tools"
    proficiency: Optional[str] = Field(default=None, alias="proficiency_level")  # e.g., "Expert", "Proficient", "Familiar"
    years_experience: Optional[object] = None

    @model_validator(mode="before")
    @classmethod
    def normalize_fields(cls, values):
        if isinstance(values, dict):
            # Fallback field names
            if not values.get("name") and values.get("skill"):
                values["name"] = values.get("skill")
            # normalize proficiency alias
            if "proficiency_level" in values and "proficiency" not in values:
                values["proficiency"] = values["proficiency_level"]
        return values


class SkillCreate(SkillBase):
    pass


class SkillResponse(SkillBase):
    id: str
    user_id: str

    class Config:
        from_attributes = True


class SkillBulkCreate(BaseModel):
    skills: List[SkillCreate]


class CertificationBase(BaseModel):
    name: str
    issuing_organization: str
    issue_date: Optional[datetime] = None
    expiry_date: Optional[datetime] = None
    credential_id: Optional[str] = None
    credential_url: Optional[str] = None


class CertificationCreate(CertificationBase):
    pass


class CertificationResponse(CertificationBase):
    id: str
    user_id: str

    class Config:
        from_attributes = True


class AchievementBase(BaseModel):
    title: str
    description: Optional[str] = None
    achieved_date: Optional[datetime] = None
    category: Optional[str] = None
    url: Optional[str] = None


class AchievementCreate(AchievementBase):
    pass


class AchievementUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    achieved_date: Optional[datetime] = None
    category: Optional[str] = None
    url: Optional[str] = None


class AchievementResponse(AchievementBase):
    id: str
    user_id: str
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class FullProfileResponse(BaseModel):
    profile: Optional[ProfileResponse]
    education: List[EducationResponse]
    skills: List[SkillResponse]
    certifications: List[CertificationResponse]
    achievements: List[AchievementResponse]


def _apply_profile_updates(profile: Profile, update_dict: dict):
    """
    Map request fields onto the Profile model.
    """
    # Map full_name -> first/last names
    if 'full_name' in update_dict:
        full_name = update_dict.pop('full_name') or ''
        parts = full_name.split()
        if parts:
            profile.first_name = parts[0]
            profile.last_name = ' '.join(parts[1:]) if len(parts) > 1 else ""
    
    # Map summary -> summary_base
    if 'summary' in update_dict:
        profile.summary_base = update_dict.pop('summary')
    
    # Map location -> city/state/country (simple comma split)
    if 'location' in update_dict:
        location = update_dict.pop('location')
        if location:
            parts = [p.strip() for p in location.split(',')]
            if len(parts) >= 1:
                profile.location_city = parts[0]
            if len(parts) >= 2:
                profile.location_state = parts[1]
            if len(parts) >= 3:
                profile.location_country = parts[2]
    
    # Map website_url -> personal_website
    if 'website_url' in update_dict:
        profile.personal_website = update_dict.pop('website_url')
    
    # Handle direct field updates (including first/last/email/headline/phone/etc.)
    for key, value in update_dict.items():
        if hasattr(profile, key):
            setattr(profile, key, value)


def _location_str(profile: Profile) -> Optional[str]:
    parts = []
    if profile.location_city:
        parts.append(profile.location_city)
    if profile.location_state:
        parts.append(profile.location_state)
    if profile.location_country:
        parts.append(profile.location_country)
    return ', '.join(parts) if parts else None


def _skill_to_response(skill: Skill) -> SkillResponse:
    return SkillResponse(
        id=str(skill.id),
        user_id=str(skill.user_id),
        name=skill.name,
        category=skill.category,
        proficiency=skill.proficiency_level,
        years_experience=skill.years_experience,
    )


def _create_skill_from_schema(user_id: UUID, skill_data: SkillCreate) -> Skill:
    data = skill_data.model_dump(exclude_unset=True)
    proficiency = data.pop("proficiency", None)
    if proficiency is not None:
        data["proficiency_level"] = proficiency
    
    name_val = data.get("name")
    if not name_val or not str(name_val).strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Skill name is required.",
        )
    data["name"] = str(name_val).strip()
    
    # Default category to "Other" if missing/blank
    category = data.get("category")
    if not category:
        data["category"] = "Other"
    category = data["category"]
    
    # Validate lengths against DB constraints
    name = data.get("name", "")
    if len(name) > 100:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Skill name too long (max 100 characters).",
        )
    if len(category) > 50:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Skill category too long (max 50 characters).",
        )

    years = data.pop("years_experience", None)
    if years == "" or years is None:
        years = None
    elif isinstance(years, str):
        try:
            years = float(years)
        except ValueError:
            years = None
    data["years_experience"] = years
    
    return Skill(
        id=uuid4(),
        user_id=user_id,
        **data,
    )


async def _split_and_create_skills(
    user_id: UUID,
    base_data: dict,
    db: AsyncSession,
) -> List[Skill]:
    """
    If the provided name is too long, try to split by common delimiters and create multiple skills.
    Returns the list of created Skill objects (may be empty if nothing valid).
    """
    import re
    from sqlalchemy import select

    # Fetch existing names to avoid unique violations
    existing = await db.execute(
        select(Skill.name).where(Skill.user_id == user_id)
    )
    existing_names = {n.lower() for (n,) in existing.fetchall() if n}

    created: List[Skill] = []
    name_field = base_data.get("name") or ""
    # Split on comma/semicolon/pipe
    parts = re.split(r"[;,|]", name_field)
    for part in parts:
        nm = part.strip()
        if not nm:
            continue
        if len(nm) > 100:
            nm = nm[:100]
        if nm.lower() in existing_names:
            continue
        loop_data = dict(base_data)
        loop_data["name"] = nm
        try:
            sd = SkillCreate.model_validate(loop_data)
            skill = _create_skill_from_schema(user_id, sd)
            db.add(skill)
            created.append(skill)
            existing_names.add(nm.lower())
        except Exception:
            continue

    if created:
        await db.commit()
        for s in created:
            await db.refresh(s)
    return created


def _achievement_to_response(achievement: Achievement) -> AchievementResponse:
    return AchievementResponse(
        id=str(achievement.id),
        user_id=str(achievement.user_id),
        title=achievement.title,
        description=achievement.description,
        achieved_date=achievement.achieved_date,
        category=achievement.category,
        url=achievement.url,
        created_at=achievement.created_at,
        updated_at=achievement.updated_at,
    )


# =============================================================================
# PROFILE ROUTES
# =============================================================================

@router.get("/", response_model=FullProfileResponse)
async def get_full_profile_root(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get complete user profile including education, skills, certifications
    """
    # Get profile
    result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    
    # Get education
    result = await db.execute(
        select(Education).where(Education.user_id == current_user.id).order_by(Education.end_date.desc().nullsfirst())
    )
    education = result.scalars().all()
    
    # Get skills
    result = await db.execute(
        select(Skill).where(Skill.user_id == current_user.id).order_by(Skill.category, Skill.name)
    )
    skills = result.scalars().all()
    
    # Get certifications
    result = await db.execute(
        select(Certification).where(Certification.user_id == current_user.id).order_by(Certification.issue_date.desc().nullsfirst())
    )
    certifications = result.scalars().all()

    # Get achievements
    result = await db.execute(
        select(Achievement).where(Achievement.user_id == current_user.id).order_by(Achievement.achieved_date.desc().nullsfirst(), Achievement.created_at.desc())
    )
    achievements = result.scalars().all()
    
    # Build location string
    location_parts = []
    if profile:
        if profile.location_city:
            location_parts.append(profile.location_city)
        if profile.location_state:
            location_parts.append(profile.location_state)
        if profile.location_country:
            location_parts.append(profile.location_country)
    location_str = ', '.join(location_parts) if location_parts else None
    
    # Build profile response only if profile exists
    profile_response = None
    if profile:
        profile_response = ProfileResponse(
            id=str(profile.id),
            user_id=str(profile.user_id),
            full_name=' '.join(filter(None, [profile.first_name, profile.last_name])) or None,
            email=profile.email,
            headline=profile.headline,
            summary=profile.summary_base,
            phone=profile.phone,
            location=location_str,
            linkedin_url=profile.linkedin_url,
            github_url=profile.github_url,
            portfolio_url=profile.portfolio_url,
            website_url=profile.personal_website,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )
    
    return FullProfileResponse(
        profile=profile_response,
        education=[
            education_to_response(e)
            for e in education
        ],
        skills=[_skill_to_response(s) for s in skills],
        certifications=[
            CertificationResponse(
                id=str(c.id),
                user_id=str(c.user_id),
                name=c.name,
                issuing_organization=c.issuing_organization,
                issue_date=c.issue_date,
                expiry_date=c.expiration_date,
                credential_id=c.credential_id,
                credential_url=c.credential_url,
            ) for c in certifications
        ],
        achievements=[
            AchievementResponse(
                id=str(a.id),
                user_id=str(a.user_id),
                title=a.title,
                description=a.description,
                achieved_date=a.achieved_date,
                category=a.category,
                url=a.url,
                created_at=a.created_at,
                updated_at=a.updated_at,
            ) for a in achievements
        ],
    )


@router.get("/me", response_model=FullProfileResponse)
async def get_full_profile(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get complete user profile including education, skills, certifications
    """
    # Get profile
    result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    
    # Get education
    result = await db.execute(
        select(Education).where(Education.user_id == current_user.id).order_by(Education.end_date.desc().nullsfirst())
    )
    education = result.scalars().all()
    
    # Get skills
    result = await db.execute(
        select(Skill).where(Skill.user_id == current_user.id).order_by(Skill.category, Skill.name)
    )
    skills = result.scalars().all()
    
    # Get certifications
    result = await db.execute(
        select(Certification).where(Certification.user_id == current_user.id).order_by(Certification.issue_date.desc().nullsfirst())
    )
    certifications = result.scalars().all()

    # Get achievements
    result = await db.execute(
        select(Achievement).where(Achievement.user_id == current_user.id).order_by(Achievement.achieved_date.desc().nullsfirst(), Achievement.created_at.desc())
    )
    achievements = result.scalars().all()
    
    # Build location string
    location_parts = []
    if profile:
        if profile.location_city:
            location_parts.append(profile.location_city)
        if profile.location_state:
            location_parts.append(profile.location_state)
        if profile.location_country:
            location_parts.append(profile.location_country)
    location_str = ', '.join(location_parts) if location_parts else None
    
    # Build profile response only if profile exists
    profile_response = None
    if profile:
        profile_response = ProfileResponse(
            id=str(profile.id),
            user_id=str(profile.user_id),
            full_name=' '.join(filter(None, [profile.first_name, profile.last_name])) or None,
            email=profile.email,
            headline=profile.headline,
            summary=profile.summary_base,
            phone=profile.phone,
            location=location_str,
            linkedin_url=profile.linkedin_url,
            github_url=profile.github_url,
            portfolio_url=profile.portfolio_url,
            website_url=profile.personal_website,
            created_at=profile.created_at,
            updated_at=profile.updated_at,
        )
    
    return FullProfileResponse(
        profile=profile_response,
        education=[
            education_to_response(e)
            for e in education
        ],
        skills=[_skill_to_response(s) for s in skills],
        certifications=[
            CertificationResponse(
                id=str(c.id),
                user_id=str(c.user_id),
                name=c.name,
                issuing_organization=c.issuing_organization,
                issue_date=c.issue_date,
                expiry_date=c.expiration_date,
                credential_id=c.credential_id,
                credential_url=c.credential_url,
            ) for c in certifications
        ],
        achievements=[
            AchievementResponse(
                id=str(a.id),
                user_id=str(a.user_id),
                title=a.title,
                description=a.description,
                achieved_date=a.achieved_date,
                category=a.category,
                url=a.url,
                created_at=a.created_at,
                updated_at=a.updated_at,
            ) for a in achievements
        ],
    )


@router.patch("/me", response_model=ProfileResponse)
async def update_profile(
    profile_data: ProfileUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update basic profile information
    """
    # Get existing profile
    result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    
    if not profile:
        # Create a minimal profile so updates succeed even if one doesn't exist yet
        profile = Profile(
            id=uuid4(),
            user_id=current_user.id,
            first_name=profile_data.first_name or "",
            last_name=profile_data.last_name or "",
            email=profile_data.email or current_user.email,
        )
        db.add(profile)
    
    # Map schema fields to model fields
    update_dict = profile_data.model_dump(exclude_unset=True)
    _apply_profile_updates(profile, update_dict)
    
    await db.commit()
    await db.refresh(profile)
    
    return ProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        full_name=' '.join(filter(None, [profile.first_name, profile.last_name])) or None,
        email=profile.email,
        headline=profile.headline,
        summary=profile.summary_base,
        phone=profile.phone,
        location=_location_str(profile),
        linkedin_url=profile.linkedin_url,
        github_url=profile.github_url,
        portfolio_url=profile.portfolio_url,
        website_url=profile.personal_website,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


@router.post("/basic", response_model=ProfileResponse, status_code=status.HTTP_201_CREATED)
async def create_or_update_profile(
    profile_data: ProfileCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create or update basic profile information
    """
    # Check if profile exists
    result = await db.execute(
        select(Profile).where(Profile.user_id == current_user.id)
    )
    profile = result.scalar_one_or_none()
    
    if profile:
        update_dict = profile_data.model_dump(exclude_unset=True)
        _apply_profile_updates(profile, update_dict)
    else:
        # Create new profile with required fields defaulted
        profile = Profile(
            id=uuid4(),
            user_id=current_user.id,
            first_name=profile_data.first_name or "",
            last_name=profile_data.last_name or "",
            email=profile_data.email or current_user.email,
        )
        _apply_profile_updates(profile, profile_data.model_dump(exclude_unset=True))
        db.add(profile)
    
    await db.commit()
    await db.refresh(profile)
    
    return ProfileResponse(
        id=str(profile.id),
        user_id=str(profile.user_id),
        full_name=' '.join(filter(None, [profile.first_name, profile.last_name])) or None,
        email=profile.email,
        headline=profile.headline,
        summary=profile.summary_base,
        phone=profile.phone,
        location=_location_str(profile),
        linkedin_url=profile.linkedin_url,
        github_url=profile.github_url,
        portfolio_url=profile.portfolio_url,
        website_url=profile.personal_website,
        created_at=profile.created_at,
        updated_at=profile.updated_at,
    )


# =============================================================================
# ACHIEVEMENTS ROUTES
# =============================================================================

@router.get("/achievements", response_model=List[AchievementResponse])
async def list_achievements(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Achievement)
        .where(Achievement.user_id == current_user.id)
        .order_by(Achievement.achieved_date.desc().nullsfirst(), Achievement.created_at.desc())
    )
    achievements = result.scalars().all()
    return [_achievement_to_response(a) for a in achievements]


@router.post("/achievements", response_model=AchievementResponse, status_code=status.HTTP_201_CREATED)
async def create_achievement(
    achievement_data: AchievementCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    achievement = Achievement(
        id=uuid4(),
        user_id=current_user.id,
        title=achievement_data.title,
        description=achievement_data.description,
        achieved_date=achievement_data.achieved_date.date() if isinstance(achievement_data.achieved_date, datetime) else achievement_data.achieved_date,
        category=achievement_data.category,
        url=achievement_data.url,
    )
    db.add(achievement)
    await db.commit()
    await db.refresh(achievement)
    return _achievement_to_response(achievement)


@router.patch("/achievements/{achievement_id}", response_model=AchievementResponse)
async def update_achievement(
    achievement_id: UUID,
    achievement_data: AchievementUpdate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Achievement).where(
            Achievement.id == achievement_id,
            Achievement.user_id == current_user.id,
        )
    )
    achievement = result.scalar_one_or_none()
    if not achievement:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Achievement not found")

    update_dict = achievement_data.model_dump(exclude_unset=True)
    if "achieved_date" in update_dict:
        value = update_dict.pop("achieved_date")
        if value is not None and isinstance(value, datetime):
            achievement.achieved_date = value.date()
        else:
            achievement.achieved_date = value
    for key, value in update_dict.items():
        if hasattr(achievement, key):
            setattr(achievement, key, value)

    await db.commit()
    await db.refresh(achievement)
    return _achievement_to_response(achievement)


@router.delete("/achievements/{achievement_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_achievement(
    achievement_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Achievement).where(
            Achievement.id == achievement_id,
            Achievement.user_id == current_user.id,
        )
    )
    achievement = result.scalar_one_or_none()
    if not achievement:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Achievement not found")

    await db.execute(delete(Achievement).where(Achievement.id == achievement_id))
    await db.commit()
    return


# =============================================================================
# EDUCATION ROUTES
# =============================================================================

@router.get("/education", response_model=List[EducationResponse])
async def get_education(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all education entries for the current user
    """
    result = await db.execute(
        select(Education)
        .where(Education.user_id == current_user.id)
        .order_by(Education.end_date.desc().nullsfirst())
    )
    education_list = result.scalars().all()
    
    return [education_to_response(e) for e in education_list]


@router.post("/education", response_model=EducationResponse, status_code=status.HTTP_201_CREATED)
async def add_education(
    education_data: EducationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Add an education entry
    """
    # Map schema fields to model fields
    education_dict = education_data.model_dump(exclude={'coursework', 'description', 'honors'})
    
    # Convert coursework to relevant_coursework
    if education_data.coursework:
        education_dict['relevant_coursework'] = education_data.coursework
    
    # Convert honors string to array if provided
    if education_data.honors:
        education_dict['honors'] = [education_data.honors] if isinstance(education_data.honors, str) else education_data.honors
    
    # Convert datetime to date for start_date and end_date
    if 'start_date' in education_dict and education_dict['start_date']:
        education_dict['start_date'] = education_dict['start_date'].date() if isinstance(education_dict['start_date'], datetime) else education_dict['start_date']
    if 'end_date' in education_dict and education_dict['end_date']:
        education_dict['end_date'] = education_dict['end_date'].date() if isinstance(education_dict['end_date'], datetime) else education_dict['end_date']
    
    education = Education(
        id=uuid4(),
        user_id=current_user.id,
        **education_dict,
    )
    db.add(education)
    await db.commit()
    await db.refresh(education)
    
    return education_to_response(education)


@router.put("/education/{education_id}", response_model=EducationResponse)
async def update_education(
    education_id: UUID,
    education_data: EducationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update an education entry
    """
    result = await db.execute(
        select(Education).where(
            Education.id == education_id,
            Education.user_id == current_user.id,
        )
    )
    education = result.scalar_one_or_none()
    
    if not education:
        raise HTTPException(status_code=404, detail="Education not found")
    
    # Map schema fields to model fields
    education_dict = education_data.model_dump(exclude={'coursework', 'description', 'honors'})
    
    # Convert coursework to relevant_coursework
    if education_data.coursework:
        education_dict['relevant_coursework'] = education_data.coursework
    
    # Convert honors string to array if provided
    if education_data.honors:
        education_dict['honors'] = [education_data.honors] if isinstance(education_data.honors, str) else education_data.honors
    
    # Convert datetime to date for start_date and end_date
    if 'start_date' in education_dict and education_dict['start_date']:
        education_dict['start_date'] = education_dict['start_date'].date() if isinstance(education_dict['start_date'], datetime) else education_dict['start_date']
    if 'end_date' in education_dict and education_dict['end_date']:
        education_dict['end_date'] = education_dict['end_date'].date() if isinstance(education_dict['end_date'], datetime) else education_dict['end_date']
    
    for key, value in education_dict.items():
        setattr(education, key, value)
    
    await db.commit()
    await db.refresh(education)
    
    return education_to_response(education)


@router.delete("/education/{education_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_education(
    education_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete an education entry
    """
    result = await db.execute(
        delete(Education).where(
            Education.id == education_id,
            Education.user_id == current_user.id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Education not found")
    await db.commit()


# =============================================================================
# SKILLS ROUTES
# =============================================================================

@router.get("/skills", response_model=List[SkillResponse])
async def get_skills(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all skills for the current user
    """
    result = await db.execute(
        select(Skill)
        .where(Skill.user_id == current_user.id)
        .order_by(Skill.category, Skill.name)
    )
    skills_list = result.scalars().all()
    
    return [_skill_to_response(s) for s in skills_list]


@router.post("/skills", response_model=SkillResponse, status_code=status.HTTP_201_CREATED)
async def add_skill(
    payload: object = Body(default_factory=dict),
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Add a single skill. Also accepts the bulk payload shape {"skills": [...]} by taking the first entry.
    """
    raw: object = payload
    if isinstance(payload, dict) and isinstance(payload.get("skills"), list) and payload["skills"]:
        raw = payload["skills"][0]
    if isinstance(raw, str):
        raw = {"name": raw}
    try:
        skill_data = SkillCreate.model_validate(raw or {})
    except Exception:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid skill payload")
    
    # If name is too long, try to split into multiple skills automatically
    if skill_data.name and len(skill_data.name) > 100:
        created = await _split_and_create_skills(current_user.id, skill_data.model_dump(), db)
        if not created:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Skill name too long; please split into shorter skills.",
            )
        return _skill_to_response(created[0])

    skill = _create_skill_from_schema(current_user.id, skill_data)
    db.add(skill)
    await db.commit()
    await db.refresh(skill)
    return _skill_to_response(skill)


@router.post("/skills/bulk", response_model=List[SkillResponse], status_code=status.HTTP_201_CREATED)
async def add_skills_bulk(
    skills_data: SkillBulkCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Add multiple skills at once
    """
    skills: list[Skill] = []
    for skill_data in skills_data.skills:
        skill = _create_skill_from_schema(current_user.id, skill_data)
        db.add(skill)
        skills.append(skill)
    
    await db.commit()
    for skill in skills:
        await db.refresh(skill)
    
    return [_skill_to_response(s) for s in skills]


@router.delete("/skills/{skill_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_skill(
    skill_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a skill
    """
    result = await db.execute(
        delete(Skill).where(
            Skill.id == skill_id,
            Skill.user_id == current_user.id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Skill not found")
    await db.commit()


@router.delete("/skills", status_code=status.HTTP_204_NO_CONTENT)
async def delete_all_skills(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete all skills (useful for re-import)
    """
    await db.execute(
        delete(Skill).where(Skill.user_id == current_user.id)
    )
    await db.commit()


# =============================================================================
# CERTIFICATIONS ROUTES
# =============================================================================

@router.get("/certifications", response_model=List[CertificationResponse])
async def get_certifications(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all certifications for the current user
    """
    result = await db.execute(
        select(Certification)
        .where(Certification.user_id == current_user.id)
        .order_by(Certification.issue_date.desc().nullsfirst())
    )
    certifications = result.scalars().all()
    
    return [
        CertificationResponse(
            id=str(c.id),
            user_id=str(c.user_id),
            name=c.name,
            issuing_organization=c.issuing_organization,
            issue_date=c.issue_date,
            expiry_date=c.expiration_date,
            credential_id=c.credential_id,
            credential_url=c.credential_url,
        ) for c in certifications
    ]


@router.get("/certifications/{cert_id}", response_model=CertificationResponse)
async def get_certification(
    cert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific certification by ID
    """
    result = await db.execute(
        select(Certification).where(
            Certification.id == cert_id,
            Certification.user_id == current_user.id
        )
    )
    certification = result.scalar_one_or_none()
    
    if not certification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certification not found",
        )
    
    return CertificationResponse(
        id=str(certification.id),
        user_id=str(certification.user_id),
        name=certification.name,
        issuing_organization=certification.issuing_organization,
        issue_date=certification.issue_date,
        expiry_date=certification.expiration_date,
        credential_id=certification.credential_id,
        credential_url=certification.credential_url,
    )


@router.post("/certifications", response_model=CertificationResponse, status_code=status.HTTP_201_CREATED)
async def add_certification(
    cert_data: CertificationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Add a certification
    """
    # Map expiry_date to expiration_date
    cert_dict = cert_data.model_dump()
    if 'expiry_date' in cert_dict:
        cert_dict['expiration_date'] = cert_dict.pop('expiry_date')
    
    certification = Certification(
        id=uuid4(),
        user_id=current_user.id,
        **cert_dict,
    )
    db.add(certification)
    await db.commit()
    await db.refresh(certification)
    
    return CertificationResponse(
        id=str(certification.id),
        user_id=str(certification.user_id),
        name=certification.name,
        issuing_organization=certification.issuing_organization,
        issue_date=certification.issue_date,
        expiry_date=certification.expiration_date,
        credential_id=certification.credential_id,
        credential_url=certification.credential_url,
    )


@router.put("/certifications/{cert_id}", response_model=CertificationResponse)
async def update_certification(
    cert_id: UUID,
    cert_data: CertificationCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a certification
    """
    result = await db.execute(
        select(Certification).where(
            Certification.id == cert_id,
            Certification.user_id == current_user.id
        )
    )
    certification = result.scalar_one_or_none()
    
    if not certification:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Certification not found",
        )
    
    # Update fields
    certification.name = cert_data.name
    certification.issuing_organization = cert_data.issuing_organization
    certification.issue_date = cert_data.issue_date
    certification.expiration_date = cert_data.expiry_date
    certification.credential_id = cert_data.credential_id
    certification.credential_url = cert_data.credential_url
    
    await db.commit()
    await db.refresh(certification)
    
    return CertificationResponse(
        id=str(certification.id),
        user_id=str(certification.user_id),
        name=certification.name,
        issuing_organization=certification.issuing_organization,
        issue_date=certification.issue_date,
        expiry_date=certification.expiration_date,
        credential_id=certification.credential_id,
        credential_url=certification.credential_url,
    )


@router.delete("/certifications/{cert_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_certification(
    cert_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a certification
    """
    result = await db.execute(
        delete(Certification).where(
            Certification.id == cert_id,
            Certification.user_id == current_user.id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Certification not found")
    await db.commit()
