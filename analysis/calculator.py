"""
财务分析引擎 - Task 3
纯 Python/Pandas 计算六维度财务指标，不依赖 AI，确保数值准确。

六个分析维度：
1. 成长性分析 (Growth)
2. 盈利质量分析 (Profit Quality)
3. 盈利能力分析 (Profitability)
4. 偿债能力分析 (Solvency)
5. 运营效率分析 (Efficiency)
6. 风险信号分析 (Risk Signals)
"""

from __future__ import annotations

import logging
import math
from typing import Any

import pandas as pd
import numpy as np

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def _safe_div(numerator: float, denominator: float, default: float = float("nan")) -> float:
    """安全除法，避免零除错误。"""
    if denominator is None or denominator == 0 or math.isnan(float(denominator)):
        return default
    return numerator / denominator


def _cagr(start: float, end: float, years: int) -> float:
    """复合年增长率 (CAGR)。
    
    Args:
        start: 起始值
        end: 终止值  
        years: 年数
        
    Returns:
        CAGR 百分比值（如 15.3 表示 15.3%）
    """
    if start <= 0 or end <= 0 or years <= 0:
        return float("nan")
    return (math.pow(end / start, 1.0 / years) - 1) * 100


def _pct_change(current: float, previous: float) -> float:
    """同比变化率（百分比）。"""
    if previous == 0 or math.isnan(previous) or math.isnan(current):
        return float("nan")
    return (current - previous) / abs(previous) * 100


def _val(series: pd.Series, idx: int, default: float = float("nan")) -> float:
    """安全取 Series 某行的值。"""
    try:
        v = series.iloc[idx]
        if v is None or (isinstance(v, float) and math.isnan(v)):
            return default
        return float(v)
    except (IndexError, TypeError, ValueError):
        return default


# ---------------------------------------------------------------------------
# 1. 成长性分析
# ---------------------------------------------------------------------------

def analyze_growth(income: pd.DataFrame) -> dict[str, Any]:
    """分析营收和净利润的成长性。
    
    Args:
        income: 利润表 DataFrame，包含 report_date / revenue / net_profit
        
    Returns:
        成长性指标字典
    """
    result: dict[str, Any] = {}
    n = len(income)

    if n < 2:
        logger.warning("成长性分析：数据不足 2 年，跳过计算")
        return result

    rev = income["revenue"] if "revenue" in income.columns else pd.Series(dtype=float)
    npl = income["net_profit"] if "net_profit" in income.columns else pd.Series(dtype=float)

    # CAGR（以最新一期为终点，最早一期为起点）
    years = n - 1
    if len(rev) >= 2:
        result["revenue_cagr"] = round(_cagr(_val(rev, n - 1), _val(rev, 0), years), 2)
    if len(npl) >= 2:
        result["net_profit_cagr"] = round(_cagr(_val(npl, n - 1), _val(npl, 0), years), 2)

    # 最近一年同比增速
    if len(rev) >= 2:
        result["revenue_yoy"] = round(_pct_change(_val(rev, 0), _val(rev, 1)), 2)
    if len(npl) >= 2:
        result["net_profit_yoy"] = round(_pct_change(_val(npl, 0), _val(npl, 1)), 2)

    # 评级
    cagr = result.get("revenue_cagr", float("nan"))
    if not math.isnan(cagr):
        if cagr >= 15:
            result["growth_grade"] = "优秀"
        elif cagr >= 5:
            result["growth_grade"] = "稳健"
        elif cagr >= 0:
            result["growth_grade"] = "低速"
        else:
            result["growth_grade"] = "衰退"

    logger.debug("成长性分析完成: %s", result)
    return result


# ---------------------------------------------------------------------------
# 2. 盈利质量分析
# ---------------------------------------------------------------------------

