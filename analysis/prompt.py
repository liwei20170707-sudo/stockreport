"""
AI 分析 Prompt 设计 - 第二阶段升级版

LLM 调用优先级：
  1. 外部 LLM：火山引擎（豆包）或 阿里云百炼（通义千问）—— 通过 .env 配置
  2. WorkBuddy 本地 API（localhost:8080）
  3. 模板降级方案（无需任何 API）

第二阶段升级内容：
  - 支持两种 Prompt 模式：
    * 纯数值模式（无 MD&A）：四段式框架（核心结论/定量透视/风险预警/投资建议）
    * 增强模式（含 MD&A）：四段式框架 + 定性洞察（分析管理层战略/增长点/风险）
  - 定量透视新增杜邦分析（ROE = 净利率 × 资产周转率 × 权益乘数）
  - MD&A 文本硬截断 3000 字，防止超出 Token 限制
  - 纯数值模式 Token 消耗：约 3000~4000 tokens
  - 增强模式 Token 消耗：约 5000~6000 tokens
  - 向下兼容：generate_ai_analysis(analysis) 签名不变，新增可选参数 mda_text
"""

from __future__ import annotations

import json
import logging
import math
import time
from typing import Any

import requests

from config import settings

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Prompt 模板（严格按 Task 4 要求）
# ---------------------------------------------------------------------------

SYSTEM_PROMPT = """你是一位拥有 20 年从业经验的 A 股首席分析师，擅长"财务数据验证"与"管理层言论分析"相结合的价值投资分析。

你的核心原则：
1. 【严禁编造】仅基于用户提供的数据进行分析，绝不自行补充或编造任何数字
2. 【异常必析】发现数据异常（如负增长、现金流背离、杠杆过高）必须重点解释可能原因
3. 【专业客观】语气专业，直接给出明确判断，拒绝模棱两可的表述
4. 【格式固定】严格按照指定的 Markdown 输出框架输出，不得增删章节
5. 【关键加粗】所有关键数据必须使用 **加粗** 显示"""

# ── 纯数值模式 Prompt（无 MD&A，约 3000~4000 tokens）──────────────────────
USER_PROMPT_TEMPLATE = """请基于以下财务分析数据，以资深 A 股首席分析师的视角撰写深度财报解读。

## 公司信息
{company_info}

## 财务指标数据（已计算完毕，请直接解读，严禁编造额外数字）
```json
{analysis_json}
```

## 输出要求
请严格按照以下 4 个章节的 Markdown 格式输出，不得增删章节：

### 【核心结论】
用 1 句话精准概括该公司当前财务状态（必须包含：成长性评价 + 盈利质量评价 + 最主要风险点，并给出评级：强烈推荐/推荐/中性/谨慎/回避）。

### 【定量透视】
- **营收与净利润匹配度**：分析营收/净利润 CAGR 是否匹配，判断增长质量（有机增长 vs 成本压缩 vs 一次性收益）
- **ROE 杜邦拆解**：基于数据中的净利率、资产负债率，推导 ROE 驱动因素（净利率驱动 / 杠杆驱动 / 周转率驱动），判断 ROE 可持续性
- **现金流健康度**：分析经营现金流/净利润比值趋势，判断利润含金量，是否存在"纸面利润"风险

### 【风险预警】
列出 3 个最核心的风险点，每条格式如下：
• **[风险名称]**（数据支撑：引用具体数值）—— 可能造成的影响

### 【投资建议】
**评级：[强烈推荐 / 推荐 / 中性 / 谨慎 / 回避]**（五选一，必须明确）
给出评级的核心逻辑（2~3 句），并注明：
- 若评级积极：关键催化剂是什么
- 若评级谨慎：需要跟踪的核心指标变化"""

