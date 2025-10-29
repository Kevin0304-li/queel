from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional
import os
from ..core import store, User
from ..core.bi_layer import bi_layer
from ..agents.auto_networking import auto_networking_agent
from ..agents.deep_exploration import deep_exploration_agent
from ..agents.career_guidance import career_guidance_agent
from ..agents.agentic_hiring import hiring_system, Job


def create_app() -> FastAPI:
    app = FastAPI(
        title="Queel Agentic AI System", 
        version="1.0.0",
        description="AI-powered professional networking platform"
    )

    # Mount static files
    static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "static")
    if os.path.exists(static_dir):
        app.mount("/static", StaticFiles(directory=static_dir), name="static")

    # Initialize BI layer on startup (only if empty)
    @app.on_event("startup")
    async def startup_event():
        # Only rebuild if BI layer has never been built
        if not hasattr(bi_layer, '_initialized') or not bi_layer._initialized:
            await bi_layer.rebuild_all()
            bi_layer._initialized = True

    # Serve the web interface
    @app.get("/")
    async def serve_web_interface():
        static_dir = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(__file__))), "static")
        index_path = os.path.join(static_dir, "index.html")
        if os.path.exists(index_path):
            return FileResponse(index_path)
        else:
            return {"message": "Queel API is running", "docs": "/docs", "web_interface": "Web interface not found"}

    @app.get("/health")
    async def health() -> dict:
        return {"status": "ok", "message": "Queel API is running"}

    # User Management
    class UserIn(BaseModel):
        user_id: str
        name: str
        headline: Optional[str] = None
        skills: Optional[List[str]] = None
        goals: Optional[List[str]] = None

    @app.post("/users", tags=["Users"])
    async def upsert_user(user: UserIn) -> dict:
        store.upsert_user(User(**user.dict()))
        # Don't auto-rebuild BI layer on every user add (too expensive)
        # Use POST /bi/rebuild endpoint to manually trigger rebuild
        return {"ok": True, "user_id": user.user_id}

    @app.get("/users", tags=["Users"])
    async def list_users() -> List[dict]:
        return [u.__dict__ for u in store.list_users()]

    @app.get("/users/{user_id}", tags=["Users"])
    async def get_user(user_id: str) -> dict:
        user = store.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        return user.__dict__

    # Auto-Networking Agent
    @app.post("/auto-networking/rebuild", tags=["Auto-Networking"])
    async def rebuild_networking_index() -> dict:
        auto_networking_agent.rebuild_index()
        return {"ok": True, "message": "Auto-networking index rebuilt"}

    @app.get("/auto-networking/{user_id}", tags=["Auto-Networking"])
    async def get_networking_suggestions(user_id: str, top_k: int = 5) -> dict:
        if not store.get_user(user_id):
            raise HTTPException(status_code=404, detail="User not found")
        
        # Try to get from BI cache first
        cached_matches = bi_layer.get_user_matches(user_id, limit=top_k)
        if cached_matches and len(cached_matches) > 0:
            return {
                "user_id": user_id,
                "suggestions": cached_matches,
                "source": "bi_cache"
            }
        
        # Fallback to real-time computation
        auto_networking_agent.rebuild_index()  # Ensure fresh index
        suggestions = await auto_networking_agent.suggest_matches(user_id=user_id, top_k=top_k)
        return {
            "user_id": user_id,
            "suggestions": suggestions,
            "source": "real_time"
        }

    # Deep Exploration Agent
    @app.post("/deep-exploration/query", tags=["Deep Exploration"])
    async def deep_exploration_query(user_id: str, query: str, top_k: int = 5) -> dict:
        if not store.get_user(user_id):
            raise HTTPException(status_code=404, detail="User not found")
        
        deep_exploration_agent.rebuild_index()  # Ensure fresh index
        result = await deep_exploration_agent.answer_query(user_id, query, top_k)
        return result

    # Career Guidance Agent
    @app.post("/career-guidance/roadmap", tags=["Career Guidance"])
    async def get_career_roadmap(user_id: str, target_role: str) -> dict:
        if not store.get_user(user_id):
            raise HTTPException(status_code=404, detail="User not found")
        
        career_guidance_agent.rebuild_index()  # Ensure fresh index
        roadmap = await career_guidance_agent.get_career_roadmap(user_id, target_role)
        return roadmap

    # Agentic Hiring
    class JobIn(BaseModel):
        job_id: str
        title: str
        description: str
        requirements: List[str]
        company: Optional[str] = ""

    @app.post("/hiring/jobs", tags=["Agentic Hiring"])
    async def post_job(job_data: JobIn, auto_source: bool = True, auto_invite: bool = True) -> dict:
        job = Job(**job_data.dict())
        hiring_system.add_job(job)
        
        # Process the job posting with invitations
        result = await hiring_system.process_job_posting(
            job, 
            source_candidates=auto_source,
            auto_invite=auto_invite
        )
        return result

    @app.get("/hiring/jobs", tags=["Agentic Hiring"])
    async def list_jobs() -> dict:
        jobs = [
            {
                "job_id": job.job_id,
                "title": job.title,
                "company": job.company,
                "description": job.description[:200] + "..." if len(job.description) > 200 else job.description
            }
            for job in hiring_system.jobs.values()
        ]
        return {"jobs": jobs, "total": len(jobs)}

    # Business Intelligence Layer
    @app.get("/bi/summary", tags=["Business Intelligence"])
    async def get_bi_summary() -> dict:
        if bi_layer.needs_refresh():
            await bi_layer.rebuild_all()
        return bi_layer.get_bi_summary()

    @app.get("/bi/skill-clusters", tags=["Business Intelligence"])
    async def get_skill_clusters() -> dict:
        if bi_layer.needs_refresh():
            await bi_layer.rebuild_all()
        return {"skill_clusters": bi_layer.get_skill_clusters()}

    @app.get("/bi/career-paths", tags=["Business Intelligence"])
    async def get_career_paths() -> dict:
        if bi_layer.needs_refresh():
            await bi_layer.rebuild_all()
        return {"career_paths": bi_layer.get_career_paths()}

    @app.get("/bi/industry-insights", tags=["Business Intelligence"])
    async def get_industry_insights() -> dict:
        if bi_layer.needs_refresh():
            await bi_layer.rebuild_all()
        return {"industry_insights": bi_layer.get_industry_insights()}

    @app.post("/bi/rebuild", tags=["Business Intelligence"])
    async def rebuild_bi_layer() -> dict:
        await bi_layer.rebuild_all()
        return {"ok": True, "message": "BI layer rebuilt successfully"}

    # Add networking goals endpoints for full functionality
    from ..agents.auto_networking import NetworkingGoal, AutoNetworkingAgent
    
    networking_agent = AutoNetworkingAgent()

    @app.get("/networking/goals", tags=["Auto-Networking"])
    async def get_networking_goals():
        """Get available networking goals"""
        return {
            "goals": [
                {
                    "value": goal.value,
                    "label": goal.value.replace("_", " ").title(),
                    "description": f"Connect with professionals for {goal.value.replace('_', ' ')}"
                }
                for goal in NetworkingGoal
            ]
        }

    @app.get("/networking/regions", tags=["Auto-Networking"])
    async def get_networking_regions():
        """Get available networking regions"""
        return {
            "regions": [
                {"value": "region_agnostic", "label": "Region Agnostic"},
                {"value": "north_america", "label": "North America"},
                {"value": "europe", "label": "Europe"},
                {"value": "asia_pacific", "label": "Asia Pacific"},
                {"value": "latin_america", "label": "Latin America"},
                {"value": "middle_east_africa", "label": "Middle East & Africa"},
                {"value": "united_states", "label": "United States"},
                {"value": "canada", "label": "Canada"},
                {"value": "united_kingdom", "label": "United Kingdom"},
                {"value": "germany", "label": "Germany"},
                {"value": "france", "label": "France"},
            ]
        }

    @app.post("/networking/session", tags=["Auto-Networking"])
    async def start_networking_session(
        goal: str,
        region: Optional[str] = None,
        top_k: int = 5
    ):
        """Start an AI-powered networking session"""
        try:
            # Convert string goal to enum
            networking_goal = NetworkingGoal(goal)
            
            # For demo purposes, use a test user
            user_id = "demo_user"
            if not store.get_user(user_id):
                # Create a demo user if none exists
                demo_user = User(
                    user_id=user_id,
                    name="Demo User",
                    headline="Software Professional",
                    skills=["python", "networking", "ai"],
                    goals=["career growth", "learning"]
                )
                store.upsert_user(demo_user)
            
            # Rebuild networking index
            networking_agent.rebuild_index()
            
            # Conduct networking session
            result = await networking_agent.conduct_networking_session(
                user_id=user_id,
                goal=networking_goal,
                region=region,
                top_k=top_k
            )
            
            return result
            
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid goal: {goal}")
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))

    return app


