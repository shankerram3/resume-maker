"""
Processor Service - Experience Deconstructor
Extracts structured metadata from raw experience descriptions
"""
import json
from typing import Dict, Any, List
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.llm import LLMClient, PROCESSOR_SYSTEM_PROMPT, JD_ANALYZER_SYSTEM_PROMPT
from app.db.models import Experience, Project, JobDescription, LLMLog


class ProcessorService:
    """
    Deconstructs raw experience/project descriptions into structured metadata
    using LLM analysis
    """
    
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
    
    async def process_experience(
        self,
        db: AsyncSession,
        experience_id: UUID,
        user_id: UUID,
    ) -> Dict[str, Any]:
        """
        Process a single experience and extract structured metadata
        
        Args:
            db: Database session
            experience_id: UUID of experience to process
            user_id: Owner's user ID
        
        Returns:
            Extracted metadata dictionary
        """
        # Fetch experience
        result = await db.execute(
            select(Experience).where(
                Experience.id == experience_id,
                Experience.user_id == user_id
            )
        )
        experience = result.scalar_one_or_none()
        
        if not experience:
            raise ValueError(f"Experience {experience_id} not found")
        
        if not experience.raw_description:
            raise ValueError("Experience has no raw description to process")
        
        # Build context for LLM
        context = f"""
Company: {experience.company_name}
Role: {experience.job_title}
Duration: {experience.start_date} to {experience.end_date or 'Present'}
Type: {experience.employment_type or 'Full-time'}

Description:
{experience.raw_description}
"""
        
        # Call LLM
        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": PROCESSOR_SYSTEM_PROMPT},
                {"role": "user", "content": f"Analyze this experience:\n\n{context}"}
            ],
            temperature=0.3,  # Lower temperature for consistent extraction
            response_format={"type": "json_object"}
        )
        
        # Parse response
        try:
            metadata = json.loads(response.content)
        except json.JSONDecodeError:
            metadata = {"error": "Failed to parse LLM response", "raw": response.content}
        
        # Update experience with metadata
        experience.processed_metadata = metadata
        
        # Generate embedding for the experience
        combined_text = f"{experience.job_title} at {experience.company_name}. {experience.raw_description}"
        embedding_response = await self.llm.embed(combined_text)
        experience.embedding = embedding_response.embedding
        
        # Log LLM usage
        log = LLMLog(
            user_id=user_id,
            operation_type="process_experience",
            model_used=response.model,
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            total_tokens=response.total_tokens,
            estimated_cost_cents=self.llm.estimate_cost_cents(
                response.model, response.prompt_tokens, response.completion_tokens
            ),
            latency_ms=response.latency_ms,
            related_entity_type="experience",
            related_entity_id=experience_id,
        )
        db.add(log)
        
        await db.commit()
        
        return metadata
    
    async def process_project(
        self,
        db: AsyncSession,
        project_id: UUID,
        user_id: UUID,
    ) -> Dict[str, Any]:
        """
        Process a project and extract structured metadata
        """
        result = await db.execute(
            select(Project).where(
                Project.id == project_id,
                Project.user_id == user_id
            )
        )
        project = result.scalar_one_or_none()
        
        if not project:
            raise ValueError(f"Project {project_id} not found")
        
        if not project.raw_description:
            raise ValueError("Project has no raw description to process")
        
        context = f"""
Project: {project.name}
Type: {project.project_type or 'Personal'}
Tech Stack: {', '.join(project.tech_stack or [])}

Description:
{project.raw_description}
"""
        
        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": PROCESSOR_SYSTEM_PROMPT},
                {"role": "user", "content": f"Analyze this project:\n\n{context}"}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        try:
            metadata = json.loads(response.content)
        except json.JSONDecodeError:
            metadata = {"error": "Failed to parse LLM response", "raw": response.content}
        
        project.processed_metadata = metadata
        
        # Generate embedding
        combined_text = f"{project.name}. {project.tagline or ''} {project.raw_description}"
        embedding_response = await self.llm.embed(combined_text)
        project.embedding = embedding_response.embedding
        
        # Log usage
        log = LLMLog(
            user_id=user_id,
            operation_type="process_project",
            model_used=response.model,
            prompt_tokens=response.prompt_tokens,
            completion_tokens=response.completion_tokens,
            total_tokens=response.total_tokens,
            estimated_cost_cents=self.llm.estimate_cost_cents(
                response.model, response.prompt_tokens, response.completion_tokens
            ),
            latency_ms=response.latency_ms,
            related_entity_type="project",
            related_entity_id=project_id,
        )
        db.add(log)
        
        await db.commit()
        
        return metadata
    
    async def analyze_job_description(
        self,
        db: AsyncSession,
        job_id: UUID,
        user_id: UUID,
    ) -> Dict[str, Any]:
        """
        Analyze a job description and extract requirements
        """
        result = await db.execute(
            select(JobDescription).where(
                JobDescription.id == job_id,
                JobDescription.user_id == user_id
            )
        )
        job = result.scalar_one_or_none()
        
        if not job:
            raise ValueError(f"Job description {job_id} not found")
        
        context = f"""
Company: {job.company_name}
Position: {job.job_title}
Location: {job.location or 'Not specified'}
Remote: {job.remote_type or 'Not specified'}

Job Description:
{job.raw_description}
"""
        
        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": JD_ANALYZER_SYSTEM_PROMPT},
                {"role": "user", "content": f"Analyze this job description:\n\n{context}"}
            ],
            temperature=0.3,
            response_format={"type": "json_object"}
        )
        
        try:
            requirements = json.loads(response.content)
        except json.JSONDecodeError:
            requirements = {"error": "Failed to parse", "raw": response.content}
        
        job.extracted_requirements = requirements
        
        # Generate embedding for semantic matching
        embedding_response = await self.llm.embed(job.raw_description)
        job.embedding = embedding_response.embedding
        
        # Log usage
        log = LLMLog(
            user_id=user_id,
            operation_type="analyze_jd",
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
        
        await db.commit()
        
        return requirements
    
    async def batch_process_experiences(
        self,
        db: AsyncSession,
        user_id: UUID,
    ) -> List[Dict[str, Any]]:
        """
        Process all unprocessed experiences for a user
        """
        result = await db.execute(
            select(Experience).where(
                Experience.user_id == user_id,
                Experience.processed_metadata == {},
                Experience.raw_description.isnot(None)
            )
        )
        experiences = result.scalars().all()
        
        results = []
        for exp in experiences:
            try:
                metadata = await self.process_experience(db, exp.id, user_id)
                results.append({"experience_id": str(exp.id), "status": "success", "metadata": metadata})
            except Exception as e:
                results.append({"experience_id": str(exp.id), "status": "error", "error": str(e)})
        
        return results
