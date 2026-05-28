"""
Timeline-Based Scheduling System

Implements sophisticated scheduling with preset templates, per-period configuration,
and intelligent time-aware behavior. Inspired by TrendRadar's timeline.yaml system.

Features:
- 5 preset templates (always_on, morning_evening, office_hours, night_owl, custom)
- Per-period mode and filter configuration
- Cross-midnight time support
- Weekday/weekend differentiation
- Conflict detection and validation
"""

import logging
from datetime import datetime, time, timedelta
from enum import Enum
from typing import Any, Dict, List, Optional, Tuple

logger = logging.getLogger(__name__)


class SchedulePreset(str, Enum):
    """Built-in schedule presets."""
    ALWAYS_ON = "always_on"
    MORNING_EVENING = "morning_evening"
    OFFICE_HOURS = "office_hours"
    NIGHT_OWL = "night_owl"
    CUSTOM = "custom"


class TimePeriod:
    """Represents a scheduled time period with configuration."""
    
    def __init__(
        self,
        name: str,
        start_time: str,
        end_time: str,
        days: List[str],
        mode: str = "incremental",
        filter_method: str = "keyword",
        ai_interests: Optional[str] = None,
        once_per_period: bool = True
    ):
        self.name = name
        self.start_time = self._parse_time(start_time)
        self.end_time = self._parse_time(end_time)
        self.days = [d.lower() for d in days]  # mon, tue, wed, thu, fri, sat, sun
        self.mode = mode  # daily, current, incremental
        self.filter_method = filter_method  # keyword, ai
        self.ai_interests = ai_interests
        self.once_per_period = once_per_period
        
        # State tracking
        self._last_execution: Optional[datetime] = None
    
    def _parse_time(self, time_str: str) -> time:
        """Parse time string (HH:MM) to time object."""
        parts = time_str.split(':')
        return time(int(parts[0]), int(parts[1]))
    
    def is_active_now(self, now: Optional[datetime] = None) -> bool:
        """Check if this period is active at the given time."""
        if now is None:
            now = datetime.now()
        
        # Check day of week
        day_name = now.strftime('%a').lower()  # mon, tue, etc.
        if day_name not in self.days:
            return False
        
        # Check time range (handles cross-midnight)
        current_time = now.time()
        
        if self.start_time <= self.end_time:
            # Normal range (e.g., 09:00-17:00)
            return self.start_time <= current_time <= self.end_time
        else:
            # Cross-midnight range (e.g., 22:00-01:00)
            return current_time >= self.start_time or current_time <= self.end_time
    
    def should_execute(self, now: Optional[datetime] = None) -> bool:
        """Determine if execution should happen based on once_per_period setting."""
        if not self.is_active_now(now):
            return False
        
        if now is None:
            now = datetime.now()
        
        if not self.once_per_period:
            return True
        
        # Check if already executed in this period
        if self._last_execution is None:
            return True
        
        # Calculate period boundaries
        period_start = self._get_period_start(now)
        
        return self._last_execution < period_start
    
    def _get_period_start(self, now: datetime) -> datetime:
        """Get the start of the current period."""
        # For simplicity, treat each activation as a new period
        # More sophisticated logic could track calendar days, weeks, etc.
        if self._last_execution is None:
            return now
        
        # If we're in a new activation window, reset
        if not self.is_active_now(self._last_execution):
            return now
        
        return self._last_execution
    
    def mark_executed(self, now: Optional[datetime] = None):
        """Mark that execution has occurred."""
        if now is None:
            now = datetime.now()
        self._last_execution = now
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        return {
            'name': self.name,
            'start_time': self.start_time.strftime('%H:%M'),
            'end_time': self.end_time.strftime('%H:%M'),
            'days': self.days,
            'mode': self.mode,
            'filter_method': self.filter_method,
            'ai_interests': self.ai_interests,
            'once_per_period': self.once_per_period
        }


