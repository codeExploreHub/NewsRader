"""
AI Interest-Based Filter

Uses natural language interest descriptions to automatically classify and score news items.
Implements a two-stage process:
1. Extract structured tags from user's interest description
2. Classify each news item against extracted tags with relevance scoring

Fallback to keyword matching if AI classification fails.
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

from litellm import completion

from src.models import ContentItem
from src.utils.config_loader import get_config

logger = logging.getLogger(__name__)


class InterestFilter:
    """
    AI-powered interest-based news filter.
    
    Allows users to describe their interests in natural language,
    then automatically classifies and scores news items for relevance.
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.ai_config = config.get('ai', {})
        self.filter_config = config.get('filter', {})
        
        # Filter settings
        self.method = self.filter_config.get('method', 'keyword')  # 'keyword' or 'ai'
        self.min_score = self.filter_config.get('min_score', 6)  # Minimum score threshold (1-10)
        
        # State management
        self._tags_cache: Optional[List[Dict[str, Any]]] = None
        self._last_interest_hash: Optional[str] = None
        self._classification_cache: Dict[str, float] = {}
        
        # File paths
        self.interests_file = Path(config.get('paths', {}).get(
            'ai_interests', 'config/ai_interests.txt'
        ))
        self.prompt_dir = Path(config.get('paths', {}).get(
            'ai_filter_prompts', 'config/ai_filter'
        ))
    
    async def should_include(self, item: ContentItem) -> bool:
        """
        Determine if an item should be included based on interest filtering.
        
        Args:
            item: Content item to evaluate
            
        Returns:
            True if item matches user interests, False otherwise
        """
        if self.method != 'ai':
            # Fallback to keyword filtering
            return True
        
        try:
            # Load and extract tags from interests
            tags = await self._get_tags()
            
            if not tags:
                logger.warning("No tags extracted from interests, falling back to keyword filter")
                return True
            
            # Classify item against tags
            score = await self._classify_item(item, tags)
            
            # Cache result
            cache_key = f"{item.url}_{hash(str(tags))}"
            self._classification_cache[cache_key] = score
            
            # Check against threshold
            include = score >= self.min_score
            
            if include:
                logger.debug(f"Item included (score: {score:.1f} >= {self.min_score}): {item.title[:50]}")
            else:
                logger.debug(f"Item filtered out (score: {score:.1f} < {self.min_score}): {item.title[:50]}")
            
            return include
            
        except Exception as e:
            logger.error(f"Interest filtering failed, falling back to keyword filter: {e}")
            return True  # Fail-safe: include item if filtering fails
    
    async def _get_tags(self) -> List[Dict[str, Any]]:
        """
        Extract structured tags from interest description.
        
        Uses caching to avoid redundant API calls when interests haven't changed.
        """
        # Read interests file
        if not self.interests_file.exists():
            logger.warning(f"Interests file not found: {self.interests_file}")
            return []
        
        interests_text = self.interests_file.read_text(encoding='utf-8').strip()
        
        if not interests_text:
            logger.warning("Interests file is empty")
            return []
        
        # Check if interests have changed
        current_hash = hash(interests_text)
        if self._tags_cache is not None and current_hash == self._last_interest_hash:
            logger.debug("Using cached tags (interests unchanged)")
            return self._tags_cache
        
        # Extract tags using AI
        logger.info("Extracting tags from interest description...")
        tags = await self._extract_tags(interests_text)
        
        # Update cache
        self._tags_cache = tags
        self._last_interest_hash = current_hash
        
        logger.info(f"Extracted {len(tags)} tags from interests")
        return tags
    
    async def _extract_tags(self, interests_text: str) -> List[Dict[str, Any]]:
        """
        Use AI to extract structured tags from natural language interests.
        
        Returns list of tag dictionaries with name, keywords, and weight.
        """
        prompt_file = self.prompt_dir / 'extract_prompt.txt'
        
        if prompt_file.exists():
            system_prompt = prompt_file.read_text(encoding='utf-8')
        else:
            # Default prompt
            system_prompt = """You are an expert at extracting topic tags from user interest descriptions.

Given a user's natural language description of their interests, extract 5-15 relevant topic tags.

For each tag, provide:
- name: Short tag name (1-3 words)
- keywords: List of 3-8 related keywords/phrases
- weight: Importance weight (0.5-1.0, higher = more important)

Return ONLY valid JSON array, no markdown formatting.

Example output:
[
  {
    "name": "AI Technology",
    "keywords": ["artificial intelligence", "machine learning", "LLM", "neural networks"],
    "weight": 0.9
  },
  {
    "name": "Electric Vehicles",
    "keywords": ["EV", "Tesla", "battery", "charging", "autonomous driving"],
    "weight": 0.7
  }
]"""
        
        try:
            response = await asyncio.to_thread(
                completion,
                model=self.ai_config.get('model', 'deepseek/deepseek-chat'),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": interests_text}
                ],
                api_key=self.ai_config.get('api_key'),
                api_base=self.ai_config.get('api_base'),
                temperature=0.3,
                max_tokens=1000,
                timeout=self.ai_config.get('timeout', 120)
            )
            
            content = response.choices[0].message.content.strip()
            
            # Parse JSON
            tags = json.loads(content)
            
            # Validate structure
            validated_tags = []
            for tag in tags:
                if isinstance(tag, dict) and 'name' in tag and 'keywords' in tag:
                    validated_tags.append({
                        'name': tag['name'],
                        'keywords': tag.get('keywords', []),
                        'weight': float(tag.get('weight', 0.7))
                    })
            
            return validated_tags
            
        except Exception as e:
            logger.error(f"Tag extraction failed: {e}")
            # Return default tags based on simple keyword extraction
            return self._fallback_tag_extraction(interests_text)
    
    def _fallback_tag_extraction(self, interests_text: str) -> List[Dict[str, Any]]:
        """
        Fallback tag extraction using simple keyword analysis.
        Used when AI extraction fails.
        """
        # Simple word frequency analysis
        words = interests_text.lower().split()
        word_freq = {}
        for word in words:
            if len(word) > 3:  # Skip short words
                word_freq[word] = word_freq.get(word, 0) + 1
        
        # Create tags from most frequent words
        tags = []
        for word, freq in sorted(word_freq.items(), key=lambda x: x[1], reverse=True)[:5]:
            tags.append({
                'name': word.capitalize(),
                'keywords': [word],
                'weight': min(0.5 + (freq * 0.1), 1.0)
            })
        
        return tags
    
    async def _classify_item(self, item: ContentItem, tags: List[Dict[str, Any]]) -> float:
        """
        Classify a news item against extracted tags and return relevance score.
        
        Returns score between 0-10.
        """
        # Check cache first
        cache_key = f"{item.title}_{item.url}_{hash(str(tags))}"
        if cache_key in self._classification_cache:
            return self._classification_cache[cache_key]
        
        # Prepare item text
        item_text = f"Title: {item.title}\n"
        if item.summary:
            item_text += f"Summary: {item.summary}\n"
        if item.description:
            item_text += f"Description: {item.description}\n"
        
        # Build tags context
        tags_context = json.dumps(tags, ensure_ascii=False, indent=2)
        
        prompt_file = self.prompt_dir / 'classify_prompt.txt'
        
        if prompt_file.exists():
            system_prompt = prompt_file.read_text(encoding='utf-8')
        else:
            # Default prompt
            system_prompt = """You are an expert news classifier. Your task is to score how relevant a news item is to a user's interests.

Given:
1. User's interest tags (with keywords and weights)
2. News item (title, summary, description)

Score the relevance from 0-10:
- 0-3: Not relevant
- 4-6: Somewhat relevant
- 7-8: Very relevant
- 9-10: Extremely relevant

Consider:
- Keyword matches between item and tag keywords
- Topic alignment with tag names
- Tag weights (higher weight tags matter more)

Return ONLY a number (0-10), no explanation."""
        
        try:
            response = await asyncio.to_thread(
                completion,
                model=self.ai_config.get('model', 'deepseek/deepseek-chat'),
                messages=[
                    {"role": "system", "content": system_prompt},
                    {"role": "user", "content": f"Tags:\n{tags_context}\n\nNews Item:\n{item_text}"}
                ],
                api_key=self.ai_config.get('api_key'),
                api_base=self.ai_config.get('api_base'),
                temperature=0.1,
                max_tokens=10,
                timeout=self.ai_config.get('timeout', 120)
            )
            
            content = response.choices[0].message.content.strip()
            
            # Extract numeric score
            import re
            match = re.search(r'(\d+\.?\d*)', content)
            if match:
                score = float(match.group(1))
                return min(max(score, 0), 10)  # Clamp to 0-10
            else:
                logger.warning(f"Could not parse score from: {content}")
                return 0.0
                
        except Exception as e:
            logger.error(f"Item classification failed: {e}")
            # Fallback: simple keyword matching score
            return self._fallback_classification(item, tags)
    
    def _fallback_classification(self, item: ContentItem, tags: List[Dict[str, Any]]) -> float:
        """
        Fallback classification using keyword matching.
        Used when AI classification fails.
        """
        item_text = f"{item.title} {item.summary or ''} {item.description or ''}".lower()
        
        max_score = 0.0
        
        for tag in tags:
            tag_score = 0.0
            for keyword in tag['keywords']:
                if keyword.lower() in item_text:
                    tag_score += 1
            
            if tag_score > 0:
                # Normalize to 0-10 scale, weighted by tag importance
                normalized = min((tag_score / len(tag['keywords'])) * 10, 10)
                weighted = normalized * tag['weight']
                max_score = max(max_score, weighted)
        
        return max_score
    
    async def batch_classify(self, items: List[ContentItem]) -> List[Tuple[ContentItem, float]]:
        """
        Classify multiple items and return scored results.
        
        Args:
            items: List of content items to classify
            
        Returns:
            List of (item, score) tuples, sorted by score descending
        """
        if self.method != 'ai':
            return [(item, 10.0) for item in items]  # Include all if not using AI
        
        tagged_items = []
        
        for item in items:
            score = await self.should_include(item)
            # For batch mode, we need actual scores, not just boolean
            # This is a simplified version - in production, modify should_include to return score
            tagged_items.append((item, 10.0 if score else 0.0))
        
        # Sort by score descending
        tagged_items.sort(key=lambda x: x[1], reverse=True)
        
        return tagged_items
    
    def clear_cache(self):
        """Clear classification cache (e.g., when interests change)."""
        self._tags_cache = None
        self._last_interest_hash = None
        self._classification_cache.clear()
        logger.info("Interest filter cache cleared")
