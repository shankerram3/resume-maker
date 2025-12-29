from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session
from typing import List, Optional
from datetime import datetime
from app.core.database import get_db
from app.models.models import Resume, JobDescription, BulletPoint, ResumeBullet
from app.schemas.schemas import (
    ResumeGenerateRequest,
    ResumeResponse,
    ResumeDetailResponse,
    ResumeUpdate,
    ResumeBulletResponse
)
from app.services.embedding_service import embedding_service
from app.services.job_parser import job_parser
from app.services.resume_generator import resume_generator
from app.services.bullet_matcher import bullet_matcher

router = APIRouter(prefix="/resumes", tags=["resumes"])


@router.post("/generate", response_model=ResumeDetailResponse, status_code=201)
async def generate_resume(
    request: ResumeGenerateRequest,
    db: Session = Depends(get_db)
):
    """Generate a resume from job description and experience"""
    
    # Step 1: Parse and store job description
    parsed_jd = await job_parser.parse_job_description(request.job_description)
    jd_embedding = await embedding_service.generate_embedding(request.job_description)
    
    job_desc = JobDescription(
        raw_text=request.job_description,
        title=parsed_jd.get('title'),
        company=parsed_jd.get('company'),
        required_skills=parsed_jd.get('required_skills', []),
        preferred_skills=parsed_jd.get('preferred_skills', []),
        keywords=parsed_jd.get('keywords', []),
        embedding=jd_embedding
    )
    db.add(job_desc)
    db.commit()
    db.refresh(job_desc)
    
    # Step 2: Create resume record
    resume = Resume(
        job_description_id=job_desc.id,
        name=request.personal_info.name,
        email=request.personal_info.email,
        phone=request.personal_info.phone,
        location=request.personal_info.location,
        linkedin=request.personal_info.linkedin,
        github=request.personal_info.github,
        website=request.personal_info.website,
        summary=request.summary,
        template=request.template
    )
    db.add(resume)
    db.commit()
    db.refresh(resume)
    
    # Step 3: Select and optimize bullets for each experience
    all_resume_bullets = []
    
    for exp in request.experiences:
        if request.auto_select_bullets:
            # AI-powered bullet selection
            best_bullets = await bullet_matcher.find_best_bullets(
                db,
                job_desc.id,
                max_bullets=request.max_bullets_per_job,
                categories=[exp.section]
            )
            selected_bullets = [b for b, score in best_bullets[:request.max_bullets_per_job]]
        else:
            # Use user-specified bullets
            selected_bullets = db.query(BulletPoint).filter(
                BulletPoint.id.in_(exp.bullet_ids)
            ).all()
        
        # Create resume bullets with customization
        for idx, bullet in enumerate(selected_bullets):
            # Optionally tailor bullet to job
            customized_content = await bullet_matcher.tailor_bullet_to_job(
                bullet.content,
                request.job_description,
                job_desc.keywords
            )
            
            resume_bullet = ResumeBullet(
                resume_id=resume.id,
                bullet_id=bullet.id,
                section=exp.section,
                job_title=exp.job_title,
                company=exp.company,
                date_range=exp.date_range,
                order=idx,
                customized_content=customized_content,
                relevance_score=0.8  # Could calculate this
            )
            db.add(resume_bullet)
            all_resume_bullets.append(resume_bullet)
            
            # Update bullet usage stats
            bullet.times_used += 1
            bullet.last_used = datetime.utcnow()
    
    db.commit()
    
    # Step 4: Generate PDF
    # Prepare data for template
    template_data = {
        'name': resume.name,
        'email': resume.email,
        'phone': resume.phone or '',
        'location': resume.location or '',
        'linkedin': resume.linkedin or 'https://linkedin.com',
        'github': resume.github or 'https://github.com',
        'summary': resume.summary or '',
        'education': [],  # Could add from user profile
        'experiences': [],
        'projects': [],
        'technical_skills': {}
    }
    
    # Group bullets by experience
    exp_map = {}
    for rb in all_resume_bullets:
        key = (rb.job_title, rb.company, rb.date_range)
        if key not in exp_map:
            exp_map[key] = []
        content = rb.customized_content or db.query(BulletPoint).get(rb.bullet_id).content
        # Escape LaTeX special characters
        content = resume_generator.escape_latex(content)
        exp_map[key].append(content)
    
    # Format experiences
    for (title, company, date_range), bullets in exp_map.items():
        template_data['experiences'].append({
            'title': resume_generator.escape_latex(title),
            'company': resume_generator.escape_latex(company),
            'location': '',  # Could add
            'date_range': resume_generator.escape_latex(date_range),
            'bullets': bullets
        })
    
    # Generate PDF
    try:
        pdf_path, latex_source = resume_generator.generate_resume(
            request.template,
            template_data
        )
        
        resume.pdf_path = pdf_path
        resume.latex_source = latex_source
        resume.total_bullets = len(all_resume_bullets)
        
        # Calculate ATS score
        resume_text = " ".join([b.customized_content or '' for b in all_resume_bullets])
        ats_score = job_parser.calculate_ats_score(resume_text, job_desc.keywords)
        resume.ats_score = ats_score
        
        # Calculate keyword density
        keyword_matches = job_parser.calculate_keyword_match(resume_text, job_desc.keywords)
        resume.keyword_density = keyword_matches
        
        db.commit()
        db.refresh(resume)
        
    except Exception as e:
        print(f"Error generating PDF: {e}")
        raise HTTPException(status_code=500, detail=f"PDF generation failed: {str(e)}")
    
    # Return detailed response
    return ResumeDetailResponse(
        id=resume.id,
        name=resume.name,
        email=resume.email,
        phone=resume.phone,
        location=resume.location,
        summary=resume.summary,
        template=resume.template,
        ats_score=resume.ats_score,
        total_bullets=resume.total_bullets,
        is_favorite=resume.is_favorite,
        status=resume.status,
        created_at=resume.created_at,
        updated_at=resume.updated_at,
        bullets=[
            ResumeBulletResponse(
                id=rb.id,
                content=rb.customized_content or db.query(BulletPoint).get(rb.bullet_id).content,
                section=rb.section,
                job_title=rb.job_title,
                company=rb.company,
                date_range=rb.date_range,
                relevance_score=rb.relevance_score
            )
            for rb in all_resume_bullets
        ],
        job_description={
            'id': job_desc.id,
            'raw_text': job_desc.raw_text,
            'title': job_desc.title,
            'company': job_desc.company,
            'required_skills': job_desc.required_skills,
            'preferred_skills': job_desc.preferred_skills,
            'keywords': job_desc.keywords,
            'created_at': job_desc.created_at
        },
        keyword_density=resume.keyword_density
    )


