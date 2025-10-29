from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from collections import defaultdict
from ..core import store, User
from ..core.embeddings import get_embedding_model
from ..core.enhanced_embeddings import enhanced_user_embeddings
from ..core.vector_store import InMemoryVectorStore
import json


class BILayer:
    """Business Intelligence layer for precomputed insights and caching"""
    
    def __init__(self, use_production: bool = True):
        self.model = get_embedding_model(use_production=use_production)
        self.vstore = InMemoryVectorStore(dimension=self.model.dimension)
        
        # Precomputed caches
        self.user_matches_cache: Dict[str, List[Dict[str, Any]]] = {}
        self.skill_clusters: Dict[str, List[str]] = {}
        self.career_paths: Dict[str, List[Dict[str, Any]]] = {}
        self.industry_insights: Dict[str, Any] = {}
        self.last_update: Optional[datetime] = None
        
    def needs_refresh(self) -> bool:
        """Check if the BI layer needs to be refreshed"""
        if not self.last_update:
            return True
        return datetime.utcnow() - self.last_update > timedelta(hours=1)  # Refresh every hour
    
    async def rebuild_all(self) -> None:
        """Rebuild all precomputed insights"""
        print("Rebuilding BI layer...")
        
        # Rebuild vector index
        self._rebuild_vector_index()
        
        # Compute user matches
        await self._compute_user_matches()
        
        # Analyze skill clusters
        self._analyze_skill_clusters()
        
        # Extract career paths
        self._extract_career_paths()
        
        # Generate industry insights
        self._generate_industry_insights()
        
        self.last_update = datetime.utcnow()
        print("BI layer rebuild complete")
    
    def _rebuild_vector_index(self) -> None:
        """Rebuild the vector index with all users"""
        self.vstore.items.clear()
        for user in store.list_users():
            text = self._user_to_text(user)
            vec = self.model.embed_text(text)
            self.vstore.upsert(user.user_id, vec, {"name": user.name})
    
    def _user_to_text(self, user: User) -> str:
        # Use enhanced embeddings for comprehensive BI analysis
        return enhanced_user_embeddings.user_to_enhanced_text(user, include_video_transcript=True)
    
    async def _compute_user_matches(self) -> None:
        """Precompute top matches for each user"""
        self.user_matches_cache.clear()
        
        for user in store.list_users():
            user_text = self._user_to_text(user)
            user_vec = self.model.embed_text(user_text)
            
            # Find top 10 matches
            results = self.vstore.search(user_vec, top_k=11)  # +1 to exclude self
            
            matches = []
            for candidate_id, score in results:
                if candidate_id == user.user_id:
                    continue
                    
                candidate = store.get_user(candidate_id)
                if not candidate:
                    continue
                    
                matches.append({
                    "user_id": candidate.user_id,
                    "name": candidate.name,
                    "headline": candidate.headline or "",
                    "score": score,
                    "last_updated": datetime.utcnow().isoformat()
                })
                
                if len(matches) >= 10:
                    break
            
            self.user_matches_cache[user.user_id] = matches
    
    def _analyze_skill_clusters(self) -> None:
        """Analyze and cluster skills across the user base"""
        self.skill_clusters.clear()
        
        # Collect all skills
        all_skills = []
        skill_cooccurrence = defaultdict(lambda: defaultdict(int))
        
        for user in store.list_users():
            user_skills = user.skills or []
            all_skills.extend(user_skills)
            
            # Track skill co-occurrence
            for i, skill1 in enumerate(user_skills):
                for skill2 in user_skills[i+1:]:
                    skill_cooccurrence[skill1.lower()][skill2.lower()] += 1
                    skill_cooccurrence[skill2.lower()][skill1.lower()] += 1
        
        # Simple clustering based on co-occurrence
        skill_counts = defaultdict(int)
        for skill in all_skills:
            skill_counts[skill.lower()] += 1
        
        # Group skills by common domains
        tech_skills = [skill for skill in skill_counts.keys() 
                      if any(tech in skill for tech in ['python', 'java', 'javascript', 'react', 'sql', 'aws', 'docker'])]
        
        business_skills = [skill for skill in skill_counts.keys() 
                          if any(biz in skill for biz in ['management', 'strategy', 'marketing', 'sales', 'analytics'])]
        
        design_skills = [skill for skill in skill_counts.keys() 
                        if any(design in skill for design in ['design', 'ui', 'ux', 'figma', 'photoshop'])]
        
        self.skill_clusters = {
            "technology": tech_skills[:20],
            "business": business_skills[:20],
            "design": design_skills[:20],
            "popular_skills": sorted(skill_counts.items(), key=lambda x: x[1], reverse=True)[:30]
        }
    
    def _extract_career_paths(self) -> None:
        """Extract common career progression patterns"""
        self.career_paths.clear()
        
        # Group users by seniority indicators in headlines
        entry_level = []
        mid_level = []
        senior_level = []
        
        for user in store.list_users():
            headline = (user.headline or "").lower()
            
            if any(term in headline for term in ['junior', 'intern', 'entry', 'associate']):
                entry_level.append(user)
            elif any(term in headline for term in ['senior', 'lead', 'principal', 'director', 'manager']):
                senior_level.append(user)
            else:
                mid_level.append(user)
        
        # Extract common transitions
        self.career_paths = {
            "entry_to_mid": self._analyze_transition_patterns(entry_level, mid_level),
            "mid_to_senior": self._analyze_transition_patterns(mid_level, senior_level),
            "common_roles": self._extract_common_roles()
        }
    
    def _analyze_transition_patterns(self, from_group: List[User], to_group: List[User]) -> List[Dict[str, Any]]:
        """Analyze transition patterns between career levels"""
        patterns = []
        
        if not from_group or not to_group:
            return patterns
        
        # Find skill overlaps and progressions
        from_skills = set()
        to_skills = set()
        
        for user in from_group:
            from_skills.update(user.skills or [])
        
        for user in to_group:
            to_skills.update(user.skills or [])
        
        skill_progression = list(to_skills - from_skills)
        
        patterns.append({
            "pattern_type": "skill_progression",
            "common_from_skills": list(from_skills)[:10],
            "additional_skills_needed": skill_progression[:10],
            "sample_from_roles": [user.headline for user in from_group[:3] if user.headline],
            "sample_to_roles": [user.headline for user in to_group[:3] if user.headline]
        })
        
        return patterns
    
    def _extract_common_roles(self) -> Dict[str, int]:
        """Extract the most common role types"""
        role_counts = defaultdict(int)
        
        for user in store.list_users():
            headline = user.headline or ""
            # Extract role keywords
            for role in ['engineer', 'manager', 'designer', 'analyst', 'developer', 'scientist', 'consultant']:
                if role in headline.lower():
                    role_counts[role] += 1
        
        return dict(sorted(role_counts.items(), key=lambda x: x[1], reverse=True))
    
    def _generate_industry_insights(self) -> None:
        """Generate high-level industry insights"""
        total_users = len(store.list_users())
        
        # Skill demand analysis
        all_skills = []
        for user in store.list_users():
            all_skills.extend(user.skills or [])
        
        skill_demand = defaultdict(int)
        for skill in all_skills:
            skill_demand[skill.lower()] += 1
        
        # Goal analysis
        all_goals = []
        for user in store.list_users():
            all_goals.extend(user.goals or [])
        
        goal_trends = defaultdict(int)
        for goal in all_goals:
            goal_trends[goal.lower()] += 1
        
        self.industry_insights = {
            "total_users": total_users,
            "top_skills_demand": sorted(skill_demand.items(), key=lambda x: x[1], reverse=True)[:15],
            "trending_goals": sorted(goal_trends.items(), key=lambda x: x[1], reverse=True)[:10],
            "skill_clusters": len(self.skill_clusters),
            "last_updated": datetime.utcnow().isoformat()
        }
    
    # Public API methods
    def get_user_matches(self, user_id: str, limit: int = 5) -> List[Dict[str, Any]]:
        """Get precomputed matches for a user"""
        matches = self.user_matches_cache.get(user_id, [])
        return matches[:limit]
    
    def get_skill_clusters(self) -> Dict[str, List[str]]:
        """Get skill cluster analysis"""
        return self.skill_clusters
    
    def get_career_paths(self) -> Dict[str, Any]:
        """Get career progression patterns"""
        return self.career_paths
    
    def get_industry_insights(self) -> Dict[str, Any]:
        """Get industry-level insights"""
        return self.industry_insights
    
    def get_bi_summary(self) -> Dict[str, Any]:
        """Get a summary of all BI insights"""
        return {
            "last_update": self.last_update.isoformat() if self.last_update else None,
            "total_users_analyzed": len(self.user_matches_cache),
            "skill_clusters": len(self.skill_clusters),
            "career_paths_analyzed": len(self.career_paths),
            "industry_insights": self.industry_insights
        }


# Global BI layer instance
bi_layer = BILayer()
