# A 股智能财报分析师 - 项目优化复盘报告

**复盘时间**: 2026-04-04  
**复盘人**: 卫哥 + 小问  
**项目版本**: v4.0  
**GitHub**: https://github.com/liwei20170707-sudo/stockreport

---

## 一、项目现状总结

### ✅ 已完成功能（完整度 95%）

| 模块 | 功能 | 完成度 | 备注 |
|------|------|--------|------|
| **财报数据获取** | 三表抓取 + 关键指标 | 100% | AkShare 新浪财经，稳定 |
| **六维度分析** | 成长性/盈利质量/盈利能力/偿债能力/运营效率/风险信号 | 100% | 规则引擎，无需 AI |
| **估值分析** | PE/PB 历史分位 + 实时价格 | 90% | 东方财富 API 不稳定 |
| **行业横向分析** | 行业 PE/PB 分位对比 | 70% | API 限流问题严重 |
| **AI 深度解读** | 阿里云百炼/火山引擎豆包 | 100% | Prompt 优化到位 |
| **报告生成** | HTML/MD/对比报告 + 图表 | 100% | 精美卡片式布局 |
| **通知系统** | 钉钉/企微/邮件 | 100% | 多渠道推送 |
| **股池管理** | 添加/移除/查看/批量 | 100% | 88 只股票已入库 |
| **缓存系统** | SQLite + 多级缓存 | 100% | 智能过期清理 |
| **定时调度** | scheduler.py | 100% | 财报季智能调度 |
| **PDF 年报解析** | MD&A 提取 | 80% | 章节定位不稳定 |
| **对比报告** | 多股票横向对比 + 雷达图 | 100% | ECharts 已修复 CDN |

---

## 二、近期使用情况分析（2026-04-02 ~ 2026-04-04）

### 📊 分析案例统计

| 股票 | 综合评分 | 评级 | 关键发现 | 问题 |
|------|---------|------|---------|------|
| **美的集团 (000333)** | 79 分 | 稳健 ★★★ | PE/PB 分位 77%（偏高），营收 CAGR 11.37% | 估值加成仅 2/10 |
| **科大讯飞 (002230)** | 54 分 | 观望 ★★ | ROE 偏低 3.21%，成长性稳健 | 估值数据部分失败 |
| **比亚迪 (002594)** | 69 分 | 稳健 ★★★ | PE/PB 分位 10.6%（低估），营收 CAGR 15.53%，负债率 70.74% | 行业分析失败（API 限流） |

### 🔍 运行日志观察

| 观察项 | 状态 | 说明 |
|--------|------|------|
| **缓存清理** | ✅ 正常 | 每次启动清理 350+ 条过期记录 |
| **财报数据获取** | ✅ 正常 | 3 期数据稳定，耗时 20-30 秒 |
| **估值数据获取** | ⚠️ 不稳定 | 东方财富 API 限流，成功率约 60% |
| **行业分析** | ❌ 失败 | API 限流严重，成功率约 10% |
| **PDF 解析** | ⚠️ 不稳定 | MD&A 章节定位失败率约 30% |
| **AI 分析** | ✅ 正常 | 阿里云百炼响应稳定，45 秒左右 |
| **报告生成** | ✅ 正常 | HTML/MD 双格式，图表 3/3 成功 |
| **分析耗时** | ⚠️ 较长 | 113 秒（比亚迪），PDF 解析占 30 秒 |

---

## 三、报告输出质量评估

### ✅ 优点

1. **HTML 报告精美**：六维度卡片式布局，配色专业，信息密度高
2. **图表生成稳定**：营收/净利润/ROE 趋势图 100% 成功
3. **AI 解读质量高**：阿里云百炼 qwen-plus 输出结构化、逻辑清晰
4. **估值数据准确**：PE/PB 历史分位计算正确（比亚迪 10.6% 低估）
5. **投资建议合理**：规则引擎评分体系科学，结论标签准确

### ⚠️ 问题

