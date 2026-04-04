"""
chart_builder.py - 第二阶段·模块三
功能：基于 pyecharts 生成财务趋势图表，嵌入 HTML 报告

图表清单：
  1. 营收 & 净利润双曲线图（亿元，平滑折线）
  2. ROE 趋势图（%）
  3. 现金流质量图（经营现金流 vs 净利润对比）

设计原则：
  - 返回 HTML 片段（只含 <div> + <script>，不含完整 HTML 文档），便于嵌入 reporter.py
  - 使用 A 股配色：上涨红色 #e53935，对比蓝色 #1565c0
  - 所有图表宽度 100%，高度固定 320px，适配 900px 容器
  - 任何数据缺失时返回空字符串，不影响整体报告生成
"""

from __future__ import annotations

import logging
import math
from typing import Any

logger = logging.getLogger(__name__)

# pyecharts 懒导入，避免未安装时整个模块崩溃
try:
    from pyecharts import options as opts
    from pyecharts.charts import Line, Bar, Grid
    from pyecharts.globals import ThemeType
    PYECHARTS_AVAILABLE = True
except ImportError:
    PYECHARTS_AVAILABLE = False
    logger.warning("pyecharts 未安装，图表功能不可用。运行: pip install pyecharts")


# ---------------------------------------------------------------------------
# 内部工具
# ---------------------------------------------------------------------------

def _is_valid(v: Any) -> bool:
    """判断数值是否有效（非 None、非 NaN）。"""
    if v is None:
        return False
    try:
        return not math.isnan(float(v))
    except (TypeError, ValueError):
        return False


def _to_yi(v: Any) -> float | None:
    """将元转为亿元，保留 2 位小数。"""
    if not _is_valid(v):
        return None
    return round(float(v) / 1e8, 2)


def _extract_chart_base_opts(title: str, subtitle: str = "") -> opts.InitOpts:
    """通用图表初始化参数（尺寸/背景/渲染器）。"""
    return opts.InitOpts(
        width="100%",
        height="320px",
        bg_color="#ffffff",
        renderer="svg",          # SVG 渲染，邮件兼容性更好
        page_title=title,
    )


def _extract_html_fragment(chart) -> str:
    """
    从 pyecharts 图表对象中提取 HTML 片段（<div>+<script>），
    去掉完整 HTML 文档包装，只保留图表本身。
    """
    full_html = chart.render_embed()
    return full_html


# ---------------------------------------------------------------------------
# 图表一：营收 & 净利润趋势
# ---------------------------------------------------------------------------

def build_revenue_profit_chart(analysis: dict[str, Any]) -> str:
    """
    生成营收 & 净利润双曲线图。

    Args:
        analysis: run_full_analysis 返回的完整分析字典

    Returns:
        HTML 片段字符串，失败返回空字符串
    """
    if not PYECHARTS_AVAILABLE:
        return ""

    try:
        raw = analysis.get("raw", {})
        income_records = raw.get("income", [])
        dates = analysis.get("report_dates", [])

        if not income_records or len(income_records) < 2:
            logger.debug("营收利润图：数据不足，跳过")
            return ""

        # 构建年份标签和数值（按时间升序排列，最早在左）
        years = [d[:4] + "年" for d in reversed(dates)]
        revenues = [_to_yi(r.get("revenue")) for r in reversed(income_records)]
        net_profits = [_to_yi(r.get("net_profit")) for r in reversed(income_records)]

        # 过滤掉全为 None 的情况
        if all(v is None for v in revenues):
            return ""

        # 替换 None 为 "-"（pyecharts 空值占位）
        revenues_plot = [v if v is not None else "-" for v in revenues]
        profits_plot = [v if v is not None else "-" for v in net_profits]

        chart = (
            Line(init_opts=_extract_chart_base_opts("营收与净利润趋势"))
            .add_xaxis(years)
            .add_yaxis(
                series_name="营业总收入",
                y_axis=revenues_plot,
                is_smooth=True,
                symbol="circle",
                symbol_size=8,
                linestyle_opts=opts.LineStyleOpts(width=3, color="#1565c0"),
                itemstyle_opts=opts.ItemStyleOpts(color="#1565c0"),
                label_opts=opts.LabelOpts(is_show=True, position="top", font_size=11),
                markpoint_opts=opts.MarkPointOpts(
                    data=[opts.MarkPointItem(type_="max", name="最高")]
                ),
            )
            .add_yaxis(
                series_name="归母净利润",
                y_axis=profits_plot,
                is_smooth=True,
                symbol="circle",
                symbol_size=8,
                linestyle_opts=opts.LineStyleOpts(width=3, color="#e53935"),
                itemstyle_opts=opts.ItemStyleOpts(color="#e53935"),
                label_opts=opts.LabelOpts(is_show=True, position="top", font_size=11),
            )
            .set_global_opts(
                title_opts=opts.TitleOpts(
                    title="📈 营收 & 净利润趋势",
                    subtitle="单位：亿元",
                    title_textstyle_opts=opts.TextStyleOpts(font_size=14, color="#1a237e"),
                ),
                tooltip_opts=opts.TooltipOpts(
                    trigger="axis",
                    formatter="{b}<br/>{a0}: {c0} 亿元<br/>{a1}: {c1} 亿元",
                ),
                legend_opts=opts.LegendOpts(
                    pos_bottom="0%",
                    pos_left="center",
                    orient="horizontal",
                    border_width=0,
                    padding=[6, 16],
                    textstyle_opts=opts.TextStyleOpts(font_size=12),
                ),
                xaxis_opts=opts.AxisOpts(
                    axislabel_opts=opts.LabelOpts(font_size=12),
                    splitline_opts=opts.SplitLineOpts(is_show=False),
                ),
                yaxis_opts=opts.AxisOpts(
                    name="亿元",
                    axislabel_opts=opts.LabelOpts(font_size=11),
                    splitline_opts=opts.SplitLineOpts(
                        is_show=True,
                        linestyle_opts=opts.LineStyleOpts(color="#f0f2f5"),
                    ),
                ),
                datazoom_opts=[],
            )
        )
        return _extract_html_fragment(chart)

    except Exception as e:
        logger.warning("营收利润图生成失败: %s", e)
        return ""


