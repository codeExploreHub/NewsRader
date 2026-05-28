"""AI-powered content summarizer with bilingual enrichment."""

import asyncio
import logging
from typing import List, Optional

from src.ai.client import AIClient
from src.ai.prompts import ENRICHMENT_PROMPT, ENRICHMENT_PROMPT_EN, ENRICHMENT_PROMPT_ZH
from src.models import ContentItem

logger = logging.getLogger(__name__)


class AISummarizer:
    """Generate bilingual summaries and enrich content with background context."""

    def __init__(self, ai_client: AIClient, throttle_sec: float = 0.0, language: str = "en"):
        """
        Initialize summarizer.

        Args:
            ai_client: AI client for generating summaries
            throttle_sec: Seconds to wait between API calls (rate limiting)
            language: Output language ('en', 'zh', or 'bilingual')
        """
        self.ai_client = ai_client
        self.throttle_sec = throttle_sec
        self.language = language

    async def enrich_items(
        self, items: List[ContentItem], max_items: Optional[int] = None
    ) -> List[ContentItem]:
        """
        Enrich items with bilingual summaries and background context.

        Args:
            items: List of content items to enrich
            max_items: Maximum number of items to process (None = all)

        Returns:
            List of enriched items
        """
        if not items:
            return []

        # Limit items if specified
        items_to_process = items[:max_items] if max_items else items
        total = len(items_to_process)

        logger.info(f"Starting AI enrichment for {total} items...")

        enriched_items = []

        for idx, item in enumerate(items_to_process, 1):
            try:
                logger.info(
                    f"Enriching item {idx}/{total}: {item.title[:50]}..."
                )

                # Prepare content for AI
                content_preview = ""
                if item.content:
                    # Truncate to control token usage
                    content_preview = item.content[:3000]

                # Generate background context prompt
                background_info = self._extract_background_context(item)

                # Select prompt based on language preference
                if self.language == "zh":
                    prompt_template = ENRICHMENT_PROMPT_ZH
                    system_msg = "You are an expert technical writer who provides clear, concise analysis of technology news in Chinese."
                elif self.language == "en":
                    prompt_template = ENRICHMENT_PROMPT_EN
                    system_msg = "You are an expert technical writer who provides clear, concise analysis of technology news in English."
                else:  # bilingual
                    prompt_template = ENRICHMENT_PROMPT
                    system_msg = "You are an expert technical writer who provides clear, concise bilingual analysis of technology news."
                
                # Format prompt
                prompt = prompt_template.format(
                    title=item.title,
                    content=content_preview,
                    background=background_info,
                )

                # Call AI with retry logic
                response = await self.ai_client.complete(
                    system=system_msg,
                    user=prompt,
                    temperature=0.3,
                    max_tokens=800,
                )

                # Parse JSON response
                import json

                result = json.loads(response)

                # Handle different response formats based on language
                if self.language == "bilingual":
                    # Bilingual format with _en and _zh suffixes
                    required_fields = [
                        "whats_new_en",
                        "whats_new_zh",
                        "why_it_matters_en",
                        "why_it_matters_zh",
                        "key_details_en",
                        "key_details_zh",
                        "background_en",
                        "background_zh",
                    ]
                    
                    missing_fields = [f for f in required_fields if f not in result]
                    if missing_fields:
                        logger.warning(f"Missing fields in AI response: {missing_fields}")
                        logger.debug(f"AI response keys: {list(result.keys())}")
                        # Provide defaults for missing fields
                        for field in missing_fields:
                            if field.endswith('_zh'):
                                en_field = field[:-3] + '_en'
                                result[field] = result.get(en_field, '')
                            else:
                                result[field] = ''
                    
                    # Store enrichment in metadata
                    item.metadata["enrichment"] = {
                        "whats_new_en": result.get("whats_new_en", ""),
                        "whats_new_zh": result.get("whats_new_zh", ""),
                        "why_it_matters_en": result.get("why_it_matters_en", ""),
                        "why_it_matters_zh": result.get("why_it_matters_zh", ""),
                        "key_details_en": result.get("key_details_en", ""),
                        "key_details_zh": result.get("key_details_zh", ""),
                        "background_en": result.get("background_en", ""),
                        "background_zh": result.get("background_zh", ""),
                    }
                    
                    # Create bilingual summary
                    item.ai_summary = self._format_bilingual_summary(result)
                    
                else:
                    # Monolingual format (English or Chinese)
                    required_fields = ["whats_new", "why_it_matters", "key_details", "background"]
                    
                    missing_fields = [f for f in required_fields if f not in result]
                    if missing_fields:
                        logger.warning(f"Missing fields in AI response: {missing_fields}")
                        for field in missing_fields:
                            result[field] = ""
                    
                    # Store enrichment in unified format
                    lang_suffix = "_en" if self.language == "en" else "_zh"
                    item.metadata["enrichment"] = {
                        f"whats_new{lang_suffix}": result.get("whats_new", ""),
                        f"why_it_matters{lang_suffix}": result.get("why_it_matters", ""),
                        f"key_details{lang_suffix}": result.get("key_details", ""),
                        f"background{lang_suffix}": result.get("background", ""),
                    }
                    
                    # Create monolingual summary
                    item.ai_summary = self._format_monolingual_summary(result)

                enriched_items.append(item)

                # Throttle requests if configured
                if self.throttle_sec > 0 and idx < total:
                    await asyncio.sleep(self.throttle_sec)

            except Exception as e:
                logger.error(
                    f"AI enrichment failed for '{item.title}': {e}"
                )
                # Continue with next item (graceful degradation)
                enriched_items.append(item)

        logger.info(
            f"Completed enrichment: {len(enriched_items)}/{total} items processed"
        )

        return enriched_items

    def _extract_background_context(self, item: ContentItem) -> str:
        """
        Extract or generate background context for the item.

        Args:
            item: Content item

        Returns:
            Background context string
        """
        context_parts = []

        # Add source information
        context_parts.append(f"Source: {item.source_type.value}")

        # Add author if available
        if item.author:
            context_parts.append(f"Author: {item.author}")

        # Add engagement metrics
        if item.comments and item.comments > 0:
            context_parts.append(f"Community discussion: {item.comments} comments")

        # Add tags if available
        if item.ai_tags:
            context_parts.append(f"Topics: {', '.join(item.ai_tags)}")

        # Add score information
        if item.ai_score:
            context_parts.append(f"Importance score: {item.ai_score}/10")

        return "\n".join(context_parts)

    def _format_bilingual_summary(self, enrichment: dict) -> str:
        """
        Format bilingual summary from enrichment data.

        Args:
            enrichment: Dictionary with enrichment fields

        Returns:
            Formatted bilingual summary string
        """
        whats_new_en = enrichment.get("whats_new_en", "")
        whats_new_zh = enrichment.get("whats_new_zh", "")
        why_matters_en = enrichment.get("why_it_matters_en", "")
        why_matters_zh = enrichment.get("why_it_matters_zh", "")

        # Create concise bilingual summary
        summary_lines = []

        if whats_new_en:
            summary_lines.append(f"📰 {whats_new_en}")
        if whats_new_zh:
            summary_lines.append(f"📰 {whats_new_zh}")

        if why_matters_en:
            summary_lines.append(f"💡 {why_matters_en}")
        if why_matters_zh:
            summary_lines.append(f"💡 {why_matters_zh}")

        return "\n".join(summary_lines) if summary_lines else ""
    
    def _format_monolingual_summary(self, enrichment: dict) -> str:
        """
        Format monolingual summary from enrichment data.

        Args:
            enrichment: Dictionary with enrichment fields (whats_new, why_it_matters, etc.)

        Returns:
            Formatted monolingual summary string
        """
        whats_new = enrichment.get("whats_new", "")
        why_matters = enrichment.get("why_it_matters", "")

        summary_lines = []

        if whats_new:
            summary_lines.append(f"📰 {whats_new}")
        if why_matters:
            summary_lines.append(f"💡 {why_matters}")

        return "\n".join(summary_lines) if summary_lines else ""

    async def generate_quick_summary(
        self, item: ContentItem
    ) -> str:
        """
        Generate a quick one-sentence summary without full enrichment.

        Args:
            item: Content item to summarize

        Returns:
            One-sentence summary
        """
        try:
            prompt = f"""Summarize this news item in ONE sentence (max 20 words):

Title: {item.title}
Content: {item.content[:500] if item.content else ''}

Respond with only the summary, no quotes or extra text."""

            summary = await self.ai_client.complete(
                system="You are a concise news summarizer.",
                user=prompt,
                temperature=0.2,
                max_tokens=50,
            )

            return summary.strip()

        except Exception as e:
            logger.error(f"Quick summary failed: {e}")
            # Fallback to title
            return item.title
