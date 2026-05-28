"""
Test AI Scorer with real RSS data.

This test pulls a single item from RSS feeds configured in config.json
and tests the actual scoring functionality with real AI providers.

Usage:
    python tests/test_ai_scorer.py
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.processors.ai_scorer import AIScorer
from src.ai.client import AIClient
from src.fetchers.rss_fetcher import RSSFetcher
from src.config_loader import ConfigLoader
from src.models import ContentItem
from src.utils.http_client import HTTPClient


async def test_real_scoring():
    """Test AI scoring with real RSS data."""
    print("=" * 60)
    print("AI Scorer Real Data Test")
    print("=" * 60)
    
    # Load configuration
    config_loader = ConfigLoader()
    config = config_loader.load()
    
    # Get RSS feeds from config
    rss_sources = config.get('sources', {}).get('rss', [])
    if not rss_sources:
        print("No RSS feeds found in config")
        return False
    
    # Find first enabled RSS feed
    feed_config = None
    for feed in rss_sources:
        if feed.get('enabled', True):
            feed_config = feed
            break
    
    if not feed_config:
        print("No enabled RSS feeds found")
        return False
    
    print(f"\nFetching from RSS feed: {feed_config.get('name', 'Unknown')}")
    print(f"URL: {feed_config.get('url', 'Unknown')}")
    
    # Create HTTP client and RSS fetcher - need to pass feeds in proper format
    rss_fetcher_config = {
        'enabled': True,
        'feeds': [feed_config]
    }
    
    async with HTTPClient() as http_client:
        fetcher = RSSFetcher(rss_fetcher_config, http_client)
        result = await fetcher.fetch(since=None, limit=1)
    
    # Extract items from FetchResult
    items = result.items if hasattr(result, 'items') else result
    if not items:
        print("No items fetched from RSS feed")
        return False
    
    # Take first item
    item = items[0]
    print(f"\nFetched item:")
    print(f"   Title: {item.title[:50]}...")
    print(f"   URL: {str(item.url)[:50]}...")
    print(f"   Published: {item.published_at}")
    print(f"   Author: {item.author or 'Unknown'}")
    
    # Create AI client with providers from config
    ai_config = config.get('ai', {})
    ai_client = AIClient(ai_config)
    
    if not ai_client.providers:
        print("No AI providers configured")
        return False
    
    print(f"\nAvailable providers: {[p['name'] for p in ai_client.providers]}")
    
    # Create scorer and score the item
    scorer = AIScorer(ai_client, ai_config)
    
    print("\nScoring item...")
    try:
        scored_items = await scorer.score_items([item])
        
        if not scored_items:
            print("No scored items returned")
            return False
        
        scored_item = scored_items[0]
        
        print(f"\nScoring completed successfully!")
        print(f"   AI Score: {scored_item.ai_score}/10")
        print(f"   Reason: {scored_item.ai_reason}")
        if scored_item.ai_tags:
            print(f"   Tags: {', '.join(scored_item.ai_tags)}")
        if scored_item.composite_score:
            print(f"   Composite Score: {scored_item.composite_score:.2f}/10")
        
        return True
    
    except Exception as e:
        print(f"\nError during scoring: {type(e).__name__}")
        print(f"   Message: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_real_scoring())
    sys.exit(0 if success else 1)
