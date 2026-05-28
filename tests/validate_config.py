#!/usr/bin/env python3
"""
Configuration Validator for NewsRader

Validates that all required configuration files and environment variables are set up correctly.

Usage:
    python validate_config.py
"""

import os
import sys
import json
from pathlib import Path
from dotenv import load_dotenv


def print_header(title: str):
    """Print a formatted header."""
    print(f"\n{'=' * 60}")
    print(f"  {title}")
    print(f"{'=' * 60}\n")


def print_success(message: str):
    """Print a success message."""
    print(f"[OK] {message}")


def print_warning(message: str):
    """Print a warning message."""
    print(f"[WARN] {message}")


def print_error(message: str):
    """Print an error message."""
    print(f"[ERROR] {message}")


def print_info(message: str):
    """Print an info message."""
    print(f"[INFO] {message}")


def check_file_exists(filepath: str, required: bool = True) -> bool:
    """Check if a file exists."""
    path = Path(filepath)
    if path.exists():
        print_success(f"{filepath} exists")
        return True
    else:
        if required:
            print_error(f"{filepath} not found (required)")
        else:
            print_warning(f"{filepath} not found (optional)")
        return False


def check_env_variable(var_name: str, required: bool = True) -> bool:
    """Check if an environment variable is set."""
    value = os.getenv(var_name)
    if value and value.strip() and 'your-' not in value.lower():
        print_success(f"{var_name} is configured")
        return True
    else:
        if required:
            print_error(f"{var_name} is not configured or uses placeholder value")
        else:
            print_warning(f"{var_name} is not configured (optional)")
        return False


def validate_json_file(filepath: str) -> dict | None:
    """Validate a JSON file and return its contents."""
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
        print_success(f"{filepath} is valid JSON")
        return data
    except FileNotFoundError:
        print_error(f"{filepath} not found")
        return None
    except json.JSONDecodeError as e:
        print_error(f"{filepath} has invalid JSON: {e}")
        return None


def validate_config_structure(config: dict) -> list[str]:
    """Validate the structure of config.json."""
    errors = []
    
    # Check AI configuration (new format with providers array)
    if 'ai' not in config:
        errors.append("Missing 'ai' section in config.json")
    else:
        ai = config['ai']
        if 'providers' not in ai or not isinstance(ai['providers'], list):
            errors.append("Missing or invalid 'ai.providers' in config.json (should be array)")
        elif len(ai['providers']) == 0:
            errors.append("'ai.providers' is empty - no AI providers configured")
    
    # Check sources configuration
    if 'sources' not in config:
        errors.append("Missing 'sources' section in config.json")
    else:
        sources = config['sources']
        # At least one source should be enabled
        has_enabled_source = False
        
        # Check Hacker News
        if 'hackernews' in sources and sources['hackernews'].get('enabled', False):
            has_enabled_source = True
        
        # Check RSS feeds
        if 'rss' in sources:
            for feed in sources['rss']:
                if feed.get('enabled', False):
                    has_enabled_source = True
                    break
        
        # Check Reddit
        if 'reddit' in sources and sources['reddit'].get('enabled', False):
            if sources['reddit'].get('subreddits'):
                for sub in sources['reddit']['subreddits']:
                    if sub.get('enabled', False):
                        has_enabled_source = True
                        break
        
        # Check GitHub (new format: { enabled: true, sources: [] })
        if 'github' in sources:
            github_config = sources['github']
            if github_config.get('enabled', False):
                github_sources = github_config.get('sources', [])
                if github_sources:
                    for source in github_sources:
                        if isinstance(source, dict) and source.get('enabled', False):
                            has_enabled_source = True
                            break
        
        if not has_enabled_source:
            errors.append("No sources are enabled in config.json")
    
    # Check filtering configuration
    if 'filtering' not in config:
        errors.append("Missing 'filtering' section in config.json")
    else:
        filtering = config['filtering']
        if 'ai_score_threshold' not in filtering:
            errors.append("Missing 'filtering.ai_score_threshold' in config.json")
        elif not (0 <= filtering['ai_score_threshold'] <= 10):
            errors.append("'filtering.ai_score_threshold' should be between 0 and 10")
    
    return errors


