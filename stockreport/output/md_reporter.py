"""
Markdown 报告生成器 - 第三阶段 Task 2

将财务分析结果生成标准 Markdown 格式报告，支持：
  - 核心指标速览表格
  - 六维度结构化分析
  - 投资建议评分卡
  - AI 深度解读
  - 风险提示

用法（独立调用）：
  from output.md_reporter import generate_md_report, save_md_report

报告通过 main.py 的 --format 参数控制：
  python main.py 600519 --format md      # 只生成 Markdown
  python main.py 600519 --format html    # 只生成 HTML（默认）
  python main.py 600519 --format all     # 同时生成两种格式
"""

from __future__ import annotations

import logging
import math
import os
import re
from datetime import datetime
from typing import Any

from config.settings import REPORTS_DIR, COMPANY_NAME_MAX_LEN

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 格式化工具（与 reporter.py 保持一致）
# ---------------------------------------------------------------------------

def _fmt_number(v: Any, unit: str = "亿元", decimals: int = 2, divide: float = 1e8) -> str:
    if v is None or (isinstance(v, float) and math.isnan(float(v))):
        return "N/A"
    try:
        num = float(v) / divide
        return f"{num:.{decimals}f} {unit}"
    except (TypeError, ValueError):
        return "N/A"


def _fmt_pct(v: Any, decimals: int = 2) -> str:
    if v is None or (isinstance(v, float) and math.isnan(float(v))):
        return "N/A"
    return f"{float(v):.{decimals}f}%"


def _fmt_ratio(v: Any, decimals: int = 3) -> str:
    if v is None or (isinstance(v, float) and math.isnan(float(v))):
        return "N/A"
    return f"{float(v):.{decimals}f}"


def _is_valid(v: Any) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(float(v)))


# ---------------------------------------------------------------------------
# Markdown 构建
# ---------------------------------------------------------------------------

