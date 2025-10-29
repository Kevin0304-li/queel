from __future__ import annotations

from typing import List, Dict, Any, Optional
from ..core import store, User
from ..core.embeddings import get_embedding_model
from ..core.enhanced_embeddings import enhanced_user_embeddings
from ..core.vector_store import InMemoryVectorStore
from ..core.llm import llm_service


class DeepExplorationAgent:
    """Agent for answering complex, goal-oriented queries about the network"""
    
    def __init__(self, use_production: bool = True) -> None:
        self.model = get_embedding_model(use_production=use_production)
        self.vstore = InMemoryVectorStore(dimension=self.model.dimension)

    def _user_to_text(self, user: User) -> str:
        # Use enhanced embeddings that include video transcript and resume text
        return enhanced_user_embeddings.user_to_enhanced_text(user, include_video_transcript=True)

    def rebuild_index(self) -> None:
        """Rebuild the vector index with current users"""
        self.vstore.items.clear()
        for user in store.list_users():
            text = self._user_to_text(user)
            vec = self.model.embed_text(text)
            self.vstore.upsert(user.user_id, vec, {"name": user.name})

    def _filter_by_location(self, results: List[tuple], target_country: Optional[str] = None) -> List[tuple]:
        """Filter results by geographical location (country)"""
        if not target_country:
            return results
        
        filtered_results = []
        target_country_lower = target_country.lower()
        
        for candidate_id, score in results:
            candidate = store.get_user(candidate_id)
            if not candidate or not candidate.location:
                # Include candidates with missing location data
                filtered_results.append((candidate_id, score))
                continue
            
            # Check if candidate's location matches target country
            location_lower = candidate.location.lower()
            
            # Handle various location formats (e.g., "San Francisco, USA", "USA", "United States")
            location_parts = [part.strip() for part in location_lower.split(',')]
            
            # Check if country matches in any part of the location
            if any(target_country_lower in part or part in target_country_lower for part in location_parts):
                filtered_results.append((candidate_id, score))
        
        return filtered_results

    async def explore_query(
        self, 
        query: str, 
        user_id: str = None,
        target_country: Optional[str] = None
    ) -> Dict[str, Any]:
        """Main entry point for deep exploration queries with optional geographical filtering
        
        Args:
            query: The search query
            user_id: User ID making the query (optional)
            target_country: Filter results to a specific country (optional)
        
        Returns:
            Dictionary with query results and contacts
        """
        # Rebuild index to ensure fresh data
        self.rebuild_index()
        
        # Parse the query to understand intent
        parsed_query = await self._parse_query_intent(query)
        
        # Create search vector from query
        query_vec = self.model.embed_text(query)
        
        # Find relevant people
        results = self.vstore.search(query_vec, top_k=20)  # Get more for filtering
        
        # Apply geographical filtering if specified
        if target_country:
            results = self._filter_by_location(results, target_country)
        
        contacts: List[Dict[str, Any]] = []
        for candidate_id, score in results:
            if user_id and candidate_id == user_id:  # Skip the querying user
                continue
                
            candidate = store.get_user(candidate_id)
            if not candidate:
                continue
                
            # Generate explanation for this contact
            explanation = self._generate_contact_explanation(candidate, query, parsed_query)
            
            contacts.append({
                "user_id": candidate.user_id,
                "name": candidate.name,
                "headline": candidate.headline or "",
                "skills": candidate.skills or [],
                "location": candidate.location or "Location not specified",
                "relevance_score": f"{score:.3f}",
                "explanation": explanation
            })
            
            if len(contacts) >= 10:  # Limit results
                break
        
        return {
            "query": query,
            "intent": parsed_query.get("intent", "general_search"),
            "location_filter": target_country or "Worldwide",
            "contacts": contacts,
            "total_found": len(contacts),
            "query_understanding": parsed_query.get("understanding", "General professional search")
        }

    async def _parse_query_intent(self, query: str) -> Dict[str, Any]:
        """Parse query to understand user intent"""
        query_lower = query.lower()
        
        # Simple intent classification
        if any(word in query_lower for word in ["google", "meta", "apple", "microsoft", "amazon"]):
            intent = "company_specific"
        elif any(word in query_lower for word in ["mentor", "advice", "guidance", "help me"]):
            intent = "mentorship"
        elif any(word in query_lower for word in ["hire", "recruit", "candidate", "job"]):
            intent = "hiring"
        elif any(word in query_lower for word in ["ai", "machine learning", "data science", "engineering"]):
            intent = "skill_specific"
        else:
            intent = "general_search"
        
        return {
            "intent": intent,
            "understanding": f"Looking for professionals related to: {query}",
            "keywords": query.split()
        }

    def _generate_contact_explanation(self, candidate: User, query: str, parsed_query: Dict[str, Any]) -> str:
        """Generate explanation for why this contact is relevant"""
        explanations = []
        
        # Check skills alignment
        candidate_skills = candidate.skills or []
        query_words = set(query.lower().split())
        
        matching_skills = [skill for skill in candidate_skills 
                          if any(word in skill.lower() for word in query_words)]
        
        if matching_skills:
            explanations.append(f"Has expertise in {', '.join(matching_skills[:2])}")
        
        # Check headline relevance
        if candidate.headline:
            headline_words = set(candidate.headline.lower().split())
            if query_words & headline_words:
                explanations.append(f"Current role: {candidate.headline}")
        
        # Intent-specific explanations
        intent = parsed_query.get("intent", "general")
        if intent == "mentorship":
            explanations.append("Could provide valuable mentorship and career guidance")
        elif intent == "hiring":
            explanations.append("Potential candidate or hiring contact")
        elif intent == "company_specific":
            explanations.append("Has relevant company experience or connections")
        
        if not explanations:
            explanations.append("Professional background aligns with your search")
        
        return ". ".join(explanations[:2]) + "."

    async def answer_query(
        self, 
        user_id: str, 
        query: str, 
        top_k: int = 5,
        target_country: Optional[str] = None
    ) -> Dict[str, Any]:
        """Answer a complex query about the network with optional geographical filtering
        
        Args:
            user_id: User ID making the query
            query: The search query
            top_k: Number of top results to return
            target_country: Filter results to a specific country (optional)
        
        Returns:
            Dictionary with query results and relevant people
        """
        # Parse the query to understand intent
        parsed_query = await llm_service.parse_structured_query(query)
        
        # Create search vector from query
        query_vec = self.model.embed_text(query)
        
        # Find relevant people
        results = self.vstore.search(query_vec, top_k=top_k * 2)  # Get more for filtering
        
        # Apply geographical filtering if specified
        if target_country:
            results = self._filter_by_location(results, target_country)
        
        relevant_people: List[Dict[str, Any]] = []
        for candidate_id, score in results:
            if candidate_id == user_id:  # Skip the querying user
                continue
                
            candidate = store.get_user(candidate_id)
            if not candidate:
                continue
                
            relevant_people.append({
                "user_id": candidate.user_id,
                "name": candidate.name,
                "headline": candidate.headline or "",
                "skills": candidate.skills or [],
                "goals": candidate.goals or [],
                "location": candidate.location or "Location not specified",
                "score": score
            })
            
            if len(relevant_people) >= top_k:
                break
        
        # Generate contextual explanation
        user = store.get_user(user_id)
        user_context = {
            "name": user.name if user else "Unknown",
            "query": query,
            "intent": parsed_query.get("intent", "general_search"),
            "location_filter": target_country or "Worldwide"
        }
        
        explanation = await self._generate_explanation(user_context, relevant_people, parsed_query)
        
        return {
            "query": query,
            "intent": parsed_query.get("intent"),
            "location_filter": target_country or "Worldwide",
            "relevant_people": relevant_people,
            "explanation": explanation,
            "total_matches": len(relevant_people)
        }

    async def _generate_explanation(
        self, 
        user_context: Dict[str, Any], 
        people: List[Dict[str, Any]], 
        parsed_query: Dict[str, Any]
    ) -> str:
        """Generate explanation for why these people are relevant"""
        system_prompt = """You are a networking advisor explaining search results. 
        Provide a clear, helpful explanation of why these people are relevant to the user's query."""
        
        user_prompt = f"""
        User Context: {user_context}
        Query Intent: {parsed_query.get('intent', 'general')}
        Found People: {[p['name'] for p in people[:3]]}
        
        Explain why these connections are relevant and how they could help.
        """
        
        return await llm_service.generate_response(system_prompt, user_prompt, max_tokens=400)


# Global agent instance
deep_exploration_agent = DeepExplorationAgent()
