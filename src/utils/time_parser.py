"""
Comprehensive Time Parsing Utilities

Inspired by DailyHotApi's getTime.ts utility.
Handles multiple time formats including relative time expressions in both
Chinese and English.

Features:
- Relative time parsing ("5分钟前", "just now", "2 hours ago")
- Absolute date parsing ("2024-01-15", ISO 8601)
- Multi-language support (Chinese + English)
- Automatic timezone normalization
- Graceful fallback on parse failure
"""

import re
from datetime import datetime, timedelta, timezone
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class TimeParser:
    """
    Comprehensive time parser supporting multiple formats and languages.
    
    Handles:
    - Relative time: "刚刚", "5分钟前", "just now", "2 hours ago"
    - Absolute dates: "2024-01-15", "2024/01/15 10:30:00"
    - ISO 8601: "2024-01-15T10:30:00Z"
    - Unix timestamps: 1705312200
    """
    
    # Chinese relative time patterns
    CHINESE_PATTERNS = {
        '刚刚': lambda: datetime.now(timezone.utc),
        '刚才': lambda: datetime.now(timezone.utc),
        r'(\d+)\s*秒前': lambda seconds: datetime.now(timezone.utc) - timedelta(seconds=int(seconds)),
        r'(\d+)\s*分钟前': lambda minutes: datetime.now(timezone.utc) - timedelta(minutes=int(minutes)),
        r'(\d+)\s*小时前': lambda hours: datetime.now(timezone.utc) - timedelta(hours=int(hours)),
        r'(\d+)\s*天前': lambda days: datetime.now(timezone.utc) - timedelta(days=int(days)),
        r'(\d+)\s*周前': lambda weeks: datetime.now(timezone.utc) - timedelta(weeks=int(weeks)),
        r'(\d+)\s*个月前': lambda months: datetime.now(timezone.utc) - timedelta(days=int(months) * 30),
        r'(\d+)\s*年前': lambda years: datetime.now(timezone.utc) - timedelta(days=int(years) * 365),
        '昨天': lambda: datetime.now(timezone.utc) - timedelta(days=1),
        '前天': lambda: datetime.now(timezone.utc) - timedelta(days=2),
    }
    
    # English relative time patterns
    ENGLISH_PATTERNS = {
        r'just now': lambda: datetime.now(timezone.utc),
        r'(\d+)\s*seconds?\s*ago': lambda seconds: datetime.now(timezone.utc) - timedelta(seconds=int(seconds)),
        r'(\d+)\s*mins?\s*ago': lambda minutes: datetime.now(timezone.utc) - timedelta(minutes=int(minutes)),
        r'(\d+)\s*minutes?\s*ago': lambda minutes: datetime.now(timezone.utc) - timedelta(minutes=int(minutes)),
        r'(\d+)\s*hours?\s*ago': lambda hours: datetime.now(timezone.utc) - timedelta(hours=int(hours)),
        r'(\d+)\s*days?\s*ago': lambda days: datetime.now(timezone.utc) - timedelta(days=int(days)),
        r'(\d+)\s*weeks?\s*ago': lambda weeks: datetime.now(timezone.utc) - timedelta(weeks=int(weeks)),
        r'(\d+)\s*months?\s*ago': lambda months: datetime.now(timezone.utc) - timedelta(days=int(months) * 30),
        r'(\d+)\s*years?\s*ago': lambda years: datetime.now(timezone.utc) - timedelta(days=int(years) * 365),
        r'yesterday': lambda: datetime.now(timezone.utc) - timedelta(days=1),
        r'today': lambda: datetime.now(timezone.utc),
    }
    
    @classmethod
    def parse(cls, time_str: str, default: Optional[datetime] = None) -> Optional[datetime]:
        """
        Parse time string to datetime object.
        
        Args:
            time_str: Time string in various formats
            default: Default value if parsing fails (default: None)
            
        Returns:
            Parsed datetime in UTC, or default if parsing fails
        """
        if not time_str or not isinstance(time_str, str):
            return default
        
        time_str = time_str.strip()
        
        # Try parsing as integer timestamp first
        try:
            timestamp = int(time_str)
            if timestamp > 1e10:  # Milliseconds
                timestamp /= 1000
            return datetime.fromtimestamp(timestamp, tz=timezone.utc)
        except (ValueError, OSError):
            pass
        
        # Try parsing as float timestamp
        try:
            timestamp = float(time_str)
            if timestamp > 1e10:  # Milliseconds
                timestamp /= 1000
            return datetime.fromtimestamp(timestamp, tz=timezone.utc)
        except (ValueError, OSError):
            pass
        
        # Try relative time patterns (Chinese first, then English)
        result = cls._parse_relative_time(time_str)
        if result:
            return result
        
        # Try absolute date formats
        result = cls._parse_absolute_date(time_str)
        if result:
            return result
        
        # All parsing failed
        logger.warning(f"⚠️ Failed to parse time string: '{time_str}'")
        return default
    
    @classmethod
    def _parse_relative_time(cls, time_str: str) -> Optional[datetime]:
        """Parse relative time expressions."""
        time_str_lower = time_str.lower()
        
        # Try Chinese patterns
        for pattern, calculator in cls.CHINESE_PATTERNS.items():
            match = re.search(pattern, time_str)
            if match:
                try:
                    if match.groups():
                        # Pattern with capture group (e.g., "5分钟前")
                        result = calculator(match.group(1))
                    else:
                        # Pattern without capture group (e.g., "刚刚")
                        result = calculator()
                    
                    logger.debug(f"✅ [CHINESE RELATIVE] '{time_str}' → {result}")
                    return result
                except Exception as e:
                    logger.debug(f"Failed to calculate Chinese relative time: {e}")
                    continue
        
        # Try English patterns
        for pattern, calculator in cls.ENGLISH_PATTERNS.items():
            match = re.search(pattern, time_str_lower)
            if match:
                try:
                    if match.groups():
                        # Pattern with capture group
                        result = calculator(match.group(1))
                    else:
                        # Pattern without capture group
                        result = calculator()
                    
                    logger.debug(f"✅ [ENGLISH RELATIVE] '{time_str}' → {result}")
                    return result
                except Exception as e:
                    logger.debug(f"Failed to calculate English relative time: {e}")
                    continue
        
        return None
    
    @classmethod
    def _parse_absolute_date(cls, time_str: str) -> Optional[datetime]:
        """Parse absolute date/time strings."""
        # List of common date formats to try
        formats = [
            # ISO 8601 variants
            '%Y-%m-%dT%H:%M:%S.%fZ',
            '%Y-%m-%dT%H:%M:%SZ',
            '%Y-%m-%dT%H:%M:%S.%f%z',
            '%Y-%m-%dT%H:%M:%S%z',
            '%Y-%m-%dT%H:%M:%S.%f',
            '%Y-%m-%dT%H:%M:%S',
            
            # Common date formats
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%d',
            '%Y/%m/%d %H:%M:%S',
            '%Y/%m/%d %H:%M',
            '%Y/%m/%d',
            
            # US format
            '%m/%d/%Y %H:%M:%S',
            '%m/%d/%Y %H:%M',
            '%m/%d/%Y',
            
            # European format
            '%d/%m/%Y %H:%M:%S',
            '%d/%m/%Y %H:%M',
            '%d/%m/%Y',
            
            # With month name
            '%b %d, %Y %H:%M:%S',
            '%b %d, %Y %H:%M',
            '%b %d, %Y',
            '%B %d, %Y %H:%M:%S',
            '%B %d, %Y %H:%M',
            '%B %d, %Y',
            
            # Chinese format
            '%Y年%m月%d日 %H:%M:%S',
            '%Y年%m月%d日 %H:%M',
            '%Y年%m月%d日',
        ]
        
        for fmt in formats:
            try:
                dt = datetime.strptime(time_str, fmt)
                
                # If no timezone info, assume UTC
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                
                logger.debug(f"✅ [ABSOLUTE] '{time_str}' (format: {fmt}) → {dt}")
                return dt
            except ValueError:
                continue
        
        return None
    
    @classmethod
    def normalize_to_utc(cls, dt: datetime) -> datetime:
        """
        Normalize datetime to UTC timezone.
        
        Args:
            dt: Datetime object (with or without timezone)
            
        Returns:
            Datetime in UTC timezone
        """
        if dt.tzinfo is None:
            # Assume UTC if no timezone
            return dt.replace(tzinfo=timezone.utc)
        
        # Convert to UTC
        return dt.astimezone(timezone.utc)
    
    @classmethod
    def format_for_display(cls, dt: datetime, format_type: str = 'iso') -> str:
        """
        Format datetime for display.
        
        Args:
            dt: Datetime object
            format_type: 'iso', 'human', 'short', or custom format string
            
        Returns:
            Formatted date string
        """
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        
        if format_type == 'iso':
            return dt.isoformat()
        elif format_type == 'human':
            return dt.strftime('%Y-%m-%d %H:%M:%S UTC')
        elif format_type == 'short':
            return dt.strftime('%Y-%m-%d')
        elif format_type == 'relative':
            return cls.to_relative_string(dt)
        else:
            # Custom format string
            return dt.strftime(format_type)
    
    @classmethod
    def to_relative_string(cls, dt: datetime) -> str:
        """
        Convert datetime to relative time string (e.g., "5 minutes ago").
        
        Args:
            dt: Datetime to convert
            
        Returns:
            Relative time string
        """
        now = datetime.now(timezone.utc)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        
        diff = now - dt
        total_seconds = int(diff.total_seconds())
        
        if total_seconds < 0:
            return "in the future"
        elif total_seconds < 60:
            return f"{total_seconds} seconds ago"
        elif total_seconds < 3600:
            minutes = total_seconds // 60
            return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
        elif total_seconds < 86400:
            hours = total_seconds // 3600
            return f"{hours} hour{'s' if hours != 1 else ''} ago"
        elif total_seconds < 604800:
            days = total_seconds // 86400
            return f"{days} day{'s' if days != 1 else ''} ago"
        elif total_seconds < 2592000:
            weeks = total_seconds // 604800
            return f"{weeks} week{'s' if weeks != 1 else ''} ago"
        else:
            months = total_seconds // 2592000
            return f"{months} month{'s' if months != 1 else ''} ago"


# Convenience function
def parse_time(time_str: str, default: Optional[datetime] = None) -> Optional[datetime]:
    """
    Parse time string to datetime (convenience function).
    
    Args:
        time_str: Time string in various formats
        default: Default value if parsing fails
        
    Returns:
        Parsed datetime in UTC, or default if parsing fails
    """
    return TimeParser.parse(time_str, default)
