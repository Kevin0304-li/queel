"""
Comprehensive Queel AutoNetworking Taxonomy System
Core classification layer for vector representation and semantic matching
"""
from __future__ import annotations

from enum import Enum
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional, Tuple
from datetime import datetime
import json


# ============================================================================
# I. PEOPLE CLASSIFICATION — Core Layer of Vector Representation
# ============================================================================

class RoleType(Enum):
    """30 core role types for multi-role user profiles"""
    JOB_SEEKER = "job_seeker"
    RECRUITER = "recruiter" 
    FOUNDER = "founder"
    ENTREPRENEUR = "entrepreneur"
    MENTOR = "mentor"
    TRAINER = "trainer"
    FREELANCER = "freelancer"
    PROFESSIONAL = "professional"
    INVESTOR = "investor"
    SALES_PROFESSIONAL = "sales_professional"
    MARKETING_PROFESSIONAL = "marketing_professional"
    RESEARCHER = "researcher"
    ACADEMIC = "academic"
    ENGINEER = "engineer"
    DESIGNER = "designer"
    DATA_SCIENTIST = "data_scientist"
    PRODUCT_MANAGER = "product_manager"
    OPERATIONS_EXPERT = "operations_expert"
    FINANCE_EXPERT = "finance_expert"
    LEGAL_ADVISOR = "legal_advisor"
    CUSTOMER_SUCCESS = "customer_success"
    HEALTHCARE_PROFESSIONAL = "healthcare_professional"
    PUBLIC_FIGURE = "public_figure"
    INFLUENCER = "influencer"
    STUDENT = "student"
    GOVERNMENT_OFFICER = "government_officer"
    NGO_WORKER = "ngo_worker"
    TECHNOLOGIST = "technologist"
    CORPORATE_EXECUTIVE = "corporate_executive"
    RECRUITMENT_AGENCY = "recruitment_agency"


class FunctionalDomain(Enum):
    """High-level functional clusters for semantic similarity"""
    ENGINEERING = "engineering"
    DATA_AI_ML = "data_ai_ml"
    DESIGN_UX = "design_ux"
    PRODUCT_MANAGEMENT = "product_management"
    MARKETING = "marketing"
    SALES = "sales"
    CUSTOMER_SUPPORT = "customer_support"
    OPERATIONS = "operations"
    FINANCE = "finance"
    HR_RECRUITMENT = "hr_recruitment"
    LEGAL = "legal"
    EDUCATION = "education"
    MEDIA = "media"
    RESEARCH = "research"
    HEALTHCARE = "healthcare"
    TECHNOLOGY_LEADERSHIP = "technology_leadership"
    CREATIVE_INDUSTRY = "creative_industry"
    MANUFACTURING = "manufacturing"
    ENERGY = "energy"
    CONSULTING = "consulting"
    ENTREPRENEURSHIP = "entrepreneurship"


class ExperienceLevel(Enum):
    """Experience level classification"""
    JUNIOR = "junior"
    MID = "mid"
    SENIOR = "senior"
    EXECUTIVE = "executive"


class WorkPreference(Enum):
    """Work style preferences"""
    REMOTE = "remote"
    ONSITE = "onsite"
    HYBRID = "hybrid"


class UserIntent(Enum):
    """User intent for matching and discovery"""
    HIRING = "hiring"
    NETWORKING = "networking"
    LEARNING = "learning"
    JOB_SEEKING = "job_seeking"
    MENTORING = "mentoring"
    INVESTING = "investing"
    COLLABORATING = "collaborating"


class UserStatus(Enum):
    """User account status"""
    ACTIVE = "active"
    INACTIVE = "inactive"
    PREMIUM = "premium"
    SUSPENDED = "suspended"


