# -*- coding: utf-8 -*-
"""
compare_reporter.py - 多股票横向对比报告（第四阶段 Task 3）

功能：
  接收多只股票的 analysis + advice 字典列表，生成一份 HTML 对比报告。

对比维度（横向表格 + 雷达图）：
  1. 成长性：营收CAGR、净利润CAGR、营收YoY
  2. 盈利能力：ROE、毛利率、净利率
  3. 盈利质量：现金流/净利润
  4. 偿债能力：资产负债率、流动比率
  5. 估值：PE(LYR)、PB、PE历史分位
  6. 综合评分：规则引擎总分 + 结论标签

输出：output/reports/compare_{symbols}_{timestamp}.html
"""

from __future__ import annotations

import logging
import math
import os
from datetime import datetime
from typing import Any

from config.settings import REPORTS_DIR, COMPANY_NAME_MAX_LEN

logger = logging.getLogger(__name__)


# ── ECharts 内联加载 ─────────────────────────────────────────────────────────

def _load_echarts_inline() -> str:
    """
    优先从本地 output/echarts.min.js 读取，内联到 HTML，彻底消除 CDN 依赖。
    若本地文件不存在，自动尝试从 bootcdn 下载；下载失败则回退到 bootcdn script 标签。
    """
    local_path = os.path.join(os.path.dirname(__file__), "echarts.min.js")

    # 1. 本地文件存在，直接内联
    if os.path.exists(local_path):
        try:
            with open(local_path, "r", encoding="utf-8") as f:
                js_content = f.read()
            return f"<script>{js_content}</script>"
        except Exception as e:
            logger.warning("读取本地 echarts.min.js 失败: %s", e)

    # 2. 尝试自动下载
    cdn_url = "https://cdn.bootcdn.net/ajax/libs/echarts/5.4.3/echarts.min.js"
    try:
        import urllib.request
        logger.info("正在下载 echarts.min.js 到本地...")
        urllib.request.urlretrieve(cdn_url, local_path)
        with open(local_path, "r", encoding="utf-8") as f:
            js_content = f.read()
        logger.info("echarts.min.js 下载成功，已内联")
        return f"<script>{js_content}</script>"
    except Exception as e:
        logger.warning("下载 echarts.min.js 失败，回退到 CDN script 标签: %s", e)

    # 3. 最终回退：bootcdn script 标签
    return f'<script src="{cdn_url}"></script>'



# ── 颜色常量 ─────────────────────────────────────────────────────────────────
_COLOR_GOOD   = "#52c41a"   # 绿（好）
_COLOR_WARN   = "#faad14"   # 橙（一般）
_COLOR_BAD    = "#ff4d4f"   # 红（差）
_COLOR_NA     = "#bfbfbf"   # 灰（N/A）

# 雷达图 5 个维度颜色（多股票各用不同颜色）
_RADAR_COLORS = [
    "#4096ff", "#ff4d4f", "#52c41a", "#faad14",
    "#722ed1", "#13c2c2", "#eb2f96",
]


# ── 工具函数 ──────────────────────────────────────────────────────────────────

def _f(v: Any, fmt: str = ".1f", suffix: str = "%", na: str = "N/A") -> str:
    """格式化数字，失败返回 na。"""
    if v is None:
        return na
    try:
        fv = float(v)
        if math.isnan(fv):
            return na
        return f"{fv:{fmt}}{suffix}"
    except (TypeError, ValueError):
        return na


def _fpe(v: Any) -> str:
    return _f(v, ".1f", "x", "N/A")


def _score_color(score: int) -> str:
    if score >= 80:
        return _COLOR_GOOD
    elif score >= 55:
        return _COLOR_WARN
    return _COLOR_BAD


def _pct_color(pct: float | None, low: float = 20, high: float = 60) -> str:
    """分位数颜色：低 → 绿，高 → 红。"""
    if pct is None or math.isnan(float(pct)):
        return _COLOR_NA
    if pct <= low:
        return _COLOR_GOOD
    elif pct <= high:
        return _COLOR_WARN
    return _COLOR_BAD


def _roe_color(roe: float | None) -> str:
    if roe is None or math.isnan(float(roe)):
        return _COLOR_NA
    if roe >= 20:
        return _COLOR_GOOD
    elif roe >= 10:
        return _COLOR_WARN
    return _COLOR_BAD


