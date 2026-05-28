"""Advanced keyword filtering engine with regex support."""

import re
from typing import List
from ..models import ContentItem


class KeywordFilter:
    """Advanced keyword matching with support for required, excluded, regex patterns, and display names.
    
    Syntax (inspired by TrendRadar v4.7.0):
    - Regular keyword: "AI" (matches if any optional keyword present)
    - Required: "+Python" (must be present)
    - Excluded: "!advertisement" (excludes if present)
    - Regex: "/\\bai\\b/" (pattern matching)
    - Display name: "/\\bai\\b/ => AI相关" or "deepseek => DeepSeek动态"
    - Limit: "@10" (max results)
    """
    
    def __init__(self, keywords: List[str]):
        """Initialize keyword filter.
        
        Args:
            keywords: List of keyword strings with optional syntax
        """
        self.keywords = self._parse_keywords(keywords)
    
    def _parse_keywords(self, keywords: List[str]) -> dict:
        """Parse keyword syntax into structured format.
        
        Args:
            keywords: Raw keyword list
            
        Returns:
            Parsed keyword configuration with display names
        """
        parsed = {
            'required': [],
            'excluded': [],
            'optional': [],
            'regex': [],
            'limit': None,
            'display_names': {}  # Maps pattern/keyword to display name
        }
        
        for kw in keywords:
            # Check for display name syntax: "pattern => Display Name"
            display_name = None
            if '=>' in kw:
                parts = kw.split('=>', 1)
                kw = parts[0].strip()
                display_name = parts[1].strip()
            
            if kw.startswith('+'):
                # Required keyword
                keyword = kw[1:].lower()
                parsed['required'].append(keyword)
                if display_name:
                    parsed['display_names'][keyword] = display_name
                    
            elif kw.startswith('!'):
                # Excluded keyword
                keyword = kw[1:].lower()
                parsed['excluded'].append(keyword)
                if display_name:
                    parsed['display_names'][keyword] = display_name
                    
            elif kw.startswith('/') and '/' in kw[1:]:
                # Regex pattern - extract pattern and optional flags
                try:
                    # Find the closing slash
                    end_idx = kw.rfind('/')
                    if end_idx > 0:
                        pattern_str = kw[1:end_idx]
                        # Compile with IGNORECASE flag by default
                        pattern = re.compile(pattern_str, re.IGNORECASE)
                        parsed['regex'].append(pattern)
                        
                        # Store display name for this regex
                        if display_name:
                            parsed['display_names'][pattern_str] = display_name
                    else:
                        # Invalid regex format, treat as regular keyword
                        parsed['optional'].append(kw.lower())
                        
                except re.error:
                    # Invalid regex, treat as regular keyword
                    parsed['optional'].append(kw.lower())
                    
            elif kw.startswith('@'):
                # Result limit
                try:
                    parsed['limit'] = int(kw[1:])
                except ValueError:
                    pass
            else:
                # Optional keyword
                keyword = kw.lower()
                parsed['optional'].append(keyword)
                if display_name:
                    parsed['display_names'][keyword] = display_name
        
        return parsed
    
    def filter(self, items: List[ContentItem]) -> List[ContentItem]:
        """Apply keyword filters to items.
        
        Args:
            items: List of content items to filter
            
        Returns:
            Filtered list matching keyword criteria
        """
        filtered = []
        
        for item in items:
            # Combine title and content for matching
            text = f"{item.title} {item.content or ''}".lower()
            
            # Check required keywords (ALL must match)
            if not all(kw in text for kw in self.keywords['required']):
                continue
            
            # Check excluded keywords (NONE should match)
            if any(kw in text for kw in self.keywords['excluded']):
                continue
            
            # Check regex patterns (ALL must match)
            if not all(pattern.search(text) for pattern in self.keywords['regex']):
                continue
            
            # Check optional keywords (AT LEAST ONE must match if specified)
            if self.keywords['optional'] and not any(kw in text for kw in self.keywords['optional']):
                continue
            
            filtered.append(item)
        
        # Apply limit if specified
        if self.keywords['limit'] is not None:
            filtered = filtered[:self.keywords['limit']]
        
        return filtered
    
    def get_display_name(self, matched_keyword: str) -> str:
        """
        Get display name for a matched keyword or pattern.
        
        Args:
            matched_keyword: The keyword/pattern that matched
            
        Returns:
            Display name if configured, otherwise the original keyword
        """
        # Check exact match first
        if matched_keyword in self.keywords['display_names']:
            return self.keywords['display_names'][matched_keyword]
        
        # Check if it's a regex pattern
        for pattern in self.keywords['regex']:
            if pattern.pattern == matched_keyword:
                return self.keywords['display_names'].get(matched_keyword, matched_keyword)
        
        # Return original keyword if no display name found
        return matched_keyword
    
    def get_matched_keywords(self, item: ContentItem) -> List[str]:
        """
        Get list of keywords that matched for an item.
        
        Args:
            item: Content item to check
            
        Returns:
            List of matched keywords with display names
        """
        text = f"{item.title} {item.content or ''}".lower()
        matched = []
        
        # Check required keywords
        for kw in self.keywords['required']:
            if kw in text:
                matched.append(self.get_display_name(kw))
        
        # Check optional keywords
        for kw in self.keywords['optional']:
            if kw in text:
                matched.append(self.get_display_name(kw))
        
        # Check regex patterns
        for pattern in self.keywords['regex']:
            if pattern.search(text):
                display = self.get_display_name(pattern.pattern)
                matched.append(display)
        
        return matched
