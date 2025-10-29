"""
Enhanced Database Schema for Queel AutoNetworking Taxonomy
Supports comprehensive People, Company, and Job classification
"""
from __future__ import annotations

import asyncio
import uuid
import json
from datetime import datetime
from typing import List, Optional, Dict, Any, Union
from sqlalchemy import (
    create_engine, Column, String, Text, DateTime, JSON, Float, Integer, 
    Boolean, ForeignKey, Index, UniqueConstraint, Enum as SQLEnum
)
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.dialects.postgresql import UUID
import os
import structlog

from .taxonomy import (
    RoleType, FunctionalDomain, ExperienceLevel, WorkPreference, UserIntent, UserStatus,
    CompanyType, CompanySize, FundingStage,
    JobType, SeniorityLevel,
    EnhancedUserProfile, EnhancedCompany, EnhancedJob
)

logger = structlog.get_logger()

Base = declarative_base()


# ============================================================================
# ENHANCED USER MODEL - People Classification
# ============================================================================

class EnhancedUserModel(Base):
    __tablename__ = "enhanced_users"
    
    # Primary identification
    user_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)
    name = Column(String(255), nullable=False, index=True)
    headline = Column(String(500))
    
    # Core Classification - Input features for user vector
    role_types = Column(JSON)  # List[RoleType] - Multiple concurrent roles
    functional_domain = Column(SQLEnum(FunctionalDomain), index=True)
    industry = Column(String(100), index=True)
    
    # Skills & Experience - Key embedding attributes
    skills = Column(JSON)  # List[str]
    experience_level = Column(SQLEnum(ExperienceLevel), index=True)
    experience_years = Column(Integer, default=0, index=True)
    
    # Work Preferences - Matching filters
    work_preference = Column(SQLEnum(WorkPreference), index=True)
    intent = Column(JSON)  # List[UserIntent]
    
    # Enhanced Attributes for semantic search
    keywords = Column(Text)  # Critical for semantic search and retrieval
    goals = Column(JSON)  # List[str]
    location = Column(String(255), index=True)
    timezone = Column(String(50))
    salary_expectations = Column(JSON)  # Dict[str, Any]
    
    # Status & Availability
    status = Column(SQLEnum(UserStatus), default=UserStatus.ACTIVE, index=True)
    is_open_to_work = Column(Boolean, default=False, index=True)
    availability = Column(JSON)  # Dict[str, Any]
    
    # Enhanced Profile Data for rich embeddings
    certifications = Column(JSON)  # List[str]
    education = Column(JSON)  # List[str]
    languages = Column(JSON)  # List[str]
    portfolio_urls = Column(JSON)  # List[str]
    social_links = Column(JSON)  # Dict[str, str]
    video_transcript = Column(Text)  # For personality/communication style
    resume_text = Column(Text)  # For detailed background
    
    # Behavioral embeddings (for learning and adaptation)
    search_history = Column(JSON)  # List[str]
    engagement_patterns = Column(JSON)  # Dict[str, Any]
    
    # Authentication and profile status
    is_active = Column(Boolean, default=True, index=True)
    is_verified = Column(Boolean, default=False)
    profile_completed = Column(Boolean, default=False, index=True)
    last_login = Column(DateTime, index=True)
    preferences = Column(JSON)  # User preferences and settings
    
    # Privacy settings
    profile_visibility = Column(String(20), default="public", index=True)
    allow_ai_suggestions = Column(Boolean, default=True)
    allow_recruiter_contact = Column(Boolean, default=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    interactions = relationship("InteractionModel", back_populates="user")
    applications = relationship("ApplicationModel", back_populates="user")
    connections = relationship("ConnectionModel", foreign_keys="ConnectionModel.user_id", back_populates="user")
    posted_jobs = relationship("EnhancedJobModel", back_populates="recruiter")
    
    __table_args__ = (
        Index('idx_user_role_types', 'role_types'),
        Index('idx_user_skills', 'skills'),
        Index('idx_user_goals', 'goals'),
        Index('idx_user_intent', 'intent'),
        Index('idx_user_active_work', 'is_active', 'is_open_to_work'),
        Index('idx_user_classification', 'functional_domain', 'experience_level', 'industry'),
        Index('idx_user_search_filters', 'work_preference', 'location', 'status'),
    )

    def to_enhanced_profile(self) -> EnhancedUserProfile:
        """Convert database model to enhanced profile"""
        return EnhancedUserProfile(
            user_id=str(self.user_id),
            name=self.name,
            email=self.email,
            headline=self.headline or "",
            role_types=[RoleType(role) for role in (self.role_types or [])],
            functional_domain=self.functional_domain,
            industry=self.industry or "",
            skills=self.skills or [],
            experience_level=self.experience_level or ExperienceLevel.MID,
            experience_years=self.experience_years or 0,
            work_preference=self.work_preference or WorkPreference.HYBRID,
            intent=[UserIntent(i) for i in (self.intent or [])],
            keywords=self.keywords or "",
            goals=self.goals or [],
            location=self.location,
            timezone=self.timezone,
            salary_expectations=self.salary_expectations,
            status=self.status or UserStatus.ACTIVE,
            is_open_to_work=self.is_open_to_work or False,
            availability=self.availability or {},
            certifications=self.certifications or [],
            education=self.education or [],
            languages=self.languages or [],
            portfolio_urls=self.portfolio_urls or [],
            social_links=self.social_links or {},
            video_transcript=self.video_transcript,
            resume_text=self.resume_text,
            search_history=self.search_history or [],
            engagement_patterns=self.engagement_patterns or {},
            created_at=self.created_at,
            updated_at=self.updated_at
        )

    @classmethod
    def from_enhanced_profile(cls, profile: EnhancedUserProfile) -> 'EnhancedUserModel':
        """Create database model from enhanced profile"""
        return cls(
            user_id=uuid.UUID(profile.user_id) if isinstance(profile.user_id, str) else profile.user_id,
            name=profile.name,
            email=profile.email,
            headline=profile.headline,
            role_types=[role.value for role in profile.role_types],
            functional_domain=profile.functional_domain,
            industry=profile.industry,
            skills=profile.skills,
            experience_level=profile.experience_level,
            experience_years=profile.experience_years,
            work_preference=profile.work_preference,
            intent=[i.value for i in profile.intent],
            keywords=profile.keywords,
            goals=profile.goals,
            location=profile.location,
            timezone=profile.timezone,
            salary_expectations=profile.salary_expectations,
            status=profile.status,
            is_open_to_work=profile.is_open_to_work,
            availability=profile.availability,
            certifications=profile.certifications,
            education=profile.education,
            languages=profile.languages,
            portfolio_urls=profile.portfolio_urls,
            social_links=profile.social_links,
            video_transcript=profile.video_transcript,
            resume_text=profile.resume_text,
            search_history=profile.search_history,
            engagement_patterns=profile.engagement_patterns
        )


# ============================================================================
# ENHANCED COMPANY MODEL - Company Classification
# ============================================================================

class EnhancedCompanyModel(Base):
    __tablename__ = "enhanced_companies"
    
    # Primary identification
    company_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False, index=True)
    company_type = Column(SQLEnum(CompanyType), nullable=False, index=True)
    company_size = Column(SQLEnum(CompanySize), nullable=False, index=True)
    industry = Column(String(100), nullable=False, index=True)
    
    # Company metadata for vectorization
    services_offered = Column(JSON)  # List[str]
    founding_year = Column(Integer, index=True)
    funding_stage = Column(SQLEnum(FundingStage), index=True)
    location = Column(String(255), index=True)
    keywords = Column(Text)  # Critical for semantic search
    description = Column(Text)
    website = Column(String(500))
    social_links = Column(JSON)  # Dict[str, str]
    
    # Matching attributes
    hiring_roles = Column(JSON)  # List[str]
    company_culture = Column(JSON)  # List[str]
    tech_stack = Column(JSON)  # List[str]
    benefits = Column(JSON)  # List[str]
    values = Column(JSON)  # List[str]
    
    # Status
    is_hiring = Column(Boolean, default=False, index=True)
    is_active = Column(Boolean, default=True, index=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    jobs = relationship("EnhancedJobModel", back_populates="company")
    
    __table_args__ = (
        Index('idx_company_classification', 'company_type', 'company_size', 'industry'),
        Index('idx_company_hiring', 'is_hiring', 'is_active'),
        Index('idx_company_funding', 'funding_stage', 'founding_year'),
        Index('idx_company_location', 'location'),
        Index('idx_company_services', 'services_offered'),
        Index('idx_company_tech_stack', 'tech_stack'),
    )

    def to_enhanced_company(self) -> EnhancedCompany:
        """Convert database model to enhanced company"""
        return EnhancedCompany(
            company_id=str(self.company_id),
            name=self.name,
            company_type=self.company_type,
            company_size=self.company_size,
            industry=self.industry,
            services_offered=self.services_offered or [],
            founding_year=self.founding_year,
            funding_stage=self.funding_stage,
            location=self.location or "",
            keywords=self.keywords or "",
            description=self.description or "",
            website=self.website,
            social_links=self.social_links or {},
            hiring_roles=self.hiring_roles or [],
            company_culture=self.company_culture or [],
            tech_stack=self.tech_stack or [],
            benefits=self.benefits or [],
            values=self.values or [],
            is_hiring=self.is_hiring,
            is_active=self.is_active,
            created_at=self.created_at,
            updated_at=self.updated_at
        )

    @classmethod
    def from_enhanced_company(cls, company: EnhancedCompany) -> 'EnhancedCompanyModel':
        """Create database model from enhanced company"""
        return cls(
            company_id=uuid.UUID(company.company_id) if isinstance(company.company_id, str) else company.company_id,
            name=company.name,
            company_type=company.company_type,
            company_size=company.company_size,
            industry=company.industry,
            services_offered=company.services_offered,
            founding_year=company.founding_year,
            funding_stage=company.funding_stage,
            location=company.location,
            keywords=company.keywords,
            description=company.description,
            website=company.website,
            social_links=company.social_links,
            hiring_roles=company.hiring_roles,
            company_culture=company.company_culture,
            tech_stack=company.tech_stack,
            benefits=company.benefits,
            values=company.values,
            is_hiring=company.is_hiring,
            is_active=company.is_active
        )


# ============================================================================
# ENHANCED JOB MODEL - Job Classification
# ============================================================================

class EnhancedJobModel(Base):
    __tablename__ = "enhanced_jobs"
    
    # Primary identification
    job_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title = Column(String(255), nullable=False, index=True)
    company_id = Column(UUID(as_uuid=True), ForeignKey('enhanced_companies.company_id'), nullable=False, index=True)
    industry = Column(String(100), nullable=False, index=True)
    functional_domain = Column(SQLEnum(FunctionalDomain), nullable=False, index=True)
    
    # Job classification
    job_type = Column(SQLEnum(JobType), nullable=False, index=True)
    seniority_level = Column(SQLEnum(SeniorityLevel), nullable=False, index=True)
    min_experience_years = Column(Integer, default=0, index=True)
    max_experience_years = Column(Integer, default=0, index=True)
    
    # Requirements for matching to user.skills and user.intent
    skills_required = Column(JSON)  # List[str]
    skills_preferred = Column(JSON)  # List[str]
    education_requirements = Column(JSON)  # List[str]
    certifications_required = Column(JSON)  # List[str]
    
    # Job details
    description = Column(Text, nullable=False)
    responsibilities = Column(JSON)  # List[str]
    requirements = Column(JSON)  # List[str]
    location = Column(String(255), index=True)
    salary_min = Column(Integer, index=True)
    salary_max = Column(Integer, index=True)
    benefits = Column(JSON)  # List[str]
    
    # Matching keywords - used for semantic search
    keywords = Column(Text)
    
    # Status
    is_active = Column(Boolean, default=True, index=True)
    posted_date = Column(DateTime, default=datetime.utcnow, index=True)
    application_deadline = Column(DateTime, index=True)
    
    # Recruiter information
    recruiter_id = Column(UUID(as_uuid=True), ForeignKey('enhanced_users.user_id'), index=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    company = relationship("EnhancedCompanyModel", back_populates="jobs")
    recruiter = relationship("EnhancedUserModel", back_populates="posted_jobs")
    applications = relationship("ApplicationModel", back_populates="job")
    
    __table_args__ = (
        Index('idx_job_classification', 'functional_domain', 'job_type', 'seniority_level'),
        Index('idx_job_experience', 'min_experience_years', 'max_experience_years'),
        Index('idx_job_salary', 'salary_min', 'salary_max'),
        Index('idx_job_active_posted', 'is_active', 'posted_date'),
        Index('idx_job_location', 'location'),
        Index('idx_job_skills', 'skills_required'),
        Index('idx_job_company_active', 'company_id', 'is_active'),
    )

    def to_enhanced_job(self) -> EnhancedJob:
        """Convert database model to enhanced job"""
        return EnhancedJob(
            job_id=str(self.job_id),
            title=self.title,
            company_id=str(self.company_id),
            industry=self.industry,
            functional_domain=self.functional_domain,
            job_type=self.job_type,
            seniority_level=self.seniority_level,
            experience_range=(self.min_experience_years or 0, self.max_experience_years or 0),
            skills_required=self.skills_required or [],
            skills_preferred=self.skills_preferred or [],
            education_requirements=self.education_requirements or [],
            certifications_required=self.certifications_required or [],
            description=self.description or "",
            responsibilities=self.responsibilities or [],
            requirements=self.requirements or [],
            location=self.location or "",
            salary_range=(self.salary_min, self.salary_max) if self.salary_min and self.salary_max else None,
            benefits=self.benefits or [],
            keywords=self.keywords or "",
            is_active=self.is_active,
            posted_date=self.posted_date,
            application_deadline=self.application_deadline,
            created_at=self.created_at,
            updated_at=self.updated_at
        )

    @classmethod
    def from_enhanced_job(cls, job: EnhancedJob, recruiter_id: Optional[str] = None) -> 'EnhancedJobModel':
        """Create database model from enhanced job"""
        min_exp, max_exp = job.experience_range if job.experience_range else (0, 0)
        salary_min, salary_max = job.salary_range if job.salary_range else (None, None)
        
        return cls(
            job_id=uuid.UUID(job.job_id) if isinstance(job.job_id, str) else job.job_id,
            title=job.title,
            company_id=uuid.UUID(job.company_id) if isinstance(job.company_id, str) else job.company_id,
            industry=job.industry,
            functional_domain=job.functional_domain,
            job_type=job.job_type,
            seniority_level=job.seniority_level,
            min_experience_years=min_exp,
            max_experience_years=max_exp,
            skills_required=job.skills_required,
            skills_preferred=job.skills_preferred,
            education_requirements=job.education_requirements,
            certifications_required=job.certifications_required,
            description=job.description,
            responsibilities=job.responsibilities,
            requirements=job.requirements,
            location=job.location,
            salary_min=salary_min,
            salary_max=salary_max,
            benefits=job.benefits,
            keywords=job.keywords,
            is_active=job.is_active,
            posted_date=job.posted_date,
            application_deadline=job.application_deadline,
            recruiter_id=uuid.UUID(recruiter_id) if recruiter_id else None
        )


# ============================================================================
# ENHANCED VECTOR MODEL - Multi-Entity Vector Storage
# ============================================================================

class EnhancedVectorModel(Base):
    __tablename__ = "enhanced_vectors"
    
    # Primary identification
    vector_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    entity_id = Column(String(255), nullable=False, index=True)  # Can be user_id, company_id, or job_id
    entity_type = Column(String(50), nullable=False, index=True)  # "person", "company", "job"
    
    # Vector information
    qdrant_point_id = Column(String(255), nullable=False, index=True)  # Qdrant point ID
    embedding_model = Column(String(100), nullable=False, default="all-MiniLM-L6-v2")
    vector_dimension = Column(Integer, default=384)
    
    # Metadata for filtering and search
    vector_metadata = Column(JSON)  # Dict[str, Any] - entity-specific metadata
    
    # Behavioral enhancement flags
    has_behavioral_data = Column(Boolean, default=False, index=True)
    last_behavioral_update = Column(DateTime, index=True)
    
    # Performance tracking
    similarity_threshold = Column(Float, default=0.7)
    search_count = Column(Integer, default=0)
    last_searched = Column(DateTime, index=True)
    
    # Metadata
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    __table_args__ = (
        Index('idx_vector_entity', 'entity_id', 'entity_type'),
        Index('idx_vector_model', 'embedding_model'),
        Index('idx_vector_behavioral', 'has_behavioral_data', 'last_behavioral_update'),
        Index('idx_vector_performance', 'search_count', 'last_searched'),
        UniqueConstraint('entity_id', 'entity_type', name='uq_entity_vector'),
    )


# ============================================================================
# EXISTING MODELS (Updated with relationships)
# ============================================================================

class InteractionModel(Base):
    __tablename__ = "interactions"
    
    interaction_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('enhanced_users.user_id'), nullable=False, index=True)
    target_entity_id = Column(String(255), nullable=False, index=True)
    target_entity_type = Column(String(50), nullable=False, index=True)  # "person", "company", "job"
    interaction_type = Column(String(50), nullable=False, index=True)  # "view", "connect", "apply", "message"
    
    # Feedback and learning data
    feedback_score = Column(Integer, index=True)  # 1-5 rating
    feedback_text = Column(Text)
    duration_seconds = Column(Integer)
    
    # Context
    source = Column(String(100), index=True)  # "search", "recommendation", "browse"
    context_data = Column(JSON)  # Additional context information
    
    created_at = Column(DateTime, default=datetime.utcnow, index=True)
    
    # Relationships
    user = relationship("EnhancedUserModel", back_populates="interactions")
    
    __table_args__ = (
        Index('idx_interaction_user_type', 'user_id', 'interaction_type'),
        Index('idx_interaction_target', 'target_entity_id', 'target_entity_type'),
        Index('idx_interaction_feedback', 'feedback_score'),
        Index('idx_interaction_source', 'source', 'created_at'),
    )


class ApplicationModel(Base):
    __tablename__ = "applications"
    
    application_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('enhanced_users.user_id'), nullable=False, index=True)
    job_id = Column(UUID(as_uuid=True), ForeignKey('enhanced_jobs.job_id'), nullable=False, index=True)
    
    # Application details
    status = Column(String(50), default="submitted", index=True)  # submitted, reviewed, interview, rejected, accepted
    cover_letter = Column(Text)
    resume_version = Column(Text)  # Snapshot of resume at application time
    
    # AI-generated insights
    fit_score = Column(Float, index=True)  # AI-calculated job fit score
    fit_explanation = Column(JSON)  # Detailed fit analysis
    ai_recommendations = Column(JSON)  # AI suggestions for improvement
    
    # Tracking
    applied_at = Column(DateTime, default=datetime.utcnow, index=True)
    last_updated = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    user = relationship("EnhancedUserModel", back_populates="applications")
    job = relationship("EnhancedJobModel", back_populates="applications")
    
    __table_args__ = (
        Index('idx_application_user_job', 'user_id', 'job_id'),
        Index('idx_application_status', 'status', 'applied_at'),
        Index('idx_application_fit', 'fit_score'),
        UniqueConstraint('user_id', 'job_id', name='uq_user_job_application'),
    )


