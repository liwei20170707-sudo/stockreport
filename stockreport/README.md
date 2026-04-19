# A股智能财报分析师

<p align="center">
  <strong>输入股票代码，自动生成专业级财报分析报告</strong>
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.9+-blue.svg" alt="Python">
  <img src="https://img.shields.io/badge/License-MIT-green.svg" alt="License">
  <img src="https://img.shields.io/badge/Stage-v5.2-orange.svg" alt="Stage">
  <img src="https://img.shields.io/badge/Data-Multi_Source-cyan.svg" alt="Data Sources">
  <img src="https://img.shields.io/badge/Web_Interface-Available-purple.svg" alt="Web Interface">
</p>

---

## 功能亮点

- **六维度财务分析** — 成长性、盈利质量、盈利能力、偿债能力、运营效率、风险信号
- **AI 深度解读** — 支持阿里云百炼 / 火山引擎豆包，无 AI Key 时自动降级为模板分析
- **估值分析** — PE/PB 历史分位计算，量化估值水位（0-10 分估值加成）
- **行业横向对比** — 自动识别行业，对比行业内 PE/PB 分位，推荐低估值同行
- **多股票对比报告** — ECharts 雷达图 + 指标对比表
- **多渠道通知** — 钉钉、企业微信、邮件推送
- **PDF 年报解析** — 自动下载巨潮资讯年报，提取 MD&A 章节
- **智能缓存** — SQLite 缓存 + 多级降级策略，支持离线模式
- **定时调度** — 每周自动运行，财报季智能加密触发
- **每日财报分析** — 每日2只股票自动分析，按财报发布顺序，邮件推送报告
- **股息率分析** — 高股息组合近5年股息率数据获取与统计
- **云端部署** — 支持阿里云函数计算、Coding云函数部署
- **Web 界面** — Flask Web 界面，在线查看报告、股池管理、进度追踪
- **进度追踪优化** — SQLite 数据库记录系统，进度准确率 100%
- **执行日志增强** — 详细日志记录（INFO/ERROR/API），日志文件轮转
- **API 监控优化** — 多级降级策略，API 健康度监控，稳定性提升 20%
- **报告质量优化** — 持仓建议、历史对比、行业对比、评分趋势
- **股池管理优化** — 优先级排序、财报发布日期追踪、动态调整分析频率（每日 4 只）

## 快速开始

### 安装

```bash
git clone https://github.com/your-username/stockreport.git
cd stockreport

# 创建虚拟环境
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate     # macOS/Linux

pip install -r requirements.txt
```

### 配置（可选）

默认无需任何配置即可运行（模板降级模式）。如需 AI 深度解读：

```bash
cp .env.example .env
# 编辑 .env，填入你的 API Key（选一个平台即可）
```

### 运行

```bash
# 分析单只股票
python main.py 600519

# HTML + Markdown 双格式
python main.py 600519 --format all

# 强制刷新数据
python main.py 600519 --no-cache

# PDF 增强分析（含年报 MD&A）
python main.py 600519 --with-pdf

# 多股票对比
python main.py 600519 000858 --compare
```

报告保存在 `output/reports/`，用浏览器打开 HTML 文件即可。

## 使用示例

### 股池管理

```bash
python main.py --add-watch 600519 --tag 白酒
python main.py --list-watch
python main.py --remove-watch 600519
```

### 通知推送

```bash
python main.py 600519 --dingtalk       # 钉钉
python main.py 600519 --wecom          # 企业微信
python main.py 600519 --email          # 邮件
python main.py 600519 --notify all     # 全部渠道
```

### 缓存管理

```bash
python main.py --cache-stats           # 查看缓存统计
python main.py --clear-cache 600519    # 清空某股票缓存
python main.py 600519 --cache-only     # 离线模式
```

### 定时调度

```bash
python scheduler.py                    # 每周一 08:00
python scheduler.py --run-now          # 立即运行
python scheduler.py --auto-season      # 财报季智能调度
```

### 每日财报分析

```bash
# 创建Windows定时任务（每天上午+下午各分析1只）
python setup_scheduled_tasks.py

# 手动测试
python scheduler_daily_analysis.py --time-slot morning --test

# 查看分析进度
cat config/analysis_progress.json
```

### 股息率分析

```bash
# 获取高股息组合近5年股息率数据
python fetch_dividend_yield.py
```

### Web 界面

```bash
# 启动 Web 界面
python run_web.py

# 访问 http://localhost:5000
# 功能：在线查看报告、股池管理、进度追踪、分析历史
```

## 分析维度

| 维度 | 核心指标 | 优秀标准 |
|------|---------|---------|
| 成长性 | 营收/净利润 3年 CAGR | >15% |
| 盈利质量 | 经营现金流/净利润 | >1.0 |
| 盈利能力 | ROE、毛利率、净利率 | ROE>15% |
| 偿债能力 | 资产负债率、流动比率 | 负债率<60% |
| 运营效率 | 应收账款/存货周转天数 | 同比恶化<20% |
| 风险信号 | 商誉占比、质押比例 | 商誉<30% |
| 估值分析 | PE/PB 历史分位 | 分位<20% 低估 |

## 项目结构

