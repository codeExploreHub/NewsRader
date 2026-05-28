"""Twitter/X fetcher for user timelines.

Fetches tweets from specific users using various methods:
1. Apify (altimis/scweet actor) - Recommended, reliable
2. Nitter (public instance, no auth required) - Fallback
3. Twitter API v2 (requires bearer token) - Alternative

Apify Integration:
- Uses altimis/scweet actor for reliable Twitter scraping
- Requires APIFY_TOKEN environment variable
- Free tier: ~500 runs/month
- Get token at: https://console.apify.com/account/integrations
"""

from __future__ import annotations

import asyncio
import os
from datetime import datetime, timezone
from html import unescape
from typing import List, Dict, Any, Optional, Tuple

from ..models import ContentItem, SourceType, FetchResult
from .base import BaseFetcher
from ..utils.logger import logger


class TwitterFetcher(BaseFetcher):
    """Fetch tweets from Twitter/X user timelines using Apify or Nitter."""

    # Apify API constants (Horizon-inspired)
    APIFY_BASE = "https://api.apify.com/v2"
    APIFY_POLL_INTERVAL = 3.0
    APIFY_MAX_WAIT = 180
    APIFY_ACTOR_ID = "altimis/scweet"  # Recommended Twitter scraper

    def __init__(self, config: Dict[str, Any], http_client=None, cache=None):
        """Initialize Twitter fetcher.

        Args:
            config: Configuration with keys:
                - users: List of Twitter usernames (without @)
                - use_apify: Enable Apify scraping (default: True)
                - apify_token_env: Environment variable name for token (default: APIFY_TOKEN)
                - bearer_token: Twitter API v2 bearer token (optional)
                - nitter_instances: List of Nitter instance URLs (optional)
                - limit_per_user: Max tweets per user (default: 10)
                - include_replies: Whether to include replies (default: False)
                - fetch_limit: Maximum items to fetch via Apify (default: 100)
            http_client: HTTP client instance (from base fetcher)
            cache: Cache instance (from base fetcher)
        """
        super().__init__(config, http_client, cache)
        
        self.users = [u.strip().lstrip("@") for u in config.get("users", []) if u.strip()]
        self.bearer_token = config.get("bearer_token")
        
        # Apify configuration
        self.use_apify = config.get("use_apify", True)
        self.apify_token_env = config.get("apify_token_env", "APIFY_TOKEN")
        self.fetch_limit = config.get("fetch_limit", 100)
        
        # Nitter configuration (fallback)
        self.nitter_instances = config.get("nitter_instances", [
            "https://nitter.net",
            "https://nitter.privacydev.net",
        ])
        self.limit_per_user = config.get("limit_per_user", 10)
        self.include_replies = config.get("include_replies", False)

    async def fetch(self, since: datetime, limit: int = 20) -> FetchResult:
        """Fetch tweets from user timelines.

        Priority order:
        1. Apify (if enabled and token available)
        2. Twitter API v2 (if bearer token provided)
        3. Nitter (fallback)

        Args:
            since: Fetch tweets after this time
            limit: Maximum total tweets to fetch

        Returns:
            FetchResult with items and metadata
        """
        if not self.enabled:
            return FetchResult(source_name="Twitter", items=[], success=False, error="Twitter fetcher disabled")
        
        if not self.users:
            logger.warning("No Twitter users configured, skipping.")
            return FetchResult(source_name="Twitter", items=[], success=True)

        items: List[ContentItem] = []
        errors: List[str] = []

        # Try Apify first (recommended)
        if self.use_apify:
            try:
                items = await self._fetch_apify(since, limit)
                if items:
                    logger.info(f"✅ Fetched {len(items)} tweets via Apify")
                    return FetchResult(
                        source_name="Twitter",
                        items=items,
                        success=True
                    )
            except Exception as e:
                errors.append(f"Apify failed: {e}")
                logger.warning(f"Apify fetch failed, trying fallback: {e}")

        # Fallback to Twitter API v2 if token provided
        if self.bearer_token:
            try:
                items = await self._fetch_api_v2(since, limit)
                if items:
                    logger.info(f"✅ Fetched {len(items)} tweets via Twitter API v2")
                    return FetchResult(
                        source_name="Twitter",
                        items=items,
                        success=True
                    )
            except Exception as e:
                errors.append(f"Twitter API v2 failed: {e}")
                logger.warning(f"Twitter API v2 failed, trying Nitter: {e}")

        # Final fallback to Nitter (no auth required)
        try:
            items = await self._fetch_nitter(since, limit)
            if items:
                logger.info(f"✅ Fetched {len(items)} tweets via Nitter")
                return FetchResult(
                    source_name="Twitter",
                    items=items,
                    success=True
                )
        except Exception as e:
            errors.append(f"Nitter fetch failed: {e}")
            logger.error(f"All Twitter fetch methods failed: {errors}")

        return FetchResult(
            source_name="Twitter",
            items=items,
            success=len(items) > 0,
            error="; ".join(errors) if errors else None
        )

    async def _fetch_apify(self, since: datetime, limit: int) -> List[ContentItem]:
        """Fetch tweets using Apify altimis/scweet actor (Horizon-inspired).
        
        This is the most reliable method for Twitter scraping without API access.
        Requires APIFY_TOKEN environment variable.
        
        Args:
            since: Fetch tweets after this time
            limit: Maximum total tweets to fetch
            
        Returns:
            List of ContentItem objects
        """
        if not self.use_apify:
            logger.debug("Apify disabled in config")
            return []
        
        # Get Apify token from environment
        token = os.environ.get(self.apify_token_env)
        if not token:
            logger.warning(
                f"Apify token not found in env var '{self.apify_token_env}'. "
                f"Set it or disable use_apify in config."
            )
            return []
        
        if not self.users:
            logger.debug("No Twitter users configured for Apify")
            return []
        
        logger.info(f"🚀 Fetching Twitter via Apify for users: {self.users}")
        
        # Start Apify run
        run_id, dataset_id = await self._apify_start_run(token, self.users)
        if not run_id or not dataset_id:
            logger.error("Failed to start Apify run")
            return []
        
        # Wait for run to complete
        succeeded = await self._apify_wait_for_run(token, run_id)
        if not succeeded:
            logger.error(f"Apify run {run_id} failed or timed out")
            return []
        
        # Fetch results from dataset
        raw_items = await self._apify_fetch_dataset(token, dataset_id)
        
        # Parse items
        items = []
        for raw in raw_items:
            if isinstance(raw, dict) and raw.get("noResults"):
                continue
            parsed = self._apify_parse_item(raw, since)
            if parsed:
                items.append(parsed)
            
            # Stop if we have enough items
            if len(items) >= limit:
                break
        
        logger.info(f"✅ Parsed {len(items)} tweets from Apify dataset")
        return items[:limit]
    
    async def _apify_start_run(self, token: str, users: List[str]) -> Tuple[Optional[str], Optional[str]]:
        """Start an Apify actor run.
        
        Args:
            token: Apify API token
            users: List of Twitter usernames
            
        Returns:
            Tuple of (run_id, dataset_id) or (None, None) on failure
        """
        payload = {
            "source_mode": "profiles",
            "profile_urls": users,
            "search_sort": "Latest",
            "max_items": max(100, self.fetch_limit),
        }
        
        url = f"{self.APIFY_BASE}/acts/{self.APIFY_ACTOR_ID}/runs?token={token}"
        
        try:
            response = await self.client.post(url, json=payload, timeout=30.0)
            response.raise_for_status()
            data = response.json()["data"]
            run_id = data["id"]
            dataset_id = data["defaultDatasetId"]
            logger.debug(f"Started Apify run {run_id}, dataset {dataset_id}")
            return run_id, dataset_id
        except Exception as e:
            logger.error(f"Failed to start Apify run: {e}")
            return None, None
    
    async def _apify_wait_for_run(self, token: str, run_id: str) -> bool:
        """Wait for Apify run to complete.
        
        Polls the run status until it succeeds, fails, or times out.
        
        Args:
            token: Apify API token
            run_id: Run ID to wait for
            
        Returns:
            True if run succeeded, False otherwise
        """
        url = f"{self.APIFY_BASE}/actor-runs/{run_id}?token={token}"
        elapsed = 0.0
        
        while elapsed < self.APIFY_MAX_WAIT:
            try:
                response = await self.client.get(url, timeout=10.0)
                response.raise_for_status()
                status = response.json()["data"]["status"]
                
                if status == "SUCCEEDED":
                    logger.debug(f"Apify run {run_id} succeeded")
                    return True
                
                if status in ("FAILED", "ABORTED", "TIMED-OUT"):
                    logger.error(f"Apify run {run_id} ended with status: {status}")
                    return False
                    
            except Exception as e:
                logger.warning(f"Error polling Apify run {run_id}: {e}")
            
            await asyncio.sleep(self.APIFY_POLL_INTERVAL)
            elapsed += self.APIFY_POLL_INTERVAL
        
        logger.warning(f"Apify run {run_id} timed out after {self.APIFY_MAX_WAIT}s")
        return False
    
    async def _apify_fetch_dataset(self, token: str, dataset_id: str) -> list:
        """Fetch items from Apify dataset.
        
        Args:
            token: Apify API token
            dataset_id: Dataset ID to fetch
            
        Returns:
            List of raw items from dataset
        """
        url = f"{self.APIFY_BASE}/datasets/{dataset_id}/items?token={token}"
        
        try:
            response = await self.client.get(url, timeout=30.0)
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Failed to fetch Apify dataset {dataset_id}: {e}")
            return []
    
    def _apify_parse_item(self, item: dict, since: datetime) -> Optional[ContentItem]:
        """Parse a raw Apify tweet item into ContentItem.
        
        Args:
            item: Raw tweet data from Apify
            since: Only include tweets after this time
            
        Returns:
            ContentItem or None if invalid/old
        """
        try:
            # Parse timestamp
            created_at_str = item.get("created_at")
            if not created_at_str:
                return None
            
            # Try multiple date formats
            try:
                # Format: "Mon Jan 01 12:00:00 +0000 2024"
                published_at = datetime.strptime(
                    created_at_str, "%a %b %d %H:%M:%S %z %Y"
                )
            except ValueError:
                try:
                    # ISO format fallback
                    from dateutil.parser import isoparse
                    published_at = isoparse(created_at_str)
                except:
                    logger.debug(f"Could not parse date: {created_at_str}")
                    return None
            
            # Ensure timezone-aware
            if published_at.tzinfo is None:
                published_at = published_at.replace(tzinfo=timezone.utc)
            
            # Filter by time
            if published_at < since:
                return None
            
            # Extract tweet ID
            tweet_id = str(item.get("id_str") or item.get("id") or "")
            if not tweet_id:
                return None
            
            # Normalize tweet_id (scweet prefixes with "tweet-")
            raw_id = item.get("id") or ""
            numeric_id = (
                str(raw_id).replace("tweet-", "")
                if str(raw_id).startswith("tweet-")
                else tweet_id
            )
            
            # Extract user info
            user = item.get("user") or {}
            screen_name = (
                user.get("screen_name")
                or user.get("username")
                or user.get("handle")
                or item.get("handle")
                or item.get("username")
                or "unknown"
            )
            author = user.get("name") or screen_name
            
            # Extract text
            text = item.get("full_text") or item.get("text") or ""
            if not text:
                return None
            text = unescape(text)
            
            # Build URL
            url = item.get("url")
            if not url:
                permalink = item.get("permalink")
                if permalink and screen_name != "unknown":
                    url = f"https://twitter.com/{screen_name}{permalink}"
                else:
                    url = f"https://twitter.com/{screen_name}/status/{tweet_id}"
            
            # Create title (first 50 chars)
            title_body = text[:50].replace("\n", " ").strip()
            if len(text) > 50:
                title_body += "..."
            
            # Extract conversation ID for reply fetching
            conversation_id = str(
                item.get("conversation_id")
                or item.get("tweet", {}).get("conversation_id")
                or numeric_id
            )
            
            return ContentItem(
                id=f"twitter_{numeric_id}",
                source_type=SourceType.TWITTER,
                title=f"@{screen_name}: {title_body}",
                url=url,
                content=text,
                author=author,
                published_at=published_at,
                score=item.get("favorite_count", 0) + item.get("retweet_count", 0),
                platform_score=float(item.get("favorite_count", 0)),
                platform_score_type="likes",
                metadata={
                    "tweet_id": numeric_id,
                    "conversation_id": conversation_id,
                    "username": screen_name,
                    "favorite_count": item.get("favorite_count", 0),
                    "retweet_count": item.get("retweet_count", 0),
                    "reply_count": item.get("reply_count", 0),
                    "view_count": item.get("view_count"),
                    "is_reply": item.get("is_reply", False),
                    "method": "apify_scweet",
                },
            )
        except Exception as e:
            logger.debug(f"Failed to parse Apify tweet: {e}")
            return None

    async def _fetch_api_v2(self, since: datetime, limit: int) -> List[ContentItem]:
        """Fetch using Twitter API v2.

        Requires bearer token and elevated access.
        
        Args:
            since: Fetch tweets after this time
            limit: Maximum total tweets to fetch
            
        Returns:
            List of ContentItem objects
        """
        headers = {"Authorization": f"Bearer {self.bearer_token}"}

        items = []
        for username in self.users[:limit // max(self.limit_per_user, 1)]:
            try:
                # Get user ID first
                user_url = f"https://api.twitter.com/2/users/by/username/{username}"
                user_response = await self.client.get(user_url, headers=headers)

                if user_response.status_code != 200:
                    continue

                user_data = user_response.json()
                user_id = user_data["data"]["id"]

                # Fetch tweets
                tweets_url = f"https://api.twitter.com/2/users/{user_id}/tweets"
                params = {
                    "max_results": min(self.limit_per_user, 100),
                    "start_time": since.strftime("%Y-%m-%dT%H:%M:%SZ"),
                    "tweet.fields": "created_at,public_metrics,entities",
                    "exclude": "retweets" if not self.include_replies else "",
                }

                tweets_response = await self.client.get(tweets_url, headers=headers, params=params)

                if tweets_response.status_code == 200:
                    tweets_data = tweets_response.json()

                    for tweet in tweets_data.get("data", []):
                        text = tweet.get("text", "")
                        title_body = text[:50].replace("\n", " ").strip()
                        if len(text) > 50:
                            title_body += "..."
                        
                        metrics = tweet.get("public_metrics", {})
                        item = ContentItem(
                            id=f"twitter_{username}_{tweet['id']}",
                            source_type=SourceType.TWITTER,
                            title=f"@{username}: {title_body}",
                            content=text[:500],
                            url=f"https://twitter.com/{username}/status/{tweet['id']}",
                            published_at=datetime.fromisoformat(tweet["created_at"].replace("Z", "+00:00")),
                            author=username,
                            score=metrics.get("like_count", 0) + metrics.get("retweet_count", 0),
                            platform_score=float(metrics.get("like_count", 0)),
                            platform_score_type="likes",
                            metadata={
                                "username": username,
                                "tweet_id": tweet["id"],
                                "metrics": metrics,
                                "method": "twitter_api_v2",
                            },
                        )
                        items.append(item)
            except Exception as e:
                logger.error(f"Error fetching @{username} via API v2: {e}")

        return items[:limit]

    async def _fetch_nitter(self, since: datetime, limit: int) -> List[ContentItem]:
        """Fetch using Nitter instances (no authentication required).

        Nitter is a privacy-focused Twitter frontend.
        
        Args:
            since: Fetch tweets after this time
            limit: Maximum total tweets to fetch
            
        Returns:
            List of ContentItem objects
        """
        items = []

        for username in self.users[:limit // max(self.limit_per_user, 1)]:
            for instance in self.nitter_instances:
                try:
                    # Nitter RSS feed
                    rss_url = f"{instance}/{username}/rss"
                    response = await self.client.get(rss_url)

                    if response.status_code == 200:
                        # Parse RSS
                        import xml.etree.ElementTree as ET
                        root = ET.fromstring(response.text)

                        channel = root.find("channel")
                        if channel is not None:
                            for item_elem in channel.findall("item")[:self.limit_per_user]:
                                title_elem = item_elem.find("title")
                                link_elem = item_elem.find("link")
                                pub_date_elem = item_elem.find("pubDate")

                                if title_elem is not None and link_elem is not None:
                                    text = title_elem.text or ""
                                    url = link_elem.text or ""

                                    # Parse date
                                    pub_date = datetime.now(timezone.utc)
                                    if pub_date_elem is not None and pub_date_elem.text:
                                        try:
                                            from email.utils import parsedate_to_datetime
                                            pub_date = parsedate_to_datetime(pub_date_elem.text)
                                        except:
                                            pass
                                    
                                    # Filter by time
                                    if pub_date < since:
                                        continue

                                    # Create title
                                    title_body = text[:50].replace("\n", " ").strip()
                                    if len(text) > 50:
                                        title_body += "..."

                                    item = ContentItem(
                                        id=f"nitter_{username}_{hash(url)}",
                                        source_type=SourceType.TWITTER,
                                        title=f"@{username}: {title_body}",
                                        content=text[:500],
                                        url=url,
                                        published_at=pub_date,
                                        author=username,
                                        metadata={
                                            "username": username,
                                            "instance": instance,
                                            "method": "nitter_rss",
                                        },
                                    )
                                    items.append(item)

                        break  # Success with this instance
                except Exception as e:
                    logger.debug(f"Nitter instance {instance} failed for @{username}: {e}")
                    continue  # Try next instance

        return items[:limit]
