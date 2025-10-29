from __future__ import annotations

from typing import List, Optional, Dict, Any
import structlog
from .embeddings import get_embedding_model, SimpleEmbeddingModel, ProductionEmbeddingModel

logger = structlog.get_logger()


class EnhancedUserEmbeddings:
    """Enhanced user embeddings that incorporate all available data sources"""
    
    def __init__(self, use_production: bool = True):
        self.model = get_embedding_model(use_production)
        
    def user_to_enhanced_text(self, user, include_video_transcript: bool = True) -> str:
        """Convert user to comprehensive text representation including video transcript"""
        parts = []
        
        # Basic profile information
        if hasattr(user, 'name') and user.name:
            parts.append(f"Name: {user.name}")
        
        if hasattr(user, 'headline') and user.headline:
            parts.append(f"Professional headline: {user.headline}")
        
        # Skills with enhanced formatting
        if hasattr(user, 'skills') and user.skills:
            if isinstance(user.skills, list) and user.skills:
                parts.append(f"Skills and expertise: {', '.join(user.skills)}")
            elif isinstance(user.skills, str):
                parts.append(f"Skills and expertise: {user.skills}")
        
        # Goals and aspirations
        if hasattr(user, 'goals') and user.goals:
            if isinstance(user.goals, list) and user.goals:
                parts.append(f"Professional goals and interests: {', '.join(user.goals)}")
            elif isinstance(user.goals, str):
                parts.append(f"Professional goals and interests: {user.goals}")
        
        # Resume text (comprehensive background)
        if hasattr(user, 'resume_text') and user.resume_text:
            parts.append(f"Professional background: {user.resume_text}")
        
        # Video transcript (personality, communication style, detailed background)
        if (include_video_transcript and 
            hasattr(user, 'video_transcript') and 
            user.video_transcript):
            parts.append(f"Personal introduction and communication style: {user.video_transcript}")
        
        # Join all parts with meaningful separators
        return " | ".join(filter(None, parts))
    
    def generate_enhanced_embedding(self, user, include_video_transcript: bool = True) -> List[float]:
        """Generate enhanced embedding for user including video transcript"""
        text = self.user_to_enhanced_text(user, include_video_transcript)
        return self.model.embed_text(text)
    
    def generate_multi_modal_embedding(self, user) -> Dict[str, List[float]]:
        """Generate multiple embeddings for different aspects of user profile"""
        embeddings = {}
        
        # Professional profile embedding (skills, headline, goals)
        professional_parts = []
        if hasattr(user, 'headline') and user.headline:
            professional_parts.append(user.headline)
        if hasattr(user, 'skills') and user.skills:
            if isinstance(user.skills, list):
                professional_parts.extend(user.skills)
            else:
                professional_parts.append(str(user.skills))
        if hasattr(user, 'goals') and user.goals:
            if isinstance(user.goals, list):
                professional_parts.extend(user.goals)
            else:
                professional_parts.append(str(user.goals))
        
        if professional_parts:
            professional_text = " | ".join(professional_parts)
            embeddings['professional'] = self.model.embed_text(professional_text)
        
        # Resume-based embedding (detailed background)
        if hasattr(user, 'resume_text') and user.resume_text:
            embeddings['experience'] = self.model.embed_text(user.resume_text)
        
        # Communication style embedding (from video transcript)
        if hasattr(user, 'video_transcript') and user.video_transcript:
            embeddings['communication'] = self.model.embed_text(user.video_transcript)
        
        # Comprehensive embedding (all data combined)
        embeddings['comprehensive'] = self.generate_enhanced_embedding(user, True)
        
        return embeddings
    
    def calculate_weighted_similarity(
        self, 
        user1_embeddings: Dict[str, List[float]], 
        user2_embeddings: Dict[str, List[float]],
        weights: Optional[Dict[str, float]] = None
    ) -> float:
        """Calculate weighted similarity between users using multiple embedding aspects"""
        if not weights:
            weights = {
                'professional': 0.4,
                'experience': 0.3,
                'communication': 0.2,
                'comprehensive': 0.1
            }
        
        total_similarity = 0.0
        total_weight = 0.0
        
        for aspect, weight in weights.items():
            if aspect in user1_embeddings and aspect in user2_embeddings:
                similarity = self._cosine_similarity(
                    user1_embeddings[aspect], 
                    user2_embeddings[aspect]
                )
                total_similarity += similarity * weight
                total_weight += weight
        
        return total_similarity / total_weight if total_weight > 0 else 0.0
    
    def _cosine_similarity(self, vec1: List[float], vec2: List[float]) -> float:
        """Calculate cosine similarity between two vectors"""
        if not vec1 or not vec2 or len(vec1) != len(vec2):
            return 0.0
        
        dot_product = sum(a * b for a, b in zip(vec1, vec2))
        norm1 = sum(a * a for a in vec1) ** 0.5
        norm2 = sum(b * b for b in vec2) ** 0.5
        
        if norm1 == 0 or norm2 == 0:
            return 0.0
        
        return dot_product / (norm1 * norm2)


