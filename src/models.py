"""Data models for NewsRader using Pydantic"""

from pydantic import BaseModel, Field, HttpUrl
from datetime import datetime
from typing import Optional, List, Dict, Any
from enum import Enum


class SourceType(str, Enum):
    """Supported data source types"""
    RSS = "rss"
    HACKERNEWS = "hackernews"
    REDDIT = "reddit"
    GITHUB = "github"
    TWITTER = "twitter"
    TELEGRAM = "telegram"
    CUSTOM = "custom"


class ContentItem(BaseModel):
    """
    Unified content item model representing a news article, post, or update.
    """
    
    # Identity
    id: str = Field(..., description="Unique identifier in format source:subtype:id")
    source_type: SourceType = Field(..., description="Type of source")
    
    # Basic Info
    title: str = Field(..., description="Title of the content")
    url: HttpUrl = Field(..., description="URL to the content")
    content: Optional[str] = Field(None, description="Full text content or summary")
    author: Optional[str] = Field(None, description="Author or creator name")
    published_at: Optional[datetime] = Field(None, description="Publication timestamp")
    fetched_at: datetime = Field(default_factory=datetime.now, description="Fetch timestamp")
    
    # Engagement metrics
    score: Optional[int] = Field(None, description="Original platform score (upvotes, likes, etc.)")
    comments: Optional[int] = Field(None, description="Number of comments or replies")
    
    # Platform-specific hotness scores (DailyHotApi-inspired)
    platform_score: Optional[float] = Field(None, description="Native platform popularity score (e.g., HN points, Reddit upvotes)")
    platform_score_type: Optional[str] = Field(None, description="Type of platform score: 'points', 'upvotes', 'heat', 'views', etc.")
    
    # Metadata
    metadata: Dict[str, Any] = Field(default_factory=dict, description="Additional metadata")
    
    # AI analysis results (populated during processing)
    ai_score: Optional[float] = Field(None, ge=0, le=10, description="AI importance score 0-10")
    ai_reason: Optional[str] = Field(None, description="Explanation for AI score")
    ai_summary: Optional[str] = Field(None, description="AI-generated summary")
    ai_tags: List[str] = Field(default_factory=list, description="AI-generated topic tags")
    ai_translation: Optional[Dict[str, str]] = Field(None, description="Translations by language code")
    
    # Ranking and scoring metadata (TrendRadar-inspired)
    rank: Optional[int] = Field(None, description="Platform ranking position (1 = best)")
    appearances: Optional[int] = Field(1, description="Number of appearances across sources")
    composite_score: Optional[float] = Field(None, description="Final weighted composite score")
    weight_details: Optional[Dict[str, Any]] = Field(None, description="Detailed breakdown of weighted scoring")
    
    class Config:
        json_encoders = {
            datetime: lambda v: v.isoformat(),
        }
    
    @property
    def composite_score(self) -> float:
        """
        Calculate composite score combining platform and AI scores.
        
        Uses weighted combination:
        - 40% normalized platform score (if available)
        - 60% AI score
        
        Returns:
            Composite score between 0-10, or AI score alone if platform_score unavailable
        """
        if self.platform_score is not None and self.ai_score is not None:
            # Normalize platform score to 0-10 scale
            normalized_platform = self._normalize_platform_score()
            # Weighted combination
            return 0.4 * normalized_platform + 0.6 * self.ai_score
        
        # Fallback to AI score only
        return self.ai_score or 0.0
    
    def _normalize_platform_score(self) -> float:
        """
        Normalize platform score to 0-10 scale based on score type.
        
        Different platforms have different scoring ranges:
        - Hacker News: 0-500+ points → logarithmic scaling
        - Reddit: 0-100k+ upvotes → logarithmic scaling
        - Weibo: 0-10M+ heat index → logarithmic scaling
        
        Returns:
            Normalized score between 0-10
        """
        if self.platform_score is None or self.platform_score <= 0:
            return 0.0
        
        import math
        
        # Logarithmic normalization for better distribution
        # log10(1) = 0, log10(10) = 1, log10(100) = 2, etc.
        log_score = math.log10(self.platform_score + 1)
        
        # Scale to 0-10 range (assuming max realistic score around 10000)
        # log10(10001) ≈ 4, so we multiply by 2.5 to get ~10
        normalized = min(log_score * 2.5, 10.0)
        
        return normalized
    
    @staticmethod
    def generate_id(source_type: str, subtype: str, native_id: str) -> str:
        """
        Generate standardized ID for content item.
        
        Args:
            source_type: Source type string
            subtype: Subtype (e.g., subreddit name, feed name)
            native_id: Original ID from source
            
        Returns:
            Formatted ID string
        """
        return f"{source_type}:{subtype}:{native_id}"


class FetchResult(BaseModel):
    """
    Result from a fetcher operation.
    """
    source_name: str = Field(..., description="Name of the source")
    items: List[ContentItem] = Field(default_factory=list, description="Fetched items")
    error: Optional[str] = Field(None, description="Error message if failed")
    success: bool = Field(True, description="Whether fetch was successful")
    item_count: int = Field(0, description="Number of items fetched")
    
    def __init__(self, **data):
        super().__init__(**data)
        # Auto-calculate item count
        if 'items' in data:
            self.item_count = len(data['items'])


class ProcessingStats(BaseModel):
    """
    Statistics from the processing pipeline.
    """
    total_fetched: int = 0
    after_deduplication: int = 0
    after_keyword_filter: int = 0
    after_ai_scoring: int = 0
    final_count: int = 0
    processing_time_seconds: float = 0.0
    
    def summary(self) -> str:
        """Generate human-readable summary."""
        return (
            f"Processing Summary:\n"
            f"  Total fetched: {self.total_fetched}\n"
            f"  After deduplication: {self.after_deduplication}\n"
            f"  After keyword filter: {self.after_keyword_filter}\n"
            f"  After AI scoring: {self.after_ai_scoring}\n"
            f"  Final count: {self.final_count}\n"
            f"  Processing time: {self.processing_time_seconds:.2f}s"
        )
