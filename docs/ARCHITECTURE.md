# Dynamic Resume Engine - Architecture Document

## System Overview

A production-grade ATS-optimized resume tailoring system that leverages LLMs to dynamically generate hyper-targeted resumes and cover letters based on job descriptions.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                              CLIENT (React + TypeScript)                      │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────┐  ┌──────────────────┐   │
│  │ Profile Mgmt│  │ JD Input     │  │ LaTeX Editor│  │ PDF Preview/DL   │   │
│  └─────────────┘  └──────────────┘  └─────────────┘  └──────────────────┘   │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           FASTAPI BACKEND                                    │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │                         API Routes                                      │ │
│  │  /profile  │  /experience  │  /jobs  │  /generate  │  /export          │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                      │                                       │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │                      SERVICE LAYER                                      │ │
│  │  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌──────────────┐  │ │
│  │  │ Processor   │  │ Optimizer   │  │ Tailor      │  │ Generator    │  │ │
│  │  │ (Deconstruct)│ │ (Rewrite)   │  │ (Gap Anal.) │  │ (LaTeX/PDF)  │  │ │
│  │  └─────────────┘  └─────────────┘  └─────────────┘  └──────────────┘  │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
│                                      │                                       │
│  ┌────────────────────────────────────────────────────────────────────────┐ │
│  │                      LLM INTEGRATION (OpenAI GPT-4)                     │ │
│  └────────────────────────────────────────────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
                                      │
                                      ▼
┌─────────────────────────────────────────────────────────────────────────────┐
│                           DATA LAYER                                         │
│  ┌────────────────┐  ┌────────────────┐  ┌────────────────────────────────┐ │
│  │ PostgreSQL     │  │ pgvector       │  │ Redis (Optional)               │ │
│  │ (Relational)   │  │ (Embeddings)   │  │ (Caching/Queue)                │ │
│  │                │  │                │  │                                │ │
│  │ • Users        │  │ • Experience   │  │ • LLM Response Cache           │ │
│  │ • Education    │  │   embeddings   │  │ • Session Data                 │ │
│  │ • Job Apps     │  │ • Project      │  │                                │ │
│  │ • Generated    │  │   embeddings   │  │                                │ │
│  │   Outputs      │  │ • JD vectors   │  │                                │ │
│  └────────────────┘  └────────────────┘  └────────────────────────────────┘ │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. The Processor (Experience Deconstructor)

**Purpose**: Parse raw experience descriptions and extract structured information.

**Input**: Raw job description text
```
"Led a team of 5 engineers to build a microservices architecture using 
Spring Boot and Kubernetes. Reduced deployment time by 60% through CI/CD 
pipeline optimization."
```

**Output**: Structured competency object
```json
{
  "core_competencies": ["Team Leadership", "Microservices Architecture", "DevOps"],
  "technical_stack": ["Spring Boot", "Kubernetes", "CI/CD"],
  "leadership_markers": ["Led team of 5", "Cross-functional collaboration"],
  "quantifiable_results": ["60% deployment time reduction"],
  "action_verbs": ["Led", "Built", "Reduced", "Optimized"]
}
```

### 2. The Optimizer (Bullet Point Rewriter)

**Purpose**: Transform raw descriptions into ATS-optimized bullet points.

**Formula**: `[Strong Action Verb] + [Context/Task] + [Quantifiable Result]`

**Constraints**:
- Use power verbs: Orchestrated, Spearheaded, Architected, Streamlined
- If no metric exists, use `[X]%` or `$[Y]` placeholders
- Max 2 lines (~150 characters) per bullet
- Include relevant keywords from target JD

**Example Transformation**:
```
Input:  "Worked on improving the checkout process"
Output: "Architected checkout flow optimization, reducing cart abandonment by [X]% 
         and increasing conversion rate through A/B tested UX improvements"
```

### 3. The Tailor (Gap Analysis Engine)

**Purpose**: Match stored experience against target job description.

**Process**:
1. Extract JD requirements (skills, experience, keywords)
2. Vector similarity search against experience embeddings
3. Score each experience block for relevance (0-100)
4. Select top-N most relevant experiences
5. Identify "gaps" (JD requirements not covered)
6. Generate personalized professional summary

**Scoring Matrix**:
| Factor | Weight |
|--------|--------|
| Keyword Match | 30% |
| Semantic Similarity | 40% |
| Recency | 15% |
| Impact Level | 15% |

### 4. The Generator (LaTeX/PDF Output)

**Purpose**: Compile tailored content into ATS-friendly LaTeX and PDF.

**Features**:
- Jinja2 templating for LaTeX generation
- pdflatex compilation
- Multiple template styles
- Cover letter generation

---

## API Workflow

### Complete Flow for New Job Application

