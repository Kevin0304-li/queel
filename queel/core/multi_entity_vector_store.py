"""
Multi-Entity Vector Store for Cross-Entity Matching
Supports Person↔Person, Person↔Job, Person↔Company, Company↔Talent matching
"""
from __future__ import annotations

import asyncio
import numpy as np
from typing import Dict, List, Tuple, Any, Optional, Union
from enum import Enum
from dataclasses import dataclass
import structlog

from .taxonomy import EnhancedUserProfile, EnhancedCompany, EnhancedJob
from .embeddings import get_embedding_model
from .vector_store_qdrant import HybridVectorStore, VectorItem

logger = structlog.get_logger()


class EntityType(Enum):
    """Entity types for multi-entity vector store"""
    PERSON = "person"
    COMPANY = "company" 
    JOB = "job"


@dataclass
class MatchResult:
    """Result from vector matching operation"""
    entity_id: str
    entity_type: EntityType
    similarity_score: float
    metadata: Dict[str, Any]
    entity_data: Optional[Union[EnhancedUserProfile, EnhancedCompany, EnhancedJob]] = None


class MultiEntityVectorStore:
    """
    Vector store that handles multiple entity types in the same latent space
    Core of the AutoNetworking intelligence system
    """
    
    def __init__(self, dimension: int = 384, use_production: bool = True):
        self.dimension = dimension
        self.embedding_model = get_embedding_model(use_production)
        
        # Separate vector stores for each entity type
        self.person_store = HybridVectorStore(dimension)
        self.company_store = HybridVectorStore(dimension) 
        self.job_store = HybridVectorStore(dimension)
        
        # In-memory entity data cache
        self.person_cache: Dict[str, EnhancedUserProfile] = {}
        self.company_cache: Dict[str, EnhancedCompany] = {}
        self.job_cache: Dict[str, EnhancedJob] = {}
        
        self._initialized = False

    async def initialize(self) -> None:
        """Initialize all vector stores"""
        if self._initialized:
            return
            
        await asyncio.gather(
            self.person_store.initialize(),
            self.company_store.initialize(),
            self.job_store.initialize()
        )
        
        self._initialized = True
        logger.info("Multi-entity vector store initialized")

    # ========================================================================
    # PERSON OPERATIONS
    # ========================================================================
    
    async def add_person(self, user: EnhancedUserProfile, include_video: bool = True, include_resume: bool = True) -> None:
        """Add person to vector store with enhanced embedding"""
        await self.initialize()
        
        # Generate embedding from comprehensive text representation
        text = user.to_embedding_text(include_video=include_video, include_resume=include_resume)
        vector = self.embedding_model.embed_text(text)
        metadata = user.get_embedding_metadata()
        
        # Store vector and cache entity
        await self.person_store.upsert(user.user_id, vector, metadata)
        self.person_cache[user.user_id] = user
        
        logger.debug(f"Added person to vector store: {user.name}")

    async def search_people(
        self, 
        query_vector: List[float], 
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[MatchResult]:
        """Search for similar people"""
        await self.initialize()
        
        results = await self.person_store.search(query_vector, top_k, filters)
        
        match_results = []
        for user_id, score, metadata in results:
            entity_data = self.person_cache.get(user_id)
            match_results.append(MatchResult(
                entity_id=user_id,
                entity_type=EntityType.PERSON,
                similarity_score=score,
                metadata=metadata,
                entity_data=entity_data
            ))
        
        return match_results

    async def find_similar_people(
        self, 
        target_user: EnhancedUserProfile, 
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None,
        include_video: bool = True
    ) -> List[MatchResult]:
        """Find people similar to target user (Person↔Person matching)"""
        text = target_user.to_embedding_text(include_video=include_video)
        query_vector = self.embedding_model.embed_text(text)
        
        # Add filter to exclude self
        if filters is None:
            filters = {}
        filters["user_id"] = {"$ne": target_user.user_id}
        
        return await self.search_people(query_vector, top_k, filters)

    # ========================================================================
    # COMPANY OPERATIONS  
    # ========================================================================
    
    async def add_company(self, company: EnhancedCompany) -> None:
        """Add company to vector store"""
        await self.initialize()
        
        text = company.to_embedding_text()
        vector = self.embedding_model.embed_text(text)
        metadata = company.get_embedding_metadata()
        
        await self.company_store.upsert(company.company_id, vector, metadata)
        self.company_cache[company.company_id] = company
        
        logger.debug(f"Added company to vector store: {company.name}")

    async def search_companies(
        self, 
        query_vector: List[float], 
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[MatchResult]:
        """Search for similar companies"""
        await self.initialize()
        
        results = await self.company_store.search(query_vector, top_k, filters)
        
        match_results = []
        for company_id, score, metadata in results:
            entity_data = self.company_cache.get(company_id)
            match_results.append(MatchResult(
                entity_id=company_id,
                entity_type=EntityType.COMPANY,
                similarity_score=score,
                metadata=metadata,
                entity_data=entity_data
            ))
        
        return match_results

    async def find_companies_for_person(
        self, 
        user: EnhancedUserProfile, 
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[MatchResult]:
        """Find companies relevant to user (Person↔Company matching)"""
        # Create query focused on user's industry, intent, and skills
        query_parts = []
        
        if user.industry:
            query_parts.append(f"Industry: {user.industry}")
        
        if user.intent:
            intent_text = ", ".join([i.value.replace("_", " ") for i in user.intent])
            query_parts.append(f"Intent: {intent_text}")
        
        if user.skills:
            query_parts.append(f"Skills: {', '.join(user.skills[:10])}")
        
        if user.role_types:
            roles = ", ".join([r.value.replace("_", " ") for r in user.role_types])
            query_parts.append(f"Roles: {roles}")
        
        query_text = " | ".join(query_parts)
        query_vector = self.embedding_model.embed_text(query_text)
        
        return await self.search_companies(query_vector, top_k, filters)

    # ========================================================================
    # JOB OPERATIONS
    # ========================================================================
    
    async def add_job(self, job: EnhancedJob) -> None:
        """Add job to vector store"""
        await self.initialize()
        
        text = job.to_embedding_text()
        vector = self.embedding_model.embed_text(text)
        metadata = job.get_embedding_metadata()
        
        await self.job_store.upsert(job.job_id, vector, metadata)
        self.job_cache[job.job_id] = job
        
        logger.debug(f"Added job to vector store: {job.title}")

    async def search_jobs(
        self, 
        query_vector: List[float], 
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[MatchResult]:
        """Search for similar jobs"""
        await self.initialize()
        
        results = await self.job_store.search(query_vector, top_k, filters)
        
        match_results = []
        for job_id, score, metadata in results:
            entity_data = self.job_cache.get(job_id)
            match_results.append(MatchResult(
                entity_id=job_id,
                entity_type=EntityType.JOB,
                similarity_score=score,
                metadata=metadata,
                entity_data=entity_data
            ))
        
        return match_results

    async def find_jobs_for_person(
        self, 
        user: EnhancedUserProfile, 
        top_k: int = 10,
        filters: Optional[Dict[str, Any]] = None
    ) -> List[MatchResult]:
        """Find jobs matching user profile (Person↔Job matching)"""
        # Create job-focused query from user profile
        query_parts = []
        
        if user.skills:
            query_parts.append(f"Skills: {', '.join(user.skills)}")
        
        if user.functional_domain:
            query_parts.append(f"Domain: {user.functional_domain.value.replace('_', ' ')}")
        
        if user.industry:
            query_parts.append(f"Industry: {user.industry}")
        
        query_parts.append(f"Experience level: {user.experience_level.value}")
        query_parts.append(f"Experience years: {user.experience_years}")
        
        if user.work_preference:
            query_parts.append(f"Work preference: {user.work_preference.value}")
        
        if user.location:
            query_parts.append(f"Location: {user.location}")
        
        # Add intent-based context
        if UserIntent.JOB_SEEKING in user.intent:
            query_parts.append("Seeking employment opportunities")
        
        query_text = " | ".join(query_parts)
        query_vector = self.embedding_model.embed_text(query_text)
        
        # Add basic filters
        if filters is None:
            filters = {}
        if user.is_open_to_work:
            filters["is_active"] = True
        
        return await self.search_jobs(query_vector, top_k, filters)

    # ========================================================================
    # CROSS-ENTITY SEARCH
    # ========================================================================
    
    async def cross_entity_search(
        self, 
        query_text: str, 
        entity_types: List[EntityType], 
        top_k: int = 10,
        filters: Optional[Dict[str, Dict[str, Any]]] = None
    ) -> List[MatchResult]:
        """Search across multiple entity types simultaneously"""
        await self.initialize()
        
        query_vector = self.embedding_model.embed_text(query_text)
        results = []
        
        # Search each requested entity type
        search_tasks = []
        
        if EntityType.PERSON in entity_types:
            person_filters = filters.get("person") if filters else None
            search_tasks.append(self.search_people(query_vector, top_k, person_filters))
        
        if EntityType.COMPANY in entity_types:
            company_filters = filters.get("company") if filters else None
            search_tasks.append(self.search_companies(query_vector, top_k, company_filters))
        
        if EntityType.JOB in entity_types:
            job_filters = filters.get("job") if filters else None
            search_tasks.append(self.search_jobs(query_vector, top_k, job_filters))
        
        # Execute searches in parallel
        search_results = await asyncio.gather(*search_tasks)
        
        # Combine and rank results
        for entity_results in search_results:
            results.extend(entity_results)
        
        # Sort by similarity score and return top results
        results.sort(key=lambda x: x.similarity_score, reverse=True)
        return results[:top_k]

    # ========================================================================
    # COMPANY-TO-TALENT MATCHING
    # ========================================================================
    
    async def find_talent_for_company(
        self, 
        company: EnhancedCompany, 
        job_requirements: Dict[str, Any], 
        top_k: int = 20
    ) -> List[MatchResult]:
        """Company↔Talent matching for recruitment"""
        # Build query from job requirements and company context
        query_parts = []
        
        # Company context
        query_parts.append(f"Company: {company.name}")
        query_parts.append(f"Industry: {company.industry}")
        
        # Job requirements
        if "skills_required" in job_requirements:
            skills = job_requirements["skills_required"]
            if isinstance(skills, list):
                query_parts.append(f"Required skills: {', '.join(skills)}")
        
        if "job_title" in job_requirements:
            query_parts.append(f"Job title: {job_requirements['job_title']}")
        
        if "experience_level" in job_requirements:
            query_parts.append(f"Experience level: {job_requirements['experience_level']}")
        
        if "functional_domain" in job_requirements:
            query_parts.append(f"Domain: {job_requirements['functional_domain']}")
        
        query_text = " | ".join(query_parts)
        query_vector = self.embedding_model.embed_text(query_text)
        
        # Search for matching people
        filters = {"is_open_to_work": True}  # Only consider people open to work
        
        candidates = await self.search_people(query_vector, top_k * 2, filters)
        
        # Post-process and rank candidates
        ranked_candidates = []
        for candidate in candidates:
            if candidate.entity_data:
                user = candidate.entity_data
                
                # Calculate job fit score
                fit_score = self._calculate_job_fit_score(user, job_requirements)
                
                # Combined score (embedding similarity + job fit)
                combined_score = (candidate.similarity_score * 0.6) + (fit_score * 0.4)
                
                candidate.metadata["job_fit_score"] = fit_score
                candidate.metadata["combined_score"] = combined_score
                candidate.similarity_score = combined_score
                
                ranked_candidates.append(candidate)
        
        # Sort by combined score
        ranked_candidates.sort(key=lambda x: x.similarity_score, reverse=True)
        return ranked_candidates[:top_k]

    def _calculate_job_fit_score(self, user: EnhancedUserProfile, job_requirements: Dict[str, Any]) -> float:
        """Calculate how well a user fits specific job requirements"""
        score = 0.0
        total_factors = 0
        
        # Skills match
        if "skills_required" in job_requirements and user.skills:
            required_skills = set(job_requirements["skills_required"])
            user_skills = set(user.skills)
            skill_overlap = len(required_skills.intersection(user_skills))
            skill_score = skill_overlap / len(required_skills) if required_skills else 0
            score += skill_score * 0.4
            total_factors += 0.4
        
        # Experience level match
        if "experience_level" in job_requirements:
            req_level = job_requirements["experience_level"]
            level_mapping = {"junior": 1, "mid": 2, "senior": 3, "executive": 4}
            req_level_num = level_mapping.get(req_level.lower(), 2)
            user_level_num = level_mapping.get(user.experience_level.value, 2)
            
            # Prefer exact match, slight penalty for over/under qualification
            if req_level_num == user_level_num:
                level_score = 1.0
            elif abs(req_level_num - user_level_num) == 1:
                level_score = 0.7
            else:
                level_score = 0.3
            
            score += level_score * 0.3
            total_factors += 0.3
        
        # Functional domain match
        if "functional_domain" in job_requirements and user.functional_domain:
            if job_requirements["functional_domain"] == user.functional_domain.value:
                score += 1.0 * 0.2
            else:
                score += 0.0 * 0.2
            total_factors += 0.2
        
        # Intent match (looking for job)
        if UserIntent.JOB_SEEKING in user.intent:
            score += 1.0 * 0.1
        total_factors += 0.1
        
        return score / total_factors if total_factors > 0 else 0.0

    # ========================================================================
    # BATCH OPERATIONS
    # ========================================================================
    
    async def batch_add_people(self, users: List[EnhancedUserProfile]) -> None:
        """Batch add multiple people for better performance"""
        await self.initialize()
        
        vector_items = []
        for user in users:
            text = user.to_embedding_text()
            vector = self.embedding_model.embed_text(text)
            metadata = user.get_embedding_metadata()
            
            vector_items.append(VectorItem(
                id=user.user_id,
                vector=vector,
                metadata=metadata
            ))
            
            self.person_cache[user.user_id] = user
        
        await self.person_store.batch_upsert(vector_items)
        logger.info(f"Batch added {len(users)} people to vector store")

    async def batch_add_companies(self, companies: List[EnhancedCompany]) -> None:
        """Batch add multiple companies"""
        await self.initialize()
        
        vector_items = []
        for company in companies:
            text = company.to_embedding_text()
            vector = self.embedding_model.embed_text(text)
            metadata = company.get_embedding_metadata()
            
            vector_items.append(VectorItem(
                id=company.company_id,
                vector=vector,
                metadata=metadata
            ))
            
            self.company_cache[company.company_id] = company
        
        await self.company_store.batch_upsert(vector_items)
        logger.info(f"Batch added {len(companies)} companies to vector store")

    async def batch_add_jobs(self, jobs: List[EnhancedJob]) -> None:
        """Batch add multiple jobs"""
        await self.initialize()
        
        vector_items = []
        for job in jobs:
            text = job.to_embedding_text()
            vector = self.embedding_model.embed_text(text)
            metadata = job.get_embedding_metadata()
            
            vector_items.append(VectorItem(
                id=job.job_id,
                vector=vector,
                metadata=metadata
            ))
            
            self.job_cache[job.job_id] = job
        
        await self.job_store.batch_upsert(vector_items)
        logger.info(f"Batch added {len(jobs)} jobs to vector store")

    # ========================================================================
    # STATISTICS AND MONITORING
    # ========================================================================
    
    async def get_stats(self) -> Dict[str, Any]:
        """Get comprehensive vector store statistics"""
        await self.initialize()
        
        person_stats = await self.person_store.get_stats()
        company_stats = await self.company_store.get_stats()
        job_stats = await self.job_store.get_stats()
        
        return {
            "total_entities": {
                "people": person_stats.get("points_count", 0),
                "companies": company_stats.get("points_count", 0),
                "jobs": job_stats.get("points_count", 0)
            },
            "cache_sizes": {
                "people": len(self.person_cache),
                "companies": len(self.company_cache),
                "jobs": len(self.job_cache)
            },
            "vector_stores": {
                "people": person_stats,
                "companies": company_stats,
                "jobs": job_stats
            }
        }


# Global multi-entity vector store instance
multi_entity_store = MultiEntityVectorStore()


# ============================================================================
# BEHAVIORAL EMBEDDINGS ENHANCEMENT
# ============================================================================

class BehavioralEmbeddingsEngine:
    """
    Enhances static profile embeddings with behavioral data
    Moves from profile-based to behavioral-contextual matching
    """
    
    def __init__(self, multi_store: MultiEntityVectorStore):
        self.multi_store = multi_store
        self.embedding_model = multi_store.embedding_model

    async def update_user_behavioral_embedding(
        self, 
        user: EnhancedUserProfile, 
        search_history: List[str],
        engagement_patterns: Dict[str, Any],
        feedback_data: List[Dict[str, Any]]
    ) -> None:
        """Update user embedding with behavioral data"""
        
        # Create behavioral context text
        behavioral_parts = []
        
        # Recent search patterns
        if search_history:
            recent_searches = search_history[-10:]  # Last 10 searches
            behavioral_parts.append(f"Recent interests: {', '.join(recent_searches)}")
        
        # Engagement patterns
        if engagement_patterns:
            if "preferred_roles" in engagement_patterns:
                behavioral_parts.append(f"Engages with: {', '.join(engagement_patterns['preferred_roles'])}")
            
            if "active_hours" in engagement_patterns:
                behavioral_parts.append(f"Active during: {engagement_patterns['active_hours']}")
        
        # Feedback patterns (what they rate highly)
        if feedback_data:
            high_rated = [item["content"] for item in feedback_data if item.get("rating", 0) >= 4]
            if high_rated:
                behavioral_parts.append(f"Highly values: {', '.join(high_rated[:5])}")
        
        # Combine static profile with behavioral context
        static_text = user.to_embedding_text()
        behavioral_text = " | ".join(behavioral_parts)
        
        if behavioral_text:
            enhanced_text = f"{static_text} | Behavioral patterns: {behavioral_text}"
        else:
            enhanced_text = static_text
        
        # Generate enhanced embedding
        enhanced_vector = self.embedding_model.embed_text(enhanced_text)
        metadata = user.get_embedding_metadata()
        metadata["has_behavioral_data"] = bool(behavioral_text)
        metadata["last_behavioral_update"] = datetime.now().isoformat()
        
        # Update in vector store
        await self.multi_store.person_store.upsert(user.user_id, enhanced_vector, metadata)
        
        logger.debug(f"Updated behavioral embedding for user: {user.name}")

    async def get_behavioral_recommendations(
        self, 
        user: EnhancedUserProfile, 
        entity_type: EntityType,
        top_k: int = 10
    ) -> List[MatchResult]:
        """Get recommendations based on behavioral patterns"""
        
        # Create behavioral query
        behavioral_query_parts = []
        
        if user.search_history:
            behavioral_query_parts.extend(user.search_history[-5:])
        
        if user.engagement_patterns:
            if "preferred_content" in user.engagement_patterns:
                behavioral_query_parts.extend(user.engagement_patterns["preferred_content"][:3])
        
        # Fallback to profile-based query if no behavioral data
        if not behavioral_query_parts:
            query_text = user.to_embedding_text()
        else:
            query_text = " | ".join(behavioral_query_parts)
        
        query_vector = self.embedding_model.embed_text(query_text)
        
        # Search based on entity type
        if entity_type == EntityType.PERSON:
            return await self.multi_store.search_people(query_vector, top_k)
        elif entity_type == EntityType.COMPANY:
            return await self.multi_store.search_companies(query_vector, top_k)
        elif entity_type == EntityType.JOB:
            return await self.multi_store.search_jobs(query_vector, top_k)
        else:
            return []


# Global behavioral embeddings engine
behavioral_engine = BehavioralEmbeddingsEngine(multi_entity_store)
