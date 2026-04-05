# A 股智能财报分析师 - 项目全面复盘

**复盘时间**: 2026-04-06（v5.0.1）  
**项目路径**: `C:/Users/lw/PyCharmMiscProject/stockreport/`  
**当前状态**: 第五阶段完成，每日财报分析系统上线，配置优化

---

## 一、项目概况

**项目定位**: A 股上市公司智能财报分析工具  
**技术栈**: Python 3.9+、AkShare、Pandas、阿里云百炼/火山引擎豆包  
**数据源**: 新浪财经（财报）、东方财富（估值/行业）、巨潮资讯（PDF 年报）  

---

## 二、已完成功能清单

### 🎯 核心功能（5 个阶段）

| 阶段 | 功能模块 | 状态 | 说明 |
|------|---------|------|------|
| **第一阶段** | 基础财报分析 | ✅ 完成 | 三表抓取 + 六维度分析 + AI 解读 |
| **第二阶段** | 功能增强 | ✅ 完成 | PDF 解析、定时调度、邮件发送、图表生成 |
| **第三阶段** | 股池管理 + 通知 | ✅ 完成 | 关注股池、钉钉/企微/邮件通知 |
| **第四阶段** | 估值分析 + 行业对比 | ✅ 完成 | PE/PB 历史分位、行业横向对比、对比报告 |
| **第五阶段** | 每日分析 + 云端部署 | ✅ 完成 | 每日财报分析系统、股息率分析、云端部署 |

---

### 📦 已实现功能详情

#### 1. **财务分析引擎**（六维度）
- ✅ 成长性分析（营收/净利润 3 年 CAGR）
- ✅ 盈利质量（经营现金流/净利润比率）
- ✅ 盈利能力（ROE、毛利率、净利率）
- ✅ 偿债能力（资产负债率、流动比率）
- ✅ 运营效率（应收账款/存货周转天数）
- ✅ 风险信号（商誉/质押/诉讼/处罚）

#### 2. **估值分析系统**
- ✅ 实时价格获取（东方财富 bid_ask + spot 双数据源）
- ✅ PE（LYR）计算与历史分位
- ✅ PB 计算与历史分位
- ✅ 估值加成评分（0-10 分，用于综合评分）
- ✅ 总股本缓存（30 天有效期）
- ✅ 历史价格缓存（7 天有效期）

#### 3. **行业横向分析**
- ✅ 东方财富行业板块识别
- ✅ 行业 PE/PB 分位对比
- ✅ 同行业 Top5 低估值股票推荐
- ✅ 手动行业映射表（218 只股票，解决 API 不稳定问题）

#### 4. **报告生成**
- ✅ HTML 精美报告（六维度卡片式布局）
- ✅ Markdown 报告（简洁版）
- ✅ 对比报告（多股票横向对比，含 ECharts 雷达图）
- ✅ 3 张趋势图表（营收/净利润/ROE）

#### 5. **通知系统**
- ✅ 钉钉机器人推送
- ✅ 企业微信机器人推送
- ✅ 邮件发送（126 邮箱）
- ✅ 多渠道同时通知（--notify all）

#### 6. **股池管理**
- ✅ 添加股票到关注池（--add-watch）
- ✅ 移除股票（--remove-watch）
- ✅ 查看股池（--list-watch）
- ✅ 标签分类（--tag）
- ✅ 批量验证（batch_verify.py）
- ✅ 批量添加（batch_add_watchlist.py）

#### 7. **缓存系统**
- ✅ SQLite 缓存数据库（data/cache.db）
- ✅ 财报数据缓存（永久有效）
- ✅ 估值数据缓存（3 天）
- ✅ 总股本缓存（30 天）
- ✅ 历史价格缓存（7 天，pickle 格式）
- ✅ 缓存统计（--cache-stats）
- ✅ 强制刷新（--no-cache）
- ✅ 离线模式（--cache-only）

#### 8. **定时调度**
- ✅ 每周一 08:00 自动运行（scheduler.py）
- ✅ 股池批量分析（--from-watchlist）
- ✅ 财报季智能调度（1/4/7/10 月每日运行）
- ✅ 立即运行（--run-now）

#### 9. **PDF 年报解析**
- ✅ 巨潮资讯 PDF 下载
- ✅ MD&A 章节提取
- ✅ 关键信息抽取（营收/利润/现金流）
- ✅ 增强版 AI 分析（--with-pdf）

#### 10. **每日财报分析系统**
- ✅ 每日2只股票自动分析（上午1只、下午1只）
- ✅ 按财报发布顺序分析
- ✅ 进度持久化（config/analysis_progress.json）
- ✅ Windows定时任务创建（setup_scheduled_tasks.py）
- ✅ 邮件推送报告（HTML + Markdown）
- ✅ 测试模式（--test 不发送邮件）

