import openai
from typing import List, Dict, Tuple
from sqlalchemy.orm import Session
from app.models.models import BulletPoint, JobDescription
from app.services.embedding_service import embedding_service
from app.core.config import settings

openai.api_key = settings.OPENAI_API_KEY


class BulletMatcher:
    """Service for matching and optimizing bullet points for job descriptions"""
    
    async def find_best_bullets(
        self,
        db: Session,
        job_description_id: int,
        max_bullets: int = 10,
        categories: List[str] = None
    ) -> List[Tuple[BulletPoint, float]]:
        """
        Find best matching bullets for a job description
        
        Returns:
            List of (BulletPoint, relevance_score) tuples
        """
        # Get job description
        job_desc = db.query(JobDescription).filter(
            JobDescription.id == job_description_id
        ).first()
        
        if not job_desc or not job_desc.embedding:
            return []
        
        # Get all bullet points
        query = db.query(BulletPoint)
        if categories:
            query = query.filter(BulletPoint.categories.overlap(categories))
        
        bullets = query.all()
        
        if not bullets:
            return []
        
        # Calculate similarity scores
        candidate_embeddings = [
            (bullet.id, bullet.embedding) 
            for bullet in bullets 
            if bullet.embedding
        ]
        
        similar = embedding_service.find_most_similar(
            job_desc.embedding,
            candidate_embeddings,
            top_k=max_bullets
        )
        
        # Map back to bullet points
        bullet_map = {b.id: b for b in bullets}
        results = [
            (bullet_map[bullet_id], score)
            for bullet_id, score in similar
            if bullet_id in bullet_map
        ]
        
        return results
    
    async def tailor_bullet_to_job(
        self,
        bullet_content: str,
        job_description: str,
        job_keywords: List[str]
    ) -> str:
        """
        Rewrite a bullet point to better match a job description
        
        Keeps the facts the same but adjusts terminology and emphasis
        """
        try:
            keywords_str = ", ".join(job_keywords[:10])
            
            response = await openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": f"""You are an expert resume writer. Rewrite the given bullet point to better match the job description.

Rules:
1. Keep all facts and metrics exactly the same
2. Adjust terminology to match job keywords: {keywords_str}
3. Emphasize relevant aspects
4. Use strong action verbs
5. Keep it under 150 words
6. Maintain professional tone
7. Do NOT invent new facts or numbers
8. Return ONLY the rewritten bullet point, no explanation"""
                    },
                    {
                        "role": "user",
                        "content": f"""Job Description (relevant excerpt):
{job_description[:500]}

Original Bullet Point:
{bullet_content}

Rewrite this bullet point to better match the job requirements:"""
                    }
                ],
                temperature=0.7,
                max_tokens=200
            )
            
            return response.choices[0].message.content.strip()
            
        except Exception as e:
            print(f"Error tailoring bullet: {e}")
            return bullet_content  # Return original on error
    
    async def generate_bullet_from_experience(
        self,
        job_title: str,
        company: str,
        description: str,
        job_requirements: str
    ) -> List[str]:
        """
        Generate new bullet points from raw experience description
        
        Returns list of 3-5 bullet points
        """
        try:
            response = await openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": """You are an expert resume writer. Generate 3-5 strong bullet points from the experience description.

Requirements:
1. Use STAR format (Situation, Task, Action, Result)
2. Include metrics where possible
3. Start with strong action verbs
4. Keep each bullet under 150 words
5. Focus on achievements, not duties
6. Match terminology from job requirements
7. Be specific and quantifiable

Return ONLY the bullet points, one per line, starting with •"""
                    },
                    {
                        "role": "user",
                        "content": f"""Position: {job_title} at {company}

Experience Description:
{description}

Target Job Requirements:
{job_requirements[:500]}

Generate bullet points:"""
                    }
                ],
                temperature=0.7,
                max_tokens=500
            )
            
            content = response.choices[0].message.content
            bullets = [
                line.strip().lstrip('•').strip()
                for line in content.split('\n')
                if line.strip() and (line.strip().startswith('•') or line.strip().startswith('-'))
            ]
            
            return bullets[:5]  # Max 5 bullets
            
        except Exception as e:
            print(f"Error generating bullets: {e}")
            return []
    
    def rank_bullets_by_impact(
        self,
        bullets: List[str]
    ) -> List[Tuple[str, float]]:
        """
        Rank bullets by impact score based on:
        - Presence of metrics
        - Use of strong action verbs
        - Specificity
        - Length (not too short, not too long)
        
        Returns List of (bullet, score) tuples
        """
        import re
        
        STRONG_VERBS = {
            'led', 'managed', 'built', 'designed', 'developed', 'created',
            'implemented', 'launched', 'optimized', 'improved', 'increased',
            'reduced', 'achieved', 'delivered', 'architected', 'engineered',
            'spearheaded', 'established', 'transformed', 'scaled'
        }
        
        ranked = []
        
        for bullet in bullets:
            score = 0.0
            words = bullet.lower().split()
            
            # Check for metrics (numbers, percentages)
            if re.search(r'\d+%|\d+x|\d+\+|$\d+', bullet):
                score += 3.0
            
            # Check for strong action verbs
            first_word = words[0] if words else ''
            if first_word.lower() in STRONG_VERBS:
                score += 2.0
            
            # Length score (optimal 10-25 words)
            word_count = len(words)
            if 10 <= word_count <= 25:
                score += 2.0
            elif word_count < 10:
                score += 1.0
            elif word_count > 30:
                score -= 1.0
            
            # Specificity (presence of technical terms)
            if any(word in bullet.lower() for word in ['api', 'system', 'pipeline', 'framework', 'algorithm']):
                score += 1.0
            
            ranked.append((bullet, score))
        
        # Sort by score (descending)
        ranked.sort(key=lambda x: x[1], reverse=True)
        
        return ranked
    
    async def optimize_bullet_set(
        self,
        bullets: List[str],
        job_keywords: List[str],
        max_bullets: int = 5
    ) -> List[str]:
        """
        Optimize a set of bullets to:
        1. Cover maximum keywords
        2. Avoid redundancy
        3. Maintain impact
        
        Returns optimized list of bullets
        """
        # Score each bullet
        scored = []
        for bullet in bullets:
            score = 0.0
            
            # Keyword coverage
            matched_keywords = sum(
                1 for kw in job_keywords 
                if kw.lower() in bullet.lower()
            )
            score += matched_keywords * 2
            
            # Impact score
            impact_scores = self.rank_bullets_by_impact([bullet])
            score += impact_scores[0][1]
            
            scored.append((bullet, score))
        
        # Sort by score
        scored.sort(key=lambda x: x[1], reverse=True)
        
        # Select bullets ensuring keyword diversity
        selected = []
        covered_keywords = set()
        
        for bullet, _ in scored:
            if len(selected) >= max_bullets:
                break
            
            # Check which new keywords this bullet covers
            bullet_keywords = {
                kw for kw in job_keywords 
                if kw.lower() in bullet.lower()
            }
            
            new_keywords = bullet_keywords - covered_keywords
            
            # Add if it covers new keywords or we need more bullets
            if new_keywords or len(selected) < max_bullets // 2:
                selected.append(bullet)
                covered_keywords.update(bullet_keywords)
        
        return selected


bullet_matcher = BulletMatcher()