class TimelineScheduler:
    """
    Manages timeline-based scheduling with preset templates.
    
    Usage:
        scheduler = TimelineScheduler(config)
        if scheduler.should_execute():
            config = scheduler.get_current_config()
            # Run with this config
            scheduler.mark_executed()
    """
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.schedule_config = config.get('schedule', {})
        self.enabled = self.schedule_config.get('enabled', False)
        self.preset_name = self.schedule_config.get('preset', SchedulePreset.MORNING_EVENING.value)
        
        # Load periods from config or presets
        self.periods: List[TimePeriod] = []
        self._load_periods()
        
        logger.info(f"Timeline scheduler initialized (preset: {self.preset_name}, enabled: {self.enabled})")
    
    def _load_periods(self):
        """Load time periods from configuration or presets."""
        if not self.enabled:
            logger.debug("Scheduler disabled, no periods loaded")
            return

        schedule_config = self.config.get('schedule', {})
        custom_periods = schedule_config.get('periods', [])

        if custom_periods:
            self.periods = [self._create_period(p) for p in custom_periods]
            logger.info(f"Loaded {len(self.periods)} periods from config")
            return

        self.periods = self._load_preset(self.preset_name)
        logger.info(f"Loaded {len(self.periods)} periods from preset '{self.preset_name}'")
    
    def _load_preset(self, preset_name: str) -> List[TimePeriod]:
        """Load periods from a preset template."""
        presets = {
            SchedulePreset.ALWAYS_ON.value: self._preset_always_on(),
            SchedulePreset.MORNING_EVENING.value: self._preset_morning_evening(),
            SchedulePreset.OFFICE_HOURS.value: self._preset_office_hours(),
            SchedulePreset.NIGHT_OWL.value: self._preset_night_owl(),
            SchedulePreset.CUSTOM.value: [],
        }
        
        return presets.get(preset_name, presets[SchedulePreset.MORNING_EVENING.value])
    
    def _preset_always_on(self) -> List[TimePeriod]:
        """Always-on monitoring (no time restrictions)."""
        return [
            TimePeriod(
                name="全天监控",
                start_time="00:00",
                end_time="23:59",
                days=["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
                mode="incremental",
                filter_method="keyword",
                once_per_period=False
            )
        ]
    
    def _preset_morning_evening(self) -> List[TimePeriod]:
        """Morning-evening split (recommended default)."""
        return [
            TimePeriod(
                name="全天增量监控",
                start_time="06:00",
                end_time="19:00",
                days=["mon", "tue", "wed", "thu", "fri"],
                mode="incremental",
                filter_method="keyword",
                once_per_period=True
            ),
            TimePeriod(
                name="晚间汇总",
                start_time="19:00",
                end_time="21:00",
                days=["mon", "tue", "wed", "thu", "fri"],
                mode="daily",
                filter_method="ai",
                once_per_period=True
            ),
            TimePeriod(
                name="周末自由推送",
                start_time="09:00",
                end_time="21:00",
                days=["sat", "sun"],
                mode="incremental",
                filter_method="keyword",
                once_per_period=True
            )
        ]
    
    def _preset_office_hours(self) -> List[TimePeriod]:
        """Office hours monitoring."""
        return [
            TimePeriod(
                name="到岗速览",
                start_time="08:00",
                end_time="09:30",
                days=["mon", "tue", "wed", "thu", "fri"],
                mode="current",
                filter_method="keyword",
                once_per_period=True
            ),
            TimePeriod(
                name="午间热点",
                start_time="12:00",
                end_time="13:00",
                days=["mon", "tue", "wed", "thu", "fri"],
                mode="current",
                filter_method="keyword",
                once_per_period=True
            ),
            TimePeriod(
                name="收工汇总",
                start_time="17:30",
                end_time="18:30",
                days=["mon", "tue", "wed", "thu", "fri"],
                mode="daily",
                filter_method="ai",
                once_per_period=True
            ),
            TimePeriod(
                name="周末增量",
                start_time="10:00",
                end_time="20:00",
                days=["sat", "sun"],
                mode="incremental",
                filter_method="keyword",
                once_per_period=True
            )
        ]
    
    def _preset_night_owl(self) -> List[TimePeriod]:
        """Night owl schedule (cross-midnight support)."""
        return [
            TimePeriod(
                name="午后速览",
                start_time="14:00",
                end_time="15:00",
                days=["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
                mode="current",
                filter_method="keyword",
                once_per_period=True
            ),
            TimePeriod(
                name="深夜汇总",
                start_time="22:00",
                end_time="01:00",  # Cross-midnight!
                days=["mon", "tue", "wed", "thu", "fri", "sat", "sun"],
                mode="daily",
                filter_method="ai",
                once_per_period=True
            )
        ]
    
    def _create_period(self, period_data: Dict[str, Any]) -> TimePeriod:
        """Create a TimePeriod from dictionary data."""
        return TimePeriod(
            name=period_data.get('name', 'Unnamed Period'),
            start_time=period_data.get('start_time', '00:00'),
            end_time=period_data.get('end_time', '23:59'),
            days=period_data.get('days', ['mon', 'tue', 'wed', 'thu', 'fri']),
            mode=period_data.get('mode', 'incremental'),
            filter_method=period_data.get('filter_method', 'keyword'),
            ai_interests=period_data.get('ai_interests'),
            once_per_period=period_data.get('once_per_period', True)
        )
    
    def should_execute(self, now: Optional[datetime] = None) -> bool:
        """
        Check if any period is currently active and ready for execution.
        
        Returns:
            True if execution should proceed, False otherwise
        """
        if not self.enabled:
            logger.debug("Scheduler disabled, allowing execution")
            return True
        
        if now is None:
            now = datetime.now()
        
        for period in self.periods:
            if period.should_execute(now):
                logger.debug(f"Period '{period.name}' is active and ready")
                return True
        
        logger.debug("No active periods, skipping execution")
        return False
    
    def get_current_period(self, now: Optional[datetime] = None) -> Optional[TimePeriod]:
        """Get the currently active period."""
        if now is None:
            now = datetime.now()
        
        for period in self.periods:
            if period.is_active_now(now):
                return period
        
        return None
    
    def get_current_config(self, now: Optional[datetime] = None) -> Dict[str, Any]:
        """
        Get configuration overrides for the current period.
        
        Returns:
            Dictionary with config overrides (mode, filter settings, etc.)
        """
        period = self.get_current_period(now)
        
        if not period:
            return {}
        
        overrides = {
            'report': {
                'mode': period.mode
            },
            'filter': {
                'method': period.filter_method
            }
        }
        
        if period.ai_interests:
            overrides['paths'] = {
                'ai_interests': f"config/custom/ai/{period.ai_interests}.txt"
            }
        
        return overrides
    
    def mark_executed(self, now: Optional[datetime] = None):
        """Mark that execution has occurred for the current period."""
        period = self.get_current_period(now)
        if period:
            period.mark_executed(now)
            logger.info(f"Marked period '{period.name}' as executed")
    
    def validate(self) -> List[str]:
        """
        Validate schedule configuration for conflicts and errors.
        
        Returns:
            List of validation error messages (empty if valid)
        """
        errors = []
        
        if not self.enabled:
            return errors
        
        # Check for time overlaps on same days
        for i, p1 in enumerate(self.periods):
            for j, p2 in enumerate(self.periods):
                if i >= j:
                    continue
                
                # Check if periods share any days
                common_days = set(p1.days) & set(p2.days)
                if not common_days:
                    continue
                
                # Check time overlap
                if self._times_overlap(p1, p2):
                    errors.append(
                        f"Time conflict: '{p1.name}' and '{p2.name}' overlap on {', '.join(common_days)}"
                    )
        
        return errors
    
    def _times_overlap(self, p1: TimePeriod, p2: TimePeriod) -> bool:
        """Check if two periods have overlapping time ranges."""
        # Simple overlap check (doesn't handle all cross-midnight cases perfectly)
        if p1.start_time <= p1.end_time and p2.start_time <= p2.end_time:
            # Both normal ranges
            return not (p1.end_time < p2.start_time or p2.end_time < p1.start_time)
        
        # Handle cross-midnight cases (simplified)
        return True  # Conservative: assume overlap if either crosses midnight
    
    def get_status(self) -> Dict[str, Any]:
        """Get scheduler status information."""
        return {
            'enabled': self.enabled,
            'preset': self.preset_name,
            'periods': [p.to_dict() for p in self.periods],
            'validation_errors': self.validate()
        }
