"""
OpenAI LLM Client Wrapper
Handles all interactions with GPT models including embeddings
"""
import time
from typing import Optional, List, Dict, Any
from dataclasses import dataclass

from openai import AsyncOpenAI
from tenacity import retry, stop_after_attempt, wait_exponential


@dataclass
class LLMResponse:
    """Structured response from LLM"""
    content: str
    model: str
    prompt_tokens: int
    completion_tokens: int
    total_tokens: int
    latency_ms: int


@dataclass
class EmbeddingResponse:
    """Structured embedding response"""
    embedding: List[float]
    model: str
    tokens: int


class LLMClient:
    """
    Async OpenAI client wrapper with retry logic and token tracking
    """
    
    # Model configurations
    MODELS = {
        "gpt-4o": {"max_tokens": 128000, "cost_per_1k_input": 0.005, "cost_per_1k_output": 0.015},
        "gpt-4o-mini": {"max_tokens": 128000, "cost_per_1k_input": 0.00015, "cost_per_1k_output": 0.0006},
        "gpt-4-turbo": {"max_tokens": 128000, "cost_per_1k_input": 0.01, "cost_per_1k_output": 0.03},
        "gpt-3.5-turbo": {"max_tokens": 16385, "cost_per_1k_input": 0.0005, "cost_per_1k_output": 0.0015},
    }
    
    EMBEDDING_MODEL = "text-embedding-3-small"
    EMBEDDING_DIMENSIONS = 1536
    
    def __init__(self, api_key: str, default_model: str = "gpt-4o-mini"):
        self.client = AsyncOpenAI(api_key=api_key)
        self.default_model = default_model
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def complete(
        self,
        messages: List[Dict[str, str]],
        model: Optional[str] = None,
        temperature: float = 0.7,
        max_tokens: int = 4096,
        response_format: Optional[Dict] = None,
    ) -> LLMResponse:
        """
        Generate a completion from the LLM
        
        Args:
            messages: List of message dicts with 'role' and 'content'
            model: Model to use (defaults to instance default)
            temperature: Sampling temperature (0-2)
            max_tokens: Maximum tokens in response
            response_format: Optional format spec (e.g., {"type": "json_object"})
        
        Returns:
            LLMResponse with content and usage stats
        """
        model = model or self.default_model
        start_time = time.time()
        
        kwargs = {
            "model": model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
        
        if response_format:
            kwargs["response_format"] = response_format
        
        response = await self.client.chat.completions.create(**kwargs)
        
        latency_ms = int((time.time() - start_time) * 1000)
        
        return LLMResponse(
            content=response.choices[0].message.content,
            model=model,
            prompt_tokens=response.usage.prompt_tokens,
            completion_tokens=response.usage.completion_tokens,
            total_tokens=response.usage.total_tokens,
            latency_ms=latency_ms,
        )
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def embed(self, text: str) -> EmbeddingResponse:
        """
        Generate embedding for text
        
        Args:
            text: Text to embed
        
        Returns:
            EmbeddingResponse with embedding vector
        """
        response = await self.client.embeddings.create(
            model=self.EMBEDDING_MODEL,
            input=text,
            dimensions=self.EMBEDDING_DIMENSIONS,
        )
        
        return EmbeddingResponse(
            embedding=response.data[0].embedding,
            model=self.EMBEDDING_MODEL,
            tokens=response.usage.total_tokens,
        )
    
    @retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=1, min=1, max=10))
    async def embed_batch(self, texts: List[str]) -> List[EmbeddingResponse]:
        """
        Generate embeddings for multiple texts in one API call
        
        Args:
            texts: List of texts to embed
        
        Returns:
            List of EmbeddingResponse objects
        """
        response = await self.client.embeddings.create(
            model=self.EMBEDDING_MODEL,
            input=texts,
            dimensions=self.EMBEDDING_DIMENSIONS,
        )
        
        return [
            EmbeddingResponse(
                embedding=data.embedding,
                model=self.EMBEDDING_MODEL,
                tokens=response.usage.total_tokens // len(texts),  # Approximate per-text
            )
            for data in response.data
        ]
    
    def estimate_cost_cents(self, model: str, prompt_tokens: int, completion_tokens: int) -> int:
        """Calculate estimated cost in cents"""
        if model not in self.MODELS:
            return 0
        
        config = self.MODELS[model]
        input_cost = (prompt_tokens / 1000) * config["cost_per_1k_input"]
        output_cost = (completion_tokens / 1000) * config["cost_per_1k_output"]
        
        return int((input_cost + output_cost) * 100)  # Convert to cents


# =============================================================================
# SYSTEM PROMPTS
# =============================================================================