#### 11. **股息率分析**
- ✅ 高股息组合近5年股息率数据获取
- ✅ 年末股息率统计
- ✅ 平均股息率排名

#### 12. **云端部署**
- ✅ 阿里云函数计算部署支持
- ✅ Coding云函数部署支持
- ✅ 云函数入口（index.py）
- ✅ 自动化部署脚本（deploy_to_aliyun.py、auto_deploy_coding.py）

---

## 三、使用方法

### 🚀 基础命令

```bash
cd C:\Users\lw\PyCharmMiscProject\stockreport

# 1. 单只股票分析
python main.py 600519

# 2. 批量分析
python main.py 600519 300750 002594

# 3. 强制刷新（忽略缓存）
python main.py 600519 --no-cache

# 4. 双格式报告
python main.py 600519 --format all
```

### 📊 对比分析

```bash
# 多股票横向对比（生成对比报告 + 雷达图）
python main.py 600519 000858 --compare
```

### 🏭 行业分析

```bash
# 自动包含行业横向对比（无需额外参数）
python main.py 600519
```

### 📬 通知推送

```bash
# 钉钉推送
python main.py 600519 --dingtalk

# 企业微信推送
python main.py 600519 --wecom

# 邮件发送
python main.py 600519 --email

# 全部渠道
python main.py 600519 --notify all
```

### 📋 股池管理

```bash
# 添加股票到股池
python main.py --add-watch 600519 --tag 白酒

# 查看股池
python main.py --list-watch

# 移除股票
python main.py --remove-watch 600519
```

### 🕐 定时调度

```bash
# 立即运行股池分析
python scheduler.py --run-now --from-watchlist

# 开启定时任务（每周一 08:00）
python scheduler.py

# 财报季智能调度（1/4/7/10 月每天运行）
python scheduler.py --auto-season
```

### 📅 每日财报分析

```bash
# 创建Windows定时任务（每天上午+下午各分析1只）
python setup_scheduled_tasks.py

# 手动测试（不发送邮件）
python scheduler_daily_analysis.py --time-slot morning --test

# 正式运行
python scheduler_daily_analysis.py --time-slot morning

# 查看分析进度
cat config/analysis_progress.json
```

### 💰 股息率分析

```bash
# 获取高股息组合近5年股息率数据
python fetch_dividend_yield.py
```

### 💾 缓存管理

```bash
# 查看缓存统计
python main.py --cache-stats

# 清空某股票缓存
python main.py --clear-cache 600519

# 离线模式（只用缓存）
python main.py 600519 --cache-only
```

---

## 四、项目结构

```
stockreport/
├── main.py                      # 主入口
├── scheduler.py                 # APScheduler定时调度器
├── scheduler_daily_analysis.py  # 每日财报分析调度器
├── setup_scheduled_tasks.py     # Windows定时任务创建
├── fetch_dividend_yield.py      # 股息率数据获取
├── index.py                     # 云函数入口（阿里云/Coding）
├── deploy_to_aliyun.py          # 阿里云部署脚本
├── auto_deploy_coding.py        # Coding云函数部署脚本
├── test_valuation.py            # 网络检测脚本
├── batch_verify.py              # 批量验证工具
├── batch_add_watchlist.py       # 批量添加工具
├── fix_industry_mapping.py      # 行业映射修复工具
├── merge_watchlist.py           # 股池合并工具
│
├── config/
│   ├── settings.py              # 系统配置
│   ├── watchlist.json           # 关注股池
│   ├── analysis_progress.json   # 分析进度记录
│   └── industry_manual_mapping.json  # 行业映射表
│
├── data/
│   ├── fetcher.py               # 财报数据获取
│   ├── valuation_fetcher.py     # 估值数据获取
│   ├── cache_manager.py         # 缓存管理
│   ├── industry_mapper.py       # 行业映射
│   ├── pdf_parser.py            # PDF 解析
│   └── watchlist_manager.py     # 股池管理
│
├── analysis/
│   ├── calculator.py            # 财务分析引擎
│   ├── prompt.py                # AI Prompt 设计
│   ├── advisor.py               # 投资建议生成
│   └── industry_analyzer.py     # 行业分析
│
├── output/
│   ├── reporter.py              # HTML 报告生成
│   ├── md_reporter.py           # Markdown 报告
│   ├── compare_reporter.py      # 对比报告
│   ├── chart_builder.py         # 图表生成
│   ├── mailer.py                # 邮件发送
│   └── notifier.py              # 通知推送
│
├── docs/                        # 文档
│   ├── CHANGELOG.md             # 变更日志
│   ├── INDEX.md                 # 文档索引
│   ├── DAILY_ANALYSIS_GUIDE.md  # 每日分析指南
│   └── ALIYUN_FC_QUICK_START.md # 阿里云部署指南
│
└── output/reports/              # 生成的报告
```

