"""RSS/Atom feed fetcher"""

import feedparser
from datetime import datetime, timezone
from typing import List

from .base import BaseFetcher
from ..models import ContentItem, FetchResult, SourceType
from ..utils.logger import logger
from ..utils.time_utils import parse_iso_date


class RSSFetcher(BaseFetcher):
    """
    Fetcher for RSS and Atom feeds.
    
    Supports:
    - RSS 2.0
    - Atom 1.0
    - Environment variable substitution in URLs
    - Multiple feeds configuration
    """
    
    async def fetch(self, since: datetime, limit: int = 20) -> FetchResult:
        """
        Fetch items from configured RSS feeds.

        Args:
            since: Only fetch items published after this time
            limit: Maximum number of items per feed (default)

        Returns:
            FetchResult with fetched items
        """
        if not self.enabled:
            return FetchResult(source_name="RSS", items=[], success=False, error="RSS fetcher disabled")

        feeds_config = self.config.get('feeds', [])
        if not feeds_config:
            logger.warning("No RSS feeds configured")
            return FetchResult(source_name="RSS", items=[], success=True)

        all_items = []
        failed_feeds = []

        for feed_config in feeds_config:
            try:
                feed_name = feed_config.get('name', 'Unknown')
                feed_url = feed_config.get('url', '')

                if not feed_url:
                    logger.warning(f"Feed '{feed_name}' has no URL")
                    continue

                # Get per-feed limit (falls back to global limit)
                feed_limit = feed_config.get('fetch_limit', limit)

                # Substitute environment variables in URL
                feed_url = self._substitute_env_vars(feed_url)

                # Parse feed
                logger.debug(f"Fetching RSS feed: {feed_name} (limit: {feed_limit})")
                result = feedparser.parse(feed_url)

                # Check for errors
                if result.bozo and result.bozo_exception:
                    logger.warning(f"Feed '{feed_name}' parse warning: {result.bozo_exception}")

                # Process entries
                feed_items = []
                for entry in result.entries[:feed_limit]:
                    try:
                        item = self._parse_entry(entry, feed_name, feed_config)
                        
                        # Filter by publication date (only if since is provided)
                        if since is not None and item.published_at < since:
                            continue
                        
                        feed_items.append(item)
                    except Exception as e:
                        logger.error(f"Failed to parse entry from '{feed_name}': {e}")
                        continue
                
                all_items.extend(feed_items)
                logger.info(f"Fetched {len(feed_items)} items from '{feed_name}'")
                
            except Exception as e:
                logger.error(f"Failed to fetch feed '{feed_config.get('name', 'Unknown')}': {e}")
                failed_feeds.append(feed_config.get('name', 'Unknown'))
        
        # Build result
        success = len(all_items) > 0 or len(failed_feeds) < len(feeds_config)
        error = f"Failed feeds: {', '.join(failed_feeds)}" if failed_feeds else None
        
        return FetchResult(
            source_name="RSS",
            items=all_items,
            success=success,
            error=error
        )
    
    def _parse_entry(self, entry: dict, feed_name: str, feed_config: dict) -> ContentItem:
        """
        Parse a single RSS/Atom entry into ContentItem.
        
        Args:
            entry: Parsed feed entry
            feed_name: Name of the feed
            feed_config: Feed configuration
            
        Returns:
            ContentItem object
        """
        # Extract ID (prefer guid/id, fallback to link)
        entry_id = entry.get('id', entry.get('link', ''))
        
        # Extract title
        title = entry.get('title', 'No Title')
        
        # Extract URL/link
        url = entry.get('link', '')
        
        # Extract content/summary
        content = ''
        if hasattr(entry, 'summary'):
            content = entry.summary
        elif hasattr(entry, 'content') and entry.content:
            content = entry.content[0].value
        elif hasattr(entry, 'description'):
            content = entry.description
        
        # Truncate if too long
        content = self._truncate_content(content, max_length=2000)
        
        # Extract author
        author = entry.get('author', '')
        if not author and hasattr(entry, 'authors') and entry.authors:
            author = entry.authors[0].get('name', '')
        
        # Extract publication date
        published_at = self._extract_published_date(entry)
        
        # Generate standardized ID
        item_id = self._generate_id("rss", feed_name.replace(' ', '_').lower(), entry_id)
        
        # Build metadata
        metadata = {
            'feed_name': feed_name,
            'category': feed_config.get('category', ''),
        }
        
        # Create ContentItem
        item = ContentItem(
            id=item_id,
            source_type=SourceType.RSS,
            title=title,
            url=url,
            content=content,
            author=author,
            published_at=published_at,
            metadata=metadata
        )
        
        return item
    
    def _extract_published_date(self, entry: dict) -> datetime:
        """
        Extract and parse publication date from entry.
        
        Args:
            entry: Parsed feed entry
            
        Returns:
            Datetime object (defaults to now if parsing fails)
        """
        # feedparser provides parsed time tuples in 'published_parsed', 'updated_parsed', etc.
        # These are already parsed and more reliable than string parsing
        
        # Try published_parsed first (already parsed by feedparser)
        time_tuple = entry.get('published_parsed')
        
        # Fallback to updated_parsed
        if not time_tuple:
            time_tuple = entry.get('updated_parsed')
        
        # Fallback to created_parsed
        if not time_tuple:
            time_tuple = entry.get('created_parsed')
        
        # If we have a parsed time tuple, convert to datetime
        if time_tuple:
            try:
                # time_tuple is a struct_time (9-element tuple)
                dt = datetime(*time_tuple[:6], tzinfo=timezone.utc)
                return dt
            except (TypeError, ValueError) as e:
                logger.debug(f"Failed to convert time tuple: {e}")
        
        # Fallback: try parsing date strings
        date_string = entry.get('published', '')
        if not date_string:
            date_string = entry.get('updated', '')
        if not date_string:
            date_string = entry.get('created', '')
        
        if date_string:
            parsed = parse_iso_date(date_string)
            if parsed:
                return parsed
        
        # Default to current time if all else fails
        logger.debug(f"Could not parse publication date for entry title: '{entry.get('title', 'No title')[:50]}...', using current time")
        return datetime.now(timezone.utc)
