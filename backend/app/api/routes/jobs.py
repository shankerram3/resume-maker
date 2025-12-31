"""
Job Description Routes
CRUD operations for job descriptions with LLM analysis
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pydantic import BaseModel, HttpUrl

from app.api.deps import get_db, get_current_user, get_llm_client
from app.db.models import User, JobDescription, GeneratedResume, GeneratedCoverLetter
from app.services.processor import ProcessorService
from app.core.llm import LLMClient


router = APIRouter()


# =============================================================================
# SCHEMAS
# =============================================================================

class JobDescriptionBase(BaseModel):
    company: str
    title: str
    raw_text: str
    url: Optional[str] = None
    location: Optional[str] = None
    salary_range: Optional[str] = None
    notes: Optional[str] = None


class JobDescriptionCreate(JobDescriptionBase):
    auto_analyze: bool = True


class JobDescriptionResponse(JobDescriptionBase):
    id: str
    user_id: str
    extracted_requirements: Optional[dict] = None
    is_analyzed: bool = False
    created_at: datetime
    updated_at: datetime
    resume_count: int = 0

    class Config:
        from_attributes = True


class JobDescriptionDetail(JobDescriptionResponse):
    resumes: List["GeneratedResumeResponse"] = []


class GeneratedResumeResponse(BaseModel):
    id: str
    job_id: str
    version: int
    gap_analysis: Optional[dict] = None
    resume_json: Optional[dict] = None
    is_latest: bool
    created_at: datetime

    class Config:
        from_attributes = True


class AnalyzeResponse(BaseModel):
    job_id: str
    extracted_requirements: dict
    keywords: List[str]
    required_skills: List[str]
    preferred_skills: List[str]
    years_experience: Optional[int]


class JobSearchParams(BaseModel):
    query: Optional[str] = None
    company: Optional[str] = None
    analyzed_only: bool = False
    limit: int = 20
    offset: int = 0


# =============================================================================
# JOB DESCRIPTION ROUTES
# =============================================================================

@router.get("/", response_model=List[JobDescriptionResponse])
async def list_jobs(
    analyzed_only: bool = False,
    limit: int = 20,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all job descriptions for current user
    """
    query = select(JobDescription).where(JobDescription.user_id == current_user.id)
    
    if analyzed_only:
        query = query.where(JobDescription.extracted_requirements.isnot(None))
    
    query = query.order_by(JobDescription.created_at.desc()).offset(offset).limit(limit)
    
    result = await db.execute(query)
    jobs = result.scalars().all()
    
    # Get resume counts
    responses = []
    for job in jobs:
        resume_result = await db.execute(
            select(GeneratedResume).where(GeneratedResume.job_description_id == job.id)
        )
        resume_count = len(resume_result.scalars().all())
        
        responses.append(
            JobDescriptionResponse(
                id=str(job.id),
                user_id=str(job.user_id),
                company=job.company_name,
                title=job.job_title,
                raw_text=job.raw_description,
                url=job.job_url,
                location=job.location,
                salary_range=job.salary_range,
                notes=job.notes,
                extracted_requirements=job.extracted_requirements,
                is_analyzed=bool(job.extracted_requirements),
                created_at=job.created_at,
                updated_at=job.updated_at,
                resume_count=resume_count,
            )
        )
    
    return responses


@router.post("/", response_model=JobDescriptionResponse, status_code=status.HTTP_201_CREATED)
async def create_job(
    job_data: JobDescriptionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm_client: LLMClient = Depends(get_llm_client),
):
    """
    Create a new job description, optionally auto-analyzing it
    """
    job = JobDescription(
        id=uuid4(),
        user_id=current_user.id,
        company_name=job_data.company,
        job_title=job_data.title,
        raw_description=job_data.raw_text,
        job_url=job_data.url,
        location=job_data.location,
        salary_range=job_data.salary_range,
        notes=job_data.notes,
    )
    db.add(job)
    
    await db.commit()
    await db.refresh(job)
    
    # Auto-analyze if requested (after job is persisted)
    if job_data.auto_analyze:
        processor = ProcessorService(llm_client)
        await processor.analyze_job_description(db, job.id, current_user.id)
        await db.commit()
        await db.refresh(job)
    
    return JobDescriptionResponse(
        id=str(job.id),
        user_id=str(job.user_id),
        company=job.company_name,
        title=job.job_title,
        raw_text=job.raw_description,
        url=job.job_url,
        location=job.location,
        salary_range=job.salary_range,
        notes=job.notes,
        extracted_requirements=job.extracted_requirements,
        is_analyzed=bool(job.extracted_requirements),
        created_at=job.created_at,
        updated_at=job.updated_at,
        resume_count=0,
    )


