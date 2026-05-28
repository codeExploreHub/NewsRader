"""
Test AI Summarizer with real RSS data.

This test pulls items from RSS feeds configured in config.json
and tests the actual AI summarization functionality with real providers.

Usage:
    python tests/test_ai_summarizer.py
"""

import asyncio
import sys
import os
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.processors.ai_summarizer import AISummarizer
from src.ai.client import AIClient
from src.fetchers.rss_fetcher import RSSFetcher
from src.config_loader import ConfigLoader
from src.models import ContentItem
from src.utils.http_client import HTTPClient


async def test_real_summarization():
    """Test AI summarization with real RSS data."""
    print("=" * 60)
    print("AI Summarizer Real Data Test")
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
        result = await fetcher.fetch(since=None, limit=3)
    
    # Extract items from FetchResult
    items = result.items if hasattr(result, 'items') else result
    if not items:
        print("No items fetched from RSS feed")
        return False
    
    print(f"\nFetched {len(items)} items:")
    for i, item in enumerate(items):
        print(f"  {i+1}. {item.title[:60]}...")
    
    # Create AI client with providers from config
    ai_config = config.get('ai', {})
    ai_client = AIClient(ai_config)
    
    if not ai_client.providers:
        print("No AI providers configured")
        return False
    
    print(f"\nAvailable providers: {[p['name'] for p in ai_client.providers]}")
    
    # Create summarizer and enrich items
    summarizer = AISummarizer(ai_client, throttle_sec=0.1)
    
    print("\nEnriching items...")
    try:
        enriched_items = await summarizer.enrich_items(items, max_items=3)
        
        if not enriched_items:
            print("No enriched items returned")
            return False
        
        print(f"\nSuccessfully enriched {len(enriched_items)} items!")
        
        # Display results - using safe printing to avoid encoding issues
        for i, item in enumerate(enriched_items):
            print(f"\n{'=' * 60}")
            safe_title = item.title.encode('gbk', errors='replace').decode('gbk')
            print(f"Item {i+1}: {safe_title}")
            print(f"{'=' * 60}")
            safe_url = str(item.url)[:80]
            safe_url = safe_url.encode('gbk', errors='replace').decode('gbk')
            print(f"URL: {safe_url}...")
            
            if item.ai_summary:
                print(f"\nAI Summary:")
                safe_summary = item.ai_summary.encode('gbk', errors='replace').decode('gbk')
                print(safe_summary)
            
            if "enrichment" in item.metadata:
                enrichment = item.metadata["enrichment"]
                print(f"\nEnrichment data:")
                for key, value in enrichment.items():
                    if value:
                        safe_value = str(value)[:100]
                        safe_value = safe_value.encode('gbk', errors='replace').decode('gbk')
                        print(f"  {key}: {safe_value}...")
        
        return True
    
    except Exception as e:
        print(f"\nError during summarization: {type(e).__name__}")
        print(f"  Message: {str(e)}")
        import traceback
        traceback.print_exc()
        return False


if __name__ == "__main__":
    success = asyncio.run(test_real_summarization())
    sys.exit(0 if success else 1)
