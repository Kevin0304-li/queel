from __future__ import annotations

from typing import List, Dict, Any, Optional
from ..core import store, User
from ..core.embeddings import get_embedding_model
from ..core.enhanced_embeddings import enhanced_user_embeddings
from ..core.vector_store import InMemoryVectorStore
from ..core.llm import llm_service


class Job:
    def __init__(self, job_id: str, title: str, description: str, requirements: List[str], company: str = ""):
        self.job_id = job_id
        self.title = title
        self.description = description
        self.requirements = requirements
        self.company = company


class JobAnalysisAgent:
    """Analyzes job postings to extract requirements and create ideal candidate profiles"""
    
    async def analyze_job(self, job: Job) -> Dict[str, Any]:
        """Analyze a job posting to extract structured requirements"""
        system_prompt = """You are a job analysis expert. Extract key information from job postings.
        Return JSON with: {"key_skills": [...], "experience_level": "...", "must_haves": [...], "nice_to_haves": [...]}"""
        
        user_prompt = f"""
        Job Title: {job.title}
        Company: {job.company}
        Description: {job.description}
        Listed Requirements: {job.requirements}
        
        Extract and structure the job requirements.
        """
        
        response = await llm_service.generate_response(system_prompt, user_prompt, max_tokens=600)
        
        try:
            import json
            analysis = json.loads(response)
        except json.JSONDecodeError:
            # Fallback analysis
            analysis = {
                "key_skills": job.requirements[:5],
                "experience_level": "mid-level",
                "must_haves": job.requirements[:3],
                "nice_to_haves": job.requirements[3:]
            }
        
        return {
            "job_id": job.job_id,
            "analysis": analysis,
            "ideal_candidate_text": f"{job.title} {' '.join(analysis.get('key_skills', []))} {analysis.get('experience_level', '')}"
        }


