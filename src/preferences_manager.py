"""User preferences manager for NewsRader.

Handles loading user interests and dynamically configuring sources based on preferences.
"""

import json
import logging
import os
from pathlib import Path
from typing import Dict, List, Any, Optional, Set

logger = logging.getLogger(__name__)


class PreferencesManager:
    """Manage user interests and source preferences."""

    DEFAULT_PRESETS_PATH = "config/presets.json"
    DEFAULT_PREFERENCES_PATH = "config/user_preferences.json"

    def __init__(
        self,
        presets_path: Optional[str] = None,
        preferences_path: Optional[str] = None
    ):
        """Initialize preferences manager.

        Args:
            presets_path: Path to presets.json (interest domain definitions)
            preferences_path: Path to user_preferences.json (user selections)
        """
        self.presets_path = presets_path or self.DEFAULT_PRESETS_PATH
        self.preferences_path = preferences_path or self.DEFAULT_PREFERENCES_PATH
        self.presets: Dict[str, Any] = {}
        self.user_preferences: Dict[str, Any] = {}
        self._load_presets()
        self._load_user_preferences()

    def _load_presets(self):
        """Load presets.json with domain definitions."""
        try:
            path = Path(self.presets_path)
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    self.presets = json.load(f)
                logger.info(f"Loaded {len(self.presets.get('domains', []))} interest domains from presets")
            else:
                logger.warning(f"Presets file not found: {self.presets_path}")
                self.presets = {"domains": []}
        except Exception as e:
            logger.error(f"Failed to load presets: {e}")
            self.presets = {"domains": []}

    def _load_user_preferences(self):
        """Load user_preferences.json with user selections."""
        try:
            path = Path(self.preferences_path)
            if path.exists():
                with open(path, 'r', encoding='utf-8') as f:
                    self.user_preferences = json.load(f)
                logger.info(f"Loaded user preferences: {self.user_preferences.get('selected_domains', [])}")
            else:
                logger.info("No user preferences file found, using defaults")
                self.user_preferences = {"selected_domains": []}
        except Exception as e:
            logger.error(f"Failed to load user preferences: {e}")
            self.user_preferences = {"selected_domains": []}

    def save_user_preferences(self):
        """Save current user preferences to file."""
        try:
            path = Path(self.preferences_path)
            path.parent.mkdir(parents=True, exist_ok=True)
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(self.user_preferences, f, indent=2, ensure_ascii=False)
            logger.info(f"Saved user preferences to {self.preferences_path}")
        except Exception as e:
            logger.error(f"Failed to save user preferences: {e}")

    def get_available_domains(self) -> List[Dict[str, Any]]:
        """Get list of available interest domains.

        Returns:
            List of domain dictionaries with id, name, name_zh, keywords, sources
        """
        return self.presets.get('domains', [])

    def get_domain_by_id(self, domain_id: str) -> Optional[Dict[str, Any]]:
        """Get domain by its ID.

        Args:
            domain_id: Domain identifier

        Returns:
            Domain dict or None if not found
        """
        for domain in self.presets.get('domains', []):
            if domain.get('id') == domain_id:
                return domain
        return None

    def get_selected_domains(self) -> List[str]:
        """Get list of currently selected domain IDs.

        Returns:
            List of domain ID strings
        """
        return self.user_preferences.get('selected_domains', [])

    def set_selected_domains(self, domain_ids: List[str]):
        """Set selected domain IDs.

        Args:
            domain_ids: List of domain IDs to enable
        """
        self.user_preferences['selected_domains'] = domain_ids
        self.save_user_preferences()

    def add_domain(self, domain_id: str):
        """Add a domain to selected interests.

        Args:
            domain_id: Domain ID to add
        """
        if self.get_domain_by_id(domain_id):
            selected = self.get_selected_domains()
            if domain_id not in selected:
                selected.append(domain_id)
                self.set_selected_domains(selected)
                logger.info(f"Added domain '{domain_id}' to interests")
            else:
                logger.info(f"Domain '{domain_id}' already selected")
        else:
            logger.warning(f"Unknown domain ID: {domain_id}")

    def remove_domain(self, domain_id: str):
        """Remove a domain from selected interests.

        Args:
            domain_id: Domain ID to remove
        """
        selected = self.get_selected_domains()
        if domain_id in selected:
            selected.remove(domain_id)
            self.set_selected_domains(selected)
            logger.info(f"Removed domain '{domain_id}' from interests")
        else:
            logger.info(f"Domain '{domain_id}' not in selected interests")

    def get_sources_for_domains(self, domain_ids: List[str]) -> Dict[str, List[Dict[str, Any]]]:
        """Get all sources organized by type for given domains.

        Args:
            domain_ids: List of domain IDs

        Returns:
            Dict with keys 'rss', 'reddit', 'github', each containing list of source configs
        """
        sources = {
            'rss': [],
            'reddit': [],
            'github': []
        }

        for domain_id in domain_ids:
            domain = self.get_domain_by_id(domain_id)
            if not domain:
                continue

            for source in domain.get('sources', []):
                source_type = source.get('type', '')
                config = source.get('config', {})

                if source_type == 'rss':
                    sources['rss'].append(config)
                elif source_type == 'reddit_subreddit':
                    sources['reddit'].append(config)
                elif source_type in ('github_user', 'github_repo', 'repo_releases', 'user_events'):
                    sources['github'].append({
                        'type': source_type,
                        **config
                    })

        logger.debug(f"Collected sources for domains {domain_ids}: { {k: len(v) for k, v in sources.items()} }")
        return sources

    def get_all_enabled_sources(self) -> Dict[str, List[Dict[str, Any]]]:
        """Get all sources for currently selected domains.

        Returns:
            Dict with sources organized by type
        """
        return self.get_sources_for_domains(self.get_selected_domains())

    def select_all_domains(self):
        """Select all available domains."""
        all_ids = [d.get('id') for d in self.get_available_domains() if d.get('id')]
        self.set_selected_domains(all_ids)
        logger.info(f"Selected all {len(all_ids)} domains")

    def clear_all_domains(self):
        """Clear all selected domains."""
        self.set_selected_domains([])
        logger.info("Cleared all selected domains")

    def get_keywords_for_domains(self, domain_ids: List[str]) -> Set[str]:
        """Get all keywords for given domains.

        Args:
            domain_ids: List of domain IDs

        Returns:
            Set of keyword strings
        """
        keywords = set()
        for domain_id in domain_ids:
            domain = self.get_domain_by_id(domain_id)
            if domain:
                keywords.update(domain.get('keywords', []))
        return keywords

    def apply_to_config(self, config: Dict[str, Any], domain_ids: Optional[List[str]] = None) -> Dict[str, Any]:
        """Apply preferences to a configuration dict, enabling appropriate sources.

        Args:
            config: Base configuration dict
            domain_ids: Optional list of domain IDs to use (defaults to selected_domains)

        Returns:
            Modified configuration with sources enabled based on preferences
        """
        if domain_ids is None:
            domain_ids = self.get_selected_domains()

        if not domain_ids:
            logger.info("No domains selected, keeping original config sources")
            return config

        sources = self.get_sources_for_domains(domain_ids)

        modified_config = config.copy()
        if 'sources' not in modified_config:
            modified_config['sources'] = {}

        # Apply RSS sources
        if sources['rss']:
            modified_config['sources']['rss'] = sources['rss']
            logger.info(f"Configured {len(sources['rss'])} RSS sources from preferences")

        # Apply Reddit sources
        if sources['reddit']:
            reddit_sources = []
            for sub_config in sources['reddit']:
                reddit_sources.append({
                    'subreddit': sub_config.get('subreddit'),
                    'enabled': True,
                    'sort': sub_config.get('sort', 'hot'),
                    'fetch_limit': sub_config.get('fetch_limit', 10),
                    'min_score': sub_config.get('min_score', 50)
                })
            modified_config['sources']['reddit'] = {
                'enabled': True,
                'subreddits': reddit_sources
            }
            logger.info(f"Configured {len(sources['reddit'])} Reddit sources from preferences")

        # Apply GitHub sources
        if sources['github']:
            github_sources = []
            for gh_source in sources['github']:
                github_sources.append({
                    'type': gh_source.get('type', gh_source.get('config', {}).get('type', 'repo_releases')),
                    'owner': gh_source.get('owner'),
                    'repo': gh_source.get('repo'),
                    'username': gh_source.get('username'),
                    'enabled': True
                })
            modified_config['sources']['github'] = {
                'enabled': True,
                'sources': github_sources
            }
            logger.info(f"Configured {len(sources['github'])} GitHub sources from preferences")

        # Store selected domains in config for reference
        modified_config['_selected_domains'] = domain_ids

        return modified_config


def list_interests():
    """List all available interests/domains with their sources."""
    manager = PreferencesManager()
    domains = manager.get_available_domains()

    print("\n" + "=" * 70)
    print("📋 Available Interests / Domains")
    print("=" * 70)

    for domain in domains:
        domain_id = domain.get('id', 'unknown')
        name = domain.get('name', '')
        name_zh = domain.get('name_zh', '')
        keywords = domain.get('keywords', [])[:5]
        sources = domain.get('sources', [])

        print(f"\n🔹 {domain_id}")
        print(f"   {name} ({name_zh})")
        print(f"   Keywords: {', '.join(keywords)}...")
        print(f"   Sources: {len(sources)}")

        for src in sources[:3]:
            src_type = src.get('type', 'unknown')
            desc = src.get('description', src.get('config', {}).get('name', 'Unknown'))
            print(f"      - [{src_type}] {desc}")

        if len(sources) > 3:
            print(f"      ... and {len(sources) - 3} more")

    print("\n" + "=" * 70)
    print("💡 Usage: python run.py --interests ai-ml,systems,security")
    print("=" * 70 + "\n")


if __name__ == '__main__':
    list_interests()