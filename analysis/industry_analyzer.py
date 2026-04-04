# -*- coding: utf-8 -*-
"""
industry_analyzer.py - 行业横向对比分析（第四阶段 Task 1）

功能：
  1. 获取目标股票所在行业的成分股列表（东方财富行业板块）
  2. 批量获取行业内股票的实时 PE / PB / 总市值
  3. 计算目标股票在行业内的 PE/PB/市值分位排名
  4. 输出行业分位结果供报告使用，并在 HTML 报告中渲染行业分布图

接口：
  - stock_board_industry_name_em()           → 东方财富行业板块列表
  - stock_board_industry_cons_em(symbol)     → 行业成分股列表（含实时PE/PB）
  - stock_individual_info_em(symbol)         → 个股总股本（已在估值模块用过）

行业分位解读（以PE为例）：
  < 20%：行业内估值偏低（便宜）
  20-40%：低于行业均值
  40-60%：行业中等水平
  60-80%：高于行业均值
  > 80%：行业内估值偏高
"""

from __future__ import annotations

import logging
import math
import time
from typing import Any, Optional

import akshare as ak
import pandas as pd

logger = logging.getLogger(__name__)

# 行业成分股批量拉取的最大数量（避免太慢）
MAX_PEERS = 50
# 请求间隔
_REQ_INTERVAL = 0.5


def _safe_float(v: Any) -> Optional[float]:
    try:
        f = float(v)
        return None if math.isnan(f) else f
    except (TypeError, ValueError):
        return None


def _pct_rank(series: list[float], val: float) -> float:
    """val 在 series 中的百分位（0~100）。"""
    if not series or val is None:
        return float("nan")
    below = sum(1 for x in series if x < val)
    return round(below / len(series) * 100, 1)


# ---------------------------------------------------------------------------
# 行业板块名称匹配
# ---------------------------------------------------------------------------

def _find_industry_board(industry_name: str) -> Optional[str]:
    """
    在东方财富行业板块列表中查找与 stock_info['industry'] 最接近的板块名称。

    Returns:
        匹配的板块名称，失败返回 None
    """
    try:
        df = ak.stock_board_industry_name_em()
        if df is None or df.empty:
            return None
        # 列名一般是：板块名称 / 板块代码 / 最新价 / ...
        name_col = None
        for c in df.columns:
            if "名称" in c or "板块" in c.lower() or c == "name":
                name_col = c
                break
        if name_col is None:
            name_col = df.columns[0]

        names = df[name_col].tolist()

        # 精确匹配
        if industry_name in names:
            return industry_name

        # 模糊匹配：包含关系
        for n in names:
            if industry_name in n or n in industry_name:
                return n

        # 关键词匹配（取前4个字符）
        kw = industry_name[:4] if len(industry_name) >= 4 else industry_name
        for n in names:
            if kw in n:
                return n

        logger.warning("[行业] 未找到匹配板块：%s", industry_name)
        return None

    except Exception as e:
        logger.warning("[行业] 获取板块列表失败: %s", e)
        return None


# ---------------------------------------------------------------------------
# 获取行业成分股 + 实时估值数据
# ---------------------------------------------------------------------------