1. **估值加成评分偏低**：美的集团 PE/PB 分位 77%，估值加成仅 2/10，评分权重可能不合理
2. **行业分析缺失**：东方财富 API 限流导致行业横向对比卡片空白
3. **PDF 解析失败降级**：MD&A 章节定位失败时，仅用全文前段 4000 字，信息量不足
4. **负债率评级偏严**：比亚迪负债率 70.74% 评为"偏高"，但汽车行业普遍高负债
5. **对比报告无 AI**：对比报告仅数值对比，缺少 AI 综合解读

---

## 四、发现的问题分类

### 🔴 严重问题（影响核心功能）

| 问题 | 影响 | 根因 | 优先级 |
|------|------|------|--------|
| **东方财富 API 限流** | 估值分析失败、行业分析失败、实时价格获取失败 | API 频率限制（每 IP 每分钟 5 次） | P0 |
| **估值加成评分偏低** | 综合评分不准确，低估股票评分偏低 | 评分权重设计问题 | P1 |
| **行业分析成功率低** | 行业横向对比卡片空白 | 东方财富板块 API 不稳定 | P1 |

### 🟡 中等问题（影响体验）

| 问题 | 影响 | 根因 | 优先级 |
|------|------|------|--------|
| **PDF 解析不稳定** | MD&A 提取失败率 30% | PDF 格式多样，正则匹配不通用 | P2 |
| **分析耗时较长** | 单次分析 113 秒，PDF 解析占 30 秒 | PDF 下载 + pdfplumber 处理慢 | P2 |
| **负债率评级行业差异** | 汽车行业高负债评为"偏高" | 评分规则未区分行业特性 | P2 |
| **对比报告无 AI 解读** | 仅数值对比，缺少综合建议 | 设计时未启用 AI | P2 |

### 🟢 优化建议（锦上添花）

| 建议 | 价值 | 工作量 | 优先级 |
|------|------|--------|--------|
| **添加更多数据源**（同花顺/腾讯财经） | 高 | 中 | P3 |
| **估值加成评分优化** | 高 | 小 | P3 |
| **行业特性评分调整** | 中 | 小 | P3 |
| **对比报告 AI 解读** | 中 | 小 | P3 |
| **Web 界面**（Streamlit） | 高 | 大 | P4 |
| **技术面分析**（MACD/KDJ） | 中 | 中 | P4 |
| **龙虎榜/资金流分析** | 中 | 小 | P4 |

---

## 五、优化改进方案

### 🎯 短期优化（本周完成）

#### 1. 解决东方财富 API 限流问题（P0）

**方案 A：添加请求频率限制**
```python
# 在 valuation_fetcher.py 中添加
import time
from functools import wraps

def rate_limit(min_interval=3.0):
    """装饰器：限制 API 调用频率"""
    last_call = [0.0]
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            elapsed = time.time() - last_call[0]
            if elapsed < min_interval:
                time.sleep(min_interval - elapsed)
            last_call[0] = time.time()
            return func(*args, **kwargs)
        return wrapper
    return decorator
```

**方案 B：切换备用数据源**
- 估值数据：东方财富 → 同花顺/腾讯财经
- 实时价格：东方财富 bid_ask → AkShare stock_zh_a_spot_em
- 行业数据：东方财富板块 → 手动映射表（已有 218 只）

**方案 C：缓存预热**
- 定时更新缓存（scheduler.py 每日 06:00）
- 减少实时请求次数

#### 2. 优化估值加成评分权重（P1）

**当前问题**：PE/PB 分位 77% → 估值加成 2/10，评分偏低

