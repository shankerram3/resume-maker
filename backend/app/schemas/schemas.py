from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Dict, Any
from datetime import datetime


# Bullet Point Schemas
class BulletPointBase(BaseModel):
    content: str = Field(..., min_length=10, max_length=500)
    categories: List[str] = Field(default_factory=list)
    tags: List[str] = Field(default_factory=list)
    metrics: Optional[str] = None
    impact_score: Optional[float] = Field(default=0.0, ge=0, le=10)


class BulletPointCreate(BulletPointBase):
    source_job_description: Optional[str] = None


class BulletPointUpdate(BaseModel):
    content: Optional[str] = None
    categories: Optional[List[str]] = None
    tags: Optional[List[str]] = None
    metrics: Optional[str] = None
    impact_score: Optional[float] = None


class BulletPointResponse(BulletPointBase):
    id: int
    times_used: int
    last_used: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


# Job Description Schemas
class JobDescriptionCreate(BaseModel):
    raw_text: str = Field(..., min_length=50)
    title: Optional[str] = None
    company: Optional[str] = None
    source_url: Optional[str] = None


class JobDescriptionResponse(BaseModel):
    id: int
    raw_text: str
    title: Optional[str]
    company: Optional[str]
    required_skills: List[str]
    preferred_skills: List[str]
    keywords: List[str]
    created_at: datetime
    
    class Config:
        from_attributes = True


# Resume Schemas
class PersonalInfo(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    website: Optional[str] = None


class ExperienceEntry(BaseModel):
    job_title: str
    company: str
    date_range: str
    bullet_ids: List[int]  # IDs of bullets to use
    section: str = "experience"  # experience, projects, etc.


class ResumeGenerateRequest(BaseModel):
    job_description: str
    personal_info: PersonalInfo
    summary: Optional[str] = None
    experiences: List[ExperienceEntry]
    template: str = "modern"
    max_bullets_per_job: int = Field(default=4, ge=1, le=10)
    auto_select_bullets: bool = True  # Use AI to select best bullets


class ResumeUpdate(BaseModel):
    summary: Optional[str] = None
    template: Optional[str] = None
    is_favorite: Optional[bool] = None
    status: Optional[str] = None


class ResumeBulletResponse(BaseModel):
    id: int
    content: str
    section: str
    job_title: Optional[str]
    company: Optional[str]
    date_range: Optional[str]
    relevance_score: float
    
    class Config:
        from_attributes = True


class ResumeResponse(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str]
    location: Optional[str]
    summary: Optional[str]
    template: str
    ats_score: Optional[float]
    total_bullets: int
    is_favorite: bool
    status: str
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


class ResumeDetailResponse(ResumeResponse):
    bullets: List[ResumeBulletResponse]
    job_description: Optional[JobDescriptionResponse]
    keyword_density: Optional[Dict]


# Application Tracking Schemas
class ApplicationCreate(BaseModel):
    resume_id: int
    company: str
    position: str
    location: Optional[str] = None
    application_url: Optional[str] = None
    notes: Optional[str] = None
    cover_letter: Optional[str] = None


class ApplicationUpdate(BaseModel):
    status: Optional[str] = None
    notes: Optional[str] = None
    received_response: Optional[bool] = None
    response_date: Optional[datetime] = None
    last_contact: Optional[datetime] = None


class ApplicationResponse(BaseModel):
    id: int
    company: str
    position: str
    location: Optional[str]
    status: str
    applied_date: datetime
    received_response: bool
    response_date: Optional[datetime]
    created_at: datetime
    
    class Config:
        from_attributes = True


# User Profile Schemas
class EducationEntry(BaseModel):
    degree: str
    field: str
    institution: str
    location: str
    graduation_date: str
    gpa: Optional[str] = None
    relevant_coursework: Optional[List[str]] = None


class WorkHistoryEntry(BaseModel):
    title: str
    company: str
    location: str
    start_date: str
    end_date: Optional[str] = None
    description: Optional[str] = None


class UserProfileCreate(BaseModel):
    name: str
    email: EmailStr
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    website: Optional[str] = None
    default_summary: Optional[str] = None
    education: Optional[List[EducationEntry]] = None
    technical_skills: List[str] = Field(default_factory=list)
    soft_skills: List[str] = Field(default_factory=list)
    work_history: Optional[List[WorkHistoryEntry]] = None


class UserProfileResponse(UserProfileCreate):
    id: int
    created_at: datetime
    updated_at: Optional[datetime]
    
    class Config:
        from_attributes = True


# Analytics Schemas
class AnalyticsResponse(BaseModel):
    total_applications: int
    response_rate: float
    applications_by_status: Dict[str, int]
    avg_time_to_response: Optional[float]
    top_companies: List[Dict[str, int]]
    applications_over_time: List[Dict[str, Any]]


# Bulk Operations
class BulkBulletCreate(BaseModel):
    bullets: List[BulletPointCreate]


class BulkBulletResponse(BaseModel):
    created: int
    failed: int
    bullet_ids: List[int]
