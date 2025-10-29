from dataclasses import dataclass
from typing import Dict, List, Optional


@dataclass
class User:
    user_id: str
    name: str
    email: Optional[str] = None
    headline: Optional[str] = None
    skills: Optional[List[str]] = None
    goals: Optional[List[str]] = None


class InMemoryStore:
    def __init__(self) -> None:
        self.users: Dict[str, User] = {}

    def create_user(self, name: str, email: str, headline: str = None, skills: List[str] = None, goals: List[str] = None) -> User:
        """Create a new user with auto-generated ID"""
        import uuid
        user_id = str(uuid.uuid4())[:8]  # Short ID for demo
        user = User(
            user_id=user_id,
            name=name,
            email=email,
            headline=headline,
            skills=skills or [],
            goals=goals or []
        )
        self.users[user_id] = user
        return user

    def upsert_user(self, user: User) -> None:
        self.users[user.user_id] = user

    def get_user(self, user_id: str) -> Optional[User]:
        return self.users.get(user_id)

    def list_users(self) -> List[User]:
        return list(self.users.values())


store = InMemoryStore()


