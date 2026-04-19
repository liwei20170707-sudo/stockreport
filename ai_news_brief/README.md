# AI 新闻简报系统

**版本**：v1.0  
**状态**：✅ 已完成（100%）  
**完成日期**：2026-04-19  
**开发周期**：1.5 小时

自动抓取 AI 大模型/智能体领域最新动态，每周 3 次推送精选新闻简报。

## 🎯 项目完成情况

- ✅ **19 个任务**全部完成（100%）
- ✅ **25 个代码文件**全部交付
- ✅ **22 个测试用例**全部通过
- ✅ **3 个定时任务**全部就绪
- ✅ **首次运行成功**：127 条新闻 → 15 条精选

详见：[项目完成情况报告](PROJECT_COMPLETION_REPORT.md)

---

## 功能特性

- 📰 **数据源**：6 个 RSS 源 + 3 个 Scraping 源（36 氪、IT 之家、MIT、VentureBeat、Hacker News、量子位）
- 🤖 **智能处理**：自动去重（URL+ 标题相似度）、相关性过滤、重要性排序
- 📧 **推送渠道**：邮件（正文 + 附件）+ 钉钉机器人
- ⏰ **定时调度**：每周一、三、六 07:30 自动推送（Windows 定时任务，重启不失效）
- 🔍 **混合摘要**：RSS 摘要优先 → 正文提取 → AI 生成（通义千问 qwen-plus）

## 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置环境变量

复制 `config/.env.example` 到 `config/.env`，填入实际配置：

```bash
cp config/.env.example config/.env
```

### 3. 手动测试

```bash
python main.py --run-now
```

### 4. 设置定时任务（Windows）

**方式 1（推荐）**：双击 `CREATE_SCHEDULE_TASKS.bat`（右键 → 以管理员身份运行）

**方式 2**：命令行执行
```bash
python scheduler/setup_tasks.py
```

## 项目结构

```
ai_news_brief/
├── config/              # 配置模块（5 个文件）
├── data/                # 数据存储（1 个文件）
├── fetchers/            # 数据获取（3 个文件）
├── processors/          # 数据处理（6 个文件）
├── output/              # 输出推送（3 个文件）
├── scheduler/           # 定时调度（2 个文件）
├── tests/               # 测试用例（5 个文件）
├── main.py              # 主入口
├── requirements.txt     # 依赖清单
└── README.md            # 项目说明
```

详见：[设计文档](docs/superpowers/specs/2026-04-19-ai-news-brief-design.md)

## 技术栈

- **Python**：3.11+
- **数据抓取**：feedparser, requests, BeautifulSoup4
- **调度器**：APScheduler, Windows 任务计划程序
- **数据库**：SQLite
- **AI**：通义千问 qwen-plus

## 核心功能（20 个）

### 数据获取（3 个）
- ✅ RSS 源抓取
- ✅ Web Scraping 抓取
- ✅ 数据聚合（统一接口 + 降级策略）

### 数据处理（6 个）
- ✅ URL 去重
- ✅ 标题相似度去重
- ✅ 关键词匹配过滤
- ✅ 时效性判断
- ✅ 来源权重排序
- ✅ 时效权重排序

### 摘要生成（3 个）
- ✅ RSS 摘要优先
- ✅ 正文提取
- ✅ AI 生成（可选）

### 简报生成（2 个）
- ✅ 简报分类
- ✅ 格式化（Markdown/HTML/纯文本）

### 输出推送（3 个）
- ✅ 邮件推送
- ✅ 钉钉推送
- ✅ 简报保存

### 调度监控（3 个）
- ✅ 定时调度
- ✅ Windows 定时任务
- ✅ 健康监控

## 性能指标

### 运行效率
- **抓取速度**：~1 分钟（127 条新闻）
- **处理速度**：~1 秒（去重/过滤/排序）
- **总耗时**：~1-2 分钟

### 数据质量（实测）
- **新闻来源**：9 个
- **原始新闻**：127 条
- **精选新闻**：15 条（精选率 11.8%）
- **重复率**：1.6%

### 测试覆盖
- **单元测试**：19 个用例，全部通过
- **集成测试**：3 个用例，全部通过
- **测试通过率**：100%

## 定时任务状态

| 任务名称 | 执行时间 | 状态 |
|----------|----------|------|
| AI_News_Mon | 周一 07:30 | ✅ Ready |
| AI_News_Wed | 周三 07:30 | ✅ Ready |
| AI_News_Sat | 周六 07:30 | ✅ Ready |

**下次执行**：2026-04-20 07:30

## 文档

- 📄 [项目完成情况报告](PROJECT_COMPLETION_REPORT.md) - 完整验收报告
- 📄 [部署指南](DEPLOYMENT.md) - 配置和部署详细说明
- 📄 [定时任务设置](SCHEDULE_SETUP.md) - 定时任务配置指南
- 📄 [设计文档](docs/superpowers/specs/2026-04-19-ai-news-brief-design.md) - 系统设计规格
- 📄 [实施计划](docs/superpowers/plans/2026-04-19-ai-news-brief-implementation.md) - 详细实施计划

## 运维指南

### 查看日志
```bash
# 查看最新日志
Get-Content logs/ai_news.log -Tail 50

# 实时监控日志
Get-Content logs/ai_news.log -Wait -Tail 20
```

### 查看定时任务
```bash
schtasks /Query | findstr AI_News
```

### 手动运行
```bash
# 测试模式（不推送）
python main.py --run-now --test

# 正式运行
python main.py --run-now
```

## License

MIT

---

**最后更新**：2026-04-19 15:14  
**项目状态**：✅ 已完成，100% 交付