# ── 增强模式 Prompt（含 MD&A，约 5000~6000 tokens）─────────────────────────
USER_PROMPT_TEMPLATE_WITH_MDA = """请基于以下财务分析数据和管理层讨论文本，以资深 A 股首席分析师的视角撰写深度财报解读。

## 公司信息
{company_info}

## 财务指标数据（已计算完毕，请直接解读，严禁编造额外数字）
```json
{analysis_json}
```

## 管理层讨论与分析（MD&A）摘录
（以下内容来自年报原文，请结合财务数据进行交叉验证）
```
{mda_text}
```

## 输出要求
请严格按照以下 5 个章节的 Markdown 格式输出，不得增删章节：

### 【核心结论】
用 1 句话精准概括该公司当前财务状态（必须包含：成长性评价 + 盈利质量评价 + 最主要风险点，并给出评级：强烈推荐/推荐/中性/谨慎/回避）。

### 【定量透视】
- **营收与净利润匹配度**：分析营收/净利润 CAGR 是否匹配，判断增长质量
- **ROE 杜邦拆解**：推导 ROE 驱动因素（净利率驱动 / 杠杆驱动 / 周转率驱动），判断 ROE 可持续性
- **现金流健康度**：分析利润含金量趋势，是否存在"纸面利润"风险

### 【定性洞察】
基于 MD&A 文本（需与财务数据交叉验证，发现言行不一需指出）：
- 管理层阐述的核心战略方向与未来增长点
- 管理层承认的主要挑战与应对措施
- 管理层表述与财务数据的一致性评估（言行一致 or 存在落差？）

### 【风险预警】
列出 3 个最核心的风险点（结合定量数据 + MD&A 文本），每条格式如下：
• **[风险名称]**（数据/文本支撑）—— 可能造成的影响

### 【投资建议】
**评级：[强烈推荐 / 推荐 / 中性 / 谨慎 / 回避]**（五选一，必须明确）
给出评级的核心逻辑（2~3 句），并注明：
- 若评级积极：关键催化剂是什么
- 若评级谨慎：需要跟踪的核心指标变化"""


# ---------------------------------------------------------------------------
# 数据格式化（传给 AI 的 JSON 摘要）
# ---------------------------------------------------------------------------

def _fmt(v: Any, unit: str = "", default: str = "数据缺失") -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return default
    return f"{v}{unit}"


def _calc_dupont(prof: dict[str, Any], sol: dict[str, Any]) -> dict[str, Any]:
    """
    杜邦分析：ROE = 净利率 × 资产周转率 × 权益乘数
    资产周转率 = 1 / (资产负债率相关推导，用近似值)
    权益乘数   = 1 / (1 - 资产负债率)
    注：资产周转率需要营收/总资产，这里仅输出已知部分，供 AI 推导
    """
    dupont: dict[str, Any] = {}
    roe = prof.get("roe_latest")
    nm  = prof.get("net_margin_latest")   # 净利率 %
    dr  = sol.get("debt_ratio_latest")    # 资产负债率 %

    if _is_valid_num(dr):
        dr_ratio = float(dr) / 100.0
        equity_multiplier = 1.0 / (1.0 - dr_ratio) if dr_ratio < 1.0 else float("nan")
        dupont["权益乘数"] = round(equity_multiplier, 2) if not math.isnan(equity_multiplier) else "N/A"
    else:
        dupont["权益乘数"] = "N/A"

    dupont["最新净利率"]     = _fmt(nm, "%")
    dupont["最新ROE"]        = _fmt(roe, "%")
    dupont["分析提示"]       = (
        "ROE = 净利率 × 资产周转率 × 权益乘数。"
        "请结合净利率和权益乘数判断 ROE 的驱动来源：净利率高=盈利驱动，权益乘数高=杠杆驱动，"
        "二者均低时需检查资产周转率（营收/总资产）。"
    )
    return dupont


def _is_valid_num(v: Any) -> bool:
    if v is None:
        return False
    try:
        return not math.isnan(float(v))
    except (TypeError, ValueError):
        return False


