from __future__ import annotations

from typing import List, Dict, Any
from ..core import store, User
from ..core.embeddings import get_embedding_model
from ..core.vector_store import InMemoryVectorStore
from ..core.llm import llm_service


class CareerGuidanceAgent:
    """Agent for providing personalized career roadmaps and advice"""
    
    def __init__(self, use_production: bool = True) -> None:
        self.model = get_embedding_model(use_production=use_production)
        self.vstore = InMemoryVectorStore(dimension=self.model.dimension)

    def _user_to_text(self, user: User) -> str:
        parts = [user.name or "", user.headline or ""]
        parts += (user.skills or [])
        parts += (user.goals or [])
        return " | ".join(parts)

    def rebuild_index(self) -> None:
        """Rebuild the vector index with current users"""
        self.vstore.items.clear()
        for user in store.list_users():
            text = self._user_to_text(user)
            vec = self.model.embed_text(text)
            self.vstore.upsert(user.user_id, vec, {"name": user.name})

    async def generate_career_roadmap(self, user_id: str, target_role: str, target_industry: str = None) -> Dict[str, Any]:
        """Generate a comprehensive career roadmap for the user"""
        # Rebuild index to ensure fresh data
        self.rebuild_index()
        
        user = store.get_user(user_id)
        if not user:
            return {"error": "User not found"}

        # Get detailed career roadmap
        roadmap_data = await self.get_career_roadmap(user_id, target_role)
        
        if "error" in roadmap_data:
            return roadmap_data
        
        # Convert roadmap into structured steps
        steps = self._create_roadmap_steps(user, target_role, roadmap_data, target_industry)
        
        # Add networking recommendations
        networking_contacts = self._get_networking_contacts(roadmap_data.get("role_models", []))
        
        return {
            "user_id": user_id,
            "target_role": target_role,
            "target_industry": target_industry,
            "current_skills": user.skills or [],
            "steps": steps,
            "skill_gaps": roadmap_data.get("skill_gaps", []),
            "recommended_certifications": roadmap_data.get("certifications_and_education", {}),
            "networking_contacts": networking_contacts,
            "timeline_estimate": self._estimate_timeline(steps),
            "success_factors": self._get_success_factors(target_role, roadmap_data)
        }

    def _create_roadmap_steps(self, user: User, target_role: str, roadmap_data: Dict[str, Any], target_industry: str = None) -> List[Dict[str, Any]]:
        """Create structured roadmap steps"""
        steps = []
        
        # Step 1: Skill Development
        skill_gaps = roadmap_data.get("skill_gaps", [])[:5]  # Top 5 gaps
        if skill_gaps:
            steps.append({
                "title": "Develop Key Skills",
                "description": f"Focus on acquiring: {', '.join(skill_gaps[:3])}",
                "timeline": "3-6 months",
                "priority": "high",
                "action_items": [f"Learn {skill}" for skill in skill_gaps[:3]]
            })
        
        # Step 2: Get Certified
        certifications = roadmap_data.get("certifications_and_education", {}).get("certifications", [])
        if certifications:
            steps.append({
                "title": "Obtain Relevant Certifications",
                "description": f"Pursue certifications: {', '.join(certifications[:2])}",
                "timeline": "2-4 months",
                "priority": "medium",
                "action_items": certifications[:2]
            })
        
        # Step 3: Gain Experience
        company_types = roadmap_data.get("recommended_company_types", {}).get("company_types", [])
        steps.append({
            "title": "Gain Relevant Experience",
            "description": f"Seek opportunities at {company_types[0] if company_types else 'relevant companies'}",
            "timeline": "6-12 months",
            "priority": "high",
            "action_items": ["Apply to target companies", "Take on relevant projects", "Seek stretch assignments"]
        })
        
        # Step 4: Build Network
        role_models = roadmap_data.get("role_models", [])
        steps.append({
            "title": "Expand Professional Network",
            "description": "Connect with industry professionals and potential mentors",
            "timeline": "Ongoing",
            "priority": "medium",
            "action_items": [
                f"Connect with professionals like {role_models[0]['name']}" if role_models else "Connect with industry leaders",
                "Attend industry events",
                "Join professional communities"
            ]
        })
        
        # Step 5: Apply for Target Role
        steps.append({
            "title": f"Apply for {target_role} Positions",
            "description": "Leverage your new skills and network to secure target role",
            "timeline": "After completing steps 1-3",
            "priority": "high",
            "action_items": [
                "Update resume with new skills",
                "Practice role-specific interviews",
                "Leverage network for referrals"
            ]
        })
        
        return steps

    def _get_networking_contacts(self, role_models: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Get networking contact recommendations"""
        contacts = []
        
        for model in role_models[:3]:
            contacts.append({
                "name": model["name"],
                "headline": model["headline"],
                "reason": "Has achieved your target role",
                "connection_strategy": "Request informational interview about career path"
            })
        
        return contacts

    def _estimate_timeline(self, steps: List[Dict[str, Any]]) -> str:
        """Estimate overall timeline for career transition"""
        # Simple heuristic based on number of steps and their complexity
        if len(steps) <= 3:
            return "6-12 months"
        elif len(steps) <= 5:
            return "12-18 months"
        else:
            return "18-24 months"

    def _get_success_factors(self, target_role: str, roadmap_data: Dict[str, Any]) -> List[str]:
        """Get key success factors for the career transition"""
        factors = []
        
        # Based on skill gaps
        skill_gaps = roadmap_data.get("skill_gaps", [])
        if skill_gaps:
            factors.append(f"Master key skills: {', '.join(skill_gaps[:2])}")
        
        # Based on role models
        role_models = roadmap_data.get("role_models", [])
        if role_models:
            factors.append("Learn from successful professionals in the field")
        
        # Generic success factors
        factors.extend([
            "Build a strong professional network",
            "Gain hands-on experience through projects",
            "Stay updated with industry trends",
            "Develop both technical and soft skills"
        ])
        
        return factors[:5]  # Top 5 factors

    async def get_career_roadmap(self, user_id: str, target_role: str) -> Dict[str, Any]:
        """Generate a personalized career roadmap"""
        user = store.get_user(user_id)
        if not user:
            return {"error": "User not found"}

        # Find users with similar profiles who have achieved the target role
        target_query = f"{target_role} professional experience"
        target_vec = self.model.embed_text(target_query)
        
        # Search for professionals in target role
        similar_professionals = self.vstore.search(target_vec, top_k=10)
        
        # Filter for users who match target role in their headline
        role_matches: List[Dict[str, Any]] = []
        for candidate_id, score in similar_professionals:
            if candidate_id == user_id:
                continue
                
            candidate = store.get_user(candidate_id)
            if not candidate:
                continue
                
            # Check if candidate has target role in headline
            headline = (candidate.headline or "").lower()
            if any(word in headline for word in target_role.lower().split()):
                role_matches.append({
                    "user_id": candidate.user_id,
                    "name": candidate.name,
                    "headline": candidate.headline,
                    "skills": candidate.skills or [],
                    "goals": candidate.goals or [],
                    "similarity_score": score
                })
        
        # Find users with similar starting point to current user
        user_vec = self.model.embed_text(self._user_to_text(user))
        similar_backgrounds = self.vstore.search(user_vec, top_k=10)
        
        similar_peers: List[Dict[str, Any]] = []
        for candidate_id, score in similar_backgrounds:
            if candidate_id == user_id:
                continue
                
            candidate = store.get_user(candidate_id)
            if not candidate:
                continue
                
            similar_peers.append({
                "user_id": candidate.user_id,
                "name": candidate.name,
                "headline": candidate.headline,
                "skills": candidate.skills or [],
                "goals": candidate.goals or [],
                "similarity_score": score
            })

        # Generate career advice using LLM
        user_profile = {
            "name": user.name,
            "headline": user.headline,
            "skills": user.skills or [],
            "goals": user.goals or []
        }
        
        advice = await llm_service.generate_career_advice(
            user_profile=user_profile,
            target_role=target_role,
            similar_paths=role_matches[:3]
        )
        
        # Identify skill gaps
        target_skills = set()
        for professional in role_matches[:5]:
            target_skills.update(professional.get("skills", []))
        
        current_skills = set(user.skills or [])
        skill_gaps = list(target_skills - current_skills)
        
        # Generate certifications and education recommendations
        certifications_recommendations = await self._generate_certification_recommendations(
            target_role, skill_gaps, role_matches
        )
        
        # Generate company type recommendations
        company_recommendations = await self._generate_company_recommendations(
            target_role, role_matches
        )
        
        return {
            "user_id": user_id,
            "target_role": target_role,
            "current_profile": user_profile,
            "roadmap": advice,
            "skill_gaps": skill_gaps[:10],  # Top 10 missing skills
            "certifications_and_education": certifications_recommendations,
            "recommended_company_types": company_recommendations,
            "role_models": role_matches[:3],
            "similar_peers": similar_peers[:3],
            "networking_suggestions": self._generate_networking_tips(role_matches[:3])
        }

    def _generate_networking_tips(self, role_models: List[Dict[str, Any]]) -> List[str]:
        """Generate networking tips based on role models"""
        tips = []
        
        if role_models:
            tips.append(f"Connect with professionals like {role_models[0]['name']} who have experience in your target role")
            
        if len(role_models) > 1:
            tips.append("Look for mentors who have made similar career transitions")
            
        tips.append("Join professional communities and attend industry events")
        tips.append("Engage with content from thought leaders in your target field")
        
        return tips

    async def _generate_certification_recommendations(
        self, 
        target_role: str, 
        skill_gaps: List[str],
        role_matches: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate certification and education recommendations"""
        
        # Use LLM to generate recommendations
        system_prompt = """You are a career advisor specializing in professional development. 
        Recommend specific certifications, courses, and educational programs based on target role and skill gaps.
        Return JSON with: {"certifications": [...], "courses": [...], "degrees": [...], "online_resources": [...]}"""
        
        user_prompt = f"""
        Target Role: {target_role}
        Skill Gaps: {', '.join(skill_gaps[:5])}
        Similar Professionals: {[p['name'] + ' - ' + p['headline'] for p in role_matches[:2]]}
        
        Recommend specific certifications, courses, and educational programs to help achieve this role.
        """
        
        response = await llm_service.generate_response(system_prompt, user_prompt, max_tokens=500)
        
        try:
            import json
            recommendations = json.loads(response)
        except json.JSONDecodeError:
            # Fallback recommendations based on common patterns
            recommendations = {
                "certifications": self._get_common_certifications(target_role),
                "courses": [f"{skill} fundamentals" for skill in skill_gaps[:3]],
                "degrees": self._get_relevant_degrees(target_role),
                "online_resources": ["Coursera", "LinkedIn Learning", "Udacity"]
            }
        
        return recommendations

    async def _generate_company_recommendations(
        self, 
        target_role: str,
        role_matches: List[Dict[str, Any]]
    ) -> Dict[str, Any]:
        """Generate company type and size recommendations"""
        
        system_prompt = """You are a career strategist. Recommend types of companies and industries 
        where someone can gain experience for a target role.
        Return JSON with: {"company_types": [...], "company_sizes": [...], "industries": [...], "rationale": "..."}"""
        
        user_prompt = f"""
        Target Role: {target_role}
        Successful Professionals: {[p['headline'] for p in role_matches[:3]]}
        
        Recommend types of companies, company sizes, and industries to gain relevant experience.
        """
        
        response = await llm_service.generate_response(system_prompt, user_prompt, max_tokens=400)
        
        try:
            import json
            recommendations = json.loads(response)
        except json.JSONDecodeError:
            # Fallback recommendations
            recommendations = {
                "company_types": self._get_company_types(target_role),
                "company_sizes": ["Mid-size (50-500)", "Large (500+)", "Startup (10-50)"],
                "industries": self._get_relevant_industries(target_role),
                "rationale": f"These company types offer diverse experiences relevant to {target_role}"
            }
        
        return recommendations

    def _get_common_certifications(self, target_role: str) -> List[str]:
        """Get common certifications for a role"""
        role_lower = target_role.lower()
        
        cert_mapping = {
            "engineer": ["AWS Certified Solutions Architect", "Google Cloud Professional"],
            "manager": ["PMP", "Scrum Master (CSM)", "Six Sigma"],
            "developer": ["AWS Certified Developer", "Oracle Certified Professional"],
            "designer": ["Adobe Certified Expert", "UX Certification (Nielsen Norman)"],
            "analyst": ["Google Analytics Certification", "Tableau Desktop Specialist"],
            "security": ["CISSP", "CEH", "CompTIA Security+"],
            "data": ["Google Data Analytics Certificate", "Microsoft Azure Data Scientist"]
        }
        
        for key, certs in cert_mapping.items():
            if key in role_lower:
                return certs
        
        return ["Industry-specific certifications", "Professional development courses"]

    def _get_relevant_degrees(self, target_role: str) -> List[str]:
        """Get relevant degrees for a role"""
        role_lower = target_role.lower()
        
        if "engineer" in role_lower or "developer" in role_lower:
            return ["Computer Science", "Software Engineering", "Information Technology"]
        elif "data" in role_lower:
            return ["Data Science", "Statistics", "Computer Science with ML focus"]
        elif "manager" in role_lower:
            return ["MBA", "Business Administration", "Project Management"]
        elif "designer" in role_lower:
            return ["Graphic Design", "HCI", "Digital Media"]
        else:
            return ["Relevant bachelor's degree", "Master's in field", "Professional certifications"]

    def _get_company_types(self, target_role: str) -> List[str]:
        """Get recommended company types"""
        role_lower = target_role.lower()
        
        if "startup" in role_lower or "founder" in role_lower:
            return ["Fast-growing startups", "Venture-backed companies", "Small tech companies"]
        elif "senior" in role_lower or "lead" in role_lower:
            return ["Established tech companies", "Fortune 500", "Industry leaders"]
        else:
            return ["Mid-size companies", "Growth-stage startups", "Established corporations"]

    def _get_relevant_industries(self, target_role: str) -> List[str]:
        """Get relevant industries"""
        role_lower = target_role.lower()
        
        if "fintech" in role_lower or "finance" in role_lower:
            return ["Financial Services", "Banking", "Fintech"]
        elif "health" in role_lower or "medical" in role_lower:
            return ["Healthcare", "Biotech", "Health Tech"]
        else:
            return ["Technology", "Software", "Consulting", "Enterprise"]


# Global agent instance
career_guidance_agent = CareerGuidanceAgent()
