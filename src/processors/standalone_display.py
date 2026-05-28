"""
Standalone Display Area Manager

Provides unfiltered feeds for specific platforms or RSS sources,
bypassing keyword filtering. Inspired by TrendRadar v5.0.0+.

Features:
- Complete platform feeds without keyword filtering
- RSS source standalone display
- Optional AI analysis without push display
- Configurable max items per source
"""

import logging
from typing import Any, Dict, List, Optional

from src.models import ContentItem, SourceType

logger = logging.getLogger(__name__)


class StandaloneDisplayManager:
    """
    Manages standalone display areas for unfiltered content.
    
    Allows users to see complete feeds from specific platforms
    or RSS sources without keyword filtering interference.
    """
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize standalone display manager.
        
        Args:
            config: Configuration dictionary with standalone settings
        """
        self.config = config
        standalone_config = config.get('display', {}).get('standalone', {})
        
        # Settings
        self.enabled = standalone_config.get('enabled', False)
        self.platforms = standalone_config.get('platforms', [])
        self.rss_feeds = standalone_config.get('rss_feeds', [])
        self.max_items = standalone_config.get('max_items', 20)
        self.ai_analysis = standalone_config.get('ai_analysis', False)
        
        # State
        self._standalone_items: Dict[str, List[ContentItem]] = {}
        
        logger.info(
            f"Standalone display initialized: "
            f"enabled={self.enabled}, "
            f"platforms={len(self.platforms)}, "
            f"rss_feeds={len(self.rss_feeds)}"
        )
    
    def should_include_platform(self, platform_id: str) -> bool:
        """
        Check if a platform should have standalone display.
        
        Args:
            platform_id: Platform identifier (e.g., 'hackernews', 'reddit')
            
        Returns:
            True if platform should show complete feed
        """
        if not self.enabled:
            return False
        
        return platform_id in self.platforms
    
    def should_include_rss_feed(self, feed_url: str) -> bool:
        """
        Check if an RSS feed should have standalone display.
        
        Args:
            feed_url: RSS feed URL
            
        Returns:
            True if feed should show complete content
        """
        if not self.enabled:
            return False
        
        # Check exact match or partial match
        for configured_feed in self.rss_feeds:
            if configured_feed in feed_url or feed_url in configured_feed:
                return True
        
        return False
    
    async def collect_standalone_items(
        self,
        all_items: List[ContentItem],
        filtered_items: List[ContentItem]
    ) -> Dict[str, List[ContentItem]]:
        """
        Collect items for standalone display areas.
        
        Extracts complete feeds for configured platforms/RSS sources
        that would otherwise be filtered out by keywords.
        
        Args:
            all_items: All fetched items (before filtering)
            filtered_items: Items after keyword/AI filtering
            
        Returns:
            Dictionary mapping source names to their standalone items
        """
        if not self.enabled:
            logger.debug("Standalone display disabled")
            return {}
        
        standalone_items = {}
        
        # Group all items by source
        items_by_source: Dict[str, List[ContentItem]] = {}
        for item in all_items:
            source_key = self._get_source_key(item)
            if source_key not in items_by_source:
                items_by_source[source_key] = []
            items_by_source[source_key].append(item)
        
        # Collect standalone feeds for configured platforms
        for platform_id in self.platforms:
            if platform_id in items_by_source:
                items = items_by_source[platform_id]
                
                # Sort by rank/score and limit
                items.sort(key=lambda x: x.rank or 999)
                limited_items = items[:self.max_items]
                
                standalone_items[f"Platform: {platform_id}"] = limited_items
                logger.info(
                    f"Standalone platform '{platform_id}': "
                    f"{len(limited_items)} items"
                )
        
        # Collect standalone feeds for configured RSS sources
        for rss_feed in self.rss_feeds:
            # Find matching RSS items
            rss_items = [
                item for item in all_items
                if item.source_type == SourceType.RSS and
                rss_feed in (item.url or '')
            ]
            
            if rss_items:
                # Sort by published date (newest first)
                rss_items.sort(
                    key=lambda x: x.published_at or '',
                    reverse=True
                )
                limited_items = rss_items[:self.max_items]
                
                feed_name = self._extract_feed_name(rss_feed)
                standalone_items[f"RSS: {feed_name}"] = limited_items
                logger.info(
                    f"Standalone RSS '{feed_name}': "
                    f"{len(limited_items)} items"
                )
        
        self._standalone_items = standalone_items
        logger.info(
            f"Collected {len(standalone_items)} standalone feeds"
        )
        
        return standalone_items
    
    def _get_source_key(self, item: ContentItem) -> str:
        """Get source identifier for an item."""
        if item.source_type == SourceType.RSS:
            return f"rss_{item.source}"
        else:
            return item.source_type.value if item.source_type else "unknown"
    
    def _extract_feed_name(self, feed_url: str) -> str:
        """Extract readable name from RSS feed URL."""
        # Simple extraction - can be enhanced
        if 'techcrunch' in feed_url:
            return 'TechCrunch'
        elif 'ycombinator' in feed_url or 'hackernews' in feed_url:
            return 'Hacker News'
        elif 'reddit' in feed_url:
            return 'Reddit'
        else:
            # Use last part of URL
            return feed_url.split('/')[-1] or feed_url
    
    def get_standalone_feeds(self) -> Dict[str, List[ContentItem]]:
        """
        Get collected standalone feeds.
        
        Returns:
            Dictionary of standalone feeds
        """
        return self._standalone_items
    
    def get_standalone_summary(self) -> str:
        """
        Generate summary text for standalone feeds.
        
        Returns:
            Formatted summary string
        """
        if not self._standalone_items:
            return ""
        
        lines = ["\n📋 Standalone Display Areas (Unfiltered Feeds)", "=" * 60]
        
        for feed_name, items in self._standalone_items.items():
            lines.append(f"\n{feed_name} ({len(items)} items):")
            lines.append("-" * 40)
            
            for idx, item in enumerate(items[:10], 1):  # Show first 10
                rank_str = f"[{item.rank}]" if item.rank else ""
                lines.append(f"  {idx}. {rank_str} {item.title}")
                if item.url:
                    lines.append(f"     {item.url}")
            
            if len(items) > 10:
                lines.append(f"  ... and {len(items) - 10} more items")
        
        return "\n".join(lines)
    
    def should_analyze_with_ai(self) -> bool:
        """
        Check if standalone feeds should be analyzed with AI.
        
        Returns:
            True if AI analysis is enabled for standalone feeds
        """
        return self.enabled and self.ai_analysis
    
    def get_stats(self) -> Dict[str, Any]:
        """
        Get statistics about standalone displays.
        
        Returns:
            Statistics dictionary
        """
        total_items = sum(
            len(items) for items in self._standalone_items.values()
        )
        
        return {
            'enabled': self.enabled,
            'platform_count': len(self.platforms),
            'rss_feed_count': len(self.rss_feeds),
            'total_standalone_items': total_items,
            'feeds': list(self._standalone_items.keys())
        }
    
    def clear_cache(self):
        """Clear cached standalone items."""
        self._standalone_items.clear()
        logger.debug("Standalone display cache cleared")


def create_standalone_manager(config: Dict[str, Any]) -> StandaloneDisplayManager:
    """
    Factory function to create standalone display manager.
    
    Args:
        config: Full configuration dictionary
        
    Returns:
        Configured StandaloneDisplayManager instance
    """
    return StandaloneDisplayManager(config)