def _format_analysis_for_ai(analysis: dict[str, Any]) -> str:
    """将完整分析结果格式化为 AI 易于理解的摘要 JSON（第二阶段升级：含杜邦分析）。"""
    growth = analysis.get("growth", {})
    pq     = analysis.get("profit_quality", {})
    prof   = analysis.get("profitability", {})
    sol    = analysis.get("solvency", {})
    eff    = analysis.get("efficiency", {})
    risk   = analysis.get("risk_signals", {})

    summary = {
        "报告期": analysis.get("report_dates", []),
        "成长性": {
            "营收3年CAGR":          _fmt(growth.get("revenue_cagr"), "%"),
            "净利润3年CAGR":        _fmt(growth.get("net_profit_cagr"), "%"),
            "最新年营收同比增速":   _fmt(growth.get("revenue_yoy"), "%"),
            "最新年净利润同比增速": _fmt(growth.get("net_profit_yoy"), "%"),
            "成长评级":             growth.get("growth_grade", "N/A"),
        },
        "盈利质量": {
            "经营现金流/净利润_历年": pq.get("cashflow_to_profit_ratios", []),
            "均值":                   _fmt(pq.get("cashflow_to_profit_avg")),
            "质量评级":               pq.get("profit_quality_grade", "N/A"),
            "说明":                   ">1 健康，<0.5 存在利润虚增嫌疑",
        },
        "盈利能力": {
            "ROE_历年":      prof.get("roe_list", []),
            "最新ROE":       _fmt(prof.get("roe_latest"), "%"),
            "ROE评级":       prof.get("roe_grade", "N/A"),
            "毛利率_历年":   prof.get("gross_margin_list", []),
            "净利率_历年":   prof.get("net_margin_list", []),
        },
        "杜邦分析": _calc_dupont(prof, sol),
        "偿债能力": {
            "资产负债率_历年": sol.get("debt_ratio_list", []),
            "最新资产负债率":  _fmt(sol.get("debt_ratio_latest"), "%"),
            "最新流动比率":    _fmt(sol.get("current_ratio_latest")),
            "偿债评级":        sol.get("solvency_grade", "N/A"),
        },
        "运营效率": {
            "应收账款周转天数_历年": eff.get("ar_turnover_days_list", []),
            "存货周转天数_历年":     eff.get("inv_turnover_days_list", []),
            "效率预警":              eff.get("efficiency_warnings", []) or ["无异常"],
        },
        "风险信号": {
            "具体风险点":   risk.get("risk_signals", []) or ["未发现明显风险信号"],
            "商誉占总资产比": _fmt(risk.get("goodwill_ratio"), "%")
                              if "goodwill_ratio" in risk else "数据暂缺",
            "风险级别":     risk.get("risk_level", "正常"),
        },
    }
    return json.dumps(summary, ensure_ascii=False, indent=2)


def _format_company_info(analysis: dict[str, Any]) -> str:
    info = analysis.get("stock_info", {})
    return "\n".join([
        f"股票代码：{info.get('symbol', 'N/A')}",
        f"公司名称：{info.get('name', 'N/A')}",
        f"所属行业：{info.get('industry', 'N/A')}",
        f"分析报告期：{', '.join(analysis.get('report_dates', []))}",
    ])


# ---------------------------------------------------------------------------
# LLM 调用：通用 OpenAI 兼容接口
# ---------------------------------------------------------------------------

def _call_openai_compatible(
    base_url: str,
    api_key: str,
    model: str,
    user_prompt: str,
    provider_name: str,
) -> str | None:
    """调用兼容 OpenAI 格式的 LLM API（火山引擎/百炼均支持）。"""
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_prompt},
        ],
        "temperature": settings.AI_TEMPERATURE,
        "max_tokens":  settings.AI_MAX_TOKENS,
    }

    for attempt in range(1, settings.AI_RETRY + 1):
        try:
            logger.info("[%s] 调用 LLM（第 %d 次）...", provider_name, attempt)
            resp = requests.post(url, json=payload, headers=headers,
                                 timeout=settings.AI_TIMEOUT)
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            logger.info("[%s] LLM 响应成功，字符数: %d", provider_name, len(content))
            return content
        except requests.exceptions.ConnectionError as e:
            logger.warning("[%s] 连接失败: %s", provider_name, e)
            return None
        except requests.exceptions.Timeout:
            logger.warning("[%s] 超时（第 %d 次）", provider_name, attempt)
            if attempt < settings.AI_RETRY:
                time.sleep(3)
        except requests.exceptions.HTTPError as e:
            status = e.response.status_code if e.response is not None else "?"
            body   = e.response.text[:300] if e.response is not None else ""
            logger.error("[%s] HTTP %s 错误: %s", provider_name, status, body)
            # 4xx 错误（API Key 错误/余额不足）不重试
            if e.response is not None and 400 <= e.response.status_code < 500:
                return None
        except Exception as e:
            logger.error("[%s] 未知错误: %s", provider_name, e)
            return None
    return None