class CandidateSourcingAgent:
    """Sources potential candidates from the user base"""
    
    def __init__(self, use_production: bool = True) -> None:
        self.model = get_embedding_model(use_production=use_production)
        self.vstore = InMemoryVectorStore(dimension=self.model.dimension)
        self.invitation_callbacks = []

    def _user_to_text(self, user: User) -> str:
        # Use enhanced embeddings that include video transcript for better candidate matching
        return enhanced_user_embeddings.user_to_enhanced_text(user, include_video_transcript=True)

    def rebuild_index(self) -> None:
        """Rebuild the vector index with current users"""
        self.vstore.items.clear()
        for user in store.list_users():
            text = self._user_to_text(user)
            vec = self.model.embed_text(text)
            self.vstore.upsert(user.user_id, vec, {"name": user.name})

    def add_invitation_callback(self, callback):
        """Add callback for sending invitations"""
        self.invitation_callbacks.append(callback)

    async def _send_invitation(self, candidate: Dict[str, Any], job: Job, invitation_message: str):
        """Send invitation to candidate"""
        for callback in self.invitation_callbacks:
            try:
                await callback(candidate["user_id"], job, invitation_message)
            except Exception as e:
                print(f"Invitation callback error: {e}")

    def _score_candidate_preliminary(self, candidate: Dict[str, Any], requirements: List[str]) -> float:
        """Quick preliminary scoring based on skills matching (no LLM calls)"""
        candidate_skills = set(skill.lower() for skill in candidate.get("skills", []))
        requirements_set = set(req.lower() for req in requirements)
        
        # Calculate skill overlap percentage
        if not requirements_set:
            return 0.5
        
        matching_skills = len(candidate_skills & requirements_set)
        total_requirements = len(requirements_set)
        skill_match_score = matching_skills / total_requirements
        
        return skill_match_score

    def _filter_top_candidates(
        self, 
        candidates: List[Dict[str, Any]], 
        requirements: List[str],
        threshold: float = 0.4
    ) -> List[Dict[str, Any]]:
        """First-pass filter: identify candidates above a threshold score"""
        scored_candidates = []
        
        for candidate in candidates:
            preliminary_score = self._score_candidate_preliminary(candidate, requirements)
            candidate["preliminary_score"] = preliminary_score
            
            if preliminary_score >= threshold:
                scored_candidates.append(candidate)
        
        # Sort by preliminary score and return top candidates
        sorted_candidates = sorted(scored_candidates, key=lambda x: x.get("preliminary_score", 0), reverse=True)
        return sorted_candidates

    def source_candidates(self, job_analysis: Dict[str, Any], top_k: int = 10) -> List[Dict[str, Any]]:
        """Find potential candidates for a job"""
        ideal_candidate_text = job_analysis.get("ideal_candidate_text", "")
        query_vec = self.model.embed_text(ideal_candidate_text)
        
        results = self.vstore.search(query_vec, top_k=top_k * 3)  # Get more for filtering
        
        candidates: List[Dict[str, Any]] = []
        for candidate_id, score in results:
            candidate = store.get_user(candidate_id)
            if not candidate:
                continue
                
            # For demo purposes, assume some users are "open to work"
            # In production, this would be a user preference
            is_open_to_work = hash(candidate_id) % 3 == 0  # Roughly 1/3 of users
            
            candidates.append({
                "user_id": candidate.user_id,
                "name": candidate.name,
                "headline": candidate.headline or "",
                "skills": candidate.skills or [],
                "goals": candidate.goals or [],
                "similarity_score": score,
                "is_open_to_work": is_open_to_work
            })
            
            if len(candidates) >= top_k * 2:
                break
        
        return candidates

    async def source_and_invite_candidates(
        self, 
        job: Job, 
        job_analysis: Dict[str, Any], 
        top_k: int = 10,
        auto_invite: bool = True,
        max_evaluations: int = 5
    ) -> Dict[str, Any]:
        """Source candidates with smart filtering and automatically invite the best ones
        
        This uses a two-stage approach:
        1. Quick preliminary filtering based on skills matching (no LLM)
        2. Evaluate only the top candidates to reduce costs
        
        Args:
            job: Job object
            job_analysis: Analyzed job requirements
            top_k: Number of initial candidates to source
            auto_invite: Whether to auto-invite candidates
            max_evaluations: Maximum number of candidates to evaluate (limits LLM calls)
        
        Returns:
            Sourcing and invitation results
        """
        candidates = self.source_candidates(job_analysis, top_k)
        
        # Stage 1: Quick preliminary filtering
        requirements = job_analysis.get("analysis", {}).get("key_skills", [])
        filtered_candidates = self._filter_top_candidates(
            candidates, 
            requirements,
            threshold=0.3  # Include candidates with 30% skill match for further evaluation
        )
        
        # Limit to top candidates for evaluation to reduce costs
        candidates_for_evaluation = filtered_candidates[:max_evaluations]
        
        invited_candidates = []
        open_to_work_candidates = [
            c for c in candidates_for_evaluation if c.get("is_open_to_work", False)
        ]
        
        if auto_invite:
            for candidate in open_to_work_candidates[:3]:  # Invite top 3 open-to-work candidates
                invitation_message = self._generate_invitation_message(candidate, job)
                
                # Send invitation
                await self._send_invitation(candidate, job, invitation_message)
                
                invited_candidates.append({
                    **candidate,
                    "invitation_sent": True,
                    "invitation_message": invitation_message
                })
        
        return {
            "total_sourced": len(candidates),
            "after_preliminary_filter": len(filtered_candidates),
            "open_to_work_count": len(open_to_work_candidates),
            "invited_count": len(invited_candidates),
            "invited_candidates": invited_candidates,
            "candidates_for_evaluation": candidates_for_evaluation,
            "all_candidates": candidates
        }

    def _generate_invitation_message(self, candidate: Dict[str, Any], job: Job) -> str:
        """Generate personalized invitation message"""
        return f"""Hi {candidate['name']},

We found your profile and believe you'd be a great fit for our {job.title} position at {job.company}.

Your background in {', '.join(candidate['skills'][:3])} aligns perfectly with what we're looking for. We'd love to have you apply for this opportunity.

Job Description: {job.description[:200]}...

This role requires: {', '.join(job.requirements[:3])}

If you're interested, please apply through our platform or reply to this message for more information.

Best regards,
{job.company} Recruiting Team"""