def analyze_profit_quality(income: pd.DataFrame, cashflow: pd.DataFrame) -> dict[str, Any]:
    """分析净利润含金量（经营性现金流 / 净利润）。
    
    Args:
        income: 利润表
        cashflow: 现金流量表，包含 operating_cashflow
        
    Returns:
        盈利质量指标字典
    """
    result: dict[str, Any] = {}

    if income.empty or cashflow.empty:
        return result

    # 对齐报告期
    merged = pd.merge(
        income[["report_date", "net_profit"]].dropna(),
        cashflow[["report_date", "operating_cashflow"]].dropna(),
        on="report_date",
        how="inner",
    )

    if merged.empty:
        logger.warning("盈利质量分析：利润表与现金流量表无法对齐")
        return result

    ratios = []
    for _, row in merged.iterrows():
        np_ = float(row["net_profit"])
        ocf = float(row["operating_cashflow"])
        ratios.append(_safe_div(ocf, np_))

    result["cashflow_to_profit_ratios"] = [round(r, 3) for r in ratios]
    result["cashflow_to_profit_avg"] = round(float(np.nanmean(ratios)), 3) if ratios else float("nan")

    avg = result["cashflow_to_profit_avg"]
    if not math.isnan(avg):
        if avg >= 1.0:
            result["profit_quality_grade"] = "高质量"
        elif avg >= 0.5:
            result["profit_quality_grade"] = "一般"
        else:
            result["profit_quality_grade"] = "预警"

    logger.debug("盈利质量分析完成: %s", result)
    return result


# ---------------------------------------------------------------------------
# 3. 盈利能力分析
# ---------------------------------------------------------------------------

def analyze_profitability(income: pd.DataFrame, indicators: pd.DataFrame) -> dict[str, Any]:
    """分析 ROE、毛利率、净利率。
    
    Args:
        income: 利润表（含 revenue / net_profit / cost_of_goods）
        indicators: 关键财务指标（含 roe）
        
    Returns:
        盈利能力指标字典
    """
    result: dict[str, Any] = {}

    # ROE（来自财务指标接口）
    if not indicators.empty and "roe" in indicators.columns:
        roe_vals = indicators["roe"].dropna().head(3).tolist()
        result["roe_list"] = [round(float(v), 2) for v in roe_vals]
        result["roe_latest"] = result["roe_list"][0] if result["roe_list"] else float("nan")

        roe = result["roe_latest"]
        if not math.isnan(roe):
            if roe >= 15:
                result["roe_grade"] = "优秀"
            elif roe >= 10:
                result["roe_grade"] = "良好"
            elif roe >= 5:
                result["roe_grade"] = "一般"
            else:
                result["roe_grade"] = "偏低"

    # 毛利率（从利润表计算）
    if "revenue" in income.columns and "cost_of_goods" in income.columns:
        gross_margins = []
        for _, row in income.iterrows():
            rev = float(row.get("revenue", float("nan")))
            cog = float(row.get("cost_of_goods", float("nan")))
            gm = _safe_div(rev - cog, rev)
            gross_margins.append(round(gm * 100, 2) if not math.isnan(gm) else float("nan"))
        result["gross_margin_list"] = gross_margins
        result["gross_margin_latest"] = gross_margins[0] if gross_margins else float("nan")

    # 净利率
    if "revenue" in income.columns and "net_profit" in income.columns:
        net_margins = []
        for _, row in income.iterrows():
            rev = float(row.get("revenue", float("nan")))
            np_ = float(row.get("net_profit", float("nan")))
            nm = _safe_div(np_, rev)
            net_margins.append(round(nm * 100, 2) if not math.isnan(nm) else float("nan"))
        result["net_margin_list"] = net_margins
        result["net_margin_latest"] = net_margins[0] if net_margins else float("nan")

    logger.debug("盈利能力分析完成: %s", result)
    return result


# ---------------------------------------------------------------------------
# 4. 偿债能力分析
# ---------------------------------------------------------------------------

