"""RSS feed generator for NewsRader."""

import logging
from datetime import datetime, timezone
from typing import List, Optional
from xml.etree.ElementTree import Element, SubElement, tostring
from xml.dom.minidom import parseString

from src.models import ContentItem

logger = logging.getLogger(__name__)


class RSSGenerator:
    """Generate RSS 2.0 feeds from news items."""

    def __init__(
        self,
        title: str = "NewsRader Daily Briefing",
        description: str = "AI-powered news aggregation and analysis",
        link: str = "https://github.com/yourusername/NewsRader",
    ):
        """
        Initialize RSS generator.

        Args:
            title: Feed title
            description: Feed description
            link: Feed link URL
        """
        self.title = title
        self.description = description
        self.link = link

    def generate_feed(
        self,
        items: List[ContentItem],
        date: Optional[datetime] = None,
        language: str = "en",
        max_items: int = 50,
    ) -> str:
        """
        Generate RSS 2.0 feed XML.

        Args:
            items: List of content items to include
            date: Feed build date (defaults to now)
            language: Language code ('en' or 'zh')
            max_items: Maximum number of items in feed

        Returns:
            RSS feed as XML string
        """
        if date is None:
            date = datetime.now(timezone.utc)

        # Limit items
        feed_items = items[:max_items]

        # Create root element
        rss = Element("rss", version="2.0")
        
        # Add namespaces
        rss.set("xmlns:atom", "http://www.w3.org/2005/Atom")
        rss.set("xmlns:newsrader", "https://github.com/yourusername/NewsRader")

        # Channel element
        channel = SubElement(rss, "channel")

        # Channel metadata
        self._add_element(channel, "title", self.title)
        self._add_element(channel, "link", self.link)
        self._add_element(channel, "description", self.description)
        self._add_element(
            channel, "language", "en" if language == "en" else "zh-cn"
        )
        self._add_element(
            channel, "lastBuildDate", self._format_rfc822(date)
        )
        self._add_element(
            channel, "pubDate", self._format_rfc822(date)
        )

        # Add self link
        atom_link = SubElement(channel, "{http://www.w3.org/2005/Atom}link")
        atom_link.set("href", self.link + "/feed.xml")
        atom_link.set("rel", "self")
        atom_link.set("type", "application/rss+xml")

        # Add items
        for item in feed_items:
            item_element = self._create_item(item, language)
            channel.append(item_element)

        # Pretty print XML
        rough_string = tostring(rss, encoding="unicode")
        dom = parseString(rough_string)
        pretty_xml = dom.toprettyxml(indent="  ", encoding=None)

        # Remove XML declaration if present (optional)
        if pretty_xml.startswith("<?xml"):
            pretty_xml = pretty_xml.split("\n", 1)[1]

        return pretty_xml.strip()

    def _create_item(self, item: ContentItem, language: str) -> Element:
        """Create RSS item element."""
        item_elem = Element("item")

        # Title
        self._add_element(item_elem, "title", item.title)

        # Link
        self._add_element(item_elem, "link", str(item.url))

        # GUID (unique identifier)
        guid = SubElement(item_elem, "guid", isPermaLink="true")
        guid.text = str(item.url)

        # Description (use AI summary if available, otherwise content preview)
        description = item.ai_summary or ""
        if not description and item.content:
            # Truncate content for description
            description = item.content[:500] + "..."
        
        if description:
            self._add_cdata_element(item_elem, "description", description)

        # Author (if available)
        if item.author:
            self._add_element(item_elem, "author", item.author)

        # Publication date
        pub_date = item.published_at
        if isinstance(pub_date, datetime):
            self._add_element(
                item_elem, "pubDate", self._format_rfc822(pub_date)
            )

        # Category/Tags
        if item.ai_tags:
            for tag in item.ai_tags[:5]:  # Limit to 5 tags
                self._add_element(item_elem, "category", tag)

        # Score in comments field (custom extension)
        if item.ai_score:
            comments = SubElement(item_elem, "newsrader:score")
            comments.text = f"{item.ai_score:.1f}/10"

        # Enrichment data (if available)
        enrichment = item.metadata.get("enrichment", {})
        if enrichment:
            whats_new_key = f"whats_new_{language}"
            if enrichment.get(whats_new_key):
                summary_elem = SubElement(item_elem, "newsrader:summary")
                summary_elem.text = enrichment[whats_new_key]

        return item_elem

    def _add_element(self, parent: Element, tag: str, text: str):
        """Add a simple text element."""
        if text:
            elem = SubElement(parent, tag)
            elem.text = text

    def _add_cdata_element(self, parent: Element, tag: str, text: str):
        """Add an element with CDATA section."""
        if text:
            elem = SubElement(parent, tag)
            # Wrap in CDATA to handle special characters
            elem.text = f"<![CDATA[{text}]]>"

    def _format_rfc822(self, dt: datetime) -> str:
        """Format datetime as RFC 822 (required by RSS)."""
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)

        # Format: Mon, 01 Jan 2024 12:00:00 +0000
        days = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
        months = [
            "Jan", "Feb", "Mar", "Apr", "May", "Jun",
            "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"
        ]

        day_name = days[dt.weekday()]
        month_name = months[dt.month - 1]
        
        return (
            f"{day_name}, {dt.day:02d} {month_name} {dt.year:04d} "
            f"{dt.hour:02d}:{dt.minute:02d}:{dt.second:02d} "
            f"{dt.strftime('%z')}"
        )

    def save_feed(
        self,
        items: List[ContentItem],
        filepath: str,
        date: Optional[datetime] = None,
        language: str = "en",
        max_items: int = 50,
    ) -> str:
        """
        Generate and save RSS feed to file.

        Args:
            items: List of content items
            filepath: Output file path
            date: Feed date
            language: Language code
            max_items: Maximum items in feed

        Returns:
            Generated RSS XML content
        """
        rss_xml = self.generate_feed(items, date, language, max_items)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(rss_xml)

        logger.info(f"RSS feed saved to {filepath}")
        return rss_xml

    def generate_atom_feed(
        self,
        items: List[ContentItem],
        date: Optional[datetime] = None,
        language: str = "en",
        max_items: int = 50,
    ) -> str:
        """
        Generate Atom 1.0 feed (alternative to RSS).

        Args:
            items: List of content items
            date: Feed updated date
            language: Language code
            max_items: Maximum items in feed

        Returns:
            Atom feed as XML string
        """
        if date is None:
            date = datetime.now(timezone.utc)

        feed_items = items[:max_items]

        # Create root element with namespaces
        feed = Element("feed", xmlns="http://www.w3.org/2005/Atom")

        # Feed metadata
        self._add_element(feed, "title", self.title)
        self._add_element(feed, "subtitle", self.description)

        # Feed ID
        feed_id = SubElement(feed, "id")
        feed_id.text = self.link

        # Updated date
        self._add_element(
            feed, "updated", date.isoformat() + "Z"
        )

        # Self link
        self_link = SubElement(feed, "link", rel="self")
        self_link.set("href", self.link + "/feed.xml")
        self_link.set("type", "application/atom+xml")

        # Alternate link
        alt_link = SubElement(feed, "link", rel="alternate")
        alt_link.set("href", self.link)
        alt_link.set("type", "text/html")

        # Add entries
        for item in feed_items:
            entry = self._create_atom_entry(item, language)
            feed.append(entry)

        # Pretty print
        rough_string = tostring(feed, encoding="unicode")
        dom = parseString(rough_string)
        pretty_xml = dom.toprettyxml(indent="  ", encoding=None)

        if pretty_xml.startswith("<?xml"):
            pretty_xml = pretty_xml.split("\n", 1)[1]

        return pretty_xml.strip()

    def _create_atom_entry(
        self, item: ContentItem, language: str
    ) -> Element:
        """Create Atom entry element."""
        entry = Element("entry")

        # Title
        self._add_element(entry, "title", item.title)

        # Link
        link = SubElement(entry, "link")
        link.set("href", str(item.url))
        link.set("rel", "alternate")
        link.set("type", "text/html")

        # ID
        entry_id = SubElement(entry, "id")
        entry_id.text = str(item.url)

        # Updated/Published
        pub_date = item.published_at
        if isinstance(pub_date, datetime):
            if pub_date.tzinfo is None:
                pub_date = pub_date.replace(tzinfo=timezone.utc)
            self._add_element(
                entry, "updated", pub_date.isoformat() + "Z"
            )
            self._add_element(
                entry, "published", pub_date.isoformat() + "Z"
            )

        # Summary/Content
        description = item.ai_summary or ""
        if not description and item.content:
            description = item.content[:500] + "..."
        
        if description:
            self._add_cdata_element(entry, "summary", description)

        # Author
        if item.author:
            author = SubElement(entry, "author")
            self._add_element(author, "name", item.author)

        # Categories (tags)
        if item.ai_tags:
            for tag in item.ai_tags[:5]:
                category = SubElement(entry, "category")
                category.set("term", tag)

        return entry