@router.get("/", response_model=List[ResumeResponse])
def list_resumes(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=100),
    status: Optional[str] = None,
    is_favorite: Optional[bool] = None,
    db: Session = Depends(get_db)
):
    """List all resumes"""
    query = db.query(Resume)
    
    if status:
        query = query.filter(Resume.status == status)
    
    if is_favorite is not None:
        query = query.filter(Resume.is_favorite == is_favorite)
    
    query = query.order_by(Resume.created_at.desc())
    resumes = query.offset(skip).limit(limit).all()
    
    return resumes


@router.get("/{resume_id}", response_model=ResumeDetailResponse)
def get_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """Get detailed resume information"""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    # Get bullets
    bullets = db.query(ResumeBullet).filter(
        ResumeBullet.resume_id == resume_id
    ).order_by(ResumeBullet.order).all()
    
    return ResumeDetailResponse(
        id=resume.id,
        name=resume.name,
        email=resume.email,
        phone=resume.phone,
        location=resume.location,
        summary=resume.summary,
        template=resume.template,
        ats_score=resume.ats_score,
        total_bullets=resume.total_bullets,
        is_favorite=resume.is_favorite,
        status=resume.status,
        created_at=resume.created_at,
        updated_at=resume.updated_at,
        bullets=[
            ResumeBulletResponse(
                id=rb.id,
                content=rb.customized_content or db.query(BulletPoint).get(rb.bullet_id).content,
                section=rb.section,
                job_title=rb.job_title,
                company=rb.company,
                date_range=rb.date_range,
                relevance_score=rb.relevance_score
            )
            for rb in bullets
        ],
        job_description=resume.job_description,
        keyword_density=resume.keyword_density
    )


@router.patch("/{resume_id}", response_model=ResumeResponse)
def update_resume(
    resume_id: int,
    update: ResumeUpdate,
    db: Session = Depends(get_db)
):
    """Update resume metadata"""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    update_data = update.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(resume, field, value)
    
    db.commit()
    db.refresh(resume)
    
    return resume


@router.delete("/{resume_id}", status_code=204)
def delete_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """Delete a resume"""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    # Delete PDF file if exists
    if resume.pdf_path:
        import os
        try:
            os.remove(resume.pdf_path)
        except:
            pass
    
    db.delete(resume)
    db.commit()
    return None


@router.get("/{resume_id}/download")
def download_resume(
    resume_id: int,
    db: Session = Depends(get_db)
):
    """Download resume PDF"""
    resume = db.query(Resume).filter(Resume.id == resume_id).first()
    if not resume:
        raise HTTPException(status_code=404, detail="Resume not found")
    
    if not resume.pdf_path:
        raise HTTPException(status_code=404, detail="PDF not generated yet")
    
    import os
    if not os.path.exists(resume.pdf_path):
        raise HTTPException(status_code=404, detail="PDF file not found")
    
    filename = f"resume_{resume.name.replace(' ', '_')}_{resume.id}.pdf"
    
    return FileResponse(
        path=resume.pdf_path,
        media_type="application/pdf",
        filename=filename
    )
