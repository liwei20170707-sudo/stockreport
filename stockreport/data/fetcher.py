"""
fetcher.py - 数据获取模块
负责股票代码验证、财报数据抓取、数据清洗
数据源：AkShare（新浪财经/东方财富），全部免费接口
"""

import time
import logging
import os
from typing import Optional
from datetime import datetime

import akshare as ak
import pandas as pd
import numpy as np

import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from config.settings import (
    REQUEST_INTERVAL, MAX_RETRY, REPORT_YEARS
)

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────
#  工具函数
# ─────────────────────────────────────────

def _retry(func, *args, retries: int = MAX_RETRY, **kwargs):
    """带重试机制的函数调用"""
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            last_err = e
            logger.warning(f"第 {attempt}/{retries} 次调用失败: {e}")
            if attempt < retries:
                time.sleep(REQUEST_INTERVAL * attempt)
    raise RuntimeError(f"重试 {retries} 次后仍失败: {last_err}") from last_err


def _to_float(val) -> Optional[float]:
    """将各种格式的数值转换为 float，失败返回 None"""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        return None if np.isnan(float(val)) else float(val)
    try:
        s = str(val).replace(",", "").replace("%", "").replace(" ", "")
        s = s.replace("--", "").replace("—", "").replace("－", "")
        if s in ("", "-", "nan", "None", "NaN"):
            return None
        return float(s)
    except (ValueError, TypeError):
        return None


def _get_sina_stock_code(symbol: str) -> str:
    """
    将6位股票代码转换为新浪财经格式（如 600519 -> sh600519）

    Args:
        symbol: 6位股票代码

    Returns:
        新浪格式代码（sh/sz/bj 前缀）
    """
    s = symbol.strip().zfill(6)
    if s.startswith(("60", "68", "90")):
        return f"sh{s}"
    elif s.startswith(("00", "30", "20")):
        return f"sz{s}"
    elif s.startswith(("43", "83", "87", "88")):
        return f"bj{s}"
    else:
        return f"sh{s}"  # 默认上交所


def _normalize_symbol(symbol: str) -> str:
    """标准化股票代码（去后缀、补零到6位）"""
    s = symbol.strip().upper()
    if "." in s:
        s = s.split(".")[0]
    return s.zfill(6)


# ─────────────────────────────────────────
#  股票代码验证
# ─────────────────────────────────────────

def validate_stock(symbol: str) -> dict:
    """
    验证股票代码是否为有效 A 股，并返回基本信息。

    Args:
        symbol: 股票代码（支持：600519、600519.SH、贵州茅台）

    Returns:
        dict: {valid, symbol, name, market, status, error}
    """
    code = _normalize_symbol(symbol)

    try:
        logger.info(f"正在验证股票代码: {code}")
        df = _retry(ak.stock_info_a_code_name)

        matched = df[df["code"] == code]
        if matched.empty and not symbol.strip().isdigit():
            matched = df[df["name"].str.contains(symbol.strip(), na=False)]

        if matched.empty:
            return {"valid": False, "symbol": code, "name": "", "market": "", "status": "", "error": f"未找到股票代码 {code}"}

        row = matched.iloc[0]
        name = str(row.get("name", "未知"))

        if code.startswith(("60", "68", "90")):
            market = "SH"
        elif code.startswith(("00", "30", "20")):
            market = "SZ"
        elif code.startswith(("43", "83", "87", "88")):
            market = "BJ"
        else:
            market = "未知"

        status = "ST" if "ST" in name.upper() else "正常"

        # 获取行业信息（使用 industry_mapper，优先手动映射表）
        industry = ""
        try:
            from data.industry_mapper import get_stock_industry
            industry = get_stock_industry(code) or ""
        except Exception as _e:
            logger.debug(f"获取行业信息失败（非致命）: {_e}")

        logger.info(f"股票验证成功: {code} {name} ({market}) 行业={industry or 'N/A'}")
        return {
            "valid": True, "symbol": code, "name": name,
            "market": market, "status": status,
            "industry": industry, "error": "",
        }

    except Exception as e:
        logger.error(f"股票验证失败: {e}")
        return {"valid": False, "symbol": code, "name": "", "market": "", "status": "", "industry": "", "error": str(e)}