# ---------------------------------------------------------------------------
# 图表二：ROE 趋势图
# ---------------------------------------------------------------------------

def build_roe_chart(analysis: dict[str, Any]) -> str:
    """
    生成 ROE 历年趋势柱状图 + 折线图组合。

    Args:
        analysis: run_full_analysis 返回的完整分析字典

    Returns:
        HTML 片段字符串，失败返回空字符串
    """
    if not PYECHARTS_AVAILABLE:
        return ""

    try:
        prof = analysis.get("profitability", {})
        roe_list = prof.get("roe_list", [])
        dates = analysis.get("report_dates", [])

        if not roe_list or len(roe_list) < 2:
            logger.debug("ROE 图：数据不足，跳过")
            return ""

        # ROE 数据按时间升序（最早在左）
        years = [d[:4] + "年" for d in reversed(dates[:len(roe_list)])]
        roe_vals = [round(float(v), 2) if _is_valid(v) else "-" for v in reversed(roe_list)]

        chart = (
            Bar(init_opts=_extract_chart_base_opts("ROE趋势"))
            .add_xaxis(years)
            .add_yaxis(
                series_name="加权ROE",
                y_axis=roe_vals,
                itemstyle_opts=opts.ItemStyleOpts(color="#e53935"),
                label_opts=opts.LabelOpts(
                    is_show=True,
                    position="top",
                    formatter="{c}%",
                    font_size=12,
                    font_weight="bold",
                ),
                z=2,
            )
            .set_global_opts(
                title_opts=opts.TitleOpts(
                    title="💰 ROE（加权净资产收益率）趋势",
                    subtitle="≥15% 优秀  |  ≥10% 良好  |  <5% 偏低",
                    title_textstyle_opts=opts.TextStyleOpts(font_size=14, color="#1a237e"),
                ),
                tooltip_opts=opts.TooltipOpts(
                    trigger="axis",
                    formatter="{b}<br/>加权ROE: {c}%",
                ),
                legend_opts=opts.LegendOpts(
                    pos_bottom="0%",
                    pos_left="center",
                    orient="horizontal",
                    border_width=0,
                    padding=[6, 16],
                    textstyle_opts=opts.TextStyleOpts(font_size=12),
                ),
                xaxis_opts=opts.AxisOpts(
                    axislabel_opts=opts.LabelOpts(font_size=12),
                ),
                yaxis_opts=opts.AxisOpts(
                    name="%",
                    axislabel_opts=opts.LabelOpts(font_size=11),
                    splitline_opts=opts.SplitLineOpts(
                        is_show=True,
                        linestyle_opts=opts.LineStyleOpts(color="#f0f2f5"),
                    ),
                ),
            )
        )
        return _extract_html_fragment(chart)

    except Exception as e:
        logger.warning("ROE 图生成失败: %s", e)
        return ""


