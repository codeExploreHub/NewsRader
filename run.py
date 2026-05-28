#!/usr/bin/env python3
"""
NewsRader - AI-Powered Smart News Aggregation System

Command-line interface for running the news aggregation pipeline.

Usage:
  python run.py                              # Run with default config
  python run.py --hours 48                   # Last 48 hours
  python run.py --limit 5                    # Limit to 5 items
  python run.py --sources rss hackernews     # Specific sources only
  python run.py --dry-run                    # Test mode (no outputs)
  python run.py --no-cache                   # Force fresh data
  python run.py --verbose                    # Debug mode
"""

import argparse
import asyncio
import os
import sys
from pathlib import Path

# Force UTF-8 output on Windows (GBK terminals can't encode emoji)
if sys.stdout.encoding and sys.stdout.encoding.lower() != 'utf-8':
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
if sys.stderr.encoding and sys.stderr.encoding.lower() != 'utf-8':
    sys.stderr.reconfigure(encoding='utf-8', errors='replace')

# Add project root to Python path
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.main import run_pipeline
try:
    from src.enhanced_config_loader import load_config
except ImportError:
    from src.config_loader import load_config
from src.utils.logger import logger


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="NewsRader - AI-Powered News Aggregation",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default settings
  python run.py
  
  # Fetch last 48 hours of news
  python run.py --hours 48
  
  # Limit to 5 items
  python run.py --limit 5
  
  # Only fetch from specific sources
  python run.py --sources rss hackernews
  
  # Dry run (don't save outputs)
  python run.py --dry-run
  
  # Force fresh data (bypass cache)
  python run.py --no-cache
  python run.py --fresh
        """
    )
    
    parser.add_argument(
        '--hours',
        type=int,
        default=24,
        help='Time window in hours (default: 24)'
    )
    
    parser.add_argument(
        '--limit',
        type=int,
        default=10,
        help='Maximum number of items in final output (default: 10)'
    )
    
    parser.add_argument(
        '--sources',
        nargs='+',
        choices=['rss', 'hackernews', 'reddit'],
        help='Specific sources to fetch (default: all enabled)'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Test mode: don\'t save outputs or send notifications'
    )
    
    parser.add_argument(
        '--config-dir',
        type=str,
        default='.',
        help='Configuration directory (default: current directory, looks for config.json)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose/debug logging'
    )
    
    parser.add_argument(
        '--language',
        choices=['en', 'zh', 'bilingual'],
        default=None,
        help='Output language: en (English), zh (Chinese), or bilingual (default: from config)'
    )
    
    # Cache control flags (DailyHotApi-inspired)
    parser.add_argument(
        '--no-cache',
        action='store_true',
        help='Bypass cache and fetch fresh data from all sources'
    )
    
    parser.add_argument(
        '--fresh',
        action='store_true',
        help='Alias for --no-cache: Force refresh all data'
    )
    
    parser.add_argument(
        '--digest',
        action='store_true',
        help='Generate professional digest format'
    )
    
    parser.add_argument(
        '--interests',
        type=str,
        default=None,
        help='Interest domain IDs for filtering (e.g., "ai-ml,systems,security"). Use --list-interests to see all available.'
    )

    parser.add_argument(
        '--list-interests',
        action='store_true',
        help='List all available interest domains and exit'
    )

    parser.add_argument(
        '--select-interests',
        type=str,
        default=None,
        metavar='DOMAIN_IDS',
        help='Interactively select interest domains to save as default'
    )
    
    parser.add_argument(
        '--read-articles',
        action='store_true',
        help='Extract full article text using readability'
    )
    
    parser.add_argument(
        '--webhook',
        action='store_true',
        help='Send webhook notification after processing'
    )

    parser.add_argument(
        '--email',
        action='store_true',
        help='Send email notification after processing'
    )

    return parser.parse_args()


async def main():
    """Main entry point."""
    args = parse_args()
    
    # Handle --list-interests before anything else
    if args.list_interests:
        from src.preferences_manager import list_interests
        list_interests()
        return
    
    # Handle --select-interests to save default preferences
    if args.select_interests:
        from src.preferences_manager import PreferencesManager
        manager = PreferencesManager()
        domain_ids = [d.strip() for d in args.select_interests.split(',')]
        manager.set_selected_domains(domain_ids)
        print(f"✅ Saved {len(domain_ids)} interest domains as default: {domain_ids}")
        return
    
    # Set logging level
    if args.verbose:
        import logging
        # Set DEBUG level for root logger so all child loggers (including src.ai.client, src.processors.ai_scorer) output DEBUG logs
        logging.getLogger().setLevel(logging.DEBUG)
        logging.getLogger('src').setLevel(logging.DEBUG)
        logger.setLevel(logging.DEBUG)
        logger.debug("Verbose mode enabled")
    
    print("=" * 70)
    print("🚀 NewsRader - AI-Powered News Aggregation")
    print("=" * 70)
    print(f"⏰ Time window: {args.hours} hours")
    print(f"📊 Item limit: {args.limit}")

    if args.digest:
        print(f"📰 Digest mode: ENABLED ({args.language})")

    if args.interests:
        print(f"🎯 Interest domains: {args.interests}")
    elif args.list_interests or args.select_interests:
        pass  # These are handled above
    else:
        from src.preferences_manager import PreferencesManager
        manager = PreferencesManager()
        saved = manager.get_selected_domains()
        if saved:
            print(f"🎯 Interest domains: {', '.join(saved)} (saved)")

    if args.read_articles:
        print("📖 Article reading: ENABLED")

    if args.webhook:
        print("🔔 Webhook notifications: ENABLED")

    if args.email:
        print("📧 Email notifications: ENABLED")

    if args.dry_run:
        print("⚠️  DRY RUN MODE - No outputs will be saved")

    if args.no_cache or args.fresh:
        print("🔄 CACHE BYPASS MODE - Fetching fresh data")

    print("=" * 70)
    
    try:
        # Load and modify config based on CLI args
        config = load_config(args.config_dir)
        
        # Override config with CLI arguments
        if 'filtering' not in config:
            config['filtering'] = {}
        
        config['filtering']['time_window_hours'] = args.hours
        config['filtering']['final_item_count'] = args.limit
        
        # Cache control override
        force_refresh = args.no_cache or args.fresh
        if force_refresh:
            if 'cache' not in config:
                config['cache'] = {}
            config['cache']['force_refresh'] = True
        
        # Enable digest formatting if requested
        if args.digest:
            if 'output' not in config:
                config['output'] = {}
            config['output']['digest'] = {
                'enabled': True,
                'language': args.language,
                'section_order': [
                    "AI/ML",
                    "Technology", 
                    "Product Launch",
                    "Research",
                    "Industry News"
                ],
                'max_summary_length': 200,
                'include_links': True,
                'include_scores': True,
            }
        
        # Enable interest filtering if provided
        if args.interests:
            from src.preferences_manager import PreferencesManager
            manager = PreferencesManager()
            domain_ids = [d.strip() for d in args.interests.split(',')]
            config = manager.apply_to_config(config, domain_ids)
            print(f"🎯 Using interest domains: {', '.join(domain_ids)}")
        else:
            # Check if user has saved default preferences
            from src.preferences_manager import PreferencesManager
            manager = PreferencesManager()
            saved_domains = manager.get_selected_domains()
            if saved_domains:
                config = manager.apply_to_config(config)
                print(f"🎯 Using saved interest domains: {', '.join(saved_domains)}")
        
        # Enable article reading if requested
        if args.read_articles:
            config['article_reader'] = {
                'enabled': True,
                'cache_dir': 'data/article_cache',
                'max_concurrent': 5
            }
        
        # Enable webhook if requested
        if args.webhook:
            if 'notifications' not in config:
                config['notifications'] = {}
            if 'webhooks' not in config['notifications']:
                config['notifications']['webhooks'] = {}
            # Enable all configured webhooks
            for platform in config['notifications']['webhooks']:
                config['notifications']['webhooks'][platform]['enabled'] = True
        
        # Disable specific sources if requested
        if args.sources:
            sources_config = config.get('sources', {})
            if 'rss' not in args.sources:
                sources_config.setdefault('rss', [])
                # Disable all RSS feeds
                for feed in sources_config['rss']:
                    feed['enabled'] = False
            if 'hackernews' not in args.sources:
                sources_config.setdefault('hackernews', {})['enabled'] = False
            if 'reddit' not in args.sources:
                sources_config.setdefault('reddit', {})['enabled'] = False
        
        # Override language if specified via CLI
        if args.language:
            if 'output' not in config:
                config['output'] = {}
            config['output']['language'] = args.language
            print(f"🌐 Language override: {args.language}")
        
        # Run pipeline
        # Use EnhancedOrchestrator if available (has AI scoring, summarization, enrichment)
        try:
            from src.enhanced_orchestrator import EnhancedOrchestrator
            print("\n🔄 Initializing enhanced pipeline with AI processing...")
            orchestrator = EnhancedOrchestrator(config)
        except ImportError:
            print("\n🔄 Initializing basic pipeline...")
            from src.main import NewsRaderOrchestrator
            orchestrator = NewsRaderOrchestrator(config)
        
        print("🚀 Starting processing pipeline...\n")
        final_items = await orchestrator.run()
        
        print("\n" + "=" * 70)
        print("✅ NewsRader run completed successfully!")
        print("=" * 70)
        print("\n📁 Check data/output/ for generated reports")
        
        if args.digest:
            print("   - Professional digest (formatted)")
        
        # Send notifications if requested
        if final_items:
            from datetime import datetime
            from pathlib import Path
            
            # Get output directory and language
            output_config = config.get('output', {})
            output_dir = output_config.get('output_dir', './data/output')
            language = output_config.get('language', 'bilingual')
            date_str = datetime.now().strftime('%Y-%m-%d')
            
            # Prepare attachment paths
            attachments = []
            md_path = Path(output_dir) / f"briefing-{date_str}.md"
            html_path = Path(output_dir) / f"briefing-{date_str}.html"
            if md_path.exists():
                attachments.append(str(md_path))
            if html_path.exists():
                attachments.append(str(html_path))
            
            # Send email notification if requested
            if args.email:
                print("\n📧 Sending email notification...")
                try:
                    from src.services.email_notifier import EmailNotifier
                    
                    # Directly use environment variables
                    sender_email = os.getenv('SEND_EMAIL_ACCOUNT')
                    recipients = [os.getenv('EMAIL_USERNAME')]
                    
                    if not sender_email:
                        print("⚠️ Sender email not configured in SEND_EMAIL_ACCOUNT")
                    elif not recipients or not recipients[0]:
                        print("⚠️ Recipient email not configured in EMAIL_USERNAME")
                    else:
                        email_config = {
                            'smtp_server': 'smtp.qq.com',
                            'smtp_port': 465,
                            'sender_email': sender_email,
                            'auth_code_env': 'EMAIL_AUTH_CODE',
                            'recipients': recipients,
                            'use_ssl': True,
                            'attach_reports': True,
                        }
                        
                        email_notifier = EmailNotifier(email_config)
                        success = await email_notifier.send_daily_briefing(
                            items=final_items,
                            language=language,
                            attachments=attachments
                        )
                        if success:
                            print("✅ Email sent successfully!")
                        else:
                            print("⚠️ Email failed to send")
                except Exception as e:
                    print(f"⚠️ Email notification failed: {e}")
                    import traceback
                    traceback.print_exc()
            
            # Send webhook notifications if requested
            if args.webhook:
                print("\n🔔 Sending webhook notifications...")
                try:
                    from src.services.webhook import WebhookNotifier
                    from src.output.markdown import MarkdownGenerator
                    
                    # Generate summary for webhooks
                    markdown_gen = MarkdownGenerator()
                    summary = markdown_gen.generate_report(final_items, date=datetime.now(), language=language, include_stats=False)
                    
                    # Define all webhook platforms with their env vars
                    webhook_platforms = [
                        {
                            'name': 'Feishu/Lark',
                            'platform': 'feishu',
                            'url_env': 'FEISHU_WEBHOOK_URL',
                            'secret_env': 'FEISHU_SECRET'
                        },
                        {
                            'name': 'DingTalk',
                            'platform': 'dingtalk',
                            'url_env': 'DINGTALK_WEBHOOK_URL',
                            'secret_env': 'DINGTALK_SECRET'
                        },
                        {
                            'name': 'Discord',
                            'platform': 'discord',
                            'url_env': 'DISCORD_WEBHOOK_URL',
                            'secret_env': None
                        },
                        {
                            'name': 'Slack',
                            'platform': 'slack',
                            'url_env': 'SLACK_WEBHOOK_URL',
                            'secret_env': None
                        }
                    ]
                    
                    # Try each platform that has a URL configured
                    for platform_info in webhook_platforms:
                        webhook_url = os.getenv(platform_info['url_env'])
                        if webhook_url:
                            print(f"   → Sending to {platform_info['name']}...")
                            try:
                                webhook_config = {
                                    'enabled': True,
                                    'platform': platform_info['platform'],
                                    'url': webhook_url,
                                    'delivery': 'summary'
                                }
                                
                                if platform_info['secret_env']:
                                    secret = os.getenv(platform_info['secret_env'])
                                    if secret:
                                        webhook_config['secret'] = secret
                                
                                webhook_notifier = WebhookNotifier(webhook_config)
                                success = await webhook_notifier.send_daily_summary(
                                    summary=summary,
                                    important_items=final_items,
                                    all_items_count=len(final_items),
                                    date=date_str,
                                    lang=language,
                                )
                                if success:
                                    print(f"     ✅ {platform_info['name']} sent successfully!")
                                else:
                                    print(f"     ⚠️ {platform_info['name']} failed to send")
                            except Exception as e:
                                print(f"     ⚠️ {platform_info['name']} notification failed: {e}")
                                import traceback
                                traceback.print_exc()
                except Exception as e:
                    print(f"⚠️ Webhook notification setup failed: {e}")
                    import traceback
                    traceback.print_exc()
        
        print("\n💡 Tip: Use --verbose for detailed debugging info")
        print("=" * 70)
        
    except KeyboardInterrupt:
        logger.info("\n⚠️  Interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"\n❌ Failed: {e}", exc_info=True)
        sys.exit(1)


if __name__ == "__main__":
    asyncio.run(main())
