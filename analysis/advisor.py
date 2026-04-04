"""
投资建议规则引擎 - 第三阶段 Task 1

基于六维度财务分析结果，通过预设规则（无需 AI）输出结构化投资建议。

输出结论标签：
  积极（★★★★）：ROE 优秀 + 成长性强 + 现金流健康
  稳健（★★★）：各项指标达标，风险可控
  中性（★★）：存在部分弱项，需持续跟踪
  谨慎（★）：多项关键指标亮红灯，建议谨慎

评分体系（满分 100 分）：
  成长性（25分）：营收CAGR / 净利润YoY
  盈利能力（30分）：ROE / 毛利率 / 净利率
  盈利质量（20分）：现金流/净利润比率
  偿债能力（15分）：资产负债率
  风险信号（-10分起扣）：每个重大风险信号扣分

"""

from __future__ import annotations

import logging
import math
from typing import Any

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def _safe_float(v: Any, default: float = float("nan")) -> float:
    """安全转 float，避免 None / nan 异常。"""
    try:
        f = float(v)
        return default if math.isnan(f) else f
    except (TypeError, ValueError):
        return default


def _is_valid(v: Any) -> bool:
    """判断数值是否有效（非 None、非 nan）。"""
    return v is not None and not (isinstance(v, float) and math.isnan(v))


# ---------------------------------------------------------------------------
# 各维度评分函数
# ---------------------------------------------------------------------------

def _score_growth(growth: dict) -> tuple[float, float, list[str]]:
    """
    成长性评分（满分 25 分）

    Returns:
        (score, max_score, reasons)
    """
    score = 0.0
    reasons: list[str] = []

    cagr = _safe_float(growth.get("revenue_cagr"))
    yoy  = _safe_float(growth.get("revenue_yoy"))
    np_cagr = _safe_float(growth.get("net_profit_cagr"))

    # 营收 CAGR（15分）
    if _is_valid(cagr):
        if cagr >= 20:
            score += 15; reasons.append(f"营收CAGR={cagr:.1f}%，高速增长")
        elif cagr >= 10:
            score += 12; reasons.append(f"营收CAGR={cagr:.1f}%，稳健增长")
        elif cagr >= 5:
            score += 8;  reasons.append(f"营收CAGR={cagr:.1f}%，低速增长")
        elif cagr >= 0:
            score += 4;  reasons.append(f"营收CAGR={cagr:.1f}%，增长停滞")
        else:
            score += 0;  reasons.append(f"营收CAGR={cagr:.1f}%，收入负增长")

    # 净利润 CAGR（10分）
    if _is_valid(np_cagr):
        if np_cagr >= 20:
            score += 10; reasons.append(f"净利润CAGR={np_cagr:.1f}%，利润高速扩张")
        elif np_cagr >= 10:
            score += 8;  reasons.append(f"净利润CAGR={np_cagr:.1f}%，利润稳健增长")
        elif np_cagr >= 0:
            score += 4;  reasons.append(f"净利润CAGR={np_cagr:.1f}%，利润低速增长")
        else:
            score += 0;  reasons.append(f"净利润CAGR={np_cagr:.1f}%，利润负增长")

    return score, 25.0, reasons


def _score_profitability(profitability: dict) -> tuple[float, float, list[str]]:
    """
    盈利能力评分（满分 30 分）
    """
    score = 0.0
    reasons: list[str] = []

    roe   = _safe_float(profitability.get("roe_latest"))
    gross = _safe_float(profitability.get("gross_margin_latest"))
    net   = _safe_float(profitability.get("net_margin_latest"))

    # ROE（15分）
    if _is_valid(roe):
        if roe >= 25:
            score += 15; reasons.append(f"ROE={roe:.1f}%，盈利能力极强")
        elif roe >= 15:
            score += 12; reasons.append(f"ROE={roe:.1f}%，盈利能力优秀")
        elif roe >= 10:
            score += 8;  reasons.append(f"ROE={roe:.1f}%，盈利能力良好")
        elif roe >= 5:
            score += 4;  reasons.append(f"ROE={roe:.1f}%，盈利能力一般")
        else:
            score += 0;  reasons.append(f"ROE={roe:.1f}%，盈利能力偏弱")

    # 毛利率（10分）
    if _is_valid(gross):
        if gross >= 50:
            score += 10; reasons.append(f"毛利率={gross:.1f}%，护城河宽广")
        elif gross >= 30:
            score += 7;  reasons.append(f"毛利率={gross:.1f}%，盈利空间较好")
        elif gross >= 15:
            score += 4;  reasons.append(f"毛利率={gross:.1f}%，盈利空间一般")
        else:
            score += 1;  reasons.append(f"毛利率={gross:.1f}%，低毛利行业")

    # 净利率（5分）
    if _is_valid(net):
        if net >= 20:
            score += 5; reasons.append(f"净利率={net:.1f}%，费用控制优秀")
        elif net >= 10:
            score += 3; reasons.append(f"净利率={net:.1f}%，费用控制良好")
        elif net >= 5:
            score += 1; reasons.append(f"净利率={net:.1f}%，净利率偏薄")
        else:
            score += 0; reasons.append(f"净利率={net:.1f}%，净利率极低")

    return score, 30.0, reasons