class ConnectionModel(Base):
    __tablename__ = "connections"
    
    connection_id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey('enhanced_users.user_id'), nullable=False, index=True)
    connected_user_id = Column(UUID(as_uuid=True), ForeignKey('enhanced_users.user_id'), nullable=False, index=True)
    
    # Connection details
    status = Column(String(50), default="pending", index=True)  # pending, accepted, blocked
    connection_type = Column(String(50), index=True)  # "professional", "mentor", "peer", "client"
    
    # AI-generated connection insights
    match_score = Column(Float, index=True)  # AI-calculated compatibility score
    match_explanation = Column(JSON)  # Why they were matched
    connection_strength = Column(Float, default=0.0, index=True)  # Relationship strength over time
    
    # Messages and interactions
    last_interaction = Column(DateTime, index=True)
    interaction_count = Column(Integer, default=0)
    
    # Metadata
    requested_at = Column(DateTime, default=datetime.utcnow, index=True)
    accepted_at = Column(DateTime, index=True)
    
    # Relationships
    user = relationship("EnhancedUserModel", foreign_keys=[user_id], back_populates="connections")
    connected_user = relationship("EnhancedUserModel", foreign_keys=[connected_user_id])
    
    __table_args__ = (
        Index('idx_connection_users', 'user_id', 'connected_user_id'),
        Index('idx_connection_status', 'status', 'requested_at'),
        Index('idx_connection_match', 'match_score'),
        Index('idx_connection_strength', 'connection_strength', 'last_interaction'),
        UniqueConstraint('user_id', 'connected_user_id', name='uq_user_connection'),
    )


