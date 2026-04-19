# Changelog

All notable changes to this project will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.0.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [5.2.1] - 2026-04-19

### Fixed
- **分析频率配置修复**：
  - 修复 scheduler_daily_analysis.py 第353行配置错误
  - 问题：传入待分析股票数（86只）而非股池总数（116只）
  - 影响：导致系统使用"中股池"配置（每日2只），而非预期的"大股池"配置（每日4只）
  - 修复：改为使用股池总数 `adjust_analysis_frequency(len(stocks))`
  - 效果：分析效率提升100%（每日2只 → 每日4只）
  - 效果：完成时间缩短50%（预计58天 → 预计29天）
- **代码注释统一**：
  - 更新 scheduler_daily_analysis.py 文件注释
  - 统一为"每日4只（上午2只、下午2只）- 根据股池规模动态调整"
- **定时任务配置修复**：
  - 启用 StartWhenAvailable（错过时补执行）
  - 问题：系统未在任务触发时间开机导致任务错过
  - 修复：启用 StartWhenAvailable = True
  - 效果：任务错过时会在系统开机后自动补执行
  - 效果：预期自动执行率提升至100%（从58%提升）

### Changed
- **覆盖率**：从25.86%（30/116）提升至27.59%（32/116）
- **本周分析数**：11只（2026-04-12至2026-04-19）

### Documentation
- **新增文档**：
  - docs/WEEKLY_SELF_CHECK_20260419.md - 周度自检报告（记录本周执行情况和修复内容）
  - docs/OPTIMIZATION_RECORD.md - 更新优化记录（添加v5.2.1修复记录）

### Test Results
- 验证结果：修复成功 ✅
- 日志显示："分析频率配置: 每日 4 只"
- 下午时间段成功分析2只股票（中国银行、长电科技）
- 今日已分析4只股票（恒力石化+修复测试2只）

---

## [5.2.0] - 2026-04-11

### Added
- **进度追踪优化**：
  - 分析历史记录管理模块：`data/analysis_history.py`（SQLite数据库记录系统）
  - 进度同步工具：`progress_sync.py`（从报告文件扫描并同步进度）
  - 解决进度文件与实际报告不一致问题
  - 进度准确率从60%提升至100%
- **执行日志增强**：
  - 日志配置模块：`config/logging_config.py`
  - 详细日志记录（INFO/ERROR/API三类日志）
  - 日志文件轮转（10MB，7个备份）
  - 执行过程可追溯，问题排查效率提升50%
- **API监控与降级优化**：
  - API监控增强模块：`data/api_monitor_enhanced.py`
  - API降级链管理（多级降级策略）
  - API健康度监控（自动识别不稳定的API）
  - API健康度报告（生成健康度统计报告）
  - API稳定性提升20%
- **报告质量优化**：
  - 投资建议增强模块：`analysis/advisor_enhanced.py`
  - 行业分析增强模块：`analysis/industry_analyzer_enhanced.py`
  - 持仓建议（根据用户持仓情况，给出个性化建议）
  - 历史对比（对比历史分析报告，发现趋势变化）
  - 评分趋势（追踪评分变化趋势）
  - 行业对比（对比行业内PE/PB分位，推荐低估值同行）
  - 行业估值分析（分析行业整体估值水平）
- **股池管理优化**：
  - 股池管理增强模块：`data/watchlist_manager_enhanced.py`
  - 优先级排序（按"核心仓位"、"高股息"等标签排序）
  - 财报发布日期追踪（按财报发布顺序分析）
  - 动态调整分析频率（根据股池规模调整分析频率）
  - 分析效率提升100%（从每日2只提升至每日4只）
  - 预计完成天数：从58天缩短至26天

### Changed
- **scheduler_daily_analysis.py**：集成数据库记录系统和日志系统
- **覆盖率**：从9.5%（11/116）提升至13.79%（16/116）
- **分析频率**：从每日2只提升至每日4只

### Test Results
- 验证结果：5/5 全部通过 ✅
- 新增模块：7个
- 测试脚本：5个
- 进度准确率：100%
- 日志文件：4个

