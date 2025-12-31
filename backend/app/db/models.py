"""
SQLAlchemy ORM Models for Dynamic Resume Engine
"""
from datetime import datetime
from typing import Optional, List
from uuid import uuid4

from sqlalchemy import (
    Column, String, Text, Boolean, Integer, Date, DateTime, 
    ForeignKey, ARRAY, Numeric, UniqueConstraint, Index
)
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from pgvector.sqlalchemy import Vector

# Import Base from database module to ensure all models use the same Base
from app.db.database import Base


# =============================================================================
# 1. USER & PROFILE MODELS
# =============================================================================

class User(Base):
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    profile = relationship("Profile", back_populates="user", uselist=False, cascade="all, delete-orphan")
    education = relationship("Education", back_populates="user", cascade="all, delete-orphan")
    skills = relationship("Skill", back_populates="user", cascade="all, delete-orphan")
    certifications = relationship("Certification", back_populates="user", cascade="all, delete-orphan")
    experiences = relationship("Experience", back_populates="user", cascade="all, delete-orphan")
    projects = relationship("Project", back_populates="user", cascade="all, delete-orphan")
    job_descriptions = relationship("JobDescription", back_populates="user", cascade="all, delete-orphan")
    achievements = relationship("Achievement", back_populates="user", cascade="all, delete-orphan")


class Profile(Base):
    __tablename__ = "profiles"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), unique=True, nullable=False)
    
    # Core identity
    first_name = Column(String(100), nullable=False)
    last_name = Column(String(100), nullable=False)
    headline = Column(String(255))
    
    # Contact info
    email = Column(String(255), nullable=False)
    phone = Column(String(20))
    location_city = Column(String(100))
    location_state = Column(String(100))
    location_country = Column(String(100))
    
    # Links
    linkedin_url = Column(String(500))
    github_url = Column(String(500))
    portfolio_url = Column(String(500))
    personal_website = Column(String(500))
    
    # Summary
    summary_base = Column(Text)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="profile")


class Education(Base):
    __tablename__ = "education"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    institution = Column(String(255), nullable=False)
    degree = Column(String(100), nullable=False)
    field_of_study = Column(String(255), nullable=False)
    
    start_date = Column(Date)
    end_date = Column(Date)
    is_current = Column(Boolean, default=False)
    
    gpa = Column(Numeric(3, 2))
    gpa_scale = Column(Numeric(3, 2), default=4.0)
    
    honors = Column(ARRAY(Text))
    relevant_coursework = Column(ARRAY(Text))
    
    location = Column(String(255))
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="education")


class Skill(Base):
    __tablename__ = "skills"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    name = Column(String(100), nullable=False)
    category = Column(String(50), nullable=False)  # 'technical', 'soft', 'language', 'tool'
    proficiency_level = Column(String(20))
    years_experience = Column(Numeric(3, 1))
    
    display_order = Column(Integer, default=0)
    is_primary = Column(Boolean, default=False)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="skills")
    
    __table_args__ = (
        UniqueConstraint('user_id', 'name', name='uq_user_skill'),
    )


class Certification(Base):
    __tablename__ = "certifications"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    name = Column(String(255), nullable=False)
    issuing_organization = Column(String(255), nullable=False)
    credential_id = Column(String(100))
    credential_url = Column(String(500))
    
    issue_date = Column(Date)
    expiration_date = Column(Date)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="certifications")


class Achievement(Base):
    """
    Simple achievements/highlights section.
    """
    __tablename__ = "achievements"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)

    title = Column(String(255), nullable=False)
    description = Column(Text)
    achieved_date = Column(Date)
    category = Column(String(100))
    url = Column(String(500))

    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="achievements")


# =============================================================================
# 2. EXPERIENCE & PROJECT MODELS (WITH VECTORS)
# =============================================================================

class Experience(Base):
    __tablename__ = "experiences"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Company info
    company_name = Column(String(255), nullable=False)
    company_url = Column(String(500))
    location = Column(String(255))
    employment_type = Column(String(50))
    
    # Role info
    job_title = Column(String(255), nullable=False)
    start_date = Column(Date, nullable=False)
    end_date = Column(Date)
    is_current = Column(Boolean, default=False)
    
    # Content
    raw_description = Column(Text)
    processed_metadata = Column(JSONB, default={})
    
    # Vector embedding (1536 dims for OpenAI ada-002)
    embedding = Column(Vector(1536))
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="experiences")
    bullets = relationship("ExperienceBullet", back_populates="experience", cascade="all, delete-orphan")


class ExperienceBullet(Base):
    __tablename__ = "experience_bullets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    experience_id = Column(UUID(as_uuid=True), ForeignKey("experiences.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Content
    original_text = Column(Text, nullable=False)
    optimized_text = Column(Text)
    
    # Metadata
    action_verb = Column(String(50))
    has_placeholder = Column(Boolean, default=False)
    placeholder_fields = Column(ARRAY(Text))
    
    # Categorization
    category = Column(String(50))
    keywords = Column(ARRAY(Text))
    
    # Vector
    embedding = Column(Vector(1536))
    
    # Ordering
    display_order = Column(Integer, default=0)
    is_primary = Column(Boolean, default=True)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    experience = relationship("Experience", back_populates="bullets")


