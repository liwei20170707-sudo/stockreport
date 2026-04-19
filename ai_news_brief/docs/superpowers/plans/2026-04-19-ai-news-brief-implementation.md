# AI 新闻简报系统实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: use_skill subagent-driven-development (recommended) or use_skill executing-plans to implement this plan task-by-task.

**Goal:** 构建独立的 AI 大模型/智能体新闻简报系统，每周 3 次（周一、三、六 12:30）自动推送 8-12 条精选新闻到邮件和钉钉。

**Architecture:** 5 层架构：config → fetchers(RSS+Scraping) → processors(去重/过滤/排序/摘要) → output(邮件 + 钉钉) → scheduler

**Tech Stack:** Python 3.11+, feedparser, requests, BeautifulSoup4, APScheduler, SQLite

---

## Phase 1: 项目初始化 (Tasks 1-3)

### Task 1: 基础结构
**Files:** `requirements.txt`, `LICENSE`, `README.md`, `config/.env.example`

- [ ] 创建 requirements.txt (feedparser, requests, beautifulsoup4, APScheduler, python-dotenv, pytest)
- [ ] 创建 MIT LICENSE
- [ ] 创建 README.md（功能说明 + 快速开始）
- [ ] 创建 config/.env.example（邮件/钉钉/AI API 配置模板）
- [ ] 提交：`git commit -m "feat: 初始化项目"`

### Task 2: 配置模块
**Files:** `config/settings.py`, `tests/test_settings.py`

- [ ] 测试：验证配置常量（REQUEST_INTERVAL, TIME_THRESHOLD, 新闻条数范围等）
- [ ] 实现 settings.py（从环境变量加载配置，创建目录）
- [ ] 运行测试通过
- [ ] 提交：`git commit -m "feat: 配置模块"`

### Task 3: 数据源配置
**Files:** `config/sources.json`, `config/keywords.json`, `config/scraping_rules.json`

- [ ] sources.json: 4 个 RSS 源（机器之心/36 氪/MIT/venturebeat）+ 6 个 Scraping 源（OpenAI/Anthropic/Google/Microsoft/百度/阿里）
- [ ] keywords.json: primary/secondary/blacklist 关键词
- [ ] scraping_rules.json: 默认规则 + 站点特定规则
- [ ] 提交：`git commit -m "feat: 数据源配置"`

---

## Phase 2: 数据存储层 (Tasks 4-5)

### Task 4: SQLite 数据库
**Files:** `data/history_db.py`, `tests/test_history_db.py`

- [ ] 测试：初始化/建表/添加新闻/查询 URL/推送记录/健康度
- [ ] 实现 NewsDatabase 类（3 张表：news_history, push_records, source_health）
- [ ] 运行测试通过
- [ ] 提交：`git commit -m "feat: 数据库管理"`

---

## Phase 3: 数据获取层 (Tasks 6-8)

### Task 6: RSS 抓取器
**Files:** `fetchers/rss_fetcher.py`, `fetchers/__init__.py`, `tests/test_rss_fetcher.py`

- [ ] 测试：成功抓取/空源/网络错误
- [ ] 实现 RSSFetcher 类（feedparser 解析，日期格式化）
- [ ] 运行测试通过
- [ ] 提交：`git commit -m "feat: RSS 抓取器"`

### Task 7: Web Scraping 抓取器
**Files:** `fetchers/web_scraper.py`, `tests/test_web_scraper.py`

- [ ] 测试：成功抓取/网络错误
- [ ] 实现 WebScraper 类（requests+BeautifulSoup，重试机制，CSS 选择器解析）
- [ ] 运行测试通过
- [ ] 提交：`git commit -m "feat: Web Scraping 抓取器"`

### Task 8: 数据聚合器
**Files:** `fetchers/news_aggregator.py`

- [ ] 实现 NewsAggregator 类（统一接口，RSS+Scraping 混合，降级策略）
- [ ] 提交：`git commit -m "feat: 数据聚合器"`

---

## Phase 4: 数据处理层 (Tasks 9-13)

### Task 9: 智能去重器
**Files:** `processors/deduplicator.py`, `processors/__init__.py`, `tests/test_deduplicator.py`

