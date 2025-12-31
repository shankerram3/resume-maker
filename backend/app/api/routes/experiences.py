"""
Experience Routes
CRUD operations for work experiences and projects with LLM processing
"""
from datetime import datetime
from typing import List, Optional
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from sqlalchemy import select, delete, or_
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from pydantic import BaseModel

from app.api.deps import get_db, get_current_user, get_llm_client
from app.db.database import async_session_maker
from app.db.models import User, Experience, ExperienceBullet, Project, ProjectBullet
from app.services.processor import ProcessorService
from app.services.optimizer import OptimizerService
from app.core.llm import LLMClient


router = APIRouter()


# =============================================================================
# SCHEMAS
# =============================================================================

class ExperienceBulletBase(BaseModel):
    original_text: str
    optimized_text: Optional[str] = None
    category: Optional[str] = None  # technical, leadership, impact, collaboration
    is_active: bool = True


class ExperienceBulletCreate(ExperienceBulletBase):
    pass


class ExperienceBulletResponse(ExperienceBulletBase):
    id: str
    experience_id: str
    action_verb: Optional[str] = None
    keywords: Optional[List[str]] = None
    has_placeholder: bool = False

    class Config:
        from_attributes = True


class ExperienceBase(BaseModel):
    company: str
    title: str
    location: Optional[str] = None
    start_date: datetime
    end_date: Optional[datetime] = None
    is_current: bool = False
    raw_description: Optional[str] = None


class ExperienceCreate(ExperienceBase):
    bullets: Optional[List[ExperienceBulletCreate]] = None


