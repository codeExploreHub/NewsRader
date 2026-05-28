"""Reddit API fetcher"""

import asyncio
from datetime import datetime, timezone
from typing import List

from .base import BaseFetcher
from ..models import ContentItem, FetchResult, SourceType
from ..utils.logger import logger


class RedditFetcher(BaseFetcher):
    """
    Fetcher for Reddit using public JSON API.
    
    Features:
    - Monitor multiple subreddits
    - Sort by hot/new/top/rising
    - Optional comment fetching
    - Minimum score filtering
    """
    
    BASE_URL = "https://www.reddit.com"
    
    async def fetch(self, since: datetime, limit: int = 20) -> FetchResult:
        """
        Fetch posts from configured subreddits.
        
        Args:
            since: Only fetch items published after this time
            limit: Maximum number of posts per subreddit
            
        Returns:
            FetchResult with fetched items
        """
        if not self.enabled:
            return FetchResult(source_name="Reddit", items=[], success=False, error="Reddit fetcher disabled")
        
        subreddits = self.config.get('subreddits', [])
        if not subreddits:
            logger.warning("No subreddits configured")
            return FetchResult(source_name="Reddit", items=[], success=True)
        
        all_items = []
        sort = self.config.get('sort', 'hot')
        min_score = self.config.get('min_score', 0)
        
        # Fetch from each subreddit (support both string and dict formats)
        tasks = []
        for subreddit in subreddits:
            if isinstance(subreddit, dict):
                # Horizon format: {'subreddit': 'technology', 'sort': 'hot', 'enabled': True, 'fetch_limit': 15, 'min_score': 60}
                # OR legacy format: {'name': 'technology', 'sort': 'hot', 'enabled': True}
                if not subreddit.get('enabled', True):
                    continue
                # Support both 'subreddit' and 'name' keys
                sub_name = subreddit.get('subreddit') or subreddit.get('name', '')
                sub_sort = subreddit.get('sort', sort)
                sub_fetch_limit = subreddit.get('fetch_limit', limit)
                sub_min_score = subreddit.get('min_score', min_score)
            else:
                # String format: 'technology'
                sub_name = subreddit
                sub_sort = sort
                sub_fetch_limit = limit
                sub_min_score = min_score

            tasks.append(self._fetch_subreddit(sub_name, sub_sort, since, sub_fetch_limit, sub_min_score))
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Error fetching subreddit: {result}")
            elif result:
                all_items.extend(result)
        
        logger.info(f"Fetched {len(all_items)} posts from Reddit")
        
        return FetchResult(
            source_name="Reddit",
            items=all_items,
            success=len(all_items) > 0
        )
    
    async def _fetch_subreddit(
        self,
        subreddit: str,
        sort: str,
        since: datetime,
        limit: int,
        min_score: int
    ) -> List[ContentItem]:
        """
        Fetch posts from a single subreddit.
        
        Args:
            subreddit: Subreddit name
            sort: Sort method (hot/new/top/rising)
            since: Minimum publication time
            limit: Maximum posts to fetch
            min_score: Minimum score threshold
            
        Returns:
            List of ContentItems
        """
        try:
            url = f"{self.BASE_URL}/r/{subreddit}/{sort}.json"
            params = {'limit': limit}
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            posts = data.get('data', {}).get('children', [])
            items = []
            
            for post_data in posts:
                post = post_data.get('data', {})
                
                # Skip stickied posts
                if post.get('stickied'):
                    continue
                
                # Check timestamp
                created_utc = post.get('created_utc', 0)
                published_at = datetime.fromtimestamp(created_utc, tz=timezone.utc)
                
                if published_at < since:
                    continue
                
                # Check minimum score
                score = post.get('score', 0)
                if score < min_score:
                    continue
                
                # Build content with comments if enabled
                content = post.get('selftext', '')
                if self.config.get('fetch_comments', False):
                    comments_text = await self._fetch_comments(post.get('id'), subreddit)
                    if comments_text:
                        content = (content + "\n\n--- Top Comments ---\n" + comments_text).strip()
                
                # Generate ID
                item_id = self._generate_id("reddit", subreddit, post.get('id'))
                
                # Build URL
                post_url = f"https://www.reddit.com{post.get('permalink', '')}"
                
                # Build metadata
                metadata = {
                    'subreddit': subreddit,
                    'score': score,
                    'upvote_ratio': post.get('upvote_ratio', 0),
                    'num_comments': post.get('num_comments', 0),
                    'discussion_url': post_url
                }
                
                # Create ContentItem with platform score (DailyHotApi-inspired)
                item = ContentItem(
                    id=item_id,
                    source_type=SourceType.REDDIT,
                    title=post.get('title', 'No Title'),
                    url=post_url,
                    content=self._truncate_content(content, 2000) if content else None,
                    author=post.get('author', ''),
                    published_at=published_at,
                    score=score,
                    comments=post.get('num_comments', 0),
                    platform_score=float(score),  # Native Reddit upvotes
                    platform_score_type='upvotes',  # Reddit uses "upvotes"
                    metadata=metadata
                )
                
                items.append(item)
            
            logger.debug(f"Fetched {len(items)} posts from r/{subreddit}")
            return items
            
        except Exception as e:
            logger.error(f"Failed to fetch r/{subreddit}: {e}")
            return []
    
    async def _fetch_comments(self, post_id: str, subreddit: str, max_comments: int = None) -> str:
        """
        Fetch top-level comments for a post.
        
        Args:
            post_id: Post ID
            subreddit: Subreddit name
            max_comments: Maximum comments to fetch
            
        Returns:
            Formatted comments text
        """
        max_comments = max_comments or self.config.get('max_comments', 3)
        
        try:
            url = f"{self.BASE_URL}/r/{subreddit}/comments/{post_id}.json"
            params = {'limit': max_comments, 'sort': 'top'}
            
            response = await self.client.get(url, params=params)
            data = response.json()
            
            # Comments are in the second element of the array
            if len(data) < 2:
                return ""
            
            comments_data = data[1].get('data', {}).get('children', [])
            comments = []
            
            for comment_data in comments_data[:max_comments]:
                comment = comment_data.get('data', {})
                
                # Skip deleted/removed comments
                if comment.get('body') in ['[deleted]', '[removed]']:
                    continue
                
                author = comment.get('author', 'Anonymous')
                body = comment.get('body', '')
                
                # Remove newlines and truncate
                body = body.replace('\n', ' ').strip()
                if len(body) > 500:
                    body = body[:500] + "..."
                
                comments.append(f"[{author}]: {body}")
            
            return "\n\n".join(comments)
            
        except Exception as e:
            logger.error(f"Failed to fetch comments for post {post_id}: {e}")
            return ""
