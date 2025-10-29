"""
Queel AutoNetworking Taxonomy Integration
Main integration module that brings together all taxonomy components
"""
from __future__ import annotations

import asyncio
from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
import structlog

# Import all taxonomy components
from .taxonomy import (
    EnhancedUserProfile, EnhancedCompany, EnhancedJob,
    RoleType, FunctionalDomain, ExperienceLevel, WorkPreference, UserIntent,
    CompanyType, CompanySize, FundingStage, JobType, SeniorityLevel,
    get_role_type_mapping, get_functional_domain_examples
)

from .enhanced_database_schema import (
    EnhancedDatabaseManager, EnhancedUserModel, EnhancedCompanyModel, EnhancedJobModel,
    enhanced_db_manager, create_sample_enhanced_data
)

from .multi_entity_vector_store import (
    MultiEntityVectorStore, EntityType, MatchResult, 
    BehavioralEmbeddingsEngine, multi_entity_store, behavioral_engine
)

from .enhanced_matching_engine import (
    AutoNetworkingMatchingEngine, MatchScore, EnhancedMatchResult,
    MentorshipMatchingService, CareerTransitionService, matching_engine
)

from .autonetworking_discovery import (
    AutoNetworkingDiscoveryEngine, DiscoveryCategory, DiscoveryFilter,
    SemanticQueryTemplate, discovery_engine
)

logger = structlog.get_logger()


@dataclass
class TaxonomySystemStatus:
    """Status of the taxonomy system components"""
    database_ready: bool
    vector_store_ready: bool
    matching_engine_ready: bool
    discovery_engine_ready: bool
    total_users: int
    total_companies: int
    total_jobs: int
    system_health: str