class ExperienceResponse(ExperienceBase):
    id: str
    user_id: str
    processed_metadata: Optional[dict] = None
    is_processed: bool = False
    bullets: List[ExperienceBulletResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProjectBulletBase(BaseModel):
    original_text: str
    optimized_text: Optional[str] = None
    category: Optional[str] = None
    is_active: bool = True


class ProjectBulletCreate(ProjectBulletBase):
    pass


class ProjectBulletResponse(ProjectBulletBase):
    id: str
    project_id: str
    action_verb: Optional[str] = None
    keywords: Optional[List[str]] = None

    class Config:
        from_attributes = True


class ProjectBase(BaseModel):
    name: str
    description: Optional[str] = None
    tech_stack: Optional[List[str]] = None
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    url: Optional[str] = None
    github_url: Optional[str] = None


class ProjectCreate(ProjectBase):
    bullets: Optional[List[ProjectBulletCreate]] = None


class ProjectResponse(ProjectBase):
    id: str
    user_id: str
    processed_metadata: Optional[dict] = None
    bullets: List[ProjectBulletResponse] = []
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ProcessRequest(BaseModel):
    optimize_bullets: bool = True


class OptimizeBulletsRequest(BaseModel):
    target_keywords: Optional[List[str]] = None


# =============================================================================
# PROJECT ROUTES
# =============================================================================

@router.get("/projects", response_model=List[ProjectResponse])
async def list_projects(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all projects for current user
    """
    result = await db.execute(
        select(Project)
        .where(Project.user_id == current_user.id)
        .options(selectinload(Project.bullets))
        .order_by(Project.end_date.desc().nullsfirst())
    )
    projects = result.scalars().all()
    
    return [_project_to_response(proj) for proj in projects]


@router.post("/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new project
    """
    # Map schema fields to model fields
    project = Project(
        id=uuid4(),
        user_id=current_user.id,
        name=project_data.name,
        raw_description=project_data.description,  # description -> raw_description
        tech_stack=project_data.tech_stack,
        start_date=project_data.start_date.date() if project_data.start_date else None,
        end_date=project_data.end_date.date() if project_data.end_date else None,
        demo_url=project_data.url,  # url -> demo_url
        github_url=project_data.github_url,
    )
    db.add(project)
    
    # Add bullets if provided
    if project_data.bullets:
        for bullet_data in project_data.bullets:
            bullet = ProjectBullet(
                id=uuid4(),
                project_id=project.id,
                user_id=current_user.id,
                original_text=bullet_data.original_text,
                optimized_text=bullet_data.optimized_text,
                category=bullet_data.category,
                is_primary=bullet_data.is_active,
            )
            db.add(bullet)
    
    await db.commit()
    
    # Reload with bullets
    result = await db.execute(
        select(Project)
        .where(Project.id == project.id)
        .options(selectinload(Project.bullets))
    )
    project = result.scalar_one()
    
    return _project_to_response(project)


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific project by ID
    """
    result = await db.execute(
        select(Project)
        .where(Project.id == project_id, Project.user_id == current_user.id)
        .options(selectinload(Project.bullets))
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    
    return _project_to_response(project)


@router.put("/projects/{project_id}", response_model=ProjectResponse)
async def update_project(
    project_id: UUID,
    project_data: ProjectCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a project
    """
    result = await db.execute(
        select(Project)
        .where(Project.id == project_id, Project.user_id == current_user.id)
        .options(selectinload(Project.bullets))
    )
    project = result.scalar_one_or_none()
    
    if not project:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Project not found",
        )
    
    # Update project fields (map schema to model)
    project.name = project_data.name
    project.raw_description = project_data.description  # description -> raw_description
    project.tech_stack = project_data.tech_stack
    project.start_date = project_data.start_date.date() if project_data.start_date else None
    project.end_date = project_data.end_date.date() if project_data.end_date else None
    project.demo_url = project_data.url  # url -> demo_url
    project.github_url = project_data.github_url
    
    # Update bullets if provided
    if project_data.bullets is not None:
        # Delete existing bullets
        await db.execute(
            delete(ProjectBullet).where(ProjectBullet.project_id == project.id)
        )
        
        # Add new bullets
        for bullet_data in project_data.bullets:
            bullet = ProjectBullet(
                id=uuid4(),
                project_id=project.id,
                user_id=current_user.id,
                original_text=bullet_data.original_text,
                optimized_text=bullet_data.optimized_text,
                category=bullet_data.category,
                is_primary=bullet_data.is_active,
            )
            db.add(bullet)
    
    await db.commit()
    await db.refresh(project)
    
    # Reload with bullets
    result = await db.execute(
        select(Project)
        .where(Project.id == project.id)
        .options(selectinload(Project.bullets))
    )
    project = result.scalar_one()
    
    return _project_to_response(project)


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a project
    """
    result = await db.execute(
        delete(Project).where(
            Project.id == project_id,
            Project.user_id == current_user.id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Project not found")
    await db.commit()


# =============================================================================
# EXPERIENCE ROUTES
# =============================================================================

@router.get("/", response_model=List[ExperienceResponse])
@router.get("/experiences", response_model=List[ExperienceResponse])
async def list_experiences(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get all experiences for current user
    """
    result = await db.execute(
        select(Experience)
        .where(Experience.user_id == current_user.id)
        .options(selectinload(Experience.bullets))
        .order_by(Experience.end_date.desc().nullsfirst())
    )
    experiences = result.scalars().all()
    
    return [_experience_to_response(exp) for exp in experiences]


@router.post("/", response_model=ExperienceResponse, status_code=status.HTTP_201_CREATED)
async def create_experience(
    experience_data: ExperienceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Create a new work experience
    """
    # Create experience
    experience = Experience(
        id=uuid4(),
        user_id=current_user.id,
        company_name=experience_data.company,
        job_title=experience_data.title,
        location=experience_data.location,
        start_date=experience_data.start_date.date() if experience_data.start_date else None,
        end_date=experience_data.end_date.date() if experience_data.end_date else None,
        is_current=experience_data.is_current,
        raw_description=experience_data.raw_description,
    )
    db.add(experience)
    
    # Add bullets if provided
    if experience_data.bullets:
        for bullet_data in experience_data.bullets:
            bullet = ExperienceBullet(
                id=uuid4(),
                experience_id=experience.id,
                user_id=current_user.id,
                original_text=bullet_data.original_text,
                optimized_text=bullet_data.optimized_text,
                category=bullet_data.category,
                is_primary=bullet_data.is_active,
            )
            db.add(bullet)
    
    await db.commit()
    
    # Reload with bullets
    result = await db.execute(
        select(Experience)
        .where(Experience.id == experience.id)
        .options(selectinload(Experience.bullets))
    )
    experience = result.scalar_one()
    
    return _experience_to_response(experience)


@router.get("/{experience_id}", response_model=ExperienceResponse)
async def get_experience(
    experience_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Get a specific experience
    """
    result = await db.execute(
        select(Experience)
        .where(Experience.id == experience_id, Experience.user_id == current_user.id)
        .options(selectinload(Experience.bullets))
    )
    experience = result.scalar_one_or_none()
    
    if not experience:
        raise HTTPException(status_code=404, detail="Experience not found")
    
    return _experience_to_response(experience)


@router.put("/{experience_id}", response_model=ExperienceResponse)
async def update_experience(
    experience_id: UUID,
    experience_data: ExperienceCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update an experience
    """
    result = await db.execute(
        select(Experience)
        .where(Experience.id == experience_id, Experience.user_id == current_user.id)
        .options(selectinload(Experience.bullets))
    )
    experience = result.scalar_one_or_none()
    
    if not experience:
        raise HTTPException(status_code=404, detail="Experience not found")
    
    # Update fields
    experience.company_name = experience_data.company
    experience.job_title = experience_data.title
    experience.location = experience_data.location
    experience.start_date = experience_data.start_date.date() if experience_data.start_date else None
    experience.end_date = experience_data.end_date.date() if experience_data.end_date else None
    experience.is_current = experience_data.is_current
    experience.raw_description = experience_data.raw_description
    
    # Mark as needing reprocessing if description changed
    experience.processed_metadata = {}
    
    await db.commit()
    await db.refresh(experience)
    
    return _experience_to_response(experience)


@router.delete("/{experience_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_experience(
    experience_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete an experience and all its bullets
    """
    result = await db.execute(
        delete(Experience).where(
            Experience.id == experience_id,
            Experience.user_id == current_user.id,
        )
    )
    if result.rowcount == 0:
        raise HTTPException(status_code=404, detail="Experience not found")
    await db.commit()


# =============================================================================
# EXPERIENCE BULLET ROUTES
# =============================================================================

@router.post("/{experience_id}/bullets", response_model=ExperienceBulletResponse)
async def add_bullet(
    experience_id: UUID,
    bullet_data: ExperienceBulletCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Add a bullet point to an experience
    """
    # Verify experience belongs to user
    result = await db.execute(
        select(Experience).where(
            Experience.id == experience_id,
            Experience.user_id == current_user.id,
        )
    )
    if not result.scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Experience not found")
    
    bullet = ExperienceBullet(
        id=uuid4(),
        experience_id=experience_id,
        user_id=current_user.id,
        original_text=bullet_data.original_text,
        optimized_text=bullet_data.optimized_text,
        category=bullet_data.category,
        is_primary=bullet_data.is_active,
    )
    db.add(bullet)
    await db.commit()
    await db.refresh(bullet)
    
    return _bullet_to_response(bullet)


@router.put("/bullets/{bullet_id}", response_model=ExperienceBulletResponse)
async def update_bullet(
    bullet_id: UUID,
    bullet_data: ExperienceBulletCreate,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Update a bullet point
    """
    result = await db.execute(
        select(ExperienceBullet)
        .join(Experience)
        .where(
            ExperienceBullet.id == bullet_id,
            Experience.user_id == current_user.id,
        )
    )
    bullet = result.scalar_one_or_none()
    
    if not bullet:
        raise HTTPException(status_code=404, detail="Bullet not found")
    
    bullet.original_text = bullet_data.original_text
    bullet.optimized_text = bullet_data.optimized_text
    bullet.category = bullet_data.category
    bullet.is_primary = bullet_data.is_active
    
    await db.commit()
    await db.refresh(bullet)
    
    return _bullet_to_response(bullet)


@router.delete("/bullets/{bullet_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_bullet(
    bullet_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
):
    """
    Delete a bullet point
    """
    result = await db.execute(
        select(ExperienceBullet)
        .join(Experience)
        .where(
            ExperienceBullet.id == bullet_id,
            Experience.user_id == current_user.id,
        )
    )
    bullet = result.scalar_one_or_none()
    
    if not bullet:
        raise HTTPException(status_code=404, detail="Bullet not found")
    
    # Use execute with delete() instead of db.delete() which doesn't exist
    await db.execute(
        delete(ExperienceBullet).where(ExperienceBullet.id == bullet_id)
    )
    await db.commit()


# =============================================================================
# LLM PROCESSING ROUTES
# =============================================================================

@router.post("/{experience_id}/process", response_model=ExperienceResponse)
async def process_experience(
    experience_id: UUID,
    request: Optional[ProcessRequest] = None,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm_client: LLMClient = Depends(get_llm_client),
):
    """
    Process experience with LLM to extract metadata and optionally optimize bullets
    """
    result = await db.execute(
        select(Experience)
        .where(Experience.id == experience_id, Experience.user_id == current_user.id)
        .options(selectinload(Experience.bullets))
    )
    experience = result.scalar_one_or_none()
    
    if not experience:
        raise HTTPException(status_code=404, detail="Experience not found")
    
    processor = ProcessorService(llm_client)
    
    # Process experience to extract metadata
    await processor.process_experience(db, experience.id, current_user.id)
    
    # Optionally generate/optimize bullets
    if not request or request.optimize_bullets:
        optimizer = OptimizerService(llm_client)
        if experience.bullets:
            await optimizer.optimize_bullets(db, experience.id, current_user.id)
        else:
            await optimizer.create_bullets_from_description(
                db,
                experience.id,
                current_user.id,
                num_bullets=5,
            )
    
    await db.commit()
    await db.refresh(experience)
    
    return _experience_to_response(experience)


@router.post("/{experience_id}/optimize-bullets", response_model=ExperienceResponse)
async def optimize_experience_bullets(
    experience_id: UUID,
    request: OptimizeBulletsRequest,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm_client: LLMClient = Depends(get_llm_client),
):
    """
    Optimize bullet points for an experience, optionally targeting specific keywords
    """
    result = await db.execute(
        select(Experience)
        .where(Experience.id == experience_id, Experience.user_id == current_user.id)
        .options(selectinload(Experience.bullets))
    )
    experience = result.scalar_one_or_none()
    
    if not experience:
        raise HTTPException(status_code=404, detail="Experience not found")
    
    optimizer = OptimizerService(llm_client)
    await optimizer.optimize_bullets(db, experience.id, current_user.id)
    
    await db.commit()
    await db.refresh(experience)
    
    return _experience_to_response(experience)


@router.post("/{experience_id}/generate-bullets", response_model=ExperienceResponse)
async def generate_bullets_from_description(
    experience_id: UUID,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm_client: LLMClient = Depends(get_llm_client),
):
    """
    Auto-generate bullet points from raw description using LLM
    """
    result = await db.execute(
        select(Experience)
        .where(Experience.id == experience_id, Experience.user_id == current_user.id)
        .options(selectinload(Experience.bullets))
    )
    experience = result.scalar_one_or_none()
    
    if not experience:
        raise HTTPException(status_code=404, detail="Experience not found")
    
    if not experience.raw_description:
        raise HTTPException(
            status_code=400,
            detail="Experience has no raw description to generate bullets from",
        )
    
    optimizer = OptimizerService(llm_client)
    bullets = await optimizer.create_bullets_from_description(
        db,
        experience.id,
        current_user.id,
        num_bullets=5,
    )
    
    await db.commit()
    await db.refresh(experience)
    
    return _experience_to_response(experience)


@router.post("/batch-process", response_model=dict)
async def batch_process_experiences(
    background_tasks: BackgroundTasks,
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
    llm_client: LLMClient = Depends(get_llm_client),
):
    """
    Process all unprocessed experiences in the background
    """
    processor = ProcessorService(llm_client)
    
    # Count unprocessed (check if processed_metadata is None or empty)
    result = await db.execute(
        select(Experience)
        .where(
            Experience.user_id == current_user.id,
            or_(
                Experience.processed_metadata.is_(None),
                Experience.processed_metadata == {}
            )
        )
    )
    unprocessed = result.scalars().all()
    
    if not unprocessed:
        return {"message": "All experiences already processed", "count": 0}
    
    # Process in background
    async def process_all():
        # Create a new database session for the background task
        async with async_session_maker() as bg_db:
            await processor.batch_process_experiences(bg_db, current_user.id)
    
    background_tasks.add_task(process_all)
    
    return {
        "message": f"Processing {len(unprocessed)} experiences in background",
        "count": len(unprocessed),
    }


# HELPERS
# =============================================================================

def _experience_to_response(experience: Experience) -> ExperienceResponse:
    start_date_dt = datetime.combine(experience.start_date, datetime.min.time()) if experience.start_date else None
    end_date_dt = datetime.combine(experience.end_date, datetime.min.time()) if experience.end_date else None
    return ExperienceResponse(
        id=str(experience.id),
        user_id=str(experience.user_id),
        company=experience.company_name,
        title=experience.job_title,
        location=experience.location,
        start_date=start_date_dt,
        end_date=end_date_dt,
        is_current=experience.is_current,
        raw_description=experience.raw_description,
        processed_metadata=experience.processed_metadata,
        is_processed=bool(experience.processed_metadata),
        bullets=[_bullet_to_response(b) for b in experience.bullets],
        created_at=experience.created_at,
        updated_at=experience.updated_at,
    )


def _bullet_to_response(bullet: ExperienceBullet) -> ExperienceBulletResponse:
    return ExperienceBulletResponse(
        id=str(bullet.id),
        experience_id=str(bullet.experience_id),
        original_text=bullet.original_text,
        optimized_text=bullet.optimized_text,
        action_verb=bullet.action_verb,
        category=bullet.category,
        keywords=bullet.keywords,
        has_placeholder=bullet.has_placeholder,
        is_active=bullet.is_primary,
    )


def _project_to_response(project: Project) -> ProjectResponse:
    # Convert Date to datetime for response
    start_date_dt = datetime.combine(project.start_date, datetime.min.time()) if project.start_date else None
    end_date_dt = datetime.combine(project.end_date, datetime.min.time()) if project.end_date else None
    
    return ProjectResponse(
        id=str(project.id),
        user_id=str(project.user_id),
        name=project.name,
        description=project.raw_description,  # raw_description -> description
        tech_stack=project.tech_stack,
        start_date=start_date_dt,
        end_date=end_date_dt,
        url=project.demo_url,  # demo_url -> url
        github_url=project.github_url,
        processed_metadata=project.processed_metadata,
        bullets=[
            ProjectBulletResponse(
                id=str(b.id),
                project_id=str(b.project_id),
                original_text=b.original_text,
                optimized_text=b.optimized_text,
                action_verb=b.action_verb,
                category=b.category,
                keywords=b.keywords,
                is_active=b.is_primary,
            ) for b in project.bullets
        ],
        created_at=project.created_at,
        updated_at=project.updated_at,
    )