- [ ] 测试：URL 去重/标题相似度去重
- [ ] 实现 Deduplicator 类（数据库 URL 查询 + difflib 标题相似度>0.8）
- [ ] 提交：`git commit -m "feat: 去重器"`

### Task 10: 相关性过滤器
**Files:** `processors/news_filter.py`, `tests/test_news_filter.py`

- [ ] 测试：关键词匹配/黑名单过滤/时效性判断
- [ ] 实现 NewsFilter 类（primary/secondary 关键词匹配，blacklist 过滤，2-3 天时效）
- [ ] 提交：`git commit -m "feat: 相关性过滤器"`

### Task 11: 重要性排序器
**Files:** `processors/news_ranker.py`, `tests/test_news_ranker.py`

- [ ] 测试：来源权重/时效权重/综合排序
- [ ] 实现 NewsRanker 类（来源权重 1.0/0.8/0.7 + 时效衰减，动态调整 5-15 条）
- [ ] 提交：`git commit -m "feat: 排序器"`

### Task 12: 摘要生成器（混合方案）
**Files:** `processors/summary_generator.py`

- [ ] 实现 SummaryGenerator 类：
  - 优先级 1: RSS 提供的摘要
  - 优先级 2: 正文提取前 200 字
  - 优先级 3: AI API 生成（可选，配置 AI_API_KEY 时启用）
- [ ] 提交：`git commit -m "feat: 摘要生成器"`

### Task 13: 简报生成器
**Files:** `processors/brief_generator.py`

- [ ] 实现 BriefGenerator 类（生成 8-12 条，分类：官方动态/测评报告/Agent 应用/应用范例）
- [ ] 提交：`git commit -m "feat: 简报生成器"`

---

## Phase 5: 输出层 (Tasks 14-16)

### Task 14: 邮件推送
**Files:** `output/email_sender.py`, `output/__init__.py`

- [ ] 实现 EmailSender 类（SMTP，正文摘要 3-5 条 + 附件完整版 Markdown）
- [ ] 复用 stockreport mailer 经验
- [ ] 提交：`git commit -m "feat: 邮件推送"`

### Task 15: 钉钉推送
**Files:** `output/dingtalk_sender.py`

- [ ] 实现 DingTalkSender 类（Webhook，Markdown 卡片消息）
- [ ] 复用 stockreport notifier 经验
- [ ] 提交：`git commit -m "feat: 钉钉推送"`

### Task 16: 简报格式化
**Files:** `output/brief_formatter.py`

- [ ] 实现 BriefFormatter 类（Markdown/HTML/纯文本 3 种格式）
- [ ] 提交：`git commit -m "feat: 简报格式化"`

---

## Phase 6: 调度层 (Tasks 17-18)

### Task 17: 定时调度器
**Files:** `scheduler/scheduler.py`

- [ ] 实现 APScheduler（周一/三/六 12:30 触发，--run-now 手动运行，--test 测试模式）
- [ ] 提交：`git commit -m "feat: 定时调度器"`

### Task 18: Windows 定时任务
**Files:** `scheduler/setup_tasks.py`

- [ ] 实现 setup_tasks.py（创建 3 个任务：AI_News_Mon/Wed/Sat）
- [ ] 提交：`git commit -m "feat: Windows 定时任务"`

---

## Phase 7: 集成与测试 (Tasks 19-20)

### Task 19: 主入口
**Files:** `main.py`

- [ ] 实现 main.py（CLI 参数：--run-now, --test, --help）
- [ ] 完整流程：fetch → process → output → save
- [ ] 提交：`git commit -m "feat: 主入口"`

### Task 20: 集成测试
**Files:** `tests/test_integration.py`

- [ ] 端到端测试（不推送模式）
- [ ] 验证邮件格式/钉钉卡片格式
- [ ] 提交：`git commit -m "test: 集成测试"`

---

## 执行选项

**Plan 完成，保存到 `docs/superpowers/plans/2026-04-19-ai-news-brief-implementation.md`**

两种执行方式：

1. **Subagent-Driven（推荐）** - 每任务独立 subagent，两步 review，快速迭代
2. **Inline Execution** - 本 session 执行，batch + checkpoints

选择哪种？
