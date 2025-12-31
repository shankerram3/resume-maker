"""
Generator Service - Document & PDF Generation (Markdown-first)
Compiles tailored content into resumes and cover letters
"""
import os
import subprocess
import tempfile
import shutil
from pathlib import Path
from typing import Dict, Any, Optional
from uuid import UUID
from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.db.models import (
    JobDescription, GeneratedResume, GeneratedCoverLetter,
    Profile, LLMLog
)
from app.core.llm import LLMClient, COVER_LETTER_SYSTEM_PROMPT
import json


class GeneratorService:
    """
    Generates document source (Markdown preferred) and compiles to PDF
    Uses Jinja2 for templating with custom delimiters for LaTeX compatibility
    """
    
    def __init__(
        self,
        llm_client: LLMClient,
        templates_dir: str = "app/templates",
        output_dir: str = "generated_resumes",
    ):
        self.llm = llm_client
        self.templates_dir = Path(templates_dir)
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Configure Jinja2 with delimiters that work for both Markdown and LaTeX
        # Using ((( ))) for variables and ((* *)) for blocks
        self.jinja_env = Environment(
            loader=FileSystemLoader(str(self.templates_dir)),
            autoescape=select_autoescape([]),
            block_start_string='((*',
            block_end_string='*))',
            variable_start_string='(((',
            variable_end_string=')))',
            comment_start_string='((#',
            comment_end_string='#))',
        )
        
        # Register custom filters
        self.jinja_env.filters['latex_escape'] = self._latex_escape
    
    @staticmethod
    def _latex_escape(text: str) -> str:
        """
        Escape special LaTeX characters
        """
        if not text:
            return ""
        
        # LaTeX special characters that need escaping
        replacements = [
            ('\\', r'\textbackslash{}'),
            ('&', r'\&'),
            ('%', r'\%'),
            ('$', r'\$'),
            ('#', r'\#'),
            ('_', r'\_'),
            ('{', r'\{'),
            ('}', r'\}'),
            ('~', r'\textasciitilde{}'),
            ('^', r'\textasciicircum{}'),
        ]
        
        for old, new in replacements:
            text = text.replace(old, new)
        
        return text
    
    def _get_template(self, template_name: str):
        """
        Pick Markdown template if present; else LaTeX.
        """
        md_path = f"{template_name}.md"
        tex_path = f"{template_name}.tex"
        if (self.templates_dir / md_path).exists():
            return self.jinja_env.get_template(md_path), "md"
        return self.jinja_env.get_template(tex_path), "tex"

    async def render_resume(
        self,
        resume_json: Dict[str, Any],
        template_name: str = "resume_professional",
    ) -> tuple[str, str]:
        """
        Render resume using Markdown (preferred) or LaTeX.
        Returns (source, ext) where ext is 'md' or 'tex'.
        """
        template, ext = self._get_template(template_name)
        if ext == "tex":
            context = self._escape_json_for_latex(resume_json)
        else:
            context = resume_json
        source = template.render(**context)
        return source, ext
    
    def _escape_json_for_latex(self, data: Any) -> Any:
        """
        Recursively escape all string values in a data structure
        """
        if isinstance(data, str):
            return self._latex_escape(data)
        elif isinstance(data, dict):
            return {k: self._escape_json_for_latex(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._escape_json_for_latex(item) for item in data]
        else:
            return data
    
    async def compile_pdf(
        self,
        source: str,
        output_filename: str,
        ext: str = "md",
    ) -> Path:
        """
        Compile Markdown (preferred) or LaTeX source to PDF.
        Uses pandoc for Markdown; pdflatex for LaTeX.
        """
        with tempfile.TemporaryDirectory() as tmpdir:
            tmpdir_path = Path(tmpdir)

            if ext == "tex":
                tex_file = tmpdir_path / "resume.tex"
                tex_file.write_text(source)
                for _ in range(2):
                    result = subprocess.run(
                        [
                            "pdflatex",
                            "-interaction=nonstopmode",
                            "-halt-on-error",
                            "-output-directory",
                            str(tmpdir_path),
                            str(tex_file),
                        ],
                        capture_output=True,
                        text=True,
                        timeout=60,
                    )
                    if result.returncode != 0:
                        log_file = tmpdir_path / "resume.log"
                        error_log = log_file.read_text() if log_file.exists() else result.stderr
                        raise RuntimeError(f"LaTeX compilation failed: {error_log[-2000:]}")
            else:
                md_file = tmpdir_path / "resume.md"
                md_file.write_text(source)
                result = subprocess.run(
                    [
                        "pandoc",
                        str(md_file),
                        "-o",
                        str(tmpdir_path / "resume.pdf"),
                        "--pdf-engine=xelatex",
                    ],
                    capture_output=True,
                    text=True,
                    timeout=60,
                )
                if result.returncode != 0:
                    raise RuntimeError(f"Pandoc compilation failed: {result.stderr[-2000:]}")

            pdf_file = tmpdir_path / "resume.pdf"
            if not pdf_file.exists():
                raise RuntimeError("PDF file was not generated")
            output_path = self.output_dir / f"{output_filename}.pdf"
            shutil.copy(pdf_file, output_path)
            return output_path
    
    async def generate_resume(
        self,
        db: AsyncSession,
        job_id: UUID,
        user_id: UUID,
        resume_json: Dict[str, Any],
        template_name: str = "resume_professional",
    ) -> GeneratedResume:
        """
        Generate complete resume and store in database
        
        Args:
            db: Database session
            job_id: Target job description ID
            user_id: User ID
            resume_json: Complete resume data
            template_name: LaTeX template to use
        
        Returns:
            GeneratedResume model instance
        """
        # Mark previous versions as not latest
        await db.execute(
            select(GeneratedResume)
            .where(
                GeneratedResume.job_description_id == job_id,
                GeneratedResume.is_latest == True
            )
        )
        
        # Get current version number
        version_result = await db.execute(
            select(GeneratedResume)
            .where(GeneratedResume.job_description_id == job_id)
            .order_by(GeneratedResume.version.desc())
            .limit(1)
        )
        latest = version_result.scalar_one_or_none()
        new_version = (latest.version + 1) if latest else 1
        
        # Render document (Markdown preferred)
        doc_source, ext = await self.render_resume(resume_json, template_name)
        
        # Compile PDF
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        output_filename = f"resume_{user_id}_{job_id}_{timestamp}"
        
        try:
            pdf_path = await self.compile_pdf(doc_source, output_filename, ext=ext)
            pdf_file_path = str(pdf_path)
        except Exception as e:
            # Store LaTeX even if compilation fails
            pdf_file_path = None
        
        # Create database record
        generated = GeneratedResume(
            user_id=user_id,
            job_description_id=job_id,
            version=new_version,
            is_latest=True,
            resume_json=resume_json,
            gap_analysis=resume_json.get("gap_analysis", {}),
            latex_source=doc_source,
            pdf_file_path=pdf_file_path,
            template_name=template_name,
        )
        
        # Mark old versions as not latest
        if latest:
            latest.is_latest = False
        
        db.add(generated)
        await db.commit()
        await db.refresh(generated)
        
        return generated
    
    async def generate_cover_letter(
        self,
        db: AsyncSession,
        job_id: UUID,
        user_id: UUID,
        resume_json: Optional[Dict[str, Any]] = None,
    ) -> GeneratedCoverLetter:
        """
        Generate personalized cover letter for job application
        """
        # Fetch job description
        jd_result = await db.execute(
            select(JobDescription).where(
                JobDescription.id == job_id,
                JobDescription.user_id == user_id
            )
        )
        job = jd_result.scalar_one_or_none()
        
        if not job:
            raise ValueError(f"Job description {job_id} not found")
        
        # Fetch profile
        profile_result = await db.execute(
            select(Profile).where(Profile.user_id == user_id)
        )
        profile = profile_result.scalar_one_or_none()
        
        # Build context for cover letter
        prompt = f"""
Generate a personalized cover letter for this application:

CANDIDATE:
- Name: {profile.first_name} {profile.last_name if profile else 'N/A'}
- Current Role: {profile.headline if profile else 'N/A'}

TARGET ROLE:
- Company: {job.company_name}
- Position: {job.job_title}
- Requirements: {json.dumps(job.extracted_requirements, indent=2) if job.extracted_requirements else 'See description'}

JOB DESCRIPTION:
{job.raw_description[:3000]}

{"CANDIDATE EXPERIENCE (from resume):" + json.dumps(resume_json.get('experiences', [])[:2], indent=2) if resume_json else ""}

Write a compelling, personalized cover letter following the structure guidelines.
"""
        
        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": COVER_LETTER_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            response_format={"type": "json_object"}
        )
        
        try:
            result = json.loads(response.content)
            cover_letter_text = result.get("cover_letter", response.content)
            personalization = {
                "key_points": result.get("key_points_addressed", []),
                "company_research": result.get("company_research_used", []),
                "word_count": result.get("word_count", len(cover_letter_text.split())),
            }
        except json.JSONDecodeError:
            cover_letter_text = response.content
            personalization = {}
        
        # Get version number
        version_result = await db.execute(
            select(GeneratedCoverLetter)
            .where(GeneratedCoverLetter.job_description_id == job_id)
            .order_by(GeneratedCoverLetter.version.desc())
            .limit(1)
        )
        latest = version_result.scalar_one_or_none()
        new_version = (latest.version + 1) if latest else 1
        
        # Create record
        cover_letter = GeneratedCoverLetter(
            user_id=user_id,
            job_description_id=job_id,
            version=new_version,
            is_latest=True,
            cover_letter_text=cover_letter_text,
            personalization_metadata=personalization,
        )
        
        if latest:
            latest.is_latest = False
        
        # Log LLM usage
        log = LLMLog(
            user_id=user_id,
            operation_type="generate_cover_letter",
            model_used=response.model,
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            total_tokens=response.total_tokens,
            estimated_cost_cents=self.llm.estimate_cost_cents(
                response.model, response.prompt_tokens, response.completion_tokens
            ),
            latency_ms=response.latency_ms,
            related_entity_type="job_description",
            related_entity_id=job_id,
        )
        db.add(log)
        
        db.add(cover_letter)
        await db.commit()
        await db.refresh(cover_letter)
        
        return cover_letter
    
    async def get_pdf_path(
        self,
        db: AsyncSession,
        resume_id: UUID,
        user_id: UUID,
    ) -> Optional[str]:
        """
        Get the PDF file path for a generated resume
        """
        result = await db.execute(
            select(GeneratedResume).where(
                GeneratedResume.id == resume_id,
                GeneratedResume.user_id == user_id
            )
        )
        resume = result.scalar_one_or_none()
        
        if resume and resume.pdf_file_path:
            path = Path(resume.pdf_file_path)
            if path.exists():
                return str(path)
        
        return None
    
    async def regenerate_pdf(
        self,
        db: AsyncSession,
        resume_id: UUID,
        user_id: UUID,
    ) -> str:
        """
        Regenerate PDF from stored LaTeX source
        """
        result = await db.execute(
            select(GeneratedResume).where(
                GeneratedResume.id == resume_id,
                GeneratedResume.user_id == user_id
            )
        )
        resume = result.scalar_one_or_none()
        
        if not resume or not resume.latex_source:
            raise ValueError("Resume or LaTeX source not found")
        
        timestamp = datetime.utcnow().strftime("%Y%m%d_%H%M%S")
        output_filename = f"resume_{user_id}_{resume.job_description_id}_{timestamp}"
        
        pdf_path = await self.compile_pdf(resume.latex_source, output_filename)
        
        resume.pdf_file_path = str(pdf_path)
        await db.commit()
        
        return str(pdf_path)


# =============================================================================
# COVER LETTER LATEX TEMPLATE (inline for simplicity)
# =============================================================================

COVER_LETTER_TEMPLATE = r"""
\documentclass[11pt,letterpaper]{article}
\usepackage[utf8]{inputenc}
\usepackage[T1]{fontenc}
\usepackage{lmodern}
\usepackage[margin=1in]{geometry}
\usepackage{hyperref}
\usepackage{parskip}

\hypersetup{colorlinks=true, urlcolor=blue}

\begin{document}

\begin{flushright}
((( sender_name ))) \\
((( sender_email ))) \\
((( sender_phone ))) \\
((( date )))
\end{flushright}

\vspace{1em}

((( recipient_name ))) \\
((( company_name ))) \\
((( company_address )))

\vspace{1em}

Dear ((( salutation ))),

((( body )))

\vspace{1em}

Sincerely,

\vspace{2em}

((( sender_name )))

\end{document}
"""