```
┌──────────────────────────────────────────────────────────────────────────┐
│                    NEW JOB APPLICATION WORKFLOW                           │
└──────────────────────────────────────────────────────────────────────────┘

Step 1: JD Input
    POST /api/v1/jobs/analyze
    ├── Parse JD text
    ├── Extract: Required skills, preferred skills, experience level
    ├── Generate JD embedding
    └── Return: job_id, extracted_requirements

Step 2: Gap Analysis  
    POST /api/v1/generate/analyze/{job_id}
    ├── Fetch user's experience embeddings
    ├── Cosine similarity search (pgvector)
    ├── Rank experiences by relevance score
    ├── Identify coverage gaps
    └── Return: matched_experiences[], gaps[], coverage_score

Step 3: Content Selection
    POST /api/v1/generate/select/{job_id}
    ├── User reviews/adjusts selected bullets
    ├── LLM rewrites bullets for JD keywords
    ├── Generate tailored professional summary
    └── Return: tailored_content_json

Step 4: Resume Generation
    POST /api/v1/generate/resume/{job_id}
    ├── Populate LaTeX template with tailored content
    ├── Compile to PDF
    ├── Store generated output
    └── Return: resume_pdf_url, latex_source

Step 5: Cover Letter (Optional)
    POST /api/v1/generate/cover-letter/{job_id}
    ├── Extract company info, role specifics
    ├── Generate personalized cover letter
    └── Return: cover_letter_pdf_url
```

---

## LLM Prompting Strategy

### System Prompts

**Processor Prompt**:
```
You are an expert HR analyst and ATS optimization specialist. Your task is to 
deconstruct job experience descriptions and identify:

1. CORE COMPETENCIES: High-level skills demonstrated
2. TECHNICAL STACK: Specific technologies, tools, frameworks
3. LEADERSHIP MARKERS: Team size, scope of responsibility, stakeholder interaction
4. QUANTIFIABLE RESULTS: Any metrics, percentages, dollar amounts
5. ACTION VERBS: Strong verbs that indicate agency and impact

Output as JSON. If information is implied but not explicit, note it as "inferred".
```

**Optimizer Prompt**:
```
You are an expert resume writer specializing in ATS optimization. Transform the 
given experience into powerful bullet points following these rules:

FORMULA: [Strong Action Verb] + [Context/Task] + [Quantifiable Result]

VERB GUIDELINES:
- Replace "Led" with: Orchestrated, Spearheaded, Directed
- Replace "Built" with: Architected, Engineered, Developed
- Replace "Improved" with: Optimized, Streamlined, Enhanced
- Replace "Managed" with: Administered, Coordinated, Oversaw

QUANTIFICATION:
- If no metric provided, use placeholder: [X]%, $[Y], [N] users
- Flag placeholders for user review

CONSTRAINTS:
- Maximum 150 characters per bullet
- Start with past tense action verb
- Include relevant keywords from: {jd_keywords}

Output as JSON array of bullet objects with "text" and "has_placeholder" fields.
```

**Tailor Prompt**:
```
You are a career strategist creating a professional summary. Given:
- Target JD requirements: {jd_requirements}
- Candidate's top experiences: {matched_experiences}
- Coverage gaps: {gaps}

Write a 3-4 sentence professional summary that:
1. Opens with years of experience and primary domain
2. Highlights 2-3 key achievements matching JD requirements
3. Emphasizes relevant technical expertise
4. Concludes with career objective aligned to the role

Use natural language, avoid buzzwords. Include JD keywords organically.
```

---

## File Structure

```
resume-engine/
├── backend/
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                 # FastAPI app entry
│   │   ├── config.py               # Environment config
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── deps.py             # Dependencies (DB, auth)
│   │   │   └── routes/
│   │   │       ├── profile.py      # User profile CRUD
│   │   │       ├── experience.py   # Experience management
│   │   │       ├── jobs.py         # Job description handling
│   │   │       ├── generate.py     # Resume generation
│   │   │       └── export.py       # PDF export
│   │   ├── core/
│   │   │   ├── security.py         # Auth utilities
│   │   │   └── llm.py              # OpenAI client wrapper
│   │   ├── db/
│   │   │   ├── database.py         # SQLAlchemy setup
│   │   │   ├── models.py           # ORM models
│   │   │   └── migrations/         # Alembic migrations
│   │   ├── services/
│   │   │   ├── processor.py        # Experience deconstructor
│   │   │   ├── optimizer.py        # Bullet point optimizer
│   │   │   ├── tailor.py           # Gap analysis engine
│   │   │   ├── generator.py        # LaTeX/PDF generator
│   │   │   └── embeddings.py       # Vector operations
│   │   ├── schemas/
│   │   │   ├── profile.py          # Pydantic models
│   │   │   ├── experience.py
│   │   │   ├── job.py
│   │   │   └── resume.py
│   │   └── templates/
│   │       ├── resume_professional.tex
│   │       ├── resume_modern.tex
│   │       └── cover_letter.tex
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── hooks/
│   │   └── services/
│   ├── package.json
│   └── Dockerfile
├── docker-compose.yml
└── docs/
    └── ARCHITECTURE.md
```
