"""
Redis Cache Utility Module

Provides simple interface for storing/retrieving cached data from Redis.
Used primarily for caching API responses to reduce database load.

Cache Key Naming Convention:
  - events:skip:{skip}:limit:{limit}   # Event listings by pagination
  - Example: "events:skip:0:limit:20"
"""

import json
import redis
from typing import Any, Optional
from datetime import datetime


class RedisCache:
    """
    Wrapper around Redis client for simplified cache operations.
    
    Handles:
    - Connection to Redis server
    - JSON serialization/deserialization
    - TTL management (automatic expiration)
    - Pattern-based deletion (e.g., delete all "events:*" keys)
    - Error handling (graceful degradation if Redis unavailable)
    """
    
    def __init__(self, host: str = "localhost", port: int = 6379, db: int = 0):
        """
        Initialize Redis connection.
        
        Args:
            host: Redis server hostname (default: localhost for Docker)
            port: Redis server port (default: 6379)
            db: Redis database number (default: 0, can be 0-15)
        """
        try:
            self.redis_client = redis.Redis(
                host=host,
                port=port,
                db=db,
                decode_responses=True,  # Automatically decode bytes to strings
                socket_connect_timeout=5,
                socket_keepalive=True
            )
            # Test connection
            self.redis_client.ping()
            self.is_connected = True
            print("✅ Connected to Redis successfully")
        except Exception as e:
            print(f"⚠️  Redis connection failed: {e}")
            print("⚠️  Continuing without caching (cache disabled)")
            self.is_connected = False
            self.redis_client = None
    
    def get_cache(self, key: str) -> Optional[Any]:
        """
        Retrieve cached data from Redis.
        
        Args:
            key: Cache key (e.g., "events:skip:0:limit:20")
        
        Returns:
            Deserialized Python object if found, None if not found or Redis unavailable
        
        Example:
            cached_events = cache.get_cache("events:skip:0:limit:20")
            if cached_events:
                return cached_events  # Return immediately (cache hit)
        """
        if not self.is_connected:
            return None
        
        try:
            # Retrieve from Redis
            cached_data = self.redis_client.get(key)
            
            if cached_data is None:
                return None  # Cache miss
            
            # Deserialize JSON string to Python object
            return json.loads(cached_data)
        
        except json.JSONDecodeError:
            # If data is corrupted, delete it
            self.delete_cache(key)
            return None
        except Exception as e:
            print(f"❌ Cache retrieval error: {e}")
            return None
    
    def set_cache(self, key: str, value: Any, ttl: int = 1800) -> bool:
        """
        Store data in Redis with automatic expiration.
        
        Args:
            key: Cache key (e.g., "events:skip:0:limit:20")
            value: Python object to cache (will be JSON serialized)
                   NOTE: All Pydantic models are automatically converted to dicts
            ttl: Time to live in seconds (default: 1800 = 30 minutes)
        
        Returns:
            True if successful, False if Redis unavailable
        
        Example:
            cache.set_cache(
                key="events:skip:0:limit:20",
                value=paginated_response_dict,
                ttl=1800  # 30 minutes
            )
        """
        if not self.is_connected:
            return False
        
        try:
            # Convert value to JSON-serializable format
            # This recursively converts Pydantic models to dicts
            serializable_value = self._make_serializable(value)
            
            # Serialize Python object to JSON string
            serialized_value = json.dumps(serializable_value)
            
            # Store in Redis with expiration time
            # After ttl seconds, Redis automatically deletes the key
            self.redis_client.setex(
                name=key,
                time=ttl,
                value=serialized_value
            )
            return True
        
        except Exception as e:
            print(f"❌ Cache storage error: {e}")
            return False
    
    def _make_serializable(self, obj: Any) -> Any:
        """
        Recursively convert Pydantic models and other non-serializable objects to JSON-serializable format.
        
        Args:
            obj: Object to convert
        
        Returns:
            JSON-serializable version of the object
        """
        from pydantic import BaseModel
        
        if isinstance(obj, BaseModel):
            # Convert Pydantic model to dictionary using model_dump()
            # Use mode='json' to automatically convert datetime/date/etc to ISO strings
            return obj.model_dump(mode='json')
        elif isinstance(obj, dict):
            # Recursively convert dictionary values
            return {k: self._make_serializable(v) for k, v in obj.items()}
        elif isinstance(obj, (list, tuple)):
            # Recursively convert list/tuple items
            return [self._make_serializable(item) for item in obj]
        elif isinstance(obj, datetime):
            # Convert datetime to ISO format string (fallback for non-Pydantic datetimes)
            return obj.isoformat()
        else:
            # Return as-is (for primitives: str, int, bool, None, etc.)
            return obj
    
    def delete_cache(self, key: str) -> bool:
        """
        Delete specific cache key.
        
        Args:
            key: Cache key to delete
        
        Returns:
            True if successful, False if key doesn't exist or Redis unavailable
        
        Example:
            cache.delete_cache("events:skip:0:limit:20")
        """
        if not self.is_connected:
            return False
        
        try:
            result = self.redis_client.delete(key)
            return result > 0  # Returns number of keys deleted
        except Exception as e:
            print(f"❌ Cache deletion error: {e}")
            return False
    
    def delete_pattern(self, pattern: str) -> int:
        """
        Delete all keys matching a pattern using SCAN (non-blocking).
        
        This is crucial for cache invalidation when events change.
        
        Args:
            pattern: Key pattern (e.g., "events:*")
                    - "*" matches any character sequence
                    - Examples: "events:*", "user:123:*"
        
        Returns:
            Number of keys deleted
        
        Example:
            # When a new event is created, invalidate all event pages
            deleted_count = cache.delete_pattern("events:*")
            print(f"Invalidated {deleted_count} cache entries")
        
        Why this matters:
            If you have cached:
              - events:skip:0:limit:20
              - events:skip:20:limit:20
              - events:skip:40:limit:20
            
            delete_pattern("events:*") deletes ALL of them at once.
            Next request rebuilds the cache with the new event included.
        """
        if not self.is_connected:
            return 0
        
        try:
            deleted_count = 0
            
            # SCAN: Non-blocking iteration over keys matching pattern
            # Uses cursor to iterate in batches (doesn't block Redis)
            for key in self.redis_client.scan_iter(match=pattern):
                deleted_count += self.redis_client.delete(key)
            
            return deleted_count
        
        except Exception as e:
            print(f"❌ Pattern deletion error: {e}")
            return 0
    
    def is_available(self) -> bool:
        """
        Check if Redis is currently available.
        
        Returns:
            True if Redis is connected and responsive, False otherwise
        
        Example:
            if cache.is_available():
                cached_data = cache.get_cache(key)
        """
        if not self.is_connected:
            return False
        
        try:
            self.redis_client.ping()
            return True
        except Exception:
            return False


# Global cache instance (create once, reuse everywhere)
cache = RedisCache(host="localhost", port=6379, db=0)