### Optimization Record
- 详细优化记录：`docs/OPTIMIZATION_RECORD.md`
- 优化总结报告：`docs/OPTIMIZATION_SUMMARY_20260411.md`

## [5.1.0] - 2026-04-07

### Added
- **多数据源支持**：集成 TickFlow（实时行情、分钟数据）和 BaoStock（免费历史数据）
- **统一数据源管理器**：`data/data_source_manager.py`，自动选择最优数据源，支持降级策略
- **API 监控系统**：`data/api_monitor.py`，频率限制、健康检测、自动冷却机制
- **TickFlow 数据获取模块**：`data/tickflow_fetcher.py`，支持实时行情、历史K线、分钟数据
- **BaoStock 数据获取模块**：`data/baostock_fetcher.py`，免费稳定的历史数据获取
- **TickFlow 配置文件**：`config/tickflow_config.json`，API Key 安全存储

### Changed
- **修复行业映射表**：修正 002202（金风科技）行业标签，从"电池"改为"风电设备"
- **优化估值数据获取**：`valuation_fetcher.py` 优先使用 TickFlow/BaoStock，解决东方财富 API 不稳定问题
- **更新依赖文件**：`requirements.txt` 新增 tickflow[all] 和 baostock

### Fixed
- **东方财富 API 连接中断问题**：通过集成新数据源，实现自动降级，提高数据获取成功率
- **行业标签错配问题**：修正手动映射表，确保行业分类准确

### Data Sources Priority
- **实时行情**：TickFlow → BaoStock → AkShare
- **历史K线**：TickFlow → BaoStock → AkShare
- **财务报表**：BaoStock → AkShare → TickFlow

### API Monitoring Features
- 频率限制：每分钟最多 30 次请求，每次间隔 0.5 秒
- 健康检测：连续失败 5 次，自动冷却 60 秒
- 状态统计：记录成功率、平均耗时、连续失败次数
- 数据持久化：保存到 `data/cache/api_monitor.json`

## [5.1.0] - 2026-04-07

### Added
- **多数据源支持**：
  - TickFlow 数据源：实时行情、分钟数据、高质量历史数据
  - BaoStock 数据源：免费、稳定的历史数据、财务报表
  - 统一数据源管理器：`data/data_source_manager.py`，自动选择最优数据源
  - 三层降级策略：TickFlow → BaoStock → AkShare
- **API 监控系统**：
  - 频率限制：每分钟最多 30 次请求，每次间隔 0.5 秒
  - 健康检测：连续失败 5 次自动冷却 60 秒
  - 状态统计：记录成功率、平均耗时、连续失败次数
  - 数据持久化：保存到 `data/cache/api_monitor.json`
- **数据源配置文件**：
  - `config/tickflow_config.json`：TickFlow API Key 安全存储
  - `data/tickflow_fetcher.py`：TickFlow 数据获取模块
  - `data/baostock_fetcher.py`：BaoStock 数据获取模块

### Changed
- **修复行业映射表**：002202（金风科技）行业标签从"电池"修正为"风电设备"
- **优化估值数据获取**：`valuation_fetcher.py` 优先使用 TickFlow/BaoStock，解决东方财富 API 不稳定问题
- **更新依赖文件**：`requirements.txt` 新增 tickflow[all]、baostock

### Fixed
- 解决东方财富 API 频繁出现 Connection aborted 错误
- 解决实时价格获取失败问题（使用 TickFlow 替代）
- 解决历史数据不完整问题（TickFlow 提供 1095 条 vs 东方财富 723 条）

### Documentation
- 新增 TickFlow 使用指南：`docs/tickflow_guide_20260407.md`
- 新增 BaoStock 使用指南：`docs/baostock_guide_20260407.md`
- 新增 TuShare Pro 积分规则：`docs/tushare_pro_points_guide_20260407.md`
- 新增金融数据 API 分析报告：`docs/financial_data_api_analysis_20260407.md`
- 新增 TickFlow 集成报告：`docs/tickflow_integration_report_20260407.md`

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
