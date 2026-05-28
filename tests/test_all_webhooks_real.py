"""
Real integration tests for all webhook platforms.

This script sends REAL messages to verify webhook integrations work.
WARNING: This will send real messages to configured platforms!

Prerequisites:
- Configure desired webhook URLs in .env file
- Only platforms with configured URLs will be tested

Usage:
    python tests/test_all_webhooks_real.py
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import asyncio
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

from src.services.webhook import WebhookNotifier
from src.models import ContentItem, SourceType


async def test_platform(platform_name, env_var_name, config_override=None):
    """Test a specific platform with real webhook."""
    
    print("\n" + "=" * 70)
    print(f"Testing: {platform_name}")
    print("=" * 70)
    
    # Load environment variables
    load_dotenv()
    webhook_url = os.getenv(env_var_name)
    
    if not webhook_url or 'your-' in webhook_url.lower():
        print(f"\n⚠️  SKIP: {env_var_name} not configured")
        return None
    
    print(f"✅ Webhook URL found")
    print(f"⚠️  WARNING: Sending REAL message!")
    
    # Configure notifier
    config = {
        'url': webhook_url,
        'platform': platform_name.lower(),
        'delivery': 'summary',
        'enabled': True
    }
    
    if config_override:
        config.update(config_override)
    
    notifier = WebhookNotifier(config)
    
    # Create sample items
    sample_items = [
        ContentItem(
            id=f"test:{platform_name}:1",
            source_type=SourceType.HACKERNEWS,
            title=f"🧪 Real Test - {platform_name}",
            url="https://example.com/test",
            author="tester",
            published_at=datetime.now(timezone.utc),
            ai_score=9.5,
            ai_tags=["Test", platform_name],
            content="This is a real integration test message..."
        )
    ]
    
    summary = f"""## 🧪 Real Integration Test - {platform_name}

This is a **real test message** sent at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

If you receive this, the {platform_name} integration is working! ✅

- Platform: {platform_name}
- Test Type: Real HTTP request (not mocked)
- Message Format: Platform-specific payload
"""
    
    print(f"\n📤 Sending message...")
    
    try:
        result = await notifier.send_daily_summary(
            summary=summary,
            important_items=sample_items,
            all_items_count=1,
            date=datetime.now().strftime('%Y-%m-%d'),
            lang='en'
        )
        
        if result:
            print(f"✅ SUCCESS! Message sent to {platform_name}")
            return True
        else:
            print(f"❌ FAILED: Message not sent")
            return False
            
    except Exception as e:
        print(f"❌ ERROR: {type(e).__name__}: {str(e)[:200]}")
        return False


async def main():
    """Run all real webhook tests."""
    
    print("\n" + "=" * 70)
    print("REAL WEBHOOK INTEGRATION TESTS")
    print("=" * 70)
    print("\nThis will send REAL messages to configured webhooks.")
    print("Only platforms with valid URLs in .env will be tested.\n")
    
    # Define platforms to test
    platforms = [
        ("Feishu/Lark", "FEISHU_WEBHOOK_URL"),
        ("DingTalk", "DINGTALK_WEBHOOK_URL"),
        ("Slack", "SLACK_WEBHOOK_URL"),
        ("Discord", "DISCORD_WEBHOOK_URL"),
        ("Custom", "CUSTOM_WEBHOOK_URL"),
    ]
    
    results = {}
    
    for platform_name, env_var in platforms:
        result = await test_platform(platform_name, env_var)
        if result is not None:
            results[platform_name] = result
    
    # Summary
    print("\n" + "=" * 70)
    print("TEST SUMMARY")
    print("=" * 70)
    
    if not results:
        print("\n⚠️  No webhooks were configured. Nothing was tested.")
        print("\nTo test, add webhook URLs to your .env file:")
        for _, env_var in platforms:
            print(f"   {env_var}=your_webhook_url_here")
    else:
        for platform, success in results.items():
            status = "✅ PASS" if success else "❌ FAIL"
            print(f"{status}: {platform}")
        
        total = len(results)
        passed = sum(1 for v in results.values() if v)
        print(f"\nTotal: {passed}/{total} platforms working")
    
    print("\n" + "=" * 70)


if __name__ == '__main__':
    asyncio.run(main())