def analyze_solvency(balance: pd.DataFrame, indicators: pd.DataFrame) -> dict[str, Any]:
    """分析资产负债率、流动比率。
    
    Args:
        balance: 资产负债表
        indicators: 关键财务指标（含 debt_ratio / current_ratio）
        
    Returns:
        偿债能力指标字典
    """
    result: dict[str, Any] = {}

    # 优先用财务指标接口里的数据
    if not indicators.empty:
        if "debt_ratio" in indicators.columns:
            dr_vals = indicators["debt_ratio"].dropna().head(3).tolist()
            result["debt_ratio_list"] = [round(float(v), 2) for v in dr_vals]
            result["debt_ratio_latest"] = result["debt_ratio_list"][0] if result["debt_ratio_list"] else float("nan")

        if "current_ratio" in indicators.columns:
            cr_vals = indicators["current_ratio"].dropna().head(3).tolist()
            result["current_ratio_list"] = [round(float(v), 4) for v in cr_vals]
            result["current_ratio_latest"] = result["current_ratio_list"][0] if result["current_ratio_list"] else float("nan")

    # 如果财务指标没有，从资产负债表自己算
    if "debt_ratio_latest" not in result and not balance.empty:
        if "total_assets" in balance.columns and "total_liabilities" in balance.columns:
            dr_list = []
            for _, row in balance.iterrows():
                ta = float(row.get("total_assets", float("nan")))
                tl = float(row.get("total_liabilities", float("nan")))
                dr = _safe_div(tl, ta)
                dr_list.append(round(dr * 100, 2) if not math.isnan(dr) else float("nan"))
            result["debt_ratio_list"] = dr_list
            result["debt_ratio_latest"] = dr_list[0] if dr_list else float("nan")

    # 评级
    dr = result.get("debt_ratio_latest", float("nan"))
    if not math.isnan(dr):
        if dr < 40:
            result["solvency_grade"] = "安全"
        elif dr < 60:
            result["solvency_grade"] = "适中"
        elif dr < 80:
            result["solvency_grade"] = "偏高"
        else:
            result["solvency_grade"] = "高风险"

    logger.debug("偿债能力分析完成: %s", result)
    return result


# ---------------------------------------------------------------------------
# 5. 运营效率分析
# ---------------------------------------------------------------------------

def analyze_efficiency(indicators: pd.DataFrame) -> dict[str, Any]:
    """分析应收账款周转天数、存货周转天数。
    
    Args:
        indicators: 关键财务指标
        
    Returns:
        运营效率指标字典
    """
    result: dict[str, Any] = {}

    if indicators.empty:
        return result

    # 应收账款周转天数
    if "ar_turnover_days" in indicators.columns:
        ar_vals = indicators["ar_turnover_days"].dropna().head(3).tolist()
        result["ar_turnover_days_list"] = [round(float(v), 1) for v in ar_vals]
        result["ar_turnover_days_latest"] = result["ar_turnover_days_list"][0] if result["ar_turnover_days_list"] else float("nan")
        # 同比变化
        if len(result["ar_turnover_days_list"]) >= 2:
            delta = result["ar_turnover_days_list"][0] - result["ar_turnover_days_list"][1]
            result["ar_turnover_days_yoy_change"] = round(delta, 1)

    # 存货周转天数
    if "inv_turnover_days" in indicators.columns:
        inv_vals = indicators["inv_turnover_days"].dropna().head(3).tolist()
        result["inv_turnover_days_list"] = [round(float(v), 1) for v in inv_vals]
        result["inv_turnover_days_latest"] = result["inv_turnover_days_list"][0] if result["inv_turnover_days_list"] else float("nan")
        if len(result["inv_turnover_days_list"]) >= 2:
            delta = result["inv_turnover_days_list"][0] - result["inv_turnover_days_list"][1]
            result["inv_turnover_days_yoy_change"] = round(delta, 1)

    # 运营效率预警（周转天数同比恶化超过 20%）
    warnings = []
    for key, label in [("ar_turnover_days_yoy_change", "应收账款"), ("inv_turnover_days_yoy_change", "存货")]:
        if key in result and not math.isnan(result[key]):
            if result[key] > 0:  # 周转天数增加=变慢=恶化
                pct = abs(result[key]) / (result.get(key.replace("_yoy_change", "_latest"), 1) or 1) * 100
                if pct > 20:
                    warnings.append(f"{label}周转天数同比恶化 {result[key]:.1f} 天")
    result["efficiency_warnings"] = warnings

    logger.debug("运营效率分析完成: %s", result)
    return result


# ---------------------------------------------------------------------------
# 6. 风险信号分析
# ---------------------------------------------------------------------------

