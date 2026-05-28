"""
Real integration test for Discord webhook notification.

This test ACTUALLY sends a message to Discord to verify the integration works.
WARNING: This will send a real message to your Discord channel!

Prerequisites:
1. Set DISCORD_WEBHOOK_URL in your .env file
2. The webhook must be from a Discord channel

Usage:
    pytest tests/test_webhook_discord.py -v -s
    python tests/test_webhook_discord.py
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import pytest
import asyncio
import os
from datetime import datetime, timezone
from dotenv import load_dotenv

from src.models import ContentItem, SourceType


@pytest.mark.asyncio
async def test_send_real_discord_message():
    """Actually send a test message to Discord webhook."""
    from src.services.webhook import WebhookNotifier
    
    # Load environment variables
    load_dotenv()
    
    webhook_url = os.getenv('DISCORD_WEBHOOK_URL')
    
    print("\n" + "=" * 70)
    print("REAL Discord Integration Test")
    print("=" * 70)
    
    if not webhook_url or 'your-' in webhook_url.lower():
        print("\n⚠️  SKIP: DISCORD_WEBHOOK_URL not configured in .env file")
        print("\nTo enable this test:")
        print("1. Create a Discord webhook in your server/channel")
        print("2. Copy the webhook URL")
        print("3. Add to .env: DISCORD_WEBHOOK_URL=your_webhook_url_here")
        pytest.skip("DISCORD_WEBHOOK_URL not configured")
        return
    
    print(f"\n✅ Webhook URL found: {webhook_url[:70]}...")
    print("⚠️  WARNING: This will send a REAL message to your Discord channel!")
    
    # Configure notifier with real credentials
    config = {
        'url': webhook_url,
        'platform': 'discord',
        'delivery': 'summary',
        'enabled': True
    }
    
    notifier = WebhookNotifier(config)
    
    # Create sample news items
    sample_items = [
        ContentItem(
            id="test:hn:1",
            source_type=SourceType.HACKERNEWS,
            title="Revolutionary AI Breakthrough Announced",
            url="https://example.com/ai-breakthrough",
            author="researcher",
            published_at=datetime.now(timezone.utc),
            score=500,
            comments=150,
            ai_score=9.2,
            ai_tags=["AI", "Technology"],
            content="OpenAI has announced a major breakthrough..."
        ),
        ContentItem(
            id="test:rss:1",
            source_type=SourceType.RSS,
            title="New Python Release Features",
            url="https://example.com/python-release",
            author="python_team",
            published_at=datetime.now(timezone.utc),
            ai_score=7.5,
            ai_tags=["Python", "Programming"],
            content="Python 3.13 introduces exciting new features..."
        )
    ]
    
    summary = f"""## 🧪 Real Integration Test

This is a **real test message** sent at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} to verify Discord webhook integration.

If you receive this message, the integration is working correctly! ✅

- Test timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Platform: Discord
- Message type: Embed
- Color: Blue (5814783)
"""
    
    print(f"\n📤 Sending test message...")
    print(f"   Items: {len(sample_items)}")
    print(f"   Summary length: {len(summary)} chars")
    
    try:
        # Send REAL message (no mocking!)
        result = await notifier.send_daily_summary(
            summary=summary,
            important_items=sample_items,
            all_items_count=len(sample_items),
            date=datetime.now().strftime('%Y-%m-%d'),
            lang='en'
        )
        
        if result:
            print("\n✅ SUCCESS! Real message sent to Discord!")
            print("   Please check your Discord channel for the message.")
            print("   The message should appear as a rich embed with blue color.")
            return True
        else:
            print("\n❌ FAILED: Message was not sent")
            print("   Check the logs above for error details.")
            return False
            
    except Exception as e:
        print(f"\n❌ ERROR: {type(e).__name__}")
        print(f"   Message: {str(e)}")
        
        # Provide troubleshooting tips
        error_str = str(e).lower()
        if "403" in error_str or "forbidden" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Webhook URL may be invalid or expired")
            print("   - Webhook may have been deleted")
            print("   - Check Discord webhook permissions")
        elif "404" in error_str or "not found" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Webhook URL is incorrect")
            print("   - Verify the URL format: https://discord.com/api/webhooks/ID/TOKEN")
        elif "429" in error_str or "rate limit" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Rate limited by Discord")
            print("   - Wait a few seconds and try again")
        elif "timeout" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Network connection issue")
            print("   - Discord servers may be unreachable")
        
        return False


if __name__ == '__main__':
    asyncio.run(test_send_real_discord_message())
