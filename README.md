![NewsRader Logo](images/NewsRader_logo_max.png)

# NewsRader

**AI 驱动的智能新闻聚合系统**

🚀 多源采集、AI 评分、双语摘要、多种通知方式

---

## 目录

- [项目简介](#项目简介)
- [核心功能](#核心功能)
- [快速开始](#快速开始)
- [安装配置](#安装配置)
- [使用指南](#使用指南)
- [配置说明](#配置说明)
- [兴趣域](#兴趣域)
- [通知方式](#通知方式)
- [Docker 部署](#docker-部署)
- [自动化部署](#自动化部署)
- [最佳实践](#最佳实践)
- [常见问题](#常见问题)
- [项目结构](#项目结构)
- [贡献指南](#贡献指南)
- [许可证](#许可证)
- [致谢](#致谢)

---

## 项目简介

NewsRader 是一个功能强大的 AI 驱动新闻聚合系统，它能够：

- 📰 **多源采集** - 从 RSS、Reddit、Hacker News、GitHub 等多个平台聚合内容
- 🤖 **AI 智能评分** - 使用大语言模型对新闻重要性进行 0-10 分评分
- 🌐 **双语摘要** - 自动生成中英文双语摘要
- 📬 **多种通知** - 支持邮件、飞书、钉钉、Discord、Slack 等通知
- 💾 **多格式输出** - Markdown、HTML、RSS Feed

### 为什么选择 NewsRader？

1. **智能过滤** - AI 自动筛选最有价值的新闻，节省您的时间
2. **可配置性强** - 支持自定义兴趣域，只关注您真正关心的内容
3. **通知及时** - 多种平台集成，随时随地获取最新简报
4. **开源免费** - MIT 许可证，自由使用和修改
5. **多模型支持** - 支持 DeepSeek、OpenAI、Gemini、Claude、Qwen 等多种 AI 模型

### 适用场景

- **技术从业者** - 追踪技术动态、开源项目更新
- **研究人员** - 监控学术论文、领域发展
- **产品经理** - 了解行业趋势、竞品动态
- **学生/爱好者** - 学习新技术、拓展视野

---

## 核心功能

### 🎯 多信息源

- **RSS 源** - 支持自定义 RSS 订阅，可配置每个源的 fetch_limit
- **Reddit** - 支持多个 subreddit 监控，可按 hot/top/new 排序
- **Hacker News** - 抓取热门故事，可按分数筛选
- **GitHub** - 追踪仓库发布、用户活动等
- **Twitter/X** (可选) - 追踪推文（需要额外配置）

### 🤖 AI 能力

- **重要性评分** (0-10 分) - 由 AI 评估每条新闻的重要程度
  - 9-10 分：突破性、重大新闻
  - 7-8 分：重要、有价值的内容
  - 5-6 分：值得了解的内容
  - 3-4 分：低优先级
  - 0-2 分：噪音、可忽略

- **智能摘要** - 自动生成简洁明了的摘要
- **内容丰富** - 补充背景知识，帮助理解
- **多模型支持** - DeepSeek、OpenAI、Gemini、Claude、Qwen、Tencent Hunyuan、NVIDIA、BlazeAI 等
- **多密钥容错** - 支持配置多个 API 密钥，自动故障转移

### 📬 通知方式

NewsRader 支持多种通知方式，让您及时获取新闻简报：

#### 邮件通知

![邮件通知效果](images/email_notify.png)

#### 飞书/Lark 通知

![飞书通知效果](images/feishu_notify.png)

#### 钉钉通知

![钉钉通知效果](images/dingtalk_notify.png)

#### Discord 通知

![Discord通知效果](images/discord_notify.png)

#### HTML 预览

![HTML输出效果](images/html_view.png)

### 📄 输出格式

- **Markdown** - 适合阅读的友好格式
- **HTML** - 美观的网页格式，支持深色/浅色主题
- **RSS Feed** - 可订阅的 RSS 源
- **邮件通知** - 专业的邮件简报

---

## 快速开始

### 前置要求

- Python 3.10+
- 至少一个 AI API Key (DeepSeek 推荐给中国用户)
- Git (可选，用于克隆仓库)

### 5 分钟快速上手

1. **克隆仓库**

```bash
git clone https://github.com/yourusername/NewsRader.git
cd NewsRader
```

2. **安装依赖**

```bash
# 使用虚拟环境推荐
python -m venv venv
venv\Scripts\activate  # Windows
# source venv/bin/activate  # Linux/Mac

pip install -r requirements.txt
```

3. **配置环境变量**

```bash
cp .env.example .env
# 编辑 .env，添加您的 API Key
```

至少配置一个 AI 提供商：

```bash
# DeepSeek (推荐)
DEEPSEEK_API_KEY=sk-your-key-here

# 或者 OpenAI
OPENAI_API_KEY=sk-your-key-here
```

4. **配置应用**

```bash
cp config.example.json config.json
# 根据需要编辑 config.json
```

默认配置已经可以正常使用，您可以根据需要调整数据源。

5. **运行程序**

```bash
# 最简单的方式，获取过去 24 小时新闻
python run.py --hours 24

# 或查看所有可用命令
python run.py --help
```

6. **查看结果**

生成的简报在 `data/output/` 目录下。

---

## 安装配置

### 环境变量配置

编辑 `.env` 文件，配置您的密钥：

```bash
# =============================================================================
# AI 提供商 (至少配置一个)
# =============================================================================

# DeepSeek - 推荐给中国用户
DEEPSEEK_API_KEY=sk-xxx

# OpenAI
OPENAI_API_KEY=sk-xxx

# Google Gemini
GOOGLE_API_KEY=xxx

# Anthropic Claude
ANTHROPIC_API_KEY=sk-ant-xxx

# Aliyun Qwen
DASHSCOPE_API_KEY=sk-xxx

# NVIDIA API
NVIDIA_API_KEY=nvapi-xxx

# BlazeAI
BLAZEAI_API_KEY=blz-xxx

# Tencent Hunyuan
TENCENT_HUNYUAN_API_KEY=xxx

# =============================================================================
# 数据源凭证 (可选)
# =============================================================================

# GitHub Token - 提高速率限制
GITHUB_TOKEN=ghp-xxx

# Reddit API
REDDIT_CLIENT_ID=xxx
REDDIT_CLIENT_SECRET=xxx
REDDIT_USER_AGENT=NewsRader/1.0

# =============================================================================
# 通知 Webhook (可选)
# =============================================================================

# 飞书/Lark
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx
FEISHU_SECRET=xxx

# 钉钉
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=xxx
DINGTALK_SECRET=SEC-xxx

# Discord
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxx/yyy

# Slack
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/xxx/yyy/zzz

# =============================================================================
# 邮件通知 (可选)
# =============================================================================

SEND_EMAIL_ACCOUNT=your-email@qq.com
EMAIL_USERNAME=recipient@example.com
EMAIL_AUTH_CODE=your-qq-auth-code

# =============================================================================
# 其他设置
# =============================================================================

# 日志级别 (DEBUG/INFO/WARNING/ERROR)
LOG_LEVEL=INFO

# 数据库 URL (默认 SQLite)
DATABASE_URL=sqlite:///data/newsrader.db
```

### 配置文件

主要配置在 `config.json` 中：

- `ai` - AI 模型和评分配置
- `sources` - 数据源配置
- `filtering` - 过滤和阈值
- `output` - 输出格式配置

详细配置说明见下文。

---

## 使用指南

### 基本用法

```bash
# 最简单的方式，使用默认配置
python run.py

# 获取过去 24 小时新闻
python run.py --hours 24

# 只显示最重要的 10 条
python run.py --limit 10

# 组合使用
python run.py --hours 48 --limit 15
```

### 命令行参数

| 参数                 | 说明                 | 示例                                |
| -------------------- | -------------------- | ----------------------------------- |
| `--hours`            | 时间窗口（小时）     | `--hours 48`                        |
| `--limit`            | 输出数量限制         | `--limit 15`                        |
| `--sources`          | 指定数据源           | `--sources rss hackernews`          |
| `--interests`        | 指定兴趣域           | `--interests ai-ml,systems`         |
| `--list-interests`   | 列出所有兴趣域       |                                     |
| `--select-interests` | 保存默认兴趣域       | `--select-interests ai-ml,security` |
| `--email`            | 发送邮件通知         |                                     |
| `--webhook`          | 发送 Webhook 通知    |                                     |
| `--no-cache`         | 强制刷新缓存         |                                     |
| `--fresh`            | 强制刷新缓存（别名） |                                     |
| `--verbose`          | 详细日志输出         |                                     |
| `--dry-run`          | 测试模式（不保存）   |                                     |
| `--help`             | 显示帮助信息         |                                     |

### 查看所有可用兴趣域

```bash
python run.py --list-interests
```

这将列出所有预设的兴趣域及其说明。

### 设置默认兴趣域

```bash
python run.py --select-interests ai-ml,systems,security
```

设置后，下次运行不带 `--interests` 参数时将自动使用这些兴趣域。

### 使用指定兴趣域运行

```bash
# 临时使用指定兴趣域
python run.py --interests ai-ml,webdev

# 结合其他参数
python run.py --interests ai-ml --hours 24 --email
```

### 发送通知

```bash
# 发送邮件
python run.py --email

# 发送 webhook
python run.py --webhook

# 同时发送
python run.py --email --webhook
```

### 调试模式

```bash
# 详细日志
python run.py --verbose

# 测试模式（不保存输出）
python run.py --dry-run

# 强制刷新缓存
python run.py --no-cache
```

---

## 配置说明

### AI 配置

```json
{
  "ai": {
    "enabled": true,
    "temperature": 0.3,
    "max_tokens": 4096,
    "throttle_sec": 0.0,
    "languages": ["en", "zh"],
    "providers": [
      {
        "name": "deepseek",
        "model": "deepseek-chat"
      },
      {
        "name": "openai",
        "model": "gpt-4o-mini"
      },
      {
        "name": "blazeai"
      }
    ]
  }
}
```

**参数说明：**

- `temperature` - 控制 AI 输出的随机性（0-1，默认 0.3）
- `max_tokens` - 最大输出 token 数
- `throttle_sec` - 请求间隔秒数（防止速率限制）
- `providers` - AI 提供商列表，按优先级排序

### 数据源配置

```json
{
  "sources": {
    "hackernews": {
      "enabled": true,
      "fetch_top_stories": 30,
      "min_score": 100
    },
    "rss": [
      {
        "name": "Hacker News",
        "url": "https://news.ycombinator.com/rss",
        "enabled": true,
        "category": "tech",
        "fetch_limit": 20
      }
    ],
    "reddit": {
      "enabled": true,
      "subreddits": [
        {
          "subreddit": "MachineLearning",
          "enabled": true,
          "sort": "hot",
          "fetch_limit": 15,
          "min_score": 60
        }
      ]
    },
    "github": {
      "enabled": true,
      "sources": [
        {
          "type": "repo_releases",
          "owner": "vllm-project",
          "repo": "vllm",
          "enabled": true
        },
        {
          "type": "user_events",
          "username": "karpathy",
          "enabled": true
        }
      ]
    }
  }
}
```

**参数说明：**

- `hackernews` - Hacker News 配置
  - `fetch_top_stories` - 抓取的热门故事数量
  - `min_score` - 最低分数阈值

- `rss` - RSS 源列表
  - `fetch_limit` - 每个源的抓取数量

- `reddit` - Reddit 配置
  - `sort` - 排序方式 (hot/top/new/rising)
  - `min_score` - 最低分数阈值

- `github` - GitHub 配置
  - 支持 `repo_releases` 和 `user_events` 类型

### 过滤配置

```json
{
  "filtering": {
    "ai_score_threshold": 7.0,
    "time_window_hours": 24,
    "max_items_per_source": 20,
    "max_items_for_ai": 30,
    "final_item_count": 15
  }
}
```

**参数说明：**

- `ai_score_threshold` - AI 评分阈值，低于此分的将被过滤
- `time_window_hours` - 时间窗口（小时）
- `max_items_per_source` - 每个数据源的最大条目数
- `max_items_for_ai` - 送入 AI 评分的最大条目数
- `final_item_count` - 最终输出的条目数

### 输出配置

```json
{
  "output": {
    "language": "bilingual",
    "output_dir": "./data/output",
    "markdown": {
      "enabled": true
    },
    "html": {
      "enabled": true
    },
    "rss": {
      "enabled": true,
      "title": "NewsRader - Daily Tech News",
      "link": "https://example.com",
      "description": "Daily curated tech news powered by AI"
    }
  }
}
```

**参数说明：**

- `language` - 输出语言 (en/zh/bilingual)
- `output_dir` - 输出目录
- 各格式的 `enabled` - 是否生成该格式

---

## 兴趣域

NewsRader 内置了多个兴趣域（Presets），可以根据自己的兴趣定制内容：

| ID         | 名称                   | 说明                              |
| ---------- | ---------------------- | --------------------------------- |
| `ai-ml`    | AI / 机器学习          | 大模型、深度学习、NLP、计算机视觉 |
| `systems`  | 系统 / 基础设施        | Linux、容器、Kubernetes、性能优化 |
| `security` | 安全 / 隐私            | 安全漏洞、加密、恶意软件          |
| `webdev`   | Web 开发               | 前端、后端、JavaScript、React     |
| `pl`       | 编程语言 / 编译器      | Rust、Go、类型系统、LLVM          |
| `embedded` | 嵌入式 / 机器人 / 硬件 | 嵌入式系统、机器人、IoT           |
| `devtools` | 开源 / 开发工具        | CLI 工具、编辑器、Git             |
| `science`  | 科学 / 研究            | 科学研究、论文、arxiv             |

### 使用兴趣域

```bash
# 查看所有兴趣域
python run.py --list-interests

# 使用多个兴趣域
python run.py --interests ai-ml,systems

# 设置默认兴趣域
python run.py --select-interests ai-ml,security
```

### 自定义兴趣域

您可以编辑 `config/presets.json` 添加自定义兴趣域：

```json
{
  "domains": [
    {
      "id": "my-domain",
      "name": "我的兴趣",
      "name_zh": "我的兴趣",
      "keywords": ["关键词1", "关键词2"],
      "sources": [
        {
          "type": "rss",
          "description": "我的 RSS",
          "config": {
            "name": "我的源",
            "url": "https://example.com/rss",
            "enabled": true
          }
        }
      ]
    }
  ]
}
```

---

## 通知方式

### 邮件通知

配置 `.env`：

```bash
EMAIL_AUTH_CODE=your-qq-auth-code
SEND_EMAIL_ACCOUNT=your-email@qq.com
EMAIL_USERNAME=recipient@example.com
```

运行时使用：

```bash
python run.py --email
```

**QQ 邮箱设置步骤：**

1. 登录 QQ 邮箱
2. 设置 → 账户 → POP3/IMAP/SMTP/Exchange/CardDAV/CalDAV 服务
3. 开启 IMAP/SMTP 服务
4. 生成授权码，填入 `EMAIL_AUTH_CODE`

### 飞书/Lark 通知

配置 `.env`：

```bash
FEISHU_WEBHOOK_URL=https://open.feishu.cn/open-apis/bot/v2/hook/xxx
FEISHU_SECRET=your-secret
```

运行时使用：

```bash
python run.py --webhook
```

**设置步骤：**

1. 在飞书群中添加自定义机器人
2. 开启签名验证
3. 复制 Webhook 地址和签名密钥

### 钉钉通知

配置 `.env`：

```bash
DINGTALK_WEBHOOK_URL=https://oapi.dingtalk.com/robot/send?access_token=xxx
DINGTALK_SECRET=SEC-xxx
```

运行时使用：

```bash
python run.py --webhook
```

### Discord 通知

配置 `.env`：

```bash
DISCORD_WEBHOOK_URL=https://discord.com/api/webhooks/xxx/yyy
```

运行时使用：

```bash
python run.py --webhook
```

**设置步骤：**

1. 在 Discord 服务器中进入频道设置
2. 集成 → Webhook → 新建 Webhook
3. 复制 Webhook URL

### Slack 通知

配置 `.env`：

```bash
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/xxx/yyy/zzz
```

运行时使用：

```bash
python run.py --webhook
```

---

## Docker 部署

### 构建镜像

```bash
docker build -t newsrader .
```

### 运行容器

```bash
docker run -v $(pwd)/data:/app/data \
           -v $(pwd)/config:/app/config \
           -v $(pwd)/.env:/app/.env \
           newsrader
```

### 使用 Docker Compose

```bash
docker-compose up -d
```

### Docker Compose 配置示例

```yaml
version: '3.8'
services:
  newsrader:
    build: .
    volumes:
      - ./data:/app/data
      - ./config:/app/config
      - ./.env:/app/.env
    environment:
      - TZ=Asia/Shanghai
    restart: unless-stopped
```

---

## 自动化部署

### GitHub Actions 每日运行

项目已内置 GitHub Actions 工作流在 `.github/workflows/daily.yml`：

```yaml
name: Daily News Briefing
on:
  schedule:
    - cron: '0 8 * * *' # UTC 时间每天 8 点
  workflow_dispatch:

jobs:
  generate:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v3
      - uses: actions/setup-python@v4
        with:
          python-version: '3.11'
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run NewsRader
        env:
          DEEPSEEK_API_KEY: ${{ secrets.DEEPSEEK_API_KEY }}
          FEISHU_WEBHOOK_URL: ${{ secrets.FEISHU_WEBHOOK_URL }}
          FEISHU_SECRET: ${{ secrets.FEISHU_SECRET }}
        run: python run.py --hours 24 --webhook
      - name: Commit reports
        run: |
          git config user.name "GitHub Actions"
          git config user.email "actions@github.com"
          git add data/output/
          git commit -m "Update news briefing" || exit 0
          git push
```

**配置步骤：**

1. 在仓库 Settings → Secrets and variables → Actions 中添加您的密钥
2. 启用 GitHub Actions
3. 每天自动运行

### 其他自动化方式

**Linux/macOS 使用 cron：**

```bash
# 编辑 crontab
crontab -e

# 添加每天早上 8 点运行
0 8 * * * cd /path/to/NewsRader && /path/to/venv/bin/python run.py --email --webhook
```

**Windows 使用任务计划程序：**

1. 创建基本任务
2. 设置触发器：每天 8:00
3. 操作：启动程序
4. 程序：`python.exe`
5. 参数：`run.py --email --webhook`
6. 起始于：`C:\path\to\NewsRader`

---

## 最佳实践

### 1. 首次使用建议

```bash
# 1. 查看所有兴趣域
python run.py --list-interests

# 2. 选择您感兴趣的领域
python run.py --select-interests ai-ml,systems,security

# 3. 先试运行一下
python run.py --hours 12 --dry-run --verbose

# 4. 正式运行
python run.py --hours 24
```

### 2. AI 评分调整

- 如果输出的新闻太多：提高 `ai_score_threshold` 或减少 `final_item_count`
- 如果输出的新闻太少：降低 `ai_score_threshold` 或增加 `final_item_count`
- 调整 `temperature` 可以改变 AI 的评分风格

### 3. 数据源配置

- 从少量源开始，逐步添加
- 每个源设置合理的 `fetch_limit`，避免太多噪音
- 定期检查和清理不活跃的源

### 4. 通知设置

- 先在测试环境验证通知配置
- 使用 `--dry-run` 测试通知发送
- 对于重要内容，可以同时配置多种通知方式

### 5. 性能优化

- 使用缓存（默认启用）可以加快运行速度
- 对于大量源，可以分批运行
- 调整 `throttle_sec` 避免 API 速率限制

### 6. 备份配置

- 定期备份 `config.json` 和 `config/user_preferences.json`
- `.env` 不提交到版本控制，妥善保存

---

## 常见问题

### Q: 运行时提示 "No API key found"

**A:** 请检查 `.env` 文件是否存在且配置了至少一个 AI 提供商的 API Key。

### Q: AI 评分很慢或卡住

**A:**

- 检查网络连接
- 尝试使用不同的 AI 提供商
- 减少 `max_items_for_ai` 数量
- 查看日志了解具体错误

### Q: 没有找到任何新闻

**A:**

- 检查数据源是否启用
- 扩大时间窗口 `--hours 48`
- 降低 `ai_score_threshold`
- 使用 `--verbose` 查看详细日志

### Q: 通知没有发送成功

**A:**

- 确认 `.env` 中的配置正确
- 检查网络连接
- 使用 `--verbose` 查看发送日志
- 先测试单个通知方式

### Q: 兴趣域怎么不起作用？

**A:**

- 使用 `--select-interests` 保存默认兴趣后，需要重新运行
- 确认 `config/user_preferences.json` 文件已创建
- 使用 `--interests` 参数临时测试

### Q: 如何更新项目？

**A:**

```bash
git pull
pip install -r requirements.txt  # 如果有新依赖
```

### Q: 支持哪些 AI 模型？

**A:** 目前支持：

- DeepSeek
- OpenAI (GPT 系列)
- Google Gemini
- Anthropic Claude
- Alibaba Qwen (通义千问)
- Tencent Hunyuan (腾讯混元)
- NVIDIA API
- BlazeAI

---

## 项目结构

```
NewsRader/
├── config/                          # 配置文件目录
│   ├── presets.json              # 预设兴趣域
│   └── user_preferences.json     # 用户偏好
├── src/
│   ├── ai/                       # AI 相关
│   │   ├── client.py            # AI 客户端
│   │   └── ...
│   ├── fetchers/                 # 数据采集器
│   │   ├── rss.py
│   │   ├── reddit.py
│   │   ├── hackernews.py
│   │   └── github.py
│   ├── output/                   # 输出格式化
│   │   ├── markdown_generator.py
│   │   ├── html_generator.py
│   │   └── rss_generator.py
│   ├── processors/               # 数据处理
│   │   ├── ai_scorer.py
│   │   └── content_enricher.py
│   ├── services/                 # 通知服务
│   │   ├── email_notifier.py
│   │   └── webhook_notifier.py
│   ├── preferences_manager.py   # 兴趣域管理
│   └── enhanced_orchestrator.py # 主编排器
├── data/
│   ├── output/                   # 输出目录
│   ├── cache/                    # 缓存
│   └── logs/                     # 日志
├── images/                       # 图片资源
├── tests/                        # 测试文件
├── .github/                      # GitHub 相关
│   └── workflows/
├── run.py                        # 主入口
├── config.json                   # 配置文件
├── config.example.json           # 配置示例
├── .env                          # 环境变量
├── .env.example                  # 环境变量示例
├── requirements.txt              # 依赖列表
├── Dockerfile                    # Docker 配置
├── docker-compose.yml            # Docker Compose 配置
├── README.md                     # 项目说明
├── SETUP_GUIDE.md                # 安装指南
├── RUNNING_GUIDE.md              # 运行指南
└── LICENSE                       # 许可证
```

---

## 贡献指南

欢迎贡献！请遵循以下步骤：

### 开发环境设置

1. **Fork 仓库并克隆**

```bash
git clone https://github.com/yourusername/NewsRader.git
cd NewsRader
```

2. **创建虚拟环境**

```bash
python -m venv venv
venv\Scripts\activate
```

3. **安装开发依赖**

```bash
pip install -r requirements.txt
pip install pytest black flake8  # 可选，用于代码格式化和测试
```

4. **创建功能分支**

```bash
git checkout -b feature/AmazingFeature
```

### 提交代码

1. **编写代码**
2. **运行测试**

```bash
pytest tests/
```

3. **格式化代码**

```bash
black .
```

4. **提交更改**

```bash
git add .
git commit -m 'Add some AmazingFeature'
```

5. **推送到分支**

```bash
git push origin feature/AmazingFeature
```

6. **开启 Pull Request**

### 贡献类型

- 🐛 Bug 修复
- ✨ 新功能
- 📚 文档改进
- 🎨 代码重构
- 🔧 性能优化
- 🧪 测试补充

### 代码风格

- 遵循 PEP 8
- 使用有意义的变量和函数名
- 添加必要的注释
- 保持函数简洁，单一职责

---

## 许可证

本项目采用 MIT 许可证 - 详见 [LICENSE](LICENSE) 文件

---

## 致谢

感谢所有为 NewsRader 做出贡献的人！

特别感谢：

- Horizon 项目提供的兴趣域预设灵感
- 所有开源 AI 模型提供商
- 社区的反馈和建议

---

Made with ❤️ by the NewsRader Team

[GitHub](https://github.com/codeExploreHub/NewsRader) · [Issues](https://github.com/codeExploreHub/NewsRader/issues) · [License](https://github.com/codeExploreHub/NewsRader/blob/main/LICENSE)