---

## 五、当前存在的问题

### 🔴 严重问题（影响核心功能）

| 问题 | 影响 | 状态 | 解决方案 |
|------|------|------|----------|
| **东方财富 API 限流** | 估值分析失败、行业分析失败、实时价格获取失败 | ⚠️ 持续中 | 等待限流解除（1-2 小时）或切换 IP |
| **估值加成=0 分** | 综合评分不准确，投资建议缺少估值维度 | ⚠️ 依赖上者 | 网络恢复后自动修复 |

### 🟡 中等问题（影响体验）

| 问题 | 影响 | 优先级 | 建议 |
|------|------|--------|------|
| **PDF 解析不稳定** | MD&A 提取失败率约 30% | 中 | 优化 PDF 解析逻辑，增加容错 |
| **行业映射维护成本高** | 需手动维护 218 只股票映射表 | 中 | 建立自动更新机制 |
| **缓存文件分散** | SQLite + JSON + Pickle 多种格式 | 低 | 统一缓存格式 |

### 🟢 优化建议（锦上添花）

| 建议 | 价值 | 工作量 |
|------|------|--------|
| **添加更多数据源**（同花顺/腾讯财经） | 高 | 中 |
| **支持港股/美股分析** | 中 | 大 |
| **增加技术面分析**（MACD/KDJ 等） | 中 | 中 |
| **Web 界面**（Streamlit/FastAPI） | 高 | 大 |
| **移动端通知**（微信公众号/小程序） | 中 | 中 |
| **财报预测功能**（AI 预测下季度业绩） | 高 | 大 |
| **龙虎榜/资金流分析** | 中 | 小 |
| **机构调研数据** | 低 | 小 |

---

## 六、下一步优化方向

### 短期（1-2 周）

1. **解决东方财富 API 限流问题**
   - 添加请求频率限制（每 IP 每分钟最多 5 次）
   - 实现多 IP 轮换（代理池）
   - 增加更多备用数据源

2. **优化估值分析**
   - 添加手动配置模板（总股本、最新价）
   - 实现缓存预热（定期更新缓存）
   - 支持用户自定义输入价格

3. **完善错误处理**
   - 添加详细的错误日志
   - 实现失败重试队列
   - 提供友好的错误提示

### 中期（1-2 月）

1. **Web 界面开发**
   - 使用 Streamlit 快速搭建
   - 支持在线查看历史报告
   - 实现图表交互

2. **数据源扩展**
   - 添加同花顺数据源
   - 集成腾讯财经 API
   - 支持港股通数据

3. **AI 能力增强**
   - 优化 Prompt 工程
   - 添加财报电话会议分析
   - 实现智能问答功能

### 长期（3-6 月）

1. **量化策略回测**
   - 基于财务指标选股
   - 历史回测功能
   - 策略优化建议

2. **机构级功能**
   - 多因子模型
   - 风险平价配置
   - 组合优化

3. **社区化**
   - 用户分享分析报告
   - 策略交流社区
   - 数据众包更新

---

## 七、当前紧急任务

### 🔥 第一优先级（今天完成）

**等待东方财富 API 限流解除后验证估值加成**

```bash
# 1. 测试网络恢复
python test_valuation.py

# 2. 运行完整分析
python main.py 600519 --no-cache

# 3. 验证估值加成（应该显示 0-10 分，而不是 0/10 分）
```

**预期结果**:
- 估值加成显示正常分数（如 PE 分位 10% → 估值加成 9/10 分）
- 综合评分包含估值加成（当前 83 分 → 可能变为 85-90 分）
- 投资建议卡片显示 PE/PB 历史分位

---

## 八、项目亮点总结

✅ **零配置开箱即用** - 无需 API Key，使用免费数据源  
✅ **六维度全面分析** - 成长性/盈利质量/盈利能力/偿债能力/运营效率/风险信号  
✅ **AI 深度解读** - 阿里云百炼/火山引擎豆包双支持  
✅ **估值横向对比** - PE/PB 历史分位 + 行业对比  
✅ **多渠道通知** - 钉钉/企微/邮件  
✅ **智能缓存系统** - SQLite + 多级缓存策略  
✅ **定时自动运行** - 财报季智能调度  
✅ **对比报告生成** - 多股票横向对比 + ECharts 雷达图  

---

**复盘完成时间**: 2026-04-06 03:05  
**下次更新**: 根据项目进展持续更新
