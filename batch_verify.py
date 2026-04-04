"""
batch_verify.py - 批量报告质量验证脚本

功能：
  1. 从 watchlist.json 读取全部 88 只股票
  2. 批量跑一遍完整分析流程（不调用 AI，节省时间）
  3. 验证各行业数据完整性（行业字段、PE/PB 分位、同行对比）
  4. 生成验证报告（按行业分组统计）

用法：
  python batch_verify.py                    # 全量跑一遍，生成验证报告
  python batch_verify.py --no-cache         # 强制刷新数据
  python batch_verify.py --industry 白酒     # 只验证特定行业
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from datetime import datetime
from typing import Any

# Windows 控制台 UTF-8
import io
if sys.stdout.encoding and sys.stdout.encoding.lower() in ("gbk", "gb2312", "cp936", "ascii"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config.settings import LOG_LEVEL, LOG_FORMAT, LOG_FILE, LOGS_DIR, REQUEST_INTERVAL
from data.fetcher import validate_stock, fetch_income_statement, fetch_balance_sheet, fetch_cash_flow, fetch_key_indicators
from data.cache_manager import cached_fetch, DT_STOCK_INFO, DT_INCOME, DT_BALANCE, DT_CASHFLOW, DT_INDICATORS
from data.valuation_fetcher import fetch_valuation
from analysis.calculator import run_full_analysis
from analysis.advisor import generate_advice
from analysis.industry_analyzer import analyze_industry_position
from data.watchlist_manager import list_stocks

logger = logging.getLogger(__name__)


def setup_logging(verbose: bool = False) -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)
    level = logging.DEBUG if verbose else getattr(logging, LOG_LEVEL, logging.INFO)
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    try:
        handlers.append(logging.FileHandler(LOG_FILE, encoding="utf-8"))
    except Exception:
        pass
    logging.basicConfig(level=level, format=LOG_FORMAT, handlers=handlers, force=True)


def verify_stock(symbol: str, no_cache: bool = False) -> dict[str, Any]:
    """
    验证一只股票的数据完整性。
    
    Returns:
        dict，包含验证结果
    """
    result = {
        "symbol": symbol,
        "name": "",
        "industry": "",
        "success": False,
        "error": "",
        "pe_hist_pct": None,
        "pb_hist_pct": None,
        "pe_industry_pct": None,
        "pb_industry_pct": None,
        "peer_count": 0,
    }
    
    try:
        # Step 1: 验证股票 + 获取行业
        stock_info = cached_fetch(symbol, DT_STOCK_INFO, lambda: validate_stock(symbol), no_cache=no_cache)
        if not stock_info:
            result["error"] = "股票验证失败"
            return result
        
        result["name"] = stock_info.get("name", symbol)
        result["industry"] = stock_info.get("industry", "")
        
        # Step 2: 获取三表数据
        income = cached_fetch(symbol, DT_INCOME, lambda: fetch_income_statement(symbol), no_cache=no_cache)
        balance = cached_fetch(symbol, DT_BALANCE, lambda: fetch_balance_sheet(symbol), no_cache=no_cache)
        cashflow = cached_fetch(symbol, DT_CASHFLOW, lambda: fetch_cash_flow(symbol), no_cache=no_cache)
        indicators = cached_fetch(symbol, DT_INDICATORS, lambda: fetch_key_indicators(symbol), no_cache=no_cache)
        
        # 检查 DataFrame 是否为空（不能直接用 not df 判断）
        if any(df is None or (hasattr(df, 'empty') and df.empty) for df in [income, balance, cashflow, indicators]):
            result["error"] = "三表数据不完整"
            return result
        
        # Step 3: 财务分析
        analysis = run_full_analysis(income, balance, cashflow, indicators, stock_info)
        
        # Step 4: 估值分析
        valuation = fetch_valuation(symbol, income, balance)
        if valuation.get("fetch_success"):
            result["pe_hist_pct"] = valuation.get("pe_hist_pct")
            result["pb_hist_pct"] = valuation.get("pb_hist_pct")
        
        # Step 5: 行业横向分析
        if result["industry"] and valuation.get("fetch_success"):
            industry_result = analyze_industry_position(
                symbol,
                result["industry"],
                current_pe=valuation.get("pe_lyr"),
                current_pb=valuation.get("pb_latest"),
                current_market_cap=valuation.get("market_cap"),
            )
            if industry_result.get("fetch_success"):
                result["pe_industry_pct"] = industry_result.get("pe_industry_pct")
                result["pb_industry_pct"] = industry_result.get("pb_industry_pct")
                result["peer_count"] = industry_result.get("peer_count", 0)
        
        # Step 6: 规则引擎评分（验证数据可用性）
        advice = generate_advice(analysis)
        if advice.get("score", 0) <= 0:
            result["error"] = f"规则引擎评分异常：{advice.get('score')}"
            return result
        
        result["success"] = True
        return result
        
    except Exception as e:
        result["error"] = str(e)
        logger.exception("验证 %s 失败", symbol)
        return result


def batch_verify(
    symbols: list[str],
    no_cache: bool = False,
    target_industry: str | None = None,
) -> dict[str, Any]:
    """
    批量验证股票数据。
    
    Args:
        symbols: 股票代码列表
        no_cache: 强制刷新数据
        target_industry: 目标行业（可选，只验证该行业）
    
    Returns:
        验证报告
    """
    start_time = datetime.now()
    total = len(symbols)
    success_cnt = 0
    fail_cnt = 0
    industry_stats: dict[str, dict] = {}
    results: list[dict] = []
    
    print(f"\n{'='*80}")
    print(f"  批量报告质量验证")
    print(f"{'='*80}")
    print(f"  股票数量：{total} 只")
    print(f"  开始时间：{start_time.strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"  缓存模式：{'强制刷新' if no_cache else '优先读缓存'}")
    if target_industry:
        print(f"  目标行业：{target_industry}")
    print(f"{'='*80}\n")
    
    for i, symbol in enumerate(symbols, 1):
        print(f"[{i:3d}/{total}] 验证 {symbol}...", end=" ", flush=True)
        
        result = verify_stock(symbol, no_cache=no_cache)
        results.append(result)
        
        if result["success"]:
            success_cnt += 1
            pe_hist_str = f"{result['pe_hist_pct']:.1f}%" if result['pe_hist_pct'] is not None else "N/A"
            pe_ind_str = f"{result['pe_industry_pct']:.1f}%" if result['pe_industry_pct'] is not None else "N/A"
            print(f"✅ {result['name']} | {result['industry']} | PE 分位={pe_hist_str} | 行业 PE 分位={pe_ind_str}")
            
            # 行业统计
            industry = result["industry"] or "未知行业"
            if industry not in industry_stats:
                industry_stats[industry] = {
                    "count": 0,
                    "success": 0,
                    "fail": 0,
                    "stocks": [],
                    "pe_industry_pcts": [],
                }
            industry_stats[industry]["count"] += 1
            industry_stats[industry]["success"] += 1
            industry_stats[industry]["stocks"].append(result)
            if result["pe_industry_pct"] is not None:
                industry_stats[industry]["pe_industry_pcts"].append(result["pe_industry_pct"])
        else:
            fail_cnt += 1
            print(f"❌ {result.get('name', symbol)} | {result['error']}")
            
            # 行业统计（失败）
            industry = result.get("industry", "未知行业") or "未知行业"
            if industry not in industry_stats:
                industry_stats[industry] = {"count": 0, "success": 0, "fail": 0, "stocks": [], "pe_industry_pcts": []}
            industry_stats[industry]["count"] += 1
            industry_stats[industry]["fail"] += 1
        
        # 请求间隔
        if i < total:
            time.sleep(REQUEST_INTERVAL)
    
    elapsed = (datetime.now() - start_time).total_seconds()
    
    # 打印汇总报告
    print(f"\n{'='*80}")
    print(f"  验证完成，耗时 {elapsed:.0f} 秒")
    print(f"{'='*80}")
    print(f"  总计：{total} 只 | 成功：{success_cnt} 只 ({success_cnt/total*100:.1f}%) | 失败：{fail_cnt} 只 ({fail_cnt/total*100:.1f}%)")
    print(f"{'='*80}\n")
    
    # 按行业分组统计
    print(f"{'='*80}")
    print(f"  行业数据完整性统计")
    print(f"{'='*80}")
    print(f"  {'行业':<20} {'总数':>6} {'成功':>6} {'失败':>6} {'成功率':>8} {'行业 PE 分位 (均值)':>18}")
    print(f"  {'-'*80}")
    
    for industry, stats in sorted(industry_stats.items(), key=lambda x: x[1]["count"], reverse=True):
        success_rate = stats["success"] / stats["count"] * 100 if stats["count"] > 0 else 0
        avg_pe_industry_pct = sum(stats["pe_industry_pcts"]) / len(stats["pe_industry_pcts"]) if stats["pe_industry_pcts"] else None
        avg_pe_str = f"{avg_pe_industry_pct:.1f}%" if avg_pe_industry_pct is not None else "N/A"
        
        print(f"  {industry:<20} {stats['count']:>6} {stats['success']:>6} {stats['fail']:>6} {success_rate:>7.1f}% {avg_pe_str:>18}")
    
    print(f"{'='*80}\n")
    
    # 生成验证报告
    report = {
        "summary": {
            "total": total,
            "success": success_cnt,
            "fail": fail_cnt,
            "success_rate": success_cnt / total * 100 if total > 0 else 0,
            "elapsed_seconds": elapsed,
            "start_time": start_time.strftime("%Y-%m-%d %H:%M:%S"),
            "end_time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        },
        "industry_stats": industry_stats,
        "results": results,
    }
    
    return report


def save_report(report: dict[str, Any], output_dir: str = "output") -> str:
    """保存验证报告到文件。"""
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filepath = os.path.join(output_dir, f"batch_verify_{timestamp}.txt")
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write("=" * 80 + "\n")
        f.write("  批量报告质量验证报告\n")
        f.write("=" * 80 + "\n\n")
        
        summary = report["summary"]
        f.write(f"验证时间：{summary['start_time']} - {summary['end_time']}\n")
        f.write(f"耗时：{summary['elapsed_seconds']:.0f} 秒\n")
        f.write(f"总计：{summary['total']} 只 | 成功：{summary['success']} 只 ({summary['success_rate']:.1f}%) | 失败：{summary['fail']} 只\n\n")
        
        f.write("=" * 80 + "\n")
        f.write("  行业数据完整性统计\n")
        f.write("=" * 80 + "\n")
        f.write(f"{'行业':<20} {'总数':>6} {'成功':>6} {'失败':>6} {'成功率':>8} {'行业 PE 分位 (均值)':>18}\n")
        f.write("-" * 80 + "\n")
        
        for industry, stats in sorted(report["industry_stats"].items(), key=lambda x: x[1]["count"], reverse=True):
            success_rate = stats["success"] / stats["count"] * 100 if stats["count"] > 0 else 0
            avg_pe = sum(stats["pe_industry_pcts"]) / len(stats["pe_industry_pcts"]) if stats["pe_industry_pcts"] else None
            avg_pe_str = f"{avg_pe:.1f}%" if avg_pe is not None else "N/A"
            f.write(f"{industry:<20} {stats['count']:>6} {stats['success']:>6} {stats['fail']:>6} {success_rate:>7.1f}% {avg_pe_str:>18}\n")
        
        f.write("\n" + "=" * 80 + "\n")
        f.write("  详细结果\n")
        f.write("=" * 80 + "\n\n")
        
        for result in report["results"]:
            status = "✅" if result["success"] else "❌"
            f.write(f"{status} {result['symbol']} {result['name']:<20} | 行业：{result['industry']:<15} | ")
            if result["success"]:
                pe_hist = f"{result['pe_hist_pct']:.1f}%" if result['pe_hist_pct'] is not None else "N/A"
                pe_ind = f"{result['pe_industry_pct']:.1f}%" if result['pe_industry_pct'] is not None else "N/A"
                f.write(f"PE 历史={pe_hist} | 行业 PE={pe_ind} | 同行={result['peer_count']}只\n")
            else:
                f.write(f"失败：{result['error']}\n")
    
    print(f"  验证报告已保存：{filepath}")
    return filepath


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="批量报告质量验证工具")
    parser.add_argument("--no-cache", action="store_true", help="强制刷新数据，忽略缓存")
    parser.add_argument("--industry", type=str, default=None, help="目标行业（只验证该行业）")
    parser.add_argument("--verbose", "-v", action="store_true", help="详细日志")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(verbose=args.verbose)
    
    # 从股池读取股票列表
    stocks = list_stocks()
    symbols = [s["code"] for s in stocks]
    
    if not symbols:
        print("  ❌ 股池为空，请先添加股票：python main.py --add-watch 600519")
        return
    
    # 行业过滤
    if args.industry:
        # 先获取所有股票的行业信息
        print(f"  过滤行业：{args.industry}")
        filtered_symbols = []
        for s in stocks:
            code = s["code"]
            stock_info = cached_fetch(code, DT_STOCK_INFO, lambda: validate_stock(code), no_cache=args.no_cache)
            if stock_info and stock_info.get("industry") == args.industry:
                filtered_symbols.append(code)
        symbols = filtered_symbols
        print(f"  筛选后股票数量：{len(symbols)} 只")
    
    # 执行批量验证
    report = batch_verify(symbols, no_cache=args.no_cache, target_industry=args.industry)
    
    # 保存报告
    save_report(report)
    
    print(f"\n{'='*80}")
    print(f"  验证完成！")
    print(f"{'='*80}\n")


if __name__ == "__main__":
    main()