def _build_md(
    analysis: dict[str, Any],
    ai_analysis_text: str,
    ai_source: str,
    advice: dict | None = None,
) -> str:
    """构建完整 Markdown 报告内容。"""

    info    = analysis.get("stock_info", {})
    growth  = analysis.get("growth", {})
    pq      = analysis.get("profit_quality", {})
    prof    = analysis.get("profitability", {})
    sol     = analysis.get("solvency", {})
    eff     = analysis.get("efficiency", {})
    risk    = analysis.get("risk_signals", {})
    raw     = analysis.get("raw", {})
    dates   = analysis.get("report_dates", [])

    name     = info.get("name", "未知公司")
    symbol   = info.get("symbol", "")
    industry = info.get("industry", "N/A")
    now      = datetime.now().strftime("%Y-%m-%d %H:%M")

    _source_map = {
        "volcengine": "火山引擎（豆包）",
        "dashscope":  "阿里云百炼（通义千问）",
        "workbuddy":  "WorkBuddy AI",
        "template":   "规则模板",
    }
    source_label = _source_map.get(ai_source, ai_source)

    lines: list[str] = []

    # ────────────────────────────────────────────────────────────────────────
    # 封面 / 标题
    # ────────────────────────────────────────────────────────────────────────
    lines += [
        f"# 📊 {name}（{symbol}）财务分析报告",
        "",
        f"> **所属行业**：{industry}　**分析报告期**：{' / '.join(d[:4] for d in dates)}年　**生成时间**：{now}　**AI 引擎**：{source_label}",
        "",
        "---",
        "",
    ]

    # ────────────────────────────────────────────────────────────────────────
    # 一、投资建议（如有）
    # ────────────────────────────────────────────────────────────────────────
    if advice:
        conclusion   = advice.get("conclusion", "N/A")
        stars        = advice.get("stars", "")
        score        = advice.get("score", 0)
        summary_text = advice.get("summary", "")
        pos_reasons  = advice.get("positive_reasons", [])
        risk_flags   = advice.get("risk_flags", [])
        detail       = advice.get("score_detail", {})

        lines += [
            f"## 一、💡 综合投资建议：{conclusion} {stars}",
            "",
            f"> **综合评分：{score}/100**　{summary_text}",
            "",
            "### 评分明细",
            "",
            "| 维度 | 得分 | 满分 |",
            "|------|-----:|-----:|",
        ]
        for dim_name, dim_val in detail.items():
            s  = dim_val.get("score", 0)
            mx = dim_val.get("max", 0)
            if dim_name == "风险扣分":
                lines.append(f"| ⚠ {dim_name} | {s:+d} | — |")
            else:
                lines.append(f"| {dim_name} | {s} | {mx} |")

        if pos_reasons:
            lines += ["", "### ✅ 核心亮点", ""]
            for r in pos_reasons[:5]:
                lines.append(f"- {r}")

        if risk_flags:
            lines += ["", "### ⚠️ 风险提示", ""]
            for r in risk_flags:
                lines.append(f"- {r}")
        else:
            lines += ["", "### ⚠️ 风险提示", "", "- 未发现重大风险信号 ✓"]

        lines += ["", "---", ""]

    # ────────────────────────────────────────────────────────────────────────
    # 二、核心指标速览
    # ────────────────────────────────────────────────────────────────────────
    section_num = 2 if advice else 1
    lines += [
        f"## {section_num}、📋 核心指标速览",
        "",
    ]

    # 多年份指标表
    year_headers = " | ".join(d[:4] + "年" for d in dates)
    sep = " | ".join(["---"] * len(dates))
    lines += [
        f"| 指标 | {year_headers} |",
        f"|------|{sep}|",
    ]

    income_records    = raw.get("income", [])
    balance_records   = raw.get("balance", [])
    cashflow_records  = raw.get("cashflow", [])
    indicator_records = raw.get("indicators", [])

    def _trow_md(label, records, field, fmt_fn=None, unit="亿元", divide=1e8):
        cells = []
        for rec in records[:len(dates)]:
            v = rec.get(field)
            val = fmt_fn(v) if fmt_fn else _fmt_number(v, unit=unit, divide=divide)
            cells.append(val)
        while len(cells) < len(dates):
            cells.append("N/A")
        return f"| {label} | " + " | ".join(cells) + " |"

    if income_records:
        lines.append(_trow_md("营业总收入", income_records, "revenue"))
        lines.append(_trow_md("净利润", income_records, "net_profit"))
    if balance_records:
        lines.append(_trow_md("总资产", balance_records, "total_assets"))
        lines.append(_trow_md("净资产", balance_records, "net_assets"))
    if cashflow_records:
        lines.append(_trow_md("经营性现金流净额", cashflow_records, "operating_cashflow"))
    if indicator_records:
        roe_cells = " | ".join(_fmt_pct(r.get("roe")) for r in indicator_records[:len(dates)])
        dr_cells  = " | ".join(_fmt_pct(r.get("debt_ratio")) for r in indicator_records[:len(dates)])
        lines.append(f"| ROE（加权） | {roe_cells} |")
        lines.append(f"| 资产负债率 | {dr_cells} |")
    gm_list = prof.get("gross_margin_list", [])
    if gm_list:
        gm_cells = " | ".join(_fmt_pct(v) for v in gm_list[:len(dates)])
        lines.append(f"| 毛利率 | {gm_cells} |")

    lines += ["", "---", ""]

    # ────────────────────────────────────────────────────────────────────────
    # 三、六维度财务分析
    # ────────────────────────────────────────────────────────────────────────
    section_num += 1
    lines += [
        f"## {section_num}、🔍 六维度财务分析",
        "",
        "### 📈 成长性",
        "",
        "| 指标 | 数值 | 评级 |",
        "|------|------|------|",
        f"| 营收 CAGR（多年） | {_fmt_pct(growth.get('revenue_cagr'))} | {growth.get('growth_grade', 'N/A')} |",
        f"| 净利润 CAGR | {_fmt_pct(growth.get('net_profit_cagr'))} | — |",
        f"| 最新营收同比 | {_fmt_pct(growth.get('revenue_yoy'))} | — |",
        f"| 最新净利润同比 | {_fmt_pct(growth.get('net_profit_yoy'))} | — |",
        "",
        "### 💎 盈利质量",
        "",
        "| 指标 | 数值 | 评级 |",
        "|------|------|------|",
    ]

    pq_ratios = pq.get("cashflow_to_profit_ratios", [])
    pq_str = " / ".join(_fmt_ratio(r) for r in pq_ratios) if pq_ratios else "N/A"
    lines += [
        f"| 现金流/净利润（历年） | {pq_str} | — |",
        f"| 现金流/净利润（均值） | {_fmt_ratio(pq.get('cashflow_to_profit_avg'))} | {pq.get('profit_quality_grade', 'N/A')} |",
        "",
        "### 💰 盈利能力",
        "",
        "| 指标 | 数值 | 评级 |",
        "|------|------|------|",
    ]
    roe_list_str = " / ".join(_fmt_pct(v) for v in prof.get("roe_list", []))
    lines += [
        f"| ROE（历年） | {roe_list_str} | {prof.get('roe_grade', 'N/A')} |",
        f"| 最新毛利率 | {_fmt_pct(prof.get('gross_margin_latest'))} | — |",
        f"| 最新净利率 | {_fmt_pct(prof.get('net_margin_latest'))} | — |",
        "",
        "### 🛡 偿债能力",
        "",
        "| 指标 | 数值 | 评级 |",
        "|------|------|------|",
    ]
    dr_list_str = " / ".join(_fmt_pct(v) for v in sol.get("debt_ratio_list", []))
    lines += [
        f"| 资产负债率（历年） | {dr_list_str} | {sol.get('solvency_grade', 'N/A')} |",
        f"| 最新流动比率 | {_fmt_ratio(sol.get('current_ratio_latest'))} | — |",
        "",
        "### ⚙️ 运营效率",
        "",
    ]
    ar_list  = [v for v in eff.get("ar_turnover_days_list", [])  if _is_valid(v)]
    inv_list = [v for v in eff.get("inv_turnover_days_list", []) if _is_valid(v)]
    ar_str   = " / ".join(f"{v:.1f}天" for v in ar_list)  or "N/A"
    inv_str  = " / ".join(f"{v:.1f}天" for v in inv_list) or "N/A"
    lines += [
        "| 指标 | 数值 |",
        "|------|------|",
        f"| 应收账款周转天数 | {ar_str} |",
        f"| 存货周转天数 | {inv_str} |",
    ]
    eff_warnings = eff.get("efficiency_warnings", [])
    if eff_warnings:
        lines.append("")
        for w in eff_warnings:
            lines.append(f"> ⚠ {w}")

    lines += [
        "",
        "### ⚠️ 风险信号",
        "",
    ]
    risk_signals = risk.get("risk_signals", [])
    if risk_signals:
        for sig in risk_signals:
            lines.append(f"- ⚠ {sig}")
    else:
        lines.append("- 未发现明显风险信号 ✓")
    lines.append(f"\n**综合风险级别**：{risk.get('risk_level', 'N/A')}")

    lines += ["", "---", ""]

    # ────────────────────────────────────────────────────────────────────────
    # 四、AI 深度解读
    # ────────────────────────────────────────────────────────────────────────
    section_num += 1
    lines += [
        f"## {section_num}、🤖 AI 深度解读（{source_label}）",
        "",
        ai_analysis_text.strip(),
        "",
        "---",
        "",
    ]

    # ────────────────────────────────────────────────────────────────────────
    # 免责声明
    # ────────────────────────────────────────────────────────────────────────
    lines += [
        "> ⚠️ **免责声明**：本报告仅供学习研究使用，不构成任何投资建议。投资有风险，入市需谨慎。",
        "> 数据来源：AkShare（新浪财经 + 东方财富）· A股智能财报分析师",
    ]

    return "\n".join(lines)


# ---------------------------------------------------------------------------
# 对外接口
# ---------------------------------------------------------------------------

def generate_md_report(
    analysis: dict[str, Any],
    ai_analysis_text: str,
    ai_source: str,
    advice: dict | None = None,
) -> str:
    """生成完整 Markdown 报告内容。

    Args:
        analysis:         run_full_analysis() 返回的完整分析字典
        ai_analysis_text: AI 生成的分析文本（Markdown 格式）
        ai_source:        分析来源标识
        advice:           可选，generate_advice() 返回的投资建议字典

    Returns:
        Markdown 字符串
    """
    return _build_md(analysis, ai_analysis_text, ai_source, advice)


def save_md_report(md_content: str, symbol: str, name: str) -> str:
    """保存 Markdown 报告到文件。

    Returns:
        保存的文件路径
    """
    os.makedirs(REPORTS_DIR, exist_ok=True)
    safe_name = name[:COMPANY_NAME_MAX_LEN].replace("/", "_").replace("\\", "_").replace("*", "_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename  = f"{symbol}_{safe_name}_{timestamp}.md"
    filepath  = os.path.join(REPORTS_DIR, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(md_content)

    logger.info("Markdown 报告已保存: %s", filepath)
    return filepath
