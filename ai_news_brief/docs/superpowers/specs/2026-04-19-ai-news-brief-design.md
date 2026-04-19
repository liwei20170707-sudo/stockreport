# AI大模型/智能体新闻简报系统设计文档

**日期**：2026-04-19  
**项目名称**：ai_news_brief  
**版本**：v1.0  
**作者**：卫哥 + 小问

---

## 1. 项目概述

### 1.1 项目定位
独立的AI大模型/智能体新闻简报系统，每周3次自动推送最新行业动态。

### 1.2 核心价值
- **个人学习**：保持技术敏感度，跟踪行业动态
- **团队分享**：定期向团队分享有价值的信息
- **自动化**：减少人工收集整理的时间成本

### 1.3 项目独立性
创建独立项目（与stockreport并列），职责清晰，独立演进。

---

## 2. 需求总结

### 2.1 用户需求
| 维度 | 需求 | 决策 |
|------|------|------|
| **用途** | 个人学习 + 团队分享 | 简报需专业且可读 |
| **频率** | 每周3次 | 周一、周三、周六 |
| **推送时间** | 中午推送 | 12:30（固定时间） |
| **内容量** | 标准版 | 8-12条新闻 |
| **内容形式** | 标题+摘要+链接 | 结构化简报 |
| **数据源策略** | 平衡策略 | 官方博客 + 权威媒体 |
| **推送渠道** | 邮件 + 钉钉 | 正文摘要 + 附件完整版 |
| **摘要生成** | 混合方案 | RSS摘要优先，AI辅助可选 |

### 2.2 数据源需求
**官方博客（Web Scraping）**：
- OpenAI Blog
- Anthropic Blog
- Google AI Blog
- Microsoft AI Blog
- 百度AI
- 阿里云AI

**权威媒体（RSS）**：
- 机器之心（实际URL需验证）
- 36氪AI频道（实际URL需验证）
- MIT Technology Review（实际URL需验证）
- VentureBeat AI（实际URL需验证）

**注意**：RSS URL需要在实现阶段验证真实地址，部分媒体可能没有RSS或URL已变更

### 2.3 内容范围
- 新模型上线
- 模型升级
- 模型套餐涨价
- 模型信息安全
- 权威模型性能测评
- Agent/智能体热点新闻
- 大模型最新应用范例

---

## 3. 技术方案

### 3.1 方案选择
**方案2：RSS + Web Scraping混合方案**

**理由**：
1. 覆盖面最广（官方博客 + 权威媒体）
2. 成本最优（完全免费）
3. 技术可行（可复用stockreport经验）
4. 平衡策略匹配（官方scraping + 媒体RSS）

**风险控制**：
- 合理请求频率（避免反爬）
- 降级策略（scraping失败→RSS）
- 定期检查scraping逻辑

### 3.2 技术栈
| 类别 | 技术 | 用途 |
|------|------|------|
| RSS解析 | feedparser | 解析RSS feeds |
| Web Scraping | requests + BeautifulSoup | 抓取官方博客 |
| 数据存储 | SQLite | 历史记录、健康监控 |
| 定时调度 | APScheduler | 每周3次触发 |
| 邮件推送 | SMTP (smtplib) | 邮件发送 |
| 钉钉推送 | Webhook API | 钉钉机器人 |
| 日志 | logging | 运行日志记录 |
| 配置管理 | python-dotenv | 环境变量管理 |
| AI辅助（可选） | 通义千问/豆包 | 摘要生成 |

---

## 4. 模块设计

