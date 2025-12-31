"""
Optimizer Service - Bullet Point Rewriter
Transforms raw descriptions into ATS-optimized bullet points
"""
import json
import re
from typing import Dict, Any, List, Optional
from uuid import UUID

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.core.llm import LLMClient, OPTIMIZER_SYSTEM_PROMPT
from app.db.models import (
    Experience, ExperienceBullet, 
    Project, ProjectBullet, 
    JobDescription, LLMLog
)


class OptimizerService:
    """
    Optimizes raw bullet points into ATS-friendly format
    using the [Action Verb] + [Context] + [Result] formula
    """
    
    # Power verbs by category
    POWER_VERBS = {
        "leadership": [
            "Orchestrated", "Spearheaded", "Directed", "Championed", "Pioneered",
            "Established", "Launched", "Instituted", "Mobilized", "Galvanized"
        ],
        "technical": [
            "Architected", "Engineered", "Developed", "Implemented", "Integrated",
            "Automated", "Optimized", "Refactored", "Deployed", "Migrated"
        ],
        "impact": [
            "Accelerated", "Boosted", "Amplified", "Maximized", "Transformed",
            "Revolutionized", "Elevated", "Enhanced", "Streamlined", "Scaled"
        ],
        "collaboration": [
            "Partnered", "Coordinated", "Facilitated", "Mentored", "Enabled",
            "Collaborated", "Aligned", "Unified", "Cultivated", "Negotiated"
        ],
        "analysis": [
            "Analyzed", "Evaluated", "Assessed", "Identified", "Diagnosed",
            "Investigated", "Researched", "Discovered", "Uncovered", "Quantified"
        ]
    }
    
    # Placeholder patterns
    PLACEHOLDER_PATTERN = re.compile(r'\[([XYZ]|\d+\+?)\](%|K|M|users|team members)?')
    
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
    
    async def optimize_bullets(
        self,
        db: AsyncSession,
        experience_id: UUID,
        user_id: UUID,
        target_jd_id: Optional[UUID] = None,
    ) -> List[Dict[str, Any]]:
        """
        Optimize all bullet points for an experience
        
        Args:
            db: Database session
            experience_id: Experience to optimize
            user_id: Owner's user ID
            target_jd_id: Optional JD to tailor keywords towards
        
        Returns:
            List of optimized bullet data
        """
        # Fetch experience with bullets
        result = await db.execute(
            select(Experience).where(
                Experience.id == experience_id,
                Experience.user_id == user_id
            )
        )
        experience = result.scalar_one_or_none()
        
        if not experience:
            raise ValueError(f"Experience {experience_id} not found")
        
        # Fetch existing bullets
        bullets_result = await db.execute(
            select(ExperienceBullet).where(
                ExperienceBullet.experience_id == experience_id
            ).order_by(ExperienceBullet.display_order)
        )
        bullets = bullets_result.scalars().all()
        
        if not bullets:
            raise ValueError("No bullets to optimize")
        
        # Get target JD keywords if provided
        jd_keywords = []
        if target_jd_id:
            jd_result = await db.execute(
                select(JobDescription).where(JobDescription.id == target_jd_id)
            )
            jd = jd_result.scalar_one_or_none()
            if jd and jd.extracted_requirements:
                reqs = jd.extracted_requirements
                jd_keywords = (
                    reqs.get("required_skills", []) +
                    reqs.get("keywords", {}).get("technical", []) +
                    reqs.get("keywords", {}).get("domain", [])
                )
        
        # Build prompt with all bullets
        bullets_text = "\n".join([
            f"{i+1}. {b.original_text}"
            for i, b in enumerate(bullets)
        ])
        
        context = f"""
Experience Context:
- Company: {experience.company_name}
- Role: {experience.job_title}
- Industry Keywords to Include: {', '.join(jd_keywords[:15]) if jd_keywords else 'None specified'}

Original Bullet Points:
{bullets_text}

Optimize each bullet following the formula. Return optimized versions for ALL bullets."""
        
        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": OPTIMIZER_SYSTEM_PROMPT},
                {"role": "user", "content": context}
            ],
            temperature=0.5,
            response_format={"type": "json_object"}
        )
        
        try:
            # Handle both array and object responses
            parsed = json.loads(response.content)
            if isinstance(parsed, dict) and "bullets" in parsed:
                optimized_data = parsed["bullets"]
            elif isinstance(parsed, list):
                optimized_data = parsed
            else:
                optimized_data = [parsed]
        except json.JSONDecodeError:
            optimized_data = []
        
        # Update bullets with optimized versions
        results = []
        for i, bullet in enumerate(bullets):
            if i < len(optimized_data):
                opt = optimized_data[i]
                bullet.optimized_text = opt.get("text", bullet.original_text)
                bullet.action_verb = opt.get("action_verb")
                bullet.has_placeholder = opt.get("has_placeholder", False)
                bullet.placeholder_fields = opt.get("placeholders", [])
                bullet.category = opt.get("category")
                bullet.keywords = opt.get("keywords_used", [])
                
                # Generate embedding for the optimized bullet
                embed_text = bullet.optimized_text or bullet.original_text
                embedding_response = await self.llm.embed(embed_text)
                bullet.embedding = embedding_response.embedding
                
                results.append({
                    "bullet_id": str(bullet.id),
                    "original": bullet.original_text,
                    "optimized": bullet.optimized_text,
                    "action_verb": bullet.action_verb,
                    "has_placeholder": bullet.has_placeholder,
                    "category": bullet.category,
                })
        
        # Log LLM usage
        log = LLMLog(
            user_id=user_id,
            operation_type="optimize_bullets",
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
        
        return results
    
    async def optimize_project_bullets(
        self,
        db: AsyncSession,
        project_id: UUID,
        user_id: UUID,
        target_jd_id: Optional[UUID] = None,
    ) -> List[Dict[str, Any]]:
        """
        Optimize all bullet points for a project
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
        
        bullets_result = await db.execute(
            select(ProjectBullet).where(
                ProjectBullet.project_id == project_id
            ).order_by(ProjectBullet.display_order)
        )
        bullets = bullets_result.scalars().all()
        
        if not bullets:
            raise ValueError("No bullets to optimize")
        
        # Get JD keywords
        jd_keywords = []
        if target_jd_id:
            jd_result = await db.execute(
                select(JobDescription).where(JobDescription.id == target_jd_id)
            )
            jd = jd_result.scalar_one_or_none()
            if jd and jd.extracted_requirements:
                reqs = jd.extracted_requirements
                jd_keywords = (
                    reqs.get("required_skills", []) +
                    reqs.get("keywords", {}).get("technical", [])
                )
        
        bullets_text = "\n".join([
            f"{i+1}. {b.original_text}"
            for i, b in enumerate(bullets)
        ])
        
        context = f"""
Project Context:
- Name: {project.name}
- Type: {project.project_type or 'Personal'}
- Tech Stack: {', '.join(project.tech_stack or [])}
- Keywords to Include: {', '.join(jd_keywords[:15]) if jd_keywords else 'None specified'}

Original Bullet Points:
{bullets_text}

Optimize each bullet. Emphasize technical implementation and measurable outcomes."""
        
        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": OPTIMIZER_SYSTEM_PROMPT},
                {"role": "user", "content": context}
            ],
            temperature=0.5,
            response_format={"type": "json_object"}
        )
        
        try:
            parsed = json.loads(response.content)
            if isinstance(parsed, dict) and "bullets" in parsed:
                optimized_data = parsed["bullets"]
            elif isinstance(parsed, list):
                optimized_data = parsed
            else:
                optimized_data = [parsed]
        except json.JSONDecodeError:
            optimized_data = []
        
        results = []
        for i, bullet in enumerate(bullets):
            if i < len(optimized_data):
                opt = optimized_data[i]
                bullet.optimized_text = opt.get("text", bullet.original_text)
                bullet.action_verb = opt.get("action_verb")
                bullet.has_placeholder = opt.get("has_placeholder", False)
                bullet.placeholder_fields = opt.get("placeholders", [])
                bullet.category = opt.get("category")
                bullet.keywords = opt.get("keywords_used", [])
                
                embed_text = bullet.optimized_text or bullet.original_text
                embedding_response = await self.llm.embed(embed_text)
                bullet.embedding = embedding_response.embedding
                
                results.append({
                    "bullet_id": str(bullet.id),
                    "original": bullet.original_text,
                    "optimized": bullet.optimized_text,
                    "action_verb": bullet.action_verb,
                    "has_placeholder": bullet.has_placeholder,
                    "category": bullet.category,
                })
        
        log = LLMLog(
            user_id=user_id,
            operation_type="optimize_project_bullets",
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
        
        return results
    
    async def create_bullets_from_description(
        self,
        db: AsyncSession,
        experience_id: UUID,
        user_id: UUID,
        num_bullets: int = 4,
    ) -> List[ExperienceBullet]:
        """
        Auto-generate bullet points from raw experience description
        """
        result = await db.execute(
            select(Experience).where(
                Experience.id == experience_id,
                Experience.user_id == user_id
            )
        )
        experience = result.scalar_one_or_none()
        
        if not experience or not experience.raw_description:
            raise ValueError("Experience not found or has no description")
        
        prompt = f"""
Based on this experience description, generate {num_bullets} strong bullet points:

Company: {experience.company_name}
Role: {experience.job_title}

Description:
{experience.raw_description}

Generate {num_bullets} distinct bullet points that:
1. Each highlight a different achievement/responsibility
2. Follow the [Action Verb] + [Context] + [Result] formula
3. Are specific and quantifiable where possible
4. Cover different aspects (technical, leadership, impact)

Return JSON array with "bullets" key containing objects with "text" and "category"."""
        
        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": OPTIMIZER_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.6,
            response_format={"type": "json_object"}
        )
        
        try:
            parsed = json.loads(response.content)
            bullets_data = parsed.get("bullets", parsed) if isinstance(parsed, dict) else parsed
        except json.JSONDecodeError:
            bullets_data = []
        
        created_bullets = []
        for i, data in enumerate(bullets_data[:num_bullets]):
            text = data.get("text", data) if isinstance(data, dict) else str(data)
            category = data.get("category", "general") if isinstance(data, dict) else "general"
            
            # Check for placeholders
            has_placeholder = bool(self.PLACEHOLDER_PATTERN.search(text))
            placeholders = self.PLACEHOLDER_PATTERN.findall(text)
            
            bullet = ExperienceBullet(
                experience_id=experience_id,
                user_id=user_id,
                original_text=text,
                optimized_text=text,  # Already optimized by LLM
                has_placeholder=has_placeholder,
                placeholder_fields=[p[0] for p in placeholders],
                category=category,
                display_order=i,
                is_primary=i < 3,  # First 3 are primary
            )
            
            # Generate embedding
            embedding_response = await self.llm.embed(text)
            bullet.embedding = embedding_response.embedding
            
            db.add(bullet)
            created_bullets.append(bullet)
        
        # Log usage
        log = LLMLog(
            user_id=user_id,
            operation_type="create_bullets",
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
        
        return created_bullets
    
    def suggest_verb_upgrade(self, weak_verb: str) -> List[str]:
        """
        Suggest stronger action verbs for a weak verb
        """
        weak_verb = weak_verb.lower()
        
        upgrades = {
            "led": self.POWER_VERBS["leadership"],
            "managed": self.POWER_VERBS["leadership"][:5],
            "built": self.POWER_VERBS["technical"][:5],
            "made": self.POWER_VERBS["technical"][2:7],
            "worked": ["Delivered", "Executed", "Drove", "Contributed to", "Supported"],
            "helped": ["Enabled", "Facilitated", "Supported", "Empowered", "Assisted"],
            "improved": self.POWER_VERBS["impact"][:5],
            "created": self.POWER_VERBS["technical"][:3] + ["Designed", "Produced"],
            "did": ["Executed", "Delivered", "Accomplished", "Achieved", "Completed"],
        }
        
        return upgrades.get(weak_verb, self.POWER_VERBS["technical"][:5])
