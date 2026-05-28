"""HTML report generator for NewsRader."""

import logging
from datetime import datetime
from typing import List, Optional

from src.models import ContentItem

logger = logging.getLogger(__name__)


class HTMLGenerator:
    """Generate HTML-formatted news reports."""

    def __init__(self, title: str = "NewsRader Daily Briefing"):
        """
        Initialize HTML generator.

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
        Generate a complete HTML report.

        Args:
            items: List of content items to include
            date: Report date (defaults to now)
            language: Language code ('en', 'zh', or 'bilingual')
            include_stats: Whether to include statistics section

        Returns:
            Complete HTML report as string
        """
        if date is None:
            date = datetime.now()

        html_parts = []

        # HTML header
        html_parts.append(self._generate_html_head(date))

        # Body start
        html_parts.append("<body>")

        # Header
        html_parts.append(self._generate_header(date, language))

        # Statistics (optional)
        if include_stats:
            html_parts.append(self._generate_stats(items))

        # Content Items
        html_parts.append(self._generate_items(items, language))

        # Footer
        html_parts.append(self._generate_footer(date))

        # Keyboard hints
        html_parts.append(self._generate_keyboard_hints())

        # JavaScript
        html_parts.append(self._generate_javascript())

        # Body and HTML end
        html_parts.append("</body></html>")

        return "\n".join(html_parts)

    def _generate_html_head(self, date: datetime) -> str:
        """Generate HTML head section with CSS."""
        return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{self.title} - {date.strftime('%Y-%m-%d')}</title>
    <style>
        :root {{
            --bg-primary: #f5f5f5;
            --bg-secondary: white;
            --text-primary: #333;
            --text-secondary: #666;
            --border-color: #e9ecef;
            --accent-color: #667eea;
            --shadow: rgba(0, 0, 0, 0.1);
            --hover-shadow: rgba(0, 0, 0, 0.15);
        }}
        
        [data-theme="dark"] {{
            --bg-primary: #1a1a2e;
            --bg-secondary: #16213e;
            --text-primary: #eaeaea;
            --text-secondary: #b0b0b0;
            --border-color: #2a2a4a;
            --accent-color: #7c8cf8;
            --shadow: rgba(0, 0, 0, 0.3);
            --hover-shadow: rgba(0, 0, 0, 0.4);
        }}
        
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, sans-serif;
            line-height: 1.6;
            max-width: 1400px;
            margin: 0 auto;
            padding: 20px;
            background-color: var(--bg-primary);
            color: var(--text-primary);
            transition: background-color 0.3s, color 0.3s;
        }}
        
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
            box-shadow: 0 4px 6px var(--shadow);
        }}
        
        .header h1 {{
            margin: 0 0 10px 0;
            font-size: 2.5em;
        }}
        
        .controls {{
            display: flex;
            gap: 15px;
            margin-top: 15px;
            flex-wrap: wrap;
        }}
        
        .search-box {{
            flex: 1;
            min-width: 250px;
            padding: 10px 15px;
            border: none;
            border-radius: 25px;
            font-size: 1em;
            background: rgba(255, 255, 255, 0.9);
            color: #333;
        }}
        
        .btn {{
            padding: 10px 20px;
            border: none;
            border-radius: 25px;
            cursor: pointer;
            font-size: 0.9em;
            font-weight: bold;
            transition: all 0.2s;
            background: rgba(255, 255, 255, 0.9);
            color: #333;
        }}
        
        .btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 4px 8px var(--shadow);
        }}
        
        .stats {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-bottom: 30px;
        }}
        
        .stat-card {{
            background: var(--bg-secondary);
            padding: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px var(--shadow);
            text-align: center;
        }}
        
        .stat-card h3 {{
            margin: 0 0 10px 0;
            color: var(--accent-color);
            font-size: 2em;
        }}
        
        .item {{
            background: var(--bg-secondary);
            padding: 25px;
            margin-bottom: 20px;
            border-radius: 8px;
            box-shadow: 0 2px 4px var(--shadow);
            transition: transform 0.2s, box-shadow 0.2s;
        }}
        
        .item:hover {{
            transform: translateY(-2px);
            box-shadow: 0 4px 8px var(--hover-shadow);
        }}
        
        .item.hidden {{
            display: none;
        }}
        
        .item-header {{
            border-bottom: 2px solid var(--border-color);
            padding-bottom: 15px;
            margin-bottom: 15px;
        }}
        
        .item-title {{
            font-size: 1.5em;
            margin: 0 0 10px 0;
        }}
        
        .item-title a {{
            color: var(--accent-color);
            text-decoration: none;
        }}
        
        .item-title a:hover {{
            text-decoration: underline;
        }}
        
        .score {{
            display: inline-block;
            padding: 5px 12px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 0.9em;
        }}
        
        .score-high {{
            background: #ff6b6b;
            color: white;
        }}
        
        .score-medium {{
            background: #ffd93d;
            color: #333;
        }}
        
        .score-low {{
            background: #6bcf7f;
            color: white;
        }}
        
        .meta {{
            color: var(--text-secondary);
            font-size: 0.9em;
            margin: 10px 0;
        }}
        
        .summary {{
            background: var(--bg-primary);
            padding: 15px;
            border-left: 4px solid var(--accent-color);
            margin: 15px 0;
        }}
        
        .tags {{
            margin-top: 15px;
        }}
        
        .tag {{
            display: inline-block;
            background: var(--border-color);
            padding: 4px 10px;
            border-radius: 15px;
            font-size: 0.85em;
            margin-right: 8px;
            margin-bottom: 5px;
            color: var(--text-primary);
        }}
        
        .footer {{
            text-align: center;
            padding: 30px;
            color: var(--text-secondary);
            border-top: 2px solid var(--border-color);
            margin-top: 40px;
        }}
        
        .keyboard-hints {{
            position: fixed;
            bottom: 20px;
            right: 20px;
            background: var(--bg-secondary);
            padding: 15px;
            border-radius: 8px;
            box-shadow: 0 4px 8px var(--shadow);
            font-size: 0.85em;
            z-index: 1000;
            max-width: 250px;
        }}
        
        .keyboard-hints kbd {{
            background: var(--border-color);
            padding: 2px 6px;
            border-radius: 4px;
            font-family: monospace;
            margin: 0 3px;
        }}
        
        @media (max-width: 768px) {{
            body {{
                padding: 10px;
            }}
            
            .header h1 {{
                font-size: 1.8em;
            }}
            
            .item {{
                padding: 15px;
            }}
            
            .keyboard-hints {{
                display: none;
            }}
        }}
    </style>
