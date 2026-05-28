"""Enhanced orchestrator with AI enrichment, deduplication, and notifications.

This orchestrator integrates advanced features from Horizon:
1. Cross-source URL merging
2. Semantic topic deduplication using AI
3. Web search-based content enrichment
4. Token usage tracking
5. Multi-platform webhook notifications
6. Rich console output with progress indicators
"""

import asyncio
import time
from datetime import datetime, timedelta, timezone
from typing import List, Dict, Any, Optional
from collections import defaultdict

try:
    from rich.console import Console
    from rich.progress import Progress, SpinnerColumn, TextColumn, BarColumn
    RICH_AVAILABLE = True
except ImportError:
    RICH_AVAILABLE = False

from .config_loader import load_config
from .models import ContentItem, FetchResult, ProcessingStats
from .utils.logger import logger
from .utils.http_client import HTTPClient
from .cache import get_cache  # Import cache system
from .fetchers.rss_fetcher import RSSFetcher
from .fetchers.hackernews import HackerNewsFetcher
from .fetchers.reddit import RedditFetcher
from .fetchers.github import GitHubFetcher
from .ai.client import AIClient
from .processors.ai_summarizer import AISummarizer
from .processors.ai_scorer import AIScorer
from .processors.content_enricher import ContentEnricher
from .processors.deduplication import TopicDeduplicator, CrossSourceMerger
from .processors.token_tracker import get_usage_snapshot, reset_usage
from .output.markdown import MarkdownGenerator
from .output.html import HTMLGenerator
from .output.rss_feed import RSSGenerator
from .services.webhook import WebhookNotifier