@dataclass
class EnhancedUserProfile:
    """Comprehensive user profile for vector embedding and matching"""
    user_id: str
    name: str
    email: str
    headline: str
    
    # Core Classification - Input features for user vector
    role_types: List[RoleType] = field(default_factory=list)  # Multiple concurrent roles
    functional_domain: Optional[FunctionalDomain] = None
    industry: str = ""
    
    # Skills & Experience - Key embedding attributes
    skills: List[str] = field(default_factory=list)
    experience_level: ExperienceLevel = ExperienceLevel.MID
    experience_years: int = 0
    
    # Work Preferences - Matching filters
    work_preference: WorkPreference = WorkPreference.HYBRID
    intent: List[UserIntent] = field(default_factory=list)
    
    # Enhanced Attributes for semantic search
    keywords: str = ""  # Critical for semantic search and retrieval
    goals: List[str] = field(default_factory=list)
    location: Optional[str] = None
    timezone: Optional[str] = None
    salary_expectations: Optional[Dict[str, Any]] = None
    
    # Status & Availability
    status: UserStatus = UserStatus.ACTIVE
    is_open_to_work: bool = False
    availability: Dict[str, Any] = field(default_factory=dict)
    
    # Enhanced Profile Data for rich embeddings
    certifications: List[str] = field(default_factory=list)
    education: List[str] = field(default_factory=list)
    languages: List[str] = field(default_factory=list)
    portfolio_urls: List[str] = field(default_factory=list)
    social_links: Dict[str, str] = field(default_factory=dict)
    video_transcript: Optional[str] = None  # For personality/communication style
    resume_text: Optional[str] = None  # For detailed background
    
    # Behavioral embeddings (for learning and adaptation)
    search_history: List[str] = field(default_factory=list)
    engagement_patterns: Dict[str, Any] = field(default_factory=dict)
    
    # Metadata
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_embedding_text(self, include_video: bool = True, include_resume: bool = True) -> str:
        """Convert user profile to comprehensive text for embedding generation"""
        parts = []
        
        # Core identity
        parts.append(f"Name: {self.name}")
        if self.headline:
            parts.append(f"Professional headline: {self.headline}")
        
        # Role classification
        if self.role_types:
            role_text = ", ".join([role.value.replace("_", " ").title() for role in self.role_types])
            parts.append(f"Professional roles: {role_text}")
        
        if self.functional_domain:
            parts.append(f"Functional domain: {self.functional_domain.value.replace('_', ' ').title()}")
        
        if self.industry:
            parts.append(f"Industry: {self.industry}")
        
        # Experience and skills
        parts.append(f"Experience level: {self.experience_level.value.title()} ({self.experience_years} years)")
        
        if self.skills:
            parts.append(f"Skills and expertise: {', '.join(self.skills)}")
        
        # Goals and intent
        if self.goals:
            parts.append(f"Professional goals: {', '.join(self.goals)}")
        
        if self.intent:
            intent_text = ", ".join([i.value.replace("_", " ").title() for i in self.intent])
            parts.append(f"Current intent: {intent_text}")
        
        # Work preferences
        parts.append(f"Work preference: {self.work_preference.value.title()}")
        
        if self.location:
            parts.append(f"Location: {self.location}")
        
        # Enhanced attributes
        if self.keywords:
            parts.append(f"Keywords: {self.keywords}")
        
        if self.certifications:
            parts.append(f"Certifications: {', '.join(self.certifications)}")
        
        if self.education:
            parts.append(f"Education: {', '.join(self.education)}")
        
        if self.languages:
            parts.append(f"Languages: {', '.join(self.languages)}")
        
        # Resume text for detailed background
        if include_resume and self.resume_text:
            parts.append(f"Professional background: {self.resume_text}")
        
        # Video transcript for personality and communication style
        if include_video and self.video_transcript:
            parts.append(f"Communication style and personality: {self.video_transcript}")
        
        return " | ".join(filter(None, parts))

    def get_embedding_metadata(self) -> Dict[str, Any]:
        """Get metadata for vector storage and filtering"""
        return {
            "user_id": self.user_id,
            "name": self.name,
            "role_types": [role.value for role in self.role_types],
            "functional_domain": self.functional_domain.value if self.functional_domain else None,
            "industry": self.industry,
            "experience_level": self.experience_level.value,
            "work_preference": self.work_preference.value,
            "intent": [i.value for i in self.intent],
            "location": self.location,
            "is_open_to_work": self.is_open_to_work,
            "skills": self.skills[:10],  # Limit for metadata
            "keywords": self.keywords
        }


# ============================================================================
# II. COMPANY CLASSIFICATION — Structural Context Layer
# ============================================================================

class CompanyType(Enum):
    """Company type taxonomy for contextual similarity"""
    STARTUP = "startup"
    SME = "sme"  # Small-Medium Enterprise
    ENTERPRISE = "enterprise"
    AGENCY = "agency"
    EDUCATIONAL_INSTITUTION = "educational_institution"
    NGO = "ngo"
    GOVERNMENT = "government"
    MEDIA = "media"
    VC_INVESTMENT = "vc_investment"
    RESEARCH_LAB = "research_lab"
    RECRUITMENT_STAFFING = "recruitment_staffing"
    MANUFACTURING = "manufacturing"


