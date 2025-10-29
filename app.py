"""
Queel AutoNetworking Web Application
Real implementation of all 4 core features:
1. Auto-Networking
2. Deep Exploration  
3. Career Guidance
4. Agentic Hiring
"""
import os
import asyncio
import uvicorn
from fastapi import FastAPI, HTTPException, Request
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
import logging

# Set environment variables for configuration
os.environ.setdefault("OPENAI_API_KEY", "")  # Set via environment variable
os.environ.setdefault("DATABASE_URL", "sqlite+aiosqlite:///./queel.db")

from queel.agents.auto_networking import AutoNetworkingAgent, NetworkingGoal
from queel.agents.deep_exploration import DeepExplorationAgent
from queel.agents.career_guidance import CareerGuidanceAgent
from queel.agents.agentic_hiring import AgenticHiringAgent
from queel.core.taxonomy import EnhancedUserProfile, EnhancedJob, EnhancedCompany
from queel.core import store

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Queel AutoNetworking Platform",
    description="AI-Powered Professional Networking & Career Platform",
    version="1.0.0"
)

# Mount static files and templates
app.mount("/static", StaticFiles(directory="static"), name="static")
templates = Jinja2Templates(directory="templates")

# Initialize core system and agents
auto_networking = AutoNetworkingAgent(use_production=False)  # Use simple embeddings
deep_exploration = DeepExplorationAgent(use_production=False)
career_guidance = CareerGuidanceAgent(use_production=False)
agentic_hiring = AgenticHiringAgent(use_production=False)

# Pydantic models for API requests
class NetworkingRequest(BaseModel):
    user_id: str
    goal: str
    region: Optional[str] = None
    top_k: int = 10

class ExplorationQuery(BaseModel):
    query: str
    user_id: Optional[str] = None
    target_country: Optional[str] = None

class CareerGuidanceRequest(BaseModel):
    user_id: str
    target_role: str
    target_industry: Optional[str] = None

class HiringRequest(BaseModel):
    job_description: str
    company_id: Optional[str] = None
    top_k: int = 20

class UserProfileRequest(BaseModel):
    name: str
    email: str
    headline: str
    skills: List[str]
    experience_years: int
    industry: str
    location: str
    goals: List[str]

@app.get("/", response_class=HTMLResponse)
async def root(request: Request):
    """Main dashboard page"""
    return templates.TemplateResponse("index.html", {"request": request})

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {"status": "healthy", "message": "Queel AutoNetworking Platform is running"}

# =============================================================================
# 🧩 1. AUTO-NETWORKING FEATURE
# =============================================================================

@app.post("/api/auto-networking")
async def auto_networking_endpoint(request: NetworkingRequest):
    """
    Auto-Networking: Automatically connects users to relevant peers, mentors, or collaborators
    """
    try:
        # Validate networking goal
        try:
            goal = NetworkingGoal(request.goal.lower())
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid networking goal: {request.goal}")
        
        # Rebuild index to ensure fresh data
        auto_networking.rebuild_index()
        
        # Conduct networking session
        result = await auto_networking.conduct_networking_session(
            user_id=request.user_id,
            goal=goal,
            region=request.region,
            top_k=request.top_k
        )
        
        if "error" in result:
            raise HTTPException(status_code=404, detail=result["error"])
        
        return {
            "feature": "Auto-Networking",
            "status": "success",
            "data": result,
            "message": f"Found {len(result.get('suggestions', []))} networking opportunities"
        }
        
    except Exception as e:
        logger.error(f"Auto-networking error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Auto-networking failed: {str(e)}")

@app.get("/api/networking-goals")
async def get_networking_goals():
    """Get available networking goals"""
    return {
        "goals": [
            {"value": goal.value, "label": goal.value.replace("_", " ").title()}
            for goal in NetworkingGoal
        ]
    }

# =============================================================================
# 🔍 2. DEEP EXPLORATION FEATURE  
# =============================================================================

