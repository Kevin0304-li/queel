"""
AutoNetworking Discovery and Exploration Layer
UI/UX filters, semantic query templates, and discovery feeds
"""
from __future__ import annotations

from typing import Dict, List, Any, Optional, Union
from dataclasses import dataclass
from enum import Enum
import structlog

from .taxonomy import (
    RoleType, FunctionalDomain, ExperienceLevel, WorkPreference, UserIntent,
    CompanyType, CompanySize, FundingStage,
    JobType, SeniorityLevel,
    EnhancedUserProfile, EnhancedCompany, EnhancedJob
)
from .enhanced_matching_engine import AutoNetworkingMatchingEngine, EnhancedMatchResult

logger = structlog.get_logger()


class DiscoveryCategory(Enum):
    """Categories for discovery feeds"""
    TRENDING_PROFESSIONALS = "trending_professionals"
    RISING_STARTUPS = "rising_startups"
    HOT_JOBS = "hot_jobs"
    INDUSTRY_LEADERS = "industry_leaders"
    EMERGING_ROLES = "emerging_roles"
    NETWORKING_OPPORTUNITIES = "networking_opportunities"
    MENTORSHIP_MATCHES = "mentorship_matches"
    COLLABORATION_PARTNERS = "collaboration_partners"
    CAREER_TRANSITIONS = "career_transitions"
    INVESTMENT_OPPORTUNITIES = "investment_opportunities"


@dataclass
class DiscoveryFilter:
    """Filter configuration for discovery queries"""
    name: str
    description: str
    entity_type: str  # "person", "company", "job"
    filters: Dict[str, Any]
    semantic_query: Optional[str] = None
    boost_factors: Optional[Dict[str, float]] = None
    sample_results_description: str = ""


@dataclass
class SemanticQueryTemplate:
    """Template for semantic search queries"""
    template_id: str
    name: str
    description: str
    query_template: str
    parameters: List[str]
    example_query: str
    use_cases: List[str]