class Project(Base):
    __tablename__ = "projects"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Basic info
    name = Column(String(255), nullable=False)
    tagline = Column(String(255))
    
    # Links
    github_url = Column(String(500))
    demo_url = Column(String(500))
    documentation_url = Column(String(500))
    
    # Dates
    start_date = Column(Date)
    end_date = Column(Date)
    is_ongoing = Column(Boolean, default=False)
    
    # Content
    raw_description = Column(Text)
    tech_stack = Column(ARRAY(Text))
    project_type = Column(String(50))
    
    # Metadata & Vector
    processed_metadata = Column(JSONB, default={})
    embedding = Column(Vector(1536))
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="projects")
    bullets = relationship("ProjectBullet", back_populates="project", cascade="all, delete-orphan")


class ProjectBullet(Base):
    __tablename__ = "project_bullets"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    project_id = Column(UUID(as_uuid=True), ForeignKey("projects.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    original_text = Column(Text, nullable=False)
    optimized_text = Column(Text)
    
    action_verb = Column(String(50))
    has_placeholder = Column(Boolean, default=False)
    placeholder_fields = Column(ARRAY(Text))
    
    category = Column(String(50))
    keywords = Column(ARRAY(Text))
    
    embedding = Column(Vector(1536))
    
    display_order = Column(Integer, default=0)
    is_primary = Column(Boolean, default=True)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    project = relationship("Project", back_populates="bullets")


# =============================================================================
# 3. JOB & GENERATION MODELS
# =============================================================================

class JobDescription(Base):
    __tablename__ = "job_descriptions"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Job info
    company_name = Column(String(255), nullable=False)
    job_title = Column(String(255), nullable=False)
    job_url = Column(String(500))
    
    # Content
    raw_description = Column(Text, nullable=False)
    extracted_requirements = Column(JSONB, default={})
    
    # Vector
    embedding = Column(Vector(1536))
    
    # Tracking
    status = Column(String(50), default='draft', index=True)
    applied_date = Column(Date)
    deadline = Column(Date)
    salary_range = Column(String(100))
    location = Column(String(255))
    remote_type = Column(String(50))
    
    notes = Column(Text)
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("User", back_populates="job_descriptions")
    generated_resumes = relationship("GeneratedResume", back_populates="job_description", cascade="all, delete-orphan")
    generated_cover_letters = relationship("GeneratedCoverLetter", back_populates="job_description", cascade="all, delete-orphan")


class GeneratedResume(Base):
    __tablename__ = "generated_resumes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_description_id = Column(UUID(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="CASCADE"), nullable=False, index=True)
    
    # Version control
    version = Column(Integer, default=1)
    is_latest = Column(Boolean, default=True)
    
    # Content
    resume_json = Column(JSONB, nullable=False)
    gap_analysis = Column(JSONB, default={})
    
    # Generated files
    latex_source = Column(Text)
    pdf_file_path = Column(String(500))
    
    template_name = Column(String(100), default='professional')
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    job_description = relationship("JobDescription", back_populates="generated_resumes")
    
    __table_args__ = (
        UniqueConstraint('job_description_id', 'version', name='uq_job_resume_version'),
    )


class GeneratedCoverLetter(Base):
    __tablename__ = "generated_cover_letters"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    job_description_id = Column(UUID(as_uuid=True), ForeignKey("job_descriptions.id", ondelete="CASCADE"), nullable=False, index=True)
    generated_resume_id = Column(UUID(as_uuid=True), ForeignKey("generated_resumes.id", ondelete="SET NULL"))
    
    version = Column(Integer, default=1)
    is_latest = Column(Boolean, default=True)
    
    cover_letter_text = Column(Text, nullable=False)
    personalization_metadata = Column(JSONB, default={})
    
    latex_source = Column(Text)
    pdf_file_path = Column(String(500))
    
    template_name = Column(String(100), default='professional')
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at = Column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    job_description = relationship("JobDescription", back_populates="generated_cover_letters")
    
    __table_args__ = (
        UniqueConstraint('job_description_id', 'version', name='uq_job_cover_letter_version'),
    )


# =============================================================================
# 4. LOGGING MODEL
# =============================================================================

class LLMLog(Base):
    __tablename__ = "llm_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    
    operation_type = Column(String(50), nullable=False)
    model_used = Column(String(50), nullable=False)
    
    prompt_tokens = Column(Integer)
    completion_tokens = Column(Integer)
    total_tokens = Column(Integer)
    
    estimated_cost_cents = Column(Integer)
    latency_ms = Column(Integer)
    
    related_entity_type = Column(String(50))
    related_entity_id = Column(UUID(as_uuid=True))
    
    created_at = Column(DateTime(timezone=True), default=datetime.utcnow, index=True)