# ─────────────────────────────────────────
#  利润表
# ─────────────────────────────────────────

def fetch_income_statement(symbol: str) -> pd.DataFrame:
    """
    获取利润表（近 N 年年报）。
    使用新浪财经接口，数据稳定。

    Args:
        symbol: 6位股票代码

    Returns:
        DataFrame，列：report_date, revenue, net_profit, net_profit_excl
        按 report_date 降序，最多 REPORT_YEARS 行
    """
    logger.info(f"[{symbol}] 获取利润表...")
    time.sleep(REQUEST_INTERVAL)

    sina_code = _get_sina_stock_code(symbol)
    df = _retry(ak.stock_financial_report_sina, stock=sina_code, symbol="利润表")

    if df is None or df.empty:
        raise ValueError("利润表数据为空")

    # 真实列名（已验证）
    col_map = {
        "报告日": "report_date",
        "营业总收入": "revenue",
        "营业收入": "revenue_alt",
        "营业成本": "cost_of_goods",                    # 用于计算毛利率
        "归属于母公司所有者的净利润": "net_profit",
        "净利润": "net_profit_alt",
        "扣除非经常性损益后的净利润": "net_profit_excl",
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

    # revenue 优先用营业总收入，没有则用营业收入
    if "revenue" not in df.columns and "revenue_alt" in df.columns:
        df["revenue"] = df["revenue_alt"]

    # net_profit 优先用归母净利润
    if "net_profit" not in df.columns and "net_profit_alt" in df.columns:
        df["net_profit"] = df["net_profit_alt"]

    # 日期处理：报告日格式为 20231231
    df["report_date"] = pd.to_datetime(df["report_date"].astype(str), format="%Y%m%d", errors="coerce")

    # 只保留年报（12月31日）
    df = df[df["report_date"].dt.month == 12].copy()
    df = df.sort_values("report_date", ascending=False).head(REPORT_YEARS).reset_index(drop=True)

    for col in ["revenue", "net_profit", "net_profit_excl", "cost_of_goods"]:
        if col in df.columns:
            df[col] = df[col].apply(_to_float)

    keep = ["report_date"] + [c for c in ["revenue", "net_profit", "net_profit_excl", "cost_of_goods"] if c in df.columns]
    logger.info(f"[{symbol}] 利润表获取成功，共 {len(df)} 期")
    return df[keep]


# ─────────────────────────────────────────
#  资产负债表
# ─────────────────────────────────────────

def fetch_balance_sheet(symbol: str) -> pd.DataFrame:
    """
    获取资产负债表（近 N 年年报）。

    Args:
        symbol: 6位股票代码

    Returns:
        DataFrame，列：report_date, total_assets, total_liabilities, net_assets,
                       current_assets, current_liabilities, goodwill
    """
    logger.info(f"[{symbol}] 获取资产负债表...")
    time.sleep(REQUEST_INTERVAL)

    sina_code = _get_sina_stock_code(symbol)
    df = _retry(ak.stock_financial_report_sina, stock=sina_code, symbol="资产负债表")

    if df is None or df.empty:
        raise ValueError("资产负债表数据为空")

    col_map = {
        "报告日": "report_date",
        "资产总计": "total_assets",
        "负债合计": "total_liabilities",
        "归属于母公司股东权益合计": "net_assets",        # 真实列名（已验证）
        "归属于母公司所有者权益合计": "net_assets_alt",
        "所有者权益(或股东权益)合计": "net_assets_alt2",
        "股东权益合计": "net_assets_alt3",
        "流动资产合计": "current_assets",
        "流动负债合计": "current_liabilities",
        "商誉": "goodwill",
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

    # 净资产回落（优先归母股东权益）
    for alt in ["net_assets_alt", "net_assets_alt2", "net_assets_alt3"]:
        if "net_assets" not in df.columns and alt in df.columns:
            df["net_assets"] = df[alt]

    df["report_date"] = pd.to_datetime(df["report_date"].astype(str), format="%Y%m%d", errors="coerce")
    df = df[df["report_date"].dt.month == 12].copy()
    df = df.sort_values("report_date", ascending=False).head(REPORT_YEARS).reset_index(drop=True)

    num_cols = ["total_assets", "total_liabilities", "net_assets",
                "current_assets", "current_liabilities", "goodwill"]
    for col in num_cols:
        if col in df.columns:
            df[col] = df[col].apply(_to_float)

    keep = ["report_date"] + [c for c in num_cols if c in df.columns]
    logger.info(f"[{symbol}] 资产负债表获取成功，共 {len(df)} 期")
    return df[keep]


# ─────────────────────────────────────────
#  现金流量表
# ─────────────────────────────────────────

def fetch_cash_flow(symbol: str) -> pd.DataFrame:
    """
    获取现金流量表（近 N 年年报）。

    Args:
        symbol: 6位股票代码

    Returns:
        DataFrame，列：report_date, operating_cashflow
    """
    logger.info(f"[{symbol}] 获取现金流量表...")
    time.sleep(REQUEST_INTERVAL)

    sina_code = _get_sina_stock_code(symbol)
    df = _retry(ak.stock_financial_report_sina, stock=sina_code, symbol="现金流量表")

    if df is None or df.empty:
        raise ValueError("现金流量表数据为空")

    # 经营活动现金流净额：列名为"经营活动产生的现金流量"
    col_map = {
        "报告日": "report_date",
        "经营活动产生的现金流量净额": "operating_cashflow",
        "经营活动产生的现金流量": "operating_cashflow_alt",  # 有时列名不带"净额"
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

    if "operating_cashflow" not in df.columns and "operating_cashflow_alt" in df.columns:
        df["operating_cashflow"] = df["operating_cashflow_alt"]

    # 若仍没有，找包含"经营活动"且有"净额"的列
    if "operating_cashflow" not in df.columns:
        for col in df.columns:
            if "经营活动" in str(col) and "净额" in str(col):
                df["operating_cashflow"] = df[col]
                break

    df["report_date"] = pd.to_datetime(df["report_date"].astype(str), format="%Y%m%d", errors="coerce")
    df = df[df["report_date"].dt.month == 12].copy()
    df = df.sort_values("report_date", ascending=False).head(REPORT_YEARS).reset_index(drop=True)

    if "operating_cashflow" in df.columns:
        df["operating_cashflow"] = df["operating_cashflow"].apply(_to_float)

    keep = ["report_date"] + [c for c in ["operating_cashflow"] if c in df.columns]
    logger.info(f"[{symbol}] 现金流量表获取成功，共 {len(df)} 期")
    return df[keep]


# ─────────────────────────────────────────
#  关键财务指标
# ─────────────────────────────────────────

def fetch_key_indicators(symbol: str) -> pd.DataFrame:
    """
    获取核心财务指标（ROE、毛利率、资产负债率等）。
    来源：AkShare 财务分析指标接口（新浪财经数据）。

    Args:
        symbol: 6位股票代码

    Returns:
        DataFrame，列：report_date, roe, gross_margin, net_margin,
                       debt_ratio, current_ratio, ar_days, inv_days,
                       operating_cashflow_ratio, net_profit_excl
    """
    logger.info(f"[{symbol}] 获取关键财务指标...")
    time.sleep(REQUEST_INTERVAL)

    # start_year 取近 REPORT_YEARS+1 年，确保能取到足够数据
    start_year = str(datetime.now().year - REPORT_YEARS - 1)
    df = _retry(ak.stock_financial_analysis_indicator, symbol=symbol, start_year=start_year)

    if df is None or df.empty:
        raise ValueError("财务指标数据为空")

    col_map = {
        "日期": "report_date",
        "加权净资产收益率(%)": "roe",
        "净资产收益率(%)": "roe_alt",
        "销售毛利率(%)": "gross_margin",
        "销售净利率(%)": "net_margin",
        "资产负债率(%)": "debt_ratio",
        "流动比率": "current_ratio",
        "应收账款周转天数(天)": "ar_turnover_days",
        "存货周转天数(天)": "inv_turnover_days",
        "经营现金净流量与净利润的比率(%)": "operating_cashflow_ratio",
        "扣除非经常性损益后的净利润(元)": "net_profit_excl",
    }
    df = df.rename(columns={k: v for k, v in col_map.items() if k in df.columns})

    if "roe" not in df.columns and "roe_alt" in df.columns:
        df["roe"] = df["roe_alt"]

    df["report_date"] = pd.to_datetime(df["report_date"], errors="coerce")
    # 财务指标接口返回的是年度数据，按日期筛选
    df = df[df["report_date"].dt.month == 12].copy()
    df = df.sort_values("report_date", ascending=False).head(REPORT_YEARS).reset_index(drop=True)

    pct_cols = ["roe", "gross_margin", "net_margin", "debt_ratio", "operating_cashflow_ratio"]
    plain_cols = ["current_ratio", "ar_turnover_days", "inv_turnover_days", "net_profit_excl"]

    for col in pct_cols + plain_cols:
        if col in df.columns:
            df[col] = df[col].apply(_to_float)

    # 百分比字段：接口已是百分比形式（如 ROE=30.05 表示30.05%），直接保留原值
    # calculator.py 和 reporter.py 统一以"百分比数值"为单位（如 30.05）

    keep = ["report_date"] + [c for c in (pct_cols + plain_cols) if c in df.columns]
    logger.info(f"[{symbol}] 关键指标获取成功，共 {len(df)} 期")
    return df[keep]


# ─────────────────────────────────────────
#  主入口：获取全量财务数据
# ─────────────────────────────────────────

def fetch_all_financial_data(symbol: str) -> dict:
    """
    获取指定股票的全量财务数据（三表 + 关键指标）。

    Args:
        symbol: 股票代码（6位纯数字或带交易所后缀）

    Returns:
        dict: {symbol, name, market, status, income, balance, cashflow, indicators, fetch_time, errors}

    Raises:
        ValueError: 股票代码无效时抛出
    """
    errors = []

    # 1. 验证股票代码
    info = validate_stock(symbol)
    if not info["valid"]:
        raise ValueError(f"无效股票代码: {info['error']}")

    std_symbol = info["symbol"]
    logger.info(f"开始获取 {std_symbol} ({info['name']}) 的财务数据")

    result = {
        "symbol": std_symbol,
        "name": info["name"],
        "market": info["market"],
        "status": info["status"],
        "fetch_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "errors": errors,
    }

    # 2. 四个模块独立容错
    for key, func in [
        ("income", lambda: fetch_income_statement(std_symbol)),
        ("balance", lambda: fetch_balance_sheet(std_symbol)),
        ("cashflow", lambda: fetch_cash_flow(std_symbol)),
        ("indicators", lambda: fetch_key_indicators(std_symbol)),
    ]:
        try:
            result[key] = func()
        except Exception as e:
            errors.append(f"{key} 获取失败: {e}")
            result[key] = pd.DataFrame()
            logger.warning(f"[{std_symbol}] {key} 获取失败: {e}")

    if errors:
        logger.warning(f"[{std_symbol}] 数据获取完成，{len(errors)} 个模块有错误")
    else:
        logger.info(f"[{std_symbol}] 全部财务数据获取完成")

    return result


# ─────────────────────────────────────────
#  单元测试
# ─────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s"
    )

    print("=" * 50)
    print("测试：贵州茅台 (600519) 全量财务数据获取")
    print("=" * 50)

    data = fetch_all_financial_data("600519")

    print(f"\n股票: {data['name']} ({data['symbol']}) [{data['market']}]")
    print(f"获取时间: {data['fetch_time']}")

    print("\n📊 利润表:")
    print(data["income"].to_string())

    print("\n📊 资产负债表:")
    print(data["balance"].to_string())

    print("\n📊 现金流量表:")
    print(data["cashflow"].to_string())

    print("\n📊 关键指标:")
    print(data["indicators"].to_string())

    if data["errors"]:
        print(f"\n⚠️ 错误: {data['errors']}")
    else:
        print("\n✅ 全部数据获取成功")