### 4.1 项目结构
```
ai_news_brief/
├── config/                    # 配置模块
│   ├── settings.py            # 全局配置
│   ├── sources.json           # 数据源配置
│   ├── keywords.json          # 关键词配置
│   ├── scraping_rules.json    # 复杂scraping规则
│   ├── .env                   # 环境变量
│   └── .env.example           # 环境变量模板
│
├── data/                      # 数据存储层
│   ├── history_db.py          # SQLite数据库管理
│   ├── news_history.db        # 已推送新闻记录
│   └── push_records.db        # 推送记录
│
├── fetchers/                  # 数据获取层
│   ├── rss_fetcher.py         # RSS源抓取
│   ├── web_scraper.py         # Web Scraping抓取
│   └── news_aggregator.py     # 数据聚合器
│
├── processors/                # 数据处理层
│   ├── deduplicator.py        # 智能去重
│   ├── news_filter.py         # 相关性过滤
│   ├── news_ranker.py         # 重要性排序
│   ├── summary_generator.py   # 摘要生成
│   ├── brief_generator.py     # 简报生成
│   └── health_monitor.py      # 数据源健康监控
│
├── output/                    # 输出层
│   ├── email_sender.py        # 邮件推送
│   ├── dingtalk_sender.py     # 钉钉推送
│   └── brief_formatter.py     # 简报格式化
│
├── scheduler/                 # 调度层
│   ├── scheduler.py           # APScheduler定时调度
│   └── setup_tasks.py         # Windows定时任务创建
│
├── logs/                      # 日志目录
│   └── ai_news.log            # 运行日志
│
├── output_briefs/             # 简报输出目录
│   └── YYYY-MM-DD_brief.md    # 每日简报文件
│
├── main.py                    # 主入口
├── README.md                  # 项目文档
├── requirements.txt           # 依赖列表
└── LICENSE                    # 许可证
```

### 4.2 模块职责

#### config模块
- **settings.py**：全局配置（请求间隔、日志级别、时效性阈值）
- **sources.json**：数据源配置（RSS + Scraping源列表，含权重）
- **keywords.json**：关键词配置（相关性判断）
- **scraping_rules.json**：复杂scraping规则（XPath、正则）
- **.env**：环境变量（邮件、钉钉、AI API配置）

#### data模块
- **history_db.py**：SQLite数据库管理
  - 已推送新闻表（url, title, publish_date, push_date）
  - 推送记录表（push_date, news_count, success_rate）
  - 数据源健康表（source_name, success_rate, last_check）

#### fetchers模块
- **rss_fetcher.py**：RSS源抓取
  - 使用feedparser解析RSS
  - 提取标题、摘要、链接、发布时间
  - 错误处理和日志记录
  
- **web_scraper.py**：Web Scraping抓取
  - 使用requests + BeautifulSoup
  - 根据scraping_rules.json配置规则
  - 合理请求频率（避免反爬）
  - 错误处理和降级
  
- **news_aggregator.py**：数据聚合器
  - 统一接口（fetch_all_news）
  - 降级策略（scraping失败→RSS）
  - 数据源优先级排序

#### processors模块
- **deduplicator.py**：智能去重
  - URL去重（数据库查询）
  - 标题相似度判断（>80%视为重复）
  - 内容去重（可选）
  
- **news_filter.py**：相关性过滤
  - 关键词匹配（keywords.json）
  - 时效性判断（最近2-3天）
  - 黑名单过滤（可选）
  
- **news_ranker.py**：重要性排序
  - 来源权重（官方1.0，媒体0.7-0.8）
  - 时效权重（越新越重要）
  - 综合评分排序
  - 动态调整（5-15条）
  
- **summary_generator.py**：摘要生成
  - RSS摘要优先
  - 无摘要时从正文提取前200字
  - AI辅助可选（通义千问/豆包）
  
- **brief_generator.py**：简报生成
  - 生成8-12条精选新闻
  - 分类（官方动态、测评报告、Agent应用等）
  - 格式化输出
  
- **health_monitor.py**：数据源健康监控
  - 监控成功率
  - 失败率>30%告警
  - 定期健康检查

#### output模块
- **email_sender.py**：邮件推送（借鉴stockreport mailer）
  - 正文：摘要版（3-5条重点）
  - 附件：完整版（Markdown/HTML）
  - SMTP配置复用
  
- **dingtalk_sender.py**：钉钉推送（借鉴stockreport notifier）
  - 钉钉卡片消息
  - 简报摘要
  - Webhook配置复用
  
- **brief_formatter.py**：简报格式化
  - Markdown格式
  - HTML格式
  - 纯文本格式

#### scheduler模块
- **scheduler.py**：APScheduler定时调度
  - 周一、周三、周六 **12:30固定时间**触发
  - 错误处理和日志
  - 手动运行支持（--run-now）
  
- **setup_tasks.py**：Windows定时任务创建
  - 创建3个定时任务
  - 任务名称：AI_News_Mon、AI_News_Wed、AI_News_Sat

---

## 5. 数据流设计

