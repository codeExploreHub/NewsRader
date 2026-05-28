"""
Comprehensive tests for all NewsRader fetchers.

Tests the following platforms:
1. Hacker News - Top stories fetching
2. RSS Feeds - Multiple feed parsing
3. Reddit - Subreddit posts
4. Telegram - Public channel messages
5. Twitter/X - User timelines via Nitter
6. GitHub - Repository releases

Usage:
    pytest tests/test_fetchers.py -v
    pytest tests/test_fetchers.py::TestHackerNewsFetcher -v
"""

import asyncio
import pytest
from datetime import datetime, timedelta, timezone
from typing import Dict, Any
import sys
from pathlib import Path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))
from src.utils.http_client import HTTPClient
from src.fetchers.hackernews import HackerNewsFetcher
from src.fetchers.rss_fetcher import RSSFetcher
from src.fetchers.reddit import RedditFetcher
from src.fetchers.telegram import TelegramFetcher
from src.fetchers.twitter import TwitterFetcher
from src.fetchers.github import GitHubFetcher


# Test configuration
TEST_HOURS = 24
TEST_LIMIT = 5


class BaseFetcherTest:
    """Base class for all fetcher tests."""
    
    @pytest.fixture
    def http_client(self):
        """Create HTTP client for tests."""
        return HTTPClient(timeout=30.0, rotate_user_agent=True)
    
    @pytest.fixture
    def since(self):
        """Get time window for tests."""
        return datetime.now(timezone.utc) - timedelta(hours=TEST_HOURS)
    
    @pytest.fixture(autouse=True)
    def setup_test(self, http_client, since):
        """Setup test fixtures."""
        self.http_client = http_client
        self.since = since
    
    async def _test_fetcher(self, fetcher, source_name: str, expected_min_items: int = 0):
        """
        Generic test for any fetcher.
        
        Args:
            fetcher: Fetcher instance
            source_name: Name of the source for logging
            expected_min_items: Minimum expected items (0 = just check no errors)
        """
        try:
            result = await fetcher.fetch(since=self.since, limit=TEST_LIMIT)
            
            # Check result structure
            assert result is not None, f"{source_name}: Result should not be None"
            assert hasattr(result, 'items'), f"{source_name}: Result should have 'items' attribute"
            assert hasattr(result, 'success'), f"{source_name}: Result should have 'success' attribute"
            assert hasattr(result, 'source_name'), f"{source_name}: Result should have 'source_name' attribute"
            
            # Log results
            print(f"\n✅ {source_name} Test Results:")
            print(f"   Success: {result.success}")
            print(f"   Items fetched: {len(result.items)}")
            print(f"   Error: {result.error if result.error else 'None'}")
            
            if result.items:
                print(f"\n   Sample items:")
                for i, item in enumerate(result.items[:3], 1):
                    print(f"   {i}. {item.title[:80]}...")
                    print(f"      URL: {item.url}")
                    print(f"      Score: {item.score}, Platform Score: {item.platform_score}")
            
            # Assertions
            if expected_min_items > 0:
                assert len(result.items) >= expected_min_items, \
                    f"{source_name}: Expected at least {expected_min_items} items, got {len(result.items)}"
            
            # Verify item structure if items exist
            if result.items:
                item = result.items[0]
                assert hasattr(item, 'id'), "Item should have 'id'"
                assert hasattr(item, 'title'), "Item should have 'title'"
                assert hasattr(item, 'url'), "Item should have 'url'"
                assert hasattr(item, 'published_at'), "Item should have 'published_at'"
                
        except Exception as e:
            print(f"\n❌ {source_name} Test Failed: {e}")
            raise


class TestHackerNewsFetcher(BaseFetcherTest):
    """Tests for Hacker News fetcher."""
    
    @pytest.mark.asyncio
    async def test_fetch_top_stories(self):
        """Test fetching top stories from Hacker News."""
        config = {
            'enabled': True,
            'fetch_top_stories': 10,
            'min_score': 0,
            'fetch_comments': False,
            'max_comments': 3
        }
        
        fetcher = HackerNewsFetcher(config, self.http_client, cache=None)
        await self._test_fetcher(fetcher, "Hacker News", expected_min_items=1)
    
    @pytest.mark.asyncio
    async def test_fetch_with_high_min_score(self):
        """Test fetching with minimum score filter."""
        config = {
            'enabled': True,
            'fetch_top_stories': 20,
            'min_score': 100,  # Only high-score stories
            'fetch_comments': False
        }
        
        fetcher = HackerNewsFetcher(config, self.http_client, cache=None)
        result = await fetcher.fetch(since=self.since, limit=TEST_LIMIT)
        
        print(f"\n🔍 Hacker News High Score Test:")
        print(f"   Items with score >= 100: {len(result.items)}")
        
        # All items should have score >= 100
        for item in result.items:
            assert item.score >= 100, f"Item score {item.score} < 100"


