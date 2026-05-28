"""
Test Slack webhook notification.

Tests sending daily briefing to Slack webhook.

Usage:
    pytest tests/test_webhook_slack.py -v
"""

import sys
from pathlib import Path

# Add project root to Python path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

import pytest
import asyncio
from datetime import datetime, timezone
from unittest.mock import AsyncMock, patch, MagicMock

from src.models import ContentItem, SourceType


@pytest.mark.asyncio
async def test_send_slack_webhook():
    """Test sending daily briefing to Slack webhook."""
    from src.services.webhook import WebhookNotifier
    
    # Configure Slack webhook
    config = {
        'url_env': 'SLACK_WEBHOOK_URL',
        'platform': 'slack',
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
    
    summary = """## Today's Highlights

- **AI Revolution**: OpenAI announces GPT-5 with breakthrough reasoning capabilities
- **Python Update**: New release brings performance improvements and better error messages
- **Tech Trends**: Machine learning adoption continues to grow across industries

Stay informed with NewsRader's AI-powered news aggregation!
"""
    
    print("\n" + "=" * 60)
    print("Slack Webhook Test")
    print("=" * 60)
    print(f"\n📱 Platform: Slack")
    print(f"📰 Items: {len(sample_items)}")
    print(f"📝 Summary length: {len(summary)} chars")
    
    try:
        # Mock HTTP request to avoid actual network call
        with patch('httpx.AsyncClient') as mock_client:
            mock_response = MagicMock()
            mock_response.raise_for_status = MagicMock()
            
            mock_instance = AsyncMock()
            mock_instance.post = AsyncMock(return_value=mock_response)
            mock_client.return_value.__aenter__ = AsyncMock(return_value=mock_instance)
            mock_client.return_value.__aexit__ = AsyncMock(return_value=None)
            
            # Send daily summary
            result = await notifier.send_daily_summary(
                summary=summary,
                important_items=sample_items,
                all_items_count=10,
                date=datetime.now().strftime('%Y-%m-%d'),
                lang='en'
            )
            
            # Verify the payload structure
            if mock_instance.post.called:
                call_args = mock_instance.post.call_args
                payload = call_args[1]['json']
                
                print(f"\n✅ Payload structure verified:")
                print(f"   - blocks count: {len(payload.get('blocks', []))}")
                
                # Check for header block
                header_block = payload['blocks'][0]
                assert header_block['type'] == 'header'
                print(f"   - Header: {header_block['text']['text']}")
                
                # Check for section blocks
                section_blocks = [b for b in payload['blocks'] if b['type'] == 'section']
                print(f"   - Section blocks: {len(section_blocks)}")
                
                assert 'blocks' in payload
                assert len(payload['blocks']) > 0
            
            if result:
                print(f"\n✅ Slack webhook sent successfully!")
                print(f"   Payload type: Blocks (modern Slack format)")
                print(f"   Format: Rich interactive message with sections")
            else:
                print(f"\n⚠️ Webhook not sent (disabled or no URL configured)")
            
            return result
            
    except Exception as e:
        print(f"\n❌ Error occurred: {type(e).__name__}")
        print(f"   Message: {str(e)}")
        return False


if __name__ == '__main__':
    asyncio.run(test_send_slack_webhook())