</head>"""

    def _generate_header(self, date: datetime, language: str) -> str:
        """Generate page header."""
        date_str = date.strftime("%Y-%m-%d")
        
        return f"""<div class="header">
    <h1>{self.title}</h1>
    <p><strong>Date:</strong> {date_str}</p>
    <p>AI-powered news aggregation and analysis</p>
    <div class="controls">
        <input type="text" class="search-box" id="searchBox" placeholder="🔍 Search news items... (Ctrl+F)">
        <button class="btn" onclick="toggleTheme()">🌓 Toggle Theme</button>
        <button class="btn" onclick="showAll()">Show All</button>
    </div>
</div>"""

    def _generate_stats(self, items: List[ContentItem]) -> str:
        """Generate statistics section."""
        total_items = len(items)
        
        if not items:
            return '<div class="stats"><p>No items to display.</p></div>'

        high_priority = sum(1 for item in items if (item.ai_score or 0) >= 8)
        medium_priority = sum(
            1 for item in items if 5 <= (item.ai_score or 0) < 8
        )
        low_priority = sum(1 for item in items if (item.ai_score or 0) < 5)

        return f"""<div class="stats">
    <div class="stat-card">
        <h3>{total_items}</h3>
        <p>Total Items</p>
    </div>
    <div class="stat-card">
        <h3 style="color: #ff6b6b;">{high_priority}</h3>
        <p>High Priority (≥8)</p>
    </div>
    <div class="stat-card">
        <h3 style="color: #ffd93d;">{medium_priority}</h3>
        <p>Medium Priority (5-7)</p>
    </div>
    <div class="stat-card">
        <h3 style="color: #6bcf7f;">{low_priority}</h3>
        <p>Low Priority (<5)</p>
    </div>