class QueelAutoNetworkingSystem:
    """
    Main system class that integrates all AutoNetworking taxonomy components
    Provides a unified API for the comprehensive networking and matching system
    """
    
    def __init__(self, database_url: Optional[str] = None, use_production_embeddings: bool = True):
        self.database_url = database_url
        self.use_production_embeddings = use_production_embeddings
        
        # Initialize core components
        self.db_manager = EnhancedDatabaseManager(database_url) if database_url else enhanced_db_manager
        self.vector_store = MultiEntityVectorStore(use_production=use_production_embeddings)
        self.matching_engine = AutoNetworkingMatchingEngine(self.vector_store)
        self.discovery_engine = AutoNetworkingDiscoveryEngine(self.matching_engine)
        self.behavioral_engine = BehavioralEmbeddingsEngine(self.vector_store)
        
        # Specialized services
        self.mentorship_service = MentorshipMatchingService(self.matching_engine)
        self.career_transition_service = CareerTransitionService(self.matching_engine)
        
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize the complete AutoNetworking system"""
        if self._initialized:
            return
        
        logger.info("Initializing Queel AutoNetworking Taxonomy System...")
        
        try:
            # Initialize database
            await self.db_manager.create_tables()
            logger.info("✓ Database initialized")
            
            # Initialize vector store
            await self.vector_store.initialize()
            logger.info("✓ Multi-entity vector store initialized")
            
            # Update global instances
            global matching_engine, discovery_engine
            matching_engine.vector_store = self.vector_store
            discovery_engine = AutoNetworkingDiscoveryEngine(self.matching_engine)
            
            self._initialized = True
            logger.info("🚀 Queel AutoNetworking System fully initialized!")
            
        except Exception as e:
            logger.error("Failed to initialize AutoNetworking system", error=str(e))
            raise

    async def get_system_status(self) -> TaxonomySystemStatus:
        """Get comprehensive system status"""
        try:
            # Check database
            async with self.db_manager.get_session() as session:
                # Query counts would go here
                total_users = 0  # Placeholder
                total_companies = 0  # Placeholder  
                total_jobs = 0  # Placeholder
            
            # Check vector store
            vector_stats = await self.vector_store.get_stats()
            
            return TaxonomySystemStatus(
                database_ready=True,
                vector_store_ready=self._initialized,
                matching_engine_ready=self._initialized,
                discovery_engine_ready=self._initialized,
                total_users=vector_stats.get("total_entities", {}).get("people", 0),
                total_companies=vector_stats.get("total_entities", {}).get("companies", 0),
                total_jobs=vector_stats.get("total_entities", {}).get("jobs", 0),
                system_health="healthy" if self._initialized else "initializing"
            )
            
        except Exception as e:
            logger.error("Error getting system status", error=str(e))
            return TaxonomySystemStatus(
                database_ready=False,
                vector_store_ready=False,
                matching_engine_ready=False,
                discovery_engine_ready=False,
                total_users=0,
                total_companies=0,
                total_jobs=0,
                system_health="error"
            )

    # ========================================================================
    # USER MANAGEMENT
    # ========================================================================
    
    async def create_enhanced_user(self, user_profile: EnhancedUserProfile) -> str:
        """Create a new enhanced user profile"""
        await self.initialize()
        
        # Save to database
        async with self.db_manager.get_session() as session:
            user_model = EnhancedUserModel.from_enhanced_profile(user_profile)
            session.add(user_model)
            await session.commit()
            
            user_id = str(user_model.user_id)
        
        # Add to vector store
        await self.vector_store.add_person(user_profile)
        
        logger.info(f"Created enhanced user profile: {user_profile.name}")
        return user_id

    async def update_user_profile(self, user_id: str, updates: Dict[str, Any]) -> None:
        """Update user profile and refresh embeddings"""
        await self.initialize()
        
        # Update database
        async with self.db_manager.get_session() as session:
            # Database update logic would go here
            pass
        
        # Update vector store
        # This would refresh the user's embedding
        logger.info(f"Updated user profile: {user_id}")

    async def get_user_profile(self, user_id: str) -> Optional[EnhancedUserProfile]:
        """Get enhanced user profile"""
        await self.initialize()
        
        # Check cache first
        if user_id in self.vector_store.person_cache:
            return self.vector_store.person_cache[user_id]
        
        # Query database
        async with self.db_manager.get_session() as session:
            # Database query logic would go here
            pass
        
        return None

    # ========================================================================
    # COMPANY MANAGEMENT
    # ========================================================================
    
    async def create_enhanced_company(self, company: EnhancedCompany) -> str:
        """Create a new enhanced company profile"""
        await self.initialize()
        
        # Save to database
        async with self.db_manager.get_session() as session:
            company_model = EnhancedCompanyModel.from_enhanced_company(company)
            session.add(company_model)
            await session.commit()
            
            company_id = str(company_model.company_id)
        
        # Add to vector store
        await self.vector_store.add_company(company)
        
        logger.info(f"Created enhanced company profile: {company.name}")
        return company_id

    # ========================================================================
    # JOB MANAGEMENT
    # ========================================================================
    
    async def create_enhanced_job(self, job: EnhancedJob, recruiter_id: Optional[str] = None) -> str:
        """Create a new enhanced job posting"""
        await self.initialize()
        
        # Save to database
        async with self.db_manager.get_session() as session:
            job_model = EnhancedJobModel.from_enhanced_job(job, recruiter_id)
            session.add(job_model)
            await session.commit()
            
            job_id = str(job_model.job_id)
        
        # Add to vector store
        await self.vector_store.add_job(job)
        
        logger.info(f"Created enhanced job posting: {job.title}")
        return job_id

    # ========================================================================
    # MATCHING SERVICES
    # ========================================================================
    
    async def find_people_to_network_with(
        self, 
        user_id: str, 
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 20
    ) -> List[EnhancedMatchResult]:
        """Find people for networking (Person↔Person matching)"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return []
        
        return await self.matching_engine.find_networking_matches(user, top_k, filters)

    async def find_relevant_jobs(
        self, 
        user_id: str, 
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 20
    ) -> List[EnhancedMatchResult]:
        """Find jobs matching user profile (Person↔Job matching)"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return []
        
        return await self.matching_engine.find_job_matches(user, top_k, filters)

    async def find_relevant_companies(
        self, 
        user_id: str, 
        filters: Optional[Dict[str, Any]] = None,
        top_k: int = 15
    ) -> List[EnhancedMatchResult]:
        """Find companies relevant to user (Person↔Company matching)"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return []
        
        return await self.matching_engine.find_company_matches(user, top_k, filters)

    async def find_talent_for_recruitment(
        self, 
        company_id: str, 
        job_requirements: Dict[str, Any],
        top_k: int = 25
    ) -> List[EnhancedMatchResult]:
        """Find talent for company recruitment (Company↔Talent matching)"""
        await self.initialize()
        
        # Get company profile
        company = self.vector_store.company_cache.get(company_id)
        if not company:
            return []
        
        return await self.matching_engine.find_talent_for_company(company, job_requirements, top_k)

    # ========================================================================
    # SPECIALIZED SERVICES
    # ========================================================================
    
    async def find_mentors(
        self, 
        user_id: str, 
        expertise_areas: List[str],
        top_k: int = 10
    ) -> List[EnhancedMatchResult]:
        """Find mentors for specific expertise areas"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return []
        
        return await self.mentorship_service.find_mentors(user, expertise_areas, top_k)

    async def find_career_transition_opportunities(
        self, 
        user_id: str, 
        target_role: str,
        target_industry: Optional[str] = None,
        top_k: int = 15
    ) -> Dict[str, List[EnhancedMatchResult]]:
        """Find career transition opportunities and role models"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return {}
        
        return await self.career_transition_service.find_transition_opportunities(
            user, target_role, target_industry, top_k
        )

    # ========================================================================
    # DISCOVERY AND EXPLORATION
    # ========================================================================
    
    async def generate_discovery_feed(
        self, 
        user_id: str,
        categories: Optional[List[str]] = None,
        top_k_per_category: int = 5
    ) -> Dict[str, List[EnhancedMatchResult]]:
        """Generate personalized discovery feed"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return {}
        
        # Convert string categories to enum
        category_enums = []
        if categories:
            for cat in categories:
                try:
                    category_enums.append(DiscoveryCategory(cat))
                except ValueError:
                    logger.warning(f"Unknown discovery category: {cat}")
        
        return await self.discovery_engine.generate_discovery_feed(
            user, category_enums, personalized=True, top_k_per_category=top_k_per_category
        )

    async def execute_semantic_search(
        self, 
        template_id: str, 
        parameters: Dict[str, str],
        user_id: Optional[str] = None,
        top_k: int = 20
    ) -> Dict[str, List[EnhancedMatchResult]]:
        """Execute semantic search using predefined templates"""
        await self.initialize()
        
        user_context = None
        if user_id:
            user_context = await self.get_user_profile(user_id)
        
        return await self.discovery_engine.execute_semantic_query(
            template_id, parameters, user_context, top_k
        )

    async def apply_discovery_filter(
        self, 
        filter_name: str,
        user_id: Optional[str] = None,
        additional_filters: Optional[Dict[str, Any]] = None,
        top_k: int = 20
    ) -> List[EnhancedMatchResult]:
        """Apply predefined discovery filter"""
        await self.initialize()
        
        user_context = None
        if user_id:
            user_context = await self.get_user_profile(user_id)
        
        return await self.discovery_engine.apply_discovery_filter(
            filter_name, user_context, additional_filters, top_k
        )

    # ========================================================================
    # BEHAVIORAL EMBEDDINGS
    # ========================================================================
    
    async def update_user_behavioral_data(
        self, 
        user_id: str,
        search_history: List[str],
        engagement_patterns: Dict[str, Any],
        feedback_data: List[Dict[str, Any]]
    ) -> None:
        """Update user's behavioral embedding data"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return
        
        await self.behavioral_engine.update_user_behavioral_embedding(
            user, search_history, engagement_patterns, feedback_data
        )

    async def get_behavioral_recommendations(
        self, 
        user_id: str,
        recommendation_type: str = "mixed",
        top_k: int = 15
    ) -> Dict[str, List[EnhancedMatchResult]]:
        """Get recommendations enhanced with behavioral patterns"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return {}
        
        return await self.matching_engine.get_behavioral_recommendations(
            user, recommendation_type, top_k
        )

    # ========================================================================
    # ANALYTICS AND INSIGHTS
    # ========================================================================
    
    async def get_user_analytics(self, user_id: str) -> Dict[str, Any]:
        """Get analytics and insights for a user"""
        await self.initialize()
        
        user = await self.get_user_profile(user_id)
        if not user:
            return {}
        
        # This would include:
        # - Profile completeness score
        # - Network growth metrics
        # - Engagement analytics
        # - Match quality scores
        # - Recommendation performance
        
        return {
            "profile_completeness": self._calculate_profile_completeness(user),
            "networking_potential": self._assess_networking_potential(user),
            "skill_demand": self._analyze_skill_demand(user),
            "career_trajectory": self._analyze_career_trajectory(user)
        }

    def _calculate_profile_completeness(self, user: EnhancedUserProfile) -> float:
        """Calculate profile completeness score"""
        factors = [
            bool(user.headline),
            bool(user.skills),
            bool(user.role_types),
            bool(user.functional_domain),
            bool(user.industry),
            bool(user.goals),
            bool(user.resume_text),
            bool(user.video_transcript),
            bool(user.certifications),
            bool(user.education)
        ]
        
        return sum(factors) / len(factors)

    def _assess_networking_potential(self, user: EnhancedUserProfile) -> Dict[str, Any]:
        """Assess user's networking potential"""
        return {
            "role_diversity": len(user.role_types),
            "skill_breadth": len(user.skills),
            "networking_intent": UserIntent.NETWORKING in user.intent,
            "mentoring_potential": UserIntent.MENTORING in user.intent or UserIntent.LEARNING in user.intent,
            "collaboration_readiness": UserIntent.COLLABORATING in user.intent
        }

    def _analyze_skill_demand(self, user: EnhancedUserProfile) -> Dict[str, Any]:
        """Analyze demand for user's skills in the market"""
        # This would analyze job postings and market trends
        return {
            "high_demand_skills": [],
            "emerging_skills": [],
            "skill_gaps": [],
            "market_score": 0.0
        }

    def _analyze_career_trajectory(self, user: EnhancedUserProfile) -> Dict[str, Any]:
        """Analyze user's career trajectory and opportunities"""
        return {
            "current_level": user.experience_level.value,
            "progression_opportunities": [],
            "transition_potential": [],
            "growth_score": 0.0
        }

    # ========================================================================
    # UTILITY METHODS
    # ========================================================================
    
    def get_taxonomy_info(self) -> Dict[str, Any]:
        """Get information about the taxonomy system"""
        return {
            "role_types": {
                "count": len(RoleType),
                "mapping": get_role_type_mapping(),
                "examples": [role.value for role in RoleType][:10]
            },
            "functional_domains": {
                "count": len(FunctionalDomain),
                "examples": get_functional_domain_examples(),
                "domains": [domain.value for domain in FunctionalDomain]
            },
            "company_types": [ctype.value for ctype in CompanyType],
            "job_types": [jtype.value for jtype in JobType],
            "discovery_filters": list(self.discovery_engine.discovery_filters.keys())[:10],
            "semantic_templates": list(self.discovery_engine.semantic_templates.keys())[:5]
        }

    async def create_sample_data(self) -> None:
        """Create sample data for testing and demonstration"""
        await self.initialize()
        
        # Create sample database data
        await create_sample_enhanced_data()
        
        # Create sample vector data
        # This would create sample users, companies, and jobs
        logger.info("Sample data created for taxonomy system")

    async def cleanup(self) -> None:
        """Cleanup system resources"""
        if self.db_manager:
            await self.db_manager.close()
        logger.info("AutoNetworking system cleaned up")