class TestRSSFetcher(BaseFetcherTest):
    """Tests for RSS fetcher."""
    
    @pytest.mark.asyncio
    async def test_fetch_multiple_feeds(self):
        """Test fetching from multiple RSS feeds."""
        config = {
            'enabled': True,
            'feeds': [
                {
                    'name': 'Hacker News',
                    'url': 'https://news.ycombinator.com/rss',
                    'enabled': True
                },
                {
                    'name': 'TechCrunch',
                    'url': 'https://techcrunch.com/feed/',
                    'enabled': True
                }
            ],
            'max_per_feed': TEST_LIMIT
        }
        
        fetcher = RSSFetcher(config, self.http_client, cache=None)
        await self._test_fetcher(fetcher, "RSS Feeds", expected_min_items=1)
    
    @pytest.mark.asyncio
    async def test_fetch_single_feed(self):
        """Test fetching from a single RSS feed."""
        config = {
            'enabled': True,
            'feeds': [
                {
                    'name': 'BBC News',
                    'url': 'http://feeds.bbci.co.uk/news/rss.xml',
                    'enabled': True
                }
            ],
            'max_per_feed': TEST_LIMIT
        }
        
        fetcher = RSSFetcher(config, self.http_client, cache=None)
        result = await fetcher.fetch(since=self.since, limit=TEST_LIMIT)
        
        print(f"\n📰 RSS Single Feed Test:")
        print(f"   Feed: BBC News")
        print(f"   Items: {len(result.items)}")


class TestRedditFetcher(BaseFetcherTest):
    """Tests for Reddit fetcher."""
    
    @pytest.mark.asyncio
    async def test_fetch_popular_subreddits(self):
        """Test fetching from popular subreddits."""
        config = {
            'enabled': True,
            'subreddits': [
                {'name': 'technology', 'sort': 'hot', 'enabled': True},
                {'name': 'programming', 'sort': 'hot', 'enabled': True}
            ],
            'limit_per_subreddit': TEST_LIMIT,
            'min_score': 10,
            'fetch_comments': False
        }
        
        fetcher = RedditFetcher(config, self.http_client, cache=None)
        await self._test_fetcher(fetcher, "Reddit", expected_min_items=1)
    
    @pytest.mark.asyncio
    async def test_fetch_with_sort_method(self):
        """Test different sort methods."""
        for sort_method in ['hot', 'new', 'top']:
            config = {
                'enabled': True,
                'subreddits': [
                    {'name': 'python', 'sort': sort_method, 'enabled': True}
                ],
                'limit_per_subreddit': 3,
                'min_score': 0
            }
            
            fetcher = RedditFetcher(config, self.http_client, cache=None)
            result = await fetcher.fetch(since=self.since, limit=3)
            
            print(f"\n🔴 Reddit Sort Method '{sort_method}': {len(result.items)} items")


class TestTelegramFetcher(BaseFetcherTest):
    """Tests for Telegram fetcher."""
    
    @pytest.mark.asyncio
    async def test_fetch_public_channels(self):
        """Test fetching from public Telegram channels."""
        config = {
            'enabled': True,
            'channels': [
                'telegram',  # Official Telegram channel
                'durov'      # Pavel Durov's channel
            ],
            'limit_per_channel': TEST_LIMIT,
            'use_api': False  # Use web scraping (no auth required)
        }
        
        fetcher = TelegramFetcher(config)
        fetcher.client = self.http_client
        
        try:
            await self._test_fetcher(fetcher, "Telegram", expected_min_items=0)
        except Exception as e:
            print(f"\n⚠️  Telegram test skipped (may require API credentials): {e}")
            pytest.skip("Telegram requires API credentials or may be rate-limited")


class TestTwitterFetcher(BaseFetcherTest):
    """Tests for Twitter/X fetcher."""
    
    @pytest.mark.asyncio
    async def test_fetch_via_nitter(self):
        """Test fetching tweets via Nitter (no auth required)."""
        config = {
            'enabled': True,
            'users': ['elonmusk', 'NASA'],
            'limit_per_user': TEST_LIMIT,
            'use_apify': False,  # Disable Apify for this test
            'nitter_instances': [
                'https://nitter.net',
                'https://nitter.privacydev.net'
            ]
        }
        
        fetcher = TwitterFetcher(config, http_client=self.http_client, cache=None)
        
        try:
            await self._test_fetcher(fetcher, "Twitter/X (Nitter)", expected_min_items=0)
        except Exception as e:
            print(f"\n⚠️  Twitter test skipped (Nitter instances may be down): {e}")
            pytest.skip("Twitter/Nitter may be unavailable")


