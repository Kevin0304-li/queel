"""
Enhanced AutoNetworking Matching Engine
Implements all core matching algorithms using the comprehensive taxonomy system
"""
from __future__ import annotations

import asyncio
import numpy as np
from typing import Dict, List, Tuple, Any, Optional, Union
from dataclasses import dataclass
from datetime import datetime, timedelta
import structlog

from .taxonomy import (
    EnhancedUserProfile, EnhancedCompany, EnhancedJob,
    RoleType, FunctionalDomain, ExperienceLevel, WorkPreference, UserIntent,
    CompanyType, CompanySize, JobType, SeniorityLevel
)
from .multi_entity_vector_store import MultiEntityVectorStore, MatchResult, EntityType, behavioral_engine
try:
    from .enhanced_database_schema import enhanced_db_manager, InteractionModel
except ImportError:
    enhanced_db_manager = None
    InteractionModel = None

logger = structlog.get_logger()


@dataclass
class MatchScore:
    """Comprehensive match scoring with detailed breakdown"""
    overall_score: float
    embedding_similarity: float
    taxonomy_alignment: float
    experience_match: float
    intent_compatibility: float
    behavioral_fit: float
    explanation: Dict[str, Any]
    confidence: float


@dataclass
class EnhancedMatchResult:
    """Enhanced match result with comprehensive scoring"""
    entity_id: str
    entity_type: EntityType
    entity_data: Union[EnhancedUserProfile, EnhancedCompany, EnhancedJob]
    match_score: MatchScore
    match_reasons: List[str]
    potential_connections: List[str]
    recommended_actions: List[str]