@app.post("/api/deep-exploration")
async def deep_exploration_endpoint(request: ExplorationQuery):
    """
    Deep Exploration: Semantic search and strategic queries of the professional network
    """
    try:
        # Process the natural language query
        result = await deep_exploration.explore_query(
            query=request.query,
            user_id=request.user_id,
            target_country=request.target_country
        )
        
        return {
            "feature": "Deep Exploration",
            "status": "success", 
            "data": result,
            "message": f"Found {len(result.get('contacts', []))} relevant professionals"
        }
        
    except Exception as e:
        logger.error(f"Deep exploration error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Deep exploration failed: {str(e)}")

# =============================================================================
# 🧭 3. CAREER GUIDANCE FEATURE
# =============================================================================

@app.post("/api/career-guidance")
async def career_guidance_endpoint(request: CareerGuidanceRequest):
    """
    Career Guidance: Data-driven, personalized career roadmaps and next steps
    """
    try:
        # Generate career guidance
        result = await career_guidance.generate_career_roadmap(
            user_id=request.user_id,
            target_role=request.target_role,
            target_industry=request.target_industry
        )
        
        return {
            "feature": "Career Guidance",
            "status": "success",
            "data": result,
            "message": f"Generated roadmap with {len(result.get('steps', []))} steps"
        }
        
    except Exception as e:
        logger.error(f"Career guidance error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Career guidance failed: {str(e)}")

# =============================================================================
# 🧠 4. AGENTIC HIRING FEATURE
# =============================================================================

@app.post("/api/agentic-hiring")
async def agentic_hiring_endpoint(request: HiringRequest):
    """
    Agentic Hiring: Automated recruiter workflow from job analysis to candidate ranking
    """
    try:
        # Process job description and find candidates
        result = await agentic_hiring.process_job_posting(
            job_description=request.job_description,
            company_id=request.company_id,
            top_k=request.top_k
        )
        
        return {
            "feature": "Agentic Hiring",
            "status": "success",
            "data": result,
            "message": f"Analyzed {result.get('total_candidates', 0)} candidates, ranked top {len(result.get('ranked_candidates', []))}"
        }
        
    except Exception as e:
        logger.error(f"Agentic hiring error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Agentic hiring failed: {str(e)}")

# =============================================================================
# USER MANAGEMENT ENDPOINTS
# =============================================================================

