"""Comment collector for gathering and summarizing community discussions.

Collects comments from:
- Hacker News
- Reddit
- Twitter/X (replies)

And generates concise summaries of community sentiment and key points.
"""

from __future__ import annotations

import asyncio
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field

from ..models import ContentItem
from ..ai.client import AIClient


@dataclass
class CommentSummary:
    """Summarized comment thread."""
    source: str
    url: str
    total_comments: int
    top_score: int
    summary_en: str = ""
    summary_zh: str = ""
    key_points: List[str] = field(default_factory=list)
    sentiment: str = "neutral"  # positive, negative, neutral, mixed


class CommentCollector:
    """Collect and summarize comments from various sources."""

    def __init__(self, ai_client: AIClient, max_comments_per_thread: int = 50):
        """Initialize comment collector.

        Args:
            ai_client: AI client for summarization
            max_comments_per_thread: Max comments to fetch per thread
        """
        self.ai_client = ai_client
        self.max_comments = max_comments_per_thread

    async def collect_hn_comments(self, hn_id: str) -> Optional[CommentSummary]:
        """Collect and summarize Hacker News comments.

        Args:
            hn_id: Hacker News item ID

        Returns:
            CommentSummary or None if failed
        """
        try:
            from ..utils.http_client import HTTPClient

            async with HTTPClient(timeout=10) as http_client:
                url = f"https://hacker-news.firebaseio.com/v0/item/{hn_id}.json"

                response = await http_client.get(url)
                if response.status_code != 200:
                    return None

                item_data = response.json()
                kids = item_data.get("kids", [])

                if not kids:
                    return CommentSummary(
                        source="Hacker News",
                        url=f"https://news.ycombinator.com/item?id={hn_id}",
                        total_comments=0,
                        top_score=item_data.get("score", 0),
                    )

                comments = []
                for kid_id in kids[:self.max_comments]:
                    try:
                        comment_url = f"https://hacker-news.firebaseio.com/v0/item/{kid_id}.json"
                        comment_response = await http_client.get(comment_url)

                        if comment_response.status_code == 200:
                            comment_data = comment_response.json()
                            if comment_data.get("text") and not comment_data.get("deleted"):
                                comments.append({
                                    "text": comment_data["text"],
                                    "score": comment_data.get("score", 0),
                                    "author": comment_data.get("by", "anonymous"),
                                })
                    except:
                        continue

                if not comments:
                    return None

                comments.sort(key=lambda x: x["score"], reverse=True)
                top_comments = comments[:20]

                summary = await self._summarize_comments(top_comments, "Hacker News")
                summary.url = f"https://news.ycombinator.com/item?id={hn_id}"
                summary.total_comments = len(kids)
                summary.top_score = item_data.get("score", 0)

                return summary

        except Exception as e:
            print(f"Error collecting HN comments: {e}")
            return None

    async def collect_reddit_comments(self, post_id: str, subreddit: str) -> Optional[CommentSummary]:
        """Collect and summarize Reddit comments.

        Args:
            post_id: Reddit post ID
            subreddit: Subreddit name

        Returns:
            CommentSummary or None if failed
        """
        try:
            from ..utils.http_client import HTTPClient

            async with HTTPClient(timeout=10) as http_client:
                url = f"https://www.reddit.com/r/{subreddit}/comments/{post_id}.json"

                headers = {"User-Agent": "NewsRader/1.0"}
                response = await http_client.get(url, headers=headers)

                if response.status_code != 200:
                    return None

                data = response.json()
                if not data or len(data) < 2:
                    return None

                comments_data = data[1].get("data", {}).get("children", [])
                comments = []

                for child in comments_data[:self.max_comments]:
                    comment = child.get("data", {})
                    if comment.get("body") and not comment.get("removed"):
                        comments.append({
                            "text": comment["body"],
                            "score": comment.get("score", 0),
                            "author": comment.get("author", "[deleted]"),
                        })

                if not comments:
                    return None

                comments.sort(key=lambda x: x["score"], reverse=True)
                top_comments = comments[:20]

                summary = await self._summarize_comments(top_comments, "Reddit")
                summary.url = f"https://www.reddit.com/r/{subreddit}/comments/{post_id}"
                summary.total_comments = len(comments_data)
                summary.top_score = data[0].get("data", {}).get("score", 0)

                return summary

        except Exception as e:
            print(f"Error collecting Reddit comments: {e}")
            return None

    async def _summarize_comments(self, comments: List[Dict], source: str) -> CommentSummary:
        """Summarize comments using AI.

        Args:
            comments: List of comment dicts with text, score, author
            source: Source name (Hacker News, Reddit, etc.)

        Returns:
            CommentSummary with AI-generated summary
        """
        # Build comment text for AI
        comment_texts = []
        for i, comment in enumerate(comments[:15]):  # Limit to top 15 for AI
            comment_texts.append(
                f"[{i+1}] (Score: {comment['score']}) by {comment['author']}:\n"
                f"{comment['text'][:300]}"
            )

        all_comments = "\n\n".join(comment_texts)

        # AI summarization prompt
        system_prompt = """You are an expert at summarizing online discussions.

Analyze the comments and provide:
1. A concise summary (2-3 sentences) of the main discussion points
2. Key takeaways (3-5 bullet points)
3. Overall sentiment (positive/negative/neutral/mixed)

Provide both English and Chinese versions.
Respond in JSON format:
{
  "summary_en": "English summary...",
  "summary_zh": "Chinese summary...",
  "key_points": ["Point 1", "Point 2", "Point 3"],
  "sentiment": "positive|negative|neutral|mixed"
}"""

        user_prompt = f"""Source: {source}

Comments (sorted by score):
{all_comments}

Summarize the community discussion."""

        try:
            response = await self.ai_client.complete(
                system=system_prompt,
                user=user_prompt,
            )

            import json
            result = json.loads(response)

            return CommentSummary(
                source=source,
                url="",  # Will be set by caller
                total_comments=0,  # Will be set by caller
                top_score=0,  # Will be set by caller
                summary_en=result.get("summary_en", ""),
                summary_zh=result.get("summary_zh", ""),
                key_points=result.get("key_points", []),
                sentiment=result.get("sentiment", "neutral"),
            )

        except Exception as e:
            print(f"Error summarizing comments with AI: {e}")
            # Fallback: simple extraction
            return CommentSummary(
                source=source,
                url="",
                total_comments=0,
                top_score=0,
                summary_en=f"Top comments discuss this topic. See {len(comments)} comments for details.",
                summary_zh=f"热门评论讨论了这个话题。查看 {len(comments)} 条评论了解详情。",
                key_points=[f"{len(comments)} comments collected"],
                sentiment="neutral",
            )

    async def enrich_item_with_comments(self, item: ContentItem) -> ContentItem:
        """Enrich a content item with comment summaries.

        Args:
            item: Content item to enrich

        Returns:
            Enriched item with comment metadata
        """
        comment_summary = None

        # Check source type and extract ID
        if item.source_type.value == "hackernews":
            # Extract HN ID from URL or metadata
            hn_id = item.metadata.get("hn_id")
            if hn_id:
                comment_summary = await self.collect_hn_comments(hn_id)

        elif item.source_type.value == "reddit":
            # Extract Reddit info from metadata
            post_id = item.metadata.get("post_id")
            subreddit = item.metadata.get("subreddit")
            if post_id and subreddit:
                comment_summary = await self.collect_reddit_comments(post_id, subreddit)

        # Add comment summary to item metadata
        if comment_summary:
            item.metadata["comment_summary"] = {
                "total_comments": comment_summary.total_comments,
                "top_score": comment_summary.top_score,
                "summary_en": comment_summary.summary_en,
                "summary_zh": comment_summary.summary_zh,
                "key_points": comment_summary.key_points,
                "sentiment": comment_summary.sentiment,
                "url": comment_summary.url,
            }

        return item
