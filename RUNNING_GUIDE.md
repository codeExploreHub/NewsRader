# NewsRader 运行指南

## 📌 重要说明

**NewsRader 运行入口：`run.py`**

---

## 🚀 基本用法

### 最简单的方式

```bash
python run.py
```

这会使用 `config.json` 中的默认配置运行。

---

## 📋 常用命令

### 时间窗口控制

```bash
# 获取过去24小时的新闻（默认）
python run.py

# 获取过去48小时的新闻
python run.py --hours 48

# 获取过去7天的新闻
python run.py --hours 168
```

### 输出数量控制

```bash
# 限制输出10条（默认）
python run.py --limit 10

# 只输出最重要的5条
python run.py --limit 5

# 输出更多条目
python run.py --limit 20
```

### 兴趣域管理

```bash
# 查看所有可用的兴趣域
python run.py --list-interests

# 设置默认兴趣域（保存到 user_preferences.json）
python run.py --select-interests ai-ml,systems,security

# 使用指定的兴趣域运行（临时，不保存）
python run.py --interests ai-ml,webdev --hours 24
```

### 通知发送

```bash
# 发送邮件通知
python run.py --hours 24 --email

# 发送 webhook 通知（飞书、钉钉、Discord 等）
python run.py --hours 24 --webhook

# 同时发送邮件和 webhook
python run.py --hours 24 --email --webhook
```

### 调试和测试

```bash
# 测试模式（不保存输出）
python run.py --dry-run

# 强制刷新缓存（不使用缓存数据）
python run.py --no-cache

# 详细日志输出
python run.py --verbose

# 简写形式
python run.py -v
```

---

## 🎯 组合使用示例

### 示例 1：日常快速浏览

```bash
python run.py --hours 24 --limit 10
```

获取过去24小时最重要的10条新闻。

---

### 示例 2：按兴趣定制

```bash
python run.py --interests ai-ml,systems --hours 24
```

只获取 AI 和系统相关的新闻。

---

### 示例 3：发送通知

```bash
python run.py --hours 24 --email --webhook
```

获取新闻并发送邮件和 webhook 通知。

---

### 示例 4：设置默认兴趣

```bash
# 第一次设置
python run.py --select-interests ai-ml,systems,security

# 之后每次运行自动使用这些兴趣
python run.py --hours 24
```

---

### 示例 5：测试配置

```bash
python run.py --dry-run --verbose
```

测试配置是否正确，不保存任何输出。

---

## 🔧 高级选项

### 指定配置目录

```bash
# 从当前目录加载 config.json（默认）
python run.py

# 从其他目录加载配置
python run.py --config-dir /path/to/config
```

### 缓存控制

```bash
# 使用缓存（默认行为，更快）
python run.py

# 强制重新抓取所有数据（更慢但最新）
python run.py --no-cache

# --fresh 是 --no-cache 的别名
python run.py --fresh
```

---

## 📊 输出说明

运行完成后，生成的文件在 `data/output/` 目录：

```
data/output/
├── briefing-2026-05-22.md      # Markdown 格式
├── briefing-2026-05-22.html    # HTML 格式（如果启用）
└── feed.xml                    # RSS feed（如果启用）
```

---

## ❓ 常见问题

### Q1: 我应该用哪个运行文件？

**A:** 只用 `run.py`。

### Q2: 如何知道配置是否生效？

**A:** 运行时会显示配置信息：

```
======================================================================
🚀 NewsRader - AI-Powered News Aggregation
======================================================================
⏰ Time window: 24 hours
📊 Item limit: 10
======================================================================
```

### Q3: 命令行参数会覆盖配置文件吗？

**A:** 是的！优先级从高到低：

1. 命令行参数（最高）
2. 环境变量
3. config.json 文件
4. 默认值（最低）

### Q4: 兴趣域是如何工作的？

**A:**

- 使用 `--select-interests` 保存默认兴趣到 `config/user_preferences.json`
- 再次运行不带 `--interests` 参数时自动加载保存的兴趣
- 使用 `--interests` 参数时临时使用指定的兴趣域（不覆盖保存的设置）
- 选择兴趣域后会自动配置相关的数据源

### Q5: 如何查看完整的帮助信息？

**A:**

```bash
python run.py --help
```

### Q6: 运行出错怎么办？

**A:**

1. 检查配置：`python validate_config.py`
2. 查看详细错误：`python run.py --verbose`
3. 查看日志文件：`data/newsrader.log`

---

## 💡 最佳实践

### 1. 首次运行

```bash
# 查看可用的兴趣域
python run.py --list-interests

# 设置你的兴趣
python run.py --select-interests ai-ml,systems,security

# 测试运行
python run.py --dry-run --verbose

# 正式运行
python run.py
```

### 2. 日常使用

```bash
# 简单快捷
python run.py

# 或者自定义
python run.py --hours 24 --limit 15 --email
```

### 3. 定期监控

设置定时任务（cron 或 GitHub Actions）：

```bash
# 每天早上8点运行
0 8 * * * cd /path/to/NewsRader && python run.py --email --webhook
```

### 4. 调试问题

```bash
# 启用详细日志
python run.py --verbose

# 强制刷新
python run.py --no-cache --verbose
```

---

## 📚 相关文档

- **[CONFIG_USAGE_GUIDE.md](CONFIG_USAGE_GUIDE.md)** - 配置系统详细说明
- **[docs/configuration.md](docs/configuration.md)** - 完整配置参考
- **[SETUP_GUIDE.md](SETUP_GUIDE.md)** - 新手入门指南
- **[validate_config.py](validate_config.py)** - 配置验证工具

---

## ✅ 总结

所有功能都已整合到一个文件中，简单易用：

```bash
# 基础用法
python run.py

# 设置兴趣
python run.py --select-interests ai-ml,systems

# 发送通知
python run.py --email --webhook

# 查看帮助
python run.py --help
```

就这么简单！🎉
