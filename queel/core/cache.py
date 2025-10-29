"""
Smart caching system to reduce OpenAI API calls and improve performance
"""
import hashlib
import json
import time
from typing import Dict, Any, Optional
from datetime import datetime, timedelta

class SmartCache:
    """In-memory cache with TTL and smart invalidation"""
    
    def __init__(self):
        self.cache: Dict[str, Dict[str, Any]] = {}
        self.default_ttl = 3600  # 1 hour default
        
    def _generate_key(self, data: Any) -> str:
        """Generate cache key from request data"""
        if isinstance(data, dict):
            # Sort keys for consistent hashing
            sorted_data = json.dumps(data, sort_keys=True)
        else:
            sorted_data = str(data)
        return hashlib.md5(sorted_data.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """Get cached value if not expired"""
        if key not in self.cache:
            return None
            
        entry = self.cache[key]
        if time.time() > entry['expires_at']:
            del self.cache[key]
            return None
            
        entry['hits'] += 1
        entry['last_accessed'] = time.time()
        return entry['data']
    
    def set(self, key: str, data: Any, ttl: Optional[int] = None) -> None:
        """Cache data with TTL"""
        ttl = ttl or self.default_ttl
        self.cache[key] = {
            'data': data,
            'created_at': time.time(),
            'expires_at': time.time() + ttl,
            'last_accessed': time.time(),
            'hits': 0
        }
    
    def cache_response(self, request_data: Dict[str, Any], response: Any, ttl: Optional[int] = None) -> str:
        """Cache API response"""
        key = self._generate_key(request_data)
        self.set(key, response, ttl)
        return key
    
    def get_cached_response(self, request_data: Dict[str, Any]) -> Optional[Any]:
        """Get cached API response"""
        key = self._generate_key(request_data)
        return self.get(key)
    
    def clear_user_cache(self, user_id: str) -> None:
        """Clear cache entries for specific user"""
        to_remove = []
        for key, entry in self.cache.items():
            if isinstance(entry['data'], dict) and entry['data'].get('user_id') == user_id:
                to_remove.append(key)
        
        for key in to_remove:
            del self.cache[key]
    
    def get_stats(self) -> Dict[str, Any]:
        """Get cache statistics"""
        total_entries = len(self.cache)
        total_hits = sum(entry['hits'] for entry in self.cache.values())
        
        return {
            'total_entries': total_entries,
            'total_hits': total_hits,
            'memory_usage_mb': len(str(self.cache)) / (1024 * 1024),
            'hit_rate': total_hits / max(total_entries, 1)
        }

# Global cache instance
smart_cache = SmartCache()


class InteractionHistory:
    """Track user interactions to prevent repetitive suggestions"""
    
    def __init__(self):
        self.history: Dict[str, Dict[str, Any]] = {}
    
    def log_suggestion(self, user_id: str, agent_type: str, suggested_user_id: str, context: Dict[str, Any] = None):
        """Log a suggestion made to a user"""
        if user_id not in self.history:
            self.history[user_id] = {
                'suggestions': [],
                'queries': [],
                'feedback': []
            }
        
        self.history[user_id]['suggestions'].append({
            'agent_type': agent_type,
            'suggested_user_id': suggested_user_id,
            'timestamp': datetime.utcnow().isoformat(),
            'context': context or {}
        })
    
    def log_query(self, user_id: str, agent_type: str, query: str, results: list):
        """Log a query and its results"""
        if user_id not in self.history:
            self.history[user_id] = {
                'suggestions': [],
                'queries': [],
                'feedback': []
            }
        
        self.history[user_id]['queries'].append({
            'agent_type': agent_type,
            'query': query,
            'results': [r.get('user_id') if isinstance(r, dict) else str(r) for r in results],
            'timestamp': datetime.utcnow().isoformat()
        })
    
    def get_previous_suggestions(self, user_id: str, agent_type: str = None) -> list:
        """Get previously suggested users to avoid repeats"""
        if user_id not in self.history:
            return []
        
        suggestions = self.history[user_id]['suggestions']
        if agent_type:
            suggestions = [s for s in suggestions if s['agent_type'] == agent_type]
        
        return [s['suggested_user_id'] for s in suggestions]
    
    def was_recently_suggested(self, user_id: str, suggested_user_id: str, agent_type: str = None, hours: int = 24) -> bool:
        """Check if a user was recently suggested"""
        if user_id not in self.history:
            return False
        
        cutoff_time = datetime.utcnow() - timedelta(hours=hours)
        
        for suggestion in self.history[user_id]['suggestions']:
            if suggestion['suggested_user_id'] == suggested_user_id:
                if agent_type and suggestion['agent_type'] != agent_type:
                    continue
                suggestion_time = datetime.fromisoformat(suggestion['timestamp'])
                if suggestion_time > cutoff_time:
                    return True
        
        return False

# Global interaction history
interaction_history = InteractionHistory()