class CompanySize(Enum):
    """Company size classification"""
    STARTUP_1_10 = "1-10"
    SMALL_11_50 = "11-50"
    MEDIUM_51_200 = "51-200"
    LARGE_201_1000 = "201-1000"
    ENTERPRISE_1000_PLUS = "1000+"


class FundingStage(Enum):
    """Funding stage for startups and companies"""
    PRE_SEED = "pre_seed"
    SEED = "seed"
    SERIES_A = "series_a"
    SERIES_B = "series_b"
    SERIES_C_PLUS = "series_c_plus"
    IPO = "ipo"
    ACQUIRED = "acquired"
    BOOTSTRAPPED = "bootstrapped"


@dataclass
class EnhancedCompany:
    """Company profile for vector embedding and matching"""
    company_id: str
    name: str
    company_type: CompanyType
    company_size: CompanySize
    industry: str
    
    # Company metadata for vectorization
    services_offered: List[str] = field(default_factory=list)
    founding_year: Optional[int] = None
    funding_stage: Optional[FundingStage] = None
    location: str = ""
    keywords: str = ""  # Critical for semantic search
    description: str = ""
    website: Optional[str] = None
    social_links: Dict[str, str] = field(default_factory=dict)
    
    # Matching attributes
    hiring_roles: List[str] = field(default_factory=list)
    company_culture: List[str] = field(default_factory=list)
    tech_stack: List[str] = field(default_factory=list)
    benefits: List[str] = field(default_factory=list)
    values: List[str] = field(default_factory=list)
    
    # Status
    is_hiring: bool = False
    is_active: bool = True
    
    # Metadata
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_embedding_text(self) -> str:
        """Convert company to text representation for embedding"""
        parts = []
        
        parts.append(f"Company: {self.name}")
        parts.append(f"Type: {self.company_type.value.replace('_', ' ').title()}")
        parts.append(f"Size: {self.company_size.value} employees")
        parts.append(f"Industry: {self.industry}")
        
        if self.description:
            parts.append(f"Description: {self.description}")
        
        if self.services_offered:
            parts.append(f"Services: {', '.join(self.services_offered)}")
        
        if self.funding_stage:
            parts.append(f"Funding stage: {self.funding_stage.value.replace('_', ' ').title()}")
        
        if self.location:
            parts.append(f"Location: {self.location}")
        
        if self.tech_stack:
            parts.append(f"Technology stack: {', '.join(self.tech_stack)}")
        
        if self.company_culture:
            parts.append(f"Company culture: {', '.join(self.company_culture)}")
        
        if self.values:
            parts.append(f"Company values: {', '.join(self.values)}")
        
        if self.hiring_roles:
            parts.append(f"Hiring for: {', '.join(self.hiring_roles)}")
        
        if self.benefits:
            parts.append(f"Benefits: {', '.join(self.benefits)}")
        
        if self.keywords:
            parts.append(f"Keywords: {self.keywords}")
        
        return " | ".join(filter(None, parts))

    def get_embedding_metadata(self) -> Dict[str, Any]:
        """Get metadata for vector storage and filtering"""
        return {
            "company_id": self.company_id,
            "name": self.name,
            "company_type": self.company_type.value,
            "company_size": self.company_size.value,
            "industry": self.industry,
            "funding_stage": self.funding_stage.value if self.funding_stage else None,
            "location": self.location,
            "is_hiring": self.is_hiring,
            "hiring_roles": self.hiring_roles[:10],
            "tech_stack": self.tech_stack[:10],
            "keywords": self.keywords
        }


# ============================================================================
# III. JOB CLASSIFICATION — Matching Target Layer
# ============================================================================

class JobType(Enum):
    """Job type classification"""
    FULL_TIME = "full_time"
    PART_TIME = "part_time"
    CONTRACT = "contract"
    FREELANCE = "freelance"
    INTERNSHIP = "internship"
    REMOTE = "remote"
    HYBRID = "hybrid"
    COMMISSION_BASED = "commission_based"


class SeniorityLevel(Enum):
    """Job seniority level"""
    INTERN = "intern"
    JUNIOR = "junior"
    MID_LEVEL = "mid_level"
    SENIOR = "senior"
    LEAD = "lead"
    PRINCIPAL = "principal"
    DIRECTOR = "director"
    VP = "vp"
    C_LEVEL = "c_level"


