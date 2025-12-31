"""
Tailor Service - Gap Analysis & Content Selection Engine
Matches candidate experience against job requirements
"""
import json
from typing import Dict, Any, List, Optional, Tuple
from uuid import UUID
from dataclasses import dataclass
import re
import json

from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text
from sqlalchemy.orm import selectinload

from app.core.llm import LLMClient, TAILOR_SYSTEM_PROMPT
from app.db.models import (
    Experience, ExperienceBullet,
    Project, ProjectBullet,
    JobDescription, Profile, Skill,
    GeneratedResume, LLMLog, Achievement, Certification
)


@dataclass
class MatchResult:
    """Result of matching an item against JD"""
    item_id: UUID
    item_type: str  # 'experience', 'project', 'bullet'
    relevance_score: float  # 0-100
    matched_keywords: List[str]
    semantic_similarity: float


@dataclass
class GapAnalysis:
    """Complete gap analysis results"""
    coverage_score: int  # 0-100
    matched_skills: List[str]
    missing_skills: List[str]
    matched_experiences: List[MatchResult]
    matched_projects: List[MatchResult]
    recommendations: List[str]


class TailorService:
    """
    Performs gap analysis between job descriptions and candidate profile,
    then selects and tailors content for maximum ATS match
    """
    
    # Scoring weights
    WEIGHTS = {
        "keyword_match": 0.30,
        "semantic_similarity": 0.40,
        "recency": 0.15,
        "impact_level": 0.15,
    }
    
    def __init__(self, llm_client: LLMClient):
        self.llm = llm_client
    
    # ---------------------------------------------------------------------
    # Text helpers
    # ---------------------------------------------------------------------
    @staticmethod
    def _clean_text(val: str) -> str:
        if not val:
            return ""
        # Replace newlines and collapse multiple spaces
        return re.sub(r"\s+", " ", val.replace("\n", " ")).strip()
    
    @staticmethod
    def _truncate_chars(val: str, limit: int) -> str:
        if not val:
            return ""
        if len(val) <= limit:
            return val
        return val[: limit - 3].rstrip() + "..."
    
    @staticmethod
    def _truncate_words(val: str, max_words: int) -> str:
        if not val:
            return ""
        parts = val.split()
        if len(parts) <= max_words:
            return val
        return " ".join(parts[:max_words]) + "..."
    
    async def analyze_gap(
        self,
        db: AsyncSession,
        job_id: UUID,
        user_id: UUID,
    ) -> GapAnalysis:
        """
        Perform comprehensive gap analysis between JD and user profile
        
        Args:
            db: Database session
            job_id: Target job description
            user_id: Candidate's user ID
        
        Returns:
            GapAnalysis with match scores and recommendations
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
        
        # Check if job has been analyzed (extracted_requirements should be a non-empty dict)
        reqs = job.extracted_requirements
        if reqs is None or not isinstance(reqs, dict) or len(reqs) == 0:
            import logging
            logger = logging.getLogger(__name__)
            logger.warning(f"Job {job_id}: extracted_requirements is invalid (type={type(reqs)}, value={reqs})")
            raise ValueError("Job description has not been analyzed yet")
        
        # Check if analysis contains error
        if "error" in reqs:
            raise ValueError(f"Job description analysis failed: {reqs.get('error', 'Unknown error')}")
        
        # Fetch user's skills
        skills_result = await db.execute(
            select(Skill).where(Skill.user_id == user_id)
        )
        user_skills = [s.name.lower() for s in skills_result.scalars().all()]
        
        # Extract JD requirements (safely handle missing or invalid data)
        # reqs already set above
        required_skills = [s.lower() for s in reqs.get("required_skills", []) if isinstance(s, str)]
        preferred_skills = [s.lower() for s in reqs.get("preferred_skills", []) if isinstance(s, str)]
        all_jd_skills = required_skills + preferred_skills
        
        # Calculate skill coverage
        matched_skills = [s for s in all_jd_skills if s in user_skills]
        missing_skills = [s for s in required_skills if s not in user_skills]
        
        # Semantic search for relevant experiences
        embedding = job.embedding
        has_embedding = embedding is not None and len(embedding) > 0
        if has_embedding:
            embedding_param = self._serialize_embedding(embedding)
            experience_matches = await self._semantic_search_experiences(
                db, user_id, embedding_param
            )
            project_matches = await self._semantic_search_projects(
                db, user_id, embedding_param
            )
        else:
            experience_matches = []
            project_matches = []
        
        # Calculate overall coverage score
        skill_coverage = len(matched_skills) / len(all_jd_skills) * 100 if all_jd_skills else 100
        experience_coverage = (
            sum(m.relevance_score for m in experience_matches[:3]) / 3
            if experience_matches else 0
        )
        coverage_score = int(skill_coverage * 0.4 + experience_coverage * 0.6)
        
        # Generate recommendations
        recommendations = self._generate_recommendations(
            missing_skills,
            experience_matches,
            reqs.get("years_experience", {}).get("minimum", 0)
        )
        
        return GapAnalysis(
            coverage_score=coverage_score,
            matched_skills=matched_skills,
            missing_skills=missing_skills,
            matched_experiences=experience_matches,
            matched_projects=project_matches,
            recommendations=recommendations,
        )
    
    async def _semantic_search_experiences(
        self,
        db: AsyncSession,
        user_id: UUID,
        target_embedding: List[float],
        limit: int = 10,
    ) -> List[MatchResult]:
        """
        Find semantically similar experiences using pgvector
        """
        # Use raw SQL for vector similarity search
        query = text("""
            SELECT 
                id,
                company_name,
                job_title,
                1 - (embedding <=> :embedding) as similarity
            FROM experiences
            WHERE user_id = :user_id
              AND embedding IS NOT NULL
            ORDER BY embedding <=> :embedding
            LIMIT :limit
        """)
        
        result = await db.execute(
            query,
            {
                "embedding": target_embedding,
                "user_id": str(user_id),
                "limit": limit
            }
        )
        
        matches = []
        for row in result:
            matches.append(MatchResult(
                item_id=row.id,
                item_type="experience",
                relevance_score=row.similarity * 100,
                matched_keywords=[],  # Populated later
                semantic_similarity=row.similarity,
            ))
        
        return matches
    
    async def _semantic_search_projects(
        self,
        db: AsyncSession,
        user_id: UUID,
        target_embedding: List[float],
        limit: int = 5,
    ) -> List[MatchResult]:
        """
        Find semantically similar projects
        """
        query = text("""
            SELECT 
                id,
                name,
                1 - (embedding <=> :embedding) as similarity
            FROM projects
            WHERE user_id = :user_id
              AND embedding IS NOT NULL
            ORDER BY embedding <=> :embedding
            LIMIT :limit
        """)
        
        result = await db.execute(
            query,
            {
                "embedding": target_embedding,
                "user_id": str(user_id),
                "limit": limit
            }
        )
        
        matches = []
        for row in result:
            matches.append(MatchResult(
                item_id=row.id,
                item_type="project",
                relevance_score=row.similarity * 100,
                matched_keywords=[],
            semantic_similarity=row.similarity,
        ))
        
        return matches

    @staticmethod
    def _serialize_embedding(embedding: Any) -> str:
        """
        Normalize embeddings to a pgvector-compatible string.
        Handles numpy arrays and lists to avoid invalid '...' representations.
        """
        if embedding is None:
            return ""
        if hasattr(embedding, "tolist"):
            embedding = embedding.tolist()
        if isinstance(embedding, (list, tuple)):
            return "[" + ",".join(str(float(x)) for x in embedding) + "]"
        return str(embedding)
    
    async def select_and_tailor(
        self,
        db: AsyncSession,
        job_id: UUID,
        user_id: UUID,
        gap_analysis: Optional[GapAnalysis] = None,
    ) -> Dict[str, Any]:
        """
        Select best content and generate tailored professional summary
        
        Args:
            db: Database session
            job_id: Target job
            user_id: User ID
            gap_analysis: Optional pre-computed analysis
        
        Returns:
            Tailored content selection with summary
        """
        if not gap_analysis:
            gap_analysis = await self.analyze_gap(db, job_id, user_id)
        
        # Fetch full data for matched items
        jd_result = await db.execute(
            select(JobDescription).where(JobDescription.id == job_id)
        )
        job = jd_result.scalar_one()
        
        profile_result = await db.execute(
            select(Profile).where(Profile.user_id == user_id)
        )
        profile = profile_result.scalar_one_or_none()
        
        # Fetch matched experiences with bullets
        experience_ids = [m.item_id for m in gap_analysis.matched_experiences[:4]]
        exp_result = await db.execute(
            select(Experience)
            .options(selectinload(Experience.bullets))
            .where(Experience.id.in_(experience_ids))
        )
        experiences = {e.id: e for e in exp_result.scalars().all()}
        
        # Build context for LLM
        exp_context = []
        for match in gap_analysis.matched_experiences[:4]:
            if match.item_id in experiences:
                exp = experiences[match.item_id]
                bullets = sorted(exp.bullets, key=lambda b: b.display_order)[:5]
                exp_context.append({
                    "id": str(exp.id),
                    "company": exp.company_name,
                    "title": exp.job_title,
                    "relevance_score": match.relevance_score,
                    "bullets": [
                        {"id": str(b.id), "text": b.optimized_text or b.original_text}
                        for b in bullets
                    ]
                })
        
        # Call LLM for tailoring
        prompt = f"""