# ============================================================================
# GLOBAL SYSTEM INSTANCE
# ============================================================================

# Global system instance
queel_system = QueelAutoNetworkingSystem()


# ============================================================================
# CONVENIENCE FUNCTIONS FOR EASY INTEGRATION
# ============================================================================

async def initialize_queel_system(database_url: Optional[str] = None) -> QueelAutoNetworkingSystem:
    """Initialize the complete Queel AutoNetworking system"""
    global queel_system
    
    if database_url:
        queel_system = QueelAutoNetworkingSystem(database_url)
    
    await queel_system.initialize()
    return queel_system


async def create_user_profile(
    name: str,
    email: str,
    headline: str,
    role_types: List[str],
    skills: List[str],
    industry: str,
    **kwargs
) -> str:
    """Convenience function to create a user profile"""
    
    # Convert string role types to enums
    role_enums = []
    for role in role_types:
        try:
            role_enums.append(RoleType(role))
        except ValueError:
            logger.warning(f"Unknown role type: {role}")
    
    # Create enhanced user profile
    user_profile = EnhancedUserProfile(
        user_id="",  # Will be generated
        name=name,
        email=email,
        headline=headline,
        role_types=role_enums,
        skills=skills,
        industry=industry,
        **kwargs
    )
    
    return await queel_system.create_enhanced_user(user_profile)