class AutoNetworkingMatchingEngine:
    """
    Core matching engine implementing all AutoNetworking algorithms
    Supports Person↔Person, Person↔Job, Person↔Company, Company↔Talent matching
    """
    
    def __init__(self, vector_store: MultiEntityVectorStore):
        self.vector_store = vector_store
        self.behavioral_engine = behavioral_engine
        
        # Matching weights for different scenarios
        self.matching_weights = {
            "person_to_person": {
                "embedding_similarity": 0.35,
                "taxonomy_alignment": 0.25,
                "experience_match": 0.15,
                "intent_compatibility": 0.15,
                "behavioral_fit": 0.10
            },
            "person_to_job": {
                "embedding_similarity": 0.30,
                "taxonomy_alignment": 0.30,
                "experience_match": 0.25,
                "intent_compatibility": 0.10,
                "behavioral_fit": 0.05
            },
            "person_to_company": {
                "embedding_similarity": 0.25,
                "taxonomy_alignment": 0.30,
                "experience_match": 0.20,
                "intent_compatibility": 0.20,
                "behavioral_fit": 0.05
            },
            "company_to_talent": {
                "embedding_similarity": 0.25,
                "taxonomy_alignment": 0.35,
                "experience_match": 0.30,
                "intent_compatibility": 0.10,
                "behavioral_fit": 0.00
            }
        }

    # ========================================================================
    # PERSON ↔ PERSON MATCHING (Network Intent)
    # ========================================================================
    
    async def find_networking_matches(
        self, 
        user: EnhancedUserProfile, 
        top_k: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[EnhancedMatchResult]:
        """
        Find people for networking based on professional compatibility
        Core AutoNetworking algorithm for person-to-person discovery
        """
        # Get initial vector-based candidates
        candidates = await self.vector_store.find_similar_people(
            user, top_k * 3, filters, include_video=True
        )
        
        enhanced_matches = []
        
        for candidate in candidates:
            if not candidate.entity_data:
                continue
                
            candidate_user = candidate.entity_data
            
            # Calculate comprehensive match score
            match_score = await self._calculate_person_to_person_score(user, candidate_user)
            
            # Generate match reasons and recommendations
            match_reasons = self._generate_person_match_reasons(user, candidate_user, match_score)
            recommended_actions = self._generate_networking_recommendations(user, candidate_user)
            potential_connections = self._identify_potential_connections(user, candidate_user)
            
            enhanced_match = EnhancedMatchResult(
                entity_id=candidate.entity_id,
                entity_type=EntityType.PERSON,
                entity_data=candidate_user,
                match_score=match_score,
                match_reasons=match_reasons,
                potential_connections=potential_connections,
                recommended_actions=recommended_actions
            )
            
            enhanced_matches.append(enhanced_match)
        
        # Sort by overall match score
        enhanced_matches.sort(key=lambda x: x.match_score.overall_score, reverse=True)
        return enhanced_matches[:top_k]

    async def _calculate_person_to_person_score(
        self, 
        user1: EnhancedUserProfile, 
        user2: EnhancedUserProfile
    ) -> MatchScore:
        """Calculate comprehensive person-to-person match score"""
        weights = self.matching_weights["person_to_person"]
        
        # 1. Embedding similarity (from vector search)
        embedding_similarity = await self._get_embedding_similarity(user1, user2, "person")
        
        # 2. Taxonomy alignment (roles, domains, industry)
        taxonomy_alignment = self._calculate_taxonomy_alignment(user1, user2)
        
        # 3. Experience match (complementary levels, years)
        experience_match = self._calculate_experience_compatibility(user1, user2)
        
        # 4. Intent compatibility (networking, mentoring, etc.)
        intent_compatibility = self._calculate_intent_compatibility(user1, user2)
        
        # 5. Behavioral fit (from interaction patterns)
        behavioral_fit = await self._calculate_behavioral_fit(user1, user2)
        
        # Calculate weighted overall score
        overall_score = (
            embedding_similarity * weights["embedding_similarity"] +
            taxonomy_alignment * weights["taxonomy_alignment"] +
            experience_match * weights["experience_match"] +
            intent_compatibility * weights["intent_compatibility"] +
            behavioral_fit * weights["behavioral_fit"]
        )
        
        # Calculate confidence based on data completeness
        confidence = self._calculate_match_confidence(user1, user2)
        
        return MatchScore(
            overall_score=overall_score,
            embedding_similarity=embedding_similarity,
            taxonomy_alignment=taxonomy_alignment,
            experience_match=experience_match,
            intent_compatibility=intent_compatibility,
            behavioral_fit=behavioral_fit,
            explanation={
                "primary_alignment": self._get_primary_alignment_reason(user1, user2),
                "complementary_skills": self._find_complementary_skills(user1, user2),
                "shared_interests": self._find_shared_interests(user1, user2),
                "networking_potential": self._assess_networking_potential(user1, user2)
            },
            confidence=confidence
        )

    # ========================================================================
    # PERSON ↔ JOB MATCHING (Employment Intent)
    # ========================================================================
    
    async def find_job_matches(
        self, 
        user: EnhancedUserProfile, 
        top_k: int = 20,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[EnhancedMatchResult]:
        """
        Find jobs matching user profile and career goals
        Core algorithm for person-to-job matching
        """
        # Get job candidates from vector store
        candidates = await self.vector_store.find_jobs_for_person(
            user, top_k * 2, filters
        )
        
        enhanced_matches = []
        
        for candidate in candidates:
            if not candidate.entity_data:
                continue
                
            job = candidate.entity_data
            
            # Calculate comprehensive job fit score
            match_score = await self._calculate_person_to_job_score(user, job)
            
            # Generate match reasons and recommendations
            match_reasons = self._generate_job_match_reasons(user, job, match_score)
            recommended_actions = self._generate_job_application_recommendations(user, job)
            potential_connections = await self._find_job_connections(user, job)
            
            enhanced_match = EnhancedMatchResult(
                entity_id=candidate.entity_id,
                entity_type=EntityType.JOB,
                entity_data=job,
                match_score=match_score,
                match_reasons=match_reasons,
                potential_connections=potential_connections,
                recommended_actions=recommended_actions
            )
            
            enhanced_matches.append(enhanced_match)
        
        # Sort by overall match score
        enhanced_matches.sort(key=lambda x: x.match_score.overall_score, reverse=True)
        return enhanced_matches[:top_k]

    async def _calculate_person_to_job_score(
        self, 
        user: EnhancedUserProfile, 
        job: EnhancedJob
    ) -> MatchScore:
        """Calculate comprehensive person-to-job match score"""
        weights = self.matching_weights["person_to_job"]
        
        # 1. Embedding similarity
        embedding_similarity = await self._get_embedding_similarity(user, job, "job")
        
        # 2. Taxonomy alignment (functional domain, industry)
        taxonomy_alignment = self._calculate_job_taxonomy_alignment(user, job)
        
        # 3. Experience match (level, years, skills)
        experience_match = self._calculate_job_experience_match(user, job)
        
        # 4. Intent compatibility (job seeking, career goals)
        intent_compatibility = self._calculate_job_intent_compatibility(user, job)
        
        # 5. Behavioral fit (minimal for job matching)
        behavioral_fit = 0.5  # Neutral for job matching
        
        # Calculate weighted overall score
        overall_score = (
            embedding_similarity * weights["embedding_similarity"] +
            taxonomy_alignment * weights["taxonomy_alignment"] +
            experience_match * weights["experience_match"] +
            intent_compatibility * weights["intent_compatibility"] +
            behavioral_fit * weights["behavioral_fit"]
        )
        
        confidence = self._calculate_job_match_confidence(user, job)
        
        return MatchScore(
            overall_score=overall_score,
            embedding_similarity=embedding_similarity,
            taxonomy_alignment=taxonomy_alignment,
            experience_match=experience_match,
            intent_compatibility=intent_compatibility,
            behavioral_fit=behavioral_fit,
            explanation={
                "skill_match_percentage": self._calculate_skill_match_percentage(user, job),
                "experience_fit": self._assess_experience_fit(user, job),
                "career_progression": self._assess_career_progression(user, job),
                "compensation_alignment": self._assess_compensation_alignment(user, job)
            },
            confidence=confidence
        )

    # ========================================================================
    # PERSON ↔ COMPANY MATCHING (Business/Collaboration Intent)
    # ========================================================================
    
    async def find_company_matches(
        self, 
        user: EnhancedUserProfile, 
        top_k: int = 15,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[EnhancedMatchResult]:
        """
        Find companies relevant to user for collaboration, employment, or business
        """
        # Get company candidates
        candidates = await self.vector_store.find_companies_for_person(
            user, top_k * 2, filters
        )
        
        enhanced_matches = []
        
        for candidate in candidates:
            if not candidate.entity_data:
                continue
                
            company = candidate.entity_data
            
            # Calculate company match score
            match_score = await self._calculate_person_to_company_score(user, company)
            
            # Generate insights
            match_reasons = self._generate_company_match_reasons(user, company, match_score)
            recommended_actions = self._generate_company_engagement_recommendations(user, company)
            potential_connections = await self._find_company_connections(user, company)
            
            enhanced_match = EnhancedMatchResult(
                entity_id=candidate.entity_id,
                entity_type=EntityType.COMPANY,
                entity_data=company,
                match_score=match_score,
                match_reasons=match_reasons,
                potential_connections=potential_connections,
                recommended_actions=recommended_actions
            )
            
            enhanced_matches.append(enhanced_match)
        
        enhanced_matches.sort(key=lambda x: x.match_score.overall_score, reverse=True)
        return enhanced_matches[:top_k]

    async def _calculate_person_to_company_score(
        self, 
        user: EnhancedUserProfile, 
        company: EnhancedCompany
    ) -> MatchScore:
        """Calculate person-to-company match score"""
        weights = self.matching_weights["person_to_company"]
        
        # 1. Embedding similarity
        embedding_similarity = await self._get_embedding_similarity(user, company, "company")
        
        # 2. Taxonomy alignment (industry, company type vs user roles)
        taxonomy_alignment = self._calculate_company_taxonomy_alignment(user, company)
        
        # 3. Experience match (user skills vs company needs)
        experience_match = self._calculate_company_experience_match(user, company)
        
        # 4. Intent compatibility (user intent vs company hiring/collaboration)
        intent_compatibility = self._calculate_company_intent_compatibility(user, company)
        
        # 5. Behavioral fit
        behavioral_fit = 0.5  # Neutral for company matching
        
        overall_score = (
            embedding_similarity * weights["embedding_similarity"] +
            taxonomy_alignment * weights["taxonomy_alignment"] +
            experience_match * weights["experience_match"] +
            intent_compatibility * weights["intent_compatibility"] +
            behavioral_fit * weights["behavioral_fit"]
        )
        
        confidence = self._calculate_company_match_confidence(user, company)
        
        return MatchScore(
            overall_score=overall_score,
            embedding_similarity=embedding_similarity,
            taxonomy_alignment=taxonomy_alignment,
            experience_match=experience_match,
            intent_compatibility=intent_compatibility,
            behavioral_fit=behavioral_fit,
            explanation={
                "industry_alignment": user.industry == company.industry,
                "culture_fit": self._assess_culture_fit(user, company),
                "growth_opportunity": self._assess_growth_opportunity(user, company),
                "collaboration_potential": self._assess_collaboration_potential(user, company)
            },
            confidence=confidence
        )

    # ========================================================================
    # COMPANY ↔ TALENT MATCHING (Recruitment Intent)
    # ========================================================================
    
    async def find_talent_for_company(
        self, 
        company: EnhancedCompany, 
        job_requirements: Dict[str, Any], 
        top_k: int = 25
    ) -> List[EnhancedMatchResult]:
        """
        Find talent pool for company recruitment
        Core algorithm for company-to-talent matching
        """
        # Use the multi-entity store's talent finding capability
        candidates = await self.vector_store.find_talent_for_company(
            company, job_requirements, top_k * 2
        )
        
        enhanced_matches = []
        
        for candidate in candidates:
            if not candidate.entity_data:
                continue
                
            user = candidate.entity_data
            
            # Calculate detailed recruitment score
            match_score = await self._calculate_company_to_talent_score(
                company, user, job_requirements
            )
            
            # Generate recruitment insights
            match_reasons = self._generate_talent_match_reasons(company, user, job_requirements)
            recommended_actions = self._generate_recruitment_recommendations(company, user, job_requirements)
            potential_connections = await self._find_talent_connections(company, user)
            
            enhanced_match = EnhancedMatchResult(
                entity_id=candidate.entity_id,
                entity_type=EntityType.PERSON,
                entity_data=user,
                match_score=match_score,
                match_reasons=match_reasons,
                potential_connections=potential_connections,
                recommended_actions=recommended_actions
            )
            
            enhanced_matches.append(enhanced_match)
        
        enhanced_matches.sort(key=lambda x: x.match_score.overall_score, reverse=True)
        return enhanced_matches[:top_k]

    async def _calculate_company_to_talent_score(
        self, 
        company: EnhancedCompany, 
        user: EnhancedUserProfile, 
        job_requirements: Dict[str, Any]
    ) -> MatchScore:
        """Calculate company-to-talent recruitment score"""
        weights = self.matching_weights["company_to_talent"]
        
        # 1. Embedding similarity (from vector search)
        embedding_similarity = await self._get_embedding_similarity(company, user, "talent")
        
        # 2. Taxonomy alignment (job requirements vs user profile)
        taxonomy_alignment = self._calculate_talent_taxonomy_alignment(user, job_requirements)
        
        # 3. Experience match (critical for recruitment)
        experience_match = self._calculate_talent_experience_match(user, job_requirements)
        
        # 4. Intent compatibility (user open to work, seeking roles)
        intent_compatibility = self._calculate_talent_intent_compatibility(user, job_requirements)
        
        # 5. Behavioral fit (not used for recruitment)
        behavioral_fit = 0.0
        
        overall_score = (
            embedding_similarity * weights["embedding_similarity"] +
            taxonomy_alignment * weights["taxonomy_alignment"] +
            experience_match * weights["experience_match"] +
            intent_compatibility * weights["intent_compatibility"]
        )
        
        confidence = self._calculate_talent_match_confidence(user, job_requirements)
        
        return MatchScore(
            overall_score=overall_score,
            embedding_similarity=embedding_similarity,
            taxonomy_alignment=taxonomy_alignment,
            experience_match=experience_match,
            intent_compatibility=intent_compatibility,
            behavioral_fit=behavioral_fit,
            explanation={
                "skill_coverage": self._calculate_skill_coverage(user, job_requirements),
                "experience_level_fit": self._assess_experience_level_fit(user, job_requirements),
                "availability_match": self._assess_availability_match(user, job_requirements),
                "compensation_fit": self._assess_compensation_fit(user, job_requirements)
            },
            confidence=confidence
        )

    # ========================================================================
    # BEHAVIORAL EMBEDDINGS INTEGRATION
    # ========================================================================
    
    async def get_behavioral_recommendations(
        self, 
        user: EnhancedUserProfile, 
        recommendation_type: str = "mixed",
        top_k: int = 15
    ) -> Dict[str, List[EnhancedMatchResult]]:
        """
        Get recommendations enhanced with behavioral patterns
        Moves from profile-based to behavioral-contextual matching
        """
        recommendations = {}
        
        if recommendation_type in ["mixed", "people"]:
            # Behavioral person recommendations
            behavioral_people = await self.behavioral_engine.get_behavioral_recommendations(
                user, EntityType.PERSON, top_k
            )
            
            # Convert to enhanced matches
            enhanced_people = []
            for match in behavioral_people:
                if match.entity_data:
                    score = await self._calculate_person_to_person_score(user, match.entity_data)
                    enhanced_people.append(EnhancedMatchResult(
                        entity_id=match.entity_id,
                        entity_type=match.entity_type,
                        entity_data=match.entity_data,
                        match_score=score,
                        match_reasons=["Behavioral pattern match", "Similar engagement preferences"],
                        potential_connections=[],
                        recommended_actions=["Connect and network", "Share insights"]
                    ))
            
            recommendations["people"] = enhanced_people
        
        if recommendation_type in ["mixed", "jobs"]:
            # Behavioral job recommendations
            behavioral_jobs = await self.behavioral_engine.get_behavioral_recommendations(
                user, EntityType.JOB, top_k
            )
            
            enhanced_jobs = []
            for match in behavioral_jobs:
                if match.entity_data:
                    score = await self._calculate_person_to_job_score(user, match.entity_data)
                    enhanced_jobs.append(EnhancedMatchResult(
                        entity_id=match.entity_id,
                        entity_type=match.entity_type,
                        entity_data=match.entity_data,
                        match_score=score,
                        match_reasons=["Behavioral preference match", "Similar role interests"],
                        potential_connections=[],
                        recommended_actions=["Review job details", "Apply if interested"]
                    ))
            
            recommendations["jobs"] = enhanced_jobs
        
        if recommendation_type in ["mixed", "companies"]:
            # Behavioral company recommendations
            behavioral_companies = await self.behavioral_engine.get_behavioral_recommendations(
                user, EntityType.COMPANY, top_k
            )
            
            enhanced_companies = []
            for match in behavioral_companies:
                if match.entity_data:
                    score = await self._calculate_person_to_company_score(user, match.entity_data)
                    enhanced_companies.append(EnhancedMatchResult(
                        entity_id=match.entity_id,
                        entity_type=match.entity_type,
                        entity_data=match.entity_data,
                        match_score=score,
                        match_reasons=["Behavioral interest match", "Similar company preferences"],
                        potential_connections=[],
                        recommended_actions=["Explore company", "Check open positions"]
                    ))
            
            recommendations["companies"] = enhanced_companies
        
        return recommendations

    # ========================================================================
    # UTILITY METHODS FOR SCORING CALCULATIONS
    # ========================================================================
    
    async def _get_embedding_similarity(
        self, 
        entity1: Union[EnhancedUserProfile, EnhancedCompany, EnhancedJob], 
        entity2: Union[EnhancedUserProfile, EnhancedCompany, EnhancedJob],
        context: str
    ) -> float:
        """Get embedding similarity between two entities"""
        # This would use the actual embeddings from the vector store
        # For now, return a placeholder based on shared attributes
        
        if isinstance(entity1, EnhancedUserProfile) and isinstance(entity2, EnhancedUserProfile):
            # Person-to-person similarity
            shared_skills = set(entity1.skills).intersection(set(entity2.skills))
            skill_similarity = len(shared_skills) / max(len(entity1.skills), len(entity2.skills), 1)
            
            industry_match = 1.0 if entity1.industry == entity2.industry else 0.3
            domain_match = 1.0 if entity1.functional_domain == entity2.functional_domain else 0.2
            
            return min(1.0, (skill_similarity * 0.5) + (industry_match * 0.3) + (domain_match * 0.2))
        
        elif isinstance(entity1, EnhancedUserProfile) and isinstance(entity2, EnhancedJob):
            # Person-to-job similarity
            user_skills = set(entity1.skills)
            required_skills = set(entity2.skills_required)
            preferred_skills = set(entity2.skills_preferred)
            
            required_match = len(user_skills.intersection(required_skills)) / max(len(required_skills), 1)
            preferred_match = len(user_skills.intersection(preferred_skills)) / max(len(preferred_skills), 1)
            
            domain_match = 1.0 if entity1.functional_domain == entity2.functional_domain else 0.0
            
            return min(1.0, (required_match * 0.6) + (preferred_match * 0.2) + (domain_match * 0.2))
        
        else:
            # Default similarity
            return 0.5

    def _calculate_taxonomy_alignment(self, user1: EnhancedUserProfile, user2: EnhancedUserProfile) -> float:
        """Calculate taxonomy-based alignment between two users"""
        score = 0.0
        factors = 0
        
        # Role type overlap
        role1_set = set([role.value for role in user1.role_types])
        role2_set = set([role.value for role in user2.role_types])
        if role1_set and role2_set:
            role_overlap = len(role1_set.intersection(role2_set)) / len(role1_set.union(role2_set))
            score += role_overlap * 0.4
            factors += 0.4
        
        # Functional domain alignment
        if user1.functional_domain and user2.functional_domain:
            domain_match = 1.0 if user1.functional_domain == user2.functional_domain else 0.2
            score += domain_match * 0.3
            factors += 0.3
        
        # Industry alignment
        if user1.industry and user2.industry:
            industry_match = 1.0 if user1.industry == user2.industry else 0.1
            score += industry_match * 0.3
            factors += 0.3
        
        return score / factors if factors > 0 else 0.5

    def _calculate_experience_compatibility(self, user1: EnhancedUserProfile, user2: EnhancedUserProfile) -> float:
        """Calculate experience level compatibility for networking"""
        # Complementary experience levels work well for mentoring
        level_mapping = {"junior": 1, "mid": 2, "senior": 3, "executive": 4}
        
        level1 = level_mapping.get(user1.experience_level.value, 2)
        level2 = level_mapping.get(user2.experience_level.value, 2)
        
        # Same level: good for peer networking
        if level1 == level2:
            return 0.8
        
        # One level difference: good for mentoring
        elif abs(level1 - level2) == 1:
            return 0.9
        
        # Two levels difference: still valuable
        elif abs(level1 - level2) == 2:
            return 0.6
        
        # Large gap: less compatible
        else:
            return 0.3

    def _calculate_intent_compatibility(self, user1: EnhancedUserProfile, user2: EnhancedUserProfile) -> float:
        """Calculate intent compatibility for networking"""
        intent1 = set([i.value for i in user1.intent])
        intent2 = set([i.value for i in user2.intent])
        
        # Complementary intents
        complementary_pairs = [
            ("mentoring", "learning"),
            ("hiring", "job_seeking"),
            ("investing", "funding_seeking"),
            ("networking", "networking")
        ]
        
        compatibility_score = 0.0
        
        for intent_a, intent_b in complementary_pairs:
            if (intent_a in intent1 and intent_b in intent2) or (intent_b in intent1 and intent_a in intent2):
                compatibility_score += 0.3
        
        # Shared intents
        shared_intents = intent1.intersection(intent2)
        compatibility_score += len(shared_intents) * 0.2
        
        return min(1.0, compatibility_score)

    async def _calculate_behavioral_fit(self, user1: EnhancedUserProfile, user2: EnhancedUserProfile) -> float:
        """Calculate behavioral compatibility based on interaction patterns"""
        # This would analyze actual behavioral data
        # For now, return a score based on available behavioral indicators
        
        score = 0.5  # Neutral baseline
        
        # Check engagement patterns similarity
        if user1.engagement_patterns and user2.engagement_patterns:
            # Compare active hours, preferred content types, etc.
            # This is a placeholder for actual behavioral analysis
            score = 0.6
        
        return score

    def _calculate_match_confidence(self, user1: EnhancedUserProfile, user2: EnhancedUserProfile) -> float:
        """Calculate confidence in match based on data completeness"""
        data_factors = []
        
        # Profile completeness factors
        data_factors.append(1.0 if user1.skills and user2.skills else 0.3)
        data_factors.append(1.0 if user1.role_types and user2.role_types else 0.4)
        data_factors.append(1.0 if user1.functional_domain and user2.functional_domain else 0.5)
        data_factors.append(1.0 if user1.video_transcript and user2.video_transcript else 0.7)
        data_factors.append(1.0 if user1.resume_text and user2.resume_text else 0.8)
        
        return sum(data_factors) / len(data_factors)

    # Additional utility methods for other matching scenarios...
    
    def _generate_person_match_reasons(
        self, 
        user1: EnhancedUserProfile, 
        user2: EnhancedUserProfile, 
        match_score: MatchScore
    ) -> List[str]:
        """Generate human-readable reasons for person-to-person match"""
        reasons = []
        
        if match_score.taxonomy_alignment > 0.7:
            shared_domains = []
            if user1.functional_domain == user2.functional_domain:
                shared_domains.append(user1.functional_domain.value.replace("_", " ").title())
            if user1.industry == user2.industry:
                shared_domains.append(f"{user1.industry} industry")
            
            if shared_domains:
                reasons.append(f"Both work in {' and '.join(shared_domains)}")
        
        if match_score.experience_match > 0.8:
            level_diff = abs(
                ["junior", "mid", "senior", "executive"].index(user1.experience_level.value) -
                ["junior", "mid", "senior", "executive"].index(user2.experience_level.value)
            )
            if level_diff == 0:
                reasons.append("Similar experience levels for peer networking")
            elif level_diff == 1:
                reasons.append("Complementary experience levels for mentoring")
        
        # Skill overlap
        shared_skills = set(user1.skills).intersection(set(user2.skills))
        if len(shared_skills) >= 3:
            reasons.append(f"Share {len(shared_skills)} key skills: {', '.join(list(shared_skills)[:3])}")
        
        return reasons[:3]  # Limit to top 3 reasons

    def _generate_networking_recommendations(
        self, 
        user1: EnhancedUserProfile, 
        user2: EnhancedUserProfile
    ) -> List[str]:
        """Generate actionable networking recommendations"""
        recommendations = []
        
        # Intent-based recommendations
        if UserIntent.MENTORING in user1.intent and UserIntent.LEARNING in user2.intent:
            recommendations.append("Offer mentoring in your expertise areas")
        elif UserIntent.LEARNING in user1.intent and UserIntent.MENTORING in user2.intent:
            recommendations.append("Request mentoring in their expertise areas")
        
        if UserIntent.NETWORKING in user1.intent and UserIntent.NETWORKING in user2.intent:
            recommendations.append("Connect for mutual professional networking")
        
        if UserIntent.COLLABORATING in user1.intent or UserIntent.COLLABORATING in user2.intent:
            recommendations.append("Explore collaboration opportunities")
        
        # Default recommendations
        if not recommendations:
            recommendations.append("Send a personalized connection request")
            recommendations.append("Share relevant industry insights")
        
        return recommendations[:3]

    def _identify_potential_connections(
        self, 
        user1: EnhancedUserProfile, 
        user2: EnhancedUserProfile
    ) -> List[str]:
        """Identify mutual connections or networking opportunities"""
        # This would query the database for mutual connections
        # For now, return placeholder suggestions
        
        connections = []
        
        if user1.industry == user2.industry:
            connections.append(f"Industry professionals in {user1.industry}")
        
        shared_skills = set(user1.skills).intersection(set(user2.skills))
        if shared_skills:
            connections.append(f"Experts in {list(shared_skills)[0]}")
        
        return connections[:2]

    # Additional methods for job, company, and talent matching would follow similar patterns...


# Global matching engine instance
matching_engine = AutoNetworkingMatchingEngine(
    vector_store=None  # Will be initialized when vector store is ready
)


# ============================================================================
# SPECIALIZED MATCHING SERVICES
# ============================================================================

class MentorshipMatchingService:
    """Specialized service for mentor-mentee matching"""
    
    def __init__(self, matching_engine: AutoNetworkingMatchingEngine):
        self.matching_engine = matching_engine
    
    async def find_mentors(
        self, 
        mentee: EnhancedUserProfile, 
        expertise_areas: List[str],
        top_k: int = 10
    ) -> List[EnhancedMatchResult]:
        """Find mentors for a specific user in specific expertise areas"""
        
        # Create filters for mentor search
        filters = {
            "intent": [UserIntent.MENTORING.value],
            "experience_level": [ExperienceLevel.SENIOR.value, ExperienceLevel.EXECUTIVE.value],
            "skills": expertise_areas
        }
        
        # Find networking matches with mentor focus
        matches = await self.matching_engine.find_networking_matches(
            mentee, top_k * 2, filters
        )
        
        # Filter and re-rank for mentorship potential
        mentor_matches = []
        for match in matches:
            if match.entity_data and UserIntent.MENTORING in match.entity_data.intent:
                # Boost score for mentorship compatibility
                if match.match_score.experience_match > 0.7:
                    match.match_score.overall_score *= 1.2
                
                match.recommended_actions = [
                    "Request mentorship in specific areas",
                    "Share your learning goals",
                    "Propose regular check-ins"
                ]
                
                mentor_matches.append(match)
        
        return mentor_matches[:top_k]


class CareerTransitionService:
    """Service for career transition and role change recommendations"""
    
    def __init__(self, matching_engine: AutoNetworkingMatchingEngine):
        self.matching_engine = matching_engine
    
    async def find_transition_opportunities(
        self, 
        user: EnhancedUserProfile, 
        target_role: str,
        target_industry: Optional[str] = None,
        top_k: int = 15
    ) -> Dict[str, List[EnhancedMatchResult]]:
        """Find opportunities for career transition"""
        
        results = {}
        
        # Find people who made similar transitions
        transition_filters = {
            "role_types": [target_role],
            "industry": [target_industry] if target_industry else None
        }
        
        role_models = await self.matching_engine.find_networking_matches(
            user, top_k, transition_filters
        )
        results["role_models"] = role_models
        
        # Find relevant jobs in target area
        job_filters = {
            "functional_domain": [target_role] if target_role in [d.value for d in FunctionalDomain] else None,
            "industry": [target_industry] if target_industry else None,
            "seniority_level": [user.experience_level.value]
        }
        
        transition_jobs = await self.matching_engine.find_job_matches(
            user, top_k, job_filters
        )
        results["transition_jobs"] = transition_jobs
        
        # Find companies in target space
        company_filters = {
            "industry": [target_industry] if target_industry else None,
            "is_hiring": True
        }
        
        target_companies = await self.matching_engine.find_company_matches(
            user, top_k, company_filters
        )
        results["target_companies"] = target_companies
        
        return results


# Export key classes and services
__all__ = [
    'AutoNetworkingMatchingEngine', 'MatchScore', 'EnhancedMatchResult',
    'MentorshipMatchingService', 'CareerTransitionService',
    'matching_engine'
]
