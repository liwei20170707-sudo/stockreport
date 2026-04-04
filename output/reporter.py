"""
报告生成模块 - 第二阶段升级版
功能：将财务分析结果 + AI 分析文本 + Pyecharts 图表 整合为 HTML 报告

升级内容：
  - 新增三张 Pyecharts 图表（营收/净利润趋势、ROE趋势、现金流质量）
  - generate_report 签名新增可选参数 charts（向下兼容）
  - 图表区域独立卡片，位于六维度分析与 AI 解读之间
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
# 工具函数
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


def _grade_badge(grade: str) -> str:
    """将评级转为带颜色的 badge HTML。"""
    colors = {
        "优秀": ("#e8f5e9", "#2e7d32", "优秀"),
        "良好": ("#e3f2fd", "#1565c0", "良好"),
        "一般": ("#fff8e1", "#f57f17", "一般"),
        "偏高": ("#fff3e0", "#e65100", "偏高"),
        "较差": ("#fce4ec", "#b71c1c", "较差"),
        "安全": ("#e8f5e9", "#2e7d32", "安全"),
        "正常": ("#e8f5e9", "#2e7d32", "正常"),
        "预警": ("#fff3e0", "#e65100", "⚠ 预警"),
        "高风险": ("#fce4ec", "#b71c1c", "⚠ 高风险"),
        "高质量": ("#e8f5e9", "#2e7d32", "高质量"),
        "待观察": ("#fff8e1", "#f57f17", "待观察"),
        "低质量": ("#fce4ec", "#b71c1c", "低质量"),
    }
    bg, fg, label = colors.get(grade, ("#f5f5f5", "#424242", grade or "N/A"))
    return f'<span style="background:{bg};color:{fg};padding:2px 10px;border-radius:12px;font-size:13px;font-weight:600">{label}</span>'


def _md_to_html(text: str) -> str:
    """将 AI 输出的 Markdown 简单转为 HTML。"""
    lines = text.split("\n")
    result = []
    for line in lines:
        # 标题
        if line.startswith("### "):
            result.append(f"<h4>{line[4:]}</h4>")
        elif line.startswith("## "):
            result.append(f"<h3>{line[3:]}</h3>")
        elif line.startswith("# "):
            result.append(f"<h2>{line[2:]}</h2>")
        # 加粗
        elif line.startswith("**") and line.endswith("**"):
            result.append(f"<p><strong>{line[2:-2]}</strong></p>")
        # 列表
        elif line.startswith("- ") or line.startswith("• "):
            content = line[2:]
            # 行内加粗
            content = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', content)
            result.append(f"<li>{content}</li>")
        # 普通段落
        elif line.strip():
            content = re.sub(r'\*\*(.+?)\*\*', r'<strong>\1</strong>', line)
            result.append(f"<p>{content}</p>")
        else:
            result.append("<br>")
    # 把连续 li 包进 ul
    html = "\n".join(result)
    html = re.sub(r'(<li>.*?</li>\n?)+', lambda m: f"<ul>{m.group()}</ul>", html, flags=re.DOTALL)
    return html


# ---------------------------------------------------------------------------
# HTML 各节构建
# ---------------------------------------------------------------------------

def _build_css() -> str:
    return """
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, "PingFang SC", "Microsoft YaHei", sans-serif;
    background: #f0f2f5;
    color: #333;
    padding: 24px 16px;
  }
  .container { max-width: 900px; margin: 0 auto; }

  /* 顶部卡片 */
  .header-card {
    background: linear-gradient(135deg, #1a237e 0%, #283593 50%, #1565c0 100%);
    color: #fff;
    border-radius: 16px;
    padding: 32px 36px;
    margin-bottom: 20px;
    box-shadow: 0 4px 20px rgba(26,35,126,0.25);
  }
  .header-card h1 { font-size: 28px; font-weight: 700; margin-bottom: 6px; }
  .header-card .subtitle { font-size: 14px; opacity: 0.85; margin-bottom: 20px; }
  .meta-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
    gap: 10px;
    margin-top: 16px;
  }
  .meta-item {
    background: rgba(255,255,255,0.12);
    border-radius: 10px;
    padding: 10px 14px;
  }
  .meta-item .label { font-size: 11px; opacity: 0.75; margin-bottom: 2px; text-transform: uppercase; }
  .meta-item .value { font-size: 14px; font-weight: 600; }

  /* 核心指标卡片行 */
  .kpi-row {
    display: grid;
    grid-template-columns: repeat(4, 1fr);
    gap: 14px;
    margin-bottom: 20px;
  }
  .kpi-card {
    background: #fff;
    border-radius: 12px;
    padding: 18px 16px;
    text-align: center;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    border-top: 4px solid #1565c0;
  }
  .kpi-card.green  { border-top-color: #2e7d32; }
  .kpi-card.orange { border-top-color: #e65100; }
  .kpi-card.red    { border-top-color: #b71c1c; }
  .kpi-card .kpi-label { font-size: 12px; color: #888; margin-bottom: 6px; }
  .kpi-card .kpi-value { font-size: 24px; font-weight: 700; color: #1a237e; }
  .kpi-card .kpi-grade { margin-top: 6px; }

  /* 通用卡片 */
  .card {
    background: #fff;
    border-radius: 14px;
    padding: 24px 28px;
    margin-bottom: 20px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
  }
  .card h2 {
    font-size: 18px;
    font-weight: 700;
    color: #1a237e;
    margin-bottom: 18px;
    padding-bottom: 10px;
    border-bottom: 2px solid #e8eaf6;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .card h2 .icon { font-size: 20px; }

  /* 表格 */
  table {
    width: 100%;
    border-collapse: collapse;
    font-size: 14px;
  }
  th {
    background: #e8eaf6;
    color: #1a237e;
    font-weight: 600;
    padding: 10px 14px;
    text-align: center;
  }
  td {
    padding: 9px 14px;
    text-align: center;
    border-bottom: 1px solid #f0f2f5;
  }
  tr:hover td { background: #f5f7ff; }
  td:first-child { text-align: left; font-weight: 500; color: #555; }

  /* 六维度分析 */
  .dim-grid {
    display: grid;
    grid-template-columns: repeat(2, 1fr);
    gap: 16px;
  }
  .dim-item {
    background: #f8f9ff;
    border-radius: 10px;
    padding: 16px 18px;
    border-left: 4px solid #3f51b5;
  }
  .dim-item.quality { border-left-color: #00897b; }
  .dim-item.profit  { border-left-color: #f57c00; }
  .dim-item.debt    { border-left-color: #8e24aa; }
  .dim-item.eff     { border-left-color: #039be5; }
  .dim-item.risk    { border-left-color: #e53935; }
  .dim-item h3 { font-size: 14px; color: #555; margin-bottom: 10px; font-weight: 600; }
  .dim-item .row { display: flex; justify-content: space-between; align-items: center; margin-bottom: 6px; font-size: 13px; }
  .dim-item .key { color: #777; }
  .dim-item .val { font-weight: 600; color: #333; }

  /* AI 解读 */
  .ai-section { line-height: 1.8; font-size: 15px; color: #444; }
  .ai-section h3 { color: #1a237e; margin: 18px 0 8px; font-size: 16px; }
  .ai-section h4 { color: #283593; margin: 14px 0 6px; font-size: 15px; }
  .ai-section ul { padding-left: 22px; margin: 6px 0 12px; }
  .ai-section li { margin-bottom: 5px; }
  .ai-section p { margin-bottom: 10px; }
  .ai-section strong { color: #1a237e; }

  /* 图表卡片 */
  .chart-grid {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 16px;
    margin-bottom: 0;
  }
  .chart-grid .chart-full {
    grid-column: 1 / -1;   /* 营收图占满一行 */
  }
  .chart-item {
    background: #fff;
    border-radius: 14px;
    padding: 20px 20px 10px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    overflow: hidden;
  }

  /* 投资建议卡片 */
  .advice-card {
    background: #fff;
    border-radius: 14px;
    padding: 24px 28px;
    margin-bottom: 20px;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    border-left: 6px solid #1565c0;
  }
  .advice-card h2 {
    font-size: 18px;
    font-weight: 700;
    color: #1a237e;
    margin-bottom: 18px;
    padding-bottom: 10px;
    border-bottom: 2px solid #e8eaf6;
    display: flex;
    align-items: center;
    gap: 8px;
  }
  .advice-card h2 .icon { font-size: 20px; }
  .advice-main {
    display: flex;
    align-items: center;
    gap: 20px;
    margin-bottom: 18px;
    flex-wrap: wrap;
  }
  .advice-badge {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 24px;
    border-radius: 50px;
    font-size: 22px;
    font-weight: 700;
    letter-spacing: 1px;
  }
  .advice-score-wrap {
    display: flex;
    flex-direction: column;
    align-items: center;
    gap: 4px;
  }
  .advice-score {
    font-size: 40px;
    font-weight: 800;
    color: #1a237e;
    line-height: 1;
  }
  .advice-score-label { font-size: 12px; color: #888; }
  .advice-summary {
    flex: 1;
    font-size: 14px;
    color: #555;
    line-height: 1.7;
    padding: 12px 16px;
    background: #f8f9ff;
    border-radius: 10px;
    min-width: 200px;
  }
  .advice-detail {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 10px;
    margin-bottom: 16px;
  }
  .advice-dim {
    background: #f8f9ff;
    border-radius: 10px;
    padding: 10px 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    font-size: 13px;
  }
  .advice-dim .dim-name { color: #666; }
  .advice-dim .dim-score { font-weight: 700; color: #1a237e; }
  .advice-reasons {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 12px;
    font-size: 13px;
  }
  .advice-pos ul, .advice-risk ul {
    padding-left: 18px;
    margin-top: 6px;
    line-height: 1.8;
  }
  .advice-pos h4  { color: #389E0D; font-size: 13px; margin-bottom: 2px; }
  .advice-risk h4 { color: #CF1322; font-size: 13px; margin-bottom: 2px; }
  .advice-score-bar {
    height: 8px;
    background: #e8eaf6;
    border-radius: 4px;
    margin: 6px 0 16px;
    overflow: hidden;
  }
  .advice-score-bar .fill {
    height: 100%;
    border-radius: 4px;
    transition: width 0.4s ease;
  }

  /* 免责声明 */
  .disclaimer {
    text-align: center;
    color: #aaa;
    font-size: 12px;
    margin-top: 28px;
    padding: 14px;
    border-top: 1px solid #e0e0e0;
  }
</style>
"""


def _build_html(analysis: dict, ai_analysis_text: str, ai_source: str,
                charts: dict | None = None, advice: dict | None = None) -> str:
    info    = analysis.get("stock_info", {})
    growth  = analysis.get("growth", {})
    pq      = analysis.get("profit_quality", {})
    prof    = analysis.get("profitability", {})
    sol     = analysis.get("solvency", {})
    eff     = analysis.get("efficiency", {})
    risk    = analysis.get("risk_signals", {})
    val     = analysis.get("valuation", {})
    raw     = analysis.get("raw", {})

    name    = info.get("name", "未知公司")
    symbol  = info.get("symbol", "")
    industry = info.get("industry", "N/A")
    dates   = analysis.get("report_dates", [])
    now     = datetime.now().strftime("%Y-%m-%d %H:%M")

    _source_map = {
        "volcengine": "火山引擎（豆包）",
        "dashscope":  "阿里云百炼（通义千问）",
        "workbuddy":  "WorkBuddy AI",
        "template":   "规则模板",
    }
    source_label = _source_map.get(ai_source, ai_source)

    # ── 核心 KPI 数值 ──
    revenue_cagr   = _fmt_pct(growth.get("revenue_cagr"))
    roe_latest     = _fmt_pct(prof.get("roe_latest"))
    debt_ratio     = _fmt_pct(sol.get("debt_ratio_latest"))
    risk_level     = risk.get("risk_level", "N/A")

    growth_grade   = growth.get("growth_grade", "N/A")
    roe_grade      = prof.get("roe_grade", "N/A")
    sol_grade      = sol.get("solvency_grade", "N/A")

    kpi_color1 = "green" if growth_grade == "优秀" else ("orange" if growth_grade in ("一般","偏高") else "")
    kpi_color2 = "green" if roe_grade == "优秀"    else ("orange" if roe_grade in ("一般","良好")  else "red")
    kpi_color3 = "green" if sol_grade == "安全"    else ("orange" if sol_grade == "偏高" else "red")
    kpi_color4 = "green" if risk_level == "正常"   else ("orange" if risk_level == "预警" else "red")

    # ── 指标汇总表 ──
    income_records    = raw.get("income", [])
    balance_records   = raw.get("balance", [])
    cashflow_records  = raw.get("cashflow", [])
    indicator_records = raw.get("indicators", [])

    date_headers = "".join(f"<th>{d[:4]}年</th>" for d in dates)

    def trow(label, records, field, fmt_fn=None, unit="亿元", divide=1e8):
        cells = ""
        for rec in records[:len(dates)]:
            v = rec.get(field)
            val = fmt_fn(v) if fmt_fn else _fmt_number(v, unit=unit, divide=divide)
            cells += f"<td>{val}</td>"
        while cells.count("<td>") < len(dates):
            cells += "<td>N/A</td>"
        return f"<tr><td>{label}</td>{cells}</tr>"

    table_rows = ""
    if income_records:
        table_rows += trow("营业总收入", income_records, "revenue")
        table_rows += trow("净利润", income_records, "net_profit")
    if balance_records:
        table_rows += trow("总资产", balance_records, "total_assets")
        table_rows += trow("净资产", balance_records, "net_assets")
    if cashflow_records:
        table_rows += trow("经营性现金流净额", cashflow_records, "operating_cashflow")
    if indicator_records:
        roe_cells = "".join(f"<td>{_fmt_pct(r.get('roe'))}</td>" for r in indicator_records[:len(dates)])
        dr_cells  = "".join(f"<td>{_fmt_pct(r.get('debt_ratio'))}</td>" for r in indicator_records[:len(dates)])
        table_rows += f"<tr><td>ROE（加权）</td>{roe_cells}</tr>"
        table_rows += f"<tr><td>资产负债率</td>{dr_cells}</tr>"
    gm_list = prof.get("gross_margin_list", [])
    if gm_list:
        gm_cells = "".join(f"<td>{_fmt_pct(v)}</td>" for v in gm_list[:len(dates)])
        table_rows += f"<tr><td>毛利率</td>{gm_cells}</tr>"

    # ── 六维度 ──
    pq_ratios = pq.get("cashflow_to_profit_ratios", [])
    pq_str = " / ".join(_fmt_ratio(r) for r in pq_ratios) if pq_ratios else "N/A"
    roe_list_str = " / ".join(_fmt_pct(v) for v in prof.get("roe_list", []))
    dr_list_str  = " / ".join(_fmt_pct(v) for v in sol.get("debt_ratio_list", []))

    ar_list  = [v for v in eff.get("ar_turnover_days_list", [])  if not math.isnan(float(v))]
    inv_list = [v for v in eff.get("inv_turnover_days_list", []) if not math.isnan(float(v))]
    ar_str   = " / ".join(f"{v:.1f}天" for v in ar_list)  or "N/A"
    inv_str  = " / ".join(f"{v:.1f}天" for v in inv_list) or "N/A"

    risk_signals = risk.get("risk_signals", [])
    risk_html = "".join(f"<li>⚠ {r}</li>" for r in risk_signals) if risk_signals else "<li>未发现明显风险信号 ✓</li>"

    eff_warnings = eff.get("efficiency_warnings", [])
    eff_html = "".join(f"<li>⚠ {w}</li>" for w in eff_warnings) if eff_warnings else "<li>运营效率无明显异常 ✓</li>"

    # ── AI 文本 ──
    ai_html = _md_to_html(ai_analysis_text)

    # ── 投资建议卡片 ──
    advice_section = ""
    if advice:
        conclusion   = advice.get("conclusion", "N/A")
        stars        = advice.get("stars", "")
        score        = advice.get("score", 0)
        summary_text = advice.get("summary", "")
        badge_bg     = advice.get("badge_color", "#F6FFED")
        badge_fg     = advice.get("badge_text_color", "#389E0D")
        pos_reasons  = advice.get("positive_reasons", [])
        risk_flags   = advice.get("risk_flags", [])
        detail       = advice.get("score_detail", {})

        # 评分进度条颜色
        bar_color = badge_fg
        score_pct = min(100, score)

        # 维度得分行
        dim_rows = ""
        for dim_name, dim_val in detail.items():
            s  = dim_val.get("score", 0)
            mx = dim_val.get("max", 0)
            if dim_name == "风险扣分":
                dim_rows += f'<div class="advice-dim"><span class="dim-name">⚠ {dim_name}</span><span class="dim-score" style="color:#CF1322">{s:+d}分</span></div>'
            else:
                dim_rows += f'<div class="advice-dim"><span class="dim-name">{dim_name}</span><span class="dim-score">{s}/{mx}分</span></div>'

        # 正面理由
        pos_html = "<ul>" + "".join(f"<li>✓ {r}</li>" for r in pos_reasons[:5]) + "</ul>" if pos_reasons else "<p style='color:#888'>暂无突出优势</p>"
        # 风险提示
        risk_html_adv = "<ul>" + "".join(f"<li>⚠ {r}</li>" for r in risk_flags) + "</ul>" if risk_flags else "<p style='color:#888'>未发现重大风险信号 ✓</p>"

        advice_section = f"""
  <!-- 投资建议 -->
  <div class="advice-card" style="border-left-color:{badge_fg}">
    <h2><span class="icon">💡</span>综合投资建议</h2>
    <div class="advice-main">
      <span class="advice-badge" style="background:{badge_bg};color:{badge_fg}">{conclusion} {stars}</span>
      <div class="advice-score-wrap">
        <span class="advice-score" style="color:{badge_fg}">{score}</span>
        <span class="advice-score-label">综合评分（/100）</span>
      </div>
      <div class="advice-summary">{summary_text}</div>
    </div>
    <div class="advice-score-bar">
      <div class="fill" style="width:{score_pct}%;background:{bar_color}"></div>
    </div>
    <div class="advice-detail">{dim_rows}</div>
    <div class="advice-reasons">
      <div class="advice-pos">
        <h4>✅ 核心亮点</h4>
        {pos_html}
      </div>
      <div class="advice-risk">
        <h4>⚠️ 风险提示</h4>
        {risk_html_adv}
      </div>
    </div>
  </div>"""

    # ── 估值卡片 ──
    valuation_section = ""
    if val and val.get("fetch_success"):
        price      = val.get("current_price", "N/A")
        market_cap = val.get("market_cap")
        pe_lyr     = val.get("pe_lyr")
        pb_latest  = val.get("pb_latest")
        pe_pct     = val.get("pe_hist_pct")
        pb_pct     = val.get("pb_hist_pct")
        pe_zone    = val.get("pe_zone", "")
        pb_zone    = val.get("pb_zone", "")

        def _zone_color(zone: str) -> str:
            z = zone or ""
            if "低位" in z or "偏低" in z:  return "#389E0D"
            if "合理" in z:                  return "#096DD9"
            if "偏高" in z or "高位" in z:  return "#D46B08"
            return "#888"

        def _pct_bar(pct, zone):
            if pct is None: return ""
            color = _zone_color(zone)
            return (f'<div style="background:#f0f0f0;border-radius:4px;height:6px;margin-top:4px">'
                    f'<div style="width:{min(pct,100):.0f}%;height:6px;border-radius:4px;background:{color}"></div>'
                    f'</div><div style="font-size:11px;color:{color};margin-top:2px">{pct:.1f}% 历史分位 · {zone}</div>')

        cap_str = f"{market_cap:.0f} 亿" if market_cap else "N/A"
        pe_str  = f"{pe_lyr:.1f}x" if pe_lyr else "N/A"
        pb_str  = f"{pb_latest:.2f}x" if pb_latest else "N/A"

        pe_bar  = _pct_bar(pe_pct, pe_zone)
        pb_bar  = _pct_bar(pb_pct, pb_zone)

        valuation_section = f"""
  <!-- 估值分析 -->
  <div class="card" style="border-top: 3px solid #722ED1;">
    <h2><span class="icon">📈</span>实时估值分析</h2>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(160px,1fr));gap:16px;margin-top:12px">
      <div class="val-item">
        <div style="font-size:12px;color:#888;margin-bottom:4px">当前价格</div>
        <div style="font-size:22px;font-weight:700;color:#333">¥{price}</div>
        <div style="font-size:12px;color:#888">总市值 {cap_str}</div>
      </div>
      <div class="val-item">
        <div style="font-size:12px;color:#888;margin-bottom:4px">市盈率 PE（LYR）</div>
        <div style="font-size:22px;font-weight:700;color:#333">{pe_str}</div>
        {pe_bar}
      </div>
      <div class="val-item">
        <div style="font-size:12px;color:#888;margin-bottom:4px">市净率 PB</div>
        <div style="font-size:22px;font-weight:700;color:#333">{pb_str}</div>
        {pb_bar}
      </div>
    </div>
    <p style="font-size:12px;color:#aaa;margin-top:12px">
      * 历史分位基于近3年日线数据计算；PE/PB 基于最新年报 EPS/BPS 与实时价格计算
    </p>
  </div>"""


    # ── 行业分位卡片 ──
    industry_section = ""
    ind_data = analysis.get("industry", {})
    if ind_data and ind_data.get("fetch_success"):
        board_name   = ind_data.get("board_name", industry)
        peer_count   = ind_data.get("peer_count", 0)
        pe_ind_pct   = ind_data.get("pe_industry_pct")
        pe_ind_mean  = ind_data.get("pe_industry_mean")
        pe_ind_med   = ind_data.get("pe_industry_median")
        pe_ind_zone  = ind_data.get("pe_industry_zone", "")
        pb_ind_pct   = ind_data.get("pb_industry_pct")
        pb_ind_mean  = ind_data.get("pb_industry_mean")
        pb_ind_zone  = ind_data.get("pb_industry_zone", "")
        top_peers    = ind_data.get("top_peers", [])

        def _ind_zone_color(zone: str) -> str:
            if "低估" in zone or "低于" in zone: return "#389E0D"
            if "中等" in zone:                   return "#096DD9"
            if "高于" in zone or "高估" in zone: return "#D46B08"
            return "#888"

        def _ind_pct_bar(pct, zone):
            if pct is None: return ""
            color = _ind_zone_color(zone)
            return (f'<div style="background:#f0f0f0;border-radius:4px;height:6px;margin-top:4px">'
                    f'<div style="width:{min(pct,100):.0f}%;height:6px;border-radius:4px;background:{color}"></div>'
                    f'</div><div style="font-size:11px;color:{color};margin-top:2px">{pct:.1f}% 行业分位 · {zone}</div>')

        pe_ind_bar = _ind_pct_bar(pe_ind_pct, pe_ind_zone)
        pb_ind_bar = _ind_pct_bar(pb_ind_pct, pb_ind_zone)

        # 同行低估值 Top5 列表
        peers_html = ""
        for i, p in enumerate(top_peers[:5], 1):
            pe_v = p.get("pe")
            pb_v = p.get("pb")
            pe_s = f"{pe_v:.1f}x" if pe_v else "N/A"
            pb_s = f"{pb_v:.2f}x" if pb_v else "N/A"
            is_self = p.get("symbol") == symbol
            bg = "background:#f0f7ff;" if is_self else ""
            peers_html += (
                f'<tr style="{bg}font-size:13px;">'
                f'<td style="padding:6px 10px;color:#888">#{i}</td>'
                f'<td style="padding:6px 10px;font-weight:{"700" if is_self else "400"}">'
                f'{"★ " if is_self else ""}{p.get("name","N/A")}</td>'
                f'<td style="padding:6px 10px;text-align:right">{p.get("symbol","")}</td>'
                f'<td style="padding:6px 10px;text-align:right;color:#1d4ed8">{pe_s}</td>'
                f'<td style="padding:6px 10px;text-align:right">{pb_s}</td>'
                f'</tr>'
            )

        peers_table = ""
        if peers_html:
            peers_table = f"""<div style="font-size:13px;font-weight:600;color:#555;margin-bottom:8px">行业内 PE 最低 Top5（PE 越低越便宜）</div>
    <table style="width:100%;border-collapse:collapse;">
      <thead>
        <tr style="background:#f5f7fb;font-size:12px;color:#888">
          <th style="padding:6px 10px;text-align:left">排名</th>
          <th style="padding:6px 10px;text-align:left">公司</th>
          <th style="padding:6px 10px;text-align:right">代码</th>
          <th style="padding:6px 10px;text-align:right">PE</th>
          <th style="padding:6px 10px;text-align:right">PB</th>
        </tr>
      </thead>
      <tbody>{peers_html}</tbody>
    </table>"""

        industry_section = f"""
  <!-- 行业横向分析 -->
  <div class="card" style="border-top: 3px solid #13C2C2;">
    <h2><span class="icon">🏭</span>行业横向分析</h2>
    <div style="font-size:13px;color:#888;margin-bottom:12px">
      板块：{board_name}（共 {peer_count} 只样本股）
    </div>
    <div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:16px;margin-bottom:16px">
      <div class="val-item">
        <div style="font-size:12px;color:#888;margin-bottom:4px">行业 PE 均值 / 中位数</div>
        <div style="font-size:20px;font-weight:700;color:#333">
          {f"{pe_ind_mean:.1f}x" if pe_ind_mean else "N/A"} / {f"{pe_ind_med:.1f}x" if pe_ind_med else "N/A"}
        </div>
        {pe_ind_bar}
      </div>
      <div class="val-item">
        <div style="font-size:12px;color:#888;margin-bottom:4px">行业 PB 均值</div>
        <div style="font-size:20px;font-weight:700;color:#333">
          {f"{pb_ind_mean:.2f}x" if pb_ind_mean else "N/A"}
        </div>
        {pb_ind_bar}
      </div>
    </div>
    {peers_table}
    <p style="font-size:12px;color:#aaa;margin-top:12px">
      * 行业分位基于东方财富板块成分股实时数据；PE 使用东方财富 TTM 口径
    </p>
  </div>"""

    # ── 图表区块 ──
    charts = charts or {}
    chart_rev_profit = charts.get("revenue_profit", "")
    chart_roe        = charts.get("roe", "")
    chart_cashflow   = charts.get("cashflow", "")

    # 只要有任一图表就显示图表卡片
    has_charts = any([chart_rev_profit, chart_roe, chart_cashflow])
    charts_section = ""
    if has_charts:
        roe_cash_row = ""
        if chart_roe or chart_cashflow:
            roe_cell  = f'<div class="chart-item">{chart_roe}</div>'        if chart_roe        else ""
            cash_cell = f'<div class="chart-item">{chart_cashflow}</div>'   if chart_cashflow   else ""
            roe_cash_row = roe_cell + cash_cell

        charts_section = f"""
  <!-- 趋势图表 -->
  <div class="card">
    <h2><span class="icon">📉</span>财务趋势图表</h2>
    <div class="chart-grid">
      {'<div class="chart-item chart-full">' + chart_rev_profit + '</div>' if chart_rev_profit else ''}
      {roe_cash_row}
    </div>
  </div>"""

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{name}({symbol}) 财务分析报告</title>
{_build_css()}
</head>
<body>
<div class="container">

  <!-- 顶部头部 -->
  <div class="header-card">
    <h1>📊 {name}（{symbol}）财务分析报告</h1>
    <div class="subtitle">A股智能财报分析师 · 专业六维度财务评估</div>
    <div class="meta-grid">
      <div class="meta-item"><div class="label">所属行业</div><div class="value">{industry}</div></div>
      <div class="meta-item"><div class="label">分析报告期</div><div class="value">{' / '.join(d[:4] for d in dates)}</div></div>
      <div class="meta-item"><div class="label">AI 分析引擎</div><div class="value">{source_label}</div></div>
      <div class="meta-item"><div class="label">生成时间</div><div class="value">{now}</div></div>
    </div>
  </div>

  <!-- 核心 KPI -->
  <div class="kpi-row">
    <div class="kpi-card {kpi_color1}">
      <div class="kpi-label">营收 CAGR（3年）</div>
      <div class="kpi-value">{revenue_cagr}</div>
      <div class="kpi-grade">{_grade_badge(growth_grade)}</div>
    </div>
    <div class="kpi-card {kpi_color2}">
      <div class="kpi-label">ROE（最新）</div>
      <div class="kpi-value">{roe_latest}</div>
      <div class="kpi-grade">{_grade_badge(roe_grade)}</div>
    </div>
    <div class="kpi-card {kpi_color3}">
      <div class="kpi-label">资产负债率</div>
      <div class="kpi-value">{debt_ratio}</div>
      <div class="kpi-grade">{_grade_badge(sol_grade)}</div>
    </div>
    <div class="kpi-card {kpi_color4}">
      <div class="kpi-label">风险级别</div>
      <div class="kpi-value" style="font-size:18px">{risk_level}</div>
      <div class="kpi-grade">{_grade_badge(risk_level)}</div>
    </div>
  </div>

  {advice_section}

  {valuation_section}

  {industry_section}

  <!-- 关键指标表 -->
  <div class="card">
    <h2><span class="icon">📋</span>关键财务指标汇总</h2>
    <table>
      <thead><tr><th>指标</th>{date_headers}</tr></thead>
      <tbody>{table_rows}</tbody>
    </table>
  </div>

  <!-- 六维度分析 -->
  <div class="card">
    <h2><span class="icon">🔍</span>六维度财务分析</h2>
    <div class="dim-grid">

      <div class="dim-item">
        <h3>📈 成长性</h3>
        <div class="row"><span class="key">营收 CAGR</span><span class="val">{_fmt_pct(growth.get('revenue_cagr'))}</span></div>
        <div class="row"><span class="key">净利润 CAGR</span><span class="val">{_fmt_pct(growth.get('net_profit_cagr'))}</span></div>
        <div class="row"><span class="key">最新营收同比</span><span class="val">{_fmt_pct(growth.get('revenue_yoy'))}</span></div>
        <div class="row"><span class="key">评级</span><span class="val">{_grade_badge(growth_grade)}</span></div>
      </div>

      <div class="dim-item quality">
        <h3>💎 盈利质量</h3>
        <div class="row"><span class="key">含金量历年</span><span class="val">{pq_str}</span></div>
        <div class="row"><span class="key">含金量均值</span><span class="val">{_fmt_ratio(pq.get('cashflow_to_profit_avg'))}</span></div>
        <div class="row"><span class="key">评级</span><span class="val">{_grade_badge(pq.get('profit_quality_grade','N/A'))}</span></div>
      </div>

      <div class="dim-item profit">
        <h3>💰 盈利能力</h3>
        <div class="row"><span class="key">ROE 历年</span><span class="val">{roe_list_str}</span></div>
        <div class="row"><span class="key">最新毛利率</span><span class="val">{_fmt_pct(prof.get('gross_margin_latest'))}</span></div>
        <div class="row"><span class="key">最新净利率</span><span class="val">{_fmt_pct(prof.get('net_margin_latest'))}</span></div>
        <div class="row"><span class="key">评级</span><span class="val">{_grade_badge(roe_grade)}</span></div>
      </div>

      <div class="dim-item debt">
        <h3>🛡 偿债能力</h3>
        <div class="row"><span class="key">负债率历年</span><span class="val">{dr_list_str}</span></div>
        <div class="row"><span class="key">最新流动比率</span><span class="val">{_fmt_ratio(sol.get('current_ratio_latest'))}</span></div>
        <div class="row"><span class="key">评级</span><span class="val">{_grade_badge(sol_grade)}</span></div>
      </div>

      <div class="dim-item eff">
        <h3>⚙️ 运营效率</h3>
        <div class="row"><span class="key">应收账款周转天数</span><span class="val">{ar_str}</span></div>
        <div class="row"><span class="key">存货周转天数</span><span class="val">{inv_str}</span></div>
        <ul style="margin-top:8px;padding-left:18px;font-size:13px">{eff_html}</ul>
      </div>

      <div class="dim-item risk">
        <h3>⚠️ 风险信号</h3>
        <ul style="padding-left:18px;font-size:13px;margin-bottom:8px">{risk_html}</ul>
        <div class="row"><span class="key">风险级别</span><span class="val">{_grade_badge(risk_level)}</span></div>
      </div>

    </div>
  </div>

  {charts_section}

  <!-- AI 深度解读 -->
  <div class="card">
    <h2><span class="icon">🤖</span>AI 深度解读（{source_label}）</h2>
    <div class="ai-section">
      {ai_html}
    </div>
  </div>

  <!-- 免责声明 -->
  <div class="disclaimer">
    ⚠️ 本报告仅供学习研究使用，不构成任何投资建议。投资有风险，入市需谨慎。<br>
    数据来源：AkShare（新浪财经 + 东方财富）· A股智能财报分析师 MVP
  </div>

</div>
</body>
</html>"""
    return html


# ---------------------------------------------------------------------------
# 对外接口
# ---------------------------------------------------------------------------

def generate_report(
    analysis: dict[str, Any],
    ai_analysis_text: str,
    ai_source: str,
    charts: dict | None = None,
    advice: dict | None = None,
) -> str:
    """生成完整 HTML 报告内容。

    Args:
        analysis:        run_full_analysis 返回的完整分析字典
        ai_analysis_text: AI 生成的分析文本（Markdown 格式）
        ai_source:       分析来源标识
        charts:          可选，build_all_charts() 返回的图表 HTML 字典
                         不传时不显示图表（向下兼容）
        advice:          可选，generate_advice() 返回的投资建议字典
                         不传时不显示投资建议卡片（向下兼容）
    """
    return _build_html(analysis, ai_analysis_text, ai_source, charts, advice)


def save_report(report_content: str, symbol: str, name: str) -> str:
    """保存 HTML 报告到文件。"""
    os.makedirs(REPORTS_DIR, exist_ok=True)
    safe_name = name[:COMPANY_NAME_MAX_LEN].replace("/", "_").replace("\\", "_").replace("*", "_")
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"{symbol}_{safe_name}_{timestamp}.html"
    filepath = os.path.join(REPORTS_DIR, filename)

    with open(filepath, "w", encoding="utf-8") as f:
        f.write(report_content)

    logger.info("报告已保存: %s", filepath)
    return filepath


def print_summary(analysis: dict[str, Any], filepath: str) -> None:
    """控制台打印精简摘要。"""
    info   = analysis.get("stock_info", {})
    growth = analysis.get("growth", {})
    prof   = analysis.get("profitability", {})
    sol    = analysis.get("solvency", {})
    risk   = analysis.get("risk_signals", {})

    print("\n" + "=" * 60)
    print(f"  {info.get('name', '')} ({info.get('symbol', '')}) 分析完成")
    print("=" * 60)
    print(f"  [成长] 成长性     : 营收CAGR {_fmt_pct(growth.get('revenue_cagr'))}  "
          f"评级 [{growth.get('growth_grade', 'N/A')}]")
    print(f"  [盈利] ROE       : {_fmt_pct(prof.get('roe_latest'))}  "
          f"评级 [{prof.get('roe_grade', 'N/A')}]")
    print(f"  [偿债] 负债率     : {_fmt_pct(sol.get('debt_ratio_latest'))}  "
          f"评级 [{sol.get('solvency_grade', 'N/A')}]")
    print(f"  [风险] 风险级别   : {risk.get('risk_level', 'N/A')}")
    print(f"  [报告] 报告路径   : {filepath}")
    print("=" * 60 + "\n")