def _call_volcengine(user_prompt: str) -> str | None:
    """调用火山引擎（豆包）API。"""
    if not settings.VOLCENGINE_API_KEY:
        return None
    return _call_openai_compatible(
        base_url=settings.VOLCENGINE_BASE_URL,
        api_key=settings.VOLCENGINE_API_KEY,
        model=settings.VOLCENGINE_MODEL,
        user_prompt=user_prompt,
        provider_name="火山引擎",
    )


def _call_dashscope(user_prompt: str) -> str | None:
    """调用阿里云百炼（通义千问）API。"""
    if not settings.DASHSCOPE_API_KEY:
        return None
    return _call_openai_compatible(
        base_url=settings.DASHSCOPE_BASE_URL,
        api_key=settings.DASHSCOPE_API_KEY,
        model=settings.DASHSCOPE_MODEL,
        user_prompt=user_prompt,
        provider_name="阿里云百炼",
    )


def _call_workbuddy(user_prompt: str) -> str | None:
    """调用 WorkBuddy 本地 API（备用）。"""
    payload = {
        "model": settings.WORKBUDDY_MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",   "content": user_prompt},
        ],
        "temperature": settings.AI_TEMPERATURE,
        "max_tokens":  settings.AI_MAX_TOKENS,
    }
    for attempt in range(1, settings.AI_RETRY + 1):
        try:
            logger.info("[WorkBuddy] 调用本地 API（第 %d 次）...", attempt)
            resp = requests.post(settings.WORKBUDDY_API_URL, json=payload,
                                 timeout=settings.WORKBUDDY_TIMEOUT,
                                 headers={"Content-Type": "application/json"})
            resp.raise_for_status()
            data = resp.json()
            for key in ("choices", "content", "response", "text"):
                if key == "choices" and "choices" in data:
                    return data["choices"][0]["message"]["content"]
                if key in data:
                    return data[key]
            logger.warning("[WorkBuddy] 响应格式未知: %s", list(data.keys()))
            return None
        except requests.exceptions.ConnectionError:
            logger.warning("[WorkBuddy] localhost:8080 未运行，跳过")
            return None
        except requests.exceptions.Timeout:
            logger.warning("[WorkBuddy] 超时（第 %d 次）", attempt)
            if attempt < settings.AI_RETRY:
                time.sleep(2)
        except Exception as e:
            logger.error("[WorkBuddy] 错误: %s", e)
            return None
    return None


# ---------------------------------------------------------------------------
# 模板降级方案（Task 4 规定的五段式框架）
# ---------------------------------------------------------------------------

