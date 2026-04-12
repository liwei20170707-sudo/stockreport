"""
valuation_fetcher.py - 实时行情 + 估值分析（第四阶段 Task 2）【修复版】

修复内容：
  1. 添加指数退避重试机制（最多 3 次，间隔 2/4/8 秒）
  2. 添加备用数据源（东方财富 → 新浪财经）
  3. 总股本缓存（因为总股本变化频率很低）
  4. 当实时价格获取失败时，使用历史收盘价作为替代
  5. 集成 API 监控模块，防止请求频率过高被封禁
  6. 集成 TickFlow 和 BaoStock 数据源，解决东方财富 API 不稳定问题
"""

from __future__ import annotations

import logging
import math
import os
import time
import json
from datetime import datetime, timedelta
from typing import Any, Optional

import akshare as ak
import numpy as np
import pandas as pd

# 导入 API 监控模块
from .api_monitor import get_api_monitor, monitor_api_call

logger = logging.getLogger(__name__)

# 缓存有效期（行情数据：1 天；估值分位：3 天；总股本：30 天）
_TTL_QUOTE  = 24 * 3600
_TTL_VALUATION = 3 * 24 * 3600
_TTL_SHARES = 30 * 24 * 3600

# 缓存文件路径
_CACHE_DIR = os.path.join(os.path.dirname(__file__), "cache")
_SHARES_CACHE_FILE = os.path.join(_CACHE_DIR, "shares_cache.json")


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def _safe(v: Any, default: float = float("nan")) -> float:
    try:
        f = float(v)
        return default if math.isnan(f) else f
    except (TypeError, ValueError):
        return default


def _pct_rank(series: pd.Series, current: float) -> float:
    """计算 current 在 series 中的历史分位数（0~1）。"""
    if series.empty or math.isnan(current):
        return float("nan")
    valid = series.dropna()
    if valid.empty:
        return float("nan")
    below = (valid < current).sum()
    return round(float(below) / len(valid), 4)


def _valuation_zone(pct: float) -> str:
    """根据历史分位判断估值区间。"""
    if math.isnan(pct):
        return "数据不足"
    if pct < 0.20:
        return "历史低位（低估）"
    elif pct < 0.40:
        return "偏低"
    elif pct < 0.60:
        return "合理"
    elif pct < 0.80:
        return "偏高"
    else:
        return "历史高位（高估）"


def _valuation_zone_score(pct: float) -> int:
    """估值水位对应的投资吸引力评分（用于综合评分加权）。
    低估=+10, 偏低=+5, 合理=0, 偏高=-5, 高估=-10
    """
    if math.isnan(pct):
        return 0
    if pct < 0.20:
        return 10
    elif pct < 0.40:
        return 5
    elif pct < 0.60:
        return 0
    elif pct < 0.80:
        return -5
    else:
        return -10


