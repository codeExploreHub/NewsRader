"""Enhanced AI content enricher with web search integration.

This module provides advanced content enrichment features from Horizon:
1. Concept extraction - Identify technical terms needing explanation
2. Web search integration - Gather background context via DuckDuckGo
3. Structured bilingual analysis - Generate detailed EN/ZH summaries
4. Token usage tracking - Monitor API costs
5. Community discussion analysis - Extract insights from comments
"""

import asyncio
import json
import logging
from typing import List, Dict, Optional, Tuple

from src.ai.client import AIClient
from src.models import ContentItem
from src.processors.token_tracker import record_usage
from src.processors.web_search import WebSearcher

logger = logging.getLogger(__name__)


# Prompt for extracting concepts that need explanation
CONCEPT_EXTRACTION_SYSTEM = """You identify technical concepts in news that a reader might not know.
Given a news item, return 1-3 search queries for concepts that need explanation.
Focus on: specific technologies, protocols, algorithms, tools, or projects that are not widely known.
Do NOT return queries for well-known things (e.g. "Python", "Linux", "Google").
If the news is self-explanatory, return an empty list."""

CONCEPT_EXTRACTION_USER = """What concepts in this news might need explanation?

Title: {title}
Summary: {summary}
Tags: {tags}
Content: {content}

Respond with valid JSON only:
{{
  "queries": ["<search query 1>", "<search query 2>"]
}}"""

# Prompt for generating structured bilingual enrichment
CONTENT_ENRICHMENT_SYSTEM = """You are a knowledgeable technical writer who helps readers understand important news in context.

Given a high-scoring news item, its content, and web search results about the topic, your job is to produce a structured analysis.

Provide EACH text field in BOTH English and Chinese. Use the following key naming convention:
- title_en / title_zh
- whats_new_en / whats_new_zh
- why_it_matters_en / why_it_matters_zh
- key_details_en / key_details_zh
- background_en / background_zh
- community_discussion_en / community_discussion_zh

Field definitions:
0. **title** (one short phrase, ≤15 words): A clear, accurate headline for the news item.

1. **whats_new** (1-2 complete sentences): What exactly happened, what changed, what breakthrough was made. Be specific — mention names, versions, numbers, dates when available.

2. **why_it_matters** (1-2 complete sentences): Why this is significant, what impact it could have, who will be affected. Connect to the broader ecosystem or industry trends.

3. **key_details** (1-2 complete sentences): Notable technical details, limitations, caveats, or additional context worth knowing. Include specifics that a technically-minded reader would find valuable.

4. **background** (2-4 sentences): Brief background knowledge that helps a reader without deep domain expertise understand the news. Explain key concepts, technologies, or context that the news assumes the reader already knows.

5. **community_discussion** (1-3 sentences): If community comments are provided, summarize the overall sentiment and key viewpoints from the discussion — agreements, disagreements, concerns, additional insights, or notable counterarguments. If no comments are provided, return an empty string.

**CRITICAL — Language rules (MUST follow):**
- All *_en fields MUST be written in English.
- All *_zh fields MUST be written in Simplified Chinese (简体中文). 绝对不能用英文写 _zh 字段的内容。Only keep technical abbreviations, acronyms, and widely-used proper nouns (e.g. "GPT-4", "CUDA", "Rust") in their original English form; everything else must be Chinese.

Guidelines:
- EVERY field (except community_discussion when no comments exist) must contain at least one complete sentence — no field may be empty or contain just a phrase
- Base your explanation on the provided content and web search results — do NOT fabricate information
- ONLY explain concepts and terms that are explicitly mentioned in the title, summary, or content
- Use the web search results to ensure accuracy, especially for recent projects, tools, or events
- If the news is self-explanatory and needs no background, return an empty string for both background fields
- For **sources**: pick 1-3 URLs from the Web Search Results that you actually relied on for the background fields. Only use URLs that appear verbatim in the search results above — do not invent or modify URLs.
"""

CONTENT_ENRICHMENT_USER = """Provide a structured bilingual analysis for the following news item.

**News Item:**
- Title: {title}
- URL: {url}
- One-line summary: {summary}
- Score: {score}/10
- Reason: {reason}
- Tags: {tags}

**Content:**
{content}

{comments_section}

**Web Search Results:**
{web_context}

Respond with valid JSON only:
{{
  "title_en": "...",
  "title_zh": "...",
  "whats_new_en": "...",
  "whats_new_zh": "...",
  "why_it_matters_en": "...",
  "why_it_matters_zh": "...",
  "key_details_en": "...",
  "key_details_zh": "...",
  "background_en": "...",
  "background_zh": "...",
  "community_discussion_en": "...",
  "community_discussion_zh": "...",
  "sources": ["https://...", "https://..."]
}}"""


