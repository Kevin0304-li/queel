from __future__ import annotations

import asyncio
import time
from typing import List, Dict, Optional
from enum import Enum

from ..core import store, User
from ..core.embeddings import get_embedding_model
from ..core.enhanced_embeddings import enhanced_user_embeddings
from ..core.vector_store import InMemoryVectorStore
from ..core.cache import interaction_history
from ..core.llm import llm_service
# Legacy import - using new system
# from ..core.enhanced_matching import enhanced_matcher


class NetworkingGoal(Enum):
    """Networking goals with priorities"""
    FIND_JOB = "find_job"
    FIND_FREELANCE = "find_freelance_work"
    FIND_COFOUNDER = "find_co_founder"
    FIND_PARTNER = "find_business_partner"
    FIND_MENTOR = "find_mentor"
    FIND_INVESTOR = "find_investor"
    FIND_COLLABORATOR = "find_collaborator"
    FIND_CLIENT = "find_client"
    FIND_SUPPLIER = "find_supplier"
    INDUSTRY_NETWORKING = "industry_networking"


class AutoNetworkingAgent:
    def __init__(self, use_production: bool = True) -> None:
        self.model = get_embedding_model(use_production=use_production)
        self.vstore = InMemoryVectorStore(dimension=self.model.dimension)
        self.notification_callbacks = []

    def _user_to_text(self, user: User) -> str:
        # Use enhanced embeddings that include video transcript
        return enhanced_user_embeddings.user_to_enhanced_text(user, include_video_transcript=True)

    def rebuild_index(self) -> None:
        self.vstore.items.clear()
        for user in store.list_users():
            text = self._user_to_text(user)
            vec = self.model.embed_text(text)
            self.vstore.upsert(user.user_id, vec, {"name": user.name})

    def add_notification_callback(self, callback):
        """Add callback for humanized notifications"""
        self.notification_callbacks.append(callback)
    
    async def _send_notification(self, user_id: str, message: str):
        """Send humanized notification to user"""
        for callback in self.notification_callbacks:
            try:
                await callback(user_id, message)
            except Exception as e:
                print(f"Notification callback error: {e}")
    
    async def conduct_networking_session(
        self, 
        user_id: str, 
        goal: NetworkingGoal, 
        region: Optional[str] = None,
        top_k: int = 10
    ) -> Dict:
        """Enhanced networking with humanized backend notifications"""
        
        user = store.get_user(user_id)
        if not user:
            return {"error": "User not found"}
        
        # Send initial notification
        await self._send_notification(
            user_id, 
            f"🤖 I'm conducting networking on your behalf for: {goal.value.replace('_', ' ').title()}..."
        )
        
        # Simulate AI thinking
        await asyncio.sleep(1)
        await self._send_notification(
            user_id,
            "🔍 Scanning our network of professionals..."
        )
        
        # Get all potential matches
        query_text = self._user_to_text(user) + f" | {goal.value}"
        if region:
            query_text += f" | {region}"
            
        query_vec = self.model.embed_text(query_text)
        results = self.vstore.search(query_vec, top_k=100)  # Get large pool first
        
        await asyncio.sleep(1)
        await self._send_notification(
            user_id,
            f"📊 Found {len(results)} potential professionals, reducing to {top_k} most fit..."
        )
        
        # Filter and personalize matches
        suggestions = []
        for candidate_id, score in results[:top_k]:
            if candidate_id == user_id:  # Skip self-matches
                continue
                
            candidate = store.get_user(candidate_id)
            if not candidate:
                continue
                
            # Create personalized introduction using AI
            intro_message = await self._create_personalized_intro(user, candidate, goal)
            conversation = await self._simulate_agent_conversation(user, candidate, goal)
            
            suggestions.append({
                "user_id": candidate.user_id,
                "name": candidate.name,
                "headline": candidate.headline or "",
                "score": f"{score:.3f}",
                "networking_goal": goal.value,
                "region": region or "region_agnostic",
                "personalized_intro": intro_message,
                "conversation_preview": conversation,
                "match_reason": self._get_match_reason(user, candidate, goal)
            })
            
            if len(suggestions) >= top_k:
                break
        
        await asyncio.sleep(1)
        await self._send_notification(
            user_id,
            f"✅ Networking session complete! Found {len(suggestions)} targeted connections."
        )
        
        return {
            "user_id": user_id,
            "networking_goal": goal.value,
            "region": region,
            "suggestions": suggestions,
            "total_analyzed": len(results),
            "conversation_based_results": True
        }
    
    async def _create_personalized_intro(self, user: User, candidate: User, goal: NetworkingGoal) -> str:
        """Create personalized introduction message using AI"""
        user_skills = user.skills or []
        candidate_skills = candidate.skills or []
        shared_skills = list(set(user_skills) & set(candidate_skills))

        # Use LLM for dynamic, personalized introductions
        system_prompt = """You are a professional networking assistant. Create a personalized, professional introduction message for a networking connection.
        Make it genuine, specific, and focused on building a meaningful professional relationship."""

        user_prompt = f"""
        Create a personalized introduction message for:

        SENDER (me):
        - Name: {user.name}
        - Current role: {user.headline}
        - Skills: {', '.join(user_skills[:3])}
        - Goals: {', '.join(user.goals[:2])}

        RECIPIENT:
        - Name: {candidate.name}
        - Current role: {candidate.headline}
        - Skills: {', '.join(candidate_skills[:3])}
        - Shared skills: {', '.join(shared_skills[:2])}

        NETWORKING GOAL: {goal.value.replace('_', ' ').title()}

        Write a professional, personalized introduction message (2-3 sentences) that:
        - Shows genuine interest in their work
        - Mentions specific shared interests or relevant skills
        - Clearly states the networking goal
        - Is professional and respectful
        - Encourages a response

        Start with: "Hi {candidate.name},"
        """

        try:
            response = await llm_service.generate_response(system_prompt, user_prompt, max_tokens=200)
            return response.strip()
        except Exception as e:
            # Fallback to template if LLM fails
            goal_intros = {
                NetworkingGoal.FIND_JOB: f"Hi {candidate.name}, I'm actively exploring new opportunities and noticed your experience in {candidate.headline}. I'd love to learn more about your career path.",
                NetworkingGoal.FIND_FREELANCE: f"Hi {candidate.name}, I'm looking for freelance opportunities and your background in {candidate.headline} caught my attention. Would you be open to discussing potential collaboration?",
                NetworkingGoal.FIND_COFOUNDER: f"Hi {candidate.name}, I'm building something exciting and your expertise in {', '.join(shared_skills[:2])} would be incredible for a founding team. Interested in a conversation?",
                NetworkingGoal.FIND_MENTOR: f"Hi {candidate.name}, I'm impressed by your journey in {candidate.headline}. I'm at an earlier stage and would greatly value any insights you'd be willing to share.",
                NetworkingGoal.INDUSTRY_NETWORKING: f"Hi {candidate.name}, fellow professional in {', '.join(shared_skills[:1])}! I'd love to connect and share insights about the industry.",
            }
            return goal_intros.get(goal, f"Hi {candidate.name}, I'd love to connect given our shared interests in {', '.join(shared_skills[:2])}.")
    
    async def _simulate_agent_conversation(self, user: User, candidate: User, goal: NetworkingGoal) -> Dict:
        """Simulate agent-to-agent conversation using AI"""
        user_skills = user.skills or []
        candidate_skills = candidate.skills or []
        shared_skills = list(set(user_skills) & set(candidate_skills))

        # Use LLM for dynamic conversation simulation
        system_prompt = """You are simulating a professional networking conversation between two AI agents.
        Generate realistic, professional responses that sound natural and encourage further dialogue."""

        user_prompt = f"""
        Simulate a conversation between two professional networking agents:

        AGENT 1 (representing me):
        - Name: {user.name}
        - Role: {user.headline}
        - Skills: {', '.join(user_skills[:3])}
        - Networking goal: {goal.value.replace('_', ' ').title()}

        AGENT 2 (representing the other person):
        - Name: {candidate.name}
        - Role: {candidate.headline}
        - Skills: {', '.join(candidate_skills[:3])}
        - Shared skills: {', '.join(shared_skills[:2])}

        Generate:
        1. AGENT 1's opening message (2-3 sentences)
        2. AGENT 2's response (2-3 sentences)
        3. Connection strength (Low/Medium/High)
        4. Suggested next step

        Format as JSON: {{"user_agent": "...", "candidate_agent_response": "...", "connection_strength": "...", "suggested_next_step": "..."}}
        """

        try:
            response = await llm_service.generate_response(system_prompt, user_prompt, max_tokens=300)
            try:
                # Try to parse as JSON
                import json
                conversation_data = json.loads(response)
                return conversation_data
            except json.JSONDecodeError:
                # Fallback if JSON parsing fails
                return {
                    "user_agent": f"Hi {candidate.name}, I noticed your work in {candidate.headline}. I'm interested in {goal.value.replace('_', ' ')} connections.",
                    "candidate_agent_response": f"Hi {user.name}! I'm definitely interested in {goal.value.replace('_', ' ')} connections. Your background in {', '.join(user_skills[:2])} aligns well with what I'm looking for.",
                    "connection_strength": "High" if len(shared_skills) > 1 else "Medium",
                    "suggested_next_step": "Schedule intro call" if goal in [NetworkingGoal.FIND_JOB, NetworkingGoal.FIND_MENTOR] else "Direct message"
                }
        except Exception as e:
            # Fallback to template if LLM fails
            return {
                "user_agent": f"Pinging {candidate.name}'s agent about {goal.value.replace('_', ' ')}...",
                "candidate_agent_response": f"Hi there! {candidate.name} is interested in {goal.value.replace('_', ' ')} connections. They have experience in {candidate.headline} and are available for networking.",
                "connection_strength": "High" if len(shared_skills) > 1 else "Medium",
                "suggested_next_step": "Schedule intro call" if goal in [NetworkingGoal.FIND_JOB, NetworkingGoal.FIND_MENTOR] else "Direct message"
            }
    
    def _get_match_reason(self, user: User, candidate: User, goal: NetworkingGoal) -> str:
        """Get reason for the match"""
        shared_skills = list(set(user.skills or []) & set(candidate.skills or []))
        if shared_skills:
            return f"Shared expertise in {', '.join(shared_skills[:2])} aligns with your {goal.value.replace('_', ' ')} goal"
        return f"Complementary background that supports your {goal.value.replace('_', ' ')} objective"

    async def suggest_matches(self, user_id: str, top_k: int = 5) -> List[Dict[str, str]]:
        """Enhanced method with multi-signal matching and interaction history"""
        user = store.get_user(user_id)
        if not user:
            return []
            
        # Get previously suggested users to avoid repeats (disabled for demo to allow re-testing)
        previous_suggestions = []  # interaction_history.get_previous_suggestions(user_id, "auto_networking")
        
        # Prepare user data for enhanced matching
        user_data = {
            "skills": user.skills or [],
            "goals": user.goals or [],
            "headline": user.headline or "",
            "name": user.name
        }
        
        query_text = self._user_to_text(user)
        query_vec = self.model.embed_text(query_text)
        results = self.vstore.search(query_vec, top_k=top_k * 3)  # Get more candidates for re-ranking
        
        # Re-rank using comprehensive matching
        scored_candidates = []
        for candidate_id, embedding_score in results:
            # Skip self and previous suggestions
            if candidate_id == user_id or candidate_id in previous_suggestions:
                continue
            
            candidate = store.get_user(candidate_id)
            if not candidate or candidate.user_id == user_id:  # Double-check not self
                continue
            
            candidate_data = {
                "skills": candidate.skills or [],
                "goals": candidate.goals or [],
                "headline": candidate.headline or "",
                "name": candidate.name
            }
            
            # Legacy enhanced_matcher - replaced by new taxonomy system
            # match_score = enhanced_matcher.calculate_comprehensive_match(
            #     embedding_score,
            #     user_data,
            #     candidate_data
            # )
            match_score = embedding_score  # Use embedding score for legacy compatibility
            
            scored_candidates.append((candidate, match_score))
        
        # Sort by total score (descending)
        scored_candidates.sort(key=lambda x: x[1].total_score, reverse=True)
        
        # Generate suggestions with personalized rationale
        suggestions: List[Dict[str, str]] = []
        for candidate, match_score in scored_candidates[:top_k]:
            # Legacy enhanced_matcher - replaced by new taxonomy system
            # rationale = enhanced_matcher.generate_personalized_rationale(
            #     match_score,
            #     user_data,
            #     {"skills": candidate.skills, "goals": candidate.goals, "headline": candidate.headline, "name": candidate.name}
            # )
            rationale = f"Good match based on shared interests and {goal.value} alignment"
            
            # Generate personalized intro message using AI
            intro_message = await self._create_personalized_intro(user, candidate, NetworkingGoal.INDUSTRY_NETWORKING)
            
            suggestion = {
                "user_id": candidate.user_id,
                "name": candidate.name,
                "headline": candidate.headline or "",
                "score": f"{match_score.total_score:.3f}",
                "confidence": f"{match_score.confidence:.3f}",
                "rationale": rationale,
                "intro": intro_message,
                "match_breakdown": match_score.to_dict()
            }
            
            suggestions.append(suggestion)
            
            # Log this suggestion to prevent future repeats (disabled for demo)
            # interaction_history.log_suggestion(user_id, "auto_networking", candidate.user_id, {
            #     "similarity_score": match_score.total_score,
            #     "rationale": rationale
            # })
        
        return suggestions


auto_networking_agent = AutoNetworkingAgent()


