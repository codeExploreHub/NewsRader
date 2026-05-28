"""Markdown report generator for NewsRader."""

import logging
from datetime import datetime
from typing import List, Optional

from src.models import ContentItem

logger = logging.getLogger(__name__)


class MarkdownGenerator:
    """Generate Markdown-formatted news reports."""

    def __init__(self, title: str = "NewsRader Daily Briefing"):
        """
        Initialize Markdown generator.

        Args:
            title: Report title
        """
        self.title = title

    def generate_report(
        self,
        items: List[ContentItem],
        date: Optional[datetime] = None,
        language: str = "en",
        include_stats: bool = True,
    ) -> str:
        """
        Generate a complete Markdown report.

        Args:
            items: List of content items to include
            date: Report date (defaults to now)
            language: Language code ('en', 'zh', or 'bilingual')
            include_stats: Whether to include statistics section

        Returns:
            Complete Markdown report as string
        """
        if date is None:
            date = datetime.now()

        sections = []

        # Header
        sections.append(self._generate_header(date, language))

        # Statistics (optional)
        if include_stats:
            sections.append(self._generate_stats(items))

        # Table of Contents
        sections.append(self._generate_toc(items))

        # Content Items
        sections.append(self._generate_items(items, language))

        # Footer
        sections.append(self._generate_footer(date))

        return "\n\n".join(sections)

    def _generate_header(self, date: datetime, language: str) -> str:
        """Generate report header."""
        date_str = date.strftime("%Y-%m-%d")
        
        if language == "zh":
            header = f"# {self.title}\n\n"
            header += f"**日期**: {date_str}\n\n"
            header += f"> AI-powered news aggregation and analysis\n\n"
        else:
            header = f"# {self.title}\n\n"
            header += f"**Date**: {date_str}\n\n"
            header += f"> AI-powered news aggregation and analysis\n\n"

        return header

    def _generate_stats(self, items: List[ContentItem]) -> str:
        """Generate statistics section."""
        total_items = len(items)
        
        if not items:
            return "## 📊 Statistics\n\nNo items to display.\n"

        # Calculate score distribution
        high_priority = sum(1 for item in items if (item.ai_score or 0) >= 8)
        medium_priority = sum(
            1 for item in items if 5 <= (item.ai_score or 0) < 8
        )
        low_priority = sum(1 for item in items if (item.ai_score or 0) < 5)

        # Source distribution
        sources = {}
        for item in items:
            source = item.source_type.value
            sources[source] = sources.get(source, 0) + 1

        stats = "## 📊 Statistics\n\n"
        stats += f"- **Total Items**: {total_items}\n"
        stats += f"- **High Priority (≥8)**: {high_priority}\n"
        stats += f"- **Medium Priority (5-7)**: {medium_priority}\n"
        stats += f"- **Low Priority (<5)**: {low_priority}\n\n"

        if sources:
            stats += "**Sources**:\n"
            for source, count in sorted(sources.items(), key=lambda x: x[1], reverse=True):
                stats += f"- {source}: {count}\n"

        return stats

    def _generate_toc(self, items: List[ContentItem]) -> str:
        """Generate table of contents."""
        if not items:
            return ""

        toc = "## 📑 Table of Contents\n\n"
        
        for idx, item in enumerate(items, 1):
            # Truncate long titles
            title = item.title[:60] + "..." if len(item.title) > 60 else item.title
            
            # Add score indicator
            score_indicator = ""
            if item.ai_score:
                if item.ai_score >= 8:
                    score_indicator = " 🔥"
                elif item.ai_score >= 6:
                    score_indicator = " ⭐"
            
            toc += f"{idx}. [{title}](#item-{idx}){score_indicator}\n"

        return toc

    def _generate_items(self, items: List[ContentItem], language: str) -> str:
        """Generate content items section."""
        if not items:
            return "## 📰 News Items\n\nNo items available.\n"

        section = "## 📰 News Items\n\n"
        section += "---\n\n"

        for idx, item in enumerate(items, 1):
            section += self._format_item(item, idx, language)
            section += "\n---\n\n"

        return section

    def _format_item(
        self, item: ContentItem, index: int, language: str
    ) -> str:
        """Format a single news item."""
        formatted = f'<a id="item-{index}"></a>\n\n'
        
        # Title with link and score
        score_str = f" ⭐ {item.ai_score:.1f}/10" if item.ai_score else ""
        formatted += f"### {index}. [{item.title}]({item.url}){score_str}\n\n"

        # Metadata line
        meta_parts = [
            f"**Source**: {item.source_type.value}",
            f"**Published**: {self._format_date(item.published_at)}",
        ]
        
        if item.author:
            meta_parts.append(f"**Author**: {item.author}")
        
        if item.comments and item.comments > 0:
            meta_parts.append(f"**Comments**: {item.comments}")

        formatted += " · ".join(meta_parts) + "\n\n"

        # AI Summary based on language preference
        if language == "bilingual":
            # Bilingual mode: show both English and Chinese
            summary_en = item.metadata.get("detailed_summary_en") or item.ai_summary or ""
            summary_zh = item.metadata.get("detailed_summary_zh") or ""
            
            if summary_en:
                formatted += f"**Summary (EN)**:\n\n{summary_en}\n\n"
            if summary_zh:
                formatted += f"**Summary (中文)**:\n\n{summary_zh}\n\n"
        elif language == "zh":
            # Chinese only
            summary = item.metadata.get("detailed_summary_zh") or item.ai_summary or ""
            formatted += f"**Summary**:\n\n{summary}\n\n"
        else:  # English
            summary = item.metadata.get("detailed_summary_en") or item.ai_summary or ""
            formatted += f"**Summary**:\n\n{summary}\n\n"

        # Enrichment data (if available)
        enrichment = item.metadata.get("enrichment", {})
        if enrichment:
            formatted += self._format_enrichment(enrichment, language)

        # Tags
        if item.ai_tags:
            tags_str = " ".join([f"`#{tag}`" for tag in item.ai_tags])
            formatted += f"**Tags**: {tags_str}\n\n"

        # Reason for score
        if item.ai_reason:
            formatted += f"**Why Important**: {item.ai_reason}\n\n"

        return formatted

    def _format_enrichment(self, enrichment: dict, language: str) -> str:
        """Format bilingual enrichment data."""
        formatted = ""

        if language == "bilingual":
            # Bilingual mode: show both English and Chinese
            # What's New
            if enrichment.get("whats_new_en"):
                formatted += f"**What's New (EN)**:\n\n{enrichment['whats_new_en']}\n\n"
            if enrichment.get("whats_new_zh"):
                formatted += f"**What's New (中文)**:\n\n{enrichment['whats_new_zh']}\n\n"

            # Why It Matters
            if enrichment.get("why_it_matters_en"):
                formatted += f"**Why It Matters (EN)**:\n\n{enrichment['why_it_matters_en']}\n\n"
            if enrichment.get("why_it_matters_zh"):
                formatted += f"**Why It Matters (中文)**:\n\n{enrichment['why_it_matters_zh']}\n\n"

            # Key Details
            if enrichment.get("key_details_en"):
                formatted += f"**Key Details (EN)**:\n\n{enrichment['key_details_en']}\n\n"
            if enrichment.get("key_details_zh"):
                formatted += f"**Key Details (中文)**:\n\n{enrichment['key_details_zh']}\n\n"

            # Background
            if enrichment.get("background_en"):
                formatted += f"**Background (EN)**:\n\n{enrichment['background_en']}\n\n"
            if enrichment.get("background_zh"):
                formatted += f"**Background (中文)**:\n\n{enrichment['background_zh']}\n\n"
        else:
            # Single language mode
            # What's New
            whats_new_key = f"whats_new_{language}"
            if enrichment.get(whats_new_key):
                formatted += f"**What's New**:\n\n{enrichment[whats_new_key]}\n\n"

            # Why It Matters
            why_matters_key = f"why_it_matters_{language}"
            if enrichment.get(why_matters_key):
                formatted += f"**Why It Matters**:\n\n{enrichment[why_matters_key]}\n\n"

            # Key Details
            details_key = f"key_details_{language}"
            if enrichment.get(details_key):
                formatted += f"**Key Details**:\n\n{enrichment[details_key]}\n\n"

            # Background
            background_key = f"background_{language}"
            if enrichment.get(background_key):
                formatted += f"**Background**:\n\n{enrichment[background_key]}\n\n"

        return formatted

    def _generate_footer(self, date: datetime) -> str:
        """Generate report footer."""
        footer = "---\n\n"
        footer += f"*Generated by NewsRader on {date.strftime('%Y-%m-%d %H:%M:%S')}*\n\n"
        footer += "> This report was automatically generated using AI-powered analysis. "
        footer += "Scores and summaries are provided for informational purposes.\n"

        return footer

    def _format_date(self, dt: datetime) -> str:
        """Format datetime for display."""
        if isinstance(dt, datetime):
            return dt.strftime("%Y-%m-%d %H:%M")
        return str(dt)

    def save_report(
        self,
        items: List[ContentItem],
        filepath: str,
        date: Optional[datetime] = None,
        language: str = "en",
    ) -> str:
        """
        Generate and save report to file.

        Args:
            items: List of content items
            filepath: Output file path
            date: Report date
            language: Language code

        Returns:
            Generated report content
        """
        report = self.generate_report(items, date, language)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(report)

        logger.info(f"Markdown report saved to {filepath}")
        return report