def _score_profit_quality(profit_quality: dict) -> tuple[float, float, list[str]]:
    """
    盈利质量评分（满分 20 分）
    """
    score = 0.0
    reasons: list[str] = []

    avg = _safe_float(profit_quality.get("cashflow_to_profit_avg"))

    if _is_valid(avg):
        if avg >= 1.2:
            score += 20; reasons.append(f"现金流/净利润={avg:.2f}，利润含金量极高")
        elif avg >= 1.0:
            score += 16; reasons.append(f"现金流/净利润={avg:.2f}，利润含金量高")
        elif avg >= 0.7:
            score += 10; reasons.append(f"现金流/净利润={avg:.2f}，利润含金量一般")
        elif avg >= 0.5:
            score += 5;  reasons.append(f"现金流/净利润={avg:.2f}，利润含金量偏低")
        else:
            score += 0;  reasons.append(f"现金流/净利润={avg:.2f}，利润含金量低，预警")

    return score, 20.0, reasons


def _score_solvency(solvency: dict) -> tuple[float, float, list[str]]:
    """
    偿债能力评分（满分 15 分）
    """
    score = 0.0
    reasons: list[str] = []

    dr = _safe_float(solvency.get("debt_ratio_latest"))
    cr = _safe_float(solvency.get("current_ratio_latest"))

    # 资产负债率（10分）
    if _is_valid(dr):
        if dr < 30:
            score += 10; reasons.append(f"负债率={dr:.1f}%，财务结构极稳健")
        elif dr < 50:
            score += 7;  reasons.append(f"负债率={dr:.1f}%，财务结构健康")
        elif dr < 65:
            score += 4;  reasons.append(f"负债率={dr:.1f}%，负债率适中")
        elif dr < 80:
            score += 1;  reasons.append(f"负债率={dr:.1f}%，负债率偏高，需关注")
        else:
            score += 0;  reasons.append(f"负债率={dr:.1f}%，负债率高，财务风险大")

    # 流动比率（5分）
    if _is_valid(cr):
        if cr >= 2.0:
            score += 5;  reasons.append(f"流动比率={cr:.2f}，短期偿债能力强")
        elif cr >= 1.5:
            score += 3;  reasons.append(f"流动比率={cr:.2f}，短期偿债能力良好")
        elif cr >= 1.0:
            score += 1;  reasons.append(f"流动比率={cr:.2f}，短期偿债能力一般")
        else:
            score += 0;  reasons.append(f"流动比率={cr:.2f}，短期偿债能力偏弱")

    return score, 15.0, reasons


def _score_risk(risk_signals: dict) -> tuple[float, list[str]]:
    """
    风险扣分（每个中级风险 -3 分，重大风险 -6 分，最多扣 -15 分）

    Returns:
        (penalty, risk_reasons)
    """
    signals: list[str] = risk_signals.get("risk_signals", [])
    level   = risk_signals.get("risk_level", "正常")

    penalty = 0.0
    risk_reasons: list[str] = []

    for sig in signals:
        # 高风险信号（商誉 > 30%、质押 > 50%、资不抵债）
        if any(k in sig for k in ["高达", "资不抵债", "⚠️"]):
            penalty += 6
        else:
            penalty += 3
        risk_reasons.append(sig)

    # 上限 15 分
    penalty = min(penalty, 15.0)

    return -penalty, risk_reasons


# ---------------------------------------------------------------------------
# 主入口：生成投资建议
# ---------------------------------------------------------------------------