def _template_analysis(analysis: dict[str, Any]) -> str:
    """当所有 LLM 均不可用时，基于规则生成五段式报告框架。"""
    stock_info = analysis.get("stock_info", {})
    growth = analysis.get("growth", {})
    pq     = analysis.get("profit_quality", {})
    prof   = analysis.get("profitability", {})
    sol    = analysis.get("solvency", {})
    risk   = analysis.get("risk_signals", {})
    name   = stock_info.get("name", "该公司")
    years  = len(analysis.get("report_dates", []))

    rev_cagr   = growth.get("revenue_cagr",   float("nan"))
    np_cagr    = growth.get("net_profit_cagr", float("nan"))
    rev_yoy    = growth.get("revenue_yoy",     float("nan"))
    np_yoy     = growth.get("net_profit_yoy",  float("nan"))
    g_grade    = growth.get("growth_grade", "N/A")

    pq_avg     = pq.get("cashflow_to_profit_avg", float("nan"))
    pq_ratios  = pq.get("cashflow_to_profit_ratios", [])
    pq_grade   = pq.get("profit_quality_grade", "N/A")

    roe        = prof.get("roe_latest",         float("nan"))
    roe_list   = prof.get("roe_list", [])
    gm         = prof.get("gross_margin_latest", float("nan"))
    nm         = prof.get("net_margin_latest",   float("nan"))

    dr         = sol.get("debt_ratio_latest",   float("nan"))
    dr_list    = sol.get("debt_ratio_list", [])
    cr         = sol.get("current_ratio_latest", float("nan"))
    sol_grade  = sol.get("solvency_grade", "N/A")

    risk_sigs  = risk.get("risk_signals", [])
    risk_level = risk.get("risk_level", "正常")

    # ── 核心结论 ──────────────────────────────────────────────────
    core = (
        f"{name}近{years}年营收CAGR {_fmt(rev_cagr,'%')}（{g_grade}），"
        f"ROE {_fmt(roe,'%')}（{'优秀' if not math.isnan(roe) and roe>=15 else '待提升'}），"
        f"盈利质量{'高' if not math.isnan(pq_avg) and pq_avg>=1 else '需关注'}；"
        f"主要风险：{risk_sigs[0] if risk_sigs else '暂无明显风险信号'}。"
    )

    # ── 营收趋势 ──────────────────────────────────────────────────
    trend = (
        f"近{years}年营收CAGR为 **{_fmt(rev_cagr,'%')}**，"
        f"净利润CAGR为 **{_fmt(np_cagr,'%')}**，成长评级：**{g_grade}**。\n\n"
        f"最新年营收同比 {_fmt(rev_yoy,'%')}，净利润同比 {_fmt(np_yoy,'%')}。"
    )
    if not math.isnan(np_cagr) and not math.isnan(rev_cagr):
        if np_cagr > rev_cagr + 5:
            trend += "\n\n> 净利润增速显著高于营收增速，可能来自费用管控改善或一次性收益，建议核查非经常性损益。"
        elif np_cagr < rev_cagr - 10:
            trend += "\n\n> 净利润增速明显落后于营收，盈利质量值得关注，可能面临成本压力或摊销增加。"

    # ── 利润质量 ──────────────────────────────────────────────────
    pq_text = (
        f"近{years}年净利润含金量（经营性现金流/净利润）为：{pq_ratios}，均值 **{_fmt(pq_avg)}**。\n\n"
        f"评级：**{pq_grade}**。"
    )
    if not math.isnan(pq_avg):
        if pq_avg >= 1:
            pq_text += "\n\n> 含金量均值 ≥ 1，利润有充足真实现金流支撑，财务造假风险低。"
        elif pq_avg >= 0.5:
            pq_text += "\n\n> 含金量均值在 0.5~1 之间，利润质量尚可但需跟踪现金流变化。"
        else:
            pq_text += "\n\n> ⚠️ 含金量均值 < 0.5，存在\"纸面利润\"风险，建议重点核查应收账款和收入确认政策。"

    # ── 主要风险 ──────────────────────────────────────────────────
    risks = list(risk_sigs) if risk_sigs else []
    # 自动补充偿债风险
    if not math.isnan(dr) and dr > 70 and not any("负债" in r for r in risks):
        risks.append(f"资产负债率偏高（{_fmt(dr,'%')}），需关注再融资压力及利率敏感性")
    # 自动补充流动性风险
    if not math.isnan(cr) and cr < 1 and not any("流动" in r for r in risks):
        risks.append(f"流动比率低于 1（当前 {_fmt(cr)}），短期偿债能力存在压力")
    # 自动补充成长风险
    if not math.isnan(rev_yoy) and rev_yoy < 0 and not any("营收" in r for r in risks):
        risks.append(f"最新年营收同比负增长（{_fmt(rev_yoy,'%')}），需关注业务基本面变化")
    # 确保至少 3 条
    while len(risks) < 3:
        risks.append("宏观经济及行业政策变化带来的系统性风险（定量数据暂无）")

    risk_lines = "\n".join(f"• {r}" for r in risks[:3])

    # ── 投资建议 ──────────────────────────────────────────────────
    score = 0
    if not math.isnan(rev_cagr):
        score += 2 if rev_cagr >= 15 else (1 if rev_cagr >= 5 else 0)
    if not math.isnan(roe):
        score += 2 if roe >= 15 else (1 if roe >= 10 else 0)
    if not math.isnan(pq_avg):
        score += 2 if pq_avg >= 1 else (1 if pq_avg >= 0.5 else 0)
    if risk_level == "高风险":
        score -= 3
    elif risk_level == "需关注":
        score -= 1

    if score >= 5:
        rating = "谨慎推荐"
        reason = (f"公司成长性（营收CAGR {_fmt(rev_cagr,'%')}）与盈利质量（含金量均值 {_fmt(pq_avg)}）表现良好，"
                  f"但需持续关注{risks[0][:20] if risks else '财务风险'}。")
    elif score >= 3:
        rating = "观望"
        reason = "公司基本面稳健，但尚无足够亮点支撑积极评级，建议等待更多季报数据验证。"
    else:
        rating = "回避"
        reason = "公司存在较大财务风险或成长动能不足，当前风险收益比不理想，建议观察改善信号后再评估。"

    return f"""### 【核心结论】
{core}

### 【营收趋势】
{trend}

### 【利润质量】
{pq_text}

### 【主要风险】
{risk_lines}

### 【投资建议】
**评级：{rating}**

{reason}

> ⚠️ 注：本报告由规则模板自动生成（LLM 接口不可用），分析深度有限，仅供参考，不构成投资建议。
> 配置 LLM API Key 后可获得更专业的 AI 深度解读（参见 .env.example）。"""