@dataclass
class EnhancedJob:
    """Job posting for vector embedding and matching"""
    job_id: str
    title: str
    company_id: str  # Link to EnhancedCompany
    industry: str
    functional_domain: FunctionalDomain
    
    # Job classification
    job_type: JobType
    seniority_level: SeniorityLevel
    experience_range: Tuple[int, int] = (0, 0)  # (min_years, max_years)
    
    # Requirements for matching to user.skills and user.intent
    skills_required: List[str] = field(default_factory=list)
    skills_preferred: List[str] = field(default_factory=list)
    education_requirements: List[str] = field(default_factory=list)
    certifications_required: List[str] = field(default_factory=list)
    
    # Job details
    description: str = ""
    responsibilities: List[str] = field(default_factory=list)
    requirements: List[str] = field(default_factory=list)
    location: str = ""
    salary_range: Optional[Tuple[int, int]] = None
    benefits: List[str] = field(default_factory=list)
    
    # Matching keywords - used for semantic search
    keywords: str = ""
    
    # Status
    is_active: bool = True
    posted_date: Optional[datetime] = None
    application_deadline: Optional[datetime] = None
    
    # Metadata
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    def to_embedding_text(self) -> str:
        """Convert job to text representation for embedding"""
        parts = []
        
        parts.append(f"Job title: {self.title}")
        parts.append(f"Industry: {self.industry}")
        parts.append(f"Domain: {self.functional_domain.value.replace('_', ' ').title()}")
        parts.append(f"Job type: {self.job_type.value.replace('_', ' ').title()}")
        parts.append(f"Seniority: {self.seniority_level.value.replace('_', ' ').title()}")
        
        if self.experience_range and self.experience_range != (0, 0):
            min_exp, max_exp = self.experience_range
            parts.append(f"Experience required: {min_exp}-{max_exp} years")
        
        if self.description:
            parts.append(f"Description: {self.description}")
        
        if self.skills_required:
            parts.append(f"Required skills: {', '.join(self.skills_required)}")
        
        if self.skills_preferred:
            parts.append(f"Preferred skills: {', '.join(self.skills_preferred)}")
        
        if self.responsibilities:
            parts.append(f"Responsibilities: {', '.join(self.responsibilities)}")
        
        if self.requirements:
            parts.append(f"Requirements: {', '.join(self.requirements)}")
        
        if self.location:
            parts.append(f"Location: {self.location}")
        
        if self.salary_range:
            min_sal, max_sal = self.salary_range
            parts.append(f"Salary range: ${min_sal:,} - ${max_sal:,}")
        
        if self.benefits:
            parts.append(f"Benefits: {', '.join(self.benefits)}")
        
        if self.education_requirements:
            parts.append(f"Education: {', '.join(self.education_requirements)}")
        
        if self.certifications_required:
            parts.append(f"Certifications: {', '.join(self.certifications_required)}")
        
        if self.keywords:
            parts.append(f"Keywords: {self.keywords}")
        
        return " | ".join(filter(None, parts))

    def get_embedding_metadata(self) -> Dict[str, Any]:
        """Get metadata for vector storage and filtering"""
        return {
            "job_id": self.job_id,
            "title": self.title,
            "company_id": self.company_id,
            "industry": self.industry,
            "functional_domain": self.functional_domain.value,
            "job_type": self.job_type.value,
            "seniority_level": self.seniority_level.value,
            "experience_range": self.experience_range,
            "location": self.location,
            "salary_range": self.salary_range,
            "is_active": self.is_active,
            "skills_required": self.skills_required[:10],
            "keywords": self.keywords
        }


# ============================================================================
# IV. EXAMPLE CATEGORIES — Application Layer (UI/UX Filters)
# ============================================================================

