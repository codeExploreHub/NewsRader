"""URL normalization and utility functions"""

from urllib.parse import urlparse, urlunparse, parse_qs, urlencode


def normalize_url(url: str) -> str:
    """
    Normalize URL for deduplication purposes.
    
    Removes:
    - www prefix
    - Trailing slashes
    - Fragments (#...)
    - Common tracking parameters (utm_*, ref, etc.)
    
    Args:
        url: Raw URL string
        
    Returns:
        Normalized URL string
    """
    if not url:
        return url
    
    try:
        parsed = urlparse(url)
        
        # Remove www prefix
        netloc = parsed.netloc
        if netloc.startswith('www.'):
            netloc = netloc[4:]
        
        # Remove trailing slash from path
        path = parsed.path.rstrip('/')
        if not path:
            path = '/'
        
        # Remove fragments
        fragment = ''
        
        # Remove tracking parameters
        query_params = parse_qs(parsed.query, keep_blank_values=True)
        filtered_params = {
            k: v for k, v in query_params.items()
            if not k.lower().startswith(('utm_', 'ref', 'source', 'campaign'))
        }
        query = urlencode(filtered_params, doseq=True) if filtered_params else ''
        
        normalized = urlunparse((
            parsed.scheme,
            netloc,
            path,
            parsed.params,
            query,
            fragment
        ))
        
        return normalized
        
    except Exception:
        # If parsing fails, return original URL
        return url


def extract_domain(url: str) -> str:
    """
    Extract domain name from URL.
    
    Args:
        url: URL string
        
    Returns:
        Domain name (e.g., 'example.com')
    """
    try:
        parsed = urlparse(url)
        return parsed.netloc.lower()
    except Exception:
        return url


def is_valid_url(url: str) -> bool:
    """
    Check if string is a valid URL.
    
    Args:
        url: String to validate
        
    Returns:
        True if valid URL, False otherwise
    """
    try:
        result = urlparse(url)
        return all([result.scheme, result.netloc])
    except Exception:
        return False