PROCESSOR_SYSTEM_PROMPT = """You are an expert HR analyst and ATS optimization specialist. Your task is to deconstruct job experience descriptions and identify key components.

For each experience provided, extract and return a JSON object with:

{
    "core_competencies": ["list of high-level skills demonstrated"],
    "technical_stack": ["specific technologies, tools, frameworks"],
    "leadership_markers": ["team size, scope, stakeholder interactions"],
    "quantifiable_results": ["metrics, percentages, dollar amounts"],
    "action_verbs": ["strong verbs indicating agency"],
    "industry_keywords": ["domain-specific terms"],
    "soft_skills": ["communication, collaboration, etc."]
}

Rules:
1. If information is implied but not explicit, mark it as "inferred: [value]"
2. Be specific - "Java Spring Boot" not just "Java"
3. Extract ALL quantifiable results, even partial ones
4. Identify leadership even in IC roles (mentoring, leading initiatives)

Return ONLY valid JSON, no additional text."""

OPTIMIZER_SYSTEM_PROMPT = """You are an expert resume writer specializing in ATS optimization. Transform experience descriptions into powerful bullet points.

FORMULA: [Strong Action Verb] + [Context/Task] + [Quantifiable Result]

VERB UPGRADES:
- "Led" → Orchestrated, Spearheaded, Directed, Championed
- "Built" → Architected, Engineered, Developed, Constructed  
- "Improved" → Optimized, Streamlined, Enhanced, Accelerated
- "Managed" → Administered, Coordinated, Oversaw, Supervised
- "Worked on" → Delivered, Executed, Implemented, Drove
- "Helped" → Enabled, Facilitated, Supported, Empowered

QUANTIFICATION RULES:
- If metric exists: use it exactly
- If metric is implied: use placeholder [X]%, $[Y]K, [N] users
- If impact is clear but unquantified: infer reasonable range

CONSTRAINTS:
- Maximum 150 characters per bullet
- Start with past tense action verb
- No first person pronouns
- Include 1-2 keywords from target JD when provided

Return JSON array:
[
    {
        "text": "optimized bullet text",
        "action_verb": "primary verb used",
        "has_placeholder": true/false,
        "placeholders": ["X", "Y"],
        "keywords_used": ["keyword1", "keyword2"],
        "category": "technical|leadership|impact|collaboration"
    }
]

Return ONLY valid JSON."""

TAILOR_SYSTEM_PROMPT = """You are a career strategist creating tailored professional summaries and selecting relevant experience.

Given:
1. Target job requirements
2. Candidate's experience and projects
3. Gap analysis results

Your tasks:

PROFESSIONAL SUMMARY (3-4 sentences):
- Open with years of experience and primary domain
- Highlight 2-3 achievements matching JD requirements
- Emphasize relevant technical expertise
- Conclude with career objective aligned to role
- Naturally incorporate JD keywords (no keyword stuffing)

EXPERIENCE SELECTION:
- Rank experiences by relevance to JD
- For each experience, select most relevant bullets
- Suggest rewording to better match JD keywords

Return JSON:
{
    "professional_summary": "tailored summary text",
    "experience_ranking": [
        {
            "experience_id": "uuid",
            "relevance_score": 0-100,
            "selected_bullet_ids": ["uuid1", "uuid2"],
            "keyword_alignment": ["matched keywords"]
        }
    ],
    "project_ranking": [...],
    "skills_to_highlight": ["skill1", "skill2"],
    "gaps_to_address": ["missing skill/experience"],
    "overall_match_score": 0-100
}

Return ONLY valid JSON."""

JD_ANALYZER_SYSTEM_PROMPT = """You are a job description analyst. Extract structured requirements from job postings.

Analyze the job description and return:

{
    "required_skills": ["must-have technical skills"],
    "preferred_skills": ["nice-to-have skills"],
    "years_experience": {
        "minimum": 3,
        "preferred": 5
    },
    "education_requirements": {
        "degree": "Bachelor's",
        "field": "Computer Science or related",
        "required": true
    },
    "key_responsibilities": ["main job duties"],
    "keywords": {
        "technical": ["tech terms for ATS"],
        "soft_skills": ["soft skill requirements"],
        "domain": ["industry terms"]
    },
    "company_values": ["extracted company culture points"],
    "role_level": "junior|mid|senior|lead|principal|staff",
    "remote_policy": "remote|hybrid|onsite|not_specified"
}

Rules:
1. Distinguish required vs preferred clearly
2. Extract specific versions when mentioned (Python 3.x, React 18)
3. Note certifications if mentioned
4. Identify implicit requirements from responsibilities

Return ONLY valid JSON."""

COVER_LETTER_SYSTEM_PROMPT = """You are a cover letter expert creating personalized, compelling letters.

Given:
1. Job description and company info
2. Candidate's relevant experience
3. Tailored resume content

Write a cover letter that:

STRUCTURE:
- Opening: Hook + specific interest in role/company (2-3 sentences)
- Body 1: Most relevant achievement aligned to key requirement
- Body 2: Second achievement or unique value proposition  
- Closing: Enthusiasm + call to action (2 sentences)

RULES:
- 250-350 words total
- Specific, not generic
- Show knowledge of company
- Connect experience to job needs
- Professional but personable tone
- No clichés ("I am writing to apply for...")

Return JSON:
{
    "cover_letter": "full text",
    "key_points_addressed": ["requirement1", "requirement2"],
    "company_research_used": ["point1", "point2"],
    "word_count": 300
}

Return ONLY valid JSON."""
