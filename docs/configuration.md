# NewsRader Configuration Guide

NewsRader is configured through two main files:
- **`.env`** - API keys and secrets (never commit this file!)
- **`config.json`** - Application settings, sources, and preferences

---

## Quick Start

1. Copy the example configuration:
   ```bash
   cp config.example.json config.json
   cp .env.example .env
   ```

2. Edit `.env` and add your API keys:
   ```bash
   DEEPSEEK_API_KEY=sk-your-api-key-here
   ```

3. Customize `config.json` for your needs.

4. Run NewsRader:
   ```bash
   python run.py --hours 24
   ```

---

## Environment Variables (.env)

Store sensitive credentials in `.env`. This file should **never** be committed to version control.

### AI Provider API Keys

Choose at least one AI provider:

```bash
# DeepSeek (Recommended for Chinese users)
DEEPSEEK_API_KEY=sk-your-deepseek-key

# OpenAI
OPENAI_API_KEY=sk-your-openai-key

# Google Gemini
GOOGLE_API_KEY=your-gemini-key

# Anthropic Claude
ANTHROPIC_API_KEY=sk-ant-your-claude-key

# Aliyun DashScope (Qwen)
DASHSCOPE_API_KEY=sk-your-dashscope-key
```

### Data Source Credentials

Optional credentials to increase rate limits or enable additional features:

```bash
# GitHub API Token (increases rate limits from 60 to 5000 requests/hour)
GITHUB_TOKEN=ghp-your-token

# Reddit API (for authenticated access)
REDDIT_CLIENT_ID=your-client-id
REDDIT_CLIENT_SECRET=your-client-secret
REDDIT_USER_AGENT=NewsRader/1.0 by /u/yourusername

# Apify Token (for Twitter scraping)
APIFY_TOKEN=apify_api_your-token
```

### Notification Webhooks

Configure webhook URLs for different platforms:

```bash
# Feishu/Lark
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx
FEISHU_SECRET=your-secret

# DingTalk
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=xxx
DINGTALK_SECRET=SEC-your-secret

# Discord
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxx/yyy

# Slack
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/xxx/yyy/zzz
```

### Email Notifications

```bash
# QQ Mail
EMAIL_AUTH_CODE=your-auth-code

# Gmail (use App Password)
EMAIL_APP_PASSWORD=your-app-password
```

---

## Configuration File (config.json)

The main configuration file controls all aspects of NewsRader's behavior.

### AI Provider Configuration

Configure which AI model scores and summarizes content:

```json
{
  "ai": {
    "provider": "deepseek",
    "model": "deepseek/deepseek-chat",
    "base_url": null,
    "api_key_env": "DEEPSEEK_API_KEY",
    "temperature": 0.3,
    "max_tokens": 4096,
    "throttle_sec": 0.0,
    "languages": ["en", "zh"]
  }
}
```

**Supported Providers:**
- `deepseek` - DeepSeek Chat (recommended for Chinese)
- `openai` - GPT-4/GPT-3.5
- `gemini` - Google Gemini
- `anthropic` - Claude
- `ali` - Aliyun Qwen (DashScope)

**Parameters:**
- `provider`: AI provider name
- `model`: Model identifier (e.g., `gpt-4`, `claude-3-opus`)
- `base_url`: Custom API endpoint (optional, for proxies)
- `api_key_env`: Environment variable name containing the API key
- `temperature`: Creativity level (0.0-1.0, lower = more deterministic)
- `max_tokens`: Maximum tokens per request
- `throttle_sec`: Pause between requests in seconds (for rate limiting)
- `languages`: List of language codes to process (`en`, `zh`, etc.)

### AI Throttling

If your model has strict rate limits, slow down the scorer:

```json
{
  "ai": {
    "throttle_sec": 4.5
  }
}
```

- `throttle_sec`: Seconds to wait between scored items
- Default is `0` (no delay)
- Set to `4.5` for free-tier models (~15 requests/minute)
- Set back to `0` if you have higher rate limits

### Custom Base URL

Use a proxy or custom endpoint:

```json
{
  "ai": {
    "provider": "openai",
    "base_url": "https://your-proxy.com/v1"
  }
}
```

---

## Information Sources

All sources are configured under the `sources` key.

### Hacker News

```json
{
  "sources": {
    "hackernews": {
      "enabled": true,
      "fetch_top_stories": 30,
      "min_score": 100
    }
  }
}
```

**Parameters:**
- `enabled`: Enable/disable this source
- `fetch_top_stories`: Number of top stories to fetch
- `min_score`: Minimum score threshold for stories

### RSS Feeds

```json
{
  "sources": {
    "rss": [
      {
        "name": "TechCrunch",
        "url": "https://techcrunch.com/feed/",
        "enabled": true,
        "category": "tech"
      },
      {
        "name": "LWN.net Premium",
        "url": "https://lwn.net/headlines/full_text?key=${LWN_KEY}",
        "enabled": true,
        "category": "linux-kernel"
      }
    ]
  }
}
```