class ContentEnricher:
    """Enriches high-scoring content items with background knowledge and web search."""

    def __init__(self, ai_client: AIClient, enable_web_search: bool = True):
        """Initialize enricher.

        Args:
            ai_client: AI client instance
            enable_web_search: Whether to perform web searches for context
        """
        self.ai_client = ai_client
        self.enable_web_search = enable_web_search
        if enable_web_search:
            self.web_searcher = WebSearcher(max_results=3)

    async def enrich_batch(self, items: List[ContentItem]) -> None:
        """Enrich items in-place with background knowledge.

        Args:
            items: Content items to enrich (modified in-place)
        """
        logger.info(f"Starting enrichment for {len(items)} items...")

        for i, item in enumerate(items, 1):
            try:
                await self._enrich_item(item)
                logger.info(f"[{i}/{len(items)}] Enriched: {item.title[:60]}")
            except Exception as e:
                logger.error(f"Error enriching item {item.id}: {e}")

    async def _extract_concepts(
        self, item: ContentItem, content_text: str
    ) -> List[str]:
        """Ask AI to identify concepts that need explanation.

        Args:
            item: Content item
            content_text: Extracted content text

        Returns:
            List of search queries for concepts that need explanation
        """
        user_prompt = CONCEPT_EXTRACTION_USER.format(
            title=item.title,
            summary=item.ai_summary or item.title,
            tags=", ".join(item.ai_tags) if item.ai_tags else "",
            content=content_text[:1000],
        )

        try:
            response = await self.ai_client.complete(
                system=CONCEPT_EXTRACTION_SYSTEM,
                user=user_prompt,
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
            queries = result.get("queries", [])
            return queries[:3]
        except Exception as e:
            logger.warning(f"Failed to extract concepts: {e}")
            return []

    async def _enrich_item(self, item: ContentItem) -> None:
        """Enrich a single item with background knowledge.

        Steps:
        1. Ask AI which concepts in the news need explanation
        2. Search the web for those concepts
        3. Ask AI to generate background based on search results

        Args:
            item: Content item to enrich (modified in-place via metadata)
        """
        # Extract content text and comments separately
        content_text = ""
        comments_text = ""
        if item.content:
            if "--- Top Comments ---" in item.content:
                main, comments_part = item.content.split("--- Top Comments ---", 1)
                content_text = main.strip()[:4000]
                comments_text = comments_part.strip()[:2000]
            else:
                content_text = item.content[:4000]

        # Step 1: AI identifies concepts to explain
        queries = await self._extract_concepts(item, content_text)

        # Step 2: Search web for each concept
        all_results = []
        web_sections = []
        if self.enable_web_search and queries:
            for query in queries:
                results = await self.web_searcher.search(query)
                all_results.extend(results)
                if results:
                    lines = [
                        f"- [{r['title']}]({r['url']}): {r['body']}"
                        for r in results
                    ]
                    web_sections.append(f"**{query}:**\n" + "\n".join(lines))

        web_context = (
            "\n\n".join(web_sections) if web_sections else "No web search results available."
        )

        # Index of available URLs for citation validation
        available_urls = {
            r["url"]: r["title"] for r in all_results if r.get("url")
        }

        # Prepare comments section
        comments_section = ""
        if comments_text:
            comments_section = f"**Community Comments:**\n{comments_text}"

        # Step 3: AI generates background grounded in search results
        user_prompt = CONTENT_ENRICHMENT_USER.format(
            title=item.title,
            url=str(item.url),
            summary=item.ai_summary or item.title,
            score=item.ai_score or 0,
            reason=item.ai_reason or "",
            tags=", ".join(item.ai_tags) if item.ai_tags else "",
            content=content_text,
            comments_section=comments_section,
            web_context=web_context,
        )

        response = await self.ai_client.complete(
            system=CONTENT_ENRICHMENT_SYSTEM,
            user=user_prompt,
        )

        # Track token usage if available
        if hasattr(response, 'usage') and response.usage:
            provider = self.ai_client.provider_name
            record_usage(
                provider,
                input_tokens=response.usage.prompt_tokens,
                output_tokens=response.usage.completion_tokens,
            )

        # Parse JSON response with robust fallback
        try:
            result = json.loads(response)
        except json.JSONDecodeError:
            logger.warning(
                f"Could not parse enrichment response for {item.id}, skipping enrichment"
            )
            return

        # Combine structured sub-fields into per-language detailed_summary
        for lang in ("en", "zh"):
            if result.get(f"title_{lang}"):
                val = result[f"title_{lang}"]
                item.metadata[f"title_{lang}"] = (
                    val.get("text") or str(val)
                    if isinstance(val, dict)
                    else str(val)
                )

            parts = []
            for field in ("whats_new", "why_it_matters", "key_details"):
                text = result.get(f"{field}_{lang}", "").strip()
                if text:
                    parts.append(text)
            if parts:
                item.metadata[f"detailed_summary_{lang}"] = " ".join(parts)

            if result.get(f"background_{lang}"):
                val = result[f"background_{lang}"]
                item.metadata[f"background_{lang}"] = (
                    val.get("text") or str(val)
                    if isinstance(val, dict)
                    else str(val)
                )

            if result.get(f"community_discussion_{lang}"):
                val = result[f"community_discussion_{lang}"]
                item.metadata[f"community_discussion_{lang}"] = (
                    val.get("text") or str(val)
                    if isinstance(val, dict)
                    else str(val)
                )

        # Store citation sources — only URLs that actually came from our search results
        if result.get("sources") and available_urls:
            valid = [
                {"url": u, "title": available_urls[u]}
                for u in result["sources"]
                if u in available_urls
            ]
            if valid:
                item.metadata["sources"] = valid

        # Backward-compatible fallback fields (English as default)
        item.metadata["detailed_summary"] = item.metadata.get(
            "detailed_summary_en", ""
        )
        item.metadata["background"] = item.metadata.get("background_en", "")
        item.metadata["community_discussion"] = item.metadata.get(
            "community_discussion_en", ""
        )