class ApplicationScreeningAgent:
    """Screens and evaluates job applications"""
    
    async def evaluate_candidate(self, job: Job, candidate: Dict[str, Any]) -> Dict[str, Any]:
        """Evaluate how well a candidate fits a job"""
        job_description = f"{job.title} at {job.company}\n{job.description}\nRequirements: {', '.join(job.requirements)}"
        
        candidate_profile = {
            "name": candidate["name"],
            "headline": candidate.get("headline", ""),
            "skills": candidate.get("skills", []),
            "goals": candidate.get("goals", [])
        }
        
        analysis = await llm_service.analyze_job_fit(job_description, candidate_profile)
        
        return {
            "candidate_id": candidate["user_id"],
            "candidate_name": candidate["name"],
            "fit_score": analysis.get("score", 0.5),
            "strengths": analysis.get("strengths", []),
            "gaps": analysis.get("gaps", []),
            "summary": analysis.get("summary", ""),
            "recommendation": "interview" if analysis.get("score", 0) > 0.7 else "maybe" if analysis.get("score", 0) > 0.5 else "pass"
        }


class RankingAgent:
    """Ranks candidates and provides hiring recommendations"""
    
    def rank_candidates(self, evaluations: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
        """Rank candidates by fit score and provide recommendations"""
        # Sort by fit score (descending)
        ranked = sorted(evaluations, key=lambda x: x.get("fit_score", 0), reverse=True)
        
        # Add ranking and next steps
        for i, candidate in enumerate(ranked):
            candidate["rank"] = i + 1
            
            score = candidate.get("fit_score", 0)
            if score > 0.8:
                candidate["priority"] = "high"
                candidate["next_steps"] = "Schedule interview immediately"
            elif score > 0.6:
                candidate["priority"] = "medium"
                candidate["next_steps"] = "Review resume and consider phone screen"
            else:
                candidate["priority"] = "low"
                candidate["next_steps"] = "Keep in talent pool for future roles"
        
        return ranked


class AgenticHiringAgent:
    """Main agent interface for the agentic hiring system"""
    
    def __init__(self, use_production: bool = True):
        self.hiring_system = AgenticHiringSystem(use_production=use_production)
    
    async def process_job_posting(
        self, 
        job_description: str, 
        company_id: str = None, 
        top_k: int = 20,
        max_evaluations: int = 5
    ) -> Dict[str, Any]:
        """Process a job posting and return ranked candidates
        
        Args:
            job_description: Full job description text
            company_id: Company ID (optional)
            top_k: Initial number of candidates to source
            max_evaluations: Maximum number of candidates to evaluate (cost control)
        
        Returns:
            Dictionary with ranked candidates and hiring recommendations
        """
        # Create a job object from the description
        job_id = f"job_{hash(job_description) % 10000}"
        
        # Extract job title from description (simple heuristic)
        lines = job_description.strip().split('\n')
        job_title = lines[0] if lines else "Open Position"
        
        # Extract requirements (simple parsing)
        requirements = self._extract_requirements(job_description)
        
        # Get company name
        company_name = f"Company {company_id}" if company_id else "Hiring Company"
        
        # Create job object
        job = Job(
            job_id=job_id,
            title=job_title,
            description=job_description,
            requirements=requirements,
            company=company_name
        )
        
        # Process through the hiring system
        result = await self.hiring_system.process_job_posting(
            job=job,
            source_candidates=True,
            auto_invite=False,  # Don't auto-invite for web demo
            max_evaluations=max_evaluations
        )
        
        # Format results for web interface
        ranked_candidates = result.get("evaluated_candidates", [])
        
        return {
            "job_id": job_id,
            "job_title": job_title,
            "company": company_name,
            "job_analysis": result.get("analysis", {}),
            "sourcing_summary": result.get("sourcing_summary", {}),
            "total_candidates": result.get("sourced_candidates", 0),
            "candidates_evaluated": result.get("candidates_evaluated", 0),
            "ranked_candidates": [
                {
                    "user_id": candidate["candidate_id"],
                    "name": candidate["candidate_name"],
                    "headline": self._get_candidate_headline(candidate["candidate_id"]),
                    "fit_score": f"{candidate['fit_score']:.3f}",
                    "reasoning": candidate.get("summary", "Good potential fit"),
                    "rank": candidate.get("rank", 0),
                    "recommendation": candidate.get("recommendation", "review")
                }
                for candidate in ranked_candidates[:top_k]
            ],
            "processing_summary": {
                "candidates_analyzed": len(ranked_candidates),
                "high_priority": len([c for c in ranked_candidates if c.get("priority") == "high"]),
                "recommended_interviews": len([c for c in ranked_candidates if c.get("recommendation") == "interview"]),
                "efficiency_note": f"Evaluated only {result.get('candidates_evaluated', 0)} top candidates to optimize cost and speed"
            }
        }
    
    def _extract_requirements(self, job_description: str) -> List[str]:
        """Extract requirements from job description"""
        requirements = []
        
        # Look for common requirement patterns
        lines = job_description.lower().split('\n')
        
        # Common skills and technologies
        common_skills = [
            "python", "javascript", "java", "react", "node.js", "sql", "aws", "docker",
            "machine learning", "data science", "product management", "leadership",
            "communication", "problem solving", "teamwork", "agile", "scrum"
        ]
        
        for line in lines:
            for skill in common_skills:
                if skill in line and skill not in [r.lower() for r in requirements]:
                    requirements.append(skill.title())
        
        # If no specific skills found, add generic requirements
        if not requirements:
            requirements = ["Relevant experience", "Strong communication", "Team collaboration"]
        
        return requirements[:10]  # Limit to top 10
    
    def _get_candidate_headline(self, candidate_id: str) -> str:
        """Get candidate headline from store"""
        candidate = store.get_user(candidate_id)
        return candidate.headline if candidate and candidate.headline else "Professional"


class AgenticHiringSystem:
    """Complete hiring system that coordinates all hiring agents"""
    
    def __init__(self, use_production: bool = True):
        self.job_analyzer = JobAnalysisAgent()
        self.candidate_sourcer = CandidateSourcingAgent(use_production=use_production)
        self.application_screener = ApplicationScreeningAgent()
        self.ranking_agent = RankingAgent()
        self.jobs: Dict[str, Job] = {}
    
    def add_job(self, job: Job) -> None:
        """Add a job posting to the system"""
        self.jobs[job.job_id] = job
    
    async def process_job_posting(
        self, 
        job: Job, 
        source_candidates: bool = True,
        auto_invite: bool = True,
        max_evaluations: int = 5
    ) -> Dict[str, Any]:
        """Complete job processing pipeline with optimized candidate evaluation
        
        This implements a cost-effective strategy:
        1. Job analysis to extract requirements
        2. Candidate sourcing with preliminary filtering
        3. Selective evaluation of only the most promising candidates
        4. Ranking and recommendations
        
        Args:
            job: Job object
            source_candidates: Whether to source candidates
            auto_invite: Whether to auto-invite candidates
            max_evaluations: Maximum candidates to evaluate (reduces LLM calls)
        
        Returns:
            Complete hiring pipeline results
        """
        # Step 1: Analyze the job
        job_analysis = await self.job_analyzer.analyze_job(job)
        
        result = {
            "job_id": job.job_id,
            "job_title": job.title,
            "company": job.company,
            "analysis": job_analysis
        }
        
        if source_candidates:
            # Step 2: Source candidates with smart filtering (no expensive LLM calls yet)
            self.candidate_sourcer.rebuild_index()  # Refresh the index
            sourcing_result = await self.candidate_sourcer.source_and_invite_candidates(
                job=job,
                job_analysis=job_analysis,
                top_k=10,
                auto_invite=auto_invite,
                max_evaluations=max_evaluations
            )
            
            sourcing_summary = {
                "total_sourced": sourcing_result["total_sourced"],
                "after_preliminary_filter": sourcing_result["after_preliminary_filter"],
                "strategy": "Two-stage filtering: vector similarity + skills matching"
            }
            
            # Step 3: Evaluate only the most promising candidates
            evaluations = []
            candidates_for_evaluation = sourcing_result["candidates_for_evaluation"]
            
            for candidate in candidates_for_evaluation:
                evaluation = await self.application_screener.evaluate_candidate(job, candidate)
                evaluations.append(evaluation)
            
            # Step 4: Rank candidates
            ranked_candidates = self.ranking_agent.rank_candidates(evaluations)
            
            result.update({
                "sourced_candidates": sourcing_result["total_sourced"],
                "candidates_evaluated": len(evaluations),
                "open_to_work_candidates": sourcing_result["open_to_work_count"],
                "invitations_sent": sourcing_result["invited_count"],
                "invited_candidates": sourcing_result["invited_candidates"],
                "evaluated_candidates": ranked_candidates,
                "top_recommendation": ranked_candidates[0] if ranked_candidates else None,
                "sourcing_summary": sourcing_summary
            })
        
        return result


# Global hiring system instance
hiring_system = AgenticHiringSystem()
