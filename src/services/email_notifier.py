"""Email notification service for NewsRader.

Sends daily briefings via email using SMTP.
Supports both HTML and plain text emails with attachments.
"""

import logging
import os
import smtplib
from datetime import datetime
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path
from typing import List, Optional, Dict, Any

from src.models import ContentItem

logger = logging.getLogger(__name__)


class EmailNotifier:
    """Send news briefings via email."""

    def __init__(self, config: Dict[str, Any]):
        """Initialize email notifier.

        Args:
            config: Email configuration with keys:
                - smtp_server: SMTP server address (e.g., 'smtp.qq.com')
                - smtp_port: SMTP port (465 for SSL, 587 for TLS)
                - sender_email: Sender email address (e.g., 'xxx@qq.com')
                - auth_code_env: Environment variable name for authorization code
                - sender_name: Display name for sender
                - recipients: List of recipient email addresses
                - use_ssl: Whether to use SSL (True for QQ) or TLS (False)
                - max_retries: Maximum retry attempts
                - attach_reports: Whether to attach report files
        """
        self.config = config
        self.smtp_server = config.get('smtp_server', 'smtp.qq.com')
        self.smtp_port = config.get('smtp_port', 465)
        self.sender_email = config.get('sender_email', config.get('email_address', ''))
        self.auth_code_env = config.get('auth_code_env', config.get('password_env', 'EMAIL_AUTH_CODE'))
        self.sender_name = config.get('sender_name', 'NewsRader')
        self.recipients = config.get('recipients', [])
        self.use_ssl = config.get('use_ssl', True)  # QQ邮箱默认使用SSL
        self.max_retries = config.get('max_retries', 3)
        self.attach_reports = config.get('attach_reports', False)
        self.template_dir = config.get('template_dir', None)

        # Get authorization code from environment (QQ邮箱使用授权码，不是密码)
        self.auth_code = os.getenv(self.auth_code_env, '')

        if not self.sender_email:
            logger.warning("Sender email address not configured")
        if not self.auth_code:
            logger.warning(f"Email authorization code not found in env var '{self.auth_code_env}'")
            logger.warning("Please get your auth code from QQ Mail settings -> Account -> POP3/IMAP/SMTP")

    def _connect_smtp(self):
        """Connect to SMTP server with authentication.

        Returns:
            Authenticated SMTP server instance

        Raises:
            smtplib.SMTPException: If connection or authentication fails
        """
        try:
            if self.use_ssl:
                # SSL connection (port 465)
                server = smtplib.SMTP_SSL(self.smtp_server, self.smtp_port)
            else:
                # TLS connection (port 587)
                server = smtplib.SMTP(self.smtp_server, self.smtp_port)
                server.ehlo()
                server.starttls()
                server.ehlo()

            # Login with authorization code (QQ邮箱使用授权码登录)
            if self.auth_code:
                server.login(self.sender_email, self.auth_code)
            else:
                logger.warning("No authorization code provided for SMTP authentication")

            return server

        except smtplib.SMTPAuthenticationError as e:
            logger.error(f"SMTP authentication failed: {e}")
            raise
        except smtplib.SMTPException as e:
            logger.error(f"SMTP connection failed: {e}")
            raise

    def _create_message(
        self,
        subject: str,
        body: str,
        recipients: List[str],
        html: bool = True
    ) -> MIMEMultipart:
        """Create email message.

        Args:
            subject: Email subject
            body: Email body content
            recipients: List of recipient addresses
            html: Whether body is HTML (True) or plain text (False)

        Returns:
            MIMEMultipart message object
        """
        msg = MIMEMultipart('alternative' if html else 'mixed')
        msg['Subject'] = subject
        msg['From'] = f"{self.sender_name} <{self.sender_email}>"
        msg['To'] = ', '.join(recipients)

        if html:
            # Add both plain text and HTML versions
            text_version = self._html_to_text(body)
            msg.attach(MIMEText(text_version, 'plain', 'utf-8'))
            msg.attach(MIMEText(body, 'html', 'utf-8'))
        else:
            msg.attach(MIMEText(body, 'plain', 'utf-8'))

        return msg

    def _add_attachment(self, msg: MIMEMultipart, filepath: str):
        """Add attachment to email message.

        Args:
            msg: Email message object
            filepath: Path to file to attach
        """
        try:
            path = Path(filepath)
            if not path.exists():
                logger.warning(f"Attachment file not found: {filepath}")
                return

            with open(filepath, 'rb') as f:
                part = MIMEBase('application', 'octet-stream')
                part.set_payload(f.read())
                encoders.encode_base64(part)
                part.add_header(
                    'Content-Disposition',
                    f'attachment; filename="{path.name}"'
                )
                msg.attach(part)

            logger.info(f"Attached file: {path.name}")

        except Exception as e:
            logger.error(f"Failed to attach file {filepath}: {e}")

    def _generate_subject(self, date: datetime, item_count: int) -> str:
        """Generate email subject line.

        Args:
            date: Briefing date
            item_count: Number of items in briefing

        Returns:
            Formatted subject string
        """
        date_str = date.strftime('%Y-%m-%d')
        return f"📰 NewsRader Daily Briefing - {date_str} ({item_count} items)"

    def _generate_html_briefing(self, items: List[ContentItem]) -> str:
        """Generate HTML-formatted briefing.

        Args:
            items: List of content items

        Returns:
            HTML string
        """
        html = """<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <style>
        body {{
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            line-height: 1.6;
            max-width: 800px;
            margin: 0 auto;
            padding: 20px;
            color: #333;
        }}
        .header {{
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
            padding: 30px;
            border-radius: 10px;
            margin-bottom: 30px;
        }}
        .header h1 {{
            margin: 0 0 10px 0;
        }}
        .item {{
            background: #f9f9f9;
            padding: 20px;
            margin-bottom: 20px;
            border-radius: 8px;
            border-left: 4px solid #667eea;
        }}
        .item h2 {{
            margin: 0 0 10px 0;
            font-size: 1.3em;
        }}
        .item h2 a {{
            color: #333;
            text-decoration: none;
        }}
        .item h2 a:hover {{
            color: #667eea;
        }}
        .meta {{
            color: #666;
            font-size: 0.9em;
            margin-bottom: 10px;
        }}
        .score {{
            display: inline-block;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: bold;
            font-size: 0.9em;
            margin-right: 10px;
        }}
        .score-high {{
            background: #ff6b6b;
            color: white;
        }}
        .score-medium {{
            background: #ffd93d;
            color: #333;
        }}
        .score-low {{
            background: #6bcf7f;
            color: white;
        }}
        .content {{
            margin-top: 10px;
            color: #555;
        }}
        .footer {{
            margin-top: 40px;
            padding-top: 20px;
            border-top: 1px solid #ddd;
            color: #999;
            font-size: 0.9em;
            text-align: center;
        }}
    </style>
</head>
<body>
    <div class="header">
        <h1>📰 NewsRader Daily Briefing</h1>
        <p>{{date}}</p>
        <p><strong>{{count}} important items curated for you</strong></p>
    </div>
"""

        date_str = datetime.now().strftime('%B %d, %Y')
        html = html.format(date=date_str, count=len(items))

        # Add items
        for idx, item in enumerate(items, 1):
            # Determine score class
            score_class = "score-low"
            score_emoji = "•"
            if item.ai_score and item.ai_score >= 8:
                score_class = "score-high"
                score_emoji = "🔥"
            elif item.ai_score and item.ai_score >= 6:
                score_class = "score-medium"
                score_emoji = "⭐"

            score_badge = ""
            if item.ai_score:
                score_badge = f'<span class="score {score_class}">{score_emoji} {item.ai_score:.1f}/10</span>'

            author_str = f" by {item.author}" if item.author else ""
            time_str = item.published_at.strftime('%H:%M') if item.published_at else ''

            html += f"""
    <div class="item">
        <h2><a href="{item.url}">{idx}. {item.title}</a></h2>
        <div class="meta">
            {score_badge}
            <strong>Source:</strong> {item.source_type.value}{author_str} · {time_str}
        </div>
"""

            if item.content:
                preview = item.content[:300]
                if len(item.content) > 300:
                    preview += "..."
                html += f'        <div class="content">{preview}</div>\n'

            if item.ai_tags:
                tags_html = ' '.join([f'<code>#{tag}</code>' for tag in item.ai_tags[:5]])
                html += f'        <div style="margin-top: 10px;">{tags_html}</div>\n'

            html += "    </div>\n"

        # Footer
        html += """
    <div class="footer">
        <p>Generated by NewsRader | AI-powered news aggregation</p>
        <p>To unsubscribe or change preferences, contact your administrator</p>
    </div>
</body>
</html>"""

        return html

    def _generate_text_briefing(self, items: List[ContentItem]) -> str:
        """Generate plain text briefing.

        Args:
            items: List of content items

        Returns:
            Plain text string
        """
        lines = []
        date_str = datetime.now().strftime('%Y-%m-%d')

        lines.append(f"📰 NewsRader Daily Briefing - {date_str}")
        lines.append("=" * 60)
        lines.append(f"\n{len(items)} important items curated for you\n")
        lines.append("-" * 60)

        for idx, item in enumerate(items, 1):
            # Score indicator
            score_str = ""
            if item.ai_score:
                if item.ai_score >= 8:
                    score_str = f"[🔥 {item.ai_score:.1f}/10] "
                elif item.ai_score >= 6:
                    score_str = f"[⭐ {item.ai_score:.1f}/10] "
                else:
                    score_str = f"[• {item.ai_score:.1f}/10] "

            lines.append(f"\n{idx}. {score_str}{item.title}")
            lines.append(f"   URL: {item.url}")

            author_str = f" by {item.author}" if item.author else ""
            time_str = item.published_at.strftime('%H:%M') if item.published_at else ''
            lines.append(f"   Source: {item.source_type.value}{author_str} · {time_str}")

            if item.content:
                preview = item.content[:200]
                if len(item.content) > 200:
                    preview += "..."
                lines.append(f"   Preview: {preview}")

            if item.ai_tags:
                tags_str = ', '.join(item.ai_tags[:5])
                lines.append(f"   Tags: {tags_str}")

            lines.append("-" * 60)

        lines.append("\nGenerated by NewsRader | AI-powered news aggregation")

        return '\n'.join(lines)

    def _html_to_text(self, html: str) -> str:
        """Convert HTML to plain text (basic conversion).

        Args:
            html: HTML string

        Returns:
            Plain text approximation
        """
        # Very basic HTML to text conversion
        text = html
        # Remove HTML tags
        import re
        text = re.sub(r'<[^>]+>', '', text)
        # Decode HTML entities
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        return text.strip()

    def _render_template(self, template: str, variables: Dict[str, Any]) -> str:
        """Render template with variable substitution.

        Args:
            template: Template string with {{variable}} placeholders
            variables: Dictionary of variable values

        Returns:
            Rendered string
        """
        result = template
        for key, value in variables.items():
            result = result.replace(f"{{{{{key}}}}}", str(value))
        return result

    async def send_email(
        self,
        subject: str,
        body: str,
        recipients: List[str],
        html: bool = True,
        attachments: Optional[List[str]] = None
    ) -> bool:
        """Send email with retry logic.

        Args:
            subject: Email subject
            body: Email body content
            recipients: List of recipient addresses
            html: Whether body is HTML
            attachments: List of file paths to attach

        Returns:
            True if sent successfully, False otherwise
        """
        for attempt in range(1, self.max_retries + 1):
            try:
                logger.info(f"Sending email (attempt {attempt}/{self.max_retries})...")

                # Create message
                msg = self._create_message(subject, body, recipients, html)

                # Add attachments
                if attachments:
                    for filepath in attachments:
                        self._add_attachment(msg, filepath)

                # Connect and send
                server = self._connect_smtp()
                try:
                    server.sendmail(
                        self.sender_email,
                        recipients,
                        msg.as_string()
                    )
                    logger.info(f"✓ Email sent successfully to {len(recipients)} recipient(s)")
                    return True
                finally:
                    server.quit()

            except Exception as e:
                logger.error(f"Email send attempt {attempt} failed: {e}")
                if attempt < self.max_retries:
                    import asyncio
                    await asyncio.sleep(2 ** attempt)  # Exponential backoff
                else:
                    logger.error(f"All {self.max_retries} attempts failed")
                    return False

        return False

    async def send_daily_briefing(
        self,
        items: List[ContentItem],
        date: Optional[datetime] = None,
        language: str = 'en',
        attachments: Optional[List[str]] = None
    ) -> bool:
        """Send daily briefing email.

        Args:
            items: List of content items to include
            date: Briefing date (defaults to now)
            language: Language code ('en' or 'zh')
            attachments: Optional list of file paths to attach

        Returns:
            True if sent successfully, False otherwise
        """
        if date is None:
            date = datetime.now()

        # Use configured recipients if not specified in attachments
        recipients = self.recipients
        if not recipients:
            logger.warning("No recipients configured for email notifications")
            return False

        # Generate subject
        subject = self._generate_subject(date, len(items))

        # Generate content
        html_content = self._generate_html_briefing(items)
        text_content = self._generate_text_briefing(items)

        # Prepare attachments
        all_attachments = []
        if attachments:
            all_attachments.extend(attachments)

        # Send HTML email
        success = await self.send_email(
            subject=subject,
            body=html_content,
            recipients=recipients,
            html=True,
            attachments=all_attachments if all_attachments else None
        )

        if success:
            logger.info(f"✓ Daily briefing sent to {len(recipients)} recipient(s)")
        else:
            logger.error("✗ Failed to send daily briefing")

        return success