class ExampleCategories:
    """Semantic clusters for 'Discover' and 'Explore' feeds"""
    
    # People You Can Find
    PEOPLE_CATEGORIES = {
        "founders_ai_fintech_education": {
            "name": "Founders in AI / Fintech / Education",
            "filters": {
                "role_types": [RoleType.FOUNDER, RoleType.ENTREPRENEUR],
                "industry": ["AI", "Fintech", "Education", "EdTech"]
            }
        },
        "mentors_design_career_startup": {
            "name": "Mentors in Design / Career Growth / Startup Building", 
            "filters": {
                "role_types": [RoleType.MENTOR, RoleType.TRAINER],
                "functional_domain": [FunctionalDomain.DESIGN_UX, FunctionalDomain.ENTREPRENEURSHIP],
                "intent": [UserIntent.MENTORING]
            }
        },
        "recruiters_saas_hrtech": {
            "name": "Recruiters in SaaS / HRTech",
            "filters": {
                "role_types": [RoleType.RECRUITER, RoleType.RECRUITMENT_AGENCY],
                "industry": ["SaaS", "HRTech", "Technology"]
            }
        },
        "researchers_ai_psychology": {
            "name": "Researchers in AI / Behavioral Psychology",
            "filters": {
                "role_types": [RoleType.RESEARCHER, RoleType.ACADEMIC],
                "functional_domain": [FunctionalDomain.RESEARCH, FunctionalDomain.DATA_AI_ML]
            }
        },
        "engineers_ml_mobile_cloud": {
            "name": "Engineers in ML, Mobile, Cloud",
            "filters": {
                "role_types": [RoleType.ENGINEER, RoleType.DATA_SCIENTIST],
                "skills": ["Machine Learning", "Mobile Development", "Cloud Computing", "AWS", "React Native"]
            }
        }
    }
    
    # Companies You Can Explore
    COMPANY_CATEGORIES = {
        "startups_hiring_ai": {
            "name": "Startups hiring in AI",
            "filters": {
                "company_type": [CompanyType.STARTUP],
                "industry": ["AI", "Machine Learning", "Deep Learning"],
                "is_hiring": True
            }
        },
        "marketing_agencies_b2b": {
            "name": "Marketing agencies providing B2B lead gen",
            "filters": {
                "company_type": [CompanyType.AGENCY],
                "services_offered": ["Marketing", "Lead Generation", "B2B Sales"]
            }
        },
        "fintech_enterprises": {
            "name": "Fintech enterprises hiring engineers",
            "filters": {
                "company_type": [CompanyType.ENTERPRISE],
                "industry": ["Fintech", "Financial Services"],
                "hiring_roles": ["Engineer", "Developer", "Software Engineer"]
            }
        }
    }
    
    # Jobs You Can Discover
    JOB_CATEGORIES = {
        "ai_research_intern_edtech": {
            "name": "AI Research Intern in EdTech",
            "filters": {
                "job_type": [JobType.INTERNSHIP],
                "functional_domain": [FunctionalDomain.DATA_AI_ML, FunctionalDomain.RESEARCH],
                "industry": ["EdTech", "Education", "AI"]
            }
        },
        "sales_dev_rep_saas": {
            "name": "Sales Development Rep in SaaS",
            "filters": {
                "functional_domain": [FunctionalDomain.SALES],
                "industry": ["SaaS", "Software"],
                "seniority_level": [SeniorityLevel.JUNIOR, SeniorityLevel.MID_LEVEL]
            }
        },
        "marketing_analyst_remote": {
            "name": "Marketing Analyst (Remote)",
            "filters": {
                "functional_domain": [FunctionalDomain.MARKETING],
                "job_type": [JobType.REMOTE, JobType.FULL_TIME],
                "seniority_level": [SeniorityLevel.MID_LEVEL]
            }
        }
    }


# ============================================================================
# V. UTILITY FUNCTIONS
# ============================================================================