# ---------------------------------------------------------------------------
# 主入口：按优先级链调用 LLM
# ---------------------------------------------------------------------------

def generate_ai_analysis(
    analysis: dict[str, Any],
    mda_text: str | None = None,
) -> tuple[str, str]:
    """生成 AI 财务分析文本（第二阶段升级：支持 MD&A 输入）。

    调用优先级：
      火山引擎 → 阿里云百炼 → WorkBuddy → 模板降级

    Args:
        analysis:  run_full_analysis 返回的完整分析字典
        mda_text:  可选，管理层讨论与分析文本（来自 PDF 解析）
                   提供时使用增强版 Prompt（5段式含定性洞察）
                   不提供时使用纯数值 Prompt（4段式）

    Returns:
        (analysis_text, source)
        source: volcengine / dashscope / workbuddy / template
    """
    company_info  = _format_company_info(analysis)
    analysis_json = _format_analysis_for_ai(analysis)

    # MD&A 文本硬截断（防超 Token）
    mda_clean: str | None = None
    if mda_text and isinstance(mda_text, str) and len(mda_text.strip()) > 50:
        mda_clean = mda_text.strip()[:3000]

    # 选择 Prompt 模板
    if mda_clean:
        user_prompt = USER_PROMPT_TEMPLATE_WITH_MDA.format(
            company_info=company_info,
            analysis_json=analysis_json,
            mda_text=mda_clean,
        )
        logger.info("使用增强版 Prompt（含 MD&A，长度 %d 字）", len(mda_clean))
    else:
        user_prompt = USER_PROMPT_TEMPLATE.format(
            company_info=company_info,
            analysis_json=analysis_json,
        )
        logger.info("使用纯数值 Prompt（无 MD&A）")

    provider = settings.LLM_PROVIDER.lower()

    # ── 明确指定某个提供商 ─────────────────────────────────────
    if provider == "volcengine":
        result = _call_volcengine(user_prompt)
        if result:
            return result, "volcengine"
        logger.warning("火山引擎调用失败，降级为模板方案")
        return _template_analysis(analysis), "template"

    if provider == "dashscope":
        result = _call_dashscope(user_prompt)
        if result:
            return result, "dashscope"
        logger.warning("阿里云百炼调用失败，降级为模板方案")
        return _template_analysis(analysis), "template"

    if provider == "workbuddy":
        result = _call_workbuddy(user_prompt)
        if result:
            return result, "workbuddy"
        logger.warning("WorkBuddy API 不可用，降级为模板方案")
        return _template_analysis(analysis), "template"

    # ── auto 模式：按优先级探测 ────────────────────────────────
    logger.info("LLM_PROVIDER=auto，按优先级探测可用接口...")

    if settings.VOLCENGINE_API_KEY:
        logger.info("检测到火山引擎 API Key，尝试调用...")
        result = _call_volcengine(user_prompt)
        if result:
            return result, "volcengine"

    if settings.DASHSCOPE_API_KEY:
        logger.info("检测到阿里云百炼 API Key，尝试调用...")
        result = _call_dashscope(user_prompt)
        if result:
            return result, "dashscope"

    logger.info("尝试 WorkBuddy 本地 API...")
    result = _call_workbuddy(user_prompt)
    if result:
        return result, "workbuddy"

    logger.info("所有 LLM 接口不可用，使用规则模板降级方案")
    return _template_analysis(analysis), "template"