class TestGitHubFetcher(BaseFetcherTest):
    """Tests for GitHub fetcher."""
    
    @pytest.mark.asyncio
    async def test_fetch_releases(self):
        """Test fetching repository releases."""
        config = {
            'enabled': True,
            'token': None,  # Optional, increases rate limit
            'repos': [
                'microsoft/vscode',
                'facebook/react',
                'python/cpython'
            ],
            'limit_per_repo': TEST_LIMIT
        }
        
        fetcher = GitHubFetcher(config)
        fetcher.client = self.http_client
        
        await self._test_fetcher(fetcher, "GitHub Releases", expected_min_items=0)
    
    @pytest.mark.asyncio
    async def test_fetch_trending(self):
        """Test fetching trending repositories."""
        config = {
            'enabled': True,
            'token': None,
            'trending_languages': ['python', 'javascript'],
            'trending_since': 'daily',
            'limit_trending': TEST_LIMIT
        }
        
        fetcher = GitHubFetcher(config)
        fetcher.client = self.http_client
        
        try:
            result = await fetcher.fetch(since=self.since, limit=TEST_LIMIT)
            print(f"\n🐙 GitHub Trending Test:")
            print(f"   Success: {result.success}")
            print(f"   Items: {len(result.items)}")
        except Exception as e:
            print(f"\n⚠️  GitHub trending test issue: {e}")


# Integration test: Run all fetchers
class TestAllFetchersIntegration:
    """Integration test running all fetchers together."""
    
    @pytest.mark.asyncio
    async def test_all_platforms(self):
        """Test all 6 platforms in sequence."""
        http_client = HTTPClient(timeout=30.0, rotate_user_agent=True)
        since = datetime.now(timezone.utc) - timedelta(hours=TEST_HOURS)
        
        results = {}
        
        # 1. Hacker News
        try:
            hn_fetcher = HackerNewsFetcher({
                'enabled': True,
                'fetch_top_stories': 5,
                'min_score': 0
            }, http_client, cache=None)
            hn_result = await hn_fetcher.fetch(since=since, limit=3)
            results['Hacker News'] = len(hn_result.items)
        except Exception as e:
            results['Hacker News'] = f"Error: {e}"
        
        # 2. RSS
        try:
            rss_fetcher = RSSFetcher({
                'enabled': True,
                'feeds': [{'name': 'HN', 'url': 'https://news.ycombinator.com/rss', 'enabled': True}],
                'max_per_feed': 3
            }, http_client, cache=None)
            rss_result = await rss_fetcher.fetch(since=since, limit=3)
            results['RSS'] = len(rss_result.items)
        except Exception as e:
            results['RSS'] = f"Error: {e}"
        
        # 3. Reddit
        try:
            reddit_fetcher = RedditFetcher({
                'enabled': True,
                'subreddits': [{'name': 'technology', 'sort': 'hot', 'enabled': True}],
                'limit_per_subreddit': 3,
                'min_score': 0
            }, http_client, cache=None)
            reddit_result = await reddit_fetcher.fetch(since=since, limit=3)
            results['Reddit'] = len(reddit_result.items)
        except Exception as e:
            results['Reddit'] = f"Error: {e}"
        
        # 4. Telegram (optional)
        try:
            telegram_fetcher = TelegramFetcher({
                'enabled': True,
                'channels': ['telegram'],
                'limit_per_channel': 3
            })
            telegram_fetcher.client = http_client
            telegram_result = await telegram_fetcher.fetch(since=since, limit=3)
            results['Telegram'] = len(telegram_result.items)
        except Exception as e:
            results['Telegram'] = f"Skipped: {e}"
        
        # 5. Twitter (optional)
        try:
            twitter_fetcher = TwitterFetcher({
                'enabled': True,
                'users': ['NASA'],
                'limit_per_user': 3,
                'use_nitter': True
            })
            twitter_fetcher.client = http_client
            twitter_result = await twitter_fetcher.fetch(since=since, limit=3)
            results['Twitter/X'] = len(twitter_result.items)
        except Exception as e:
            results['Twitter/X'] = f"Skipped: {e}"
        
        # 6. GitHub
        try:
            github_fetcher = GitHubFetcher({
                'enabled': True,
                'repos': ['microsoft/vscode'],
                'limit_per_repo': 3
            })
            github_fetcher.client = http_client
            github_result = await github_fetcher.fetch(since=since, limit=3)
            results['GitHub'] = len(github_result.items)
        except Exception as e:
            results['GitHub'] = f"Error: {e}"
        
        # Print summary
        print("\n" + "="*70)
        print("📊 INTEGRATION TEST SUMMARY")
        print("="*70)
        for platform, count in results.items():
            status = "✅" if isinstance(count, int) and count > 0 else "⚠️" if isinstance(count, int) else "❌"
            print(f"{status} {platform:15} : {count}")
        print("="*70)
        
        # At least core platforms should work
        assert isinstance(results['Hacker News'], int), "Hacker News should work"
        assert isinstance(results['RSS'], int), "RSS should work"
        assert isinstance(results['Reddit'], int), "Reddit should work"
        
        await http_client.close()


if __name__ == "__main__":
    pytest.main([__file__, "-v", "--tb=short"])
