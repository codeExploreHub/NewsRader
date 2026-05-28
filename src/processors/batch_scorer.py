"""Batch AI scoring for efficient content evaluation.

This module provides batch processing of items for AI scoring,
reducing API calls and improving throughput.
"""

import json
from typing import List, Dict, Any, Optional

from src.ai.client import AIClient
from src.models import ContentItem


class BatchScorer:
    """Efficiently score multiple items in batches using AI."""

    def __init__(self, ai_client: AIClient, batch_size: int = 5):
        """Initialize batch scorer.

        Args:
            ai_client: AI client instance
            batch_size: Number of items to process per batch
        """
        self.ai_client = ai_client
        self.batch_size = batch_size

    async def score_batch(
        self,
        items: List[ContentItem],
        categories: Optional[List[str]] = None,
    ) -> List[ContentItem]:
        """Score items in batches for efficiency.

        Args:
            items: List of items to score
            categories: Optional list of valid categories

        Returns:
            Items with AI scores and metadata
        """
        if not categories:
            categories = [
                "Technology",
                "AI/ML",
                "Product Launch",
                "Research",
                "Industry News",
                "Opinion",
            ]

        scored_items = []

        # Process in batches
        for i in range(0, len(items), self.batch_size):
            batch = items[i : i + self.batch_size]

            try:
                # Build batch prompt
                items_text = self._build_batch_text(batch)

                # Call AI
                response = await self._call_batch_scoring(items_text, categories)

                # Parse results
                results = self._parse_batch_response(response)

                # Apply scores to items
                for result in results:
                    idx = result.get("index", 0)
                    if idx < len(batch):
                        item = batch[idx]
                        item.ai_score = float(result.get("score", 0))
                        item.ai_reason = result.get("reason", "")
                        item.ai_summary = result.get("summary", "")
                        item.ai_tags = result.get("tags", [])

                        # Store category if provided
                        if result.get("category"):
                            item.metadata["category"] = result["category"]

            except Exception as e:
                print(f"[BatchScorer] Batch {i // self.batch_size} failed: {e}")
                # Fallback: score individually
                for item in batch:
                    await self._score_single(item)

            scored_items.extend(batch)

        return scored_items

    def _build_batch_text(self, items: List[ContentItem]) -> str:
        """Build text representation of batch items.

        Args:
            items: Batch of items

        Returns:
            Formatted text string
        """
        lines = []
        for idx, item in enumerate(items):
            desc = item.content[:200] if item.content else "(no description)"
            lines.append(
                f"[{idx}] Title: {item.title}\n"
                f"    Source: {item.source_type.value}\n"
                f"    Description: {desc}\n"
            )
        return "\n".join(lines)

    async def _call_batch_scoring(
        self,
        items_text: str,
        categories: List[str],
    ) -> str:
        """Call AI to score a batch of items.

        Args:
            items_text: Formatted items text
            categories: Valid categories

        Returns:
            AI response string
        """
        system_prompt = f"""You are an expert tech news curator. Score each news item for importance and relevance.

Scoring criteria (1-10):
- 9-10: Major breakthrough, must-read news
- 7-8: Important development, worth attention
- 5-6: Interesting but not urgent
- 3-4: Routine update
- 1-2: Noise or irrelevant

Categories: {', '.join(categories)}

For each item, provide:
1. score (1-10): Importance rating
2. reason: Brief explanation
3. summary: One-sentence summary in English
4. tags: 3-5 relevant tags
5. category: Best matching category

Respond with JSON array only:
[
  {{"index": 0, "score": 8.5, "reason": "...", "summary": "...", "tags": ["tag1"], "category": "Technology"}},
  ...
]"""

        user_prompt = f"""Score these {len(items_text.split('[')) - 1} news items:

{items_text}

Return JSON array with scores."""

        return await self.ai_client.complete(
            system=system_prompt,
            user=user_prompt,
        )

    def _parse_batch_response(self, response: str) -> List[Dict]:
        """Parse AI batch scoring response.

        Args:
            response: AI response string

        Returns:
            List of scoring results
        """
        # Clean markdown code blocks
        response = response.strip()
        if response.startswith("```"):
            response = response.split("```")[1]
            if response.startswith("json"):
                response = response[4:]

        try:
            results = json.loads(response.strip())
            if isinstance(results, list):
                return results
            return []
        except json.JSONDecodeError:
            print("[BatchScorer] Failed to parse batch response")
            return []

    async def _score_single(self, item: ContentItem):
        """Fallback: score single item individually.

        Args:
            item: Item to score
        """
        system_prompt = """Score this news item 1-10 for importance.
Provide: score, reason, summary, tags.
Respond with JSON only."""

        user_prompt = f"""Title: {item.title}
Source: {item.source_type.value}
Description: {item.content[:300] if item.content else 'N/A'}

Score this item."""

        try:
            response = await self.ai_client.complete(
                system=system_prompt,
                user=user_prompt,
            )

            # Clean response
            response = response.strip()
            if response.startswith("```"):
                response = response.split("```")[1]
                if response.startswith("json"):
                    response = response[4:]

            result = json.loads(response.strip())

            item.ai_score = float(result.get("score", 0))
            item.ai_reason = result.get("reason", "")
            item.ai_summary = result.get("summary", "")
            item.ai_tags = result.get("tags", [])

        except Exception as e:
            print(f"[BatchScorer] Single scoring failed: {e}")
            item.ai_score = 0.0
            item.ai_reason = f"Scoring failed: {e}"
