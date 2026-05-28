"""Base fetcher interface for all data sources"""

from abc import ABC, abstractmethod
from datetime import datetime
from typing import List
import os

from ..models import ContentItem, FetchResult, SourceType
from ..utils.logger import logger
from ..utils.http_client import HTTPClient


class BaseFetcher(ABC):
    """
    Abstract base class for all data fetchers.
    
    All fetchers must implement the fetch() method and follow this interface.
    """
    
    def __init__(self, config: dict, http_client: HTTPClient, cache=None):
        """
        Initialize fetcher.
        
        Args:
            config: Fetcher-specific configuration
            http_client: Shared HTTP client instance
            cache: Optional DualLayerCache instance for caching
        """
        self.config = config
        self.client = http_client
        self.cache = cache
        self.enabled = config.get('enabled', True)
        
        # Cache control settings (DailyHotApi-inspired)
        self.cache_enabled = config.get('cache_enabled', True)
        self.cache_ttl = config.get('cache_ttl', None)  # None = use default
        
        logger.debug(f"{self.__class__.__name__} initialized")
    
    @abstractmethod
    async def fetch(self, since: datetime, limit: int = 20) -> FetchResult:
        """
        Fetch items from the source.
        
        Args:
            since: Only fetch items published after this time
            limit: Maximum number of items to fetch
            
        Returns:
            FetchResult containing fetched items
        """
        pass
    
    def _substitute_env_vars(self, text: str) -> str:
        """
        Substitute environment variables in text.
        
        Supports ${VAR_NAME} syntax.
        
        Args:
            text: Text potentially containing env var references
            
        Returns:
            Text with env vars substituted
        """
        if not text:
            return text
        
        import re
        pattern = r'\$\{(\w+)\}'
        
        def replace(match):
            var_name = match.group(1)
            return os.getenv(var_name, match.group(0))
        
        return re.sub(pattern, replace, text)
    
    def _normalize_url(self, url: str) -> str:
        """
        Normalize URL for deduplication.
        
        Args:
            url: Raw URL
            
        Returns:
            Normalized URL
        """
        from ..utils.url_utils import normalize_url
        return normalize_url(url)
    
    def _generate_id(self, source_type: str, subtype: str, native_id: str) -> str:
        """
        Generate standardized ID.
        
        Args:
            source_type: Source type string
            subtype: Subtype identifier
            native_id: Original ID from source
            
        Returns:
            Formatted ID string
        """
        return ContentItem.generate_id(source_type, subtype, str(native_id))
    
    def _truncate_content(self, content: str, max_length: int = 2000) -> str:
        """
        Truncate content to maximum length.
        
        Args:
            content: Original content
            max_length: Maximum length
            
        Returns:
            Truncated content
        """
        if not content or len(content) <= max_length:
            return content
        
        return content[:max_length] + "..."
    
    async def get_cached_or_fetch(self, cache_key: str, fetch_func, force_refresh: bool = False):
        """
        Get data from cache or fetch fresh (DailyHotApi-inspired cache control).
        
        Args:
            cache_key: Cache key string
            fetch_func: Async function to call if cache miss
            force_refresh: If True, bypass cache and fetch fresh data
            
        Returns:
            Fetched/cached data
        """
        # Check if caching is enabled
        if not self.cache_enabled or not self.cache:
            logger.debug(f"🔄 [NO CACHE] Fetching fresh data for {cache_key}")
            return await fetch_func()
        
        # Try cache first (unless force refresh)
        if not force_refresh:
            cached = await self.cache.get(cache_key)
            if cached:
                logger.info(f"💾 [CACHE HIT] {cache_key}")
                return cached
        else:
            logger.info(f"🔄 [FORCE REFRESH] Bypassing cache for {cache_key}")
        
        # Cache miss or forced refresh - fetch fresh
        logger.debug(f"❌ [CACHE MISS] Fetching fresh data for {cache_key}")
        result = await fetch_func()
        
        # Store in cache
        ttl = self.cache_ttl or self.config.get('cache', {}).get('default_ttl', 3600)
        await self.cache.set(cache_key, result, ttl=ttl)
        logger.info(f"💾 [CACHE SET] {cache_key} (TTL: {ttl}s)")
        
        return result
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        # Cleanup if needed
        pass