def _cagr_color(cagr: float | None) -> str:
    if cagr is None or math.isnan(float(cagr)):
        return _COLOR_NA
    if cagr >= 15:
        return _COLOR_GOOD
    elif cagr >= 5:
        return _COLOR_WARN
    return _COLOR_BAD


def _dr_color(dr: float | None) -> str:
    if dr is None or math.isnan(float(dr)):
        return _COLOR_NA
    if dr < 40:
        return _COLOR_GOOD
    elif dr < 65:
        return _COLOR_WARN
    return _COLOR_BAD


def _cell(val_str: str, color: str = "#333", bold: bool = False) -> str:
    weight = "font-weight:600;" if bold else ""
    return f'<td style="text-align:center;color:{color};{weight}">{val_str}</td>'


def _conclusion_badge(conclusion: str, stars: str, badge_color: str, badge_text: str) -> str:
    return (
        f'<span style="background:{badge_color};color:{badge_text};'
        f'padding:3px 12px;border-radius:12px;font-size:13px;font-weight:600;">'
        f'{conclusion} {stars}</span>'
    )


# ── 雷达图（ECharts）─────────────────────────────────────────────────────────

def _build_radar_chart(stocks: list[dict]) -> str:
    """
    构建 ECharts 雷达图 HTML 片段（六维度：成长/盈利/质量/偿债/估值/风险）。

    每只股票一条雷达线，归一化到 0~100 分。
    """
    def _norm(v, lo, hi, invert=False):
        """线性归一化到 0~100。"""
        if v is None or math.isnan(float(v)):
            return 0
        fv = float(v)
        ratio = (fv - lo) / (hi - lo) if hi != lo else 0
        ratio = max(0.0, min(1.0, ratio))
        return round((1 - ratio if invert else ratio) * 100)

    indicators = [
        {"name": "成长性", "max": 100},
        {"name": "盈利能力", "max": 100},
        {"name": "盈利质量", "max": 100},
        {"name": "偿债能力", "max": 100},
        {"name": "估值吸引力", "max": 100},
        {"name": "综合评分", "max": 100},
    ]

    series_data = []
    legend_data = []

    for i, s in enumerate(stocks):
        name = s["name"]
        legend_data.append(name)
        analysis = s["analysis"]
        advice   = s["advice"]

        growth  = analysis.get("growth", {})
        prof    = analysis.get("profitability", {})
        pq      = analysis.get("profit_quality", {})
        sol     = analysis.get("solvency", {})
        val     = analysis.get("valuation", {})

        cagr  = _f_float(growth.get("revenue_cagr"))
        roe   = _f_float(prof.get("roe_latest"))
        cf    = _f_float(pq.get("cashflow_to_profit_avg"))
        dr    = _f_float(sol.get("debt_ratio_latest"))
        pe_pct = _f_float(val.get("pe_hist_pct"))    # 分位，越低越便宜
        score  = advice.get("score", 0)

        dim = [
            _norm(cagr, -10, 30),            # 成长性：CAGR -10%~30%
            _norm(roe, 0, 35),               # 盈利能力：ROE 0~35%
            _norm(cf, 0, 2),                 # 盈利质量：CF/NP 0~2
            _norm(dr, 0, 80, invert=True),   # 偿债：负债率越低越好
            _norm(pe_pct, 0, 100, invert=True),  # 估值：分位越低越吸引
            score,                           # 综合评分直接用
        ]

        color = _RADAR_COLORS[i % len(_RADAR_COLORS)]
        series_data.append({
            "name": name,
            "value": dim,
            "lineStyle": {"color": color, "width": 2},
            "areaStyle": {"color": color, "opacity": 0.1},
            "itemStyle": {"color": color},
        })

    import json
    indicators_json = json.dumps(indicators, ensure_ascii=False)
    series_json = json.dumps(series_data, ensure_ascii=False)
    legend_json = json.dumps(legend_data, ensure_ascii=False)

    # 优先内联本地 echarts.min.js，避免 CDN 网络依赖
    echarts_inline = _load_echarts_inline()

    return f"""
{echarts_inline}
<div id="radar_chart" style="width:100%;height:420px;"></div>
<script>
(function(){{
  var dom = document.getElementById('radar_chart');
  if (!dom || typeof echarts === 'undefined') return;
  var myChart = echarts.init(dom);
  var option = {{
    backgroundColor: '#fff',
    legend: {{
      data: {legend_json},
      bottom: 10,
      textStyle: {{ fontSize: 13 }}
    }},
    radar: {{
      indicator: {indicators_json},
      radius: '65%',
      center: ['50%', '48%'],
      splitNumber: 4,
      axisName: {{ color: '#555', fontSize: 13, fontWeight: 'bold' }},
      splitArea: {{ areaStyle: {{ color: ['#fafafa','#f0f4ff'] }} }},
      splitLine: {{ lineStyle: {{ color: '#ddd' }} }},
    }},
    series: [{{
      type: 'radar',
      data: {series_json},
      symbol: 'circle',
      symbolSize: 6,
    }}]
  }};
  myChart.setOption(option);
  window.addEventListener('resize', function(){{ myChart.resize(); }});
}})();
</script>"""


