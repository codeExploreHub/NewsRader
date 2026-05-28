#!/usr/bin/env python3
"""Test the config loader"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.config_loader import ConfigLoader


def main():
    print("=" * 60)
    print("Testing Config Loader")
    print("=" * 60)
    
    try:
        # Load configuration
        loader = ConfigLoader('.')
        config = loader.load()
        
        print("\nConfiguration loaded successfully!\n")
        
        # Display AI configuration
        print("AI Configuration:")
        ai = config.get('ai', {})
        providers = ai.get('providers', [])
        if providers:
            print(f"   Providers: {len(providers)} configured")
            for p in providers[:3]:
                print(f"      - {p.get('name')}: {p.get('model', 'default')}")
            if len(providers) > 3:
                print(f"      ... and {len(providers) - 3} more")
        print(f"   Temperature: {ai.get('temperature')}")
        print(f"   Max Tokens: {ai.get('max_tokens')}")
        print()
        
        # Display sources
        print("Sources:")
        sources = config.get('sources', {})
        
        hn = sources.get('hackernews', {})
        if hn.get('enabled'):
            print(f"   Hacker News (top {hn.get('fetch_top_stories')}, min score {hn.get('min_score')})")
        else:
            print(f"   Hacker News (disabled)")
        
        rss_feeds = sources.get('rss', [])
        enabled_rss = [feed for feed in rss_feeds if feed.get('enabled', True)]
        if enabled_rss:
            print(f"   RSS Feeds: {len(enabled_rss)} enabled")
            for feed in enabled_rss[:3]:
                print(f"      - {feed.get('name')}")
            if len(enabled_rss) > 3:
                print(f"      ... and {len(enabled_rss) - 3} more")
        else:
            print(f"   RSS Feeds (none enabled)")
        
        reddit = sources.get('reddit', {})
        if reddit.get('enabled'):
            subs = reddit.get('subreddits', [])
            enabled_subs = [s for s in subs if s.get('enabled', True)]
            print(f"   Reddit: {len(enabled_subs)} subreddits enabled")
        else:
            print(f"   Reddit (disabled)")
        
        github = sources.get('github', {})
        if github.get('enabled'):
            github_sources = github.get('sources', [])
            enabled_github = [g for g in github_sources if g.get('enabled', True)]
            print(f"   GitHub: {len(enabled_github)} repos/users enabled")
        else:
            print(f"   GitHub (disabled)")
        
        print()
        
        # Display filtering
        print("Filtering:")
        filtering = config.get('filtering', {})
        print(f"   AI Score Threshold: {filtering.get('ai_score_threshold')}")
        print(f"   Time Window: {filtering.get('time_window_hours')} hours")
        print(f"   Max Items per Source: {filtering.get('max_items_per_source')}")
        print(f"   Final Item Count: {filtering.get('final_item_count')}")
        print()
        
        # Display output
        print("Output:")
        output = config.get('output', {})
        print(f"   Language: {output.get('language')}")
        print(f"   Output Dir: {output.get('output_dir')}")
        print(f"   Markdown: {'Enabled' if output.get('markdown', {}).get('enabled') else 'Disabled'}")
        print(f"   HTML: {'Enabled' if output.get('html', {}).get('enabled') else 'Disabled'}")
        print(f"   RSS: {'Enabled' if output.get('rss', {}).get('enabled') else 'Disabled'}")
        print()
        
        print("=" * 60)
        print("All checks passed! Configuration is ready to use.")
        print("=" * 60)
        
    except Exception as e:
        print(f"\nError loading configuration: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