**Parameters:**
- `name`: Display name for the feed
- `url`: RSS feed URL
- `enabled`: Enable/disable this feed
- `category`: Optional category tag for filtering

**Environment Variable Substitution:**
RSS URLs support `${VAR_NAME}` syntax for secrets:
```json
"url": "https://lwn.net/headlines/full_text?key=${LWN_KEY}"
```
The variable is expanded at runtime from environment variables.

### Reddit

```json
{
  "sources": {
    "reddit": {
      "enabled": true,
      "subreddits": [
        {
          "subreddit": "MachineLearning",
          "enabled": true,
          "sort": "hot",
          "time_filter": "day",
          "fetch_limit": 15,
          "min_score": 60
        },
        {
          "subreddit": "technology",
          "enabled": true,
          "sort": "top",
          "time_filter": "week",
          "fetch_limit": 20,
          "min_score": 100
        }
      ]
    }
  }
}
```

**Parameters:**
- `subreddit`: Subreddit name (without r/)
- `enabled`: Enable/disable this subreddit
- `sort`: Sort method (`hot`, `new`, `top`, `rising`)
- `time_filter`: Time window (`hour`, `day`, `week`, `month`, `year`, `all`)
- `fetch_limit`: Maximum posts to fetch
- `min_score`: Minimum upvote score

### GitHub

```json
{
  "sources": {
    "github": [
      {
        "type": "repo_releases",
        "owner": "microsoft",
        "repo": "vscode",
        "enabled": true
      },
      {
        "type": "user_events",
        "username": "torvalds",
        "enabled": true
      }
    ]
  }
}
```

**Types:**
- `repo_releases`: Monitor repository releases
- `user_events`: Monitor user activity (commits, PRs, etc.)

**Parameters:**
- `type`: Source type
- `owner`: Repository owner (for repo_releases)
- `repo`: Repository name (for repo_releases)
- `username`: GitHub username (for user_events)
- `enabled`: Enable/disable this source

---

## Filtering

Content is scored 0-10 by AI:

- **9-10**: Groundbreaking - Major breakthroughs, paradigm shifts
- **7-8**: High Value - Important developments, deep technical content
- **5-6**: Interesting - Worth knowing but not urgent
- **3-4**: Low Priority - Generic or routine content
- **0-2**: Noise - Spam, off-topic, or trivial

```json
{
  "filtering": {
    "ai_score_threshold": 7.0,
    "time_window_hours": 24,
    "max_items_per_source": 50
  }
}
```

**Parameters:**
- `ai_score_threshold`: Only include content scoring >= this value
- `time_window_hours`: Fetch content from last N hours
- `max_items_per_source`: Maximum items to fetch per source (prevents overload)

---

## Output Configuration

Control how summaries are generated and saved:

```json
{
  "output": {
    "format": ["markdown", "html"],
    "directory": "data/output",
    "filename_pattern": "briefing-{date}.md",
    "include_summary": true,
    "include_raw_items": false
  }
}
```

**Parameters:**
- `format`: Output formats (`markdown`, `html`, `json`)
- `directory`: Output directory path
- `filename_pattern`: Filename pattern with `{date}` placeholder
- `include_summary`: Include AI-generated summary
- `include_raw_items`: Include raw fetched items (for debugging)

---

## Notifications

### Email Notifications

```json
{
  "notifications": {
    "email": {
      "enabled": false,
      "smtp_server": "smtp.qq.com",
      "smtp_port": 465,
      "sender_email": "your-email@qq.com",
      "auth_code_env": "EMAIL_AUTH_CODE",
      "recipients": ["recipient@example.com"],
      "use_ssl": true
    }
  }
}
```

**QQ Mail Example:**
- `smtp_server`: smtp.qq.com
- `smtp_port`: 465
- Get auth code from QQ Mail settings

**Gmail Example:**
- `smtp_server`: smtp.gmail.com
- `smtp_port`: 587
- Use App Password (not regular password)
- Enable 2FA first

### Webhook Notifications

Configure multiple webhook platforms:

```json
{
  "notifications": {
    "webhooks": {
      "feishu": {
        "enabled": false,
        "url_env": "FEISHU_WEBHOOK_URL",
        "secret_env": "FEISHU_SECRET",
        "platform": "feishu"
      },
      "dingtalk": {
        "enabled": false,
        "url_env": "DINGTALK_WEBHOOK_URL",
        "secret_env": "DINGTALK_SECRET",
        "platform": "dingtalk"
      },
      "discord": {
        "enabled": false,
        "url_env": "DISCORD_WEBHOOK_URL",
        "platform": "discord"
      },
      "slack": {
        "enabled": false,
        "url_env": "SLACK_WEBHOOK_URL",
        "platform": "slack"
      }
    }
  }
}
```

**Parameters:**
- `enabled`: Enable/disable this webhook
- `url_env`: Environment variable containing webhook URL
- `secret_env`: Environment variable containing secret (for signature auth)
- `platform`: Platform type for platform-specific formatting

