# NewsRader Setup Guide for New Users

Welcome to NewsRader! This guide will help you get started quickly.

---

## 🎯 What is NewsRader?

NewsRader is an AI-powered news aggregation system that:

1. **Fetches** content from multiple sources (RSS, Reddit, Hacker News, GitHub)
2. **Scores** each item using AI (0-10 importance rating)
3. **Filters** out low-quality or irrelevant content
4. **Summarizes** important items with bilingual (EN/CN) explanations
5. **Delivers** briefings via email, webhooks, or saved files

Think of it as your personal AI news curator that finds the most important stories for you.

---

## ⚡ 5-Minute Quick Start

### Step 1: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 2: Copy Configuration Files

```bash
# Copy environment template
cp .env.example .env

# Copy configuration template
cp config.example.json config.json
```

### Step 3: Add Your API Key

Edit `.env` and add at least one AI provider key:

```bash
# Choose ONE of these (DeepSeek recommended for Chinese users):
DEEPSEEK_API_KEY=sk-your-deepseek-api-key-here
# OR
OPENAI_API_KEY=sk-your-openai-api-key-here
# OR
GOOGLE_API_KEY=your-gemini-api-key-here
```

**How to get API keys:**

- **DeepSeek**: https://platform.deepseek.com/ (recommended for Chinese)
- **OpenAI**: https://platform.openai.com/api-keys
- **Google Gemini**: https://makersuite.google.com/app/apikey

### Step 4: Run NewsRader

```bash
python run.py --hours 24
```

This will:

- Fetch news from the last 24 hours
- Score items using AI
- Generate a briefing in `data/output/`

That's it! You now have your first news briefing. 🎉

---

## 🔧 Customizing Your Setup

### Choosing Your News Sources

NewsRader comes with pre-configured "presets" - curated collections of sources organized by topic.

**Browse available presets:**

```bash
python run.py --list-interests
```

**Available topics:**

- AI / Machine Learning
- Systems / Infrastructure
- Security / Privacy
- Web Development
- Programming Languages / Compilers
- Embedded / Robotics / Hardware
- Open Source / DevTools
- Science / Research

**Set your default interests:**

```bash
# Set default interests (saved to config/user_preferences.json)
python run.py --select-interests ai-ml,systems,security
```

**Use interests temporarily:**

```bash
# Use specific interests for this run only
python run.py --interests ai-ml,webdev --hours 24
```

**Example: Set up AI/ML monitoring**
The presets system will automatically configure sources from your selected domains. No manual copying required!

Or start simple with just Hacker News:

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

### Adjusting AI Scoring

Control what gets included in your briefing:

```json
{
  "filtering": {
    "ai_score_threshold": 7.0,
    "time_window_hours": 24
  }
}
```

**Score meanings:**

- **9-10**: Groundbreaking - Major breakthroughs
- **7-8**: High Value - Important developments
- **5-6**: Interesting - Worth knowing
- **3-4**: Low Priority - Generic content
- **0-2**: Noise - Spam or trivial

**Recommendation:** Start with `7.0`, then adjust based on results.

---

## 📬 Setting Up Notifications

### Email Notifications

Add to `.env`:

```bash
SEND_EMAIL_ACCOUNT=your-email@qq.com
EMAIL_USERNAME=recipient@example.com
EMAIL_AUTH_CODE=your-email-auth-code
```

Then use the command line flag to send:

```bash
python run.py --hours 24 --email
```

**For QQ Mail:**

1. Go to QQ Mail settings
2. Enable POP3/SMTP service
3. Generate authorization code
4. Use that code in `.env` as `EMAIL_AUTH_CODE`

**For Gmail:**

- Use App Password (not regular password)
- Enable 2FA first
- Server: `smtp.gmail.com`, Port: `587`

### Webhook Notifications

Configure webhooks in `.env` first, then use the flag to send.

#### Feishu/Lark

1. Create a group bot in Feishu
2. Enable signature verification
3. Copy webhook URL and secret

Add to `.env`:

```bash
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx
FEISHU_SECRET=your-secret
```

Then send:

```bash
python run.py --hours 24 --webhook
```

#### DingTalk

Similar to Feishu, but use DingTalk-specific credentials:

```bash
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=xxx
DINGTALK_SECRET=SEC-your-secret
```

#### Discord

1. Create a webhook in your Discord channel
2. Copy the webhook URL

Add to `.env`:

```bash
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxx/yyy
```

