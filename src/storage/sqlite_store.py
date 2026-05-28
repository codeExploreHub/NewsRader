"""SQLite storage backend for NewsRader."""

import json
import logging
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from src.models import ContentItem, SourceType

logger = logging.getLogger(__name__)


class SQLiteStore:
    """SQLite-based storage for news items and metadata."""

    def __init__(self, db_path: str = "data/newsrader.db"):
        """
        Initialize SQLite store.

        Args:
            db_path: Path to SQLite database file
        """
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_database()

    def _get_connection(self) -> sqlite3.Connection:
        """Get database connection with row factory."""
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_database(self):
        """Initialize database schema."""
        conn = self._get_connection()
        try:
            cursor = conn.cursor()

            # Create items table
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    url TEXT UNIQUE NOT NULL,
                    source_type TEXT NOT NULL,
                    content TEXT,
                    author TEXT,
                    published_at TIMESTAMP,
                    fetched_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    score INTEGER DEFAULT 0,
                    comments INTEGER DEFAULT 0,
                    ai_score REAL,
                    ai_reason TEXT,
                    ai_summary TEXT,
                    ai_tags TEXT,
                    metadata TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
            """)

            # Create index for faster queries
            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_items_published_at 
                ON items(published_at DESC)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_items_ai_score 
                ON items(ai_score DESC)
            """)

            cursor.execute("""
                CREATE INDEX IF NOT EXISTS idx_items_source_type 
                ON items(source_type)
            """)

            # Create runs table for tracking execution history
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    started_at TIMESTAMP NOT NULL,
                    completed_at TIMESTAMP,
                    status TEXT NOT NULL,
                    items_fetched INTEGER DEFAULT 0,
                    items_processed INTEGER DEFAULT 0,
                    error_message TEXT,
                    config_snapshot TEXT
                )
            """)

            conn.commit()
            logger.info(f"Database initialized at {self.db_path}")

        except Exception as e:
            logger.error(f"Failed to initialize database: {e}")
            raise
        finally:
            conn.close()

    def save_items(self, items: List[ContentItem]) -> int:
        """
        Save items to database (upsert).

        Args:
            items: List of content items to save

        Returns:
            Number of items saved/updated
        """
        conn = self._get_connection()
        count = 0

        try:
            cursor = conn.cursor()

            for item in items:
                # Convert metadata to JSON
                metadata_json = json.dumps(item.metadata) if item.metadata else None
                
                # Convert tags to JSON array
                tags_json = json.dumps(item.ai_tags) if item.ai_tags else None

                # Upsert item
                cursor.execute("""
                    INSERT INTO items (
                        id, title, url, source_type, content, author,
                        published_at, fetched_at, score, comments,
                        ai_score, ai_reason, ai_summary, ai_tags, metadata
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(url) DO UPDATE SET
                        title = excluded.title,
                        content = excluded.content,
                        author = excluded.author,
                        score = excluded.score,
                        comments = excluded.comments,
                        ai_score = excluded.ai_score,
                        ai_reason = excluded.ai_reason,
                        ai_summary = excluded.ai_summary,
                        ai_tags = excluded.ai_tags,
                        metadata = excluded.metadata,
                        updated_at = CURRENT_TIMESTAMP
                """, (
                    item.id,
                    item.title,
                    str(item.url),
                    item.source_type.value,
                    item.content,
                    item.author,
                    item.published_at.isoformat() if isinstance(item.published_at, datetime) else None,
                    datetime.now(timezone.utc).isoformat(),
                    item.score or 0,
                    item.comments or 0,
                    item.ai_score,
                    item.ai_reason,
                    item.ai_summary,
                    tags_json,
                    metadata_json,
                ))

                count += 1

            conn.commit()
            logger.info(f"Saved {count} items to database")

        except Exception as e:
            logger.error(f"Failed to save items: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

        return count

    def get_items(
        self,
        limit: int = 50,
        offset: int = 0,
        min_score: Optional[float] = None,
        source_type: Optional[str] = None,
        since: Optional[datetime] = None,
    ) -> List[dict]:
        """
        Query items from database.

        Args:
            limit: Maximum number of items to return
            offset: Offset for pagination
            min_score: Minimum AI score filter
            source_type: Filter by source type
            since: Only items published after this date

        Returns:
            List of item dictionaries
        """
        conn = self._get_connection()
        
        try:
            cursor = conn.cursor()

            # Build query dynamically
            query = "SELECT * FROM items WHERE 1=1"
            params = []

            if min_score is not None:
                query += " AND ai_score >= ?"
                params.append(min_score)

            if source_type:
                query += " AND source_type = ?"
                params.append(source_type)

            if since:
                query += " AND published_at >= ?"
                params.append(since.isoformat())

            query += " ORDER BY ai_score DESC, published_at DESC"
            query += " LIMIT ? OFFSET ?"
            params.extend([limit, offset])

            cursor.execute(query, params)
            rows = cursor.fetchall()

            # Convert rows to dictionaries
            items = [dict(row) for row in rows]

            # Parse JSON fields
            for item in items:
                if item.get("ai_tags"):
                    try:
                        item["ai_tags"] = json.loads(item["ai_tags"])
                    except:
                        item["ai_tags"] = []
                
                if item.get("metadata"):
                    try:
                        item["metadata"] = json.loads(item["metadata"])
                    except:
                        item["metadata"] = {}

            logger.info(f"Retrieved {len(items)} items from database")
            return items

        except Exception as e:
            logger.error(f"Failed to query items: {e}")
            raise
        finally:
            conn.close()

    def log_run(
        self,
        started_at: datetime,
        status: str,
        items_fetched: int = 0,
        items_processed: int = 0,
        error_message: Optional[str] = None,
        config_snapshot: Optional[dict] = None,
    ) -> int:
        """
        Log a pipeline run.

        Args:
            started_at: Run start time
            status: Run status (success/failed)
            items_fetched: Number of items fetched
            items_processed: Number of items processed
            error_message: Error message if failed
            config_snapshot: Configuration snapshot

        Returns:
            Run ID
        """
        conn = self._get_connection()
        
        try:
            cursor = conn.cursor()

            config_json = json.dumps(config_snapshot) if config_snapshot else None

            cursor.execute("""
                INSERT INTO runs (
                    started_at, completed_at, status,
                    items_fetched, items_processed,
                    error_message, config_snapshot
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                started_at.isoformat(),
                datetime.now(timezone.utc).isoformat(),
                status,
                items_fetched,
                items_processed,
                error_message,
                config_json,
            ))

            run_id = cursor.lastrowid
            conn.commit()

            logger.info(f"Logged run #{run_id} with status: {status}")
            return run_id

        except Exception as e:
            logger.error(f"Failed to log run: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_run_history(self, limit: int = 20) -> List[dict]:
        """
        Get recent run history.

        Args:
            limit: Maximum number of runs to return

        Returns:
            List of run records
        """
        conn = self._get_connection()
        
        try:
            cursor = conn.cursor()

            cursor.execute("""
                SELECT * FROM runs 
                ORDER BY started_at DESC 
                LIMIT ?
            """, (limit,))

            rows = cursor.fetchall()
            runs = [dict(row) for row in rows]

            return runs

        except Exception as e:
            logger.error(f"Failed to get run history: {e}")
            raise
        finally:
            conn.close()

    def cleanup_old_items(self, retention_days: int = 90) -> int:
        """
        Remove items older than retention period.

        Args:
            retention_days: Number of days to retain

        Returns:
            Number of items deleted
        """
        conn = self._get_connection()
        
        try:
            cursor = conn.cursor()

            cutoff_date = datetime.now(timezone.utc).replace(
                hour=0, minute=0, second=0, microsecond=0
            )
            cutoff_date = cutoff_date.replace(
                day=cutoff_date.day - retention_days
            )

            cursor.execute("""
                DELETE FROM items 
                WHERE published_at < ?
            """, (cutoff_date.isoformat(),))

            deleted_count = cursor.rowcount
            conn.commit()

            logger.info(f"Cleaned up {deleted_count} items older than {retention_days} days")
            return deleted_count

        except Exception as e:
            logger.error(f"Failed to cleanup old items: {e}")
            conn.rollback()
            raise
        finally:
            conn.close()

    def get_stats(self) -> dict:
        """
        Get database statistics.

        Returns:
            Dictionary with statistics
        """
        conn = self._get_connection()
        
        try:
            cursor = conn.cursor()

            # Total items
            cursor.execute("SELECT COUNT(*) FROM items")
            total_items = cursor.fetchone()[0]

            # Items by source
            cursor.execute("""
                SELECT source_type, COUNT(*) as count 
                FROM items 
                GROUP BY source_type 
                ORDER BY count DESC
            """)
            items_by_source = dict(cursor.fetchall())

            # Average AI score
            cursor.execute("SELECT AVG(ai_score) FROM items WHERE ai_score IS NOT NULL")
            avg_score_row = cursor.fetchone()
            avg_score = avg_score_row[0] if avg_score_row[0] else 0

            # Recent runs
            cursor.execute("SELECT COUNT(*) FROM runs")
            total_runs = cursor.fetchone()[0]

            return {
                "total_items": total_items,
                "items_by_source": items_by_source,
                "average_ai_score": round(avg_score, 2),
                "total_runs": total_runs,
            }

        except Exception as e:
            logger.error(f"Failed to get stats: {e}")
            raise
        finally:
            conn.close()
