"""
Real integration test for Feishu webhook.

This test ACTUALLY sends a message to Feishu to verify the integration works.
WARNING: This will send a real message to your Feishu group!

Prerequisites:
1. Set FEISHU_WEBHOOK_URL in your .env file
2. The webhook must be from a Feishu group bot

Usage:
    pytest tests/test_webhook_feishu_real.py -v -s
    python tests/test_webhook_feishu_real.py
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

from src.services.webhook import WebhookNotifier
from src.models import ContentItem, SourceType


@pytest.mark.asyncio
async def test_send_real_feishu_message():
    """Actually send a test message to Feishu webhook."""
    
    # Load environment variables
    load_dotenv()
    
    webhook_url = os.getenv('FEISHU_WEBHOOK_URL')
    feishu_secret = os.getenv('FEISHU_SECRET')
    
    print("\n" + "=" * 70)
    print("REAL Feishu Integration Test")
    print("=" * 70)
    
    if not webhook_url or 'your-' in webhook_url.lower():
        print("\n⚠️  SKIP: FEISHU_WEBHOOK_URL not configured in .env file")
        print("\nTo enable this test:")
        print("1. Create a Feishu group bot")
        print("2. Enable signature verification (optional but recommended)")
        print("3. Copy the webhook URL and secret")
        print("4. Add to .env:")
        print("   FEISHU_WEBHOOK_URL=your_webhook_url_here")
        print("   FEISHU_SECRET=your_secret_here")
        pytest.skip("FEISHU_WEBHOOK_URL not configured")
        return
    
    print(f"\n✅ Webhook URL found: {webhook_url[:60]}...")
    print(f"✅ Secret found: {'Yes' if feishu_secret else 'No'}")
    print("⚠️  WARNING: This will send a REAL message to your Feishu group!")
    
    # Configure notifier with real credentials
    config = {
        'url': webhook_url,
        'secret': feishu_secret,
        'platform': 'feishu',
        'delivery': 'summary',
        'enabled': True
    }
    
    notifier = WebhookNotifier(config)
    
    # Create sample items
    sample_items = [
        ContentItem(
            id="test:hn:1",
            source_type=SourceType.HACKERNEWS,
            title="🧪 Test: AI Breakthrough",
            url="https://example.com/test",
            author="tester",
            published_at=datetime.now(timezone.utc),
            ai_score=9.5,
            ai_tags=["Test", "AI"],
            content="This is a real test message..."
        )
    ]
    
    summary = f"""## 🧪 Real Integration Test

This is a **real test message** sent at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')} to verify Feishu webhook integration.

If you receive this message, the integration is working correctly! ✅

- Test timestamp: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- Platform: Feishu/Lark (飞书)
- Message type: Interactive Card
- Signature: {'Enabled' if feishu_secret else 'Disabled'}
"""
    
    print(f"\n📤 Sending test message...")
    print(f"   Items: {len(sample_items)}")
    print(f"   Summary length: {len(summary)} chars")
    print(f"   Signature: {'Enabled' if feishu_secret else 'Disabled'}")
    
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
            print("\n✅ SUCCESS! Real message sent to Feishu!")
            print("   Please check your Feishu group for the message.")
            print("   The message should appear as an interactive card.")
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
            print("   - Check Feishu bot permissions")
        elif "404" in error_str or "not found" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Webhook URL is incorrect")
            print("   - Verify the URL format: https://open.feishu.cn/open-apis/bot/v2/hook/xxx")
        elif "signature" in error_str or "sign" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Secret key may be incorrect")
            print("   - Check if signature verification is enabled in Feishu")
            print(f"   - Your secret: {feishu_secret[:10]}..." if feishu_secret else "   - No secret provided")
        elif "timeout" in error_str:
            print("\n💡 Troubleshooting:")
            print("   - Network connection issue")
            print("   - Feishu servers may be unreachable")
        
        return False


if __name__ == '__main__':
    asyncio.run(test_send_real_feishu_message())