# ============================================================================
# DATABASE MANAGER
# ============================================================================

class EnhancedDatabaseManager:
    """Enhanced database manager for the taxonomy system"""
    
    def __init__(self, database_url: str = None):
        self.database_url = database_url or os.getenv(
            "DATABASE_URL", 
            "postgresql+asyncpg://user:password@localhost/queel_enhanced"
        )
        
        # For development, use SQLite
        if not database_url and "postgresql" not in self.database_url:
            self.database_url = "sqlite+aiosqlite:///./queel_enhanced.db"
        
        self.engine = create_async_engine(
            self.database_url,
            echo=False,
            future=True
        )
        
        self.async_session_maker = async_sessionmaker(
            self.engine,
            class_=AsyncSession,
            expire_on_commit=False
        )

    async def create_tables(self):
        """Create all database tables"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        logger.info("Enhanced database tables created")

    async def drop_tables(self):
        """Drop all database tables"""
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.drop_all)
        logger.info("Enhanced database tables dropped")

    async def get_session(self) -> AsyncSession:
        """Get async database session"""
        return self.async_session_maker()

    async def close(self):
        """Close database connections"""
        await self.engine.dispose()


# Global enhanced database manager instance
enhanced_db_manager = EnhancedDatabaseManager()


# ============================================================================
# MIGRATION UTILITIES
# ============================================================================

async def migrate_existing_users_to_enhanced():
    """Migrate existing users to enhanced schema"""
    # This would be implemented to migrate from the old user schema
    # to the new enhanced schema with taxonomy support
    logger.info("Migration utilities available for existing users")
    pass


async def create_sample_enhanced_data():
    """Create sample data for testing the enhanced taxonomy system"""
    from .taxonomy import RoleType, FunctionalDomain, ExperienceLevel, WorkPreference, UserIntent
    
    async with enhanced_db_manager.get_session() as session:
        # Sample enhanced user
        sample_user = EnhancedUserModel(
            name="Alice Johnson",
            email="alice@example.com",
            hashed_password="hashed_password_here",
            headline="Senior AI Engineer & Tech Lead",
            role_types=[RoleType.ENGINEER.value, RoleType.DATA_SCIENTIST.value, RoleType.MENTOR.value],
            functional_domain=FunctionalDomain.DATA_AI_ML,
            industry="Technology",
            skills=["Python", "Machine Learning", "TensorFlow", "Leadership", "Mentoring"],
            experience_level=ExperienceLevel.SENIOR,
            experience_years=8,
            work_preference=WorkPreference.HYBRID,
            intent=[UserIntent.NETWORKING.value, UserIntent.MENTORING.value, UserIntent.HIRING.value],
            keywords="AI engineer, machine learning, tech leadership, mentoring, startup advisor",
            goals=["Build AI products", "Mentor junior engineers", "Lead technical teams"],
            location="San Francisco, CA",
            is_open_to_work=False,
            certifications=["AWS Certified", "Google Cloud Professional"],
            education=["MS Computer Science - Stanford", "BS Engineering - UC Berkeley"],
            languages=["English", "Spanish", "Python", "JavaScript"]
        )
        
        session.add(sample_user)
        await session.commit()
        
        logger.info("Sample enhanced data created")


# Export key models and manager
__all__ = [
    'EnhancedUserModel', 'EnhancedCompanyModel', 'EnhancedJobModel', 'EnhancedVectorModel',
    'InteractionModel', 'ApplicationModel', 'ConnectionModel',
    'EnhancedDatabaseManager', 'enhanced_db_manager',
    'migrate_existing_users_to_enhanced', 'create_sample_enhanced_data'
]
