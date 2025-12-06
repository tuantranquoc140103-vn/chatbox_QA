"""
Service for application caching.
"""
from typing import Any, Optional
import hashlib
import json
from datetime import datetime, timedelta
from config.constants import DEFAULT_TIMEOUT
import logging

logger = logging.getLogger(__name__)

class CacheService:
    """Service class for handling application caching."""
    
    def __init__(self, default_ttl: int = DEFAULT_TIMEOUT):
        """
        Initialize the cache service.
        
        Args:
            default_ttl: Default time-to-live for cache entries in seconds
        """
        self.default_ttl = default_ttl
        self._cache = {}
    
    def _generate_key(self, *args, **kwargs) -> str:
        """
        Generate a unique key for the cache based on arguments.
        
        Args:
            *args: Positional arguments
            **kwargs: Keyword arguments
            
        Returns:
            Generated cache key
        """
        key_data = {
            'args': args,
            'kwargs': kwargs
        }
        key_string = json.dumps(key_data, sort_keys=True, default=str)
        return hashlib.md5(key_string.encode()).hexdigest()
    
    def get(self, key: str) -> Optional[Any]:
        """
        Get a value from the cache.
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found or expired
        """
        if key in self._cache:
            value, expiry = self._cache[key]
            if datetime.now() < expiry:
                logger.debug(f"Cache hit for key: {key}")
                return value
            else:
                # Remove expired entry
                del self._cache[key]
                logger.debug(f"Cache expired for key: {key}")
        
        logger.debug(f"Cache miss for key: {key}")
        return None
    
    def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """
        Set a value in the cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds (uses default if not provided)
        """
        ttl = ttl or self.default_ttl
        expiry = datetime.now() + timedelta(seconds=ttl)
        self._cache[key] = (value, expiry)
        logger.debug(f"Cache set for key: {key} with TTL: {ttl}s")
    
    def delete(self, key: str) -> bool:
        """
        Delete a value from the cache.
        
        Args:
            key: Cache key to delete
            
        Returns:
            True if key existed and was deleted, False otherwise
        """
        if key in self._cache:
            del self._cache[key]
            logger.debug(f"Cache deleted for key: {key}")
            return True
        return False
    
    def clear(self) -> None:
        """Clear all entries from the cache."""
        self._cache.clear()
        logger.debug("Cache cleared")
    
    def cache_function(self, ttl: Optional[int] = None):
        """
        Decorator to cache function results.
        
        Args:
            ttl: Time-to-live for cached results in seconds
        """
        def decorator(func):
            def wrapper(*args, **kwargs):
                key = self._generate_key(func.__name__, *args, **kwargs)
                cached_value = self.get(key)
                
                if cached_value is not None:
                    return cached_value
                
                # Execute the function
                result = func(*args, **kwargs)
                
                # Store in cache
                self.set(key, result, ttl)
                
                return result
            return wrapper
        return decorator

# Create a singleton instance
cache_service = CacheService()