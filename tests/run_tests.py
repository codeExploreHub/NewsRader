#!/usr/bin/env python3
"""
Quick test runner for NewsRader.

Usage:
    python run_tests.py                    # Run all tests
    python run_tests.py --platform hn      # Test Hacker News only
    python run_tests.py --platform all     # Test all platforms
    python run_tests.py --verbose          # Detailed output
"""

import argparse
import sys
import asyncio
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))


def run_platform_test(platform: str, verbose: bool = False):
    """Run test for a specific platform."""
    
    print(f"\n{'='*70}")
    print(f"🧪 Testing: {platform.upper()}")
    print(f"{'='*70}\n")
    
    if platform == 'hn' or platform == 'hackernews':
        from tests.test_fetchers import TestHackerNewsFetcher
        import pytest
        sys.exit(pytest.main([
            'tests/test_fetchers.py::TestHackerNewsFetcher',
            '-v',
            '-s' if verbose else ''
        ]))
    
    elif platform == 'rss':
        import pytest
        sys.exit(pytest.main([
            'tests/test_fetchers.py::TestRSSFetcher',
            '-v',
            '-s' if verbose else ''
        ]))
    
    elif platform == 'reddit':
        import pytest
        sys.exit(pytest.main([
            'tests/test_fetchers.py::TestRedditFetcher',
            '-v',
            '-s' if verbose else ''
        ]))
    
    elif platform == 'telegram':
        import pytest
        sys.exit(pytest.main([
            'tests/test_fetchers.py::TestTelegramFetcher',
            '-v',
            '-s' if verbose else ''
        ]))
    
    elif platform == 'twitter' or platform == 'x':
        import pytest
        sys.exit(pytest.main([
            'tests/test_fetchers.py::TestTwitterFetcher',
            '-v',
            '-s' if verbose else ''
        ]))
    
    elif platform == 'github':
        import pytest
        sys.exit(pytest.main([
            'tests/test_fetchers.py::TestGitHubFetcher',
            '-v',
            '-s' if verbose else ''
        ]))
    
    elif platform == 'all' or platform == 'integration':
        import pytest
        sys.exit(pytest.main([
            'tests/test_fetchers.py::TestAllFetchersIntegration',
            '-v',
            '-s'
        ]))
    
    else:
        print(f"❌ Unknown platform: {platform}")
        print(f"Available: hn, rss, reddit, telegram, twitter, github, all")
        sys.exit(1)


def main():
    parser = argparse.ArgumentParser(
        description="NewsRader Test Runner",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python run_tests.py                      # All tests
  python run_tests.py --platform hn        # Hacker News only
  python run_tests.py --platform rss       # RSS feeds only
  python run_tests.py --platform all       # Integration test
  python run_tests.py --verbose            # Detailed output
        """
    )
    
    parser.add_argument(
        '--platform', '-p',
        type=str,
        default='all',
        choices=['hn', 'hackernews', 'rss', 'reddit', 'telegram', 'twitter', 'x', 'github', 'all', 'integration'],
        help='Platform to test (default: all)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    args = parser.parse_args()
    
    run_platform_test(args.platform, args.verbose)


if __name__ == "__main__":
    main()