# ---------------------------------------------------------------------------
# 图表三：现金流质量对比图
# ---------------------------------------------------------------------------

def build_cashflow_chart(analysis: dict[str, Any]) -> str:
    """
    生成经营现金流 vs 净利润对比柱状图，直观展示利润含金量。

    Args:
        analysis: run_full_analysis 返回的完整分析字典

    Returns:
        HTML 片段字符串，失败返回空字符串
    """
    if not PYECHARTS_AVAILABLE:
        return ""

    try:
        raw = analysis.get("raw", {})
        income_records = raw.get("income", [])
        cashflow_records = raw.get("cashflow", [])
        dates = analysis.get("report_dates", [])

        if not income_records or not cashflow_records:
            return ""

        # 对齐数据（取两者较短的）
        n = min(len(income_records), len(cashflow_records), len(dates))
        if n < 2:
            return ""

        years = [d[:4] + "年" for d in reversed(dates[:n])]
        net_profits = [_to_yi(income_records[i].get("net_profit")) for i in range(n - 1, -1, -1)]
        op_cashflows = [_to_yi(cashflow_records[i].get("operating_cashflow")) for i in range(n - 1, -1, -1)]

        profits_plot = [v if v is not None else "-" for v in net_profits]
        cashflows_plot = [v if v is not None else "-" for v in op_cashflows]

        if all(v == "-" for v in profits_plot):
            return ""

        chart = (
            Bar(init_opts=_extract_chart_base_opts("现金流质量"))
            .add_xaxis(years)
            .add_yaxis(
                series_name="归母净利润",
                y_axis=profits_plot,
                itemstyle_opts=opts.ItemStyleOpts(color="#1565c0", opacity=0.85),
                label_opts=opts.LabelOpts(is_show=True, position="top", font_size=10),
                gap="10%",
            )
            .add_yaxis(
                series_name="经营现金流净额",
                y_axis=cashflows_plot,
                itemstyle_opts=opts.ItemStyleOpts(color="#e53935", opacity=0.85),
                label_opts=opts.LabelOpts(is_show=True, position="top", font_size=10),
                gap="10%",
            )
            .set_global_opts(
                title_opts=opts.TitleOpts(
                    title="💎 现金流质量（利润含金量）",
                    subtitle="经营现金流 / 净利润 > 1 为健康",
                    title_textstyle_opts=opts.TextStyleOpts(font_size=14, color="#1a237e"),
                ),
                tooltip_opts=opts.TooltipOpts(
                    trigger="axis",
                    axis_pointer_type="shadow",
                ),
                legend_opts=opts.LegendOpts(
                    pos_bottom="0%",
                    pos_left="center",
                    orient="horizontal",
                    border_width=0,
                    padding=[6, 16],
                    textstyle_opts=opts.TextStyleOpts(font_size=12),
                ),
                xaxis_opts=opts.AxisOpts(
                    axislabel_opts=opts.LabelOpts(font_size=12),
                ),
                yaxis_opts=opts.AxisOpts(
                    name="亿元",
                    axislabel_opts=opts.LabelOpts(font_size=11),
                    splitline_opts=opts.SplitLineOpts(
                        is_show=True,
                        linestyle_opts=opts.LineStyleOpts(color="#f0f2f5"),
                    ),
                ),
            )
            .set_series_opts(
                label_opts=opts.LabelOpts(formatter="{c}亿"),
            )
        )
        return _extract_html_fragment(chart)

    except Exception as e:
        logger.warning("现金流图生成失败: %s", e)
        return ""


# ---------------------------------------------------------------------------
# 主入口：生成全部图表
# ---------------------------------------------------------------------------

def build_all_charts(analysis: dict[str, Any]) -> dict[str, str]:
    """
    生成所有图表，返回图表 HTML 片段字典。

    Args:
        analysis: run_full_analysis 返回的完整分析字典

    Returns:
        {
            "revenue_profit": "<div>...</div><script>...</script>",
            "roe":            "...",
            "cashflow":       "...",
        }
        任意图表失败时对应值为空字符串，不影响其他图表
    """
    charts = {}
    charts["revenue_profit"] = build_revenue_profit_chart(analysis)
    charts["roe"] = build_roe_chart(analysis)
    charts["cashflow"] = build_cashflow_chart(analysis)

    success = sum(1 for v in charts.values() if v)
    logger.info("图表生成完成：%d/3 成功", success)
    return charts