**优化方案**：
```python
# 在 advisor.py 中调整评分权重
# 当前：估值加成满分 10 分，权重约 10%
# 建议：估值加成满分 15 分，权重约 15%

def _score_valuation(valuation: dict) -> tuple[float, float, list[str]]:
    """估值加成评分（满分 15 分）"""
    pe_pct = _safe_float(valuation.get("pe_pct"))
    pb_pct = _safe_float(valuation.get("pb_pct"))
    
    # 取两者平均分位
    avg_pct = (pe_pct + pb_pct) / 2 if _is_valid(pe_pct) and _is_valid(pb_pct) else float("nan")
    
    if math.isnan(avg_pct):
        return 0.0, 15.0, ["估值数据不足"]
    
    # 低估加分，高估扣分
    if avg_pct < 0.20:
        return 15.0, 15.0, [f"PE/PB 分位 {avg_pct:.1%}，历史低估，估值吸引力高"]
    elif avg_pct < 0.40:
        return 10.0, 15.0, [f"PE/PB 分位 {avg_pct:.1%}，偏低估，估值吸引力较高"]
    elif avg_pct < 0.60:
        return 5.0, 15.0, [f"PE/PB 分位 {avg_pct:.1%}，估值合理"]
    elif avg_pct < 0.80:
        return 2.0, 15.0, [f"PE/PB 分位 {avg_pct:.1%}，估值偏高"]
    else:
        return 0.0, 15.0, [f"PE/PB 分位 {avg_pct:.1%}，历史高估，估值吸引力低"]
```

#### 3. 行业特性评分调整（P2）

**问题**：比亚迪负债率 70.74% 评为"偏高"，但汽车行业普遍高负债

**方案**：按行业调整负债率评分阈值
```python
# 在 advisor.py 中添加行业特性评分
INDUSTRY_DEBT_THRESHOLDS = {
    "银行": {"low": 90, "medium": 95, "high": 97},  # 银行高负债正常
    "汽车": {"low": 60, "medium": 75, "high": 85},   # 汽车行业负债率较高
    "地产": {"low": 70, "medium": 80, "high": 90},   # 地产行业高负债
    "白酒": {"low": 30, "medium": 50, "high": 65},   # 白酒行业低负债
    "科技": {"low": 40, "medium": 60, "high": 75},   # 科技行业中等负债
}

def _score_solvency_by_industry(solvency: dict, industry: str) -> tuple[float, float, list[str]]:
    """按行业特性调整偿债能力评分"""
    thresholds = INDUSTRY_DEBT_THRESHOLDS.get(industry, {"low": 50, "medium": 65, "high": 80})
    # ...
```

---

### 🎯 中期优化（下周完成）

#### 1. PDF 解析稳定性提升（P2）

**方案 A：增加 PDF 格式适配**
```python
# 在 pdf_parser.py 中添加多种章节定位模式
MDA_PATTERNS = [
    "第三节 管理层讨论与分析",
    "管理层讨论与分析",
    "经营情况讨论与分析",
    "第四节 经营情况讨论与分析",
    "经营分析",
]

def locate_mda_section(text: str) -> int:
    """尝试多种模式定位 MD&A 章节"""
    for pattern in MDA_PATTERNS:
        match = re.search(pattern, text)
        if match:
            return match.start()
    return -1
```

**方案 B：PDF 解析失败降级策略**
- 失败时使用全文前段 8000 字（而非 4000 字）
- 提取关键财务数据表格（而非全文）

#### 2. 对比报告 AI 解读（P2）

**方案**：对比报告启用 AI 综合解读
```python
# 在 compare_reporter.py 中添加 AI 解读
def generate_compare_ai_analysis(compare_data: dict) -> str:
    """调用 AI 对比分析"""
    prompt = f"""
    请对比以下两只股票的财务指标，给出综合投资建议：
    
    股票 A：{compare_data['stock_a']['name']}（{compare_data['stock_a']['code']}）
    - ROE: {compare_data['stock_a']['roe']}
    - 负债率: {compare_data['stock_a']['debt_ratio']}
    - PE 分位: {compare_data['stock_a']['pe_pct']}
    
    股票 B：{compare_data['stock_b']['name']}（{compare_data['stock_b']['code']}）
    - ROE: {compare_data['stock_b']['roe']}
    - 负债率: {compare_data['stock_b']['debt_ratio']}
    - PE 分位: {compare_data['stock_b']['pe_pct']}
    
    请从成长性、盈利能力、估值吸引力三个维度对比，给出投资建议。
    """
    return call_llm(prompt)
```

#### 3. 分析耗时优化（P2）

**方案 A：PDF 解析异步化**
- PDF 下载和解析放在后台线程
- 主线程先生成基础报告，PDF 解析完成后补充