class VideoEnhancedMatcher:
    """Matching system that leverages video transcript data for better connections"""
    
    def __init__(self, enhanced_embeddings: EnhancedUserEmbeddings):
        self.enhanced_embeddings = enhanced_embeddings
    
    async def find_personality_matches(
        self, 
        target_user, 
        candidate_users: List,
        top_k: int = 10
    ) -> List[Dict[str, Any]]:
        """Find matches based on communication style and personality from video transcripts"""
        if not hasattr(target_user, 'video_transcript') or not target_user.video_transcript:
            logger.warning("Target user has no video transcript for personality matching")
            return []
        
        target_embedding = self.enhanced_embeddings.model.embed_text(target_user.video_transcript)
        matches = []
        
        for candidate in candidate_users:
            if not hasattr(candidate, 'video_transcript') or not candidate.video_transcript:
                continue
                
            if hasattr(candidate, 'user_id') and candidate.user_id == getattr(target_user, 'user_id', None):
                continue  # Skip self
                
            candidate_embedding = self.enhanced_embeddings.model.embed_text(candidate.video_transcript)
            similarity = self.enhanced_embeddings._cosine_similarity(target_embedding, candidate_embedding)
            
            matches.append({
                'user': candidate,
                'personality_similarity': similarity,
                'match_type': 'personality_communication_style'
            })
        
        # Sort by similarity and return top matches
        matches.sort(key=lambda x: x['personality_similarity'], reverse=True)
        return matches[:top_k]
    
    async def find_comprehensive_matches(
        self,
        target_user,
        candidate_users: List,
        top_k: int = 10,
        similarity_weights: Optional[Dict[str, float]] = None
    ) -> List[Dict[str, Any]]:
        """Find matches using comprehensive multi-modal analysis"""
        target_embeddings = self.enhanced_embeddings.generate_multi_modal_embedding(target_user)
        matches = []
        
        for candidate in candidate_users:
            if hasattr(candidate, 'user_id') and candidate.user_id == getattr(target_user, 'user_id', None):
                continue  # Skip self
                
            candidate_embeddings = self.enhanced_embeddings.generate_multi_modal_embedding(candidate)
            
            # Calculate weighted similarity across all dimensions
            similarity = self.enhanced_embeddings.calculate_weighted_similarity(
                target_embeddings, 
                candidate_embeddings, 
                similarity_weights
            )
            
            matches.append({
                'user': candidate,
                'comprehensive_similarity': similarity,
                'match_type': 'comprehensive_multi_modal',
                'similarity_breakdown': self._analyze_similarity_breakdown(
                    target_embeddings, 
                    candidate_embeddings
                )
            })
        
        matches.sort(key=lambda x: x['comprehensive_similarity'], reverse=True)
        return matches[:top_k]
    
    def _analyze_similarity_breakdown(
        self, 
        target_embeddings: Dict[str, List[float]], 
        candidate_embeddings: Dict[str, List[float]]
    ) -> Dict[str, float]:
        """Analyze which aspects contribute most to similarity"""
        breakdown = {}
        
        for aspect in ['professional', 'experience', 'communication', 'comprehensive']:
            if aspect in target_embeddings and aspect in candidate_embeddings:
                similarity = self.enhanced_embeddings._cosine_similarity(
                    target_embeddings[aspect], 
                    candidate_embeddings[aspect]
                )
                breakdown[aspect] = similarity
        
        return breakdown


# Global instances
enhanced_user_embeddings = EnhancedUserEmbeddings()
video_enhanced_matcher = VideoEnhancedMatcher(enhanced_user_embeddings)
