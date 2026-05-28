"""
Simple test for Email Notification Service.

Tests sending a daily briefing email via QQ Mail.

Usage:
    python tests/test_email_notification.py
"""

import asyncio
import sys
from pathlib import Path
import os

project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from datetime import datetime, timezone
from dotenv import load_dotenv

load_dotenv()

from src.models import ContentItem, SourceType
from src.services.email_notifier import EmailNotifier


async def test_send_real_email():
    """Test sending real daily briefing email."""
    print("=" * 60)
    print("Email Notification Test (Real Send)")
    print("=" * 60)
    
    # Configuration from environment
    config = {
        'smtp_server': 'smtp.qq.com',
        'smtp_port': 465,
        'sender_email': os.getenv('SEND_EMAIL_ACCOUNT') or os.getenv('EMAIL_USERNAME'),
        'auth_code_env': 'EMAIL_AUTH_CODE',
        'sender_name': 'NewsRader Bot',
        'recipients': [os.getenv('EMAIL_USERNAME')],  # Send to self
        'use_ssl': True
    }
    
    print("\nConfiguration:")
    print(f"   SMTP Server: {config['smtp_server']}:{config['smtp_port']}")
    print(f"   From: {config['sender_email']}")
    print(f"   To: {config['recipients']}")
    
    # Check if auth code is available
    auth_code = os.getenv('EMAIL_AUTH_CODE')
    if not auth_code:
        print("\nERROR: EMAIL_AUTH_CODE not found in .env file!")
        print("Please get your auth code from QQ Mail settings:")
        print("  QQ Mail -> Settings -> Account -> POP3/IMAP/SMTP -> Generate Authorization Code")
        return False
    
    print(f"   Auth Code: {auth_code[:4]}****{auth_code[-4:]}")
    
    # Create notifier
    notifier = EmailNotifier(config)
    
    # Create sample items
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
            ai_tags=["AI", "Technology"]
        ),
        ContentItem(
            id="test:rss:1",
            source_type=SourceType.RSS,
            title="New Python Release Features",
            url="https://example.com/python-release",
            author="python_team",
            published_at=datetime.now(timezone.utc),
            ai_score=7.5,
            ai_tags=["Python", "Programming"]
        ),
        ContentItem(
            id="test:reddit:1",
            source_type=SourceType.REDDIT,
            title="Interesting discussion about AI safety",
            url="https://reddit.com/r/MachineLearning/comments/example",
            author="ml_enthusiast",
            published_at=datetime.now(timezone.utc),
            score=250,
            comments=45,
            ai_score=8.0,
            ai_tags=["AI", "Safety", "Research"]
        )
    ]
    
    print(f"\nTest email will contain {len(sample_items)} sample items")
    print("\nSending email...")
    
    try:
        # Send the email (REAL send, not mock)
        result = await notifier.send_daily_briefing(
            items=sample_items,
            date=datetime(2026, 5, 27),
            language='en'
        )
        
        if result:
            print("\n" + "=" * 60)
            print("SUCCESS! Email sent successfully!")
            print("=" * 60)
            print("Please check your inbox for the test email.")
            return True
        else:
            print("\n" + "=" * 60)
            print("FAILED! Email was not sent.")
            print("=" * 60)
            print("Check the error messages above for details.")
            return False
            
    except Exception as e:
        print(f"\n" + "=" * 60)
        print(f"ERROR: {type(e).__name__}")
        print("=" * 60)
        print(f"Message: {str(e)}")
        print("\nTroubleshooting:")
        print("  1. Make sure EMAIL_AUTH_CODE is correct")
        print("  2. Make sure your QQ email allows SMTP")
        print("  3. Try using an app-specific password instead")
        import traceback
        traceback.print_exc()
        return False


if __name__ == '__main__':
    success = asyncio.run(test_send_real_email())
    sys.exit(0 if success else 1)