def fetch_industry_peers(industry_name: str) -> Optional[pd.DataFrame]:
    """
    获取行业成分股列表，含实时 PE / PB / 总市值。

    Args:
        industry_name: 行业名称（来自 stock_info['industry']）

    Returns:
        DataFrame，列：symbol, name, pe, pb, total_mv（总市值，亿元）
        失败返回 None
    """
    board_name = _find_industry_board(industry_name)
    if board_name is None:
        logger.warning("[行业] 无法获取 %s 的板块成分股", industry_name)
        return None

    logger.info("[行业] 使用板块：%s", board_name)

    try:
        df = ak.stock_board_industry_cons_em(symbol=board_name)
        if df is None or df.empty:
            return None

        # 列名映射（东方财富接口列名可能变化）
        col_map = {}
        for c in df.columns:
            cl = c.lower()
            if "代码" in c or cl == "code":
                col_map[c] = "symbol"
            elif "名称" in c or cl == "name":
                col_map[c] = "name"
            elif "市盈率" in c or "pe" in cl:
                col_map[c] = "pe"
            elif "市净率" in c or "pb" in cl:
                col_map[c] = "pb"
            elif "总市值" in c or "市值" in c:
                col_map[c] = "total_mv"

        df = df.rename(columns=col_map)

        # 确保有 symbol 列
        if "symbol" not in df.columns:
            df["symbol"] = df.iloc[:, 0].astype(str)
        if "name" not in df.columns:
            df["name"] = "N/A"

        # 只保留有效股票（6位代码）
        df["symbol"] = df["symbol"].astype(str).str.zfill(6)
        df = df[df["symbol"].str.match(r"^\d{6}$")].copy()

        # 数值转换
        for col in ["pe", "pb", "total_mv"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce")

        # 过滤无效 PE（负PE无法比较，过滤掉亏损股）
        if "pe" in df.columns:
            df = df[df["pe"] > 0].copy()

        # 限制数量
        df = df.head(MAX_PEERS).reset_index(drop=True)

        logger.info("[行业] %s 成分股数量: %d", board_name, len(df))
        return df[["symbol", "name"] + [c for c in ["pe", "pb", "total_mv"] if c in df.columns]]

    except Exception as e:
        logger.warning("[行业] 获取 %s 成分股失败: %s", board_name, e)
        return None


# ---------------------------------------------------------------------------
# 核心分析入口
# ---------------------------------------------------------------------------

def analyze_industry_position(
    symbol: str,
    industry_name: str,
    current_pe: Optional[float],
    current_pb: Optional[float],
    current_market_cap: Optional[float],
) -> dict[str, Any]:
    """
    分析目标股票在行业内的估值分位位置。

    Args:
        symbol:             股票代码
        industry_name:      行业名称
        current_pe:         当前 PE(LYR)
        current_pb:         当前 PB
        current_market_cap: 当前总市值（亿元）

    Returns:
        行业分位分析结果字典：
          industry_name:  行业名称
          board_name:     东方财富板块名称
          peer_count:     同行业股票数量
          pe_peers:       [行业内所有有效PE列表]
          pb_peers:       [行业内所有有效PB列表]
          pe_industry_pct:   PE在行业内的百分位（0~100）
          pb_industry_pct:   PB在行业内的百分位
          pe_industry_mean:  行业PE均值
          pe_industry_median:行业PE中位数
          pb_industry_mean:  行业PB均值
          industry_zone:     行业估值区间描述
          top_peers:         估值最低的前5个同行（name, symbol, pe, pb）
    """
    result: dict[str, Any] = {
        "industry_name": industry_name,
        "fetch_success": False,
    }

    peers_df = fetch_industry_peers(industry_name)
    if peers_df is None or peers_df.empty:
        return result

    board_name = _find_industry_board(industry_name)
    result["board_name"]  = board_name or industry_name
    result["peer_count"]  = len(peers_df)

    # ── PE 行业分位 ──────────────────────────────────────────────────────
    if "pe" in peers_df.columns and current_pe is not None:
        pe_list = peers_df["pe"].dropna().tolist()
        pe_list = [p for p in pe_list if 0 < p < 300]   # 过滤极端值

        if pe_list:
            result["pe_peers"]          = [round(p, 1) for p in pe_list]
            result["pe_industry_mean"]   = round(sum(pe_list) / len(pe_list), 1)
            result["pe_industry_median"] = round(sorted(pe_list)[len(pe_list) // 2], 1)
            result["pe_industry_pct"]    = _pct_rank(pe_list, current_pe)

            pct = result["pe_industry_pct"]
            if pct <= 20:
                result["pe_industry_zone"] = "行业低估（便宜）"
            elif pct <= 40:
                result["pe_industry_zone"] = "低于行业均值"
            elif pct <= 60:
                result["pe_industry_zone"] = "行业中等"
            elif pct <= 80:
                result["pe_industry_zone"] = "高于行业均值"
            else:
                result["pe_industry_zone"] = "行业高估（贵）"

    # ── PB 行业分位 ──────────────────────────────────────────────────────
    if "pb" in peers_df.columns and current_pb is not None:
        pb_list = peers_df["pb"].dropna().tolist()
        pb_list = [p for p in pb_list if 0 < p < 100]

        if pb_list:
            result["pb_peers"]         = [round(p, 2) for p in pb_list]
            result["pb_industry_mean"]  = round(sum(pb_list) / len(pb_list), 2)
            result["pb_industry_pct"]   = _pct_rank(pb_list, current_pb)
            result["pb_industry_zone"]  = (
                "行业低估" if result["pb_industry_pct"] <= 20
                else "低于均值" if result["pb_industry_pct"] <= 40
                else "行业中等" if result["pb_industry_pct"] <= 60
                else "高于均值" if result["pb_industry_pct"] <= 80
                else "行业高估"
            )

    # ── 同行业估值最低的前5只（PE最小）───────────────────────────────────
    if "pe" in peers_df.columns:
        low_pe = peers_df[peers_df["pe"] > 0].nsmallest(5, "pe")
        result["top_peers"] = low_pe[["symbol", "name", "pe"] + (["pb"] if "pb" in low_pe.columns else [])].to_dict("records")

    result["fetch_success"] = True
    logger.info(
        "[行业] %s 行业分位分析完成：PE分位=%.1f%% (%s), PB分位=%.1f%%",
        symbol,
        result.get("pe_industry_pct", float("nan")),
        result.get("pe_industry_zone", "N/A"),
        result.get("pb_industry_pct", float("nan")),
    )
    return result
