"""Time formatting and timezone utility functions"""

from datetime import datetime, timezone, timedelta
from typing import Optional


def parse_iso_date(date_string: str) -> Optional[datetime]:
    """
    Parse ISO 8601 date string to datetime object.
    
    Args:
        date_string: ISO format date string
        
    Returns:
        Datetime object or None if parsing fails
    """
    if not date_string:
        return None
    
    try:
        # Handle various ISO formats
        date_string = date_string.strip()
        
        # Try standard ISO format
        if 'T' in date_string:
            # Replace Z with +00:00 for UTC
            date_string = date_string.replace('Z', '+00:00')
            return datetime.fromisoformat(date_string)
        
        # Try common formats
        formats = [
            '%Y-%m-%d %H:%M:%S',
            '%Y-%m-%d %H:%M',
            '%Y-%m-%d',
            '%a, %d %b %Y %H:%M:%S %z',  # RFC 2822
            '%A, %d-%b-%y %H:%M:%S %Z',
        ]
        
        for fmt in formats:
            try:
                return datetime.strptime(date_string, fmt)
            except ValueError:
                continue
        
        # Last resort: try fromisoformat anyway
        return datetime.fromisoformat(date_string)
        
    except Exception as e:
        print(f"Warning: Failed to parse date '{date_string}': {e}")
        return None


def format_datetime(dt: datetime, format_str: str = "%Y-%m-%d %H:%M") -> str:
    """
    Format datetime object to string.
    
    Args:
        dt: Datetime object
        format_str: strftime format string
        
    Returns:
        Formatted date string
    """
    return dt.strftime(format_str)


def get_relative_time(dt: datetime, now: Optional[datetime] = None) -> str:
    """
    Get human-readable relative time string.
    
    Args:
        dt: Datetime to compare
        now: Reference time (defaults to current time)
        
    Returns:
        Relative time string (e.g., "2 hours ago")
    """
    if now is None:
        now = datetime.now(timezone.utc)
    
    # Ensure both are timezone-aware or both naive
    if dt.tzinfo is None and now.tzinfo is not None:
        dt = dt.replace(tzinfo=timezone.utc)
    elif dt.tzinfo is not None and now.tzinfo is None:
        now = now.replace(tzinfo=timezone.utc)
    
    diff = now - dt
    seconds = int(diff.total_seconds())
    
    if seconds < 0:
        return "in the future"
    
    if seconds < 60:
        return f"{seconds} seconds ago"
    elif seconds < 3600:
        minutes = seconds // 60
        return f"{minutes} minute{'s' if minutes != 1 else ''} ago"
    elif seconds < 86400:
        hours = seconds // 3600
        return f"{hours} hour{'s' if hours != 1 else ''} ago"
    elif seconds < 604800:
        days = seconds // 86400
        return f"{days} day{'s' if days != 1 else ''} ago"
    else:
        weeks = seconds // 604800
        return f"{weeks} week{'s' if weeks != 1 else ''} ago"


def utc_now() -> datetime:
    """
    Get current UTC time.
    
    Returns:
        Current UTC datetime
    """
    return datetime.now(timezone.utc)


def to_utc(dt: datetime) -> datetime:
    """
    Convert datetime to UTC.
    
    Args:
        dt: Datetime object
        
    Returns:
        UTC datetime
    """
    if dt.tzinfo is None:
        # Assume it's local time, convert to UTC
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)