### 5.1 主数据流
```
┌─────────────┐
│ 数据源配置   │
│ sources.json│
└──────┬──────┘
       │
       ▼
┌─────────────────────────────────┐
│      数据获取层        │
├─────────────────────────────────┤
│ RSS Fetcher  │  Web Scraper     │
│ (feedparser) │ (requests+BS4)   │
└──────┬───────┴──────┬───────────┘
       │              │
       ▼              ▼
┌─────────────────────────────────┐
│   数据聚合器      │
│   - 统一接口                     │
│   - 降级策略                     │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│      数据处理层      │
├─────────────────────────────────┤
│ 1. deduplicator.py              │
│    - URL去重（数据库）          │
│    - 标题相似度（>80%）         │
│                                 │
│ 2. news_filter.py               │
│    - 关键词匹配                 │
│    - 时效性（2-3天）            │
│                                 │
│ 3. news_ranker.py               │
│    - 来源权重 + 时效权重        │
│    - 综合评分排序               │
│    - 动态调整（5-15条）         │
│                                 │
│ 4. summary_generator.py         │
│    - RSS摘要优先                │
│    - 正文提取前200字            │
│    - AI辅助可选                 │
│                                 │
│ 5. brief_generator.py           │
│    - 生成8-12条精选             │
│    - 分类整理                   │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│      输出层             │
├─────────────────────────────────┤
│ 1. brief_formatter.py           │
│    - Markdown格式               │
│    - HTML格式                   │
│    - 纯文本格式                 │
│                                 │
│ 2. email_sender.py              │
│    - 正文摘要（3-5条）          │
│    - 附件完整版                 │
│                                 │
│ 3. dingtalk_sender.py           │
│    - 钉钉卡片消息               │
└──────┬──────────────────────────┘
       │
       ▼
┌─────────────────────────────────┐
│      数据存储层          │
├─────────────────────────────────┤
│ - 记录已推送新闻                │
│ - 记录推送历史                  │
│ - 更新数据源健康度              │
└─────────────────────────────────┘
```

### 5.2 降级策略
```
Level 1: Web Scraping → RSS（如果scraping失败）
Level 2: AI摘要 → 正文提取（如果AI API失败）
Level 3: 完整版 → 摘要版（如果数据源大面积失败）
```

---

## 6. 数据源配置

### 6.1 sources.json结构
```json
{
  "rss_sources": [
    {
      "name": "机器之心",
      "url": "https://www.jiqizhixin.com/rss",
      "category": "media",
      "weight": 0.8,
      "enabled": true
    },
    {
      "name": "36氪AI频道",
      "url": "https://36kr.com/feed",
      "category": "media",
      "weight": 0.7,
      "enabled": true
    },
    {
      "name": "MIT Technology Review",
      "url": "https://www.technologyreview.com/feed/",
      "category": "media",
      "weight": 0.9,
      "enabled": true
    }
  ],
  "scraping_sources": [
    {
      "name": "OpenAI Blog",
      "url": "https://openai.com/blog",
      "category": "official",
      "weight": 1.0,
      "enabled": true,
      "scraping_rules": {
        "article_selector": "article",
        "title_selector": "h1",
        "link_selector": "a[href]",
        "summary_selector": "p:first-of-type"
      }
    },
    {
      "name": "Anthropic Blog",
      "url": "https://www.anthropic.com/news",
      "category": "official",
      "weight": 1.0,
      "enabled": true
    }
  ]
}
```

### 6.2 keywords.json结构
```json
{
  "primary_keywords": [
    "GPT", "Claude", "LLM", "大模型", "AI模型",
    "Agent", "智能体", "AutoGPT", "LangChain",
    "OpenAI", "Anthropic", "Google AI", "百度AI"
  ],
  "secondary_keywords": [
    "模型升级", "新模型", "性能测评", "HELM",
    "模型安全", "信息安全", "价格调整",
    "应用范例", "落地案例", "商业应用"
  ],
  "blacklist_keywords": [
    "招聘", "求职", "广告", "推广"
  ]
}
```

---

## 7. 关键技术决策

### 7.1 智能去重策略
- **URL去重**：数据库查询已推送URL
- **标题相似度**：使用difflib库，相似度>80%视为重复
- **时效性**：只推送最近2-3天的新闻（避免推送旧闻）

### 7.2 摘要生成策略（混合方案）
```
优先级：
1. RSS提供的摘要（质量通常较好）
2. Web Scraping提取正文前200字
3. AI辅助生成摘要（可选，需要API Key）
```