def generate_advice(analysis: dict[str, Any]) -> dict[str, Any]:
    """
    基于六维度分析结果，通过规则引擎生成结构化投资建议。

    Args:
        analysis: run_full_analysis() 返回的完整分析字典

    Returns:
        投资建议字典，包含：
          conclusion    : str  结论标签（积极/稳健/中性/谨慎）
          stars         : str  星级（★★★★ ~ ★）
          score         : int  综合评分（0-100）
          score_detail  : dict 各维度得分明细
          positive_reasons : list[str]  加分项描述
          risk_flags    : list[str]     风险项描述
          badge_color   : str  建议标签背景颜色（用于 HTML 报告）
          badge_text_color: str 建议标签文字颜色
          summary       : str  一句话摘要
    """
    growth        = analysis.get("growth", {})
    profitability = analysis.get("profitability", {})
    profit_quality= analysis.get("profit_quality", {})
    solvency      = analysis.get("solvency", {})
    risk          = analysis.get("risk_signals", {})
    valuation     = analysis.get("valuation", {})
    stock_info    = analysis.get("stock_info", {})
    name          = stock_info.get("name", "该公司")

    # ── 各维度评分 ──────────────────────────────────────────────────────────
    g_score,  g_max,  g_reasons  = _score_growth(growth)
    p_score,  p_max,  p_reasons  = _score_profitability(profitability)
    pq_score, pq_max, pq_reasons = _score_profit_quality(profit_quality)
    s_score,  s_max,  s_reasons  = _score_solvency(solvency)
    r_penalty, r_flags           = _score_risk(risk)

    # ── 估值加成（-10 ~ +10 分，直接加到最终分）────────────────────────────
    val_bonus = 0
    val_reason = ""
    if valuation.get("fetch_success"):
        val_bonus = valuation.get("valuation_score", 0)
        pe_zone   = valuation.get("pe_zone", "")
        pe_pct    = valuation.get("pe_hist_pct")
        if pe_zone and pe_pct is not None:
            val_reason = f"PE历史分位={pe_pct:.1f}%，{pe_zone}"

    # ── 综合评分（将各维度映射到 100 分，再扣风险分，加估值分）───────────
    raw_max   = g_max + p_max + pq_max + s_max          # = 90
    raw_score = g_score + p_score + pq_score + s_score
    base_100  = (raw_score / raw_max * 100) if raw_max > 0 else 0
    final_score = max(0, min(100, round(base_100 + r_penalty + val_bonus)))

    # ── 结论标签 ────────────────────────────────────────────────────────────
    roe     = _safe_float(profitability.get("roe_latest"))
    rev_cagr= _safe_float(growth.get("revenue_cagr"))
    cf_avg  = _safe_float(profit_quality.get("cashflow_to_profit_avg"))
    dr      = _safe_float(solvency.get("debt_ratio_latest"))
    has_major_risk = any("资不抵债" in s or "高达" in s for s in risk.get("risk_signals", []))

    # 判断逻辑（参考原始需求：ROE>15% 且营收增长>10%为积极等）
    if has_major_risk or final_score < 40:
        conclusion = "谨慎"
        stars      = "★"
        badge_color      = "#FFF1F0"
        badge_text_color = "#CF1322"
    elif (
        _is_valid(roe) and roe >= 15
        and _is_valid(rev_cagr) and rev_cagr >= 10
        and (_is_valid(cf_avg) and cf_avg >= 0.8 or not _is_valid(cf_avg))
        and final_score >= 70
    ):
        conclusion = "积极"
        stars      = "★★★★"
        badge_color      = "#F6FFED"
        badge_text_color = "#389E0D"
    elif final_score >= 60:
        conclusion = "稳健"
        stars      = "★★★"
        badge_color      = "#E6F7FF"
        badge_text_color = "#096DD9"
    elif final_score >= 45:
        conclusion = "中性"
        stars      = "★★"
        badge_color      = "#FFFBE6"
        badge_text_color = "#D46B08"
    else:
        conclusion = "谨慎"
        stars      = "★"
        badge_color      = "#FFF1F0"
        badge_text_color = "#CF1322"

    # ── 汇总正面理由 ────────────────────────────────────────────────────────
    positive_reasons: list[str] = []
    for reasons in [g_reasons, p_reasons, pq_reasons, s_reasons]:
        # 只保留得分较高的正面描述（不含负面词汇的条目）
        for r in reasons:
            neg_kw = ["负增长", "停滞", "偏低", "偏弱", "偏高", "极低", "极薄", "低速", "一般", "低毛利"]
            if not any(k in r for k in neg_kw):
                positive_reasons.append(r)

    # 估值理由加入正面描述
    if val_reason and val_bonus > 0:
        positive_reasons.append(f"估值{val_reason}，具备吸引力")

    # ── 一句话摘要 ──────────────────────────────────────────────────────────
    if conclusion == "积极":
        summary = f"{name}盈利能力强劲，成长持续，现金流健康，综合评分 {final_score} 分，建议积极关注。"
    elif conclusion == "稳健":
        summary = f"{name}各项指标良好，风险可控，综合评分 {final_score} 分，适合稳健持有。"
    elif conclusion == "中性":
        summary = f"{name}部分指标存在弱项，综合评分 {final_score} 分，建议持续跟踪观察。"
    else:
        summary = f"{name}存在多项风险指标，综合评分 {final_score} 分，建议谨慎对待。"

    result: dict[str, Any] = {
        "conclusion":       conclusion,
        "stars":            stars,
        "score":            final_score,
        "score_detail": {
            "成长性":   {"score": round(g_score),  "max": int(g_max)},
            "盈利能力": {"score": round(p_score),  "max": int(p_max)},
            "盈利质量": {"score": round(pq_score), "max": int(pq_max)},
            "偿债能力": {"score": round(s_score),  "max": int(s_max)},
            "风险扣分": {"score": round(r_penalty),"max": 0},
            "估值加成": {"score": round(val_bonus), "max": 10},
        },
        "positive_reasons": positive_reasons,
        "risk_flags":       r_flags,
        "badge_color":      badge_color,
        "badge_text_color": badge_text_color,
        "summary":          summary,
    }

    logger.info(
        "投资建议生成完成：%s %s，综合评分 %d 分",
        conclusion, stars, final_score
    )
    return result
