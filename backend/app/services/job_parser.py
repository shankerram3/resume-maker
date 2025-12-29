import re
import openai
from typing import Dict, List, Set
from app.core.config import settings

openai.api_key = settings.OPENAI_API_KEY


class JobDescriptionParser:
    """Service for parsing job descriptions and extracting key information"""
    
    TECH_KEYWORDS = {
        'python', 'java', 'javascript', 'typescript', 'go', 'rust', 'c++', 'c#',
        'react', 'angular', 'vue', 'node', 'express', 'fastapi', 'django', 'flask',
        'aws', 'azure', 'gcp', 'docker', 'kubernetes', 'terraform',
        'postgresql', 'mysql', 'mongodb', 'redis', 'elasticsearch',
        'git', 'ci/cd', 'jenkins', 'github actions',
        'machine learning', 'ai', 'deep learning', 'nlp', 'computer vision',
        'rest', 'graphql', 'microservices', 'api',
        'agile', 'scrum', 'jira'
    }
    
    async def parse_job_description(self, text: str) -> Dict:
        """
        Parse job description using AI
        
        Returns dict with:
            - required_skills: List[str]
            - preferred_skills: List[str]
            - keywords: List[str]
            - title: str
            - company: str
            - responsibilities: List[str]
        """
        try:
            # Use OpenAI to extract structured data
            response = await openai.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {
                        "role": "system",
                        "content": """You are a job description parser. Extract key information and return as JSON.
                        
Return format:
{
    "title": "job title",
    "company": "company name or null",
    "required_skills": ["skill1", "skill2"],
    "preferred_skills": ["skill1", "skill2"],
    "responsibilities": ["resp1", "resp2"],
    "keywords": ["keyword1", "keyword2"]
}

Focus on technical skills, tools, and qualifications."""
                    },
                    {
                        "role": "user",
                        "content": text
                    }
                ],
                response_format={"type": "json_object"},
                temperature=0.3
            )
            
            import json
            parsed = json.loads(response.choices[0].message.content)
            
            # Also extract keywords using regex
            regex_keywords = self._extract_keywords_regex(text)
            
            # Combine AI and regex keywords
            all_keywords = set(parsed.get('keywords', []))
            all_keywords.update(regex_keywords)
            parsed['keywords'] = list(all_keywords)
            
            return parsed
            
        except Exception as e:
            print(f"Error parsing job description with AI: {e}")
            # Fallback to regex-based parsing
            return self._fallback_parse(text)
    
    def _extract_keywords_regex(self, text: str) -> Set[str]:
        """Extract technical keywords using regex patterns"""
        text_lower = text.lower()
        found_keywords = set()
        
        for keyword in self.TECH_KEYWORDS:
            # Use word boundaries for exact matching
            pattern = r'\b' + re.escape(keyword) + r'\b'
            if re.search(pattern, text_lower):
                found_keywords.add(keyword)
        
        return found_keywords
    
    def _fallback_parse(self, text: str) -> Dict:
        """Fallback parsing using regex only"""
        keywords = list(self._extract_keywords_regex(text))
        
        # Try to extract title (usually in first few lines)
        lines = text.split('\n')
        title = lines[0] if lines else "Unknown Position"
        
        return {
            'title': title,
            'company': None,
            'required_skills': keywords[:10],  # Top 10 as required
            'preferred_skills': keywords[10:20] if len(keywords) > 10 else [],
            'responsibilities': [],
            'keywords': keywords
        }
    
    def calculate_keyword_match(
        self, 
        resume_text: str, 
        job_keywords: List[str]
    ) -> Dict[str, float]:
        """
        Calculate how well resume matches job keywords
        
        Returns:
            Dict with keyword: match_count
        """
        resume_lower = resume_text.lower()
        matches = {}
        
        for keyword in job_keywords:
            # Count occurrences
            count = len(re.findall(r'\b' + re.escape(keyword.lower()) + r'\b', resume_lower))
            if count > 0:
                matches[keyword] = count
        
        return matches
    
    def calculate_ats_score(
        self,
        resume_text: str,
        job_keywords: List[str]
    ) -> float:
        """
        Calculate ATS compatibility score (0-100)
        
        Based on:
        - Keyword coverage
        - Keyword density
        - Formatting (simple is better)
        """
        matches = self.calculate_keyword_match(resume_text, job_keywords)
        
        # Keyword coverage (0-70 points)
        coverage = len(matches) / len(job_keywords) if job_keywords else 0
        coverage_score = coverage * 70
        
        # Keyword density (0-20 points)
        total_words = len(resume_text.split())
        total_keyword_occurrences = sum(matches.values())
        density = total_keyword_occurrences / total_words if total_words > 0 else 0
        
        # Optimal density is 2-4%
        if 0.02 <= density <= 0.04:
            density_score = 20
        elif density < 0.02:
            density_score = density / 0.02 * 20
        else:
            density_score = max(0, 20 - (density - 0.04) * 100)
        
        # Format score (0-10 points) - simple check
        format_score = 10  # Assume good formatting
        if resume_text.count('|') > 10:  # Too many special chars
            format_score -= 5
        
        total_score = coverage_score + density_score + format_score
        return min(100, max(0, total_score))


job_parser = JobDescriptionParser()