@app.post("/api/users")
async def create_user(profile: UserProfileRequest):
    """Create a new user profile"""
    try:
        # Create user in the store
        user = store.create_user(
            name=profile.name,
            email=profile.email,
            headline=profile.headline,
            skills=profile.skills,
            goals=profile.goals
        )
        
        # Add additional attributes
        user.experience_years = profile.experience_years
        user.industry = profile.industry
        user.location = profile.location
        
        return {
            "status": "success",
            "user_id": user.user_id,
            "message": f"User {profile.name} created successfully"
        }
        
    except Exception as e:
        logger.error(f"User creation error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"User creation failed: {str(e)}")

@app.get("/api/users")
async def list_users():
    """List all users"""
    try:
        users = store.list_users()
        return {
            "status": "success",
            "users": [
                {
                    "user_id": user.user_id,
                    "name": user.name,
                    "headline": user.headline,
                    "skills": user.skills,
                    "location": getattr(user, 'location', 'Not specified')
                }
                for user in users
            ],
            "total": len(users)
        }
    except Exception as e:
        logger.error(f"List users error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list users: {str(e)}")

@app.get("/api/users/{user_id}")
async def get_user(user_id: str):
    """Get user by ID"""
    try:
        user = store.get_user(user_id)
        if not user:
            raise HTTPException(status_code=404, detail="User not found")
        
        return {
            "status": "success",
            "user": {
                "user_id": user.user_id,
                "name": user.name,
                "email": user.email,
                "headline": user.headline,
                "skills": user.skills,
                "goals": user.goals,
                "experience_years": getattr(user, 'experience_years', 0),
                "industry": getattr(user, 'industry', 'Not specified'),
                "location": getattr(user, 'location', 'Not specified')
            }
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Get user error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get user: {str(e)}")

# =============================================================================
# SYSTEM STATUS AND ANALYTICS
# =============================================================================

@app.get("/api/system/status")
async def system_status():
    """Get system status and analytics"""
    try:
        users = store.list_users()
        
        return {
            "status": "operational",
            "features": {
                "auto_networking": "active",
                "deep_exploration": "active", 
                "career_guidance": "active",
                "agentic_hiring": "active"
            },
            "analytics": {
                "total_users": len(users),
                "active_features": 4,
                "system_uptime": "operational"
            },
            "version": "1.0.0"
        }
    except Exception as e:
        logger.error(f"System status error: {str(e)}")
        raise HTTPException(status_code=500, detail=f"System status check failed: {str(e)}")

# =============================================================================
# STARTUP AND INITIALIZATION
# =============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize system on startup"""
    logger.info("🚀 Starting Queel AutoNetworking Platform...")
    
    try:
        # Create sample users if none exist
        users = store.list_users()
        if len(users) == 0:
            logger.info("📝 Creating sample users...")
            await create_sample_data()
            logger.info("✅ Sample data created")
        
        logger.info(f"🎯 Platform ready with {len(store.list_users())} users")
        
    except Exception as e:
        logger.error(f"❌ Startup failed: {str(e)}")
        # Don't raise - continue with basic functionality

async def create_sample_data():
    """Create sample users for demonstration"""
    sample_users = [
        {
            "name": "Alice Chen",
            "email": "alice@example.com",
            "headline": "Senior Software Engineer at Google",
            "skills": ["Python", "Machine Learning", "TensorFlow", "System Design"],
            "goals": ["Find mentor", "Career advancement"],
            "experience_years": 6,
            "industry": "Technology",
            "location": "San Francisco, CA"
        },
        {
            "name": "Bob Johnson", 
            "email": "bob@example.com",
            "headline": "Product Manager at Meta",
            "skills": ["Product Strategy", "User Research", "Analytics", "Leadership"],
            "goals": ["Find co-founder", "Network expansion"],
            "experience_years": 8,
            "industry": "Technology",
            "location": "Menlo Park, CA"
        },
        {
            "name": "Carol Davis",
            "email": "carol@example.com", 
            "headline": "Data Scientist at Netflix",
            "skills": ["Data Science", "Python", "SQL", "Statistics", "A/B Testing"],
            "goals": ["Find job", "Skill development"],
            "experience_years": 4,
            "industry": "Entertainment",
            "location": "Los Angeles, CA"
        },
        {
            "name": "David Wilson",
            "email": "david@example.com",
            "headline": "Engineering Manager at Uber",
            "skills": ["Engineering Management", "Team Leadership", "Scalable Systems"],
            "goals": ["Find mentor", "Industry networking"],
            "experience_years": 10,
            "industry": "Transportation",
            "location": "San Francisco, CA"
        },
        {
            "name": "Eva Rodriguez",
            "email": "eva@example.com",
            "headline": "UX Designer at Airbnb", 
            "skills": ["UX Design", "User Research", "Figma", "Design Systems"],
            "goals": ["Find collaborator", "Portfolio feedback"],
            "experience_years": 5,
            "industry": "Travel",
            "location": "San Francisco, CA"
        }
    ]
    
    for user_data in sample_users:
        try:
            user = store.create_user(
                name=user_data["name"],
                email=user_data["email"],
                headline=user_data["headline"],
                skills=user_data["skills"],
                goals=user_data["goals"]
            )
            
            # Add additional attributes
            user.experience_years = user_data["experience_years"]
            user.industry = user_data["industry"]
            user.location = user_data["location"]
            
        except Exception as e:
            logger.error(f"Error creating sample user {user_data['name']}: {str(e)}")

if __name__ == "__main__":
    uvicorn.run(
        "app:app",
        host="0.0.0.0", 
        port=8000,
        reload=True,
        log_level="info"
    )