async def find_networking_opportunities(
    user_id: str, 
    filter_type: Optional[str] = None,
    top_k: int = 20
) -> List[EnhancedMatchResult]:
    """Convenience function to find networking opportunities"""
    
    if filter_type:
        return await queel_system.apply_discovery_filter(
            filter_type, user_id, top_k=top_k
        )
    else:
        return await queel_system.find_people_to_network_with(user_id, top_k=top_k)


async def get_personalized_feed(
    user_id: str,
    categories: Optional[List[str]] = None
) -> Dict[str, List[EnhancedMatchResult]]:
    """Convenience function to get personalized discovery feed"""
    return await queel_system.generate_discovery_feed(user_id, categories)


# Export key classes and functions
__all__ = [
    # Main system class
    'QueelAutoNetworkingSystem', 'TaxonomySystemStatus',
    
    # Global instance
    'queel_system',
    
    # Convenience functions
    'initialize_queel_system', 'create_user_profile', 
    'find_networking_opportunities', 'get_personalized_feed',
    
    # All taxonomy components (re-exported for convenience)
    'EnhancedUserProfile', 'EnhancedCompany', 'EnhancedJob',
    'RoleType', 'FunctionalDomain', 'ExperienceLevel', 'WorkPreference', 'UserIntent',
    'CompanyType', 'CompanySize', 'FundingStage', 'JobType', 'SeniorityLevel',
    'EntityType', 'MatchResult', 'EnhancedMatchResult', 'MatchScore',
    'DiscoveryCategory', 'DiscoveryFilter', 'SemanticQueryTemplate'
]