**方案 B：缓存预热**
- scheduler.py 每日 06:00 更新估值缓存
- 减少实时请求次数

---

### 🎯 长期优化（下月完成）

#### 1. Web 界面开发（P4）

**方案**：使用 Streamlit 快速搭建
```python
# web/app.py
import streamlit as st

st.title("A股智能财报分析师")

# 股票输入
stock_code = st.text_input("股票代码", "600519")

# 分析按钮
if st.button("开始分析"):
    with st.spinner("正在分析..."):
        result = run_analysis(stock_code)
        st.success("分析完成！")
        
        # 显示报告
        st.components.v1.html(result['html_report'], height=800)
```

#### 2. 技术面分析（P4）

**方案**：添加 MACD/KDJ/RSI 分析
```python
# analysis/technical_analyzer.py
import talib

def analyze_technical(stock_code: str) -> dict:
    """技术面分析"""
    # 获取历史价格
    hist = ak.stock_zh_a_hist(symbol=stock_code)
    
    # 计算 MACD
    macd, macd_signal, macd_hist = talib.MACD(hist['close'])
    
    # 计算 KDJ
    slowk, slowd = talib.STOCH(hist['high'], hist['low'], hist['close'])
    
    return {
        "macd": {"value": macd[-1], "signal": macd_signal[-1]},
        "kdj": {"k": slowk[-1], "d": slowd[-1]},
        "trend": "上涨" if macd[-1] > macd_signal[-1] else "下跌"
    }
```

---

## 六、优化优先级排序

| 优先级 | 任务 | 工作量 | 预期效果 | 完成时间 |
|--------|------|--------|---------|---------|
| **P0** | 东方财富 API 限流解决 | 中 | 估值/行业分析成功率 90%+ | 本周 |
| **P1** | 估值加成评分优化 | 小 | 综合评分更合理 | 本周 |
| **P2** | 行业特性评分调整 | 小 | 负债率评分更准确 | 下周 |
| **P2** | PDF 解析稳定性提升 | 中 | MD&A 提取成功率 80%+ | 下周 |
| **P2** | 对比报告 AI 解读 | 小 | 对比报告更智能 | 下周 |
| **P2** | 分析耗时优化 | 中 | 单次分析 < 60 秒 | 下周 |
| **P3** | 添加更多数据源 | 中 | 数据源稳定性提升 | 下月 |
| **P4** | Web 界面开发 | 大 | 用户体验大幅提升 | 下月 |
| **P4** | 技术面分析 | 中 | 分析维度扩展 | 下月 |

---

## 七、下一步行动

### 🔥 本周任务清单

1. **周一**：解决东方财富 API 限流（添加频率限制 + 备用数据源）
2. **周二**：优化估值加成评分权重（满分 15 分）
3. **周三**：行业特性评分调整（负债率阈值）
4. **周四**：PDF 解析稳定性提升（多种章节定位模式）
5. **周五**：对比报告 AI 解读 + 分析耗时优化

### 📊 验收标准

- 东方财富 API 成功率 ≥ 90%
- 估值加成评分合理（低估股票 ≥ 10 分）
- 行业分析成功率 ≥ 80%
- PDF 解析成功率 ≥ 80%
- 单次分析耗时 ≤ 60 秒

---

## 八、项目亮点总结

✅ **零配置开箱即用** - 无需 API Key，免费数据源  
✅ **六维度全面分析** - 成长性/盈利质量/盈利能力/偿债能力/运营效率/风险信号  
✅ **AI 深度解读** - 阿里云百炼 qwen-plus，结构化输出  
✅ **估值横向对比** - PE/PB 历史分位 + 行业对比  
✅ **多渠道通知** - 钉钉/企微/邮件  
✅ **智能缓存系统** - SQLite + 多级缓存策略  
✅ **定时自动运行** - 财报季智能调度  
✅ **对比报告生成** - 多股票横向对比 + ECharts 雷达图  
✅ **GitHub 开源** - MIT 许可证，文档规范  

---

**复盘完成时间**: 2026-04-04 21:05  
**下次复盘**: 优化完成后验证效果（2026-04-11）