"""
Real integration test for DingTalk webhook notification.

This test ACTUALLY sends a message to DingTalk to verify the integration works.
WARNING: This will send a real message to your DingTalk group!

Prerequisites:
1. Set DINGTALK_WEBHOOK_URL and DINGTALK_SECRET in your .env file
2. The webhook must be from a DingTalk group bot with signature enabled

Usage:
    pytest tests/test_webhook_dingtalk.py -v -s
    python tests/test_webhook_dingtalk.py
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
async def test_send_real_dingtalk_message():
    """Actually send a test message to DingTalk webhook."""
    from src.services.webhook import WebhookNotifier
    
    # Load environment variables
    load_dotenv()
    
    webhook_url = os.getenv('DINGTALK_WEBHOOK_URL')
    dingtalk_secret = os.getenv('DINGTALK_SECRET')
    
    print("\n" + "=" * 70)
    print("REAL DingTalk Integration Test")
    print("=" * 70)
    
    if not webhook_url or 'your-' in webhook_url.lower():
        print("\n⚠️  SKIP: DINGTALK_WEBHOOK_URL not configured in .env file")
        print("\nTo enable this test:")
        print("1. Create a DingTalk group bot")
        print("2. Enable signature verification")
        print("3. Copy the webhook URL and secret")
        print("4. Add to .env:")
        print("   DINGTALK_WEBHOOK_URL=your_webhook_url_here")
        print("   DINGTALK_SECRET=your_secret_here")
        pytest.skip("DINGTALK_WEBHOOK_URL not configured")
        return
    
    print(f"\n✅ Webhook URL found: {webhook_url[:60]}...")
    print(f"✅ Secret found: {'Yes' if dingtalk_secret else 'No'}")
    print("⚠️  WARNING: This will send a REAL message to your DingTalk group!")
    
    # Configure notifier with real credentials
    config = {
        'url': webhook_url,
        'secret': dingtalk_secret,
        'platform': 'dingtalk',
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

This is a **real test message** sent at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} to verify DingTalk webhook integration.

If you receive this message, the integration is working correctly! ✅

- Test timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Platform: DingTalk (钉钉)
- Message type: Markdown
- Signature: {'Enabled' if dingtalk_secret else 'Disabled'}
"""
    
    print(f"\n📤 Sending test message...")
    print(f"   Items: {len(sample_items)}")
    print(f"   Summary length: {len(summary)} chars")
    print(f"   URL: {notifier._build_dingtalk_url()[:80]}...")
    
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
            print("\n✅ SUCCESS! Real message sent to DingTalk!")
            print("   Please check your DingTalk group for the message.")
            print("   The message should appear as a markdown-formatted card.")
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
            print("   - Bot may have been removed from the group")
            print("   - Check DingTalk bot permissions")
        elif "404" in error_str or "not found" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Webhook URL is incorrect")
            print("   - Verify the URL format")
        elif "signature" in error_str or "sign" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Secret key may be incorrect")
            print("   - Check if signature verification is enabled in DingTalk")
            print(f"   - Your secret: {dingtalk_secret[:10]}..." if dingtalk_secret else "   - No secret provided")
        elif "timeout" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Network connection issue")
            print("   - DingTalk servers may be unreachable")
        
        return False


if __name__ == '__main__':
    asyncio.run(test_send_real_dingtalk_message())