No secret needed for Discord!

#### Slack

Add to `.env`:

```bash
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
```

**Tip:** You can send both email and webhook at the same time:

```bash
python run.py --hours 24 --email --webhook
```

---

## 🔄 Automating with GitHub Actions

Want daily briefings without manual runs? Use GitHub Actions!

Create `.github/workflows/daily.yml`:

```yaml
name: Daily News Briefing

on:
  schedule:
    - cron: '0 8 * * *' # Daily at 8 AM UTC
  workflow_dispatch: # Allow manual trigger

jobs:
  generate:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: pip install -r requirements.txt

      - name: Run NewsRader
        env:
          DEEPSEEK_API_KEY: ${{ secrets.DEEPSEEK_API_KEY }}
        run: python run.py --hours 24

      - name: Commit reports
        run: |
          git config user.name "GitHub Actions"
          git config user.email "actions@github.com"
          git add data/output/
          git commit -m "Update news briefing" || exit 0
          git push
```

Then add your API key to GitHub Secrets:

1. Go to repository Settings → Secrets and variables → Actions
2. Click "New repository secret"
3. Name: `DEEPSEEK_API_KEY`
4. Value: Your actual API key

Now NewsRader runs automatically every day! 🚀

---

## 🐳 Docker Deployment

Prefer containers? Use Docker:

```bash
# Build image
docker build -t newsrader .

# Run once
docker run -v $(pwd)/data:/app/data \
           -v $(pwd)/output:/app/output \
           --env-file .env \
           newsrader

# Or use docker-compose
docker-compose up
```

---

## 📊 Understanding Output

After running, check `data/output/` for generated files:

```
data/output/
└── briefing-2026-05-17.md
```

The briefing includes:

- **Summary**: AI-generated overview of top stories
- **Important Items**: Detailed breakdown of high-scoring items
- **Bilingual Content**: Both English and Chinese summaries
- **Links**: Direct links to original articles

---

## 🛠️ Troubleshooting

### "API key not found" error

**Problem:** NewsRader can't find your API key.

**Solution:**

1. Check `.env` file exists (not `.env.example`)
2. Verify variable name matches `api_key_env` in `config.json`
3. Ensure no extra spaces in the value

### "No items fetched" message

**Problem:** No news items were found.

**Solution:**

1. Check source URLs are accessible
2. Increase `time_window_hours` if too restrictive
3. Lower `min_score` threshold for sources
4. Check network connectivity

### "Rate limit exceeded" error

**Problem:** Hitting API rate limits.

**Solution:**

1. Add `throttle_sec` to AI config:
   ```json
   {
     "ai": {
       "throttle_sec": 4.5
     }
   }
   ```
2. Reduce `fetch_top_stories` or `fetch_limit` values
3. Upgrade to paid API tier if available

### Webhook not sending

**Problem:** Notifications aren't arriving.

**Solution:**

1. Verify webhook URL is correct
2. Check platform-specific requirements:
   - Feishu/DingTalk: Signature must be enabled
   - Discord: Webhook must be active
3. Test webhook manually with curl
4. Check logs for error messages

---

## 📚 Next Steps

Now that you're set up:

1. **Explore Presets**: Browse `data/presets.json` for more source ideas
2. **Fine-tune Filtering**: Adjust `ai_score_threshold` based on your preferences
3. **Add More Sources**: Mix and match from different domains
4. **Set Up Automation**: Configure GitHub Actions or cron jobs
5. **Customize Output**: Try HTML format or RSS feeds

**Read More:**

- [Configuration Guide](docs/configuration.md) - Complete reference
- [Integration Guides](FEISHU_INTEGRATION_GUIDE.md) - Platform-specific setup
- [Data Directory](data/README.md) - Understanding output files

---

## 💡 Tips for Best Results

1. **Start Simple**: Begin with 1-2 sources, then expand
2. **Monitor Quality**: Review first few briefings, adjust thresholds
3. **Rotate Sources**: Remove inactive or low-value sources periodically
4. **Use Throttling**: Prevent API rate limit issues
5. **Backup Config**: Keep copies of working configurations
6. **Check Logs**: Monitor `data/newsrader.log` for issues

---

## 🆘 Getting Help

If you're stuck:

1. Check the logs: `data/newsrader.log`
2. Review this setup guide
3. Read the [Configuration Guide](docs/configuration.md)
4. Search existing GitHub issues
5. Open a new issue with error details

---

Happy news curating! 🎉