def _f_float(v: Any) -> float | None:
    if v is None:
        return None
    try:
        fv = float(v)
        return None if math.isnan(fv) else fv
    except (TypeError, ValueError):
        return None


# ── 对比表格 ──────────────────────────────────────────────────────────────────

def _build_compare_table(stocks: list[dict]) -> str:
    """构建横向对比表格 HTML。"""

    # 表头
    header_cells = '<th style="min-width:140px;text-align:left;">指标</th>'
    for s in stocks:
        header_cells += f'<th style="min-width:120px;text-align:center;">{s["name"]}<br><small style="color:#888;font-weight:normal;">{s["symbol"]}</small></th>'

    rows_html = ""

    def row(label: str, cells: list[str], group_bg: str = "#fff") -> str:
        tds = "".join(cells)
        return (
            f'<tr style="background:{group_bg};">'
            f'<td style="padding:10px 14px;color:#555;font-size:13px;">{label}</td>'
            f'{tds}</tr>'
        )

    # ── 基本信息 ─────────────────────────────────────────────────────────
    rows_html += f'<tr><td colspan="{1+len(stocks)}" style="background:#f0f4ff;padding:8px 14px;font-weight:700;color:#1d4ed8;font-size:13px;">📊 基本信息</td></tr>'

    # 综合评分
    cells = []
    for s in stocks:
        score = s["advice"].get("score", 0)
        conclusion = s["advice"].get("conclusion", "N/A")
        stars = s["advice"].get("stars", "")
        bc = s["advice"].get("badge_color", "#f5f5f5")
        btc = s["advice"].get("badge_text_color", "#333")
        badge = _conclusion_badge(conclusion, stars, bc, btc)
        cells.append(
            f'<td style="text-align:center;">'
            f'<span style="font-size:22px;font-weight:700;color:{_score_color(score)}">{score}</span>'
            f'<br>{badge}</td>'
        )
    rows_html += row("综合评分", cells, "#fafafa")

    # 行业
    cells = []
    for s in stocks:
        ind = s["analysis"].get("stock_info", {}).get("industry", "N/A")
        cells.append(_cell(ind or "N/A"))
    rows_html += row("所属行业", cells)

    # 报告期
    cells = []
    for s in stocks:
        dates = s["analysis"].get("report_dates", [])
        label = dates[0] if dates else "N/A"
        cells.append(_cell(label, "#888"))
    rows_html += row("最新报告期", cells, "#fafafa")

    # ── 成长性 ────────────────────────────────────────────────────────────
    rows_html += f'<tr><td colspan="{1+len(stocks)}" style="background:#f0f4ff;padding:8px 14px;font-weight:700;color:#1d4ed8;font-size:13px;">📈 成长性</td></tr>'

    for label, key in [
        ("营收CAGR", "revenue_cagr"),
        ("净利润CAGR", "net_profit_cagr"),
        ("营收YoY", "revenue_yoy"),
        ("净利润YoY", "net_profit_yoy"),
    ]:
        cells = []
        for s in stocks:
            v = _f_float(s["analysis"].get("growth", {}).get(key))
            cells.append(_cell(_f(v, ".1f", "%"), _cagr_color(v)))
        rows_html += row(label, cells, "#fafafa" if label.startswith("营收C") else "#fff")

    # ── 盈利能力 ──────────────────────────────────────────────────────────
    rows_html += f'<tr><td colspan="{1+len(stocks)}" style="background:#f0f4ff;padding:8px 14px;font-weight:700;color:#1d4ed8;font-size:13px;">💰 盈利能力</td></tr>'

    for label, key, color_fn in [
        ("ROE", "roe_latest", _roe_color),
        ("毛利率", "gross_margin_latest", lambda v: _COLOR_GOOD if v and float(v) >= 30 else (_COLOR_WARN if v and float(v) >= 15 else _COLOR_BAD) if v is not None else _COLOR_NA),
        ("净利率", "net_margin_latest", lambda v: _COLOR_GOOD if v and float(v) >= 20 else (_COLOR_WARN if v and float(v) >= 10 else _COLOR_BAD) if v is not None else _COLOR_NA),
    ]:
        cells = []
        for s in stocks:
            v = _f_float(s["analysis"].get("profitability", {}).get(key))
            cells.append(_cell(_f(v, ".1f", "%"), color_fn(v)))
        rows_html += row(label, cells, "#fafafa" if label == "ROE" else "#fff")

    # ── 盈利质量 ──────────────────────────────────────────────────────────
    rows_html += f'<tr><td colspan="{1+len(stocks)}" style="background:#f0f4ff;padding:8px 14px;font-weight:700;color:#1d4ed8;font-size:13px;">💎 盈利质量</td></tr>'

    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("profit_quality", {}).get("cashflow_to_profit_avg"))
        color = _COLOR_GOOD if v and v >= 1.0 else (_COLOR_WARN if v and v >= 0.5 else _COLOR_BAD) if v is not None else _COLOR_NA
        cells.append(_cell(_f(v, ".2f", "x"), color))
    rows_html += row("现金流/净利润", cells, "#fafafa")

    # ── 偿债能力 ──────────────────────────────────────────────────────────
    rows_html += f'<tr><td colspan="{1+len(stocks)}" style="background:#f0f4ff;padding:8px 14px;font-weight:700;color:#1d4ed8;font-size:13px;">🏦 偿债能力</td></tr>'

    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("solvency", {}).get("debt_ratio_latest"))
        cells.append(_cell(_f(v, ".1f", "%"), _dr_color(v)))
    rows_html += row("资产负债率", cells, "#fafafa")

    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("solvency", {}).get("current_ratio_latest"))
        color = _COLOR_GOOD if v and v >= 2.0 else (_COLOR_WARN if v and v >= 1.0 else _COLOR_BAD) if v is not None else _COLOR_NA
        cells.append(_cell(_f(v, ".2f", "x"), color))
    rows_html += row("流动比率", cells)

    # ── 估值 ──────────────────────────────────────────────────────────────
    rows_html += f'<tr><td colspan="{1+len(stocks)}" style="background:#f0f4ff;padding:8px 14px;font-weight:700;color:#1d4ed8;font-size:13px;">📉 估值（实时）</td></tr>'

    # 当前价格
    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("valuation", {}).get("current_price"))
        cells.append(_cell(f"¥{v:.2f}" if v else "N/A"))
    rows_html += row("当前价格", cells, "#fafafa")

    # 总市值
    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("valuation", {}).get("market_cap"))
        cells.append(_cell(f"{v:.1f}亿" if v else "N/A"))
    rows_html += row("总市值", cells)

    # PE
    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("valuation", {}).get("pe_lyr"))
        color = _COLOR_GOOD if v and v < 20 else (_COLOR_WARN if v and v < 40 else _COLOR_BAD) if v is not None else _COLOR_NA
        cells.append(_cell(_fpe(v), color))
    rows_html += row("PE(LYR)", cells, "#fafafa")

    # PB
    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("valuation", {}).get("pb_latest"))
        color = _COLOR_GOOD if v and v < 3 else (_COLOR_WARN if v and v < 6 else _COLOR_BAD) if v is not None else _COLOR_NA
        cells.append(_cell(_fpe(v), color))
    rows_html += row("PB", cells)

    # PE历史分位
    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("valuation", {}).get("pe_hist_pct"))
        zone = s["analysis"].get("valuation", {}).get("pe_zone", "")
        label = f"{v:.1f}%" if v is not None else "N/A"
        if zone:
            label += f"<br><small style='color:#888'>{zone}</small>"
        cells.append(_cell(label, _pct_color(v)))
    rows_html += row("PE历史分位", cells, "#fafafa")

    # PB历史分位
    cells = []
    for s in stocks:
        v = _f_float(s["analysis"].get("valuation", {}).get("pb_hist_pct"))
        zone = s["analysis"].get("valuation", {}).get("pb_zone", "")
        label = f"{v:.1f}%" if v is not None else "N/A"
        if zone:
            label += f"<br><small style='color:#888'>{zone}</small>"
        cells.append(_cell(label, _pct_color(v)))
    rows_html += row("PB历史分位", cells)

    # ── 各维度评分明细 ────────────────────────────────────────────────────
    rows_html += f'<tr><td colspan="{1+len(stocks)}" style="background:#f0f4ff;padding:8px 14px;font-weight:700;color:#1d4ed8;font-size:13px;">🎯 评分明细</td></tr>'

    dim_labels = [("成长性", 25), ("盈利能力", 30), ("盈利质量", 20), ("偿债能力", 15), ("估值加成", 10)]
    for dim_name, dim_max in dim_labels:
        cells = []
        for s in stocks:
            detail = s["advice"].get("score_detail", {}).get(dim_name, {})
            sc = detail.get("score", 0)
            ratio = sc / dim_max if dim_max > 0 else 0
            pct_int = int(ratio * 100)
            bar_color = _COLOR_GOOD if ratio >= 0.7 else (_COLOR_WARN if ratio >= 0.4 else _COLOR_BAD)
            bar_html = (
                f'<div style="background:#f0f0f0;border-radius:4px;height:8px;margin:4px 0;">'
                f'<div style="background:{bar_color};width:{pct_int}%;height:8px;border-radius:4px;"></div>'
                f'</div>'
                f'<small style="color:{bar_color};font-weight:600">{sc}/{dim_max}</small>'
            )
            cells.append(f'<td style="text-align:center;padding:8px 12px;">{bar_html}</td>')
        rows_html += f'<tr><td style="padding:10px 14px;color:#555;font-size:13px;">{dim_name}</td>{"".join(cells)}</tr>'

    return f"""
<table style="width:100%;border-collapse:collapse;font-size:14px;">
  <thead>
    <tr style="background:#1e3a5f;color:#fff;">
      {header_cells}
    </tr>
  </thead>
  <tbody>
    {rows_html}
  </tbody>
</table>"""