See individual integration guides:
- [Feishu Integration](FEISHU_INTEGRATION_GUIDE.md)
- [DingTalk Integration](DINGTALK_INTEGRATION_GUIDE.md)
- [Discord Integration](DISCORD_INTEGRATION_GUIDE.md)

---

## Scheduling

Enable automatic periodic execution:

```json
{
  "scheduling": {
    "enabled": false,
    "cron": "0 8 * * *",
    "timezone": "UTC"
  }
}
```

**Parameters:**
- `enabled`: Enable scheduled execution
- `cron`: Cron expression (e.g., `0 8 * * *` = daily at 8 AM UTC)
- `timezone`: Timezone for cron schedule

**Common Cron Patterns:**
- `0 8 * * *` - Daily at 8 AM
- `0 */6 * * *` - Every 6 hours
- `0 8,20 * * *` - Twice daily (8 AM and 8 PM)
- `*/30 * * * *` - Every 30 minutes

---

## Logging

Configure logging behavior:

```json
{
  "logging": {
    "level": "INFO",
    "file": "data/newsrader.log",
    "max_size_mb": 10,
    "backup_count": 5
  }
}
```

**Parameters:**
- `level`: Log level (`DEBUG`, `INFO`, `WARNING`, `ERROR`, `CRITICAL`)
- `file`: Log file path
- `max_size_mb`: Maximum log file size before rotation
- `backup_count`: Number of backup log files to keep

---

## Using Presets

NewsRader includes pre-configured domain presets in `data/presets.json`. These are curated collections of sources organized by topic.

### Available Domains

- **AI / Machine Learning** - ML research, LLM tools, AI news
- **Tech News / Startups** - Technology news, startup launches
- **Systems / Infrastructure** - Linux, databases, distributed systems
- **Security / Privacy** - Security research, vulnerability reports
- **Web Development** - Frontend, backend, JavaScript ecosystem
- **Programming Languages** - Language design, compilers, PL theory
- **Open Source / DevTools** - Developer tools, open source projects
- **Science / Research** - Scientific papers, research highlights

### How to Use Presets

1. Browse `data/presets.json` to find domains that interest you
2. Copy the sources from your chosen domain(s) into `config.json`
3. Enable/disable individual sources as needed
4. Adjust parameters (fetch limits, score thresholds) to your preference

Example: To set up AI/ML monitoring, copy sources from the `ai-ml` domain:

```json
{
  "sources": {
    "reddit": {
      "enabled": true,
      "subreddits": [
        {
          "subreddit": "MachineLearning",
          "enabled": true,
          "sort": "hot",
          "fetch_limit": 15,
          "min_score": 60
        },
        {
          "subreddit": "LocalLLaMA",
          "enabled": true,
          "sort": "hot",
          "fetch_limit": 15,
          "min_score": 60
        }
      ]
    },
    "rss": [
      {
        "name": "Simon Willison",
        "url": "https://simonwillison.net/atom/everything/",
        "enabled": true,
        "category": "ai-tools"
      }
    ],
    "github": [
      {
        "type": "github_user",
        "username": "karpathy",
        "enabled": true
      }
    ]
  }
}
```

---

## Best Practices

### Security

1. **Never commit `.env`** - Add it to `.gitignore`
2. **Rotate API keys regularly** - Especially if accidentally exposed
3. **Use environment variables** for all secrets
4. **Limit webhook permissions** - Use platform-specific security features

### Performance

1. **Set appropriate `throttle_sec`** - Avoid hitting rate limits
2. **Adjust `fetch_limit`** - Don't fetch more than you need
3. **Use `min_score` filters** - Reduce noise from low-quality sources
4. **Monitor `max_items_per_source`** - Prevent single sources from dominating

### Maintenance

1. **Review sources periodically** - Remove inactive or low-value sources
2. **Update `ai_score_threshold`** - Tune based on your signal-to-noise ratio
3. **Check logs** - Monitor for errors or rate limit issues
4. **Test webhooks** - Verify notifications are working after changes

---

## Troubleshooting

### Common Issues

**AI API Errors:**
- Check API key is correct and active
- Verify `api_key_env` matches your `.env` variable name
- Increase `throttle_sec` if hitting rate limits

**Source Fetch Failures:**
- Check source URL is accessible
- Verify network connectivity
- Check logs for specific error messages

**Webhook Not Sending:**
- Verify webhook URL is correct
- Check platform-specific requirements (e.g., DingTalk signature)
- Test webhook manually using curl

**Email Not Sending:**
- Verify SMTP credentials
- Check firewall allows outbound SMTP
- For Gmail, ensure App Password is used (not regular password)

### Getting Help

1. Check the logs: `data/newsrader.log`
2. Review this configuration guide
3. Check platform-specific integration guides
4. Open an issue on GitHub with error details

---

## Version History

- **v1.0** - Initial configuration system with multi-platform support
  - AI provider configuration
  - Multiple source types (Hacker News, RSS, Reddit, GitHub)
  - Webhook notifications (Feishu, DingTalk, Discord, Slack)
  - Email notifications
  - Domain presets for easy setup