class EnhancedOrchestrator:
    """
    Enhanced orchestrator with AI-powered enrichment and smart deduplication.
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
            logger.info("⚠️ Cache disabled")
        
        # Initialize HTTP client with UA rotation (DailyHotApi-inspired)
        self.http_client = HTTPClient(rotate_user_agent=True)
        
        # Initialize console for rich output
        if RICH_AVAILABLE:
            self.console = Console()
        else:
            self.console = None
        
        # Initialize AI components
        ai_config = config.get('ai', {})
        logger.info(f"AI config found: enabled={ai_config.get('enabled')}, providers={ai_config.get('providers')}")
        if ai_config.get('enabled', False):
            logger.info("Creating AIClient...")
            self.ai_client = AIClient(ai_config)
            logger.info("AIClient created, now creating AIScorer...")
            self.scorer = AIScorer(self.ai_client, ai_config)
            logger.info("AIScorer created")
            
            # Get language preference from output config (default: bilingual for backward compatibility)
            output_config = config.get('output', {})
            language = output_config.get('language', 'bilingual')
            
            self.summarizer = AISummarizer(
                self.ai_client,
                throttle_sec=ai_config.get('throttle_sec', 0.0),
                language=language,
            )
            self.enricher = ContentEnricher(
                self.ai_client,
                enable_web_search=config.get('enrichment', {}).get('enable_web_search', True),
            )
            self.deduplicator = TopicDeduplicator(self.ai_client)
        else:
            logger.info("AI disabled, skipping AIClient initialization")
            self.ai_client = None
            self.scorer = None
            self.summarizer = None
            self.enricher = None
            self.deduplicator = None
        
        # Initialize webhook notifier
        webhook_config = config.get('webhook', {})
        self.webhook_notifier = WebhookNotifier(webhook_config) if webhook_config.get('enabled', False) else None
    
    async def run(self, force_hours: Optional[int] = None) -> List[ContentItem]:
        """
        Execute the full news aggregation pipeline with AI enrichment.
        
        Args:
            force_hours: Optional override for time window in hours
            
        Returns:
            List of final processed content items
        """
        start_time = time.time()
        
        if self.console:
            self.console.print("[bold cyan]🚀 NewsRader - AI-Powered News Aggregation[/bold cyan]\n")
        else:
            logger.info("=" * 60)
            logger.info("NewsRader - AI-Powered News Aggregation")
            logger.info("=" * 60)
        
        # Reset token usage tracker
        reset_usage()
        
        try:
            # Step 1: Determine time window
            hours = force_hours or self.config.get('filtering', {}).get('time_window_hours', 24)
            since = datetime.now(timezone.utc) - timedelta(hours=hours)
            
            if self.console:
                self.console.print(f"📅 Fetching content since: {since.strftime('%Y-%m-%d %H:%M:%S')}\n")
            else:
                logger.info(f"Fetching items since: {since.strftime('%Y-%m-%d %H:%M:%S UTC')}")
            
            # Step 2: Fetch from all sources
            all_items = await self._fetch_all_sources(since)
            self.stats.total_fetched = len(all_items)
            
            if self.console:
                self.console.print(f"📥 Fetched {len(all_items)} items from all sources\n")
            else:
                logger.info(f"✓ Fetched {len(all_items)} total items")
            
            if not all_items:
                if self.console:
                    self.console.print("[yellow]No new content found. Exiting.[/yellow]")
                else:
                    logger.warning("No items fetched. Check your configuration.")
                return
            
            # Step 3: Merge cross-source duplicates (same URL from different sources)
            merged_items = CrossSourceMerger.merge(all_items)
            if len(merged_items) < len(all_items):
                if self.console:
                    self.console.print(
                        f"🔗 Merged {len(all_items) - len(merged_items)} cross-source duplicates "
                        f"→ {len(merged_items)} unique items\n"
                    )
                else:
                    logger.info(f"Merged {len(all_items) - len(merged_items)} cross-source duplicates")
            
            # Step 4: AI Scoring (if enabled)
            if self.ai_client and self.scorer:
                if self.console:
                    self.console.print("🤖 Scoring content with AI...")
                
                logger.info(f"Starting scoring of {len(merged_items)} items")
                scored_items = await self.scorer.score_items(merged_items)
                logger.info("Scoring completed")
                
                if self.console:
                    self.console.print(f"✓ Scored {len(scored_items)} items with AI\n")
            else:
                scored_items = merged_items
            
            # Step 5: AI Enrichment (summaries and background)
            if self.ai_client and self.summarizer:
                if self.console:
                    self.console.print("📝 Enriching content with AI summaries...")
                
                analyzed_items = await self.summarizer.enrich_items(
                    scored_items,
                    max_items=self.config.get('filtering', {}).get('max_items_for_ai', None)
                )
                
                if self.console:
                    self.console.print(f"✓ Enriched {len(analyzed_items)} items with AI\n")
            else:
                analyzed_items = scored_items
            
            # Step 6: Filter by score threshold
            threshold = self.config.get('filtering', {}).get('ai_score_threshold', 7.0)
            important_items = [
                item for item in analyzed_items
                if item.ai_score and item.ai_score >= threshold
            ]
            important_items.sort(key=lambda x: x.ai_score or 0, reverse=True)
            
            if self.console:
                self.console.print(f"⭐ {len(important_items)} items scored ≥ {threshold}\n")
            else:
                logger.info(f"Filtered to {len(important_items)} important items (score ≥ {threshold})")
            
            # Step 7: Semantic deduplication (remove topic duplicates)
            if self.deduplicator and len(important_items) > 1:
                if self.console:
                    self.console.print("🧹 Running semantic deduplication...")
                
                deduped_items = await self.deduplicator.deduplicate(important_items)
                
                if len(deduped_items) < len(important_items):
                    if self.console:
                        self.console.print(
                            f"✓ Removed {len(important_items) - len(deduped_items)} topic duplicates "
                            f"→ {len(deduped_items)} unique items\n"
                        )
                    else:
                        logger.info(f"Removed {len(important_items) - len(deduped_items)} topic duplicates")
                
                important_items = deduped_items
            
            # Step 8: Enrich with background knowledge (web search + AI)
            if self.enricher and important_items:
                if self.console:
                    self.console.print("📚 Enriching with background knowledge...")
                
                await self.enricher.enrich_batch(important_items)
                
                if self.console:
                    self.console.print(f"✓ Enriched {len(important_items)} items\n")
                else:
                    logger.info(f"Enriched {len(important_items)} items with background context")
            
            # Step 9: Limit to final count
            final_count = self.config.get('filtering', {}).get('final_item_count', 15)
            final_items = important_items[:final_count]
            self.stats.final_count = len(final_items)
            self.final_items = final_items  # Store for later use
            
            if self.console:
                self.console.print(f"📋 Final selection: {len(final_items)} items\n")
            else:
                logger.info(f"Final selection: {len(final_items)} items")
            
            # Step 10: Generate outputs
            await self._generate_outputs(final_items, since)
            
            # Step 11: Send webhook notifications
            if self.webhook_notifier and final_items:
                if self.console:
                    self.console.print("📤 Sending webhook notifications...")
                
                # Generate summary for webhook
                markdown_gen = MarkdownGenerator()
                summary = markdown_gen.generate_report(final_items, date=since, language="en", include_stats=False)
                
                success = await self.webhook_notifier.send_daily_summary(
                    summary=summary,
                    important_items=final_items,
                    all_items_count=self.stats.total_fetched,
                    date=datetime.now().strftime('%Y-%m-%d'),
                    lang="en",
                )
                
                if success and self.console:
                    self.console.print("✓ Webhook sent successfully\n")
            
            # Calculate stats
            self.stats.processing_time_seconds = time.time() - start_time
            
            # Print token usage summary
            usage = get_usage_snapshot()
            if usage.total_tokens > 0:
                if self.console:
                    self.console.print(
                        f"🧮 Token usage this run: "
                        f"{usage.total_tokens} tokens "
                        f"(input: {usage.total_input_tokens}, output: {usage.total_output_tokens})"
                    )
                    for provider, u in sorted(usage.per_provider.items()):
                        if u.total <= 0:
                            continue
                        self.console.print(
                            f"   • {provider}: {u.total} tokens "
                            f"(in: {u.input_tokens}, out: {u.output_tokens})"
                        )
                    self.console.print("")
                else:
                    logger.info(f"Token usage: {usage.total_tokens} tokens")
            
            # Print summary
            if self.console:
                self.console.print(f"\n⏱️  Processing time: {self.stats.processing_time_seconds:.2f}s")
                self.console.print("[bold green]✅ NewsRader completed successfully![/bold green]")
            else:
                logger.info("\n" + self.stats.summary())
                logger.info("=" * 60)
                logger.info("✅ NewsRader run completed successfully!")
                logger.info("=" * 60)
            
            return final_items
            
        except Exception as e:
            if self.console:
                self.console.print(f"[bold red]❌ Error: {e}[/bold red]")
            else:
                logger.error(f"Pipeline failed: {e}", exc_info=True)
            
            # Send failure notification
            if self.webhook_notifier:
                await self.webhook_notifier.send_failure(
                    date=datetime.now().strftime('%Y-%m-%d'),
                    error_message=str(e),
                )
            
            raise
        finally:
            await self.http_client.close()
            return getattr(self, 'final_items', [])
    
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

        # Check if using new 'sources' format (Horizon-style) or legacy format
        sources_config = self.config.get('sources', {})

        if sources_config:
            # New Horizon-style configuration
            rss_feeds = sources_config.get('rss', [])
            if isinstance(rss_feeds, list) and rss_feeds:
                # Convert Horizon-style RSS feeds to fetcher format
                rss_feed_configs = []
                for feed in rss_feeds:
                    if isinstance(feed, dict) and feed.get('enabled', True):
                        rss_feed_configs.append({
                            'name': feed.get('name', 'Unknown'),
                            'url': feed.get('url', ''),
                            'category': feed.get('category', ''),
                            'fetch_limit': feed.get('fetch_limit', 10),
                        })
                if rss_feed_configs:
                    rss_config = {'enabled': True, 'feeds': rss_feed_configs}
                    fetchers.append(("RSS", RSSFetcher(rss_config, self.http_client, cache=self.cache)))
                    logger.info(f"Loaded {len(rss_feed_configs)} RSS feeds from sources config")

            # Reddit
            reddit_config_new = sources_config.get('reddit', {})
            if reddit_config_new.get('enabled', False):
                subreddits = []
                for sub in reddit_config_new.get('subreddits', []):
                    if isinstance(sub, dict) and sub.get('enabled', True):
                        subreddits.append({
                            'subreddit': sub.get('subreddit'),
                            'sort': sub.get('sort', 'hot'),
                            'fetch_limit': sub.get('fetch_limit', 15),
                            'min_score': sub.get('min_score', 60),
                            'enabled': True
                        })
                if subreddits:
                    reddit_cfg = {'enabled': True, 'subreddits': subreddits}
                    fetchers.append(("Reddit", RedditFetcher(reddit_cfg, self.http_client, cache=self.cache)))
                    logger.info(f"Loaded {len(subreddits)} subreddits from sources config")

            # GitHub
            github_config_new = sources_config.get('github', {})
            if github_config_new.get('enabled', False):
                github_sources = github_config_new.get('sources', [])
                if github_sources:
                    github_cfg = {'enabled': True, 'sources': github_sources}
                    fetchers.append(("GitHub", GitHubFetcher(github_cfg)))
                    logger.info(f"Loaded {len(github_sources)} GitHub sources from sources config")

            # Hacker News
            hn_config_new = sources_config.get('hackernews', {})
            if hn_config_new.get('enabled', False):
                fetchers.append(("HackerNews", HackerNewsFetcher(hn_config_new, self.http_client, cache=self.cache)))

        else:
            # Legacy configuration format
            rss_config = self.config.get('rss', {})
            if rss_config.get('enabled', False):
                fetchers.append(("RSS", RSSFetcher(rss_config, self.http_client, cache=self.cache)))

            hn_config = self.config.get('hackernews', {})
            if hn_config.get('enabled', False):
                fetchers.append(("HackerNews", HackerNewsFetcher(hn_config, self.http_client, cache=self.cache)))

            reddit_config = self.config.get('reddit', {})
            if reddit_config.get('enabled', False):
                fetchers.append(("Reddit", RedditFetcher(reddit_config, self.http_client, cache=self.cache)))

            github_config = self.config.get('github', {})
            if github_config.get('enabled', False):
                fetchers.append(("GitHub", GitHubFetcher(github_config)))
        
        if not fetchers:
            if self.console:
                self.console.print("[yellow]No sources enabled in configuration[/yellow]")
            else:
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
                if self.console:
                    self.console.print(f"[red]Fetch error: {result}[/red]")
                else:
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
            if self.console:
                self.console.print(f"🔍 Fetching from {name}...")
            else:
                logger.info(f"Fetching from {name}...")
            
            result = await fetcher.fetch(since, limit)
            
            if result.success:
                if self.console:
                    self.console.print(f"   Found {result.item_count} items from {name}")
                else:
                    logger.info(f"  ✓ {name}: {result.item_count} items")
                return result.items
            else:
                if self.console:
                    self.console.print(f"   [yellow]✗ {name}: {result.error}[/yellow]")
                else:
                    logger.warning(f"  ✗ {name}: {result.error}")
                return []
                
        except Exception as e:
            if self.console:
                self.console.print(f"   [red]✗ {name} failed: {e}[/red]")
            else:
                logger.error(f"  ✗ {name} failed: {e}")
            return []
    
    async def _generate_outputs(self, items: List[ContentItem], since: datetime):
        """
        Generate output files in multiple formats.
        
        Args:
            items: Final selected items
            since: Time window start
        """
        output_config = self.config.get('output', {})
        output_dir = output_config.get('output_dir', './data/output')
        
        from pathlib import Path
        Path(output_dir).mkdir(parents=True, exist_ok=True)
        
        date_str = datetime.now().strftime('%Y-%m-%d')
        
        # Get language preference from output config
        output_config = self.config.get('output', {})
        language = output_config.get('language', 'bilingual')
        
        # Generate Markdown report
        if output_config.get('markdown', {}).get('enabled', True):
            if self.console:
                self.console.print("📝 Generating Markdown report...")
            
            md_generator = MarkdownGenerator()
            md_content = md_generator.generate_report(items, date=since, language=language)
            
            md_path = Path(output_dir) / f"briefing-{date_str}.md"
            with open(md_path, 'w', encoding='utf-8') as f:
                f.write(md_content)
            
            if self.console:
                self.console.print(f"✓ Markdown saved to: {md_path}")
            else:
                logger.info(f"✓ Markdown report saved to: {md_path}")
        
        # Generate HTML report
        if output_config.get('html', {}).get('enabled', True):
            if self.console:
                self.console.print("🎨 Generating HTML report...")
            
            html_generator = HTMLGenerator()
            html_content = html_generator.generate_report(items, date=since, language=language)
            
            html_path = Path(output_dir) / f"briefing-{date_str}.html"
            with open(html_path, 'w', encoding='utf-8') as f:
                f.write(html_content)
            
            if self.console:
                self.console.print(f"✓ HTML saved to: {html_path}")
            else:
                logger.info(f"✓ HTML report saved to: {html_path}")
        
        # Generate RSS feed
        if output_config.get('rss', {}).get('enabled', True):
            if self.console:
                self.console.print("📡 Generating RSS feed...")
            
            rss_generator = RSSGenerator()
            rss_content = rss_generator.generate_feed(items, date=since, language=language)
            
            rss_path = Path(output_dir) / "feed.xml"
            with open(rss_path, 'w', encoding='utf-8') as f:
                f.write(rss_content)
            
            if self.console:
                self.console.print(f"✓ RSS feed saved to: {rss_path}")
            else:
                logger.info(f"✓ RSS feed saved to: {rss_path}")


async def run_pipeline(force_hours: Optional[int] = None):
    """
    Convenience function to run the enhanced pipeline.
    
    Args:
        force_hours: Optional override for time window in hours
    """
    # Load configuration
    config = load_config()
    
    # Create and run orchestrator
    orchestrator = EnhancedOrchestrator(config)
    await orchestrator.run(force_hours=force_hours)
