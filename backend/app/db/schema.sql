-- =============================================================================
-- DYNAMIC RESUME ENGINE - DATABASE SCHEMA
-- PostgreSQL with pgvector extension for semantic search
-- =============================================================================

-- Enable required extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pgvector";

-- =============================================================================
-- 1. PERMANENT STORE: User Profile & Static Information
-- =============================================================================

-- Users table (core identity)
CREATE TABLE users (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    email VARCHAR(255) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Personal information (permanent, rarely changes)
CREATE TABLE profiles (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID UNIQUE NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Core identity
    first_name VARCHAR(100) NOT NULL,
    last_name VARCHAR(100) NOT NULL,
    headline VARCHAR(255),                    -- e.g., "Senior Software Engineer"
    
    -- Contact info
    email VARCHAR(255) NOT NULL,
    phone VARCHAR(20),
    location_city VARCHAR(100),
    location_state VARCHAR(100),
    location_country VARCHAR(100),
    
    -- Links
    linkedin_url VARCHAR(500),
    github_url VARCHAR(500),
    portfolio_url VARCHAR(500),
    personal_website VARCHAR(500),
    
    -- Additional fields
    summary_base TEXT,                        -- Default professional summary
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Education (permanent store)
CREATE TABLE education (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    institution VARCHAR(255) NOT NULL,
    degree VARCHAR(100) NOT NULL,             -- e.g., "Master of Science"
    field_of_study VARCHAR(255) NOT NULL,     -- e.g., "Computer Engineering"
    
    start_date DATE,
    end_date DATE,                            -- NULL if current
    is_current BOOLEAN DEFAULT FALSE,
    
    gpa DECIMAL(3, 2),
    gpa_scale DECIMAL(3, 2) DEFAULT 4.0,
    
    honors TEXT[],                            -- Array of honors/awards
    relevant_coursework TEXT[],               -- Array of course names
    
    location VARCHAR(255),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Skills (permanent store with categories)
CREATE TABLE skills (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    name VARCHAR(100) NOT NULL,
    category VARCHAR(50) NOT NULL,            -- 'technical', 'soft', 'language', 'tool'
    proficiency_level VARCHAR(20),            -- 'beginner', 'intermediate', 'advanced', 'expert'
    years_experience DECIMAL(3, 1),
    
    -- For sorting/priority
    display_order INTEGER DEFAULT 0,
    is_primary BOOLEAN DEFAULT FALSE,         -- Highlight in resume header
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(user_id, name)
);

-- Certifications (permanent store)
CREATE TABLE certifications (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    name VARCHAR(255) NOT NULL,
    issuing_organization VARCHAR(255) NOT NULL,
    credential_id VARCHAR(100),
    credential_url VARCHAR(500),
    
    issue_date DATE,
    expiration_date DATE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================================
-- 2. VECTOR/CONTEXT STORE: Experience & Projects with Embeddings
-- =============================================================================

-- Work experience (with vector embeddings for semantic search)
CREATE TABLE experiences (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Company info
    company_name VARCHAR(255) NOT NULL,
    company_url VARCHAR(500),
    location VARCHAR(255),
    employment_type VARCHAR(50),              -- 'full-time', 'part-time', 'contract', 'internship'
    
    -- Role info
    job_title VARCHAR(255) NOT NULL,
    start_date DATE NOT NULL,
    end_date DATE,                            -- NULL if current
    is_current BOOLEAN DEFAULT FALSE,
    
    -- Raw description (user input)
    raw_description TEXT,
    
    -- LLM-processed metadata (stored as JSONB for flexibility)
    processed_metadata JSONB DEFAULT '{}'::jsonb,
    -- Example structure:
    -- {
    --   "core_competencies": ["Team Leadership", "System Design"],
    --   "technical_stack": ["Python", "PostgreSQL", "Docker"],
    --   "leadership_markers": ["Led team of 5", "Mentored interns"],
    --   "quantifiable_results": ["40% performance improvement"],
    --   "industry_keywords": ["fintech", "payments", "compliance"]
    -- }
    
    -- Vector embedding for semantic search (OpenAI ada-002 = 1536 dims)
    embedding vector(1536),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Experience bullet points (the reusable library)
CREATE TABLE experience_bullets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    experience_id UUID NOT NULL REFERENCES experiences(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Original vs optimized content
    original_text TEXT NOT NULL,              -- User's raw input
    optimized_text TEXT,                      -- LLM-enhanced version
    
    -- Metadata
    action_verb VARCHAR(50),                  -- Primary action verb used
    has_placeholder BOOLEAN DEFAULT FALSE,    -- Contains [X]%, $[Y] etc.
    placeholder_fields TEXT[],                -- List of placeholders to fill
    
    -- Categorization for smart selection
    category VARCHAR(50),                     -- 'technical', 'leadership', 'impact', 'collaboration'
    keywords TEXT[],                          -- Extracted keywords for matching
    
    -- Vector for semantic matching
    embedding vector(1536),
    
    -- Ordering
    display_order INTEGER DEFAULT 0,
    is_primary BOOLEAN DEFAULT TRUE,          -- Always include vs optional
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Projects (with embeddings)
CREATE TABLE projects (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Basic info
    name VARCHAR(255) NOT NULL,
    tagline VARCHAR(255),                     -- One-line description
    
    -- Links
    github_url VARCHAR(500),
    demo_url VARCHAR(500),
    documentation_url VARCHAR(500),
    
    -- Dates
    start_date DATE,
    end_date DATE,
    is_ongoing BOOLEAN DEFAULT FALSE,
    
    -- Content
    raw_description TEXT,
    
    -- Technical details
    tech_stack TEXT[],                        -- Array of technologies
    project_type VARCHAR(50),                 -- 'personal', 'academic', 'open-source', 'freelance'
    
    -- LLM-processed metadata
    processed_metadata JSONB DEFAULT '{}'::jsonb,
    
    -- Vector embedding
    embedding vector(1536),
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Project bullet points
CREATE TABLE project_bullets (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    project_id UUID NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    original_text TEXT NOT NULL,
    optimized_text TEXT,
    
    action_verb VARCHAR(50),
    has_placeholder BOOLEAN DEFAULT FALSE,
    placeholder_fields TEXT[],
    
    category VARCHAR(50),
    keywords TEXT[],
    
    embedding vector(1536),
    
    display_order INTEGER DEFAULT 0,
    is_primary BOOLEAN DEFAULT TRUE,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================================
-- 3. RELATIONAL STORE: Job Applications & Generated Outputs
-- =============================================================================

-- Job descriptions (target positions)
CREATE TABLE job_descriptions (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Job posting info
    company_name VARCHAR(255) NOT NULL,
    job_title VARCHAR(255) NOT NULL,
    job_url VARCHAR(500),
    
    -- Raw content
    raw_description TEXT NOT NULL,
    
    -- LLM-extracted requirements
    extracted_requirements JSONB DEFAULT '{}'::jsonb,
    -- Example structure:
    -- {
    --   "required_skills": ["Python", "AWS", "SQL"],
    --   "preferred_skills": ["Kubernetes", "Terraform"],
    --   "years_experience": 5,
    --   "education_requirements": "BS in Computer Science",
    --   "key_responsibilities": [...],
    --   "company_values": [...],
    --   "industry_keywords": ["fintech", "payments"]
    -- }
    
    -- Vector embedding for matching
    embedding vector(1536),
    
    -- Application tracking
    status VARCHAR(50) DEFAULT 'draft',       -- 'draft', 'applied', 'interviewing', 'offer', 'rejected'
    applied_date DATE,
    deadline DATE,
    salary_range VARCHAR(100),
    location VARCHAR(255),
    remote_type VARCHAR(50),                  -- 'remote', 'hybrid', 'onsite'
    
    -- Notes
    notes TEXT,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Generated resumes (tailored outputs)
CREATE TABLE generated_resumes (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_description_id UUID NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,
    
    -- Version tracking
    version INTEGER DEFAULT 1,
    is_latest BOOLEAN DEFAULT TRUE,
    
    -- Tailored content (complete resume as JSON)
    resume_json JSONB NOT NULL,
    -- Example structure:
    -- {
    --   "professional_summary": "...",
    --   "selected_experiences": [
    --     {
    --       "experience_id": "uuid",
    --       "selected_bullets": ["uuid1", "uuid2"],
    --       "tailored_bullets": [
    --         {"original_id": "uuid1", "tailored_text": "..."}
    --       ]
    --     }
    --   ],
    --   "selected_projects": [...],
    --   "skills_highlighted": [...],
    --   "template_used": "professional"
    -- }
    
    -- Gap analysis results
    gap_analysis JSONB DEFAULT '{}'::jsonb,
    -- Example:
    -- {
    --   "coverage_score": 85,
    --   "matched_skills": ["Python", "AWS"],
    --   "missing_skills": ["Terraform"],
    --   "experience_relevance_scores": {...}
    -- }
    
    -- Generated files
    latex_source TEXT,
    pdf_file_path VARCHAR(500),
    
    -- Template info
    template_name VARCHAR(100) DEFAULT 'professional',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(job_description_id, version)
);

-- Generated cover letters
CREATE TABLE generated_cover_letters (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    job_description_id UUID NOT NULL REFERENCES job_descriptions(id) ON DELETE CASCADE,
    generated_resume_id UUID REFERENCES generated_resumes(id) ON DELETE SET NULL,
    
    -- Version tracking
    version INTEGER DEFAULT 1,
    is_latest BOOLEAN DEFAULT TRUE,
    
    -- Content
    cover_letter_text TEXT NOT NULL,
    
    -- Personalization metadata
    personalization_metadata JSONB DEFAULT '{}'::jsonb,
    -- {
    --   "company_research_points": [...],
    --   "role_alignment_points": [...],
    --   "unique_value_props": [...]
    -- }
    
    -- Generated files
    latex_source TEXT,
    pdf_file_path VARCHAR(500),
    
    template_name VARCHAR(100) DEFAULT 'professional',
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    
    UNIQUE(job_description_id, version)
);

-- =============================================================================
-- 4. ANALYTICS & TRACKING
-- =============================================================================

-- LLM interaction logs (for debugging and cost tracking)
CREATE TABLE llm_logs (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    
    -- Request info
    operation_type VARCHAR(50) NOT NULL,      -- 'process', 'optimize', 'tailor', 'generate'
    model_used VARCHAR(50) NOT NULL,          -- 'gpt-4', 'gpt-3.5-turbo'
    
    -- Token usage
    prompt_tokens INTEGER,
    completion_tokens INTEGER,
    total_tokens INTEGER,
    
    -- Cost (in cents)
    estimated_cost_cents INTEGER,
    
    -- Timing
    latency_ms INTEGER,
    
    -- Reference
    related_entity_type VARCHAR(50),          -- 'experience', 'project', 'job', 'resume'
    related_entity_id UUID,
    
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- =============================================================================
-- 5. INDEXES FOR PERFORMANCE
-- =============================================================================

-- Vector similarity search indexes (using IVFFlat for large datasets)
CREATE INDEX idx_experiences_embedding ON experiences 
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX idx_experience_bullets_embedding ON experience_bullets 
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX idx_projects_embedding ON projects 
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX idx_project_bullets_embedding ON project_bullets 
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

CREATE INDEX idx_job_descriptions_embedding ON job_descriptions 
    USING ivfflat (embedding vector_cosine_ops) WITH (lists = 100);

-- Standard B-tree indexes
CREATE INDEX idx_experiences_user_id ON experiences(user_id);
CREATE INDEX idx_experience_bullets_experience_id ON experience_bullets(experience_id);
CREATE INDEX idx_projects_user_id ON projects(user_id);
CREATE INDEX idx_project_bullets_project_id ON project_bullets(project_id);
CREATE INDEX idx_job_descriptions_user_id ON job_descriptions(user_id);
CREATE INDEX idx_job_descriptions_status ON job_descriptions(status);
CREATE INDEX idx_generated_resumes_job_id ON generated_resumes(job_description_id);
CREATE INDEX idx_llm_logs_user_id ON llm_logs(user_id);
CREATE INDEX idx_llm_logs_created_at ON llm_logs(created_at);

-- =============================================================================
-- 6. HELPER FUNCTIONS
-- =============================================================================

-- Function to find similar experiences based on JD embedding
CREATE OR REPLACE FUNCTION find_similar_experiences(
    target_embedding vector(1536),
    target_user_id UUID,
    limit_count INTEGER DEFAULT 5
)
RETURNS TABLE (
    experience_id UUID,
    company_name VARCHAR(255),
    job_title VARCHAR(255),
    similarity_score FLOAT
) AS $$
BEGIN
    RETURN QUERY
    SELECT 
        e.id as experience_id,
        e.company_name,
        e.job_title,
        1 - (e.embedding <=> target_embedding) as similarity_score
    FROM experiences e
    WHERE e.user_id = target_user_id
      AND e.embedding IS NOT NULL
    ORDER BY e.embedding <=> target_embedding
    LIMIT limit_count;
END;
$$ LANGUAGE plpgsql;

-- Function to find relevant bullets for a JD
CREATE OR REPLACE FUNCTION find_relevant_bullets(
    target_embedding vector(1536),
    target_user_id UUID,
    limit_count INTEGER DEFAULT 20
)
RETURNS TABLE (
    bullet_id UUID,
    source_type VARCHAR(20),
    source_id UUID,
    optimized_text TEXT,
    similarity_score FLOAT
) AS $$
BEGIN
    RETURN QUERY
    (
        SELECT 
            eb.id as bullet_id,
            'experience'::VARCHAR(20) as source_type,
            eb.experience_id as source_id,
            eb.optimized_text,
            1 - (eb.embedding <=> target_embedding) as similarity_score
        FROM experience_bullets eb
        WHERE eb.user_id = target_user_id
          AND eb.embedding IS NOT NULL
    )
    UNION ALL
    (
        SELECT 
            pb.id as bullet_id,
            'project'::VARCHAR(20) as source_type,
            pb.project_id as source_id,
            pb.optimized_text,
            1 - (pb.embedding <=> target_embedding) as similarity_score
        FROM project_bullets pb
        WHERE pb.user_id = target_user_id
          AND pb.embedding IS NOT NULL
    )
    ORDER BY similarity_score DESC
    LIMIT limit_count;
END;
$$ LANGUAGE plpgsql;

-- Trigger to update timestamps
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply timestamp trigger to relevant tables
CREATE TRIGGER update_users_updated_at BEFORE UPDATE ON users
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_profiles_updated_at BEFORE UPDATE ON profiles
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_education_updated_at BEFORE UPDATE ON education
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_experiences_updated_at BEFORE UPDATE ON experiences
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_experience_bullets_updated_at BEFORE UPDATE ON experience_bullets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_projects_updated_at BEFORE UPDATE ON projects
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_project_bullets_updated_at BEFORE UPDATE ON project_bullets
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_job_descriptions_updated_at BEFORE UPDATE ON job_descriptions
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_generated_resumes_updated_at BEFORE UPDATE ON generated_resumes
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER update_generated_cover_letters_updated_at BEFORE UPDATE ON generated_cover_letters
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
