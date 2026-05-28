"""Article reader for extracting full text from news URLs.

This module provides:
1. Full-text extraction from web pages
2. Content cleaning and formatting
3. Readability optimization
4. Caching to avoid re-fetching
"""

import asyncio
import hashlib
from typing import Optional, Dict, Any
from pathlib import Path

try:
    from readability import Document
    from bs4 import BeautifulSoup
    READABILITY_AVAILABLE = True
except ImportError:
    READABILITY_AVAILABLE = False

from src.utils.http_client import HTTPClient


class ArticleReader:
    """Extract and clean full article text from URLs."""

    def __init__(self, http_client: HTTPClient, cache_dir: Optional[str] = None):
        """Initialize reader.

        Args:
            http_client: HTTP client for fetching pages
            cache_dir: Directory for caching extracted articles (optional)
        """
        self.http_client = http_client
        self.cache_dir = Path(cache_dir) if cache_dir else None
        if self.cache_dir:
            self.cache_dir.mkdir(parents=True, exist_ok=True)

    async def extract_article(self, url: str, force_refresh: bool = False) -> Optional[Dict[str, str]]:
        """Extract full article content from URL.

        Args:
            url: Article URL
            force_refresh: Skip cache and re-fetch

        Returns:
            Dict with keys: title, author, content, excerpt
            or None if extraction failed
        """
        # Check cache first
        if not force_refresh and self.cache_dir:
            cached = self._load_from_cache(url)
            if cached:
                return cached

        if not READABILITY_AVAILABLE:
            print("[ArticleReader] readability-lxml not installed. Install with: pip install readability-lxml beautifulsoup4")
            return await self._basic_extract(url)

        try:
            # Fetch page
            response = await self.http_client.get(url)
            html = response.text

            # Extract article
            doc = Document(html)
            title = doc.title()
            author = self._extract_author(html)
            content = doc.summary()
            excerpt = doc.short_summary()

            # Clean content
            clean_content = self._clean_html(content)

            result = {
                "title": title,
                "author": author,
                "content": clean_content,
                "excerpt": excerpt[:500] if excerpt else "",
            }

            # Cache result
            if self.cache_dir:
                self._save_to_cache(url, result)

            return result

        except Exception as e:
            print(f"[ArticleReader] Failed to extract {url}: {e}")
            return await self._basic_extract(url)

    async def _basic_extract(self, url: str) -> Optional[Dict[str, str]]:
        """Basic extraction without readability library.

        Args:
            url: Article URL

        Returns:
            Simplified extraction result
        """
        try:
            response = await self.http_client.get(url)
            html = response.text

            if not READABILITY_AVAILABLE:
                # Very basic extraction
                soup = BeautifulSoup(html, 'html.parser')

                # Try to get title
                title_tag = soup.find('title')
                title = title_tag.get_text().strip() if title_tag else ""

                # Try to get meta description
                desc_tag = soup.find('meta', attrs={'name': 'description'})
                excerpt = ""
                if desc_tag:
                    excerpt = desc_tag.get('content', '')

                # Get all text (very rough)
                text = soup.get_text(separator='\n', strip=True)
                content = text[:2000]  # Limit length

                return {
                    "title": title,
                    "author": "",
                    "content": content,
                    "excerpt": excerpt,
                }

        except Exception as e:
            print(f"[ArticleReader] Basic extraction failed: {e}")
            return None

    def _extract_author(self, html: str) -> str:
        """Extract author from HTML meta tags.

        Args:
            html: Page HTML

        Returns:
            Author name or empty string
        """
        soup = BeautifulSoup(html, 'html.parser')

        # Try various meta tag patterns
        author_patterns = [
            {'name': 'author'},
            {'property': 'article:author'},
            {'name': 'twitter:creator'},
            {'property': 'og:author'},
        ]

        for pattern in author_patterns:
            tag = soup.find('meta', attrs=pattern)
            if tag and tag.get('content'):
                return tag['content'].strip()

        return ""

    def _clean_html(self, html: str) -> str:
        """Clean HTML content for better readability.

        Args:
            html: Raw HTML content

        Returns:
            Cleaned text content
        """
        soup = BeautifulSoup(html, 'html.parser')

        # Remove script and style elements
        for element in soup(['script', 'style', 'nav', 'footer', 'header']):
            element.decompose()

        # Get text
        text = soup.get_text(separator='\n', strip=True)

        # Clean up whitespace
        lines = [line.strip() for line in text.splitlines() if line.strip()]
        clean_text = '\n'.join(lines)

        # Limit length
        if len(clean_text) > 10000:
            clean_text = clean_text[:10000] + "\n\n... (content truncated)"

        return clean_text

    def _get_cache_key(self, url: str) -> str:
        """Generate cache key from URL.

        Args:
            url: Article URL

        Returns:
            Cache filename
        """
        url_hash = hashlib.md5(url.encode('utf-8')).hexdigest()
        return f"{url_hash}.json"

    def _load_from_cache(self, url: str) -> Optional[Dict[str, str]]:
        """Load extracted article from cache.

        Args:
            url: Article URL

        Returns:
            Cached data or None
        """
        if not self.cache_dir:
            return None

        cache_key = self._get_cache_key(url)
        cache_file = self.cache_dir / cache_key

        if not cache_file.exists():
            return None

        try:
            import json
            with open(cache_file, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return None

    def _save_to_cache(self, url: str, data: Dict[str, str]):
        """Save extracted article to cache.

        Args:
            url: Article URL
            data: Extracted article data
        """
        if not self.cache_dir:
            return

        import json
        cache_key = self._get_cache_key(url)
        cache_file = self.cache_dir / cache_key

        try:
            with open(cache_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"[ArticleReader] Cache save failed: {e}")

    async def extract_batch(
        self,
        urls: list,
        max_concurrent: int = 5,
    ) -> Dict[str, Optional[Dict[str, str]]]:
        """Extract multiple articles concurrently.

        Args:
            urls: List of article URLs
            max_concurrent: Maximum concurrent extractions

        Returns:
            Dict mapping URL to extracted content
        """
        semaphore = asyncio.Semaphore(max_concurrent)

        async def extract_with_semaphore(url: str):
            async with semaphore:
                result = await self.extract_article(url)
                return url, result

        tasks = [extract_with_semaphore(url) for url in urls]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        return {
            url: result if not isinstance(result, Exception) else None
            for url, result in results
        }
