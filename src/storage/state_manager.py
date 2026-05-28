"""State management for tracking sent items and preventing duplicates.

This module provides persistent state tracking inspired by follow-builders:
1. Track which items have been sent
2. Manage delivery history
3. Prevent duplicate sends across runs
4. Store user preferences and configuration
"""

import json
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta

from src.models import ContentItem


class StateManager:
    """Manage persistent state for NewsRader."""

    def __init__(self, state_file: str = "data/state.json"):
        """Initialize state manager.

        Args:
            state_file: Path to state JSON file
        """
        self.state_file = Path(state_file)
        self.state_file.parent.mkdir(parents=True, exist_ok=True)
        self.state = self._load_state()

    def _load_state(self) -> Dict[str, Any]:
        """Load state from file.

        Returns:
            State dictionary
        """
        if self.state_file.exists():
            try:
                with open(self.state_file, "r", encoding="utf-8") as f:
                    return json.load(f)
            except (json.JSONDecodeError, IOError):
                pass

        return {
            "sent_items": {},  # item_id -> timestamp
            "delivery_history": [],  # list of delivery records
            "preferences": {},  # user preferences
            "last_run": None,
        }

    def save_state(self) -> None:
        """Save current state to file."""
        try:
            with open(self.state_file, "w", encoding="utf-8") as f:
                json.dump(self.state, f, indent=2, ensure_ascii=False)
        except IOError as e:
            print(f"Warning: Failed to save state: {e}")

    def mark_item_sent(self, item_id: str) -> None:
        """Mark an item as sent.

        Args:
            item_id: Unique item identifier
        """
        self.state["sent_items"][item_id] = datetime.now().isoformat()
        self.save_state()

    def is_item_sent(self, item_id: str) -> bool:
        """Check if an item has already been sent.

        Args:
            item_id: Unique item identifier

        Returns:
            True if item was sent before
        """
        return item_id in self.state["sent_items"]

    def get_unsent_items(self, items: List[ContentItem]) -> List[ContentItem]:
        """Filter items to only include unsent ones.

        Args:
            items: List of content items

        Returns:
            List of items not yet sent
        """
        return [item for item in items if not self.is_item_sent(str(item.id))]

    def record_delivery(
        self,
        method: str,
        item_count: int,
        success: bool = True,
        error: Optional[str] = None,
    ) -> None:
        """Record a delivery attempt.

        Args:
            method: Delivery method (webhook, email, etc.)
            item_count: Number of items delivered
            success: Whether delivery succeeded
            error: Error message if failed
        """
        record = {
            "timestamp": datetime.now().isoformat(),
            "method": method,
            "item_count": item_count,
            "success": success,
            "error": error,
        }

        self.state["delivery_history"].append(record)

        # Keep only last 100 records
        if len(self.state["delivery_history"]) > 100:
            self.state["delivery_history"] = self.state["delivery_history"][-100:]

        self.state["last_run"] = datetime.now().isoformat()
        self.save_state()

    def cleanup_old_entries(self, ttl_days: int = 30) -> None:
        """Remove old entries from state.

        Args:
            ttl_days: Time-to-live in days for sent items
        """
        cutoff = datetime.now() - timedelta(days=ttl_days)
        cutoff_iso = cutoff.isoformat()

        # Remove old sent items
        self.state["sent_items"] = {
            item_id: timestamp
            for item_id, timestamp in self.state["sent_items"].items()
            if timestamp > cutoff_iso
        }

        self.save_state()

    def get_preferences(self) -> Dict[str, Any]:
        """Get user preferences.

        Returns:
            Preferences dictionary
        """
        return self.state.get("preferences", {})

    def set_preference(self, key: str, value: Any) -> None:
        """Set a user preference.

        Args:
            key: Preference key
            value: Preference value
        """
        self.state["preferences"][key] = value
        self.save_state()

    def get_stats(self) -> Dict[str, Any]:
        """Get statistics about state.

        Returns:
            Statistics dictionary
        """
        now = datetime.now()
        one_day_ago = (now - timedelta(days=1)).isoformat()
        seven_days_ago = (now - timedelta(days=7)).isoformat()

        # Count recent deliveries
        recent_deliveries = [
            d
            for d in self.state["delivery_history"]
            if d["timestamp"] > seven_days_ago
        ]

        successful = sum(1 for d in recent_deliveries if d["success"])
        failed = sum(1 for d in recent_deliveries if not d["success"])

        return {
            "total_sent_items": len(self.state["sent_items"]),
            "recent_deliveries_7d": len(recent_deliveries),
            "successful_deliveries_7d": successful,
            "failed_deliveries_7d": failed,
            "last_run": self.state.get("last_run"),
        }
