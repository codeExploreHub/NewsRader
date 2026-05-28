"""Shared HTTP client with connection pooling, retry logic, and user-agent rotation"""

import httpx
import random
from typing import Optional, Dict, Any, List
from tenacity import retry, stop_after_attempt, wait_exponential

from .logger import logger


class HTTPClient:
    """
    Shared HTTP client with connection pooling, retries, and user-agent rotation.
    
    Features (DailyHotApi-inspired):
    - Connection pooling for efficiency
    - Automatic retry with exponential backoff
    - Random user-agent rotation to avoid blocking
    - Configurable headers and timeouts
    """
    
    # Common user-agent strings (Desktop + Mobile mix)
    USER_AGENTS: List[str] = [
        # Chrome on Windows
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/118.0.0.0 Safari/537.36',
        
        # Chrome on macOS
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36',
        
        # Firefox on Windows
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:121.0) Gecko/20100101 Firefox/121.0',
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0',
        
        # Safari on macOS
        'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Safari/605.1.15',
        
        # Edge on Windows
        'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0',
        
        # Mobile - iPhone
        'Mozilla/5.0 (iPhone; CPU iPhone OS 17_1 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.1 Mobile/15E148 Safari/604.1',
        'Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1',
        
        # Mobile - Android
        'Mozilla/5.0 (Linux; Android 14; Pixel 7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
        'Mozilla/5.0 (Linux; Android 13; SM-S901B) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36',
    ]
    
    def __init__(
        self,
        timeout: float = 30.0,
        max_retries: int = 3,
        default_headers: Optional[Dict[str, str]] = None,
        rotate_user_agent: bool = True
    ):
        """
        Initialize HTTP client.
        
        Args:
            timeout: Request timeout in seconds
            max_retries: Maximum number of retry attempts
            default_headers: Default headers for all requests
            rotate_user_agent: Enable random user-agent rotation (DailyHotApi-inspired)
        """
        self.timeout = timeout
        self.max_retries = max_retries
        self._rotate_ua = rotate_user_agent  # Renamed to avoid conflict with method
        
        # Common headers to avoid being blocked
        self.default_headers = default_headers or {
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'en-US,en;q=0.5',
            'Accept-Encoding': 'gzip, deflate',
            'Connection': 'keep-alive',
        }
        
        # Set initial user-agent
        if self._rotate_ua:
            self.default_headers['User-Agent'] = self._get_random_user_agent()
        else:
            self.default_headers['User-Agent'] = self.USER_AGENTS[0]
        
        # Create async client with connection pooling
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            headers=self.default_headers,
            follow_redirects=True,
        )
        
        logger.debug(f"HTTP client initialized (UA rotation: {rotate_user_agent})")
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        **kwargs
    ) -> httpx.Response:
        """
        Make GET request with retry logic.
        
        Args:
            url: Request URL
            params: Query parameters
            headers: Additional headers
            **kwargs: Additional arguments for httpx
            
        Returns:
            httpx Response object
        """
        try:
            response = await self.client.get(
                url,
                params=params,
                headers=headers,
                **kwargs
            )
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error for {url}: {e.response.status_code}")
            raise
        except Exception as e:
            logger.error(f"Request failed for {url}: {e}")
            raise
    
    @retry(
        stop=stop_after_attempt(3),
        wait=wait_exponential(multiplier=1, min=2, max=10),
        reraise=True
    )
    async def post(
        self,
        url: str,
        json: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        rotate_ua: bool = False,
        **kwargs
    ) -> httpx.Response:
        """
        Make POST request with retry logic and optional UA rotation.
        
        Args:
            url: Request URL
            json: JSON body
            data: Form data body
            headers: Additional headers
            rotate_ua: If True, rotate user-agent before request
            **kwargs: Additional arguments for httpx
            
        Returns:
            httpx Response object
        """
        # Rotate user-agent if requested
        if rotate_ua or (self._rotate_ua and not headers):
            self.rotate_user_agent()
        
        try:
            response = await self.client.post(
                url,
                json=json,
                data=data,
                headers=headers,
                **kwargs
            )
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error for {url}: {e.response.status_code}")
            raise
        except Exception as e:
            logger.error(f"Request failed for {url}: {e}")
            raise
    
    async def close(self):
        """Close the HTTP client and cleanup resources."""
        await self.client.aclose()
        logger.debug("HTTP client closed")
    
    def _get_random_user_agent(self) -> str:
        """
        Get a random user-agent string (DailyHotApi-inspired).
        
        Returns:
            Random user-agent from the predefined list
        """
        return random.choice(self.USER_AGENTS)
    
    def rotate_user_agent(self):
        """
        Rotate to a new random user-agent.
        
        Updates the default headers with a new user-agent string.
        Useful for making requests appear to come from different browsers/devices.
        """
        if self._rotate_ua:
            new_ua = self._get_random_user_agent()
            self.default_headers['User-Agent'] = new_ua
            self.client.headers['User-Agent'] = new_ua
            logger.debug(f"🔄 [UA ROTATED] {new_ua[:60]}...")
    
    async def get(
        self,
        url: str,
        params: Optional[Dict[str, Any]] = None,
        headers: Optional[Dict[str, str]] = None,
        rotate_ua: bool = False,
        **kwargs
    ) -> httpx.Response:
        """
        Make GET request with retry logic and optional UA rotation.
        
        Args:
            url: Request URL
            params: Query parameters
            headers: Additional headers
            rotate_ua: If True, rotate user-agent before request
            **kwargs: Additional arguments for httpx
            
        Returns:
            httpx Response object
        """
        # Rotate user-agent if requested
        if rotate_ua or (self._rotate_ua and not headers):
            self.rotate_user_agent()
        
        try:
            response = await self.client.get(
                url,
                params=params,
                headers=headers,
                **kwargs
            )
            response.raise_for_status()
            return response
        except httpx.HTTPStatusError as e:
            logger.error(f"HTTP error for {url}: {e.response.status_code}")
            raise
        except Exception as e:
            logger.error(f"Request failed for {url}: {e}")
            raise
    
    async def __aenter__(self):
        """Async context manager entry."""
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        """Async context manager exit."""
        await self.close()
