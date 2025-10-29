from __future__ import annotations

import asyncio
from datetime import datetime
from typing import List, Optional, Dict, Any
from sqlalchemy import create_engine, Column, String, Text, DateTime, JSON, Float, Integer
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker
from sqlalchemy.orm import sessionmaker
import os

Base = declarative_base()


class UserModel(Base):
    __tablename__ = "users"
    
    user_id = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    headline = Column(String)
    skills = Column(JSON)  # List[str]
    goals = Column(JSON)   # List[str]
    resume_text = Column(Text)
    video_transcript = Column(Text)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class VectorModel(Base):
    __tablename__ = "vectors"
    
    user_id = Column(String, primary_key=True)
    vector = Column(JSON)  # List[float]
    vector_metadata = Column(JSON)  # Dict[str, Any]
    created_at = Column(DateTime, default=datetime.utcnow)


class InteractionModel(Base):
    __tablename__ = "interactions"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    user_id = Column(String, nullable=False)
    agent_type = Column(String, nullable=False)  # auto_networking, deep_exploration, etc.
    request_data = Column(JSON)
    response_data = Column(JSON)
    feedback_score = Column(Float)  # Optional user feedback
    created_at = Column(DateTime, default=datetime.utcnow)


class JobModel(Base):
    __tablename__ = "jobs"
    
    job_id = Column(String, primary_key=True)
    title = Column(String, nullable=False)
    description = Column(Text, nullable=False)
    requirements = Column(JSON)  # List[str]
    company = Column(String)
    recruiter_id = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)


class ApplicationModel(Base):
    __tablename__ = "applications"
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    job_id = Column(String, nullable=False)
    user_id = Column(String, nullable=False)
    fit_score = Column(Float)
    analysis = Column(Text)  # AI-generated analysis
    status = Column(String, default="pending")  # pending, reviewed, accepted, rejected
    created_at = Column(DateTime, default=datetime.utcnow)


class DatabaseManager:
    def __init__(self, database_url: str = "sqlite+aiosqlite:///./queel.db"):
        self.database_url = database_url
        self.engine = create_async_engine(database_url, echo=False)
        self.async_session = async_sessionmaker(self.engine, class_=AsyncSession)

    async def create_tables(self):
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)

    async def get_session(self) -> AsyncSession:
        return self.async_session()


# Global database instance
db_manager = DatabaseManager(
    database_url=os.getenv("DATABASE_URL", "sqlite+aiosqlite:///./queel.db")
)
