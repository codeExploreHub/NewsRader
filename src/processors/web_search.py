"""Web search integration for content enrichment.

Provides DuckDuckGo search functionality to gather background context
for news items during the AI enrichment phase.
"""

import asyncio
import sys
import os
from typing import List, Dict, Optional

try:
    from duckduckgo_search import DDGS
except ImportError:
    DDGS = None


class WebSearcher:
    """Search the web for relevant context using DuckDuckGo."""

    def __init__(self, max_results: int = 3):
        """Initialize searcher.

        Args:
            max_results: Maximum number of results per query
        """
        self.max_results = max_results

    async def search(self, query: str) -> List[Dict[str, str]]:
        """Search the web for a given query.

        Args:
            query: Search query string

        Returns:
            List of dicts with keys: title, url, body
        """
        if DDGS is None:
            print("Warning: duckduckgo-search not installed. Install with: pip install duckduckgo-search")
            return []

        try:
            # Suppress primp "Impersonate ... does not exist" stderr warning
            stderr = sys.stderr
            sys.stderr = open(os.devnull, "w")
            try:
                ddgs = DDGS()
                results = await asyncio.to_thread(
                    lambda: ddgs.text(query, max_results=self.max_results)
                )
            finally:
                sys.stderr.close()
                sys.stderr = stderr
        except Exception as e:
            print(f"Search error for '{query}': {e}")
            return []

        return [
            {
                "title": r.get("title", ""),
                "url": r.get("href", ""),
                "body": r.get("body", "")
            }
            for r in (results or [])
        ]

    async def search_multiple(self, queries: List[str]) -> Dict[str, List[Dict[str, str]]]:
        """Search for multiple queries concurrently.

        Args:
            queries: List of search queries

        Returns:
            Dict mapping each query to its search results
        """
        tasks = [self.search(q) for q in queries]
        results = await asyncio.gather(*tasks, return_exceptions=True)

        return {
            query: result if isinstance(result, list) else []
            for query, result in zip(queries, results)
        }
