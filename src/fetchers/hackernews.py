"""Hacker News API fetcher"""

import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Any

from .base import BaseFetcher
from ..models import ContentItem, FetchResult, SourceType
from ..utils.logger import logger


class HackerNewsFetcher(BaseFetcher):
    """
    Fetcher for Hacker News using Firebase Realtime Database API.
    
    Features:
    - Fetch top stories
    - Concurrent story detail retrieval
    - Optional comment fetching
    - Score and time filtering
    """
    
    BASE_URL = "https://hacker-news.firebaseio.com/v0"
    
    async def fetch(self, since: datetime, limit: int = 20) -> FetchResult:
        """
        Fetch top stories from Hacker News.
        
        Args:
            since: Only fetch items published after this time
            limit: Maximum number of stories to fetch
            
        Returns:
            FetchResult with fetched items
        """
        if not self.enabled:
            return FetchResult(source_name="HackerNews", items=[], success=False, error="HackerNews fetcher disabled")
        
        try:
            # Get top story IDs
            top_stories = await self._get_top_stories()
            
            if not top_stories:
                return FetchResult(source_name="HackerNews", items=[], success=False, error="Failed to fetch top stories")
            
            # Limit number of stories to fetch
            story_ids = top_stories[:self.config.get('fetch_top_stories', 30)]
            
            # Fetch story details concurrently
            tasks = [self._fetch_story(story_id, since) for story_id in story_ids]
            results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Filter successful results and apply minimum score filter
            min_score = self.config.get('min_score', 0)
            items = []
            
            for result in results:
                if isinstance(result, Exception):
                    logger.error(f"Error fetching story: {result}")
                    continue
                
                if result is None:
                    continue
                
                # Apply minimum score filter
                if result.score and result.score < min_score:
                    continue
                
                items.append(result)
                
                # Stop if we have enough items
                if len(items) >= limit:
                    break
            
            logger.info(f"Fetched {len(items)} stories from Hacker News")
            
            return FetchResult(
                source_name="HackerNews",
                items=items,
                success=len(items) > 0
            )
            
        except Exception as e:
            logger.error(f"HackerNews fetch failed: {e}")
            return FetchResult(
                source_name="HackerNews",
                items=[],
                success=False,
                error=str(e)
            )
    
    async def _get_top_stories(self) -> List[int]:
        """
        Get list of top story IDs.
        
        Returns:
            List of story IDs
        """
        url = f"{self.BASE_URL}/topstories.json"
        response = await self.client.get(url)
        return response.json() or []
    
    async def _fetch_story(self, story_id: int, since: datetime) -> ContentItem | None:
        """
        Fetch details for a single story.
        
        Args:
            story_id: Story ID
            since: Minimum publication time
            
        Returns:
            ContentItem or None if filtered out
        """
        try:
            # Fetch story details
            url = f"{self.BASE_URL}/item/{story_id}.json"
            response = await self.client.get(url)
            story = response.json()
            
            if not story:
                return None
            
            # Check if it's a valid story (not job/poll)
            if story.get('type') != 'story':
                return None
            
            # Check publication time
            timestamp = story.get('time', 0)
            published_at = datetime.fromtimestamp(timestamp, tz=timezone.utc)
            
            if published_at < since:
                return None
            
            # Build content with comments if enabled
            content = story.get('text', '')
            comments_text = ""
            
            if self.config.get('fetch_comments', False):
                comments_text = await self._fetch_comments(story.get('kids', []))
            
            if comments_text:
                content = (content + "\n\n--- Top Comments ---\n" + comments_text).strip()
            
            # Generate ID
            item_id = self._generate_id("hackernews", "top", story_id)
            
            # Build metadata
            metadata = {
                'score': story.get('score', 0),
                'descendants': story.get('descendants', 0),
                'discussion_url': f"https://news.ycombinator.com/item?id={story_id}",
                'comment_count': len(story.get('kids', []))
            }
            
            # Create ContentItem with platform score (DailyHotApi-inspired)
            item = ContentItem(
                id=item_id,
                source_type=SourceType.HACKERNEWS,
                title=story.get('title', 'No Title'),
                url=story.get('url', f"https://news.ycombinator.com/item?id={story_id}"),
                content=self._truncate_content(content, 2000) if content else None,
                author=story.get('by', ''),
                published_at=published_at,
                score=story.get('score', 0),
                comments=story.get('descendants', 0),
                platform_score=float(story.get('score', 0)),  # Native HN points
                platform_score_type='points',  # Hacker News uses "points"
                metadata=metadata
            )
            
            return item
            
        except Exception as e:
            logger.error(f"Failed to fetch story {story_id}: {e}")
            return None
    
    async def _fetch_comments(self, comment_ids: List[int], max_comments: int = None) -> str:
        """
        Fetch and format top-level comments.
        
        Args:
            comment_ids: List of comment IDs
            max_comments: Maximum number of comments to fetch
            
        Returns:
            Formatted comments text
        """
        if not comment_ids:
            return ""
        
        max_comments = max_comments or self.config.get('max_comments', 5)
        comment_ids = comment_ids[:max_comments]
        
        # Fetch comments concurrently
        tasks = [self._fetch_comment(cid) for cid in comment_ids]
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Format comments
        comments = []
        for result in results:
            if isinstance(result, Exception) or result is None:
                continue
            comments.append(result)
        
        return "\n\n".join(comments)
    
    async def _fetch_comment(self, comment_id: int) -> str | None:
        """
        Fetch a single comment.
        
        Args:
            comment_id: Comment ID
            
        Returns:
            Formatted comment string or None
        """
        try:
            url = f"{self.BASE_URL}/item/{comment_id}.json"
            response = await self.client.get(url)
            comment = response.json()
            
            if not comment or comment.get('deleted') or comment.get('dead'):
                return None
            
            author = comment.get('by', 'Anonymous')
            text = comment.get('text', '')
            
            # Remove HTML tags (simple approach)
            import re
            text = re.sub(r'<[^>]+>', '', text)
            
            # Truncate long comments
            if len(text) > 500:
                text = text[:500] + "..."
            
            return f"[{author}]: {text}"
            
        except Exception as e:
            logger.error(f"Failed to fetch comment {comment_id}: {e}")
            return None