def get_role_type_mapping() -> Dict[str, str]:
    """Get human-readable role type descriptions"""
    return {
        RoleType.JOB_SEEKER.value: "Actively applying or open to roles",
        RoleType.RECRUITER.value: "Posting jobs and sourcing talent", 
        RoleType.FOUNDER.value: "Leading a startup or business",
        RoleType.ENTREPRENEUR.value: "Running self-owned business ventures",
        RoleType.MENTOR.value: "Providing professional or career guidance",
        RoleType.TRAINER.value: "Teaching or providing structured learning",
        RoleType.FREELANCER.value: "Working independently across projects",
        RoleType.PROFESSIONAL.value: "Currently employed or working professional",
        RoleType.INVESTOR.value: "Interested in funding startups or talent",
        RoleType.SALES_PROFESSIONAL.value: "Selling products, SaaS, or services",
        RoleType.MARKETING_PROFESSIONAL.value: "Focused on brand growth, social, or paid channels",
        RoleType.RESEARCHER.value: "Conducting academic, scientific, or market research",
        RoleType.ACADEMIC.value: "Working in education or research institutes",
        RoleType.ENGINEER.value: "Building software, hardware, or systems",
        RoleType.DESIGNER.value: "Focused on visual, UX, or content design",
        RoleType.DATA_SCIENTIST.value: "ML/AI model builders, data analysts",
        RoleType.PRODUCT_MANAGER.value: "Leading product lifecycle and delivery",
        RoleType.OPERATIONS_EXPERT.value: "Managing supply, logistics, or ops",
        RoleType.FINANCE_EXPERT.value: "Managing money, auditing, budgeting",
        RoleType.LEGAL_ADVISOR.value: "Handling legal or regulatory issues",
        RoleType.CUSTOMER_SUCCESS.value: "Handling clients post-sale",
        RoleType.HEALTHCARE_PROFESSIONAL.value: "Doctor, nurse, therapist, etc.",
        RoleType.PUBLIC_FIGURE.value: "Thought leader or motivational speaker",
        RoleType.INFLUENCER.value: "Social or niche content creator",
        RoleType.STUDENT.value: "Learning or exploring opportunities",
        RoleType.GOVERNMENT_OFFICER.value: "Public sector professionals",
        RoleType.NGO_WORKER.value: "Impact-driven professionals",
        RoleType.TECHNOLOGIST.value: "Builders of emerging tech",
        RoleType.CORPORATE_EXECUTIVE.value: "CEO, CTO, CHRO, etc.",
        RoleType.RECRUITMENT_AGENCY.value: "Recruiter representing multiple companies"
    }


def get_functional_domain_examples() -> Dict[FunctionalDomain, List[str]]:
    """Get example roles for each functional domain"""
    return {
        FunctionalDomain.ENGINEERING: ["Full-stack Dev", "DevOps", "Mobile Developer"],
        FunctionalDomain.DATA_AI_ML: ["Data Engineer", "NLP Scientist", "AI Researcher"],
        FunctionalDomain.DESIGN_UX: ["UI/UX Designer", "Graphic Artist"],
        FunctionalDomain.PRODUCT_MANAGEMENT: ["PM", "Product Owner"],
        FunctionalDomain.MARKETING: ["Growth Marketer", "SEO", "Performance Marketer"],
        FunctionalDomain.SALES: ["Sales Lead", "SDR", "Account Manager"],
        FunctionalDomain.CUSTOMER_SUPPORT: ["CSM", "Client Support"],
        FunctionalDomain.OPERATIONS: ["Operations Analyst", "Supply Coordinator"],
        FunctionalDomain.FINANCE: ["CFO", "Financial Controller"],
        FunctionalDomain.HR_RECRUITMENT: ["HRBP", "Recruiter", "Employer Branding"],
        FunctionalDomain.LEGAL: ["Legal Advisor", "Policy Analyst"],
        FunctionalDomain.EDUCATION: ["Trainer", "Professor", "Mentor"],
        FunctionalDomain.MEDIA: ["Copywriter", "Journalist", "PR Manager"],
        FunctionalDomain.RESEARCH: ["Market Researcher", "Academic Researcher"],
        FunctionalDomain.HEALTHCARE: ["Psychologist", "Nutritionist", "Doctor"],
        FunctionalDomain.TECHNOLOGY_LEADERSHIP: ["CTO", "VP of Engineering"],
        FunctionalDomain.CREATIVE_INDUSTRY: ["Filmmaker", "Musician", "Editor"],
        FunctionalDomain.MANUFACTURING: ["Site Engineer", "Plant Manager"],
        FunctionalDomain.ENERGY: ["Sustainability Officer"],
        FunctionalDomain.CONSULTING: ["Management Consultant"],
        FunctionalDomain.ENTREPRENEURSHIP: ["Founder", "Business Strategist"]
    }


# Export key classes and enums for easy importing
__all__ = [
    # People Classification
    'RoleType', 'FunctionalDomain', 'ExperienceLevel', 'WorkPreference', 
    'UserIntent', 'UserStatus', 'EnhancedUserProfile',
    
    # Company Classification  
    'CompanyType', 'CompanySize', 'FundingStage', 'EnhancedCompany',
    
    # Job Classification
    'JobType', 'SeniorityLevel', 'EnhancedJob',
    
    # Example Categories
    'ExampleCategories',
    
    # Utility Functions
    'get_role_type_mapping', 'get_functional_domain_examples'
]