</div>"""

    def _generate_items(self, items: List[ContentItem], language: str) -> str:
        """Generate content items section."""
        if not items:
            return '<div class="items"><p>No items available.</p></div>'

        html = '<div class="items">\n'

        for idx, item in enumerate(items, 1):
            html += self._format_item(item, idx, language)

        html += '</div>'
        return html

    def _format_item(
        self, item: ContentItem, index: int, language: str
    ) -> str:
        """Format a single news item as HTML."""
        # Determine score class
        score_class = "score-low"
        if item.ai_score and item.ai_score >= 8:
            score_class = "score-high"
        elif item.ai_score and item.ai_score >= 5:
            score_class = "score-medium"

        # Score badge
        score_badge = ""
        if item.ai_score:
            score_badge = f'<span class="score {score_class}">⭐ {item.ai_score:.1f}/10</span>'

        html = f'<div class="item" id="item-{index}">\n'
        
        # Header
        html += '<div class="item-header">\n'
        html += f'<h2 class="item-title"><a href="{item.url}" target="_blank">{item.title}</a></h2>\n'
        if score_badge:
            html += f'{score_badge}\n'
        html += '</div>\n'

        # Metadata
        meta_parts = [
            f"<strong>Source:</strong> {item.source_type.value}",
            f"<strong>Published:</strong> {self._format_date(item.published_at)}",
        ]
        
        if item.author:
            meta_parts.append(f"<strong>Author:</strong> {item.author}")
        
        if item.comments and item.comments > 0:
            meta_parts.append(f"<strong>Comments:</strong> {item.comments}")

        html += f'<div class="meta">{" | ".join(meta_parts)}</div>\n'

        # AI Summary based on language preference
        if language == "bilingual":
            # Bilingual mode: show both English and Chinese
            summary_en = item.metadata.get("detailed_summary_en") or item.ai_summary or ""
            summary_zh = item.metadata.get("detailed_summary_zh") or ""
            
            if summary_en:
                html += f'<div class="summary"><strong>Summary (EN):</strong><br>{summary_en}</div>\n'
            if summary_zh:
                html += f'<div class="summary"><strong>Summary (中文):</strong><br>{summary_zh}</div>\n'
        elif language == "zh":
            # Chinese only
            summary = item.metadata.get("detailed_summary_zh") or item.ai_summary or ""
            if summary:
                html += f'<div class="summary"><strong>Summary:</strong><br>{summary}</div>\n'
        else:  # English
            summary = item.metadata.get("detailed_summary_en") or item.ai_summary or ""
            if summary:
                html += f'<div class="summary"><strong>Summary:</strong><br>{summary}</div>\n'

        # Enrichment data
        enrichment = item.metadata.get("enrichment", {})
        if enrichment:
            html += self._format_enrichment(enrichment, language)

        # Tags
        if item.ai_tags:
            tags_html = "".join(
                [f'<span class="tag">#{tag}</span>' for tag in item.ai_tags]
            )
            html += f'<div class="tags">{tags_html}</div>\n'

        # Reason
        if item.ai_reason:
            html += f'<p><strong>Why Important:</strong> {item.ai_reason}</p>\n'

        html += '</div>\n'
        return html

    def _format_enrichment(self, enrichment: dict, language: str) -> str:
        """Format bilingual enrichment data as HTML."""
        html = ""

        if language == "bilingual":
            # Bilingual mode: show both English and Chinese
            # What's New
            if enrichment.get("whats_new_en"):
                html += f'<div class="summary"><strong>What\'s New (EN):</strong><br>{enrichment["whats_new_en"]}</div>\n'
            if enrichment.get("whats_new_zh"):
                html += f'<div class="summary"><strong>What\'s New (中文):</strong><br>{enrichment["whats_new_zh"]}</div>\n'

            # Why It Matters
            if enrichment.get("why_it_matters_en"):
                html += f'<div class="summary"><strong>Why It Matters (EN):</strong><br>{enrichment["why_it_matters_en"]}</div>\n'
            if enrichment.get("why_it_matters_zh"):
                html += f'<div class="summary"><strong>Why It Matters (中文):</strong><br>{enrichment["why_it_matters_zh"]}</div>\n'

            # Key Details
            if enrichment.get("key_details_en"):
                html += f'<div class="summary"><strong>Key Details (EN):</strong><br>{enrichment["key_details_en"]}</div>\n'
            if enrichment.get("key_details_zh"):
                html += f'<div class="summary"><strong>Key Details (中文):</strong><br>{enrichment["key_details_zh"]}</div>\n'

            # Background
            if enrichment.get("background_en"):
                html += f'<div class="summary"><strong>Background (EN):</strong><br>{enrichment["background_en"]}</div>\n'
            if enrichment.get("background_zh"):
                html += f'<div class="summary"><strong>Background (中文):</strong><br>{enrichment["background_zh"]}</div>\n'
        else:
            # Single language mode
            # What's New
            whats_new_key = f"whats_new_{language}"
            if enrichment.get(whats_new_key):
                html += f'<div class="summary"><strong>What\'s New:</strong><br>{enrichment[whats_new_key]}</div>\n'

            # Why It Matters
            why_matters_key = f"why_it_matters_{language}"
            if enrichment.get(why_matters_key):
                html += f'<div class="summary"><strong>Why It Matters:</strong><br>{enrichment[why_matters_key]}</div>\n'

            # Key Details
            details_key = f"key_details_{language}"
            if enrichment.get(details_key):
                html += f'<div class="summary"><strong>Key Details:</strong><br>{enrichment[details_key]}</div>\n'

            # Background
            background_key = f"background_{language}"
            if enrichment.get(background_key):
                html += f'<div class="summary"><strong>Background:</strong><br>{enrichment[background_key]}</div>\n'

        return html

    def _generate_footer(self, date: datetime) -> str:
        """Generate page footer."""
        timestamp = date.strftime("%Y-%m-%d %H:%M:%S")
        
        return f"""<div class="footer">
    <p>Generated by NewsRader on {timestamp}</p>
    <p>This report was automatically generated using AI-powered analysis. 
    Scores and summaries are provided for informational purposes.</p>
