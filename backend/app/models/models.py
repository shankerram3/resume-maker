from sqlalchemy import Column, Integer, String, Text, DateTime, Float, Boolean, ForeignKey, JSON, ARRAY
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
from pgvector.sqlalchemy import Vector
from app.core.database import Base


class BulletPoint(Base):
    __tablename__ = "bullet_points"
    
    id = Column(Integer, primary_key=True, index=True)
    content = Column(Text, nullable=False)
    categories = Column(ARRAY(String), default=list)
    tags = Column(ARRAY(String), default=list)
    
    # Metrics and impact
    metrics = Column(String, nullable=True)
    impact_score = Column(Float, default=0.0)  # 0-10 scale
    
    # Embedding for semantic search
    embedding = Column(Vector(1536))  # OpenAI embedding dimension
    
    # Metadata
    times_used = Column(Integer, default=0)
    last_used = Column(DateTime(timezone=True), nullable=True)
    source_job_description = Column(Text, nullable=True)
    
    # Versioning
    original_content = Column(Text, nullable=True)
    version = Column(Integer, default=1)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    resume_bullets = relationship("ResumeBullet", back_populates="bullet")


class JobDescription(Base):
    __tablename__ = "job_descriptions"
    
    id = Column(Integer, primary_key=True, index=True)
    raw_text = Column(Text, nullable=False)
    
    # Parsed data
    title = Column(String, nullable=True)
    company = Column(String, nullable=True)
    required_skills = Column(ARRAY(String), default=list)
    preferred_skills = Column(ARRAY(String), default=list)
    keywords = Column(ARRAY(String), default=list)
    
    # Embedding
    embedding = Column(Vector(1536))
    
    # Metadata
    source_url = Column(String, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    resumes = relationship("Resume", back_populates="job_description")


class Resume(Base):
    __tablename__ = "resumes"
    
    id = Column(Integer, primary_key=True, index=True)
    job_description_id = Column(Integer, ForeignKey("job_descriptions.id"), nullable=True)
    
    # Personal info
    name = Column(String, nullable=False)
    email = Column(String, nullable=False)
    phone = Column(String, nullable=True)
    location = Column(String, nullable=True)
    linkedin = Column(String, nullable=True)
    github = Column(String, nullable=True)
    website = Column(String, nullable=True)
    
    # Resume content
    summary = Column(Text, nullable=True)
    template = Column(String, default="modern")
    
    # Generation metadata
    ats_score = Column(Float, nullable=True)
    keyword_density = Column(JSON, nullable=True)
    total_bullets = Column(Integer, default=0)
    
    # File info
    pdf_path = Column(String, nullable=True)
    latex_source = Column(Text, nullable=True)
    
    # Status tracking
    is_favorite = Column(Boolean, default=False)
    status = Column(String, default="draft")  # draft, final, sent
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    job_description = relationship("JobDescription", back_populates="resumes")
    bullets = relationship("ResumeBullet", back_populates="resume", cascade="all, delete-orphan")
    applications = relationship("Application", back_populates="resume")


class ResumeBullet(Base):
    """Junction table with additional data for bullets in resumes"""
    __tablename__ = "resume_bullets"
    
    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"), nullable=False)
    bullet_id = Column(Integer, ForeignKey("bullet_points.id"), nullable=False)
    
    # Organization
    section = Column(String, nullable=False)  # e.g., "experience", "projects"
    job_title = Column(String, nullable=True)
    company = Column(String, nullable=True)
    date_range = Column(String, nullable=True)
    order = Column(Integer, default=0)
    
    # Customization
    customized_content = Column(Text, nullable=True)  # If bullet was tailored
    relevance_score = Column(Float, default=0.0)
    
    # Relationships
    resume = relationship("Resume", back_populates="bullets")
    bullet = relationship("BulletPoint", back_populates="resume_bullets")


class Application(Base):
    __tablename__ = "applications"
    
    id = Column(Integer, primary_key=True, index=True)
    resume_id = Column(Integer, ForeignKey("resumes.id"))
    
    # Company info
    company = Column(String, nullable=False)
    position = Column(String, nullable=False)
    location = Column(String, nullable=True)
    application_url = Column(String, nullable=True)
    
    # Status tracking
    status = Column(String, default="applied")  # applied, screening, interview, offer, rejected
    applied_date = Column(DateTime(timezone=True), server_default=func.now())
    last_contact = Column(DateTime(timezone=True), nullable=True)
    
    # Notes
    notes = Column(Text, nullable=True)
    cover_letter = Column(Text, nullable=True)
    
    # Outcome
    received_response = Column(Boolean, default=False)
    response_date = Column(DateTime(timezone=True), nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    resume = relationship("Resume", back_populates="applications")


class UserProfile(Base):
    __tablename__ = "user_profiles"
    
    id = Column(Integer, primary_key=True, index=True)
    
    # Personal info (defaults)
    name = Column(String, nullable=False)
    email = Column(String, nullable=False, unique=True)
    phone = Column(String, nullable=True)
    location = Column(String, nullable=True)
    
    # Links
    linkedin = Column(String, nullable=True)
    github = Column(String, nullable=True)
    website = Column(String, nullable=True)
    
    # Default summary
    default_summary = Column(Text, nullable=True)
    
    # Education
    education = Column(JSON, nullable=True)  # List of education entries
    
    # Skills
    technical_skills = Column(ARRAY(String), default=list)
    soft_skills = Column(ARRAY(String), default=list)
    
    # Work history (structured)
    work_history = Column(JSON, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
