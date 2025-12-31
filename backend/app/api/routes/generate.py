"""
Generation API Routes
Handles resume and cover letter generation workflows
"""
from typing import Optional, List
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status, BackgroundTasks
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import datetime, timedelta

from app.api.deps import (
    get_db,
    get_current_user,
    get_current_user_optional,
    get_llm_client,
)
from app.config import settings
from app.db.models import (
    User,
    GeneratedResume,
    GeneratedCoverLetter,
    JobDescription,
)
from app.services.processor import ProcessorService
from app.services.optimizer import OptimizerService
from app.services.tailor import TailorService
from app.services.generator import GeneratorService
from app.core.llm import LLMClient


router = APIRouter()

def _make_pdf_token(user_id: UUID) -> str:
    """Create a short-lived JWT for PDF access."""
    from jose import jwt
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(hours=4),
    }
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


# =============================================================================
# REQUEST/RESPONSE MODELS
# =============================================================================

class AnalyzeJobRequest(BaseModel):
    """Request to analyze a job description"""
    job_id: UUID


class GapAnalysisResponse(BaseModel):
    """Gap analysis results"""
    coverage_score: int
    matched_skills: List[str]
    missing_skills: List[str]
    experience_matches: List[dict]
    recommendations: List[str]


class SelectContentRequest(BaseModel):
    """Request to select and tailor content"""
    selected_experience_ids: Optional[List[UUID]] = None
    selected_project_ids: Optional[List[UUID]] = None


class TailoredContentResponse(BaseModel):
    """Tailored content selection response"""
    professional_summary: str
    selected_experiences: List[dict] = []
    selected_projects: List[dict] = []
    highlighted_skills: List[str] = []


class GenerateResumeRequest(BaseModel):
    """Request to generate final resume"""
    job_id: UUID
    template_name: str = Field(default="resume_professional")
    selected_experience_ids: Optional[List[UUID]] = None
    selected_project_ids: Optional[List[UUID]] = None


class GeneratedResumeResponse(BaseModel):
    """Generated resume response"""
    id: UUID
    version: int
    pdf_url: Optional[str]
    latex_available: bool
    gap_analysis: dict


class GenerateCoverLetterRequest(BaseModel):
    """Request to generate cover letter"""
    job_id: UUID
    resume_id: Optional[UUID] = None


class GeneratedCoverLetterResponse(BaseModel):
    """Generated cover letter response"""
    id: UUID
    version: int
    cover_letter_text: str
    personalization: dict


# =============================================================================
# ROUTES
# =============================================================================

