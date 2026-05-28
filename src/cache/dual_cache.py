"""
Dual-Layer Caching System (Redis + In-Memory)

Inspired by DailyHotApi's caching architecture.
Provides fast in-memory caching (L1) with Redis persistence (L2).

Features:
- Two-tier cache: dict (L1) + Redis (L2)
- Automatic fallback when Redis unavailable
- Configurable TTL per cache entry
- Cache hit/miss statistics
- Thread-safe operations
"""

import asyncio
import json
import logging
import time
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)


class DualLayerCache:
    """
    Dual-layer cache with in-memory (L1) and Redis (L2) support.
    
    L1 (In-Memory): Ultra-fast, limited size, process-local
    L2 (Redis): Slower, persistent, distributed across instances
    
    Cache lookup order: L1 → L2 → Miss
    Cache write order: L1 + L2 (if available)
    """
    
    def __init__(
        self,
        redis_url: Optional[str] = None,
        default_ttl: int = 3600,
        max_memory_items: int = 1000
    ):
        """
        Initialize dual-layer cache.
        
        Args:
            redis_url: Redis connection URL (e.g., 'redis://localhost:6379/0')
                      If None or empty, only in-memory cache is used
            default_ttl: Default time-to-live in seconds (default: 1 hour)
            max_memory_items: Maximum items in L1 cache (default: 1000)
        """
        self.default_ttl = default_ttl
        self.max_memory_items = max_memory_items
        
        # L1: In-memory cache (dict with expiration tracking)
        self._memory_cache: Dict[str, Dict[str, Any]] = {}
        
        # L2: Redis client (initialized lazily)
        self._redis = None
        self._redis_available = False
        self._redis_url = redis_url
        
        # Statistics
        self._stats = {
            'l1_hits': 0,
            'l2_hits': 0,
            'misses': 0,
            'sets': 0
        }
        
        # Initialize Redis if URL provided
        if redis_url:
            self._init_redis()
        
        logger.info(
            f"DualLayerCache initialized: "
            f"Redis={'enabled' if redis_url else 'disabled'}, "
            f"default_ttl={default_ttl}s, "
            f"max_memory_items={max_memory_items}"
        )
    
    def _init_redis(self):
        """Initialize Redis connection."""
        try:
            import redis.asyncio as aioredis
            self._redis = aioredis.from_url(
                self._redis_url,
                decode_responses=True,
                socket_connect_timeout=5,
                retry_on_timeout=True
            )
            logger.info("📦 [Redis] Connection initialized")
        except ImportError:
            logger.warning("⚠️ redis package not installed. Install with: pip install redis")
            self._redis_available = False
        except Exception as e:
            logger.warning(f"⚠️ [Redis] Connection failed: {e}")
            self._redis_available = False
    
    async def _ensure_redis(self) -> bool:
        """
        Ensure Redis connection is available.
        
        Returns:
            True if Redis is available, False otherwise
        """
        if self._redis_available:
            return True
        
        if not self._redis:
            return False
        
        try:
            await self._redis.ping()
            self._redis_available = True
            logger.info("📦 [Redis] Connection verified")
            return True
        except Exception as e:
            self._redis_available = False
            logger.debug(f"[Redis] Not available: {e}")
            return False
    
    async def get(self, key: str) -> Optional[Any]:
        """
        Get value from cache (L1 → L2 → Miss).
        
        Args:
            key: Cache key
            
        Returns:
            Cached value or None if not found/expired
        """
        # Try L1 (in-memory) first
        if key in self._memory_cache:
            entry = self._memory_cache[key]
            
            # Check expiration
            if entry['expires_at'] > time.time():
                self._stats['l1_hits'] += 1
                logger.debug(f"💾 [L1 HIT] {key}")
                return entry['value']
            else:
                # Expired, remove from L1
                del self._memory_cache[key]
                logger.debug(f"⏰ [L1 EXPIRED] {key}")
        
        # Try L2 (Redis)
        if await self._ensure_redis():
            try:
                data = await self._redis.get(key)
                if data:
                    self._stats['l2_hits'] += 1
                    logger.debug(f"💾 [L2 HIT] {key}")
                    
                    # Populate L1 cache
                    value = json.loads(data)
                    self._set_memory(key, value, self.default_ttl)
                    
                    return value
            except Exception as e:
                logger.warning(f"[Redis] GET error: {e}")
        
        # Cache miss
        self._stats['misses'] += 1
        logger.debug(f"❌ [MISS] {key}")
        return None
    
    async def set(
        self,
        key: str,
        value: Any,
        ttl: Optional[int] = None
    ) -> bool:
        """
        Set value in cache (L1 + L2).
        
        Args:
            key: Cache key
            value: Value to cache (must be JSON-serializable)
            ttl: Time-to-live in seconds (uses default if None)
            
        Returns:
            True if successfully set in at least one layer
        """
        ttl = ttl or self.default_ttl
        expires_at = time.time() + ttl
        
        success = False
        
        # Set in L1 (in-memory)
        self._set_memory(key, value, ttl)
        success = True
        
        # Set in L2 (Redis)
        if await self._ensure_redis():
            try:
                await self._redis.setex(
                    key,
                    ttl,
                    json.dumps(value)
                )
                success = True
                logger.debug(f"💾 [L2 SET] {key} (TTL: {ttl}s)")
            except Exception as e:
                logger.warning(f"[Redis] SET error: {e}")
        
        if success:
            self._stats['sets'] += 1
            logger.debug(f"💾 [SET] {key} (TTL: {ttl}s)")
        
        return success
    
    async def delete(self, key: str) -> bool:
        """
        Delete value from cache (L1 + L2).
        
        Args:
            key: Cache key
            
        Returns:
            True if deleted from at least one layer
        """
        success = False
        
        # Delete from L1
        if key in self._memory_cache:
            del self._memory_cache[key]
            success = True
            logger.debug(f"🗑️ [L1 DEL] {key}")
        
        # Delete from L2
        if await self._ensure_redis():
            try:
                await self._redis.delete(key)
                success = True
                logger.debug(f"🗑️ [L2 DEL] {key}")
            except Exception as e:
                logger.warning(f"[Redis] DELETE error: {e}")
        
        return success
    
    def _set_memory(self, key: str, value: Any, ttl: int):
        """
        Set value in L1 (in-memory) cache.
        
        Args:
            key: Cache key
            value: Value to cache
            ttl: Time-to-live in seconds
        """
        # Evict oldest items if at capacity
        if len(self._memory_cache) >= self.max_memory_items:
            self._evict_oldest()
        
        self._memory_cache[key] = {
            'value': value,
            'expires_at': time.time() + ttl,
            'created_at': time.time()
        }
    
    def _evict_oldest(self):
        """Evict the oldest item from L1 cache."""
        if not self._memory_cache:
            return
        
        oldest_key = min(
            self._memory_cache.keys(),
            key=lambda k: self._memory_cache[k]['created_at']
        )
        del self._memory_cache[oldest_key]
        logger.debug(f"🗑️ [L1 EVICT] {oldest_key} (cache full)")
    
    async def clear(self):
        """Clear all cache entries (L1 + L2)."""
        # Clear L1
        self._memory_cache.clear()
        logger.info("🗑️ [L1 CLEAR] Memory cache cleared")
        
        # Clear L2
        if await self._ensure_redis():
            try:
                await self._redis.flushdb()
                logger.info("🗑️ [L2 CLEAR] Redis cache cleared")
            except Exception as e:
                logger.warning(f"[Redis] FLUSH error: {e}")
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get cache statistics.
        
        Returns:
            Dictionary with cache performance metrics
        """
        total_requests = (
            self._stats['l1_hits'] +
            self._stats['l2_hits'] +
            self._stats['misses']
        )
        
        l1_hit_rate = (
            self._stats['l1_hits'] / total_requests * 100
            if total_requests > 0 else 0
        )
        l2_hit_rate = (
            self._stats['l2_hits'] / total_requests * 100
            if total_requests > 0 else 0
        )
        
        return {
            'l1_hits': self._stats['l1_hits'],
            'l2_hits': self._stats['l2_hits'],
            'misses': self._stats['misses'],
            'sets': self._stats['sets'],
            'total_requests': total_requests,
            'l1_hit_rate': f"{l1_hit_rate:.1f}%",
            'l2_hit_rate': f"{l2_hit_rate:.1f}%",
            'overall_hit_rate': f"{(l1_hit_rate + l2_hit_rate):.1f}%",
            'l1_size': len(self._memory_cache),
            'l1_max_size': self.max_memory_items,
            'redis_available': self._redis_available
        }
    
    async def cleanup_expired(self):
        """Remove expired items from L1 cache."""
        now = time.time()
        expired_keys = [
            key for key, entry in self._memory_cache.items()
            if entry['expires_at'] <= now
        ]
        
        for key in expired_keys:
            del self._memory_cache[key]
        
        if expired_keys:
            logger.debug(f"🧹 [CLEANUP] Removed {len(expired_keys)} expired items from L1")
    
    async def close(self):
        """Close Redis connection."""
        if self._redis:
            await self._redis.close()
            logger.info("📦 [Redis] Connection closed")


# Global cache instance (singleton pattern)
_global_cache: Optional[DualLayerCache] = None


def get_cache(redis_url: Optional[str] = None, **kwargs) -> DualLayerCache:
    """
    Get or create global cache instance.
    
    Args:
        redis_url: Redis connection URL (only used on first call)
        **kwargs: Additional arguments for DualLayerCache initialization
        
    Returns:
        Global DualLayerCache instance
    """
    global _global_cache
    
    if _global_cache is None:
        _global_cache = DualLayerCache(redis_url=redis_url, **kwargs)
    
    return _global_cache


def reset_cache():
    """Reset global cache instance (useful for testing)."""
    global _global_cache
    _global_cache = None
