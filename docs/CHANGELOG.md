# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.0.1] - 2026-04-06

### Changed
- .gitignore 新增 .codebuddy/ 目录忽略规则（防止 AI 工具工作目录被提交）

## [5.0.0] - 2026-04-06

### Added
- 每日财报分析系统：每日2只股票自动分析，按财报发布顺序，邮件推送报告
- Windows定时任务创建工具 setup_scheduled_tasks.py
- 每日分析调度器 scheduler_daily_analysis.py（进度持久化）
- 股息率分析脚本 fetch_dividend_yield.py（高股息组合近5年数据）
- 云函数入口 index.py（支持阿里云函数计算、Coding云函数）
- 阿里云部署指南文档（ALIYUN_FC_QUICK_START.md 等）
- 股池合并工具 merge_watchlist.py
- 分析进度文件 config/analysis_progress.json

### Changed
- README.md 新增股息率、每日分析、云端部署说明
- 项目结构新增多个部署和定时任务相关文件

## [4.0.0] - 2026-03-31

### Added
- 估值分析系统：PE/PB 历史分位计算，估值加成评分（0-10分）
- 行业横向对比：自动识别行业，PE/PB 分位排名，Top5 低估值同行推荐
- 多股票对比报告：ECharts 雷达图 + 指标对比表
- 智能缓存系统：SQLite 缓存数据库，支持 --no-cache / --cache-only
- 手动行业映射表（218只股票），解决 API 不稳定问题
- 总股本缓存（72小时有效期）
- 历史价格缓存（7天有效期，pickle 格式）

### Changed
- 综合评分算法新增估值加成维度
- HTML 报告新增估值卡片和行业对比卡片
- 东方财富 API 限流自动降级策略

## [3.0.0] - 2026-03-29

### Added
- 关注股池管理（添加/移除/查看/标签分类）
- 钉钉机器人推送通知
- 企业微信机器人推送通知
- 邮件发送（126邮箱 SMTP）
- --notify all 多渠道同时通知
- 批量验证工具 batch_verify.py
- 批量添加股池工具 batch_add_watchlist.py

## [2.0.0] - 2026-03-28

### Added
- PDF 年报解析（巨潮资讯下载 + MD&A 提取）
- 趋势图表生成（营收/净利润/ROE 三张图）
- HTML 精美报告（六维度卡片式布局）
- 定时调度系统 scheduler.py（每周一 08:00）
- 财报季智能调度（1/4/7/10 月每天运行）
- 邮件发送升级（HTML 格式、批量发送）

### Changed
- AI Prompt 增强（杜邦分析 + MD&A 框架）
- 报告生成器重构 reporter.py

## [1.0.0] - 2026-03-24

### Added
- 基础财报分析（利润表/资产负债表/现金流量表）
- 六维度财务分析引擎（成长性/盈利质量/盈利能力/偿债能力/运营效率/风险信号）
- AI 深度解读（阿里云百炼 / 火山引擎豆包 / WorkBuddy 本地）
- Markdown 报告生成
- 模板降级方案（无 AI Key 时）
- 规则引擎投资建议 advisor.py

---

[4.0.0]: https://github.com/your-username/stockreport/releases/tag/v4.0.0
[3.0.0]: https://github.com/your-username/stockreport/releases/tag/v3.0.0
[2.0.0]: https://github.com/your-username/stockreport/releases/tag/v2.0.0
[1.0.0]: https://github.com/your-username/stockreport/releases/tag/v1.0.0