@router.post("/analyze/{job_id}", response_model=GapAnalysisResponse)
async def analyze_gap(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    llm: LLMClient = Depends(get_llm_client),
):
    """
    Perform gap analysis between user profile and job description
    
    1. Compares user skills against JD requirements
    2. Semantic search for relevant experiences
    3. Returns coverage score and recommendations
    """
    processor = ProcessorService(llm)
    tailor = TailorService(llm)
    
    try:
        # Ensure the JD exists for the current user
        jd_result = await db.execute(
            select(JobDescription).where(
                JobDescription.id == job_id,
                JobDescription.user_id == current_user.id,
            )
        )
        job = jd_result.scalar_one_or_none()
        if not job:
            raise HTTPException(status_code=404, detail="Job description not found")

        # If it hasn't been analyzed yet, analyze it once before running gap analysis
        # Check if extracted_requirements is None, empty dict, or contains an error
        # JSONB columns might return different types, so we need to be careful
        reqs = job.extracted_requirements
        
        # Determine if analysis is needed
        # Empty dict {} evaluates to False, but we need to check explicitly
        # Also handle case where JSONB might return empty dict or None
        needs_analysis = False
        try:
            if reqs is None:
                needs_analysis = True
            elif not isinstance(reqs, dict):
                needs_analysis = True
            elif reqs == {}:  # Explicit empty dict check
                needs_analysis = True
            elif len(reqs) == 0:  # Also check length as fallback
                needs_analysis = True
            elif isinstance(reqs, dict) and "error" in reqs:
                needs_analysis = True
        except (TypeError, AttributeError):
            # If we can't check the type/length, assume it needs analysis
            needs_analysis = True
        
        if needs_analysis:
            try:
                await processor.analyze_job_description(db, job_id, current_user.id)
                await db.commit()  # Commit the analysis
                await db.refresh(job)  # Refresh to get updated extracted_requirements
                
                # Re-check extracted_requirements after refresh
                reqs = job.extracted_requirements
                
                # Verify analysis succeeded
                if reqs is None or not isinstance(reqs, dict) or len(reqs) == 0:
                    raise HTTPException(
                        status_code=422,
                        detail="Job description analysis returned invalid or empty data"
                    )
                if "error" in reqs:
                    raise HTTPException(
                        status_code=422,
                        detail=f"Job description analysis failed: {reqs.get('error', 'Unknown error')}"
                    )
            except HTTPException:
                raise
            except Exception as e:
                await db.rollback()
                import traceback
                raise HTTPException(
                    status_code=500,
                    detail=f"Failed to analyze job description: {str(e)}"
                )

        # Double-check that extracted_requirements is valid before calling analyze_gap
        # This ensures we don't call analyze_gap with invalid data
        # Refresh the job object to ensure we have the latest data
        await db.refresh(job)
        final_reqs = job.extracted_requirements
        
        # Explicit check - if it's None, empty dict, or not a dict, we need analysis
        if final_reqs is None:
            raise HTTPException(
                status_code=422,
                detail="Job description has not been analyzed. Please analyze the job description first."
            )
        if not isinstance(final_reqs, dict):
            raise HTTPException(
                status_code=422,
                detail=f"Job description analysis data is invalid (type: {type(final_reqs)}). Please analyze the job description first."
            )
        if len(final_reqs) == 0:
            raise HTTPException(
                status_code=422,
                detail="Job description has not been analyzed (empty requirements). Please analyze the job description first."
            )
        
        analysis = await tailor.analyze_gap(db, job_id, current_user.id)
    except HTTPException:
        raise
    except ValueError as e:
        # ValueError from TailorService means job not analyzed or invalid
        # Convert to 422 (Unprocessable Entity) instead of 404 for better semantics
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        import traceback
        error_detail = f"Gap analysis failed: {str(e)}"
        # Log full traceback for debugging
        import logging
        logging.error(f"Gap analysis error: {traceback.format_exc()}")
        raise HTTPException(
            status_code=500,
            detail=error_detail
        )
    
    return GapAnalysisResponse(
        coverage_score=analysis.coverage_score,
        matched_skills=analysis.matched_skills,
        missing_skills=analysis.missing_skills,
        experience_matches=[
            {
                "id": str(m.item_id),
                "type": m.item_type,
                "relevance_score": m.relevance_score,
            }
            for m in analysis.matched_experiences
        ],
        recommendations=analysis.recommendations,
    )


