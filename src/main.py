"""Main orchestrator for NewsRader pipeline"""

import asyncio
import time
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any

from .config_loader import load_config
from .models import ContentItem, FetchResult, ProcessingStats
from .utils.logger import logger
from .utils.http_client import HTTPClient
from .cache import get_cache  # Import cache system
from .fetchers.rss_fetcher import RSSFetcher
from .fetchers.hackernews import HackerNewsFetcher
from .fetchers.reddit import RedditFetcher


class NewsRaderOrchestrator:
    """
    Main orchestrator that coordinates the entire news aggregation pipeline.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize orchestrator with configuration.
        
        Args:
            config: Loaded configuration dictionary
        """
        self.config = config
        self.stats = ProcessingStats()
        
        # Initialize dual-layer cache (DailyHotApi-inspired)
        cache_config = config.get('cache', {})
        if cache_config.get('enabled', True):
            self.cache = get_cache(
                redis_url=cache_config.get('redis_url', ''),
                default_ttl=cache_config.get('default_ttl', 3600),
                max_memory_items=cache_config.get('max_memory_items', 1000)
            )
            logger.info("💾 Dual-layer cache initialized")
        else:
            self.cache = None
        
        # Initialize HTTP client with UA rotation (DailyHotApi-inspired)
        self.http_client = HTTPClient(rotate_user_agent=True)
    
    async def run(self):
        """
        Execute the full news aggregation pipeline.
        """
        start_time = time.time()
        logger.info("=" * 60)
        logger.info("NewsRader - AI-Powered News Aggregation")
        logger.info("=" * 60)
        
        try:
            # Step 1: Determine time window
            hours = self.config.get('filtering', {}).get('time_window_hours', 24)
            since = datetime.now(timezone.utc) - timedelta(hours=hours)
            logger.info(f"Fetching items since: {since.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            
            # Step 2: Fetch from all sources
            all_items = await self._fetch_all_sources(since)
            self.stats.total_fetched = len(all_items)
            logger.info(f"✓ Fetched {len(all_items)} total items")
            
            if not all_items:
                logger.warning("No items fetched. Check your configuration.")
                return
            
            # Step 3: Deduplication
            deduped_items = self._deduplicate_items(all_items)
            self.stats.after_deduplication = len(deduped_items)
            logger.info(f"✓ After deduplication: {len(deduped_items)} items")
            
            # Step 4: Sort by score/time (basic ranking without AI)
            ranked_items = self._rank_items(deduped_items)
            
            # Step 5: Limit to final count
            final_count = self.config.get('filtering', {}).get('final_item_count', 10)
            final_items = ranked_items[:final_count]
            self.stats.final_count = len(final_items)
            logger.info(f"✓ Final selection: {len(final_items)} items")
            
            # Step 6: Generate outputs
            await self._generate_outputs(final_items)
            
            # Calculate stats
            self.stats.processing_time_seconds = time.time() - start_time
            
            # Print summary
            logger.info("\n" + self.stats.summary())
            logger.info("=" * 60)
            logger.info("✅ NewsRader run completed successfully!")
            logger.info("=" * 60)
            
        except Exception as e:
            logger.error(f"Pipeline failed: {e}", exc_info=True)
            raise
        finally:
            await self.http_client.close()
    
    async def _fetch_all_sources(self, since: datetime) -> List[ContentItem]:
        """
        Fetch items from all configured sources concurrently.
        
        Args:
            since: Time window start
            
        Returns:
            List of all fetched items
        """
        fetchers = []
        max_per_source = self.config.get('filtering', {}).get('max_items_per_source', 20)
        
        # Initialize RSS fetcher
        rss_config = self.config.get('rss', {})
        if rss_config.get('enabled', False):
            fetchers.append(("RSS", RSSFetcher(rss_config, self.http_client, cache=self.cache)))
        
        # Initialize Hacker News fetcher
        hn_config = self.config.get('hackernews', {})
        if hn_config.get('enabled', False):
            fetchers.append(("HackerNews", HackerNewsFetcher(hn_config, self.http_client, cache=self.cache)))
        
        # Initialize Reddit fetcher
        reddit_config = self.config.get('reddit', {})
        if reddit_config.get('enabled', False):
            fetchers.append(("Reddit", RedditFetcher(reddit_config, self.http_client, cache=self.cache)))
        
        if not fetchers:
            logger.warning("No sources enabled in configuration")
            return []
        
        # Fetch concurrently
        tasks = [
            self._fetch_with_name(name, fetcher, since, max_per_source)
            for name, fetcher in fetchers
        ]
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        # Combine all items
        all_items = []
        for result in results:
            if isinstance(result, Exception):
                logger.error(f"Fetch error: {result}")
            elif result:
                all_items.extend(result)
        
        return all_items
    
    async def _fetch_with_name(
        self,
        name: str,
        fetcher,
        since: datetime,
        limit: int
    ) -> List[ContentItem]:
        """
        Fetch from a single source with error handling.
        
        Args:
            name: Source name for logging
            fetcher: Fetcher instance
            since: Time window
            limit: Max items
            
        Returns:
            List of fetched items
        """
        try:
            logger.info(f"Fetching from {name}...")
            result = await fetcher.fetch(since, limit)
            
            if result.success:
                logger.info(f"  ✓ {name}: {result.item_count} items")
                return result.items
            else:
                logger.warning(f"  ✗ {name}: {result.error}")
                return []
                
        except Exception as e:
            logger.error(f"  ✗ {name} failed: {e}")
            return []
    
    def _deduplicate_items(self, items: List[ContentItem]) -> List[ContentItem]:
        """
        Remove duplicate items based on normalized URLs.
        
        Args:
            items: List of items
            
        Returns:
            Deduplicated list
        """
        seen_urls = set()
        unique_items = []
        
        for item in items:
            # Normalize URL
            from .utils.url_utils import normalize_url
            normalized = normalize_url(str(item.url))
            
            if normalized not in seen_urls:
                seen_urls.add(normalized)
                unique_items.append(item)
        
        duplicates_removed = len(items) - len(unique_items)
        if duplicates_removed > 0:
            logger.info(f"  Removed {duplicates_removed} duplicates")
        
        return unique_items
    
    def _rank_items(self, items: List[ContentItem]) -> List[ContentItem]:
        """
        Rank items by score and recency.
        
        Simple ranking: combine score with time decay.
        
        Args:
            items: List of items
            
        Returns:
            Sorted list (highest rank first)
        """
        now = datetime.now(timezone.utc)
        
        def rank_score(item: ContentItem) -> float:
            # Base score from platform
            base_score = item.score or 0
            
            # Time decay (newer is better)
            age_hours = (now - item.published_at).total_seconds() / 3600
            time_factor = 1.0 / (1.0 + age_hours / 24.0)  # Decay over 24 hours
            
            # Combined score
            return base_score * time_factor
        
        # Sort by rank score (descending)
        ranked = sorted(items, key=rank_score, reverse=True)
        
        return ranked
    
    async def _generate_outputs(self, items: List[ContentItem]):
        """
        Generate output files.
        
        Args:
            items: Final selected items
        """
        output_dir = self.config.get('output', {}).get('output_dir', './data/output')
        
        # Generate Markdown report
        markdown_content = self._generate_markdown_report(items)
        
        # Save to file
        from pathlib import Path
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        date_str = datetime.now().strftime('%Y-%m-%d')
        md_path = Path(output_dir) / f"briefing-{date_str}.md"
        
        with open(md_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        logger.info(f"✓ Markdown report saved to: {md_path}")
    
    def _generate_markdown_report(self, items: List[ContentItem]) -> str:
        """
        Generate Markdown formatted briefing.
        
        Args:
            items: Items to include
            
        Returns:
            Markdown content string
        """
        lines = []
        date_str = datetime.now().strftime('%Y-%m-%d %H:%M')
        
        # Header
        lines.append(f"# NewsRader Daily Briefing")
        lines.append(f"\n*Generated: {date_str}*")
        lines.append(f"\n---\n")
        
        # Summary
        lines.append(f"## 📊 Summary\n")
        lines.append(f"- **Total Sources Checked**: {self._count_enabled_sources()}")
        lines.append(f"- **Items Collected**: {self.stats.total_fetched}")
        lines.append(f"- **After Filtering**: {self.stats.final_count}")
        lines.append(f"\n---\n")
        
        # Top Stories
        lines.append(f"## 🔥 Top Stories\n")
        
        for idx, item in enumerate(items, 1):
            # Title with link
            lines.append(f"### {idx}. [{item.title}]({item.url})")
            
            # Score - Always show AI score (10-point scale)
            if item.ai_score:
                # Show AI score with emoji indicator
                if item.ai_score >= 8:
                    score_emoji = "🔥"
                elif item.ai_score >= 6:
                    score_emoji = "⭐"
                else:
                    score_emoji = "•"
                lines.append(f"**Score**: {score_emoji} {item.ai_score:.1f}/10")
            elif item.score:
                # Fallback to platform score if no AI score
                lines.append(f"**Score**: {item.score} points")
            
            # Author and time
            author_str = f" by {item.author}" if item.author else ""
            time_str = item.published_at.strftime('%H:%M')
            lines.append(f"*{item.source_type.value}{author_str} · {time_str}*\n")
            
            # Content/summary if available
            if item.content:
                # Show first 200 chars
                preview = item.content[:200].strip()
                if len(item.content) > 200:
                    preview += "..."
                lines.append(f"{preview}\n")
            
            lines.append("---\n")
        
        # Footer
        lines.append(f"\n*Generated by NewsRader | AI-powered news aggregation*")
        
        return "\n".join(lines)
    
    def _count_enabled_sources(self) -> int:
        """Count number of enabled sources."""
        count = 0
        if self.config.get('rss', {}).get('enabled', False):
            count += 1
        if self.config.get('hackernews', {}).get('enabled', False):
            count += 1
        if self.config.get('reddit', {}).get('enabled', False):
            count += 1
        return count


async def run_pipeline():
    """
    Convenience function to run the full pipeline.
    """
    # Load configuration
    config = load_config()
    
    # Create and run orchestrator
    orchestrator = NewsRaderOrchestrator(config)
    await orchestrator.run()