Target Job:
- Company: {job.company_name}
- Position: {job.job_title}
- Requirements: {json.dumps(job.extracted_requirements, indent=2)}

Candidate Profile:
- Name: {profile.first_name} {profile.last_name if profile else 'N/A'}
- Headline: {profile.headline if profile else 'N/A'}

Gap Analysis:
- Coverage Score: {gap_analysis.coverage_score}%
- Matched Skills: {gap_analysis.matched_skills}
- Missing Skills: {gap_analysis.missing_skills}

Candidate Experiences (ranked by relevance):
{json.dumps(exp_context, indent=2)}

Generate:
1. A tailored professional summary (3-4 sentences)
2. Ranking of which experiences to include
3. For each experience, which bullets best match the JD
4. Skills to highlight in order of importance
"""
        
        response = await self.llm.complete(
            messages=[
                {"role": "system", "content": TAILOR_SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.5,
            response_format={"type": "json_object"}
        )
        
        try:
            tailored = json.loads(response.content)
        except json.JSONDecodeError:
            tailored = {"error": "Failed to parse", "raw": response.content}
        
        # Log usage
        log = LLMLog(
            user_id=user_id,
            operation_type="tailor_content",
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
        
        return {
            "gap_analysis": {
                "coverage_score": gap_analysis.coverage_score,
                "matched_skills": gap_analysis.matched_skills,
                "missing_skills": gap_analysis.missing_skills,
            },
            "tailored_content": tailored,
            "experience_matches": [
                {"id": str(m.item_id), "score": m.relevance_score}
                for m in gap_analysis.matched_experiences
            ],
        }
    
    async def generate_tailored_resume_json(
        self,
        db: AsyncSession,
        job_id: UUID,
        user_id: UUID,
        selected_experiences: Optional[List[UUID]] = None,
        selected_projects: Optional[List[UUID]] = None,
    ) -> Dict[str, Any]:
        """
        Generate complete resume JSON structure for template rendering
        """
        # Get tailored content
        tailored = await self.select_and_tailor(db, job_id, user_id)
        summary_raw = self._clean_text(tailored["tailored_content"].get("professional_summary", ""))
        summary = self._shorten_summary(summary_raw)
        
        # Fetch profile
        profile_result = await db.execute(
            select(Profile).where(Profile.user_id == user_id)
        )
        profile = profile_result.scalar_one_or_none()
        
        # Fetch education
        from app.db.models import Education
        edu_result = await db.execute(
            select(Education).where(Education.user_id == user_id)
            .order_by(Education.end_date.desc())
        )
        education = edu_result.scalars().all()

        # Fetch achievements
        ach_result = await db.execute(
            select(Achievement)
            .where(Achievement.user_id == user_id)
            .order_by(Achievement.achieved_date.desc().nullslast(), Achievement.created_at.desc())
        )
        achievements = ach_result.scalars().all()

        # Fetch certifications
        cert_result = await db.execute(
            select(Certification)
            .where(Certification.user_id == user_id)
            .order_by(Certification.issue_date.desc().nullslast(), Certification.created_at.desc())
        )
        certifications = cert_result.scalars().all()
        
        # Fetch skills by category
        skills_result = await db.execute(
            select(Skill).where(Skill.user_id == user_id)
            .order_by(Skill.display_order)
        )
        skills = skills_result.scalars().all()
        
        skills_by_category = {}
        for skill in skills:
            cat = self._clean_text(skill.category or "Other") or "Other"
            name_raw = self._clean_text(skill.name)
            if not name_raw:
                continue
            # Split very long skill strings into smaller tokens
            tokens = [name_raw]
            if len(name_raw) > 80 and any(d in name_raw for d in [",", ";", "|"]):
                tokens = [t.strip(" ;|,") for t in re.split(r"[;,|]", name_raw) if t.strip(" ;|,")]
            # Further split on " - " or " and " patterns to avoid run-ons
            split_tokens = []
            for tok in tokens:
                if len(tok) > 70 and (" and " in tok or " & " in tok):
                    split_tokens.extend([p.strip(" ,") for p in re.split(r"\band\b|\&", tok) if p.strip(" ,")])
                else:
                    split_tokens.append(tok)
            tokens = split_tokens or tokens
            for tok in tokens:
                tok = self._truncate_chars(tok, 60)
                if not tok:
                    continue
                if cat not in skills_by_category:
                    skills_by_category[cat] = []
                skills_by_category[cat].append(tok)
        # Limit per category to avoid overflow and keep most relevant/short
        for cat, items in list(skills_by_category.items()):
            pruned = items[:8]
            skills_by_category[cat] = pruned

        # Re-rank and trim skills using LLM against job requirements for better fit
        skills_by_category = await self._rank_skills_with_llm(
            skills_by_category,
            tailored.get("gap_analysis") or {},
            job_id,
            user_id,
        )
        
        # Use selected or auto-selected experiences
        exp_ids = selected_experiences or [
            UUID(e["id"]) for e in tailored["experience_matches"][:4]
        ]
        
        exp_result = await db.execute(
            select(Experience)
            .options(selectinload(Experience.bullets))
            .where(Experience.id.in_(exp_ids))
        )
        experiences = exp_result.scalars().all()
        
        # Build experience data
        exp_data = []
        for exp in sorted(experiences, key=lambda e: e.start_date, reverse=True):
            bullets = sorted(exp.bullets, key=lambda b: b.display_order)[:4]
            
            date_range = f"{exp.start_date.strftime('%b %Y')} - "
            date_range += "Present" if exp.is_current else exp.end_date.strftime('%b %Y')
            
            exp_data.append({
                "company_name": exp.company_name,
                "job_title": exp.job_title,
                "location": exp.location or "",
                "date_range": date_range,
                "bullets": [
                    {
                        "text": self._truncate_chars(
                            self._clean_text(b.optimized_text or b.original_text),
                            150,
                        )
                    }
                    for b in bullets
                ]
            })
        
        # Build education data
        edu_data = []
        for edu in education:
            date_range = ""
            if edu.start_date:
                date_range = f"{edu.start_date.strftime('%b %Y')} - "
                date_range += "Present" if edu.is_current else edu.end_date.strftime('%b %Y') if edu.end_date else ""
            
            edu_data.append({
                "institution": edu.institution,
                "degree": edu.degree,
                "field_of_study": edu.field_of_study,
                "location": edu.location or "",
                "date_range": date_range,
                "gpa": str(edu.gpa) if edu.gpa else None,
                "gpa_scale": str(edu.gpa_scale) if edu.gpa_scale else "4.0",
                "honors": edu.honors or [],
                "relevant_coursework": edu.relevant_coursework or [],
            })

        ach_data = []
        for ach in achievements:
            date_val = ach.achieved_date.strftime('%b %Y') if ach.achieved_date else ""
            # Split descriptions into bullets if bullet markers present
            bullets = []
            if ach.description:
                if "•" in ach.description:
                    bullets = [self._truncate_words(self._clean_text(b.strip(" -•")), 20) for b in ach.description.split("•") if b.strip(" -•")]
                else:
                    bullets = [self._truncate_words(self._clean_text(ach.description), 20)]
            ach_data.append({
                "title": ach.title,
                "description": self._truncate_chars(self._clean_text(ach.description or ""), 150),
                "bullets": bullets,
                "category": ach.category or "",
                "achieved_date": date_val,
                "url": ach.url or "",
            })

        cert_data = []
        for cert in certifications:
            issue = cert.issue_date.strftime('%b %Y') if cert.issue_date else ""
            cert_data.append({
                "name": cert.name,
                "issuing_organization": cert.issuing_organization,
                "issue_date": issue,
                "credential_url": cert.credential_url or "",
            })
        
        # Build final resume JSON
        resume_json = {
            "profile": {
                "first_name": profile.first_name if profile else "",
                "last_name": profile.last_name if profile else "",
                "headline": profile.headline if profile else "",
                "email": profile.email if profile else "",
                "phone": profile.phone if profile else "",
                "location_city": profile.location_city if profile else "",
                "location_state": profile.location_state if profile else "",
                "linkedin_url": profile.linkedin_url if profile else "",
                "github_url": profile.github_url if profile else "",
                "portfolio_url": profile.portfolio_url if profile else "",
            },
            "professional_summary": summary,
            "experiences": exp_data,
            "education": edu_data,
            "skills": skills_by_category,
            "projects": [],  # Add project handling similarly
            "certifications": cert_data,
            "achievements": ach_data,
        }
        
        return resume_json
    
    def _generate_recommendations(
        self,
        missing_skills: List[str],
        experience_matches: List[MatchResult],
        required_years: int,
    ) -> List[str]:
        """
        Generate actionable recommendations based on gaps
        """
        recommendations = []
        
        if missing_skills:
            top_missing = missing_skills[:3]
            recommendations.append(
                f"Consider highlighting any exposure to: {', '.join(top_missing)}"
            )
        
        if experience_matches:
            top_match = experience_matches[0]
            if top_match.relevance_score < 70:
                recommendations.append(
                    "Your experience may need significant tailoring for this role"
                )
            elif top_match.relevance_score >= 85:
                recommendations.append(
                    "Strong experience match - emphasize quantifiable achievements"
                )
        
        if len(missing_skills) > 5:
            recommendations.append(
                "This role requires skills outside your documented experience. "
                "Consider if transferable skills apply."
            )
        
        return recommendations

    async def _rank_skills_with_llm(
        self,
        skills_by_category: Dict[str, List[str]],
        gap_analysis: Dict[str, Any],
        job_id: UUID,
        user_id: UUID,
        max_total: int = 12,
        max_per_category: int = 6,
    ) -> Dict[str, List[str]]:
        """
        Use LLM to select the most relevant skills for the JD.
        """
        try:
            required = []
            if gap_analysis:
                required = gap_analysis.get("missing_skills", []) + gap_analysis.get("matched_skills", [])
            # Flatten skills
            skill_items = []
            for cat, items in skills_by_category.items():
                for s in items:
                    skill_items.append({"category": cat, "skill": s})
            if not skill_items:
                return skills_by_category

            prompt = {
                "job_required_skills": required,
                "available_skills": skill_items,
                "instructions": [
                    f"Select up to {max_total} skills most relevant to the job.",
                    f"Keep at most {max_per_category} per category.",
                    "Only choose from available_skills; do not invent new skills.",
                    "Return JSON object {\"category\": [skills...]}. Keep concise skill names.",
                ],
            }

            response = await self.llm.complete(
                messages=[
                    {"role": "system", "content": "You select the most relevant skills for the job from a provided list."},
                    {"role": "user", "content": json.dumps(prompt, indent=2)},
                ],
                temperature=0.2,
                response_format={"type": "json_object"},
                max_tokens=400,
            )
            data = json.loads(response.content)
            if not isinstance(data, dict):
                return skills_by_category

            # Normalize output with caps
            result: Dict[str, List[str]] = {}
            total_count = 0
            for cat, items in data.items():
                if total_count >= max_total:
                    break
                if not isinstance(items, list):
                    continue
                pruned = []
                for s in items:
                    if total_count >= max_total:
                        break
                    if not isinstance(s, str):
                        continue
                    pruned.append(self._truncate_chars(self._clean_text(s), 60))
                    total_count += 1
                    if len(pruned) >= max_per_category:
                        break
                if pruned:
                    result[self._clean_text(cat) or "Other"] = pruned

            # If LLM returned too few skills, backfill from original to ensure coverage
            if total_count < 5:
                return skills_by_category
            if total_count < max_total:
                for cat, items in skills_by_category.items():
                    if total_count >= max_total:
                        break
                    if cat not in result:
                        result[cat] = []
                    for s in items:
                        if total_count >= max_total:
                            break
                        if s in result[cat]:
                            continue
                        result[cat].append(s)
                        total_count += 1
                        if len(result[cat]) >= max_per_category:
                            break

            return result or skills_by_category
        except Exception:
            return skills_by_category

    @staticmethod
    def _shorten_summary(summary: str, max_sentences: int = 3, max_chars: int = 320) -> str:
        """
        Make the professional summary concise: keep only the first few sentences
        and cap character length to fit a single line block.
        """
        if not summary:
            return ""
        # Split by period and keep limited sentences
        parts = [p.strip() for p in summary.split(".") if p.strip()]
        kept = ". ".join(parts[:max_sentences])
        if len(kept) > max_chars:
            kept = kept[: max_chars - 3].rstrip() + "..."
        # Add period back if it was trimmed away
        if kept and not kept.endswith("."):
            kept += "."
        return kept