@router.post("/select/{job_id}", response_model=TailoredContentResponse)
async def select_content(
    job_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    llm: LLMClient = Depends(get_llm_client),
):
    """
    Select and tailor content for the job application
    
    1. Runs gap analysis (if not cached)
    2. LLM generates tailored professional summary
    3. Ranks and selects best experiences/bullets
    4. Returns tailored content for review
    """
    tailor = TailorService(llm)
    
    try:
        result = await tailor.select_and_tailor(db, job_id, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    
    tailored = result.get("tailored_content", {}) if isinstance(result, dict) else {}
    highlighted_skills = tailored.get("skills_to_highlight") or tailored.get("skills") or []

    # Normalize experience selection
    selected_experiences = []
    for item in tailored.get("experience_ranking", []):
        exp_id = item.get("id") or item.get("experience_id")
        if not exp_id:
            continue
        selected_experiences.append({
            "experience_id": exp_id,
            "bullet_ids": [b.get("id") for b in item.get("bullets", []) if b.get("id")] if item.get("bullets") else [],
            "relevance_score": item.get("relevance_score") or item.get("score") or 0,
        })
    if not selected_experiences:
        # fallback from matched experiences list
        for match in result.get("experience_matches", [])[:4]:
            exp_id = match.get("id")
            if not exp_id:
                continue
            selected_experiences.append({
                "experience_id": exp_id,
                "bullet_ids": [],
                "relevance_score": match.get("score") or 0,
            })
    
    # Normalize project selection
    selected_projects = []
    for item in tailored.get("project_ranking", []):
        pid = item.get("id") or item.get("project_id")
        if not pid:
            continue
        selected_projects.append({
            "project_id": pid,
            "bullet_ids": [b.get("id") for b in item.get("bullets", []) if b.get("id")] if item.get("bullets") else [],
            "relevance_score": item.get("relevance_score") or item.get("score") or 0,
        })
    
    return TailoredContentResponse(
        professional_summary=tailored.get("professional_summary", ""),
        selected_experiences=selected_experiences,
        selected_projects=selected_projects,
        highlighted_skills=highlighted_skills,
    )


@router.post("/resume", response_model=GeneratedResumeResponse)
async def generate_resume(
    request: GenerateResumeRequest,
    background_tasks: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    llm: LLMClient = Depends(get_llm_client),
):
    """
    Generate complete tailored resume
    
    1. Generates tailored resume JSON
    2. Renders LaTeX template
    3. Compiles to PDF
    4. Stores in database with version tracking
    """
    tailor = TailorService(llm)
    generator = GeneratorService(llm)
    
    try:
        # Generate resume JSON
        resume_json = await tailor.generate_tailored_resume_json(
            db,
            request.job_id,
            current_user.id,
            request.selected_experience_ids,
            request.selected_project_ids,
        )
        
        # Generate and compile
        generated = await generator.generate_resume(
            db,
            request.job_id,
            current_user.id,
            resume_json,
            request.template_name,
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(
            status_code=500,
            detail=f"PDF compilation failed: {str(e)}"
        )
    
    return GeneratedResumeResponse(
        id=generated.id,
        version=generated.version,
        pdf_url=f"/api/generate/resume/{generated.id}/pdf?token={_make_pdf_token(current_user.id)}" if generated.pdf_file_path else None,
        latex_available=generated.latex_source is not None,
        gap_analysis=generated.gap_analysis or {},
    )


@router.get("/resume/{resume_id}/pdf")
async def download_resume_pdf(
    resume_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user_optional),
    token: Optional[str] = None,
    llm: LLMClient = Depends(get_llm_client),
):
    """
    Download generated resume as PDF
    """
    # Allow token query param for iframe embedding (no auth header)
    if not current_user and token:
        from jose import JWTError, jwt
        try:
            payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
            user_id = payload.get("sub")
            if user_id:
                from sqlalchemy import select
                result = await db.execute(select(User).where(User.id == UUID(user_id)))
                current_user = result.scalar_one_or_none()
        except JWTError:
            current_user = None
    if not current_user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Not authenticated")

    generator = GeneratorService(llm)
    
    pdf_path = await generator.get_pdf_path(db, resume_id, current_user.id)
    
    if not pdf_path:
        raise HTTPException(status_code=404, detail="PDF not found")
    
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=f"resume_{resume_id}.pdf",
        headers={"Content-Disposition": f'inline; filename="resume_{resume_id}.pdf"'},
    )


