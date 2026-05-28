"""Quality scoring and ranking enhancement pipeline.

This module provides multi-factor quality scoring inspired by daily-hot-tracker:
1. Priority source boosting
2. Multi-source merging bonus
3. Recency scoring
4. Engagement-based scoring
5. Final rank score calculation
6. Source capping to prevent dominance
"""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from difflib import SequenceMatcher
from typing import List, Dict, Optional
from urllib.parse import urlparse

from src.models import ContentItem


def normalize_title(title: str) -> str:
    """Normalize title for comparison.

    Args:
        title: Original title

    Returns:
        Normalized lowercase title
    """
    t = (title or "").lower().strip()
    t = re.sub(r"https?://\S+", " ", t)
    t = re.sub(r"[^\w\s\u4e00-\u9fff]", " ", t)
    t = re.sub(r"\s+", " ", t)
    return t


def title_similarity(a: str, b: str) -> float:
    """Calculate title similarity ratio.

    Args:
        a: First title
        b: Second title

    Returns:
        Similarity ratio (0.0-1.0)
    """
    return SequenceMatcher(None, normalize_title(a), normalize_title(b)).ratio()


def apply_quality_score(
    items: List[ContentItem],
    priority_sources: Optional[List[str]] = None,
) -> List[ContentItem]:
    """Apply multi-factor quality scoring to items.

    Scoring factors:
    - Priority source: +3 points
    - Multi-source merge: +5 points
    - Recency (within 24h): +2 points
    - High engagement: +1 point

    Args:
        items: List of content items
        priority_sources: List of priority source names

    Returns:
        Items with quality scores added to metadata
    """
    if priority_sources is None:
        priority_sources = [
            "Hacker News",
            "GitHub Trending",
            "Product Hunt",
            "ArXiv",
        ]

    priority = {s.lower() for s in priority_sources}
    now = datetime.now(timezone.utc)

    for item in items:
        quality = 0.0

        # 1) Priority source bonus
        if item.source_type.value.lower() in priority:
            quality += 3

        # 2) Multi-source merge bonus
        source_count = len(item.metadata.get("merged_sources", []))
        if source_count >= 2:
            quality += 5

        # 3) Recency bonus (within 24 hours)
        if item.published_at and (now - item.published_at) <= timedelta(hours=24):
            quality += 2

        # 4) Engagement bonus
        if item.comments >= 20 or item.score >= 100:
            quality += 1

        # Store quality metrics
        item.metadata["quality_score"] = round(quality, 2)
        item.metadata["final_rank_score"] = round(
            (item.ai_score or 0) * 10 + quality * 10, 2
        )

    return items


def sort_by_final_score(items: List[ContentItem]) -> List[ContentItem]:
    """Sort items by final rank score (descending).

    Args:
        items: List of content items

    Returns:
        Sorted list
    """
    return sorted(
        items,
        key=lambda x: x.metadata.get("final_rank_score", (x.ai_score or 0) * 10),
        reverse=True,
    )


def apply_source_caps(
    items: List[ContentItem],
    caps: Optional[Dict[str, int]] = None,
    min_ai_score: float = 7.0,
) -> List[ContentItem]:
    """Apply source caps to prevent any single source from dominating.

    Args:
        items: Sorted list of items (by score descending)
        caps: Dict mapping source type to max items allowed
        min_ai_score: Minimum AI score for capped sources

    Returns:
        Filtered list respecting source caps
    """
    if caps is None:
        caps = {
            "github": 2,
            "reddit": 3,
            "hackernews": 4,
        }

    selected: List[ContentItem] = []
    source_counts: Dict[str, int] = {}

    for item in items:
        source_type = item.source_type.value.lower()

        # Check if this source has a cap
        if source_type in caps:
            current_count = source_counts.get(source_type, 0)
            max_allowed = caps[source_type]

            # Skip if cap reached
            if current_count >= max_allowed:
                continue

            # For capped sources, require higher AI score
            if (item.ai_score or 0) < min_ai_score:
                continue

            source_counts[source_type] = current_count + 1

        selected.append(item)

    return selected


def filter_by_keywords(
    items: List[ContentItem],
    keywords: List[str],
    max_items: int = 50,
) -> List[ContentItem]:
    """Pre-filter items by keywords before expensive AI processing.

    Args:
        items: All fetched items
        keywords: List of keywords to match (case-insensitive)
        max_items: Maximum items to return after filtering

    Returns:
        Filtered and sorted items
    """
    if not keywords:
        return items[:max_items]

    keywords_lower = [k.lower() for k in keywords]
    filtered = []

    for item in items:
        text = f"{item.title} {item.content or ''}".lower()
        if any(kw in text for kw in keywords_lower):
            filtered.append(item)

    print(f"[KeywordFilter] Filtered {len(items)} → {len(filtered)} items")

    # Sort by platform score and take top N
    filtered.sort(key=lambda x: x.score or 0, reverse=True)
    return filtered[:max_items]


def _fingerprint_item(item: ContentItem) -> str:
    """Create unique fingerprint for deduplication tracking.

    Args:
        item: Content item

    Returns:
        Fingerprint string
    """
    domain = urlparse(str(item.url)).netloc.lower() if item.url else ""
    return f"{normalize_title(item.title)}|{domain}"


def load_sent_history(history_file: str) -> Dict[str, str]:
    """Load sent items history from JSON file.

    Args:
        history_file: Path to history JSON file

    Returns:
        Dict mapping fingerprints to ISO timestamps
    """
    import json
    from pathlib import Path

    p = Path(history_file)
    if not p.exists():
        return {}

    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:
        return {}


def save_sent_history(history_file: str, data: Dict[str, str]) -> None:
    """Save sent items history to JSON file.

    Args:
        history_file: Path to history JSON file
        data: Dict mapping fingerprints to timestamps
    """
    import json
    from pathlib import Path

    p = Path(history_file)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def filter_already_sent(
    items: List[ContentItem],
    history_file: str,
    ttl_days: int = 7,
) -> List[ContentItem]:
    """Filter out items that were already sent in the past TTL days.

    Args:
        items: Candidate items
        history_file: Path to history JSON file
        ttl_days: Time-to-live in days

    Returns:
        Items not recently sent
    """
    history = load_sent_history(history_file)
    now = datetime.now()

    # Clean expired records
    alive: Dict[str, str] = {}
    for fp, dt_str in history.items():
        try:
            dt = datetime.fromisoformat(dt_str)
            if (now - dt).days <= ttl_days:
                alive[fp] = dt_str
        except Exception:
            continue

    # Filter items
    filtered: List[ContentItem] = []
    for item in items:
        fp = _fingerprint_item(item)
        if fp not in alive:
            filtered.append(item)

    # Save cleaned history
    save_sent_history(history_file, alive)

    print(f"[DedupFilter] Removed {len(items) - len(filtered)} previously sent items")
    return filtered


def mark_as_sent(items: List[ContentItem], history_file: str) -> None:
    """Mark items as sent in history file.

    Args:
        items: Items that were sent
        history_file: Path to history JSON file
    """
    history = load_sent_history(history_file)
    now = datetime.now().isoformat()

    for item in items:
        history[_fingerprint_item(item)] = now

    save_sent_history(history_file, history)