@router.get("/{job_id}", response_model=JobDescriptionDetail)
async def get_job(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific job description with generated resumes
    """
    result = await db.execute(
        select(JobDescription)
        .where(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job description not found")
    
    # Get generated resumes
    resume_result = await db.execute(
        select(GeneratedResume)
        .where(GeneratedResume.job_description_id == job_id)
        .order_by(GeneratedResume.version.desc())
    )
    resumes = resume_result.scalars().all()
    
    return JobDescriptionDetail(
        id=str(job.id),
        user_id=str(job.user_id),
        company=job.company_name,
        title=job.job_title,
        raw_text=job.raw_description,
        url=job.job_url,
        location=job.location,
        salary_range=job.salary_range,
        notes=job.notes,
        extracted_requirements=job.extracted_requirements,
        is_analyzed=bool(job.extracted_requirements),
        created_at=job.created_at,
        updated_at=job.updated_at,
        resume_count=len(resumes),
        resumes=[
            GeneratedResumeResponse(
                id=str(r.id),
                job_id=str(r.job_description_id),
                version=r.version,
                gap_analysis=r.gap_analysis,
                resume_json=r.resume_json,
                is_latest=r.is_latest,
                created_at=r.created_at,
            ) for r in resumes
        ],
    )


@router.put("/{job_id}", response_model=JobDescriptionResponse)
async def update_job(
    job_id: UUID,
    job_data: JobDescriptionCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm_client: LLMClient = Depends(get_llm_client),
):
    """
    Update a job description
    """
    result = await db.execute(
        select(JobDescription)
        .where(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job description not found")
    
    # Update fields
    job.company_name = job_data.company
    job.job_title = job_data.title
    job.raw_description = job_data.raw_text
    job.job_url = job_data.url
    job.location = job_data.location
    job.salary_range = job_data.salary_range
    job.notes = job_data.notes
    
    # Re-analyze if text changed
    if job_data.auto_analyze:
        processor = ProcessorService(llm_client)
        await processor.analyze_job_description(db, job.id, current_user.id)
    
    await db.commit()
    await db.refresh(job)
    
    # Get resume count
    resume_result = await db.execute(
        select(GeneratedResume).where(GeneratedResume.job_description_id == job_id)
    )
    resume_count = len(resume_result.scalars().all())
    
    return JobDescriptionResponse(
        id=str(job.id),
        user_id=str(job.user_id),
        company=job.company_name,
        title=job.job_title,
        raw_text=job.raw_description,
        url=job.job_url,
        location=job.location,
        salary_range=job.salary_range,
        notes=job.notes,
        extracted_requirements=job.extracted_requirements,
        is_analyzed=bool(job.extracted_requirements),
        created_at=job.created_at,
        updated_at=job.updated_at,
        resume_count=resume_count,
    )


@router.delete("/{job_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_job(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a job description and all generated resumes
    """
    result = await db.execute(
        delete(JobDescription).where(
            JobDescription.id == job_id,
            JobDescription.user_id == current_user.id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Job description not found")
    await db.commit()


# =============================================================================
# ANALYSIS ROUTES
# =============================================================================

@router.post("/{job_id}/analyze", response_model=AnalyzeResponse)
async def analyze_job(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm_client: LLMClient = Depends(get_llm_client),
):
    """
    Analyze a job description to extract requirements
    """
    result = await db.execute(
        select(JobDescription)
        .where(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
    )
    job = result.scalar_one_or_none()
    
    if not job:
        raise HTTPException(status_code=404, detail="Job description not found")
    
    processor = ProcessorService(llm_client)
    await processor.analyze_job_description(db, job_id, current_user.id)
    
    await db.commit()
    await db.refresh(job)
    
    requirements = job.extracted_requirements or {}
    
    return AnalyzeResponse(
        job_id=str(job.id),
        extracted_requirements=requirements,
        keywords=requirements.get("keywords", []),
        required_skills=requirements.get("required_skills", []),
        preferred_skills=requirements.get("preferred_skills", []),
        years_experience=requirements.get("years_experience"),
    )


# =============================================================================
# RESUME HISTORY ROUTES
# =============================================================================

@router.get("/{job_id}/resumes", response_model=List[GeneratedResumeResponse])
async def list_generated_resumes(
    job_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    List all generated resumes for a job description
    """
    # Verify job belongs to user
    result = await db.execute(
        select(JobDescription)
        .where(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Job description not found")
    
    # Get resumes
    result = await db.execute(
        select(GeneratedResume)
        .where(GeneratedResume.job_description_id == job_id)
        .order_by(GeneratedResume.version.desc())
    )
    resumes = result.scalars().all()
    
    return [
        GeneratedResumeResponse(
            id=str(r.id),
            job_id=str(r.job_description_id),
            version=r.version,
            gap_analysis=r.gap_analysis,
            resume_json=r.resume_json,
            is_latest=r.is_latest,
            created_at=r.created_at,
        ) for r in resumes
    ]


@router.delete("/{job_id}/resumes/{resume_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_generated_resume(
    job_id: UUID,
    resume_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a generated resume
    """
    # Verify job belongs to user
    result = await db.execute(
        select(JobDescription)
        .where(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Job description not found")
    
    result = await db.execute(
        delete(GeneratedResume).where(
            GeneratedResume.id == resume_id,
            GeneratedResume.job_description_id == job_id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Resume not found")
    await db.commit()