@router.get("/resume/{resume_id}/latex")
async def get_resume_latex(
    resume_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Get LaTeX source for editing
    """
    from sqlalchemy import select
    
    result = await db.execute(
        select(GeneratedResume).where(
            GeneratedResume.id == resume_id,
            GeneratedResume.user_id == current_user.id
        )
    )
    resume = result.scalar_one_or_none()
    
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    return {
        "id": str(resume.id),
        "version": resume.version,
        "latex_source": resume.latex_source,
        "template_name": resume.template_name,
    }


@router.post("/resume/{resume_id}/recompile")
async def recompile_resume(
    resume_id: UUID,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    llm: LLMClient = Depends(get_llm_client),
):
    """
    Recompile PDF from stored/edited LaTeX
    """
    generator = GeneratorService(llm)
    
    try:
        pdf_path = await generator.regenerate_pdf(db, resume_id, current_user.id)
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=500, detail=str(e))
    
    return {"pdf_url": f"/api/generate/resume/{resume_id}/pdf?token={_make_pdf_token(current_user.id)}"}


@router.post("/cover-letter", response_model=GeneratedCoverLetterResponse)
async def generate_cover_letter(
    request: GenerateCoverLetterRequest,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    llm: LLMClient = Depends(get_llm_client),
):
    """
    Generate personalized cover letter
    
    Uses job description and optionally the generated resume
    to create a tailored cover letter
    """
    generator = GeneratorService(llm)
    
    # Get resume JSON if provided
    resume_json = None
    if request.resume_id:
        from sqlalchemy import select
        result = await db.execute(
            select(GeneratedResume).where(
                GeneratedResume.id == request.resume_id,
                GeneratedResume.user_id == current_user.id
            )
        )
        resume = result.scalar_one_or_none()
        if resume:
            resume_json = resume.resume_json
    
    try:
        cover_letter = await generator.generate_cover_letter(
            db,
            request.job_id,
            current_user.id,
            resume_json,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    
    return GeneratedCoverLetterResponse(
        id=cover_letter.id,
        version=cover_letter.version,
        cover_letter_text=cover_letter.cover_letter_text,
        personalization=cover_letter.personalization_metadata or {},
    )


# =============================================================================
# BATCH/PIPELINE ROUTES
# =============================================================================

@router.post("/pipeline/{job_id}")
async def full_generation_pipeline(
    job_id: UUID,
    template_name: str = "resume_professional",
    include_cover_letter: bool = True,
    db: AsyncSession = Depends(get_db),
    current_user: User = Depends(get_current_user),
    llm: LLMClient = Depends(get_llm_client),
):
    """
    Run complete generation pipeline:
    1. Analyze job description
    2. Perform gap analysis
    3. Select and tailor content
    4. Generate resume PDF
    5. Generate cover letter (optional)
    
    Returns all generated artifacts
    """
    processor = ProcessorService(llm)
    tailor = TailorService(llm)
    generator = GeneratorService(llm)
    
    results = {
        "job_id": str(job_id),
        "steps_completed": [],
        "errors": [],
    }
    
    try:
        # Step 1: Ensure JD is analyzed
        from sqlalchemy import select
        from app.db.models import JobDescription
        
        jd_result = await db.execute(
            select(JobDescription).where(
                JobDescription.id == job_id,
                JobDescription.user_id == current_user.id
            )
        )
        job = jd_result.scalar_one_or_none()
        
        if not job:
            raise HTTPException(status_code=404, detail="Job not found")
        
        if not job.extracted_requirements:
            await processor.analyze_job_description(db, job_id, current_user.id)
            results["steps_completed"].append("jd_analysis")
        
        # Step 2: Gap analysis
        gap_analysis = await tailor.analyze_gap(db, job_id, current_user.id)
        results["gap_analysis"] = {
            "coverage_score": gap_analysis.coverage_score,
            "matched_skills": gap_analysis.matched_skills,
            "missing_skills": gap_analysis.missing_skills,
        }
        results["steps_completed"].append("gap_analysis")
        
        # Step 3: Generate tailored resume JSON
        resume_json = await tailor.generate_tailored_resume_json(
            db, job_id, current_user.id
        )
        results["steps_completed"].append("content_tailoring")
        
        # Step 4: Generate resume
        resume = await generator.generate_resume(
            db, job_id, current_user.id, resume_json, template_name
        )
        results["resume"] = {
            "id": str(resume.id),
            "version": resume.version,
            "pdf_url": f"/api/generate/resume/{resume.id}/pdf?token={_make_pdf_token(current_user.id)}" if resume.pdf_file_path else None,
        }
        results["steps_completed"].append("resume_generation")
        
        # Step 5: Cover letter (optional)
        if include_cover_letter:
            cover_letter = await generator.generate_cover_letter(
                db, job_id, current_user.id, resume_json
            )
            results["cover_letter"] = {
                "id": str(cover_letter.id),
                "version": cover_letter.version,
                "preview": cover_letter.cover_letter_text[:500] + "...",
            }
            results["steps_completed"].append("cover_letter_generation")
        
    except Exception as e:
        results["errors"].append(str(e))
        raise HTTPException(
            status_code=500,
            detail={"message": "Pipeline failed", "results": results}
        )
    
    return results