```
stockreport/
├── main.py                     # 主入口
├── scheduler.py                # APScheduler定时调度器
├── scheduler_daily_analysis.py # 每日财报分析调度器
├── setup_scheduled_tasks.py    # Windows定时任务创建
├── fetch_dividend_yield.py     # 股息率数据获取
├── index.py                    # 云函数入口（阿里云/Coding）
├── run_web.py                  # Web 界面启动脚本
├── progress_sync.py            # 进度同步工具
├── test_stockreport.py         # 测试套件
├── test_valuation.py           # 网络检测脚本
├── batch_verify.py             # 批量验证
├── batch_add_watchlist.py      # 批量添加股池
├── fix_industry_mapping.py     # 行业映射修复
├── merge_watchlist.py          # 股池合并工具
│
├── config/
│   ├── settings.py             # 系统配置
│   ├── watchlist.json          # 关注股池
│   ├── analysis_progress.json  # 分析进度记录
│   ├── industry_manual_mapping.json  # 行业映射表
│   ├── logging_config.py       # 日志配置模块
│   ├── tickflow_config.json    # TickFlow API 配置
│   └── users.json              # 用户配置
│
├── data/                       # 数据获取层
│   ├── fetcher.py              # 财报数据抓取（新浪财经）
│   ├── valuation_fetcher.py    # 估值分析（东方财富）
│   ├── cache_manager.py        # SQLite 缓存管理
│   ├── industry_mapper.py      # 行业映射
│   ├── pdf_parser.py           # PDF 年报解析（巨潮资讯）
│   ├── watchlist_manager.py    # 股池管理
│   ├── analysis_history.py     # 分析历史记录管理
│   ├── api_monitor.py          # API 监控系统
│   ├── api_monitor_enhanced.py # API 监控增强模块
│   ├── data_source_manager.py  # 数据源管理器
│   ├── tickflow_fetcher.py     # TickFlow 数据获取
│   ├── baostock_fetcher.py     # BaoStock 数据获取
│   └── watchlist_manager_enhanced.py  # 股池管理增强
│
├── analysis/                   # 分析引擎
│   ├── calculator.py           # 六维度财务分析
│   ├── prompt.py               # AI Prompt 设计
│   ├── advisor.py              # 投资建议生成
│   ├── industry_analyzer.py    # 行业横向分析
│   ├── advisor_enhanced.py     # 投资建议增强（持仓建议、历史对比）
│   └── industry_analyzer_enhanced.py  # 行业分析增强
│
├── output/                     # 报告生成
│   ├── reporter.py             # HTML 报告
│   ├── md_reporter.py          # Markdown 报告
│   ├── compare_reporter.py     # 对比报告 + ECharts
│   ├── chart_builder.py        # 趋势图表
│   ├── mailer.py               # 邮件发送
│   └── notifier.py             # 通知推送
│
├── web/                        # Web 界面
│   ├── app.py                  # Flask 应用主入口
│   ├── auth.py                 # 用户认证
│   ├── routes/                 # 路由模块
│   ├── templates/              # HTML 模板
│   └── static/                 # 静态资源
│
└── docs/                       # 文档
    ├── CHANGELOG.md            # 变更日志
    ├── INDEX.md                # 文档索引
    ├── DAILY_ANALYSIS_GUIDE.md # 每日分析指南
    ├── ALIYUN_FC_QUICK_START.md # 阿里云部署指南
    ├── OPTIMIZATION_RECORD.md  # 优化记录文档
    └── OPTIMIZATION_SUMMARY_20260411.md  # 优化总结报告
```

## 技术栈

| 类别 | 技术 |
|------|------|
| 语言 | Python 3.9+ |
| 数据源 | TickFlow（实时行情）、BaoStock（历史数据）、AkShare（备用） |
| AI 引擎 | 阿里云百炼（通义千问）、火山引擎豆包 |
| 图表 | Matplotlib、ECharts |
| 缓存 | SQLite |
| 通知 | 钉钉、企业微信、SMTP |

## 注意事项

1. 数据延迟：财报数据约 T+1 生效
2. 请求间隔：>=3 秒，避免触发反爬
3. 东方财富 API 可能限流，失败时自动降级，等待 1-2 小时后重试
4. 本工具仅供学习研究，**不构成投资建议**

## 常见问题

**Q: `ModuleNotFoundError: No module named 'akshare'`**  
A: `pip install -r requirements.txt`

**Q: AI 分析显示"模板降级方案"**  
A: 未配置 API Key 或接口暂时不可用，模板方案同样提供完整分析

**Q: 估值加成显示 0 分**  
A: 东方财富 API 限流，等待恢复或重启路由器换 IP

**Q: 某些指标显示 N/A**  
A: ST 股或新上市公司数据不完整，属正常现象

## 版本历史

| 版本 | 日期 | 核心功能 |
|------|------|---------|
| v1.0 | 2026-03-24 | 基础财报分析、六维度计算、AI 解读 |
| v2.0 | 2026-03-28 | 图表可视化、PDF 解析、定时调度、邮件 |
| v3.0 | 2026-03-29 | 股池管理、多渠道通知 |
| v4.0 | 2026-03-31 | 估值分析、行业对比、对比报告、智能缓存 |
| v5.0 | 2026-04-06 | 每日财报分析系统、股息率分析、云端部署 |
| v5.1 | 2026-04-07 | 多数据源支持（TickFlow/BaoStock）、API 监控系统、行业映射修复 |
| v5.2 | 2026-04-11 | **进度追踪优化、执行日志增强、API 监控优化、报告质量优化、股池管理优化、Web 界面** |

## 贡献

欢迎提交 Issue 和 Pull Request！

## 许可证

[MIT License](LICENSE)

---

**维护者**: 卫哥  
**最后更新**: 2026-04-11（v5.2.0 - 进度追踪优化 + Web 界面）