### 7.3 动态调整机制
```
新闻数量 → 简报条数映射：
- <5条：全部推送（最少5条）
- 5-10条：推送8条
- 10-20条：推送10条
- 20-30条：推送12条
- >30条：推送15条（最多15条）
```

### 7.4 数据源健康监控
```
监控指标：
- 成功率（最近10次请求）
- 响应时间
- 内容质量（是否有摘要）

告警阈值：
- 成功率 < 70%：警告
- 成功率 < 30%：严重告警（邮件通知）
```

---

## 8. 简报格式设计

### 8.1 邮件正文（摘要版）
```
📊 AI大模型/智能体新闻简报 - YYYY-MM-DD

【重点新闻】（3-5条）
1. [新闻标题]
   - [摘要（50-100字）]
   - 来源：[数据源名称]
   
2. [新闻标题]
   ...

完整简报请查看附件（Markdown/HTML格式）
共收录[N]条新闻 —— AI新闻简报系统
```

### 8.2 附件完整版（Markdown）
```markdown
# AI大模型/智能体新闻简报
**日期**：YYYY-MM-DD  
**收录**：N条新闻

---

## 📰 官方动态

### 1. [新闻标题]
- **摘要**：[完整摘要]
- **来源**：[数据源名称]
- **链接**：[URL]
- **发布时间**：YYYY-MM-DD

### 2. [新闻标题]
...

---

## 🔬 测评报告

### 3. [新闻标题]
...

---

## 🤖 Agent应用

### 4. [新闻标题]
...

---

## 💡 应用范例

### 5. [新闻标题]
...

---

**数据源**：官方博客 + 权威媒体  
**推送时间**：YYYY-MM-DD HH:MM  
**系统版本**：v1.0
```

### 8.3 钉钉推送格式
```json
{
  "msgtype": "markdown",
  "markdown": {
    "title": "AI新闻简报 - YYYY-MM-DD",
    "text": "## 📊 AI大模型/智能体新闻简报\n\n**重点新闻**（3-5条）\n\n1. [标题]\n   - [摘要]\n   - [链接]\n\n2. ...\n\n---\n共收录N条新闻 | 完整版见邮件附件"
  }
}
```

---

## 9. 配置管理

### 9.1 .env配置
```bash
# 邮件配置（复用stockreport）
EMAIL_SENDER=your_email@126.com
EMAIL_AUTH_CODE=your_auth_code
EMAIL_RECEIVER=liwei0@huawei.com
EMAIL_SMTP_HOST=smtp.126.com
EMAIL_SMTP_PORT=465

# 钉钉配置（复用stockreport）
DINGTALK_WEBHOOK=https://oapi.dingtalk.com/robot/send?access_token=xxx
DINGTALK_SECRET=xxx

# AI API配置（可选）
# 启用条件：如果配置了AI_API_KEY，则启用AI摘要生成
# 未配置时：降级到正文提取前200字
AI_API_KEY=xxx
AI_API_URL=https://dashscope.aliyuncs.com/api/v1

# 数据源配置
REQUEST_INTERVAL=3  # 请求间隔（秒）
TIME_THRESHOLD=3    # 时效性阈值（天）

# 日志配置
LOG_LEVEL=INFO
LOG_FILE=logs/ai_news.log
```

### 9.2 settings.py配置
```python
# 全局配置
REQUEST_INTERVAL = 3  # 请求间隔（秒）
TIME_THRESHOLD = 3    # 时效性阈值（天）

# 简报配置
MIN_NEWS_COUNT = 5    # 最少条数
MAX_NEWS_COUNT = 15   # 最多条数
DEFAULT_NEWS_COUNT = 10  # 默认条数

# 去重配置
TITLE_SIMILARITY_THRESHOLD = 0.8  # 标题相似度阈值

# 健康监控配置
HEALTH_CHECK_INTERVAL = 3600  # 健康检查间隔（秒）
ALERT_THRESHOLD = 0.3  # 告警阈值（失败率）

# 日志配置
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = "logs/ai_news.log"
```

---

## 10. 错误处理和降级策略

### 10.1 数据获取层降级
```
Web Scraping失败 → 降级到RSS源
- 原因：网站改版、反爬机制、网络问题
- 处理：记录失败，更新健康度，降级到RSS
- 日志：ERROR级别记录
```

