"""Webhook notification service for NewsRader.

Sends daily summaries and alerts to various platforms via webhooks:
- Generic HTTP endpoints
- Feishu/Lark (Chinese collaboration platform)
- DingTalk (Alibaba's messaging platform) with signature support
- Slack
- Discord
"""

import json
import logging
import os
import time
import hmac
import hashlib
import base64
import urllib.parse
from datetime import datetime, timezone
from typing import List, Optional, Dict, Any

import httpx

from src.models import ContentItem

logger = logging.getLogger(__name__)


class WebhookNotifier:
    """Send notifications to webhook endpoints."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize webhook notifier.

        Args:
            config: Webhook configuration dict with keys:
                - url_env: Environment variable name containing webhook URL
                - url: Direct webhook URL (if url_env not provided)
                - platform: "generic", "feishu", "lark", "dingtalk", "slack", "discord"
                - secret_env: Environment variable name for DingTalk secret (optional)
                - secret: Direct DingTalk secret (optional)
                - delivery: "summary" or "summary_and_items"
                - enabled: Whether webhook is enabled
        """
        self.config = config
        self.enabled = config.get("enabled", False)
        self.platform = config.get("platform", "generic")
        self.delivery = config.get("delivery", "summary")

        # Get webhook URL from environment or config
        url_env = config.get("url_env")
        if url_env:
            self.webhook_url = os.getenv(url_env, "")
        else:
            self.webhook_url = config.get("url", "")

        # Get DingTalk secret if platform is dingtalk
        self.dingtalk_secret = None
        if self.platform == "dingtalk":
            secret_env = config.get("secret_env")
            if secret_env:
                self.dingtalk_secret = os.getenv(secret_env, "")
            else:
                self.dingtalk_secret = config.get("secret", "")
        
        # Get Feishu secret if platform is feishu/lark
        self.feishu_secret = None
        if self.platform in ("feishu", "lark"):
            secret_env = config.get("secret_env")
            if secret_env:
                self.feishu_secret = os.getenv(secret_env, "")
            else:
                self.feishu_secret = config.get("secret", "")

    def _generate_dingtalk_sign(self) -> tuple[str, str]:
        """Generate DingTalk signature.

        Returns:
            Tuple of (timestamp, sign)
        """
        if not self.dingtalk_secret:
            return "", ""

        timestamp = str(round(time.time() * 1000))
        secret_enc = self.dingtalk_secret.encode('utf-8')
        string_to_sign = f'{timestamp}\n{self.dingtalk_secret}'
        string_to_sign_enc = string_to_sign.encode('utf-8')
        hmac_code = hmac.new(
            secret_enc,
            string_to_sign_enc,
            digestmod=hashlib.sha256
        ).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))

        return timestamp, sign

    def _generate_feishu_sign(self) -> tuple[str, str]:
        """Generate Feishu/Lark signature.
        
        Feishu uses timestamp + secret to generate signature.
        Reference: https://open.feishu.cn/document/client-docs/bot-v3/add-custom-bot
        
        Returns:
            Tuple of (timestamp, sign)
        """
        if not self.feishu_secret:
            return "", ""
        
        timestamp = str(int(time.time()))
        string_to_sign = f"{timestamp}\n{self.feishu_secret}"
        
        # Use HMAC-SHA256
        hmac_code = hmac.new(
            string_to_sign.encode('utf-8'),
            digestmod=hashlib.sha256
        ).digest()
        
        # Base64 encode
        sign = base64.b64encode(hmac_code).decode('utf-8')
        
        return timestamp, sign
    
    def _build_dingtalk_url(self) -> str:
        """Build DingTalk URL with signature if secret is provided.

        Returns:
            Complete URL with timestamp and sign parameters
        """
        if not self.dingtalk_secret:
            return self.webhook_url

        timestamp, sign = self._generate_dingtalk_sign()
        if not timestamp or not sign:
            return self.webhook_url

        # Add timestamp and sign to URL
        separator = '&' if '?' in self.webhook_url else '?'
        return f"{self.webhook_url}{separator}timestamp={timestamp}&sign={sign}"

    async def send_daily_summary(
        self,
        summary: str,
        important_items: List[ContentItem],
        all_items_count: int,
        date: str,
        lang: str = "en",
    ) -> bool:
        """Send daily summary notification.

        Args:
            summary: Markdown summary text
            important_items: List of important content items
            all_items_count: Total number of items fetched
            date: Date string (YYYY-MM-DD)
            lang: Language code ("en" or "zh")

        Returns:
            True if sent successfully, False otherwise
        """
        logger.debug(f"Webhook config - enabled: {self.enabled}, platform: {self.platform}, URL: {self.webhook_url[:50] if self.webhook_url else 'None'}")
        
        if not self.enabled:
            logger.warning("Webhook not enabled")
            return False
            
        if not self.webhook_url:
            logger.warning("Webhook URL not configured")
            return False

        try:
            logger.info(f"Building payload for {self.platform} webhook...")
            payload = self._build_payload(summary, important_items, all_items_count, date, lang)
            logger.debug(f"Payload built successfully for {self.platform}")
            
            # Build URL (with signature for DingTalk/Feishu)
            if self.platform == "dingtalk":
                url = self._build_dingtalk_url()
                logger.debug(f"DingTalk URL with signature: {url[:80]}...")
            elif self.platform in ("feishu", "lark"):
                url = self.webhook_url  # Feishu sends sign in payload, not URL
            else:
                url = self.webhook_url
            
            logger.info(f"Sending webhook to {self.platform} at {url[:50]}...")
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=payload)
                logger.debug(f"Response status: {response.status_code}")
                logger.debug(f"Response content: {response.text}")
                response.raise_for_status()
                
            logger.info(f"✅ Webhook sent successfully to {self.platform}")
            return True
            
        except httpx.HTTPStatusError as e:
            logger.error(f"❌ HTTP error sending webhook: {e.response.status_code} - {e.response.text}")
            return False
        except Exception as e:
            logger.error(f"❌ Failed to send webhook: {e}", exc_info=True)
            return False

    async def send_failure(self, date: str, error_message: str) -> bool:
        """Send failure notification.

        Args:
            date: Date string
            error_message: Error description

        Returns:
            True if sent successfully, False otherwise
        """
        if not self.enabled or not self.webhook_url:
            return False

        try:
            payload = self._build_failure_payload(date, error_message)
            
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(self.webhook_url, json=payload)
                response.raise_for_status()
                
            logger.info(f"Failure notification sent to {self.platform}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to send failure notification: {e}")
            return False

    def _build_payload(
        self,
        summary: str,
        important_items: List[ContentItem],
        all_items_count: int,
        date: str,
        lang: str,
    ) -> Dict[str, Any]:
        """Build webhook payload based on platform.

        Args:
            summary: Markdown summary
            important_items: Important items
            all_items_count: Total items count
            date: Date string
            lang: Language code

        Returns:
            Platform-specific payload dict
        """
        if self.platform in ("feishu", "lark"):
            return self._build_feishu_payload(summary, important_items, date, lang)
        elif self.platform == "dingtalk":
            return self._build_dingtalk_payload(summary, important_items, date, lang)
        elif self.platform == "slack":
            return self._build_slack_payload(summary, important_items, date, lang)
        elif self.platform == "discord":
            return self._build_discord_payload(summary, important_items, date, lang)
        else:
            return self._build_generic_payload(summary, important_items, all_items_count, date, lang)

    def _build_generic_payload(
        self,
        summary: str,
        important_items: List[ContentItem],
        all_items_count: int,
        date: str,
        lang: str,
    ) -> Dict[str, Any]:
        """Build generic JSON payload."""
        return {
            "type": "newsrader_summary",
            "date": date,
            "language": lang,
            "total_items_fetched": all_items_count,
            "important_items_count": len(important_items),
            "summary": summary,
            "items": [
                {
                    "title": item.title,
                    "url": str(item.url),
                    "score": item.ai_score,
                    "tags": item.ai_tags,
                }
                for item in important_items[:10]  # Limit to top 10
            ],
        }

    def _build_feishu_payload(
        self,
        summary: str,
        important_items: List[ContentItem],
        date: str,
        lang: str,
    ) -> Dict[str, Any]:
        """Build Feishu/Lark card message payload with signature."""
        # Generate signature if secret is provided
        extra_data = {}
        if self.feishu_secret:
            timestamp, sign = self._generate_feishu_sign()
            if timestamp and sign:
                extra_data = {
                    "timestamp": timestamp,
                    "sign": sign
                }
        
        # Truncate summary for card display
        summary_preview = summary[:500] + "..." if len(summary) > 500 else summary
        
        elements = [
            {
                "tag": "div",
                "text": {
                    "content": f"**📰 NewsRader Daily Briefing ({lang.upper()})**\n{date}",
                    "tag": "lark_md"
                }
            },
            {
                "tag": "div",
                "text": {
                    "content": f"**Important Items:** {len(important_items)}\n\n{summary_preview}",
                    "tag": "lark_md"
                }
            },
        ]

        # Add top items
        for item in important_items[:5]:
            score_emoji = "🔥" if item.ai_score >= 8 else "⭐" if item.ai_score >= 6 else "•"
            elements.append({
                "tag": "div",
                "text": {
                    "content": f"{score_emoji} [{item.title}]({str(item.url)})\nScore: {item.ai_score}/10",
                    "tag": "lark_md"
                }
            })

        payload = {
            "msg_type": "interactive",
            "card": {
                "config": {
                    "wide_screen_mode": True
                },
                "header": {
                    "title": {
                        "content": f"NewsRader Summary - {date}",
                        "tag": "plain_text"
                    },
                    "template": "blue"
                },
                "elements": elements
            }
        }
        
        # Add signature to payload if available
        if extra_data:
            payload.update(extra_data)
        
        return payload

    def _build_dingtalk_payload(
        self,
        summary: str,
        important_items: List[ContentItem],
        date: str,
        lang: str,
    ) -> Dict[str, Any]:
        """Build DingTalk markdown payload."""
        text = f"## 📰 NewsRader Daily Briefing ({lang.upper()})\n\n"
        text += f"**Date:** {date}\n"
        text += f"**Important Items:** {len(important_items)}\n\n"
        
        # Add summary preview
        summary_preview = summary[:300] + "..." if len(summary) > 300 else summary
        text += f"**Summary Preview:**\n{summary_preview}\n\n"
        
        # Add top items
        text += "**Top Stories:**\n"
        for i, item in enumerate(important_items[:5], 1):
            score_emoji = "🔥" if item.ai_score >= 8 else "⭐" if item.ai_score >= 6 else "•"
            text += f"{i}. {score_emoji} [{item.title}]({str(item.url)}) (Score: {item.ai_score}/10)\n"

        return {
            "msgtype": "markdown",
            "markdown": {
                "title": f"NewsRader Summary - {date}",
                "text": text
            }
        }

    def _build_slack_payload(
        self,
        summary: str,
        important_items: List[ContentItem],
        date: str,
        lang: str,
    ) -> Dict[str, Any]:
        """Build Slack blocks payload."""
        blocks = [
            {
                "type": "header",
                "text": {
                    "type": "plain_text",
                    "text": f"📰 NewsRader Daily Briefing ({lang.upper()})",
                    "emoji": True
                }
            },
            {
                "type": "section",
                "fields": [
                    {
                        "type": "mrkdwn",
                        "text": f"*Date:*\n{date}"
                    },
                    {
                        "type": "mrkdwn",
                        "text": f"*Important Items:*\n{len(important_items)}"
                    }
                ]
            },
            {
                "type": "divider"
            }
        ]

        # Add summary
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": f"*Summary:*\n{summary[:1000]}..." if len(summary) > 1000 else f"*Summary:*\n{summary}"
            }
        })

        # Add top items
        blocks.append({
            "type": "section",
            "text": {
                "type": "mrkdwn",
                "text": "*Top Stories:*"
            }
        })

        for item in important_items[:5]:
            score_emoji = "🔥" if item.ai_score >= 8 else "⭐" if item.ai_score >= 6 else "•"
            blocks.append({
                "type": "section",
                "text": {
                    "type": "mrkdwn",
                    "text": f"{score_emoji} <{str(item.url)}|{item.title}> (Score: {item.ai_score}/10)"
                }
            })

        return {"blocks": blocks}

    def _build_discord_payload(
        self,
        summary: str,
        important_items: List[ContentItem],
        date: str,
        lang: str,
    ) -> Dict[str, Any]:
        """Build Discord embed payload."""
        # Build fields for top items
        fields = []
        for i, item in enumerate(important_items[:5], 1):
            score_emoji = "🔥" if item.ai_score >= 8 else "⭐" if item.ai_score >= 6 else "•"
            fields.append({
                "name": f"{i}. {score_emoji} {item.title[:100]}",
                "value": f"[View Article]({str(item.url)}) | Score: {item.ai_score}/10",
                "inline": False
            })

        return {
            "embeds": [
                {
                    "title": f"📰 NewsRader Daily Briefing ({lang.upper()})",
                    "description": summary[:2000] + "..." if len(summary) > 2000 else summary,
                    "color": 5814783,  # Blue color
                    "fields": fields,
                    "footer": {
                        "text": f"Generated on {date} • {len(important_items)} important items"
                    }
                }
            ]
        }

    def _build_failure_payload(self, date: str, error_message: str) -> Dict[str, Any]:
        """Build failure notification payload."""
        if self.platform in ("feishu", "lark"):
            return {
                "msg_type": "text",
                "content": {
                    "text": f"❌ NewsRader Run Failed\nDate: {date}\nError: {error_message}"
                }
            }
        elif self.platform == "slack":
            return {
                "blocks": [
                    {
                        "type": "section",
                        "text": {
                            "type": "mrkdwn",
                            "text": f"❌ *NewsRader Run Failed*\n*Date:* {date}\n*Error:* {error_message}"
                        }
                    }
                ]
            }
        else:
            return {
                "status": "error",
                "date": date,
                "error": error_message
            }