# ── 正面亮点 & 风险摘要 ───────────────────────────────────────────────────────

def _build_highlights_section(stocks: list[dict]) -> str:
    """生成各股票优势亮点与风险警示的卡片列表。"""
    cards = ""
    for i, s in enumerate(stocks):
        color = _RADAR_COLORS[i % len(_RADAR_COLORS)]
        advice = s["advice"]
        positives = advice.get("positive_reasons", [])[:4]
        risks = advice.get("risk_flags", [])[:3]

        pos_html = "".join(f'<li style="margin:4px 0;color:#155724;">✓ {p}</li>' for p in positives) if positives else '<li style="color:#888">暂无突出亮点</li>'
        risk_html = "".join(f'<li style="margin:4px 0;color:#721c24;">⚠ {r}</li>' for r in risks) if risks else '<li style="color:#888">暂无重大风险</li>'

        cards += f"""
<div style="flex:1;min-width:260px;border:2px solid {color};border-radius:12px;padding:18px;background:#fff;">
  <div style="font-size:16px;font-weight:700;color:{color};margin-bottom:12px;">
    {s['name']} <small style="color:#888;font-size:13px">{s['symbol']}</small>
  </div>
  <div style="margin-bottom:10px;">
    <div style="font-size:12px;font-weight:600;color:#555;margin-bottom:6px;">💡 核心优势</div>
    <ul style="margin:0;padding-left:18px;font-size:13px;">{pos_html}</ul>
  </div>
  <div>
    <div style="font-size:12px;font-weight:600;color:#555;margin-bottom:6px;">⚠️ 主要风险</div>
    <ul style="margin:0;padding-left:18px;font-size:13px;">{risk_html}</ul>
  </div>
</div>"""

    return f'<div style="display:flex;gap:16px;flex-wrap:wrap;">{cards}</div>'