class AutoNetworkingDiscoveryEngine:
    """
    Discovery engine that operationalizes embeddings into UI/UX components
    Generates 'Discover' and 'Explore' feeds using semantic clusters
    """
    
    def __init__(self, matching_engine: AutoNetworkingMatchingEngine):
        self.matching_engine = matching_engine
        self.discovery_filters = self._initialize_discovery_filters()
        self.semantic_templates = self._initialize_semantic_templates()

    def _initialize_discovery_filters(self) -> Dict[str, DiscoveryFilter]:
        """Initialize all discovery filter configurations"""
        return {
            # ================================================================
            # PEOPLE YOU CAN FIND
            # ================================================================
            
            "founders_ai_fintech_education": DiscoveryFilter(
                name="Founders in AI / Fintech / Education",
                description="Discover startup founders and entrepreneurs in cutting-edge industries",
                entity_type="person",
                filters={
                    "role_types": [RoleType.FOUNDER.value, RoleType.ENTREPRENEUR.value],
                    "industry": ["AI", "Artificial Intelligence", "Fintech", "Financial Technology", 
                               "Education", "EdTech", "Machine Learning", "Deep Learning"]
                },
                semantic_query="startup founders entrepreneurs AI fintech education technology innovation",
                boost_factors={"experience_level": {"senior": 1.2, "executive": 1.3}},
                sample_results_description="AI startup CEOs, fintech founders, educational technology entrepreneurs"
            ),
            
            "mentors_design_career_startup": DiscoveryFilter(
                name="Mentors in Design / Career Growth / Startup Building",
                description="Find experienced mentors to guide your professional development",
                entity_type="person",
                filters={
                    "role_types": [RoleType.MENTOR.value, RoleType.TRAINER.value, RoleType.DESIGNER.value],
                    "functional_domain": [FunctionalDomain.DESIGN_UX.value, FunctionalDomain.ENTREPRENEURSHIP.value],
                    "intent": [UserIntent.MENTORING.value],
                    "experience_level": [ExperienceLevel.SENIOR.value, ExperienceLevel.EXECUTIVE.value]
                },
                semantic_query="mentor coach design career growth startup building guidance leadership",
                boost_factors={"years_experience": {"8+": 1.3}},
                sample_results_description="Senior UX designers, startup advisors, career coaches"
            ),
            
            "recruiters_saas_hrtech": DiscoveryFilter(
                name="Recruiters in SaaS / HRTech",
                description="Connect with recruiters specializing in technology roles",
                entity_type="person",
                filters={
                    "role_types": [RoleType.RECRUITER.value, RoleType.RECRUITMENT_AGENCY.value],
                    "industry": ["SaaS", "Software as a Service", "HRTech", "Human Resources Technology", 
                               "Technology", "Software"]
                },
                semantic_query="recruiter talent acquisition SaaS software HR technology hiring",
                sample_results_description="SaaS talent specialists, HRTech recruiters, tech hiring managers"
            ),
            
            "researchers_ai_psychology": DiscoveryFilter(
                name="Researchers in AI / Behavioral Psychology",
                description="Discover researchers pushing the boundaries of AI and human behavior",
                entity_type="person",
                filters={
                    "role_types": [RoleType.RESEARCHER.value, RoleType.ACADEMIC.value, RoleType.DATA_SCIENTIST.value],
                    "functional_domain": [FunctionalDomain.RESEARCH.value, FunctionalDomain.DATA_AI_ML.value],
                    "skills": ["Machine Learning", "AI Research", "Psychology", "Behavioral Science", 
                             "Data Science", "Research Methods"]
                },
                semantic_query="AI research machine learning psychology behavioral science data science",
                sample_results_description="AI researchers, behavioral psychologists, data scientists"
            ),
            
            "sales_professionals_b2b_saas": DiscoveryFilter(
                name="Sales Professionals in B2B SaaS",
                description="Network with top sales professionals in the B2B SaaS space",
                entity_type="person",
                filters={
                    "role_types": [RoleType.SALES_PROFESSIONAL.value],
                    "functional_domain": [FunctionalDomain.SALES.value],
                    "industry": ["SaaS", "B2B", "Software", "Enterprise Software"],
                    "skills": ["B2B Sales", "SaaS Sales", "Enterprise Sales", "Account Management"]
                },
                semantic_query="B2B sales SaaS enterprise software account management revenue",
                sample_results_description="B2B SaaS sales reps, enterprise account managers, sales directors"
            ),
            
            "engineers_ml_mobile_cloud": DiscoveryFilter(
                name="Engineers in ML, Mobile, Cloud",
                description="Connect with engineers building the future of technology",
                entity_type="person",
                filters={
                    "role_types": [RoleType.ENGINEER.value, RoleType.DATA_SCIENTIST.value],
                    "functional_domain": [FunctionalDomain.ENGINEERING.value, FunctionalDomain.DATA_AI_ML.value],
                    "skills": ["Machine Learning", "Mobile Development", "Cloud Computing", "AWS", 
                             "React Native", "iOS", "Android", "Azure", "GCP"]
                },
                semantic_query="software engineer machine learning mobile development cloud computing",
                sample_results_description="ML engineers, mobile developers, cloud architects"
            ),
            
            "students_internship_opportunities": DiscoveryFilter(
                name="Students Looking for Internships",
                description="Discover talented students seeking internship opportunities",
                entity_type="person",
                filters={
                    "role_types": [RoleType.STUDENT.value],
                    "intent": [UserIntent.JOB_SEEKING.value, UserIntent.LEARNING.value],
                    "experience_level": [ExperienceLevel.JUNIOR.value]
                },
                semantic_query="student intern internship opportunity learning entry level",
                sample_results_description="Computer science students, business students, design students"
            ),
            
            # ================================================================
            # COMPANIES YOU CAN EXPLORE
            # ================================================================
            
            "startups_hiring_ai": DiscoveryFilter(
                name="Startups Hiring in AI",
                description="Explore AI startups that are actively hiring",
                entity_type="company",
                filters={
                    "company_type": [CompanyType.STARTUP.value],
                    "industry": ["AI", "Artificial Intelligence", "Machine Learning", "Deep Learning"],
                    "is_hiring": True,
                    "hiring_roles": ["Engineer", "Data Scientist", "AI Researcher", "ML Engineer"]
                },
                semantic_query="AI startup machine learning hiring engineers data scientists",
                boost_factors={"funding_stage": {"series_a": 1.2, "series_b": 1.3}},
                sample_results_description="AI-first startups, ML platforms, computer vision companies"
            ),
            
            "marketing_agencies_b2b": DiscoveryFilter(
                name="Marketing Agencies - B2B Lead Generation",
                description="Find marketing agencies specializing in B2B lead generation",
                entity_type="company",
                filters={
                    "company_type": [CompanyType.AGENCY.value],
                    "services_offered": ["Marketing", "Lead Generation", "B2B Sales", "Digital Marketing", 
                                       "Content Marketing", "Performance Marketing"],
                    "company_size": [CompanySize.SMALL_11_50.value, CompanySize.MEDIUM_51_200.value]
                },
                semantic_query="marketing agency B2B lead generation digital marketing performance",
                sample_results_description="B2B marketing agencies, lead gen specialists, growth agencies"
            ),
            
            "fintech_enterprises_hiring": DiscoveryFilter(
                name="Fintech Enterprises Hiring Engineers",
                description="Discover established fintech companies with engineering opportunities",
                entity_type="company",
                filters={
                    "company_type": [CompanyType.ENTERPRISE.value, CompanyType.STARTUP.value],
                    "industry": ["Fintech", "Financial Services", "Banking", "Payments"],
                    "is_hiring": True,
                    "hiring_roles": ["Software Engineer", "Backend Engineer", "Frontend Engineer", 
                                   "Full Stack Engineer", "DevOps Engineer"]
                },
                semantic_query="fintech financial services hiring software engineers backend frontend",
                sample_results_description="Digital banks, payment processors, investment platforms"
            ),
            
            "educational_institutions_tech": DiscoveryFilter(
                name="Educational Institutions - Technology Programs",
                description="Explore schools and institutions with strong technology programs",
                entity_type="company",
                filters={
                    "company_type": [CompanyType.EDUCATIONAL_INSTITUTION.value],
                    "services_offered": ["Education", "Technology Training", "Coding Bootcamp", 
                                       "Online Learning", "Professional Development"],
                    "tech_stack": ["Programming", "Data Science", "AI", "Web Development"]
                },
                semantic_query="educational institution technology training coding bootcamp online learning",
                sample_results_description="Coding bootcamps, online universities, tech training centers"
            ),
            
            "research_labs_collaboration": DiscoveryFilter(
                name="Research Labs for Collaboration",
                description="Find research institutions open to industry collaboration",
                entity_type="company",
                filters={
                    "company_type": [CompanyType.RESEARCH_LAB.value],
                    "services_offered": ["Research", "Development", "Innovation", "Collaboration"],
                    "tech_stack": ["AI", "Machine Learning", "Biotechnology", "Clean Energy"]
                },
                semantic_query="research lab collaboration innovation AI biotechnology clean energy",
                sample_results_description="AI research labs, biotech institutes, clean energy research centers"
            ),
            
            # ================================================================
            # JOBS YOU CAN DISCOVER
            # ================================================================
            
            "ai_research_intern_edtech": DiscoveryFilter(
                name="AI Research Intern in EdTech",
                description="Find AI research internship opportunities in educational technology",
                entity_type="job",
                filters={
                    "job_type": [JobType.INTERNSHIP.value],
                    "functional_domain": [FunctionalDomain.DATA_AI_ML.value, FunctionalDomain.RESEARCH.value],
                    "industry": ["EdTech", "Education", "AI", "Educational Technology"],
                    "skills_required": ["Machine Learning", "Python", "Research", "Data Analysis"]
                },
                semantic_query="AI research intern internship EdTech education machine learning python",
                sample_results_description="AI research internships at educational companies"
            ),
            
            "sales_dev_rep_saas": DiscoveryFilter(
                name="Sales Development Rep in SaaS",
                description="Discover SDR opportunities at growing SaaS companies",
                entity_type="job",
                filters={
                    "functional_domain": [FunctionalDomain.SALES.value],
                    "industry": ["SaaS", "Software", "Technology"],
                    "seniority_level": [SeniorityLevel.JUNIOR.value, SeniorityLevel.MID_LEVEL.value],
                    "job_type": [JobType.FULL_TIME.value],
                    "skills_required": ["Sales", "Lead Generation", "CRM", "Prospecting"]
                },
                semantic_query="sales development representative SDR SaaS software lead generation",
                sample_results_description="SDR roles at SaaS startups and scale-ups"
            ),
            
            "marketing_analyst_remote": DiscoveryFilter(
                name="Marketing Analyst (Remote)",
                description="Find remote marketing analyst positions",
                entity_type="job",
                filters={
                    "functional_domain": [FunctionalDomain.MARKETING.value],
                    "job_type": [JobType.REMOTE.value, JobType.HYBRID.value],
                    "seniority_level": [SeniorityLevel.MID_LEVEL.value],
                    "skills_required": ["Marketing Analytics", "Data Analysis", "Google Analytics", 
                                      "Marketing Attribution", "SQL"]
                },
                semantic_query="marketing analyst remote data analysis google analytics SQL",
                sample_results_description="Remote marketing analyst roles with data focus"
            ),
            
            "flutter_engineer_startup": DiscoveryFilter(
                name="Flutter Engineer for Startup",
                description="Find Flutter/mobile development opportunities at startups",
                entity_type="job",
                filters={
                    "functional_domain": [FunctionalDomain.ENGINEERING.value],
                    "skills_required": ["Flutter", "Dart", "Mobile Development", "iOS", "Android"],
                    "seniority_level": [SeniorityLevel.MID_LEVEL.value, SeniorityLevel.SENIOR.value]
                },
                semantic_query="Flutter engineer mobile development startup Dart iOS Android",
                sample_results_description="Flutter developer roles at mobile-first startups"
            ),
            
            "career_coach_professionals": DiscoveryFilter(
                name="Career Coach for Professionals",
                description="Find career coaching opportunities for working professionals",
                entity_type="job",
                filters={
                    "functional_domain": [FunctionalDomain.EDUCATION.value, FunctionalDomain.HR_RECRUITMENT.value],
                    "role_types": [RoleType.MENTOR.value, RoleType.TRAINER.value],
                    "skills_required": ["Career Coaching", "Professional Development", "Mentoring", 
                                      "Leadership Development"],
                    "job_type": [JobType.FREELANCE.value, JobType.CONTRACT.value, JobType.PART_TIME.value]
                },
                semantic_query="career coach professional development mentoring leadership coaching",
                sample_results_description="Career coaching roles for mid-career professionals"
            ),
            
            "product_manager_ai_tools": DiscoveryFilter(
                name="Product Manager - AI Tools",
                description="Find product management roles focused on AI-powered tools",
                entity_type="job",
                filters={
                    "functional_domain": [FunctionalDomain.PRODUCT_MANAGEMENT.value],
                    "industry": ["AI", "SaaS", "Technology"],
                    "skills_required": ["Product Management", "AI/ML", "User Research", "Data Analysis"],
                    "seniority_level": [SeniorityLevel.MID_LEVEL.value, SeniorityLevel.SENIOR.value]
                },
                semantic_query="product manager AI tools machine learning SaaS user research",
                sample_results_description="PM roles at AI-first companies and tool builders"
            )
        }

    def _initialize_semantic_templates(self) -> Dict[str, SemanticQueryTemplate]:
        """Initialize semantic query templates for different use cases"""
        return {
            "skill_based_networking": SemanticQueryTemplate(
                template_id="skill_based_networking",
                name="Skill-Based Networking",
                description="Find people with specific skills for networking",
                query_template="professionals with expertise in {skills} working in {industry} with {experience_level} experience",
                parameters=["skills", "industry", "experience_level"],
                example_query="professionals with expertise in machine learning, data science working in fintech with senior experience",
                use_cases=["Skill networking", "Expert discovery", "Technical collaboration"]
            ),
            
            "career_transition": SemanticQueryTemplate(
                template_id="career_transition",
                name="Career Transition Discovery",
                description="Find people who made similar career transitions",
                query_template="professionals who transitioned from {current_role} to {target_role} in {industry}",
                parameters=["current_role", "target_role", "industry"],
                example_query="professionals who transitioned from software engineer to product manager in SaaS",
                use_cases=["Career change", "Role model discovery", "Transition planning"]
            ),
            
            "mentorship_matching": SemanticQueryTemplate(
                template_id="mentorship_matching",
                name="Mentorship Matching",
                description="Find mentors or mentees in specific areas",
                query_template="{mentor_type} with experience in {expertise_areas} who enjoy {mentoring_style}",
                parameters=["mentor_type", "expertise_areas", "mentoring_style"],
                example_query="senior engineers with experience in AI, machine learning who enjoy teaching and guiding junior developers",
                use_cases=["Mentor discovery", "Mentee matching", "Learning partnerships"]
            ),
            
            "industry_exploration": SemanticQueryTemplate(
                template_id="industry_exploration",
                name="Industry Exploration",
                description="Discover companies and opportunities in specific industries",
                query_template="companies in {industry} that are {company_stage} and focus on {business_areas}",
                parameters=["industry", "company_stage", "business_areas"],
                example_query="companies in fintech that are scaling rapidly and focus on payments, lending, and financial infrastructure",
                use_cases=["Industry research", "Company discovery", "Market exploration"]
            ),
            
            "role_based_job_search": SemanticQueryTemplate(
                template_id="role_based_job_search",
                name="Role-Based Job Search",
                description="Find jobs matching specific role requirements",
                query_template="{job_title} positions requiring {required_skills} with {experience_range} years experience in {location}",
                parameters=["job_title", "required_skills", "experience_range", "location"],
                example_query="data scientist positions requiring python, machine learning, statistics with 3-5 years experience in remote or San Francisco",
                use_cases=["Job search", "Role discovery", "Career planning"]
            ),
            
            "collaboration_discovery": SemanticQueryTemplate(
                template_id="collaboration_discovery",
                name="Collaboration Discovery",
                description="Find partners for business or project collaboration",
                query_template="professionals and companies interested in {collaboration_type} in {domain} with {complementary_skills}",
                parameters=["collaboration_type", "domain", "complementary_skills"],
                example_query="professionals and companies interested in joint ventures in AI healthcare with regulatory expertise, clinical experience",
                use_cases=["Partnership discovery", "Joint ventures", "Project collaboration"]
            ),
            
            "investment_networking": SemanticQueryTemplate(
                template_id="investment_networking",
                name="Investment Networking",
                description="Connect founders with investors or vice versa",
                query_template="{investor_type} interested in {investment_stage} companies in {sectors} with {investment_criteria}",
                parameters=["investor_type", "investment_stage", "sectors", "investment_criteria"],
                example_query="angel investors interested in seed stage companies in AI, SaaS with strong technical teams and early traction",
                use_cases=["Fundraising", "Investor discovery", "Startup networking"]
            ),
            
            "geographic_networking": SemanticQueryTemplate(
                template_id="geographic_networking",
                name="Geographic Networking",
                description="Find professionals in specific geographic areas",
                query_template="professionals in {location} working in {industry} with {role_focus} who are {networking_intent}",
                parameters=["location", "industry", "role_focus", "networking_intent"],
                example_query="professionals in Austin working in technology with startup experience who are open to networking and mentoring",
                use_cases=["Local networking", "Relocation planning", "Regional discovery"]
            ),
            
            "diversity_inclusion": SemanticQueryTemplate(
                template_id="diversity_inclusion",
                name="Diversity & Inclusion Networking",
                description="Connect with diverse professionals and inclusive organizations",
                query_template="diverse professionals and inclusive companies in {field} focused on {diversity_areas} and {inclusion_practices}",
                parameters=["field", "diversity_areas", "inclusion_practices"],
                example_query="diverse professionals and inclusive companies in technology focused on gender equality, racial diversity and mentorship programs",
                use_cases=["Diversity networking", "Inclusive hiring", "Community building"]
            ),
            
            "emerging_technology": SemanticQueryTemplate(
                template_id="emerging_technology",
                name="Emerging Technology Discovery",
                description="Find people and companies working with cutting-edge technologies",
                query_template="innovators and companies working with {emerging_tech} in {application_areas} at {development_stage}",
                parameters=["emerging_tech", "application_areas", "development_stage"],
                example_query="innovators and companies working with quantum computing in cryptography, optimization at research and early commercial stage",
                use_cases=["Technology scouting", "Innovation networking", "Early adopter discovery"]
            )
        }

    # ========================================================================
    # DISCOVERY FEED GENERATION
    # ========================================================================
    
    async def generate_discovery_feed(
        self, 
        user: EnhancedUserProfile, 
        categories: Optional[List[DiscoveryCategory]] = None,
        personalized: bool = True,
        top_k_per_category: int = 5
    ) -> Dict[str, List[EnhancedMatchResult]]:
        """
        Generate personalized discovery feed for user
        Core function for 'Discover' and 'Explore' UI components
        """
        if categories is None:
            categories = self._get_recommended_categories_for_user(user)
        
        discovery_feed = {}
        
        for category in categories:
            category_results = await self._generate_category_results(
                user, category, personalized, top_k_per_category
            )
            if category_results:
                discovery_feed[category.value] = category_results
        
        return discovery_feed

    def _get_recommended_categories_for_user(self, user: EnhancedUserProfile) -> List[DiscoveryCategory]:
        """Recommend discovery categories based on user profile and intent"""
        recommended = []
        
        # Intent-based recommendations
        if UserIntent.NETWORKING in user.intent:
            recommended.extend([
                DiscoveryCategory.NETWORKING_OPPORTUNITIES,
                DiscoveryCategory.INDUSTRY_LEADERS,
                DiscoveryCategory.COLLABORATION_PARTNERS
            ])
        
        if UserIntent.JOB_SEEKING in user.intent:
            recommended.extend([
                DiscoveryCategory.HOT_JOBS,
                DiscoveryCategory.RISING_STARTUPS,
                DiscoveryCategory.CAREER_TRANSITIONS
            ])
        
        if UserIntent.MENTORING in user.intent or UserIntent.LEARNING in user.intent:
            recommended.append(DiscoveryCategory.MENTORSHIP_MATCHES)
        
        if UserIntent.INVESTING in user.intent or RoleType.INVESTOR in user.role_types:
            recommended.append(DiscoveryCategory.INVESTMENT_OPPORTUNITIES)
        
        # Role-based recommendations
        if RoleType.FOUNDER in user.role_types or RoleType.ENTREPRENEUR in user.role_types:
            recommended.extend([
                DiscoveryCategory.RISING_STARTUPS,
                DiscoveryCategory.INVESTMENT_OPPORTUNITIES,
                DiscoveryCategory.COLLABORATION_PARTNERS
            ])
        
        # Default recommendations
        if not recommended:
            recommended = [
                DiscoveryCategory.TRENDING_PROFESSIONALS,
                DiscoveryCategory.NETWORKING_OPPORTUNITIES,
                DiscoveryCategory.HOT_JOBS
            ]
        
        return list(set(recommended))  # Remove duplicates

    async def _generate_category_results(
        self, 
        user: EnhancedUserProfile, 
        category: DiscoveryCategory,
        personalized: bool,
        top_k: int
    ) -> Optional[List[EnhancedMatchResult]]:
        """Generate results for a specific discovery category"""
        
        if category == DiscoveryCategory.TRENDING_PROFESSIONALS:
            return await self._get_trending_professionals(user, personalized, top_k)
        
        elif category == DiscoveryCategory.RISING_STARTUPS:
            return await self._get_rising_startups(user, personalized, top_k)
        
        elif category == DiscoveryCategory.HOT_JOBS:
            return await self._get_hot_jobs(user, personalized, top_k)
        
        elif category == DiscoveryCategory.NETWORKING_OPPORTUNITIES:
            return await self._get_networking_opportunities(user, top_k)
        
        elif category == DiscoveryCategory.MENTORSHIP_MATCHES:
            return await self._get_mentorship_matches(user, top_k)
        
        elif category == DiscoveryCategory.COLLABORATION_PARTNERS:
            return await self._get_collaboration_partners(user, top_k)
        
        elif category == DiscoveryCategory.CAREER_TRANSITIONS:
            return await self._get_career_transition_opportunities(user, top_k)
        
        elif category == DiscoveryCategory.INVESTMENT_OPPORTUNITIES:
            return await self._get_investment_opportunities(user, top_k)
        
        else:
            return None

    # ========================================================================
    # SEMANTIC QUERY EXECUTION
    # ========================================================================
    
    async def execute_semantic_query(
        self, 
        template_id: str, 
        parameters: Dict[str, str],
        user_context: Optional[EnhancedUserProfile] = None,
        top_k: int = 20
    ) -> Dict[str, List[EnhancedMatchResult]]:
        """Execute a semantic query using predefined templates"""
        
        if template_id not in self.semantic_templates:
            raise ValueError(f"Template {template_id} not found")
        
        template = self.semantic_templates[template_id]
        
        # Build query from template and parameters
        query_text = template.query_template.format(**parameters)
        
        # Determine entity types to search based on template
        entity_types = self._get_entity_types_for_template(template_id)
        
        # Execute cross-entity search
        results = await self.matching_engine.vector_store.cross_entity_search(
            query_text, entity_types, top_k
        )
        
        # Group results by entity type
        grouped_results = {"people": [], "companies": [], "jobs": []}
        
        for result in results:
            if result.entity_type.value in grouped_results:
                # Convert to enhanced match result
                enhanced_result = EnhancedMatchResult(
                    entity_id=result.entity_id,
                    entity_type=result.entity_type,
                    entity_data=result.entity_data,
                    match_score=None,  # Would calculate if needed
                    match_reasons=[f"Semantic match for: {query_text}"],
                    potential_connections=[],
                    recommended_actions=self._get_template_recommendations(template_id)
                )
                grouped_results[result.entity_type.value + "s"].append(enhanced_result)
        
        return grouped_results

    def _get_entity_types_for_template(self, template_id: str) -> List[str]:
        """Determine which entity types to search for a given template"""
        entity_type_mapping = {
            "skill_based_networking": ["person"],
            "career_transition": ["person"],
            "mentorship_matching": ["person"],
            "industry_exploration": ["company"],
            "role_based_job_search": ["job"],
            "collaboration_discovery": ["person", "company"],
            "investment_networking": ["person", "company"],
            "geographic_networking": ["person", "company"],
            "diversity_inclusion": ["person", "company"],
            "emerging_technology": ["person", "company"]
        }
        
        return entity_type_mapping.get(template_id, ["person", "company", "job"])

    def _get_template_recommendations(self, template_id: str) -> List[str]:
        """Get recommended actions for template-based results"""
        recommendations_mapping = {
            "skill_based_networking": ["Connect for skill sharing", "Explore collaboration"],
            "career_transition": ["Request informational interview", "Ask about transition experience"],
            "mentorship_matching": ["Request mentorship", "Offer guidance"],
            "industry_exploration": ["Research company", "Explore opportunities"],
            "role_based_job_search": ["Review job requirements", "Apply if qualified"],
            "collaboration_discovery": ["Propose partnership", "Explore synergies"],
            "investment_networking": ["Prepare pitch", "Schedule meeting"],
            "geographic_networking": ["Plan local meetup", "Explore local opportunities"],
            "diversity_inclusion": ["Join diversity initiatives", "Support inclusive practices"],
            "emerging_technology": ["Explore technology applications", "Discuss innovation opportunities"]
        }
        
        return recommendations_mapping.get(template_id, ["Connect and explore"])

    # ========================================================================
    # FILTER APPLICATION ENGINE
    # ========================================================================
    
    async def apply_discovery_filter(
        self, 
        filter_name: str, 
        user_context: Optional[EnhancedUserProfile] = None,
        additional_filters: Optional[Dict[str, Any]] = None,
        top_k: int = 20
    ) -> List[EnhancedMatchResult]:
        """Apply a predefined discovery filter"""
        
        if filter_name not in self.discovery_filters:
            raise ValueError(f"Filter {filter_name} not found")
        
        discovery_filter = self.discovery_filters[filter_name]
        
        # Combine predefined filters with additional filters
        combined_filters = discovery_filter.filters.copy()
        if additional_filters:
            combined_filters.update(additional_filters)
        
        # Execute search based on entity type
        if discovery_filter.entity_type == "person":
            if discovery_filter.semantic_query:
                # Use semantic query if available
                query_vector = self.matching_engine.vector_store.embedding_model.embed_text(
                    discovery_filter.semantic_query
                )
                results = await self.matching_engine.vector_store.search_people(
                    query_vector, top_k, combined_filters
                )
            else:
                # Use user context for query if available
                if user_context:
                    results = await self.matching_engine.find_networking_matches(
                        user_context, top_k, combined_filters
                    )
                else:
                    return []
        
        elif discovery_filter.entity_type == "company":
            if discovery_filter.semantic_query:
                query_vector = self.matching_engine.vector_store.embedding_model.embed_text(
                    discovery_filter.semantic_query
                )
                results = await self.matching_engine.vector_store.search_companies(
                    query_vector, top_k, combined_filters
                )
            else:
                if user_context:
                    results = await self.matching_engine.find_company_matches(
                        user_context, top_k, combined_filters
                    )
                else:
                    return []
        
        elif discovery_filter.entity_type == "job":
            if discovery_filter.semantic_query:
                query_vector = self.matching_engine.vector_store.embedding_model.embed_text(
                    discovery_filter.semantic_query
                )
                results = await self.matching_engine.vector_store.search_jobs(
                    query_vector, top_k, combined_filters
                )
            else:
                if user_context:
                    results = await self.matching_engine.find_job_matches(
                        user_context, top_k, combined_filters
                    )
                else:
                    return []
        
        else:
            return []
        
        # Convert to enhanced match results if needed
        enhanced_results = []
        for result in results:
            if isinstance(result, EnhancedMatchResult):
                enhanced_results.append(result)
            else:
                # Convert basic match result to enhanced
                enhanced_result = EnhancedMatchResult(
                    entity_id=result.entity_id,
                    entity_type=result.entity_type,
                    entity_data=result.entity_data,
                    match_score=None,
                    match_reasons=[f"Matches filter: {discovery_filter.name}"],
                    potential_connections=[],
                    recommended_actions=["Explore profile", "Connect if interested"]
                )
                enhanced_results.append(enhanced_result)
        
        return enhanced_results

    # ========================================================================
    # CATEGORY-SPECIFIC IMPLEMENTATIONS
    # ========================================================================
    
    async def _get_trending_professionals(
        self, 
        user: EnhancedUserProfile, 
        personalized: bool, 
        top_k: int
    ) -> List[EnhancedMatchResult]:
        """Get trending professionals based on recent activity and engagement"""
        
        # This would typically query recent interaction data, profile views, etc.
        # For now, return professionals with high engagement in user's industry
        
        filters = {}
        if personalized and user.industry:
            filters["industry"] = [user.industry]
        
        if personalized and user.functional_domain:
            filters["functional_domain"] = [user.functional_domain.value]
        
        # Use networking matches as a proxy for trending
        return await self.matching_engine.find_networking_matches(user, top_k, filters)

    async def _get_rising_startups(
        self, 
        user: EnhancedUserProfile, 
        personalized: bool, 
        top_k: int
    ) -> List[EnhancedMatchResult]:
        """Get rising startups based on funding, growth, and hiring activity"""
        
        filters = {
            "company_type": [CompanyType.STARTUP.value],
            "funding_stage": [FundingStage.SEED.value, FundingStage.SERIES_A.value, FundingStage.SERIES_B.value],
            "is_hiring": True
        }
        
        if personalized and user.industry:
            filters["industry"] = [user.industry]
        
        return await self.matching_engine.find_company_matches(user, top_k, filters)

    async def _get_hot_jobs(
        self, 
        user: EnhancedUserProfile, 
        personalized: bool, 
        top_k: int
    ) -> List[EnhancedMatchResult]:
        """Get trending job opportunities"""
        
        filters = {"is_active": True}
        
        if personalized:
            if user.functional_domain:
                filters["functional_domain"] = [user.functional_domain.value]
            if user.skills:
                filters["skills_required"] = user.skills[:5]  # Top 5 skills
        
        return await self.matching_engine.find_job_matches(user, top_k, filters)

    async def _get_networking_opportunities(
        self, 
        user: EnhancedUserProfile, 
        top_k: int
    ) -> List[EnhancedMatchResult]:
        """Get networking opportunities based on user's profile and intent"""
        
        # Focus on people with complementary skills and networking intent
        filters = {
            "intent": [UserIntent.NETWORKING.value],
            "status": ["active"]
        }
        
        return await self.matching_engine.find_networking_matches(user, top_k, filters)

    async def _get_mentorship_matches(
        self, 
        user: EnhancedUserProfile, 
        top_k: int
    ) -> List[EnhancedMatchResult]:
        """Get mentorship matches based on user's learning/mentoring intent"""
        
        if UserIntent.LEARNING in user.intent:
            # Find mentors
            filters = {
                "intent": [UserIntent.MENTORING.value],
                "experience_level": [ExperienceLevel.SENIOR.value, ExperienceLevel.EXECUTIVE.value]
            }
            if user.functional_domain:
                filters["functional_domain"] = [user.functional_domain.value]
        
        elif UserIntent.MENTORING in user.intent:
            # Find mentees
            filters = {
                "intent": [UserIntent.LEARNING.value],
                "experience_level": [ExperienceLevel.JUNIOR.value, ExperienceLevel.MID.value]
            }
            if user.functional_domain:
                filters["functional_domain"] = [user.functional_domain.value]
        
        else:
            # General mentorship network
            filters = {
                "intent": [UserIntent.MENTORING.value, UserIntent.LEARNING.value]
            }
        
        return await self.matching_engine.find_networking_matches(user, top_k, filters)

    async def _get_collaboration_partners(
        self, 
        user: EnhancedUserProfile, 
        top_k: int
    ) -> List[EnhancedMatchResult]:
        """Find potential collaboration partners"""
        
        filters = {
            "intent": [UserIntent.COLLABORATING.value, UserIntent.NETWORKING.value]
        }
        
        # Look for complementary skills and roles
        if user.functional_domain:
            # Find people in related but different domains
            complementary_domains = self._get_complementary_domains(user.functional_domain)
            filters["functional_domain"] = complementary_domains
        
        return await self.matching_engine.find_networking_matches(user, top_k, filters)

    async def _get_career_transition_opportunities(
        self, 
        user: EnhancedUserProfile, 
        top_k: int
    ) -> List[EnhancedMatchResult]:
        """Find career transition opportunities and role models"""
        
        # This would be more sophisticated in practice
        # For now, find people in adjacent roles/industries
        
        filters = {}
        if user.industry:
            # Look in related industries
            related_industries = self._get_related_industries(user.industry)
            filters["industry"] = related_industries
        
        return await self.matching_engine.find_networking_matches(user, top_k, filters)

    async def _get_investment_opportunities(
        self, 
        user: EnhancedUserProfile, 
        top_k: int
    ) -> List[EnhancedMatchResult]:
        """Find investment opportunities for investors or funding for founders"""
        
        if RoleType.INVESTOR in user.role_types:
            # Find startups seeking funding
            filters = {
                "company_type": [CompanyType.STARTUP.value],
                "funding_stage": [FundingStage.SEED.value, FundingStage.SERIES_A.value]
            }
            return await self.matching_engine.find_company_matches(user, top_k, filters)
        
        elif RoleType.FOUNDER in user.role_types or RoleType.ENTREPRENEUR in user.role_types:
            # Find investors
            filters = {
                "role_types": [RoleType.INVESTOR.value],
                "intent": [UserIntent.INVESTING.value]
            }
            return await self.matching_engine.find_networking_matches(user, top_k, filters)
        
        else:
            return []

    def _get_complementary_domains(self, domain: FunctionalDomain) -> List[str]:
        """Get complementary functional domains for collaboration"""
        complementary_mapping = {
            FunctionalDomain.ENGINEERING: [FunctionalDomain.PRODUCT_MANAGEMENT.value, FunctionalDomain.DESIGN_UX.value],
            FunctionalDomain.PRODUCT_MANAGEMENT: [FunctionalDomain.ENGINEERING.value, FunctionalDomain.MARKETING.value],
            FunctionalDomain.MARKETING: [FunctionalDomain.SALES.value, FunctionalDomain.PRODUCT_MANAGEMENT.value],
            FunctionalDomain.SALES: [FunctionalDomain.MARKETING.value, FunctionalDomain.CUSTOMER_SUPPORT.value],
            FunctionalDomain.DESIGN_UX: [FunctionalDomain.ENGINEERING.value, FunctionalDomain.PRODUCT_MANAGEMENT.value],
            FunctionalDomain.DATA_AI_ML: [FunctionalDomain.ENGINEERING.value, FunctionalDomain.RESEARCH.value]
        }
        
        return complementary_mapping.get(domain, [])

    def _get_related_industries(self, industry: str) -> List[str]:
        """Get related industries for career transition exploration"""
        # This would be more sophisticated with a proper industry taxonomy
        industry_clusters = {
            "Technology": ["SaaS", "AI", "Fintech", "EdTech"],
            "Fintech": ["Technology", "Financial Services", "Banking"],
            "AI": ["Technology", "Data Science", "Machine Learning"],
            "Healthcare": ["Biotech", "Medical Devices", "Digital Health"],
            "Education": ["EdTech", "Training", "Online Learning"]
        }
        
        return industry_clusters.get(industry, [industry])

    # ========================================================================
    # API METHODS FOR UI INTEGRATION
    # ========================================================================
    
    def get_available_filters(self) -> Dict[str, Dict[str, Any]]:
        """Get all available discovery filters for UI"""
        return {
            name: {
                "name": filter_config.name,
                "description": filter_config.description,
                "entity_type": filter_config.entity_type,
                "sample_results": filter_config.sample_results_description
            }
            for name, filter_config in self.discovery_filters.items()
        }

    def get_semantic_templates(self) -> Dict[str, Dict[str, Any]]:
        """Get all semantic query templates for UI"""
        return {
            template_id: {
                "name": template.name,
                "description": template.description,
                "parameters": template.parameters,
                "example_query": template.example_query,
                "use_cases": template.use_cases
            }
            for template_id, template in self.semantic_templates.items()
        }

    def get_discovery_categories(self) -> List[Dict[str, str]]:
        """Get all discovery categories for UI"""
        return [
            {
                "id": category.value,
                "name": category.value.replace("_", " ").title(),
                "description": f"Discover {category.value.replace('_', ' ')}"
            }
            for category in DiscoveryCategory
        ]


# Global discovery engine instance
discovery_engine = None  # Will be initialized when matching engine is ready


# Export key classes and functions
__all__ = [
    'AutoNetworkingDiscoveryEngine', 'DiscoveryCategory', 'DiscoveryFilter', 
    'SemanticQueryTemplate', 'discovery_engine'
]