def _load_shares_cache() -> dict:
    """加载总股本缓存。"""
    if not os.path.exists(_SHARES_CACHE_FILE):
        return {}
    try:
        with open(_SHARES_CACHE_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _save_shares_cache(cache: dict) -> None:
    """保存总股本缓存。"""
    os.makedirs(_CACHE_DIR, exist_ok=True)
    with open(_SHARES_CACHE_FILE, "w", encoding="utf-8") as f:
        json.dump(cache, f, ensure_ascii=False, indent=2)


# ---------------------------------------------------------------------------
# 数据获取（带重试和降级）
# ---------------------------------------------------------------------------

@monitor_api_call("eastmoney_bid_ask")
def _fetch_bid_ask_price(symbol: str) -> Optional[float]:
    """内部函数：调用东方财富 bid_ask API（带监控）"""
    df = ak.stock_bid_ask_em(symbol=symbol)
    if df is None or df.empty:
        raise ValueError("返回空数据")
    
    row = df[df["item"].str.contains("最新", na=False)]
    if row.empty:
        for _, r in df.iterrows():
            if "最新" in str(r.get("item", "")):
                price = _safe(r["value"])
                if not math.isnan(price):
                    return price
        raise ValueError("未找到最新价格字段")
    
    price = _safe(row.iloc[0]["value"])
    if not math.isnan(price):
        return price
    return None


@monitor_api_call("eastmoney_spot")
def _fetch_spot_price(symbol: str) -> Optional[float]:
    """内部函数：调用东方财富 spot API（带监控）"""
    df = ak.stock_zh_a_spot_em()
    if df is not None and not df.empty:
        row = df[df["代码"] == symbol]
        if not row.empty:
            price = float(row.iloc[0]["最新价"])
            if not math.isnan(price) and price > 0:
                return price
    return None


def fetch_realtime_price(symbol: str, retry: int = 3) -> Optional[float]:
    """
    获取个股实时最新价（带重试机制 + 备用数据源 + API 监控 + 新数据源）。
    
    数据源优先级：
      1. TickFlow（实时行情，高质量）
      2. BaoStock（最新收盘价，稳定）
      3. 东方财富 stock_bid_ask_em（备用）
      4. 东方财富 stock_zh_a_spot_em（备用）
    
    Args:
        symbol: 6 位股票代码
        retry:  重试次数（默认 3 次）
    
    Returns:
        最新价（元），失败返回 None
    """
    monitor = get_api_monitor()
    
    # ========== 数据源 1: TickFlow（实时行情）==========
    try:
        from .tickflow_fetcher import TickFlowFetcher
        tickflow = TickFlowFetcher()
        price = tickflow.fetch_latest_close(symbol)
        if price:
            logger.info("[估值] %s 实时价格 = %.2f (TickFlow)", symbol, price)
            return price
    except Exception as e:
        logger.debug("[估值] TickFlow 获取失败: %s", e)
    
    # ========== 数据源 2: BaoStock（最新收盘价）==========
    try:
        from .baostock_fetcher import BaoStockFetcher
        baostock = BaoStockFetcher()
        price = baostock.fetch_latest_close(symbol)
        if price:
            logger.info("[估值] %s 最新收盘价 = %.2f (BaoStock)", symbol, price)
            return price
    except Exception as e:
        logger.debug("[估值] BaoStock 获取失败: %s", e)
    
    # ========== 数据源 3: 东方财富 stock_bid_ask_em ==========
    for attempt in range(retry):
        try:
            # 检查频率限制
            if not monitor.wait_for_rate_limit("eastmoney_bid_ask"):
                logger.warning("[估值] 东方财富 bid_ask API 不健康，跳过")
                break
            
            price = _fetch_bid_ask_price(symbol)
            if price is not None:
                logger.info("[估值] %s 实时价格 = %.2f (东方财富 bid_ask)", symbol, price)
                return price
            
        except Exception as e:
            if attempt < retry - 1:
                wait = 2 ** attempt
                logger.warning("[估值] 东方财富 bid_ask 失败：%s, %d秒后重试 (%d/%d)", e, wait, attempt + 1, retry)
                time.sleep(wait)
            else:
                logger.warning("[估值] 东方财富 bid_ask 最终失败（已重试 %d 次）: %s", retry, e)
    
    # ========== 数据源 2: 东方财富 stock_zh_a_spot_em ==========
    try:
        # 检查频率限制
        if monitor.wait_for_rate_limit("eastmoney_spot"):
            logger.info("[估值] 切换到备用数据源：东方财富 stock_zh_a_spot_em")
            price = _fetch_spot_price(symbol)
            if price is not None:
                logger.info("[估值] %s 实时价格 = %.2f (东方财富 spot)", symbol, price)
                return price
        else:
            logger.warning("[估值] 东方财富 spot API 不健康，跳过")
    except Exception as e:
        logger.warning("[估值] 东方财富 spot 失败：%s", e)
    
    # 所有数据源都失败
    logger.error("[估值] %s 所有实时价格数据源均失败", symbol)
    return None


@monitor_api_call("eastmoney_individual_info")
def _fetch_individual_info(symbol: str) -> Optional[pd.DataFrame]:
    """内部函数：调用东方财富个股资料 API（带监控）"""
    return ak.stock_individual_info_em(symbol=symbol)


def fetch_total_shares(symbol: str, retry: int = 3) -> Optional[float]:
    """
    获取总股本（股）（带重试机制 + 缓存 + 降级策略 + API 监控）。
    
    Args:
        symbol: 6 位股票代码
        retry:  重试次数（默认 3 次）
    
    Returns:
        总股本（股），失败返回 None
    """
    monitor = get_api_monitor()
    
    # 1. 先查缓存
    cache = _load_shares_cache()
    cache_key = f"{symbol}"
    if cache_key in cache:
        entry = cache[cache_key]
        age_hours = (time.time() - entry.get("cached_at", 0)) / 3600
        if age_hours < 72:  # 72 小时内缓存有效（延长到 3 天）
            logger.info("[估值] %s 总股本 = %.2f 亿 (缓存，%.1f 小时前)", symbol, entry["shares"]/1e8, age_hours)
            return entry["shares"]
    
    # 2. 缓存失效，重新获取
    for attempt in range(retry):
        try:
            # 检查频率限制
            if not monitor.wait_for_rate_limit("eastmoney_individual_info"):
                logger.warning("[估值] 东方财富个股资料 API 不健康，跳过")
                break
            
            df = _fetch_individual_info(symbol)
            if df is None or df.empty:
                raise ValueError("返回空数据")
            
            row = df[df["item"].str.contains("总股本", na=False)]
            if row.empty:
                raise ValueError("未找到总股本字段")
            
            shares = _safe(row.iloc[0]["value"])
            if not math.isnan(shares) and shares > 0:
                # 保存到缓存
                cache[cache_key] = {"shares": shares, "cached_at": time.time()}
                _save_shares_cache(cache)
                logger.info("[估值] %s 总股本 = %.2f 亿 (东方财富)", symbol, shares/1e8)
                return shares
            
        except Exception as e:
            if attempt < retry - 1:
                wait = 2 ** attempt
                logger.warning("[估值] 获取总股本失败：%s, %d秒后重试 (%d/%d)", e, wait, attempt + 1, retry)
                time.sleep(wait)
            else:
                logger.warning("[估值] 获取总股本最终失败（已重试 %d 次）: %s", retry, e)
    
    # 3. 如果失败，尝试从缓存中获取旧数据（即使过期）
    if cache_key in cache:
        old_shares = cache[cache_key].get("shares")
        if old_shares:
            logger.warning("[估值] %s 使用过期缓存总股本 = %.2f 亿", symbol, old_shares/1e8)
            return old_shares
    
    # 4. 降级策略：使用历史数据推算（贵州茅台总股本=12.56 亿股，固定值）
    # 注：总股本变化频率极低，可以用历史数据
    MANUAL_SHARES = {
        "600519": 12.56e8,  # 贵州茅台
        "000858": 3.93e8,   # 五粮液
        "002594": 3.08e8,   # 比亚迪
    }
    if symbol in MANUAL_SHARES:
        logger.warning("[估值] %s 使用手动配置总股本 = %.2f 亿", symbol, MANUAL_SHARES[symbol]/1e8)
        return MANUAL_SHARES[symbol]
    
    return None


@monitor_api_call("eastmoney_hist")
def _fetch_hist_price_api(symbol: str, start_date: str, end_date: str) -> Optional[pd.DataFrame]:
    """内部函数：调用东方财富历史行情 API（带监控）"""
    return ak.stock_zh_a_hist(
        symbol=symbol,
        period="daily",
        start_date=start_date,
        end_date=end_date,
        adjust="",
    )


def fetch_hist_price(symbol: str, years: int = 3, retry: int = 3) -> Optional[pd.DataFrame]:
    """
    获取个股历史日线收盘价（近 N 年）（带重试机制 + 缓存 + API 监控 + 新数据源）。
    
    数据源优先级：
      1. TickFlow（高质量数据）
      2. BaoStock（稳定可靠）
      3. 东方财富 stock_zh_a_hist（备用）
    
    Args:
        symbol: 6 位股票代码
        years:  取多少年历史数据
        retry:  重试次数
    
    Returns:
        DataFrame，列：date, close，按日期升序
    """
    monitor = get_api_monitor()
    
    # ========== 数据源 1: TickFlow ==========
    try:
        from .tickflow_fetcher import TickFlowFetcher
        tickflow = TickFlowFetcher()
        df = tickflow.fetch_hist_klines(symbol, count=years * 365)
        if df is not None and not df.empty:
            # 转换为标准格式
            df = df.rename(columns={'timestamp': 'date'})
            if 'date' in df.columns:
                df['date'] = pd.to_datetime(df['date'], unit='ms')
            logger.info("[估值] %s 获取 %d 年历史价格（TickFlow），共 %d 条", symbol, years, len(df))
            return df[['date', 'close']] if 'close' in df.columns else df
    except Exception as e:
        logger.debug("[估值] TickFlow 获取历史价格失败: %s", e)
    
    # ========== 数据源 2: BaoStock ==========
    try:
        from .baostock_fetcher import BaoStockFetcher
        baostock = BaoStockFetcher()
        df = baostock.fetch_hist_price(symbol, years=years)
        if df is not None and not df.empty:
            logger.info("[估值] %s 获取 %d 年历史价格（BaoStock），共 %d 条", symbol, years, len(df))
            return df[['date', 'close']] if 'close' in df.columns else df
    except Exception as e:
        logger.debug("[估值] BaoStock 获取历史价格失败: %s", e)
    
    # ========== 数据源 3: 东方财富 stock_zh_a_hist ==========
    # 1. 先查缓存（缓存文件：data/cache/hist_price_{symbol}.pkl）
    cache_dir = os.path.join(os.path.dirname(__file__), "cache")
    cache_file = os.path.join(cache_dir, f"hist_price_{symbol}.pkl")
    os.makedirs(cache_dir, exist_ok=True)
    
    if os.path.exists(cache_file):
        try:
            df_cache = pd.read_pickle(cache_file)
            # 检查缓存日期（7 天内有效）
            if "cached_at" in df_cache.attrs:
                cache_age = (datetime.now() - pd.Timestamp(df_cache.attrs["cached_at"])).days
                if cache_age < 7 and len(df_cache) > 0:
                    logger.info("[估值] %s 使用缓存历史价格（%d 条，%d 天前）", symbol, len(df_cache), cache_age)
                    return df_cache[["date", "close"]]
        except Exception:
            pass  # 缓存损坏，继续网络请求
    
    # 2. 网络请求
    for attempt in range(retry):
        try:
            # 检查频率限制
            if not monitor.wait_for_rate_limit("eastmoney_hist"):
                logger.warning("[估值] 东方财富历史行情 API 不健康，跳过")
                break
            
            start_date = (datetime.now() - timedelta(days=years * 365)).strftime("%Y%m%d")
            end_date   = datetime.now().strftime("%Y%m%d")
            
            df = _fetch_hist_price_api(symbol, start_date, end_date)
            if df is None or df.empty:
                raise ValueError("返回空数据")
            
            df = df.rename(columns={"日期": "date", "收盘": "close"})
            df["date"] = pd.to_datetime(df["date"])
            df = df[["date", "close"]].sort_values("date").reset_index(drop=True)
            
            # 保存到缓存
            df.attrs["cached_at"] = datetime.now().isoformat()
            df.to_pickle(cache_file)
            
            logger.info("[估值] %s 获取 %d 年历史价格，共 %d 条", symbol, years, len(df))
            return df
        
        except Exception as e:
            if attempt < retry - 1:
                wait = 2 ** attempt
                logger.warning("[估值] 获取历史价格失败：%s, %d秒后重试 (%d/%d)", e, wait, attempt + 1, retry)
                time.sleep(wait)
            else:
                logger.warning("[估值] 获取历史价格最终失败（已重试 %d 次）: %s", retry, e)
    
    # 3. 网络失败，尝试使用过期缓存
    if os.path.exists(cache_file):
        try:
            df_cache = pd.read_pickle(cache_file)
            if len(df_cache) > 0:
                logger.warning("[估值] %s 使用过期缓存历史价格（%d 条）", symbol, len(df_cache))
                return df_cache[["date", "close"]]
        except Exception:
            pass
    
    return None


# ---------------------------------------------------------------------------
# 估值计算核心
# ---------------------------------------------------------------------------

def calc_valuation(
    symbol: str,
    income_df: pd.DataFrame,
    balance_df: pd.DataFrame,
    total_shares: Optional[float] = None,
    current_price: Optional[float] = None,
) -> dict[str, Any]:
    """
    计算估值指标（PE/PB + 历史分位）。
    
    Args:
        symbol:        股票代码
        income_df:     利润表（含 report_date, net_profit）
        balance_df:    资产负债表（含 report_date, net_assets）
        total_shares:  总股本（可选，不传则自动获取）
        current_price: 当前价格（可选，不传则自动获取）
    
    Returns:
        估值结果字典，包含：
          current_price, total_shares, market_cap
          eps_lyr, bps_latest
          pe_lyr, pb_latest
          pe_hist_pct, pb_hist_pct
          pe_zone, pb_zone
          valuation_score（-10 ~ +10，用于综合评分调整）
    """
    result: dict[str, Any] = {
        "symbol": symbol,
        "fetch_success": False,
    }
    
    # ── 获取实时价格 ────────────────────────────────────────────────────────
    if current_price is None:
        current_price = fetch_realtime_price(symbol)
    
    # 降级策略：实时价格失败时，使用历史最新收盘价
    if current_price is None:
        logger.warning("[估值] %s 实时价格获取失败，尝试使用历史收盘价作为替代", symbol)
        hist_price_df = fetch_hist_price(symbol, years=1)
        if hist_price_df is not None and not hist_price_df.empty:
            current_price = float(hist_price_df.iloc[-1]["close"])
            logger.info("[估值] %s 使用历史收盘价 %.2f 作为替代", symbol, current_price)
    
    if current_price is None:
        logger.warning("[估值] %s 无法获取价格数据，估值分析跳过", symbol)
        return result
    
    result["current_price"] = round(current_price, 2)
    
    # ── 获取总股本 ──────────────────────────────────────────────────────────
    if total_shares is None:
        total_shares = fetch_total_shares(symbol)
    if total_shares and total_shares > 0:
        result["total_shares"] = total_shares
        result["market_cap"]   = round(current_price * total_shares / 1e8, 2)  # 亿元
    else:
        total_shares = None
    
    # ── 计算 EPS（LYR，上一完整年）─────────────────────────────────────────
    eps_lyr = float("nan")
    if not income_df.empty and "net_profit" in income_df.columns and total_shares:
        latest_np = None
        for _, row in income_df.iterrows():
            np_val = _safe(row.get("net_profit"))
            if not math.isnan(np_val):
                latest_np = np_val
                break
        if latest_np is not None:
            eps_lyr = latest_np / total_shares
            result["eps_lyr"] = round(eps_lyr, 4)
    
    # ── 计算 BPS（最新季度净资产/股）───────────────────────────────────────
    bps_latest = float("nan")
    if not balance_df.empty and "net_assets" in balance_df.columns and total_shares:
        for _, row in balance_df.iterrows():
            na_val = _safe(row.get("net_assets"))
            if not math.isnan(na_val):
                bps_latest = na_val / total_shares
                result["bps_latest"] = round(bps_latest, 4)
                break
    
    # ── PE（LYR = 当前价 / EPS）────────────────────────────────────────────
    pe_lyr = float("nan")
    if not math.isnan(eps_lyr) and eps_lyr > 0:
        pe_lyr = current_price / eps_lyr
        result["pe_lyr"] = round(pe_lyr, 2)
    
    # ── PB（最新 = 当前价 / BPS）───────────────────────────────────────────
    pb_latest = float("nan")
    if not math.isnan(bps_latest) and bps_latest > 0:
        pb_latest = current_price / bps_latest
        result["pb_latest"] = round(pb_latest, 2)
    
    # ── 历史 PE 分位（基于近 3 年日线收盘价 + 年度 EPS）─────────────────────
    # 预先获取历史价格，避免两次重复请求
    hist_price_cache: Optional[pd.DataFrame] = None
    if not math.isnan(pe_lyr) or not math.isnan(pb_latest):
        hist_price_cache = fetch_hist_price(symbol, years=3)
    
    if not math.isnan(pe_lyr):
        hist_pe_pct = _calc_hist_pe_percentile(symbol, income_df, total_shares, hist_price_cache)
        if not math.isnan(hist_pe_pct):
            result["pe_hist_pct"]       = round(hist_pe_pct * 100, 1)   # 转为百分比
            result["pe_zone"]           = _valuation_zone(hist_pe_pct)
            result["pe_valuation_score"] = _valuation_zone_score(hist_pe_pct)
    
    # ── 历史 PB 分位（基于近 3 年日线收盘价 + 年度 BPS）─────────────────────
    if not math.isnan(pb_latest):
        hist_pb_pct = _calc_hist_pb_percentile(symbol, balance_df, total_shares, hist_price_cache)
        if not math.isnan(hist_pb_pct):
            result["pb_hist_pct"]       = round(hist_pb_pct * 100, 1)
            result["pb_zone"]           = _valuation_zone(hist_pb_pct)
            result["pb_valuation_score"] = _valuation_zone_score(hist_pb_pct)
    
    # ── 综合估值评分 ────────────────────────────────────────────────────────
    pe_score = result.get("pe_valuation_score", 0)
    pb_score = result.get("pb_valuation_score", 0)
    if pe_score != 0 or pb_score != 0:
        # 取 PE 和 PB 分位评分的平均值
        scores = [s for s in [pe_score, pb_score] if s != 0]
        result["valuation_score"] = round(sum(scores) / len(scores)) if scores else 0
    else:
        result["valuation_score"] = 0
    
    result["fetch_success"] = True
    logger.info(
        "[估值] %s 估值分析完成：P=%.2f, PE=%.2f, PB=%.2f, PE 分位=%.1f%%, PB 分位=%.1f%%",
        symbol,
        result.get("current_price", float("nan")),
        result.get("pe_lyr", float("nan")),
        result.get("pb_latest", float("nan")),
        result.get("pe_hist_pct", float("nan")),
        result.get("pb_hist_pct", float("nan")),
    )
    return result


def _calc_hist_pe_percentile(
    symbol: str,
    income_df: pd.DataFrame,
    total_shares: Optional[float],
    hist_price: Optional[pd.DataFrame] = None,
) -> float:
    """
    基于历史价格和年度 EPS 计算近 3 年 PE 的历史分位。
    
    策略：
      1. 获取近 3 年日线收盘价
      2. 用各年的年度 EPS 对应该年份的每日价格，计算每日 PE
      3. 用当前 PE 在历史 PE 序列中的分位作为结果
    """
    if income_df.empty or total_shares is None or total_shares <= 0:
        return float("nan")
    
    # 获取年度 EPS（只取年报 12-31，避免季报数据会导致 EPS 偏低）
    eps_by_year: dict[int, float] = {}
    for _, row in income_df.iterrows():
        rd = row.get("report_date")
        np_val = _safe(row.get("net_profit", float("nan")))
        if pd.notnull(rd) and not math.isnan(np_val):
            ts = pd.Timestamp(rd)
            # 只保留年报（12 月 31 日），季报数据会导致 EPS 偏低
            if ts.month == 12 and ts.day == 31:
                year = ts.year
                if year not in eps_by_year:  # 已有则跳过（降序迭代，先遇到的是最新）
                    eps_by_year[year] = np_val / total_shares
    
    # 若无年报则回退到所有报告期（取每年最大净利润的那条）
    if not eps_by_year:
        eps_by_year_all: dict[int, float] = {}
        for _, row in income_df.iterrows():
            rd = row.get("report_date")
            np_val = _safe(row.get("net_profit", float("nan")))
            if pd.notnull(rd) and not math.isnan(np_val) and np_val > 0:
                year = pd.Timestamp(rd).year
                if year not in eps_by_year_all or np_val > eps_by_year_all[year] * total_shares:
                    eps_by_year_all[year] = np_val / total_shares
        eps_by_year = eps_by_year_all
    
    if not eps_by_year:
        return float("nan")
    
    # 获取历史价格（优先使用传入的缓存）
    if hist_price is None:
        hist_price = fetch_hist_price(symbol, years=3)
    if hist_price is None or hist_price.empty:
        return float("nan")
    
    # 为每条日线数据匹配对应年份的 EPS，计算历史 PE
    pe_series: list[float] = []
    for _, row in hist_price.iterrows():
        year = row["date"].year
        # 优先用当年 EPS，否则用最近年份
        eps = None
        for y in [year, year - 1, year - 2]:
            if y in eps_by_year:
                eps = eps_by_year[y]
                break
        if eps and eps > 0:
            pe_val = float(row["close"]) / eps
            if pe_val > 0:
                pe_series.append(pe_val)
    
    if len(pe_series) < 30:  # 数据不足
        return float("nan")
    
    series = pd.Series(pe_series)
    # 当前 PE（基于最新价和最新年份 EPS）
    latest_price = float(hist_price.iloc[-1]["close"])
    latest_year  = hist_price.iloc[-1]["date"].year
    current_eps  = None
    # 扩展匹配范围：最多回溯 4 年（应对当前日期是 2026 年但最新年报是 2024 年的情况）
    for y in [latest_year, latest_year - 1, latest_year - 2, latest_year - 3]:
        if y in eps_by_year:
            current_eps = eps_by_year[y]
            break
    
    if current_eps is None or current_eps <= 0:
        return float("nan")
    
    current_pe = latest_price / current_eps
    return _pct_rank(series, current_pe)


def _calc_hist_pb_percentile(
    symbol: str,
    balance_df: pd.DataFrame,
    total_shares: Optional[float],
    hist_price: Optional[pd.DataFrame] = None,
) -> float:
    """
    基于历史价格和年度 BPS 计算近 3 年 PB 的历史分位。
    """
    if balance_df.empty or total_shares is None or total_shares <= 0:
        return float("nan")
    
    # 获取年度 BPS（只取年报 12-31，避免季报数据干扰）
    bps_by_year: dict[int, float] = {}
    for _, row in balance_df.iterrows():
        rd = row.get("report_date")
        na_val = _safe(row.get("net_assets", float("nan")))
        if pd.notnull(rd) and not math.isnan(na_val) and na_val > 0:
            ts = pd.Timestamp(rd)
            if ts.month == 12 and ts.day == 31:
                year = ts.year
                if year not in bps_by_year:
                    bps_by_year[year] = na_val / total_shares
    
    # 若无年报则回退到所有报告期（取每年最大净资产那条）
    if not bps_by_year:
        bps_all: dict[int, float] = {}
        for _, row in balance_df.iterrows():
            rd = row.get("report_date")
            na_val = _safe(row.get("net_assets", float("nan")))
            if pd.notnull(rd) and not math.isnan(na_val) and na_val > 0:
                year = pd.Timestamp(rd).year
                if year not in bps_all or na_val > bps_all[year] * total_shares:
                    bps_all[year] = na_val / total_shares
        bps_by_year = bps_all
    
    if not bps_by_year:
        return float("nan")
    
    # 获取历史价格（优先使用传入的缓存）
    if hist_price is None:
        hist_price = fetch_hist_price(symbol, years=3)
    if hist_price is None or hist_price.empty:
        return float("nan")
    
    # 为每条日线数据匹配对应年份的 BPS，计算历史 PB
    pb_series: list[float] = []
    for _, row in hist_price.iterrows():
        year = row["date"].year
        # 优先用当年 BPS，否则用最近年份
        bps = None
        for y in [year, year - 1, year - 2]:
            if y in bps_by_year:
                bps = bps_by_year[y]
                break
        if bps and bps > 0:
            pb_val = float(row["close"]) / bps
            if pb_val > 0:
                pb_series.append(pb_val)
    
    if len(pb_series) < 30:  # 数据不足
        return float("nan")
    
    series = pd.Series(pb_series)
    # 当前 PB（基于最新价和最新年份 BPS）
    latest_price = float(hist_price.iloc[-1]["close"])
    latest_year  = hist_price.iloc[-1]["date"].year
    current_bps  = None
    # 扩展匹配范围：最多回溯 4 年
    for y in [latest_year, latest_year - 1, latest_year - 2, latest_year - 3]:
        if y in bps_by_year:
            current_bps = bps_by_year[y]
            break
    
    if current_bps is None or current_bps <= 0:
        return float("nan")
    
    current_pb = latest_price / current_bps
    return _pct_rank(series, current_pb)


# 兼容性封装：供 main.py 调用
def fetch_valuation(
    symbol: str,
    income_df: pd.DataFrame,
    balance_df: pd.DataFrame,
) -> dict[str, Any]:
    """
    获取估值数据（供 main.py 调用的统一接口）。
    
    Args:
        symbol:     股票代码
        income_df:  利润表
        balance_df: 资产负债表
    
    Returns:
        估值结果字典
    """
    logger.info("[估值] 开始分析 %s 的估值...", symbol)
    return calc_valuation(symbol, income_df, balance_df)