# ── 主入口 ────────────────────────────────────────────────────────────────────

def generate_compare_report(
    stocks: list[dict[str, Any]],
) -> str:
    """
    生成多股票对比 HTML 报告。

    Args:
        stocks: 每个元素为字典，包含：
          - symbol  : str         股票代码
          - name    : str         股票名称
          - analysis: dict        run_full_analysis() 返回值（含 valuation）
          - advice  : dict        generate_advice() 返回值

    Returns:
        完整 HTML 字符串
    """
    now_str = datetime.now().strftime("%Y-%m-%d %H:%M")
    names_str = "  vs  ".join(f'{s["name"]}({s["symbol"]})' for s in stocks)
    count = len(stocks)

    compare_table  = _build_compare_table(stocks)
    radar_chart    = _build_radar_chart(stocks)
    highlights     = _build_highlights_section(stocks)

    # 整体最优股票（按综合评分排名）
    ranked = sorted(stocks, key=lambda s: s["advice"].get("score", 0), reverse=True)
    top_name = ranked[0]["name"] if ranked else "N/A"
    top_score = ranked[0]["advice"].get("score", 0) if ranked else 0

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width,initial-scale=1.0">
<title>多股票对比报告 | {names_str}</title>
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ font-family: -apple-system, "PingFang SC", "Microsoft YaHei", sans-serif; background: #f5f7fb; color: #333; line-height: 1.6; }}
  .container {{ max-width: 1300px; margin: 0 auto; padding: 24px 16px; }}
  .card {{ background: #fff; border-radius: 12px; box-shadow: 0 2px 12px rgba(0,0,0,.07); margin-bottom: 24px; overflow: hidden; }}
  .card-header {{ padding: 16px 22px; border-bottom: 1px solid #f0f0f0; display: flex; align-items: center; gap: 10px; }}
  .card-header h2 {{ font-size: 17px; font-weight: 700; color: #1e3a5f; }}
  .card-header .sub {{ font-size: 13px; color: #888; margin-left: auto; }}
  .card-body {{ padding: 20px 22px; }}
  table td, table th {{ padding: 11px 14px; border-bottom: 1px solid #f0f0f0; }}
  table th {{ font-size: 14px; font-weight: 700; }}
  table tr:last-child td {{ border-bottom: none; }}
  .hero {{ background: linear-gradient(135deg, #1e3a5f 0%, #2563eb 100%); color: #fff; padding: 32px 28px; border-radius: 12px; margin-bottom: 24px; }}
  .hero h1 {{ font-size: 22px; margin-bottom: 8px; }}
  .hero .meta {{ font-size: 13px; opacity: .75; }}
  .top-badge {{ display: inline-block; background: rgba(255,255,255,.2); border: 1px solid rgba(255,255,255,.4); border-radius: 20px; padding: 4px 16px; font-size: 13px; margin-top: 12px; }}
</style>
</head>
<body>
<div class="container">

  <!-- 标题 -->
  <div class="hero">
    <h1>📊 多股票横向对比报告</h1>
    <div class="meta">共 {count} 只股票 · 生成时间：{now_str}</div>
    <div class="meta" style="margin-top:6px;font-size:14px;">{names_str}</div>
    <div class="top-badge">🏆 综合评分最高：{top_name}（{top_score} 分）</div>
  </div>

  <!-- 对比表格 -->
  <div class="card">
    <div class="card-header">
      <h2>📋 核心指标对比</h2>
      <span class="sub">红/橙/绿颜色代表差/中/优</span>
    </div>
    <div class="card-body" style="overflow-x:auto;">
      {compare_table}
    </div>
  </div>

  <!-- 雷达图 -->
  <div class="card">
    <div class="card-header">
      <h2>🕸️ 六维度雷达图</h2>
      <span class="sub">成长 / 盈利 / 质量 / 偿债 / 估值 / 综合评分（均归一化到100分）</span>
    </div>
    <div class="card-body">
      {radar_chart}
    </div>
  </div>

  <!-- 亮点与风险 -->
  <div class="card">
    <div class="card-header">
      <h2>💡 优势亮点 &amp; 风险提示</h2>
    </div>
    <div class="card-body">
      {highlights}
    </div>
  </div>

  <!-- 免责声明 -->
  <div style="text-align:center;color:#aaa;font-size:12px;padding:16px 0;">
    本报告由 A股智能财报分析师 自动生成，仅供学习参考，不构成投资建议。投资有风险，决策需谨慎。
  </div>

</div>
</body>
</html>"""
    return html


def save_compare_report(html: str, symbols: list[str]) -> str:
    """保存对比报告，返回文件路径。"""
    os.makedirs(REPORTS_DIR, exist_ok=True)
    sym_str = "_".join(symbols[:4])   # 最多取4个代码避免文件名过长
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = f"compare_{sym_str}_{timestamp}.html"
    filepath = os.path.join(REPORTS_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(html)
    logger.info("对比报告已保存: %s", filepath)
    return filepath