### 10.2 数据处理层降级
```
AI摘要生成失败 → 降级到正文提取
- 原因：API失败、超时、配额限制
- 处理：使用正文前200字作为摘要
- 日志：WARNING级别记录
```

### 10.3 输出层降级
```
钉钉推送失败 → 仅邮件推送
- 原因：webhook失效、网络问题
- 处理：记录失败，继续邮件推送
- 日志：WARNING级别记录

邮件推送失败 → 记录失败，下次重试
- 原因：SMTP失败、认证错误
- 处理：记录失败，不中断流程
- 日志：ERROR级别记录
```

---

## 11. 测试计划

### 11.1 单元测试
- RSS Fetcher测试（feedparser解析）
- Web Scraper测试（requests + BeautifulSoup）
- 去重逻辑测试（URL + 标题相似度）
- 排序逻辑测试（权重计算）
- 摘要生成测试（RSS摘要 + 正文提取）

### 11.2 集成测试
- 数据获取 → 处理 → 输出完整流程
- 降级策略测试（模拟失败场景）
- 数据库操作测试（历史记录）

### 11.3 手动测试
- `python main.py --run-now` 手动运行测试
- `python main.py --test` 测试模式（不推送）
- 验证邮件格式和钉钉卡片格式

---

## 12. 风险和应对策略

### 12.1 技术风险
| 风险 | 影响 | 应对策略 |
|------|------|---------|
| Web Scraping失败 | 数据源缺失 | 降级到RSS，定期检查scraping逻辑 |
| 反爬机制触发 | 无法获取数据 | 合理请求频率，使用代理（可选） |
| 网站改版 | Scraping规则失效 | 定期检查，及时调整规则 |
| API配额限制 | AI摘要失败 | 降级到正文提取，配额管理 |

### 12.2 数据风险
| 风险 | 影响 | 应对策略 |
|------|------|---------|
| 数据源质量差 | 简报质量差 | 数据源权重，健康监控 |
| 新闻数量少 | 简报内容不足 | 动态调整（最少5条） |
| 重复新闻多 | 用户体验差 | 智能去重（URL + 标题相似度） |

### 12.3 运维风险
| 风险 | 影响 | 应对策略 |
|------|------|---------|
| 定时任务失败 | 简报未推送 | 错误日志，手动运行支持 |
| 数据库损坏 | 历史记录丢失 | 定期备份，SQLite恢复机制 |
| 配置错误 | 系统异常 | 配置验证，.env.example模板 |

---

## 13. 未来扩展

### 13.1 短期扩展（v1.1）
- 支持更多数据源（Reddit、Twitter等）
- AI摘要质量优化（使用更好的模型）
- Web界面（查看历史简报）

### 13.2 中期扩展（v2.0）
- 用户订阅系统（多用户推送）
- 自定义关键词（用户个性化）
- 数据源评分系统（用户反馈）

### 13.3 长期扩展（v3.0）
- 多语言支持（英文简报）
- 新闻分类更细化（技术、商业、政策等）
- 新闻趋势分析（周报、月报）

---

## 14. 实施计划

### 14.1 开发阶段
1. **Phase 1**：基础框架搭建（config、data、fetchers）
2. **Phase 2**：数据处理层实现（processors）
3. **Phase 3**：输出层实现（output）
4. **Phase 4**：调度层实现（scheduler）
5. **Phase 5**：测试和验证

### 14.2 部署阶段
1. 创建Windows定时任务（setup_tasks.py）
2. 验证定时任务执行
3. 监控首次推送效果
4. 根据反馈调整优化

---

## 15. 总结

### 15.1 核心优势
- **覆盖面广**：官方博客 + 权威媒体
- **成本低**：完全免费（无API费用）
- **自动化**：每周3次定时推送
- **智能化**：去重、排序、摘要生成
- **可靠性**：降级策略、健康监控

### 15.2 关键创新
- **智能去重**：URL + 标题相似度双重去重
- **动态调整**：根据新闻数量调整简报条数
- **混合摘要**：RSS摘要 + 正文提取 + AI辅助
- **健康监控**：数据源成功率监控和告警

### 15.3 技术亮点
- **借鉴成熟经验**：复用stockreport邮件推送和钉钉推送
- **降级策略完善**：三层降级确保系统稳定
- **数据持久化**：SQLite历史记录避免重复推送

---

**文档状态**：已完成  
**下一步**：用户审查 → 编写实现计划（writing-plans skill）