</div>"""

    def _generate_keyboard_hints(self) -> str:
        """Generate keyboard shortcuts hints panel."""
        return """<div class="keyboard-hints" id="keyboardHints">
    <strong>Keyboard Shortcuts:</strong><br>
    <kbd>/</kbd> or <kbd>Ctrl+F</kbd> - Search<br>
    <kbd>d</kbd> - Toggle dark mode<br>
    <kbd>Esc</kbd> - Clear search<br>
    <kbd>j</kbd> / <kbd>k</kbd> - Navigate items<br>
    <kbd>Enter</kbd> - Open selected item<br>
    <small style="color: var(--text-secondary);">Click anywhere to dismiss</small>
</div>"""

    def _generate_javascript(self) -> str:
        """Generate JavaScript for interactive features."""
        return """<script>
// Theme toggle
function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
}

// Load saved theme
const savedTheme = localStorage.getItem('theme') || 'light';
document.documentElement.setAttribute('data-theme', savedTheme);

// Search functionality
const searchBox = document.getElementById('searchBox');
const items = document.querySelectorAll('.item');

searchBox.addEventListener('input', function(e) {
    const searchTerm = e.target.value.toLowerCase();
    
    items.forEach(item => {
        const text = item.textContent.toLowerCase();
        if (text.includes(searchTerm)) {
            item.classList.remove('hidden');
        } else {
            item.classList.add('hidden');
        }
    });
});

function showAll() {
    searchBox.value = '';
    items.forEach(item => item.classList.remove('hidden'));
}

// Keyboard shortcuts
let currentItemIndex = -1;

document.addEventListener('keydown', function(e) {
    // Focus search on / or Ctrl+F
    if (e.key === '/' || (e.ctrlKey && e.key === 'f')) {
        e.preventDefault();
        searchBox.focus();
        searchBox.select();
    }
    
    // Toggle dark mode on 'd'
    if (e.key === 'd' && document.activeElement !== searchBox) {
        toggleTheme();
    }
    
    // Clear search on Escape
    if (e.key === 'Escape') {
        showAll();
        searchBox.blur();
    }
    
    // Navigate with j/k
    if (document.activeElement !== searchBox) {
        if (e.key === 'j') {
            e.preventDefault();
            navigateItems(1);
        } else if (e.key === 'k') {
            e.preventDefault();
            navigateItems(-1);
        } else if (e.key === 'Enter' && currentItemIndex >= 0) {
            const visibleItems = Array.from(items).filter(item => !item.classList.contains('hidden'));
            if (currentItemIndex < visibleItems.length) {
                const link = visibleItems[currentItemIndex].querySelector('.item-title a');
                if (link) window.open(link.href, '_blank');
            }
        }
    }
});

function navigateItems(direction) {
    const visibleItems = Array.from(items).filter(item => !item.classList.contains('hidden'));
    if (visibleItems.length === 0) return;
    
    currentItemIndex += direction;
    
    if (currentItemIndex < 0) currentItemIndex = 0;
    if (currentItemIndex >= visibleItems.length) currentItemIndex = visibleItems.length - 1;
    
    // Scroll to item
    visibleItems[currentItemIndex].scrollIntoView({ behavior: 'smooth', block: 'center' });
    
    // Highlight temporarily
    visibleItems[currentItemIndex].style.boxShadow = '0 0 20px rgba(102, 126, 234, 0.8)';
    setTimeout(() => {
        visibleItems[currentItemIndex].style.boxShadow = '';
    }, 1000);
}

// Hide keyboard hints after 5 seconds
setTimeout(() => {
    const hints = document.getElementById('keyboardHints');
    if (hints) hints.style.opacity = '0.5';
}, 5000);

// Click to hide hints
document.addEventListener('click', function() {
    const hints = document.getElementById('keyboardHints');
    if (hints && hints.style.opacity !== '0') {
        hints.style.display = 'none';
    }
});
</script>"""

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
        Generate and save HTML report to file.

        Args:
            items: List of content items
            filepath: Output file path
            date: Report date
            language: Language code

        Returns:
            Generated HTML content
        """
        html = self.generate_report(items, date, language)

        with open(filepath, "w", encoding="utf-8") as f:
            f.write(html)

        logger.info(f"HTML report saved to {filepath}")
        return html
