"""Telegram channel fetcher for public channels.

Fetches messages from public Telegram channels using Telegram API or web scraping.
"""

from __future__ import annotations

import asyncio
from datetime import datetime, timezone
from typing import List, Dict, Any, Optional

from ..models import ContentItem, SourceType, FetchResult
from .base import BaseFetcher


class TelegramFetcher(BaseFetcher):
    """Fetch messages from public Telegram channels."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize Telegram fetcher.

        Args:
            config: Configuration with keys:
                - channels: List of channel usernames or IDs
                - api_id: Telegram API ID (optional, for MTProto)
                - api_hash: Telegram API hash (optional, for MTProto)
                - bot_token: Bot token (optional, for Bot API)
                - limit_per_channel: Max messages per channel
        """
        self.channels = config.get("channels", [])
        self.api_id = config.get("api_id")
        self.api_hash = config.get("api_hash")
        self.bot_token = config.get("bot_token")
        self.limit_per_channel = config.get("limit_per_channel", 20)

    async def fetch(self, since: datetime, limit: int = 20) -> FetchResult:
        """Fetch messages from Telegram channels.

        Args:
            since: Fetch messages after this time
            limit: Maximum total messages to fetch

        Returns:
            FetchResult with items and metadata
        """
        items: List[ContentItem] = []
        errors: List[str] = []

        # Try Telethon (MTProto) first if credentials provided
        if self.api_id and self.api_hash:
            try:
                items = await self._fetch_mtproto(since, limit)
                return FetchResult(
                    source_type=SourceType.TELEGRAM,
                    items=items,
                    count=len(items),
                    errors=errors,
                )
            except Exception as e:
                errors.append(f"MTProto fetch failed: {e}")

        # Fallback to Bot API
        if self.bot_token:
            try:
                items = await self._fetch_bot_api(since, limit)
                return FetchResult(
                    source_type=SourceType.TELEGRAM,
                    items=items,
                    count=len(items),
                    errors=errors,
                )
            except Exception as e:
                errors.append(f"Bot API fetch failed: {e}")

        # Last resort: web scraping (limited functionality)
        try:
            items = await self._fetch_web(since, limit)
        except Exception as e:
            errors.append(f"Web scrape failed: {e}")

        return FetchResult(
            source_type=SourceType.TELEGRAM,
            items=items,
            count=len(items),
            errors=errors,
        )

    async def _fetch_mtproto(self, since: datetime, limit: int) -> List[ContentItem]:
        """Fetch using Telethon (MTProto API).

        Requires telethon library and API credentials.
        """
        try:
            from telethon import TelegramClient
        except ImportError:
            raise ImportError("telethon not installed. Run: pip install telethon")

        client = TelegramClient("newsrader_session", self.api_id, self.api_hash)
        await client.start()

        items = []
        for channel in self.channels[:limit // self.limit_per_channel]:
            try:
                entity = await client.get_entity(channel)
                messages = await client.get_messages(
                    entity,
                    limit=self.limit_per_channel,
                    min_date=since.replace(tzinfo=timezone.utc),
                )

                for msg in messages:
                    if msg.text:
                        item = ContentItem(
                            id=f"telegram_{channel}_{msg.id}",
                            title=self._extract_title(msg.text),
                            content=msg.text[:500],
                            url=f"https://t.me/{channel}/{msg.id}",
                            published_at=msg.date.replace(tzinfo=timezone.utc) if msg.date else datetime.now(timezone.utc),
                            author=channel,
                            source_type=SourceType.TELEGRAM,
                            metadata={
                                "channel": channel,
                                "message_id": msg.id,
                                "views": getattr(msg, "views", 0),
                            },
                        )
                        items.append(item)
            except Exception as e:
                print(f"Error fetching channel {channel}: {e}")

        await client.disconnect()
        return items[:limit]

    async def _fetch_bot_api(self, since: datetime, limit: int) -> List[ContentItem]:
        """Fetch using Telegram Bot API.

        Note: Bots can only read messages in channels they're admins of.
        """
        # This is limited - bots need to be channel admins
        print("Warning: Bot API requires bot to be channel admin")
        return []

    async def _fetch_web(self, since: datetime, limit: int) -> List[ContentItem]:
        """Fetch by scraping Telegram web preview (limited).

        Uses t.me/s/channel URLs for public channels.
        """
        from ..utils.http_client import HTTPClient

        items = []

        async with HTTPClient(timeout=10) as http_client:
            for channel in self.channels[:limit // self.limit_per_channel]:
                try:
                    url = f"https://t.me/s/{channel}"
                    response = await http_client.get(url)

                    if response.status_code == 200:
                        from bs4 import BeautifulSoup
                        soup = BeautifulSoup(response.text, "html.parser")

                        message_blocks = soup.find_all("div", class_="tgme_widget_message_text")

                        for block in message_blocks[:self.limit_per_channel]:
                            text = block.get_text(strip=True)
                            if text and len(text) > 20:
                                item = ContentItem(
                                    id=f"telegram_web_{channel}_{hash(text)}",
                                    title=self._extract_title(text),
                                    content=text[:500],
                                    url=f"https://t.me/s/{channel}",
                                    published_at=datetime.now(timezone.utc),
                                    author=channel,
                                    source_type=SourceType.TELEGRAM,
                                    metadata={
                                        "channel": channel,
                                        "method": "web_scrape",
                                    },
                                )
                                items.append(item)
                except Exception as e:
                    print(f"Error scraping channel {channel}: {e}")

        return items[:limit]

    def _extract_title(self, text: str) -> str:
        """Extract title from message text.

        Uses first line or first sentence.
        """
        lines = text.split("\n")
        first_line = lines[0].strip()

        # If first line is too long, take first sentence
        if len(first_line) > 100:
            sentences = first_line.split(".")
            return sentences[0].strip() + "." if sentences else first_line[:100]

        return first_line if first_line else text[:100]
