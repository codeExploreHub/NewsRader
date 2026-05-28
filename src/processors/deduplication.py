"""Semantic deduplication using AI to identify topic duplicates.

This module identifies news items covering the same real-world event,
release, or announcement, even if they come from different sources
or have slightly different titles.
"""

import json
import logging
from typing import List, Dict, Optional
from urllib.parse import urlparse

from src.ai.client import AIClient
from src.models import ContentItem
from src.processors.token_tracker import record_usage

logger = logging.getLogger(__name__)


# Prompt for identifying duplicate topics
TOPIC_DEDUP_SYSTEM = """You are a news deduplication assistant. Identify groups of news items that cover the exact same real-world event, release, or announcement.

Rules:
- Group items ONLY if they report on the identical event (same product release, same incident, same announcement)
- Items about the same product but different events are NOT duplicates ("Gemma 4 released" vs "Gemma 4 jailbroken")
- Err on the side of keeping items separate when unsure"""

TOPIC_DEDUP_USER = """The following news items have already been sorted by importance score (descending). Identify which items are duplicates of each other.

{items}

Return a JSON object listing only the groups that contain duplicates (2+ items). Each group is a list of indices; the first index in each group is the primary item to keep.

Respond with valid JSON only:
{{
  "duplicates": [[<primary_idx>, <dup_idx>, ...], ...]
}}

If there are no duplicates at all, return: {{"duplicates": []}}"""


class TopicDeduplicator:
    """Remove duplicate items covering the same topic using AI."""

    def __init__(self, ai_client: AIClient):
        """Initialize deduplicator.

        Args:
            ai_client: AI client instance
        """
        self.ai_client = ai_client

    async def deduplicate(self, items: List[ContentItem]) -> List[ContentItem]:
        """Merge items covering the same topic using AI semantic deduplication.

        Sends all item titles, tags, and summaries to AI in a single call.
        Items must already be sorted by ai_score descending so that the first
        item in each duplicate group is always the highest-scored one.
        Content (comments) from duplicate items is merged into the primary.

        Falls back to returning items unchanged if the AI call fails.

        Args:
            items: Sorted list of content items (by score descending)

        Returns:
            Deduplicated list of items
        """
        if len(items) <= 1:
            return items

        # Build the item list for the prompt
        lines = []
        for i, item in enumerate(items):
            tags = ", ".join(item.ai_tags) if item.ai_tags else "—"
            summary = item.ai_summary or "—"
            lines.append(
                f"[{i}] {item.title}\n    Tags: {tags}\n    Summary: {summary}"
            )
        items_text = "\n\n".join(lines)

        try:
            response = await self.ai_client.complete(
                system=TOPIC_DEDUP_SYSTEM,
                user=TOPIC_DEDUP_USER.format(items=items_text),
            )

            # Track token usage if available
            if hasattr(response, 'usage') and response.usage:
                provider = self.ai_client.provider_name
                record_usage(
                    provider,
                    input_tokens=response.usage.prompt_tokens,
                    output_tokens=response.usage.completion_tokens,
                )

            result = json.loads(response)
            if result is None:
                logger.warning("dedup: could not parse AI response, skipping")
                return items

            duplicate_groups = result.get("duplicates", [])
        except Exception as e:
            logger.warning(f"dedup: AI call failed ({e}), skipping")
            return items

        if not duplicate_groups:
            return items

        # Build a set of indices to drop (all non-primary duplicates)
        drop_indices: set[int] = set()
        for group in duplicate_groups:
            if not isinstance(group, list) or len(group) < 2:
                continue
            primary_idx = group[0]
            if primary_idx < 0 or primary_idx >= len(items):
                continue
            primary = items[primary_idx]
            for dup_idx in group[1:]:
                if not isinstance(dup_idx, int) or dup_idx < 0 or dup_idx >= len(items):
                    continue
                if dup_idx == primary_idx:
                    continue
                dup = items[dup_idx]
                # Merge comments/content from the duplicate into the primary
                if dup.content:
                    if not primary.content or dup.content not in primary.content:
                        label = dup.source_type.value
                        primary.content = (
                            (primary.content or "")
                            + f"\n\n--- From {label} ---\n"
                            + dup.content
                        )
                logger.info(
                    f"dedup: keep [{primary_idx}] {primary.title[:60]}\n"
                    f"       drop [{dup_idx}] {dup.title[:60]}"
                )
                drop_indices.add(dup_idx)

        return [item for i, item in enumerate(items) if i not in drop_indices]


class CrossSourceMerger:
    """Merge items that point to the same URL from different sources."""

    @staticmethod
    def merge(items: List[ContentItem]) -> List[ContentItem]:
        """Merge items pointing to the same URL from different sources.

        Keeps the item with the richest content and combines metadata.

        Args:
            items: Items to deduplicate

        Returns:
            Deduplicated items
        """

        def normalize_url(url: str) -> str:
            parsed = urlparse(str(url))
            # Strip www prefix, trailing slashes, and fragments
            host = parsed.hostname or ""
            if host.startswith("www."):
                host = host[4:]
            path = parsed.path.rstrip("/")
            return f"{host}{path}"

        # Group by normalized URL
        url_groups: Dict[str, List[ContentItem]] = {}
        for item in items:
            key = normalize_url(str(item.url))
            url_groups.setdefault(key, []).append(item)

        merged = []
        for key, group in url_groups.items():
            if len(group) == 1:
                merged.append(group[0])
                continue

            # Pick the item with the richest content as primary
            primary = max(group, key=lambda x: len(x.content or ""))

            # Merge metadata and source info from other items
            all_sources = set()
            for item in group:
                all_sources.add(item.source_type.value)
                # Merge metadata (engagement, discussion, etc.)
                for mk, mv in item.metadata.items():
                    if mk not in primary.metadata or not primary.metadata[mk]:
                        primary.metadata[mk] = mv

                # Append content (e.g., comments from another source)
                if item is not primary and item.content:
                    if primary.content and item.content not in primary.content:
                        primary.content = (
                            (primary.content or "")
                            + f"\n\n--- From {item.source_type.value} ---\n"
                            + item.content
                        )

            primary.metadata["merged_sources"] = list(all_sources)
            merged.append(primary)

        return merged
