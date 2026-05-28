"""
Push State Manager for Incremental Mode

Tracks which items have been sent to prevent duplicate notifications.
Implements URL normalization and title hashing for robust deduplication.

Inspired by TrendRadar's incremental push mode (v2.0.0+).
"""

import hashlib
import logging
import re
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Set, Tuple
from urllib.parse import parse_qs, urlencode, urlparse, urlunparse

from src.models import ContentItem
from src.storage.sqlite_store import SQLiteStore

logger = logging.getLogger(__name__)


class PushStateManager:
    """
    Manages push state to enable incremental mode.
    
    Tracks sent items and provides methods to determine if an item
    is new (should be pushed) or already seen (should be skipped).
    """
    
    def __init__(self, store: SQLiteStore, retention_days: int = 30):
        """
        Initialize push state manager.
        
        Args:
            store: SQLite storage backend
            retention_days: How long to keep sent item records
        """
        self.store = store
        self.retention_days = retention_days
        self._sent_cache: Optional[Set[str]] = None
        self._cache_timestamp: Optional[datetime] = None
        
        # Initialize database table
        self._init_table()
    
    def _init_table(self):
        """Create sent_items table if it doesn't exist."""
        conn = self.store._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS sent_items (
                    item_hash TEXT PRIMARY KEY,
                    url_normalized TEXT NOT NULL,
                    title_hash TEXT NOT NULL,
                    first_sent_at TIMESTAMP NOT NULL,
                    last_sent_at TIMESTAMP NOT NULL,
                    send_count INTEGER DEFAULT 1,
                    source_type TEXT
                )
            """)
            
            # Create indexes for performance
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_sent_url 
                ON sent_items(url_normalized)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_sent_title 
                ON sent_items(title_hash)
            """)
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_sent_time 
                ON sent_items(last_sent_at)
            """)
            
            conn.commit()
            logger.debug("Sent items table initialized")
        finally:
            conn.close()
    
    def normalize_url(self, url: str) -> str:
        """
        Normalize URL to handle dynamic parameters that cause false duplicates.
        
        Removes tracking parameters, sorts query params, normalizes format.
        Inspired by TrendRadar's URL standardization (v4.0.3).
        
        Args:
            url: Original URL
            
        Returns:
            Normalized URL
        """
        try:
            parsed = urlparse(url)
            
            # Remove common tracking/analytics parameters
            tracking_params = {
                'utm_source', 'utm_medium', 'utm_campaign', 'utm_term', 'utm_content',
                'fbclid', 'gclid', 'ref', 'referrer', 'source',
                'band_rank', 'sessionid', 'token', 'timestamp'
            }
            
            # Parse query parameters
            query_params = parse_qs(parsed.query, keep_blank_values=True)
            
            # Filter out tracking parameters
            filtered_params = {
                k: v for k, v in query_params.items()
                if k.lower() not in tracking_params
            }
            
            # Sort parameters for consistency
            sorted_query = urlencode(filtered_params, doseq=True, quote_via=lambda x, safe, encoding, errors: x)
            
            # Reconstruct URL
            normalized = urlunparse((
                parsed.scheme.lower(),
                parsed.netloc.lower(),
                parsed.path.rstrip('/'),  # Remove trailing slash
                parsed.params,
                sorted_query,
                parsed.fragment
            ))
            
            return normalized
            
        except Exception as e:
            logger.warning(f"URL normalization failed for {url}: {e}")
            return url
    
    def generate_item_hash(self, item: ContentItem) -> str:
        """
        Generate unique hash for an item based on normalized URL and title.
        
        Uses both URL and title to handle cases where same content has different URLs.
        
        Args:
            item: Content item to hash
            
        Returns:
            Unique hash string
        """
        # Normalize URL
        normalized_url = self.normalize_url(item.url)
        
        # Hash title (case-insensitive, stripped)
        title_clean = item.title.strip().lower()
        title_hash = hashlib.md5(title_clean.encode('utf-8')).hexdigest()
        
        # Combine URL and title for robust identification
        combined = f"{normalized_url}|{title_hash}"
        item_hash = hashlib.sha256(combined.encode('utf-8')).hexdigest()
        
        return item_hash
    
    def is_new_item(self, item: ContentItem) -> bool:
        """
        Check if an item is new (hasn't been sent before).
        
        Args:
            item: Content item to check
            
        Returns:
            True if item is new and should be sent, False if already sent
        """
        item_hash = self.generate_item_hash(item)
        
        # Check cache first
        if self._sent_cache is not None:
            return item_hash not in self._sent_cache
        
        # Query database
        conn = self.store._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute(
                "SELECT 1 FROM sent_items WHERE item_hash = ?",
                (item_hash,)
            )
            exists = cursor.fetchone() is not None
            return not exists
        finally:
            conn.close()
    
    def mark_as_sent(self, item: ContentItem):
        """
        Mark an item as sent.
        
        Updates existing record or creates new one.
        
        Args:
            item: Content item that was sent
        """
        item_hash = self.generate_item_hash(item)
        normalized_url = self.normalize_url(item.url)
        title_hash = hashlib.md5(
            item.title.strip().lower().encode('utf-8')
        ).hexdigest()
        now = datetime.now(timezone.utc)
        
        conn = self.store._get_connection()
        try:
            cursor = conn.cursor()
            
            # Check if record exists
            cursor.execute(
                "SELECT send_count FROM sent_items WHERE item_hash = ?",
                (item_hash,)
            )
            existing = cursor.fetchone()
            
            if existing:
                # Update existing record
                cursor.execute("""
                    UPDATE sent_items 
                    SET last_sent_at = ?, 
                        send_count = send_count + 1
                    WHERE item_hash = ?
                """, (now.isoformat(), item_hash))
            else:
                # Insert new record
                cursor.execute("""
                    INSERT INTO sent_items 
                    (item_hash, url_normalized, title_hash, first_sent_at, last_sent_at, send_count, source_type)
                    VALUES (?, ?, ?, ?, ?, 1, ?)
                """, (
                    item_hash,
                    normalized_url,
                    title_hash,
                    now.isoformat(),
                    now.isoformat(),
                    item.source_type.value if item.source_type else None
                ))
            
            conn.commit()
            
            # Invalidate cache
            self._invalidate_cache()
            
            logger.debug(f"Marked item as sent: {item.title[:50]}...")
            
        except Exception as e:
            logger.error(f"Failed to mark item as sent: {e}")
            conn.rollback()
        finally:
            conn.close()
    
    def get_sent_items(self, since: Optional[datetime] = None) -> List[Dict]:
        """
        Get list of sent items.
        
        Args:
            since: Only return items sent after this time
            
        Returns:
            List of sent item records
        """
        conn = self.store._get_connection()
        try:
            cursor = conn.cursor()
            
            if since:
                cursor.execute("""
                    SELECT * FROM sent_items 
                    WHERE last_sent_at >= ?
                    ORDER BY last_sent_at DESC
                """, (since.isoformat(),))
            else:
                cursor.execute("""
                    SELECT * FROM sent_items 
                    ORDER BY last_sent_at DESC
                """)
            
            rows = cursor.fetchall()
            return [dict(row) for row in rows]
        finally:
            conn.close()
    
    def load_sent_cache(self):
        """Load all sent item hashes into memory cache."""
        conn = self.store._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("SELECT item_hash FROM sent_items")
            rows = cursor.fetchall()
            
            self._sent_cache = {row['item_hash'] for row in rows}
            self._cache_timestamp = datetime.now(timezone.utc)
            
            logger.info(f"Loaded {len(self._sent_cache)} sent items into cache")
        finally:
            conn.close()
    
    def _invalidate_cache(self):
        """Invalidate the sent items cache."""
        self._sent_cache = None
        self._cache_timestamp = None
    
    def cleanup_old_records(self):
        """Remove sent item records older than retention period."""
        cutoff = datetime.now(timezone.utc) - timedelta(days=self.retention_days)
        
        conn = self.store._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("""
                DELETE FROM sent_items 
                WHERE last_sent_at < ?
            """, (cutoff.isoformat(),))
            
            deleted = cursor.rowcount
            conn.commit()
            
            if deleted > 0:
                logger.info(f"Cleaned up {deleted} old sent item records")
                self._invalidate_cache()
        finally:
            conn.close()
    
    def get_stats(self) -> Dict:
        """Get statistics about sent items."""
        conn = self.store._get_connection()
        try:
            cursor = conn.cursor()
            
            # Total sent items
            cursor.execute("SELECT COUNT(*) as count FROM sent_items")
            total = cursor.fetchone()['count']
            
            # Items sent multiple times
            cursor.execute("""
                SELECT COUNT(*) as count 
                FROM sent_items 
                WHERE send_count > 1
            """)
            repeated = cursor.fetchone()['count']
            
            # Most recent send
            cursor.execute("""
                SELECT MAX(last_sent_at) as latest 
                FROM sent_items
            """)
            latest_row = cursor.fetchone()
            latest = latest_row['latest'] if latest_row else None
            
            return {
                'total_sent': total,
                'repeated_sends': repeated,
                'latest_send': latest,
                'cache_loaded': self._sent_cache is not None
            }
        finally:
            conn.close()
    
    def clear_history(self):
        """Clear all sent item history (use with caution!)."""
        conn = self.store._get_connection()
        try:
            cursor = conn.cursor()
            cursor.execute("DELETE FROM sent_items")
            deleted = cursor.rowcount
            conn.commit()
            
            self._invalidate_cache()
            logger.warning(f"Cleared all sent item history ({deleted} records)")
        finally:
            conn.close()


class IncrementalFilter:
    """
    Filters items based on push mode.
    
    Supports three modes:
    - daily: All matching items from today
    - current: Current trending snapshot
    - incremental: Only NEW items since last run
    """
    
    def __init__(self, state_manager: PushStateManager, mode: str = "daily"):
        """
        Initialize incremental filter.
        
        Args:
            state_manager: Push state manager instance
            mode: Push mode ('daily', 'current', or 'incremental')
        """
        self.state_manager = state_manager
        self.mode = mode
        
        # Load cache on initialization
        if mode == "incremental":
            self.state_manager.load_sent_cache()
    
    def filter_items(self, items: List[ContentItem]) -> List[ContentItem]:
        """
        Filter items based on push mode.
        
        Args:
            items: List of candidate items
            
        Returns:
            Filtered list based on mode
        """
        if self.mode == "incremental":
            # Only include items that haven't been sent before
            new_items = []
            for item in items:
                if self.state_manager.is_new_item(item):
                    new_items.append(item)
                    # Mark as sent immediately to prevent duplicates in same run
                    self.state_manager.mark_as_sent(item)
            
            logger.info(f"Incremental mode: {len(items)} → {len(new_items)} new items")
            return new_items
        
        elif self.mode == "current":
            # Return all items (current snapshot)
            logger.info(f"Current mode: returning all {len(items)} items")
            return items
        
        else:  # daily mode
            # Return all items (daily digest)
            logger.info(f"Daily mode: returning all {len(items)} items")
            return items
    
    def mark_batch_sent(self, items: List[ContentItem]):
        """
        Mark a batch of items as sent.
        
        Args:
            items: Items that were successfully sent
        """
        for item in items:
            self.state_manager.mark_as_sent(item)
        
        logger.info(f"Marked {len(items)} items as sent")
