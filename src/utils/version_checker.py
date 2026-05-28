"""
Version Checker for NewsRader

Checks for updates by comparing local version with remote GitHub releases.
Inspired by TrendRadar's version checking system (v1.0.0+).

Features:
- Remote version check via GitHub API
- Update notifications in logs and reports
- Configurable check frequency
- Graceful fallback on network errors
"""

import logging
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Tuple

import httpx

logger = logging.getLogger(__name__)


class VersionChecker:
    """
    Checks for NewsRader updates from GitHub.
    
    Compares local version with latest release on GitHub
    and provides update notifications.
    """
    
    def __init__(
        self,
        repo_owner: str = "wen",  # Replace with actual owner
        repo_name: str = "NewsRader",
        version_file: str = "VERSION",
        check_interval_hours: int = 24
    ):
        """
        Initialize version checker.
        
        Args:
            repo_owner: GitHub repository owner
            repo_name: GitHub repository name
            version_file: Path to local version file
            check_interval_hours: How often to check for updates
        """
        self.repo_owner = repo_owner
        self.repo_name = repo_name
        self.version_file = Path(version_file)
        self.check_interval = timedelta(hours=check_interval_hours)
        
        # State tracking
        self._last_check: Optional[datetime] = None
        self._latest_version: Optional[str] = None
        self._current_version: Optional[str] = None
        self._update_available: bool = False
        
        # GitHub API endpoint
        self.api_url = f"https://api.github.com/repos/{repo_owner}/{repo_name}/releases/latest"
        
        logger.info(f"Version checker initialized for {repo_owner}/{repo_name}")
    
    def get_local_version(self) -> str:
        """
        Get current local version from VERSION file.
        
        Returns:
            Version string (e.g., "1.0.0")
        """
        if self._current_version:
            return self._current_version
        
        try:
            if self.version_file.exists():
                version = self.version_file.read_text().strip()
                self._current_version = version
                logger.debug(f"Local version: {version}")
                return version
            else:
                logger.warning(f"Version file not found: {self.version_file}")
                self._current_version = "0.0.0"
                return "0.0.0"
        except Exception as e:
            logger.error(f"Failed to read version file: {e}")
            self._current_version = "0.0.0"
            return "0.0.0"
    
    async def check_for_updates(self, force: bool = False) -> Dict:
        """
        Check for updates from GitHub.
        
        Args:
            force: Force check even if recently checked
            
        Returns:
            Dictionary with update information
        """
        now = datetime.now()
        
        # Check if we should skip (rate limiting)
        if not force and self._last_check:
            time_since_check = now - self._last_check
            if time_since_check < self.check_interval:
                logger.debug(
                    f"Skipping version check (last checked "
                    f"{time_since_check.seconds // 3600}h ago)"
                )
                return self._get_cached_result()
        
        # Perform check
        result = await self._fetch_latest_version()
        
        # Update state
        self._last_check = now
        
        return result
    
    async def _fetch_latest_version(self) -> Dict:
        """
        Fetch latest version from GitHub API.
        
        Returns:
            Dictionary with version information
        """
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                response = await client.get(self.api_url)
                
                if response.status_code == 200:
                    data = response.json()
                    latest_version = data.get('tag_name', '').lstrip('v')
                    
                    if not latest_version:
                        logger.warning("No version tag found in GitHub response")
                        return self._create_error_result("No version tag found")
                    
                    self._latest_version = latest_version
                    
                    # Compare versions
                    current = self.get_local_version()
                    update_available = self._compare_versions(current, latest_version)
                    self._update_available = update_available
                    
                    result = {
                        'success': True,
                        'current_version': current,
                        'latest_version': latest_version,
                        'update_available': update_available,
                        'release_url': data.get('html_url', ''),
                        'release_notes': data.get('body', '')[:500],  # First 500 chars
                        'published_at': data.get('published_at', ''),
                        'checked_at': datetime.now().isoformat()
                    }
                    
                    if update_available:
                        logger.info(
                            f"🎉 Update available! "
                            f"Current: {current} → Latest: {latest_version}"
                        )
                        logger.info(
                            f"Release notes: {result['release_notes'][:200]}..."
                        )
                    else:
                        logger.debug(f"Already up to date (v{current})")
                    
                    return result
                
                elif response.status_code == 404:
                    logger.warning("Repository or releases not found on GitHub")
                    return self._create_error_result("Repository not found")
                
                else:
                    logger.error(
                        f"GitHub API error: {response.status_code} - {response.text}"
                    )
                    return self._create_error_result(
                        f"API error: {response.status_code}"
                    )
        
        except httpx.TimeoutException:
            logger.warning("GitHub API timeout, skipping version check")
            return self._create_error_result("Timeout")
        
        except httpx.NetworkError as e:
            logger.warning(f"Network error checking version: {e}")
            return self._create_error_result("Network error")
        
        except Exception as e:
            logger.error(f"Unexpected error checking version: {e}")
            return self._create_error_result(str(e))
    
    def _compare_versions(self, current: str, latest: str) -> bool:
        """
        Compare two version strings.
        
        Args:
            current: Current version (e.g., "1.2.3")
            latest: Latest version (e.g., "1.3.0")
            
        Returns:
            True if update is available
        """
        try:
            # Parse version numbers
            current_parts = [int(x) for x in current.split('.')]
            latest_parts = [int(x) for x in latest.split('.')]
            
            # Pad shorter version with zeros
            max_len = max(len(current_parts), len(latest_parts))
            current_parts.extend([0] * (max_len - len(current_parts)))
            latest_parts.extend([0] * (max_len - len(latest_parts)))
            
            # Compare component by component
            for curr, latest in zip(current_parts, latest_parts):
                if latest > curr:
                    return True
                elif latest < curr:
                    return False
            
            return False  # Versions are equal
        
        except (ValueError, AttributeError) as e:
            logger.warning(f"Failed to compare versions: {e}")
            return False
    
    def _get_cached_result(self) -> Dict:
        """Get cached check result."""
        return {
            'success': True,
            'current_version': self._current_version or "0.0.0",
            'latest_version': self._latest_version or self._current_version or "0.0.0",
            'update_available': self._update_available,
            'cached': True,
            'last_check': self._last_check.isoformat() if self._last_check else None
        }
    
    def _create_error_result(self, error: str) -> Dict:
        """Create error result dictionary."""
        return {
            'success': False,
            'error': error,
            'current_version': self.get_local_version(),
            'latest_version': None,
            'update_available': False,
            'checked_at': datetime.now().isoformat()
        }
    
    def get_update_message(self) -> Optional[str]:
        """
        Get formatted update notification message.
        
        Returns:
            Formatted message string or None if no update
        """
        if not self._update_available or not self._latest_version:
            return None
        
        current = self._current_version or "unknown"
        latest = self._latest_version
        
        message = (
            f"\n{'='*60}\n"
            f"🎉 NEWSRADER UPDATE AVAILABLE!\n"
            f"{'='*60}\n"
            f"Current version: {current}\n"
            f"Latest version:  {latest}\n"
            f"\n"
            f"To update:\n"
            f"  git pull origin main\n"
            f"  pip install -r requirements.txt\n"
            f"{'='*60}\n"
        )
        
        return message
    
    def should_show_notification(self) -> bool:
        """
        Check if update notification should be shown.
        
        Returns:
            True if notification should be displayed
        """
        return self._update_available and self._latest_version is not None


async def check_version(config: Dict = None) -> Dict:
    """
    Convenience function to check version with default settings.
    
    Args:
        config: Optional configuration dictionary
        
    Returns:
        Version check result dictionary
    """
    if config is None:
        config = {}
    
    checker = VersionChecker(
        repo_owner=config.get('repo_owner', 'wen'),
        repo_name=config.get('repo_name', 'NewsRader'),
        version_file=config.get('version_file', 'VERSION'),
        check_interval_hours=config.get('check_interval_hours', 24)
    )
    
    return await checker.check_for_updates()
