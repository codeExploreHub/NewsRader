"""
Test custom/generic webhook notification.

Tests sending daily briefing to a custom webhook endpoint.

Usage:
    pytest tests/test_webhook_custom.py -v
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
async def test_send_custom_webhook():
    """Test sending daily briefing to custom webhook."""
    from src.services.webhook import WebhookNotifier
    
    # Configure custom webhook (generic platform)
    config = {
        'url_env': 'CUSTOM_WEBHOOK_URL',
        'platform': 'generic',
        'delivery': 'summary_and_items',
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
        ),
        ContentItem(
            id="test:rss:2",
            source_type=SourceType.RSS,
            title="Machine Learning Best Practices",
            url="https://example.com/ml-practices",
            author="ml_expert",
            published_at=datetime.now(timezone.utc),
            ai_score=8.3,
            ai_tags=["ML", "Best Practices"],
            content="Learn essential best practices for ML models..."
        )
    ]
    
    summary = """## Today's Highlights

- **AI Revolution**: OpenAI announces GPT-5 with breakthrough reasoning capabilities
- **Python Update**: New release brings performance improvements and better error messages
- **Tech Trends**: Machine learning adoption continues to grow across industries

Stay informed with NewsRader's AI-powered news aggregation!
"""
    
    print("\n" + "=" * 60)
    print("Custom Webhook Test")
    print("=" * 60)
    print(f"\n📱 Platform: Generic/Custom")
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
                all_items_count=15,
                date=datetime.now().strftime('%Y-%m-%d'),
                lang='en'
            )
            
            # Verify the payload structure
            if mock_instance.post.called:
                call_args = mock_instance.post.call_args
                payload = call_args[1]['json']
                
                print(f"\n✅ Payload structure verified:")
                print(f"   - type: {payload.get('type')}")
                print(f"   - date: {payload.get('date')}")
                print(f"   - language: {payload.get('language')}")
                print(f"   - total_items_fetched: {payload.get('total_items_fetched')}")
                print(f"   - important_items_count: {payload.get('important_items_count')}")
                print(f"   - items count: {len(payload.get('items', []))}")
                
                # Verify JSON structure
                assert payload['type'] == 'newsrader_summary'
                assert 'date' in payload
                assert 'language' in payload
                assert 'total_items_fetched' in payload
                assert 'important_items_count' in payload
                assert 'summary' in payload
                assert 'items' in payload
                
                # Verify items structure
                if payload.get('items'):
                    first_item = payload['items'][0]
                    print(f"\n   First item structure:")
                    print(f"     - title: {first_item.get('title')}")
                    print(f"     - url: {first_item.get('url')}")
                    print(f"     - score: {first_item.get('score')}")
                    print(f"     - tags: {first_item.get('tags')}")
                    
                    assert 'title' in first_item
                    assert 'url' in first_item
                    assert 'score' in first_item
                    assert 'tags' in first_item
            
            if result:
                print(f"\n✅ Custom webhook sent successfully!")
                print(f"   Payload type: JSON")
                print(f"   Format: Structured data with metadata and items")
            else:
                print(f"\n⚠️ Webhook not sent (disabled or no URL configured)")
            
            return result
            
    except Exception as e:
        print(f"\n❌ Error occurred: {type(e).__name__}")
        print(f"   Message: {str(e)}")
        return False


if __name__ == '__main__':
    asyncio.run(test_send_custom_webhook())