def main():
    """Main validation function."""
    print_header("NewsRader Configuration Validator")
    
    issues_found = False
    
    # Step 1: Check .env file
    print_header("Step 1: Checking Environment File (.env)")
    
    env_exists = check_file_exists('.env', required=True)
    if not env_exists:
        print_info("Run: cp .env.example .env")
        issues_found = True
    else:
        # Load environment variables
        load_dotenv()
        
        # Check for at least one AI provider
        print("\nChecking AI Provider API Keys:")
        ai_providers = [
            ('DEEPSEEK_API_KEY', True),
            ('OPENAI_API_KEY', False),
            ('GOOGLE_API_KEY', False),
            ('ANTHROPIC_API_KEY', False),
            ('DASHSCOPE_API_KEY', False),
        ]
        
        has_any_api_key = False
        for var_name, recommended in ai_providers:
            is_set = check_env_variable(var_name, required=False)
            if is_set:
                has_any_api_key = True
                if recommended:
                    print_info(f"  > {var_name} (recommended)")
        
        if not has_any_api_key:
            print_error("No AI provider API key is configured!")
            print_info("Add at least one API key to .env (e.g., DEEPSEEK_API_KEY)")
            issues_found = True
    
    # Step 2: Check config.json
    print_header("Step 2: Checking Configuration File (config.json)")
    
    config_exists = check_file_exists('config.json', required=True)
    if not config_exists:
        print_info("Run: cp config.example.json config.json")
        issues_found = True
    else:
        config = validate_json_file('config.json')
        if config:
            errors = validate_config_structure(config)
            if errors:
                print_warning("Configuration structure issues found:")
                for error in errors:
                    print(f"   - {error}")
                issues_found = True
            else:
                print_success("Configuration structure is valid")
                
                # Show AI providers summary
                ai = config.get('ai', {})
                providers = ai.get('providers', [])
                if providers:
                    print_info(f"  > AI Providers: {len(providers)} configured")
                    for p in providers[:5]:
                        provider_name = p.get('name', 'unknown')
                        model_name = p.get('model', 'default')
                        print_info(f"     - {provider_name}: {model_name}")
                    if len(providers) > 5:
                        print_info(f"     ... and {len(providers) - 5} more")
                
                # Show summary of enabled sources
                sources = config.get('sources', {})
                enabled_count = 0
                
                if sources.get('hackernews', {}).get('enabled'):
                    enabled_count += 1
                    print_info("  > Hacker News: enabled")
                
                rss_feeds = sources.get('rss', [])
                enabled_rss = sum(1 for feed in rss_feeds if feed.get('enabled'))
                if enabled_rss > 0:
                    enabled_count += 1
                    print_info(f"  > RSS Feeds: {enabled_rss} enabled")
                
                reddit = sources.get('reddit', {})
                if reddit.get('enabled'):
                    enabled_subs = sum(1 for sub in reddit.get('subreddits', []) if sub.get('enabled'))
                    if enabled_subs > 0:
                        enabled_count += 1
                        print_info(f"  > Reddit: {enabled_subs} subreddits enabled")
                
                github = sources.get('github', {})
                if github.get('enabled'):
                    github_sources = github.get('sources', [])
                    enabled_github = sum(1 for source in github_sources 
                                      if isinstance(source, dict) and source.get('enabled'))
                    if enabled_github > 0:
                        enabled_count += 1
                        print_info(f"  > GitHub: {enabled_github} repos/users enabled")
                
                if enabled_count == 0:
                    print_warning("No sources are currently enabled!")
                    issues_found = True
    
    # Step 3: Check presets.json
    print_header("Step 3: Checking Presets File (data/presets.json)")
    
    presets_exists = check_file_exists('data/presets.json', required=False)
    if presets_exists:
        presets = validate_json_file('data/presets.json')
        if presets and 'domains' in presets:
            domain_count = len(presets['domains'])
            print_success(f"Found {domain_count} domain presets")
            for domain in presets['domains']:
                print_info(f"  • {domain['name']} ({domain['id']})")
    
    # Step 4: Check webhook configurations (optional)
    print_header("Step 4: Checking Webhook Configurations (Optional)")
    
    webhooks = [
        ('FEISHU_WEBHOOK_URL', 'Feishu/Lark'),
        ('DINGTALK_WEBHOOK_URL', 'DingTalk'),
        ('DISCORD_WEBHOOK_URL', 'Discord'),
        ('SLACK_WEBHOOK_URL', 'Slack'),
    ]
    
    any_webhook_configured = False
    for var_name, platform in webhooks:
        if check_env_variable(var_name, required=False):
            any_webhook_configured = True
            print_info(f"  > {platform} webhook configured")
    
    if not any_webhook_configured:
        print_info("No webhooks configured (this is OK for initial setup)")
    
    # Final summary
    print_header("Validation Summary")
    
    if issues_found:
        print_warning("Some issues were found. Please fix them before running NewsRader.")
        print("\nQuick fixes:")
        if not env_exists:
            print("  1. cp .env.example .env")
        if not config_exists:
            print("  2. cp config.example.json config.json")
        print("  3. Edit .env and add your API key(s)")
        print("  4. Edit config.json to enable desired sources")
        sys.exit(1)
    else:
        print_success("All checks passed! NewsRader is ready to run.")
        print("\nNext steps:")
        print("  > Run: python run.py --hours 24")
        print("  > Check output in: data/output/")
        print("  > Review logs in: data/newsrader.log")
        sys.exit(0)


if __name__ == '__main__':
    main()
