"""AI-powered content scoring and ranking."""

import json
import asyncio
import logging
from typing import List
from ..models import ContentItem
from ..ai.client import AIClient
from ..ai.prompts import SCORING_PROMPT

logger = logging.getLogger(__name__)


class AIScorer:
    """Score and rank content items using AI analysis with configurable weights.
    
    Uses LiteLLM to evaluate importance on a 0-10 scale based on:
    - Technical novelty and depth
    - Industry impact potential
    - Quality of presentation
    - Community engagement signals
    
    Supports TrendRadar-style weight customization (v2.4.0+):
    - rank: Weight for platform ranking position
    - frequency: Weight for appearance frequency across sources
    - recency: Weight for how recent the item is
    """
    
    def __init__(self, ai_client: AIClient, config: dict):
        """Initialize AI scorer with customizable weights.
        
        Args:
            ai_client: Configured AI client instance
            config: AI configuration with throttle and weight settings
        """
        logger.info(f"[AIScorer] Initializing with config keys: {list(config.keys())}")
        self.ai_client = ai_client
        self.config = config
        
        # Load weight configuration (TrendRadar-inspired)
        weight_config = config.get('weight', {})
        self.weight_rank = float(weight_config.get('rank', 0.6))
        self.weight_frequency = float(weight_config.get('frequency', 0.3))
        self.weight_recency = float(weight_config.get('recency', 0.1))
        
        # Validate weights sum to ~1.0
        total_weight = self.weight_rank + self.weight_frequency + self.weight_recency
        if abs(total_weight - 1.0) > 0.01:
            logger.warning(
                f"Weights don't sum to 1.0: {total_weight:.2f}. "
                f"Normalizing..."
            )
            # Normalize weights
            self.weight_rank /= total_weight
            self.weight_frequency /= total_weight
            self.weight_recency /= total_weight
        
        logger.info(
            f"AI Scorer initialized with weights: "
            f"rank={self.weight_rank:.2f}, "
            f"frequency={self.weight_frequency:.2f}, "
            f"recency={self.weight_recency:.2f}"
        )
    
    async def score_items(self, items: List[ContentItem]) -> List[ContentItem]:
        """Score each item using AI with retry logic.
        
        Args:
            items: List of content items to score
            
        Returns:
            Items sorted by AI score (descending)
        """
        logger.info(f"[AIScorer] Starting to score {len(items)} items")
        scored_items = []
        total = len(items)
        
        for idx, item in enumerate(items, 1):
            try:
                logger.info(f"[AIScorer] Scoring item {idx}/{total}: {item.title[:50]}...")
                
                # Prepare content section
                text_section = ""
                if item.content:
                    # Truncate to avoid excessive tokens
                    content_preview = item.content[:2000]
                    text_section = f"\nContent Preview:\n{content_preview}"
                
                # Format prompt
                prompt = SCORING_PROMPT.format(
                    title=item.title,
                    score=item.score or 0,
                    comments=item.comments or 0,
                    text_section=text_section
                )
                
                logger.debug(f"[AIScorer] Calling AIClient.complete for item {idx}/{total}")
                # Call AI with retry
                response = await self.ai_client.complete(
                    system="You are an expert content curator who evaluates technical news importance.",
                    user=prompt,
                    temperature=0.3,
                    max_tokens=200
                )
                logger.debug(f"[AICcorer] Got response for item {idx}/{total}: {response[:100]}...")
                
                # Parse JSON response
                try:
                    result = json.loads(response)
                    
                    # Validate required fields
                    if 'score' not in result:
                        raise ValueError("Missing 'score' field in AI response")
                    
                    # Apply scores to item
                    item.ai_score = float(result['score'])
                    item.ai_reason = result.get('reason', '')
                    item.ai_summary = result.get('summary', '')
                    item.ai_tags = result.get('tags', [])
                    
                    logger.info(f"[AIScorer]   → Score: {item.ai_score:.1f}/10")
                    
                except (json.JSONDecodeError, KeyError, ValueError) as e:
                    logger.warning(f"Failed to parse AI response for '{item.title}': {e}")
                    # Fallback: use original platform score normalized to 0-10
                    item.ai_score = min((item.score or 0) / 100.0 * 10, 10.0)
                    item.ai_reason = "Fallback scoring based on platform metrics"
                
                scored_items.append(item)
                
                # Throttle to respect API rate limits
                throttle = self.config.get('throttle_sec', 0)
                if throttle > 0:
                    await asyncio.sleep(throttle)
            
            except asyncio.CancelledError:
                # Task was cancelled (e.g. Ctrl+C or timeout).
                # Save this item with fallback score, then stop the loop cleanly.
                logger.warning(f"Scoring cancelled at item {idx}/{total}: '{item.title[:50]}'")
                item.ai_score = min((item.score or 0) / 100.0 * 10, 10.0)
                item.ai_reason = "Scoring interrupted"
                scored_items.append(item)
                # Add remaining unscored items with fallback scores
                for remaining in items[idx:]:
                    remaining.ai_score = min((remaining.score or 0) / 100.0 * 10, 10.0)
                    remaining.ai_reason = "Scoring interrupted"
                    scored_items.append(remaining)
                raise  # Re-raise so the caller knows we were cancelled
            except Exception as e:
                logger.error(f"Error scoring item '{item.title}': {e}", exc_info=True)
                # Fallback scoring — continue to next item
                item.ai_score = min((item.score or 0) / 100.0 * 10, 10.0)
                item.ai_reason = f"Error during AI scoring: {str(e)}"
                scored_items.append(item)
        
        logger.info(f"[AIScorer] Done scoring {len(scored_items)} items")
        # Apply weighted scoring and sort
        scored_items = self._apply_weighted_scoring(scored_items)
        
        return scored_items
    
    def _apply_weighted_scoring(self, items: List[ContentItem]) -> List[ContentItem]:
        """
        Apply configurable weights to calculate final composite score.
        
        Combines:
        - Platform ranking (normalized to 0-10)
        - Appearance frequency across sources
        - Recency (how recent the item is)
        
        Inspired by TrendRadar's weight algorithm (v2.4.0).
        
        Args:
            items: Scored items to re-rank
            
        Returns:
            Items sorted by weighted composite score
        """
        from datetime import datetime, timezone
        
        now = datetime.now(timezone.utc)
        
        for item in items:
            # Normalize platform rank to 0-10 (lower rank = higher score)
            # Assuming rank 1 = best, rank 100 = worst
            rank_score = max(0, 10 - (item.rank or 50) / 5.0)
            
            # Frequency score (appearances across sources, normalized)
            # Assuming max 10 appearances
            freq_score = min((item.appearances or 1) / 10.0 * 10, 10.0)
            
            # Recency score (hours since published, decay function)
            if item.published_at:
                hours_old = (now - item.published_at).total_seconds() / 3600
                # Exponential decay: fresh items get high scores
                recency_score = 10.0 * (0.95 ** hours_old)
            else:
                recency_score = 5.0  # Default middle score
            
            # Calculate weighted composite score
            ai_base = item.ai_score or 5.0
            
            # Combine AI score with weighted factors
            composite = (
                ai_base * 0.5 +  # AI analysis (50%)
                rank_score * self.weight_rank * 0.3 +  # Rank (weighted)
                freq_score * self.weight_frequency * 0.3 +  # Frequency (weighted)
                recency_score * self.weight_recency * 0.3  # Recency (weighted)
            )
            
            # Store both scores
            item.composite_score = min(composite, 10.0)
            item.weight_details = {
                'rank_score': rank_score,
                'freq_score': freq_score,
                'recency_score': recency_score,
                'weights': {
                    'rank': self.weight_rank,
                    'frequency': self.weight_frequency,
                    'recency': self.weight_recency
                }
            }
        
        # Sort by composite score descending
        items.sort(key=lambda x: x.composite_score or 0, reverse=True)
        
        logger.info(
            f"Applied weighted scoring: "
            f"rank={self.weight_rank:.2f}, "
            f"freq={self.weight_frequency:.2f}, "
            f"recency={self.weight_recency:.2f}"
        )
        
        return items
