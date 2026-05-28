"""Configuration loader for NewsRader - JSON only"""

import os
import json
from pathlib import Path
from typing import Dict, Any, Optional
from dotenv import load_dotenv

from .utils.logger import logger


load_dotenv()


class ConfigLoader:
    """
    Load and manage configuration from JSON file and environment variables.

    Single config file: config.json
    """

    def __init__(self, config_dir: str = "."):
        """
        Initialize configuration loader.

        Args:
            config_dir: Directory containing configuration files
        """
        self.config_dir = Path(config_dir)
        self.config: Dict[str, Any] = {}

        logger.debug(f"ConfigLoader initialized with config_dir: {config_dir}")

    def load(self) -> Dict[str, Any]:
        """
        Load configuration from JSON file.

        Returns:
            Configuration dictionary
        """
        config_path = self.config_dir / "config.json"

        if config_path.exists():
            logger.info("Loading configuration from config.json")
            raw_config = self._load_json_config(config_path)
            self.config = self._flatten_config(raw_config)
        else:
            logger.warning("No configuration file found, using defaults")
            logger.info("Tip: Copy config.example.json to config.json to customize")
            self.config = self._get_default_config()

        self.config = self._apply_env_overrides(self.config)
        self._validate_and_set_defaults(self.config)

        logger.info("Configuration loaded successfully")
        logger.debug(f"AI Provider: {self.config.get('ai', {}).get('provider', 'unknown')}")
        logger.debug(f"Sources enabled: {self._count_enabled_sources()}")

        return self.config

    def _flatten_config(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Flatten nested 'sources' structure for backward compatibility.

        Converts:
          {"sources": {"hackernews": {...}, "rss": [...]}}
        To:
          {"hackernews": {...}, "rss": {"enabled": true, "feeds": [...]}, "sources": {...}}

        Args:
            config: Configuration with nested 'sources'

        Returns:
            Flattened configuration
        """
        flattened = config.copy()

        if 'sources' in config:
            sources = config['sources']

            for key, value in sources.items():
                if key not in flattened:
                    if key == 'rss' and isinstance(value, list):
                        flattened[key] = {
                            'enabled': True,
                            'feeds': value
                        }
                    elif key == 'github' and isinstance(value, dict):
                        # GitHub sources is already a dict, just pass through
                        flattened[key] = value
                    else:
                        flattened[key] = value

            logger.debug(f"Flattened sources: {list(sources.keys())}")

        return flattened

    def _load_json_config(self, filepath: Path) -> Dict[str, Any]:
        """
        Load configuration from JSON file.

        Args:
            filepath: Path to JSON file

        Returns:
            Parsed JSON as dictionary
        """
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                config = json.load(f)
                logger.info(f"Loaded configuration from {filepath}")
                return config
        except json.JSONDecodeError as e:
            logger.error(f"Invalid JSON in {filepath}: {e}")
            logger.error("Please fix the JSON syntax or use config.example.json as template")
            raise
        except Exception as e:
            logger.error(f"Failed to load {filepath}: {e}")
            raise

    def _apply_env_overrides(self, config: Dict[str, Any]) -> Dict[str, Any]:
        """
        Override configuration values with environment variables.

        Args:
            config: Configuration dictionary

        Returns:
            Configuration with env var overrides applied
        """
        config.setdefault('ai', {})
        config.setdefault('notifications', {})
        config.setdefault('notifications', {}).setdefault('webhooks', {})

        webhook_mappings = {
            'FEISHU_WEBHOOK_URL': ('feishu', 'url'),
            'FEISHU_SECRET': ('feishu', 'secret'),
            'DINGTALK_WEBHOOK_URL': ('dingtalk', 'url'),
            'DINGTALK_SECRET': ('dingtalk', 'secret'),
            'DISCORD_WEBHOOK_URL': ('discord', 'url'),
            'SLACK_WEBHOOK_URL': ('slack', 'url'),
        }

        for env_var, (platform, field) in webhook_mappings.items():
            if value := os.getenv(env_var):
                config['notifications']['webhooks'].setdefault(platform, {})
                config['notifications']['webhooks'][platform][field] = value
                if field == 'url':
                    config['notifications']['webhooks'][platform]['enabled'] = True

        return config

    def _validate_and_set_defaults(self, config: Dict[str, Any]):
        """
        Validate configuration and set defaults for missing required fields.

        Args:
            config: Configuration dictionary to validate
        """
        if 'ai' not in config:
            config['ai'] = {}

        ai_config = config['ai']
        ai_config.setdefault('enabled', True)
        ai_config.setdefault('provider', 'deepseek')
        ai_config.setdefault('model', 'deepseek/deepseek-chat')
        ai_config.setdefault('api_key_env', 'DEEPSEEK_API_KEY')
        ai_config.setdefault('temperature', 0.3)
        ai_config.setdefault('max_tokens', 4096)
        ai_config.setdefault('throttle_sec', 0.0)
        ai_config.setdefault('languages', ['en', 'zh'])

        if 'sources' not in config:
            config['sources'] = {}

        sources = config['sources']

        if 'hackernews' not in sources:
            sources['hackernews'] = {}
        sources['hackernews'].setdefault('enabled', True)
        sources['hackernews'].setdefault('fetch_top_stories', 30)
        sources['hackernews'].setdefault('min_score', 100)

        sources.setdefault('rss', [])

        if 'reddit' not in sources:
            sources['reddit'] = {}
        sources['reddit'].setdefault('enabled', False)
        sources['reddit'].setdefault('subreddits', [])

        if 'github' not in sources:
            sources['github'] = {}
        sources['github'].setdefault('enabled', False)
        sources['github'].setdefault('sources', [])

        if 'filtering' not in config:
            config['filtering'] = {}

        filtering = config['filtering']
        filtering.setdefault('ai_score_threshold', 7.0)
        filtering.setdefault('time_window_hours', 24)
        filtering.setdefault('max_items_per_source', 50)

        if 'output' not in config:
            config['output'] = {}

        output = config['output']
        output.setdefault('format', ['markdown'])
        output.setdefault('directory', 'data/output')
        output.setdefault('filename_pattern', 'briefing-{date}.md')
        output.setdefault('include_summary', True)
        output.setdefault('include_raw_items', False)

        if 'notifications' not in config:
            config['notifications'] = {}

        notifications = config['notifications']

        if 'email' not in notifications:
            notifications['email'] = {}
        notifications['email'].setdefault('enabled', False)

        if 'webhooks' not in notifications:
            notifications['webhooks'] = {}

        if 'schedule' not in config:
            config['schedule'] = {}
        config['schedule'].setdefault('enabled', False)
        config['schedule'].setdefault('preset', 'morning_evening')
        config['schedule'].setdefault('periods', [])

        if 'logging' not in config:
            config['logging'] = {}
        config['logging'].setdefault('level', 'INFO')
        config['logging'].setdefault('file', 'data/newsrader.log')
        config['logging'].setdefault('max_size_mb', 10)
        config['logging'].setdefault('backup_count', 5)

        logger.debug("Configuration validation completed")

    def _count_enabled_sources(self) -> int:
        """Count number of enabled sources."""
        count = 0
        sources = self.config.get('sources', {})

        if sources.get('hackernews', {}).get('enabled'):
            count += 1

        rss_feeds = sources.get('rss', [])
        if isinstance(rss_feeds, list):
            count += sum(1 for feed in rss_feeds if feed.get('enabled'))

        reddit = sources.get('reddit', {})
        if reddit.get('enabled'):
            count += sum(1 for sub in reddit.get('subreddits', []) if sub.get('enabled'))

        github = sources.get('github', {})
        if github.get('enabled'):
            github_sources = github.get('sources', [])
            count += sum(1 for src in github_sources if src.get('enabled'))

        return count

    def _get_default_config(self) -> Dict[str, Any]:
        """Get default configuration."""
        return {
            'ai': {
                'provider': 'deepseek',
                'model': 'deepseek/deepseek-chat',
                'api_key_env': 'DEEPSEEK_API_KEY',
                'temperature': 0.3,
                'max_tokens': 4096,
                'throttle_sec': 0.0,
                'languages': ['en', 'zh']
            },
            'sources': {
                'hackernews': {
                    'enabled': True,
                    'fetch_top_stories': 30,
                    'min_score': 100
                },
                'rss': [],
                'reddit': {
                    'enabled': False,
                    'subreddits': []
                },
                'github': {
                    'enabled': False,
                    'sources': []
                }
            },
            'filtering': {
                'ai_score_threshold': 7.0,
                'time_window_hours': 24,
                'max_items_per_source': 50
            },
            'output': {
                'format': ['markdown'],
                'directory': 'data/output',
                'filename_pattern': 'briefing-{date}.md',
                'include_summary': True,
                'include_raw_items': False
            },
            'notifications': {
                'email': {'enabled': False},
                'webhooks': {}
            },
            'schedule': {
                'enabled': False,
                'preset': 'morning_evening',
                'periods': []
            },
            'logging': {
                'level': 'INFO',
                'file': 'data/newsrader.log',
                'max_size_mb': 10,
                'backup_count': 5
            }
        }

    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-separated key.

        Args:
            key: Dot-separated key (e.g., 'ai.provider')
            default: Default value if key not found

        Returns:
            Configuration value or default
        """
        keys = key.split('.')
        value = self.config

        for k in keys:
            if isinstance(value, dict):
                value = value.get(k)
                if value is None:
                    return default
            else:
                return default

        return value


def load_config(config_dir: str = ".") -> Dict[str, Any]:
    """
    Convenience function to load configuration.

    Args:
        config_dir: Directory containing configuration files

    Returns:
        Loaded configuration dictionary
    """
    loader = ConfigLoader(config_dir)
    return loader.load()