def analyze_risk_signals(balance: pd.DataFrame, indicators: pd.DataFrame) -> dict[str, Any]:
    """分析商誉占比、高质押等风险信号。
    
    Args:
        balance: 资产负债表（含 goodwill / total_assets）
        indicators: 关键财务指标（含 pledge_ratio）
        
    Returns:
        风险信号字典
    """
    result: dict[str, Any] = {}
    risk_signals: list[str] = []

    # 商誉占净资产比例
    if not balance.empty and "goodwill" in balance.columns and "total_assets" in balance.columns:
        row = balance.iloc[0]
        gw = float(row.get("goodwill", 0) or 0)
        ta = float(row.get("total_assets", float("nan")) or float("nan"))
        if not math.isnan(ta) and ta > 0 and gw > 0:
            gw_ratio = gw / ta * 100
            result["goodwill_ratio"] = round(gw_ratio, 2)
            if gw_ratio > 30:
                risk_signals.append(f"商誉占总资产比例高达 {gw_ratio:.1f}%，存在商誉减值风险")
            elif gw_ratio > 10:
                risk_signals.append(f"商誉占总资产比例 {gw_ratio:.1f}%，需关注商誉减值")

    # 股权质押比例
    if not indicators.empty and "pledge_ratio" in indicators.columns:
        pr_val = indicators["pledge_ratio"].dropna()
        if not pr_val.empty:
            pr = float(pr_val.iloc[0])
            result["pledge_ratio"] = round(pr, 2)
            if pr > 50:
                risk_signals.append(f"大股东质押比例高达 {pr:.1f}%，存在强制平仓风险")
            elif pr > 30:
                risk_signals.append(f"大股东质押比例 {pr:.1f}%，需关注流动性压力")

    # 净资产是否为负（资不抵债）
    if not balance.empty and "net_assets" in balance.columns:
        na = float(balance.iloc[0].get("net_assets", float("nan")) or float("nan"))
        if not math.isnan(na) and na < 0:
            risk_signals.append("⚠️ 净资产为负，公司资不抵债，高风险！")
            result["negative_net_assets"] = True

    result["risk_signals"] = risk_signals
    result["risk_level"] = "高风险" if len(risk_signals) >= 2 else ("需关注" if risk_signals else "正常")

    logger.debug("风险信号分析完成: %s", result)
    return result


# ---------------------------------------------------------------------------
# 汇总入口
# ---------------------------------------------------------------------------

def run_full_analysis(
    income: pd.DataFrame,
    balance: pd.DataFrame,
    cashflow: pd.DataFrame,
    indicators: pd.DataFrame,
    stock_info: dict,
) -> dict[str, Any]:
    """运行完整的六维度财务分析。
    
    Args:
        income: 利润表
        balance: 资产负债表
        cashflow: 现金流量表
        indicators: 关键财务指标
        stock_info: 股票基本信息（含 name / symbol 等）
        
    Returns:
        完整分析结果字典
    """
    logger.info("开始财务分析: %s (%s)", stock_info.get("name", ""), stock_info.get("symbol", ""))

    # 报告期列表（用于展示）
    report_dates: list[str] = []
    if not income.empty and "report_date" in income.columns:
        report_dates = [str(d.date()) for d in income["report_date"] if pd.notnull(d)]

    analysis: dict[str, Any] = {
        "stock_info": stock_info,
        "report_dates": report_dates,
        "growth": analyze_growth(income),
        "profit_quality": analyze_profit_quality(income, cashflow),
        "profitability": analyze_profitability(income, indicators),
        "solvency": analyze_solvency(balance, indicators),
        "efficiency": analyze_efficiency(indicators),
        "risk_signals": analyze_risk_signals(balance, indicators),
        # 原始数据（供报告使用）
        "raw": {
            "income": income.to_dict(orient="records") if not income.empty else [],
            "balance": balance.to_dict(orient="records") if not balance.empty else [],
            "cashflow": cashflow.to_dict(orient="records") if not cashflow.empty else [],
            "indicators": indicators.to_dict(orient="records") if not indicators.empty else [],
        },
    }

    logger.info("财务分析完成")
    return analysis
