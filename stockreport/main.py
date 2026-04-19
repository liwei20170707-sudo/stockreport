"""
A股智能财报分析师 - 主入口
用法：
    python main.py 600519
    python main.py 600519 300750
    python main.py --help
"""

from __future__ import annotations

import argparse
import logging
import sys
import time
from typing import Optional

# ---- Windows 控制台 UTF-8 编码支持 ----
import io
import os
if sys.stdout.encoding and sys.stdout.encoding.lower() in ("gbk", "gb2312", "cp936", "ascii"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from config.settings import (
    LOG_LEVEL, REQUEST_INTERVAL, LOG_FORMAT,
    LOG_FILE, LOGS_DIR,
)
from data.fetcher import (
    validate_stock,
    fetch_income_statement,
    fetch_balance_sheet,
    fetch_cash_flow,
    fetch_key_indicators,
)
from data.cache_manager import (
    cached_fetch, get_cache_manager, print_cache_stats,
    DT_INCOME, DT_BALANCE, DT_CASHFLOW, DT_INDICATORS, DT_STOCK_INFO,
)
from data.valuation_fetcher import fetch_valuation
from analysis.calculator import run_full_analysis
from analysis.prompt import generate_ai_analysis
from analysis.advisor import generate_advice
from analysis.industry_analyzer import analyze_industry_position
from output.reporter import generate_report, save_report, print_summary
from output.md_reporter import generate_md_report, save_md_report
from output.mailer import send_report
from output.chart_builder import build_all_charts
from output.notifier import notify
from output.compare_reporter import generate_compare_report, save_compare_report
from data.pdf_parser import parse_annual_report
from data.watchlist_manager import (
    add_stock, remove_stock, print_watchlist, update_stock_name
)


# ---------------------------------------------------------------------------
# 日志配置
# ---------------------------------------------------------------------------

def setup_logging(verbose: bool = False) -> None:
    """配置日志系统，同时输出到控制台和文件。"""
    os.makedirs(LOGS_DIR, exist_ok=True)
    level = logging.DEBUG if verbose else getattr(logging, LOG_LEVEL, logging.INFO)

    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    try:
        handlers.append(logging.FileHandler(LOG_FILE, encoding="utf-8"))
    except Exception:
        pass

    logging.basicConfig(
        level=level,
        format=LOG_FORMAT,
        handlers=handlers,
        force=True,
    )


logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 单只股票分析流程
# ---------------------------------------------------------------------------

def analyze_stock(
    symbol: str,
    with_pdf: bool = False,
    fmt: str = "html",
    notify_channels: str = "none",
    no_cache: bool = False,
    cache_only: bool = False,
) -> Optional[str]:
    """
    完整分析一只股票，返回报告文件路径。

    Args:
        symbol:          股票代码（纯数字，如 600519）
        with_pdf:        True 时尝试下载年报 PDF 解析 MD&A，用于增强版 AI 分析
        fmt:             报告格式，'html' / 'md' / 'all'（默认 'html'）
        notify_channels: 通知渠道，'none'/'email'/'dingtalk'/'wecom'/'all'
        no_cache:        True 时强制从网络刷新数据，忽略本地缓存
        cache_only:      True 时只读缓存，不发起网络请求

    Returns:
        生成的报告文件路径（html 格式优先），失败返回 None
    """
    logger.info("[START] 开始分析股票: %s", symbol)
    start_time = time.time()

    # Step 1: 验证股票代码
    print(f"\n[1/5] 验证股票代码 {symbol}...")
    stock_info = cached_fetch(
        symbol, DT_STOCK_INFO,
        lambda: validate_stock(symbol),
        no_cache=no_cache,
        cache_only=cache_only,
    )
    if not stock_info:
        print(f"  [FAIL] 股票代码 {symbol} 无效或数据不可用，跳过")
        return None
    print(f"  [OK] {stock_info['name']} | {stock_info.get('industry', 'N/A')}")

    # Step 2: 获取三表数据
    print("[2/5] 抓取财报数据（三张报表 + 关键指标）...")
    try:
        income = cached_fetch(
            symbol, DT_INCOME,
            lambda: fetch_income_statement(symbol),
            no_cache=no_cache, cache_only=cache_only,
        )
        balance = cached_fetch(
            symbol, DT_BALANCE,
            lambda: fetch_balance_sheet(symbol),
            no_cache=no_cache, cache_only=cache_only,
        )
        cashflow = cached_fetch(
            symbol, DT_CASHFLOW,
            lambda: fetch_cash_flow(symbol),
            no_cache=no_cache, cache_only=cache_only,
        )
        indicators = cached_fetch(
            symbol, DT_INDICATORS,
            lambda: fetch_key_indicators(symbol),
            no_cache=no_cache, cache_only=cache_only,
        )

        _cache_label = "（离线缓存）" if cache_only else ("（强制刷新）" if no_cache else "")
        print(f"  [OK] 利润表: {len(income)} 期{_cache_label}")
        print(f"  [OK] 资产负债表: {len(balance)} 期")
        print(f"  [OK] 现金流量表: {len(cashflow)} 期")
        print(f"  [OK] 关键财务指标: {len(indicators)} 期")
    except Exception as e:
        logger.error("数据获取失败: %s", e)
        print(f"  [FAIL] 数据获取失败: {e}")
        return None

    # Step 3: 财务分析计算
    print("[3/5] 运行财务分析引擎（六维度计算）...")
    try:
        analysis = run_full_analysis(income, balance, cashflow, indicators, stock_info)
        print("  [OK] 成长性、盈利质量、盈利能力、偿债能力、运营效率、风险信号 计算完毕")
    except Exception as e:
        logger.error("财务分析失败: %s", e)
        print(f"  [FAIL] 分析计算失败: {e}")
        return None

    # Step 3.5: （可选）PDF 年报解析 → MD&A 提取
    mda_text: str | None = None
    if with_pdf:
        print("[3.5] 尝试下载年报 PDF 解析 MD&A（增强版 AI 分析）...")
        try:
            pdf_result = parse_annual_report(symbol)
            if pdf_result["success"] and pdf_result["text"]:
                mda_text = pdf_result["text"]
                method_labels = {
                    "mda":        "MD&A章节精确提取",
                    "full_text":  "全文前段摘要",
                    "structured": "结构化数据摘要",
                }
                label = method_labels.get(pdf_result["method"], pdf_result["method"])
                print(f"  [OK] PDF解析成功（{label}，{len(mda_text)} 字）")
            else:
                print(f"  [SKIP] PDF解析失败，使用纯数值模式：{pdf_result.get('error', '未知原因')}")
        except Exception as e:
            logger.warning("PDF解析异常，跳过: %s", e)
            print(f"  [SKIP] PDF解析异常，继续纯数值分析: {e}")

    # Step 3.7: 估值分析（PE/PB + 历史分位）
    valuation: dict = {}
    print("[3.7] 获取实时行情 + 估值分析（PE/PB 历史分位）...")
    try:
        valuation = fetch_valuation(symbol, income, balance)
        if valuation.get("fetch_success"):
            pe_str  = f"PE={valuation['pe_lyr']:.1f}" if "pe_lyr" in valuation else "PE=N/A"
            pb_str  = f"PB={valuation['pb_latest']:.2f}" if "pb_latest" in valuation else "PB=N/A"
            pe_zone = valuation.get("pe_zone", "")
            pe_pct  = f"  PE历史分位: {valuation['pe_hist_pct']:.1f}% ({pe_zone})" \
                      if "pe_hist_pct" in valuation else ""
            print(f"  [OK] 价格={valuation.get('current_price', 'N/A')} | {pe_str} | {pb_str}")
            if pe_pct:
                print(f"  [OK]{pe_pct}")
        else:
            print("  [SKIP] 估值数据获取失败，跳过估值分析")
    except Exception as e:
        logger.warning("估值分析失败，跳过: %s", e)
        print(f"  [SKIP] 估值分析异常，继续: {e}")

    # 将估值数据注入 analysis
    if valuation:
        analysis["valuation"] = valuation

    # Step 3.8: 行业横向分析（行业PE/PB分位排名）
    industry_name = stock_info.get("industry", "")
    if industry_name and valuation.get("fetch_success"):
        print("[3.8] 行业横向分析（行业 PE/PB 分位排名）...")
        try:
            industry_result = analyze_industry_position(
                symbol,
                industry_name,
                current_pe=valuation.get("pe_lyr"),
                current_pb=valuation.get("pb_latest"),
                current_market_cap=valuation.get("market_cap"),
            )
            if industry_result.get("fetch_success"):
                analysis["industry"] = industry_result
                pe_pct = industry_result.get("pe_industry_pct", float("nan"))
                pe_zone = industry_result.get("pe_industry_zone", "")
                peer_cnt = industry_result.get("peer_count", 0)
                print(f"  [OK] 行业PE均值={industry_result.get('pe_industry_mean', 'N/A')} | 行业PE分位={pe_pct:.1f}% ({pe_zone}) | 同行{peer_cnt}只")
            else:
                print("  [SKIP] 行业数据获取失败，跳过行业分析")
        except Exception as e:
            logger.warning("行业分析失败，跳过: %s", e)
            print(f"  [SKIP] 行业分析异常，继续: {e}")

    # Step 4: AI 深度解读
    print("[4/5] 生成 AI 分析解读...")
    try:
        ai_text, ai_source = generate_ai_analysis(analysis, mda_text=mda_text)
        source_labels = {
            "volcengine": "火山引擎（豆包）",
            "dashscope":  "阿里云百炼（通义千问）",
            "workbuddy":  "WorkBuddy AI",
            "template":   "规则模板（LLM 未配置）",
        }
        source_label = source_labels.get(ai_source, ai_source)
        mode_label   = "增强模式（含MD&A）" if mda_text else "纯数值模式"
        print(f"  [OK] 分析完成（{source_label}，{mode_label}）")
    except Exception as e:
        logger.error("AI 分析生成失败: %s", e)
        print(f"  [FAIL] AI 分析失败: {e}")
        return None

    # Step 5: 生成并保存报告
    print("[5/5] 生成 HTML 报告（含趋势图表 + 投资建议）...")
    try:
        # 生成 Pyecharts 图表
        charts = build_all_charts(analysis)
        chart_ok = sum(1 for v in charts.values() if v)
        print(f"  [图表] 成功生成 {chart_ok}/3 张趋势图")

        # 生成投资建议（规则引擎）
        advice = generate_advice(analysis)
        print(f"  [建议] {advice['conclusion']} {advice['stars']}，综合评分 {advice['score']} 分")

        filepath = None

        # HTML 报告
        if fmt in ("html", "all"):
            report_content = generate_report(analysis, ai_text, ai_source, charts, advice)
            filepath = save_report(report_content, symbol, stock_info["name"])
            print(f"  [OK] HTML 报告已保存")

        # Markdown 报告
        if fmt in ("md", "all"):
            md_content = generate_md_report(analysis, ai_text, ai_source, advice)
            md_path = save_md_report(md_content, symbol, stock_info["name"])
            print(f"  [OK] Markdown 报告已保存: {os.path.basename(md_path)}")
            if filepath is None:
                filepath = md_path  # md-only 模式时返回 md 路径

        if filepath is None:
            print(f"  [WARN] 未知格式 '{fmt}'，默认生成 HTML")
            report_content = generate_report(analysis, ai_text, ai_source, charts, advice)
            filepath = save_report(report_content, symbol, stock_info["name"])
            print(f"  [OK] HTML 报告已保存")

        # 通知推送
        if notify_channels != "none" and filepath:
            notify(
                analysis=analysis,
                advice=advice,
                stock_name=stock_info["name"],
                symbol=symbol,
                report_filepath=filepath,
                channels=notify_channels,
            )
    except Exception as e:
        logger.error("报告保存失败: %s", e)
        print(f"  [FAIL] 报告保存失败: {e}")
        return None

    elapsed = time.time() - start_time
    logger.info("分析完成，耗时 %.1f 秒，报告: %s", elapsed, filepath)

    # 回填股票名称到股池（如果已在股池中名称为空）
    try:
        update_stock_name(symbol, stock_info["name"])
    except Exception:
        pass

    # 打印控制台摘要
    print_summary(analysis, filepath)

    return filepath


# ---------------------------------------------------------------------------
# 多股票对比分析流程
# ---------------------------------------------------------------------------

def compare_stocks(
    symbols: list[str],
    no_cache: bool = False,
    cache_only: bool = False,
) -> Optional[str]:
    """
    并行分析多只股票，生成横向对比 HTML 报告。

    Args:
        symbols:    股票代码列表（2~7 只）
        no_cache:   True 时强制刷新数据
        cache_only: True 时仅读缓存

    Returns:
        对比报告文件路径，失败返回 None
    """
    if len(symbols) < 2:
        print("  [FAIL] --compare 至少需要 2 只股票")
        return None
    if len(symbols) > 7:
        print("  [WARN] --compare 最多支持 7 只股票，仅取前 7 只")
        symbols = symbols[:7]

    print(f"\n{'='*60}")
    print(f"  多股票对比分析")
    print(f"  股票列表：{', '.join(symbols)}")
    print(f"{'='*60}\n")

    stocks: list[dict] = []
    failed: list[str] = []

    for i, symbol in enumerate(symbols):
        if i > 0:
            print(f"\n等待 {REQUEST_INTERVAL} 秒后继续...\n")
            time.sleep(REQUEST_INTERVAL)

        print(f"[{i+1}/{len(symbols)}] 分析 {symbol}...")

        try:
            # Step 1: 验证股票
            stock_info = cached_fetch(
                symbol, DT_STOCK_INFO,
                lambda: validate_stock(symbol),
                no_cache=no_cache, cache_only=cache_only,
            )
            if not stock_info:
                print(f"  [SKIP] {symbol} 无效，跳过")
                failed.append(symbol)
                continue

            name = stock_info.get("name", symbol)
            print(f"  → {name} | {stock_info.get('industry', 'N/A')}")

            # Step 2: 获取三表数据
            income = cached_fetch(symbol, DT_INCOME, lambda: fetch_income_statement(symbol), no_cache=no_cache, cache_only=cache_only)
            balance = cached_fetch(symbol, DT_BALANCE, lambda: fetch_balance_sheet(symbol), no_cache=no_cache, cache_only=cache_only)
            cashflow = cached_fetch(symbol, DT_CASHFLOW, lambda: fetch_cash_flow(symbol), no_cache=no_cache, cache_only=cache_only)
            indicators = cached_fetch(symbol, DT_INDICATORS, lambda: fetch_key_indicators(symbol), no_cache=no_cache, cache_only=cache_only)

            # Step 3: 财务分析
            analysis = run_full_analysis(income, balance, cashflow, indicators, stock_info)

            # Step 3.7: 估值分析
            try:
                valuation = fetch_valuation(symbol, income, balance)
                if valuation.get("fetch_success"):
                    analysis["valuation"] = valuation
                    print(f"  → 估值：PE={valuation.get('pe_lyr', 'N/A')} | PB={valuation.get('pb_latest', 'N/A')} | PE分位={valuation.get('pe_hist_pct', 'N/A')}%")
            except Exception as e:
                logger.warning("估值分析失败，跳过: %s", e)

            # Step 4: 规则引擎评分（对比报告不调用 AI，节省时间）
            advice = generate_advice(analysis)
            print(f"  → 综合评分：{advice['score']} 分 {advice['conclusion']} {advice['stars']}")

            stocks.append({
                "symbol":   symbol,
                "name":     name,
                "analysis": analysis,
                "advice":   advice,
            })

        except Exception as e:
            logger.error("分析 %s 失败: %s", symbol, e)
            print(f"  [FAIL] {symbol} 分析异常：{e}，跳过")
            failed.append(symbol)

    if len(stocks) < 2:
        print(f"\n  [FAIL] 有效股票不足 2 只（成功：{len(stocks)}，失败：{len(failed)}），无法生成对比报告")
        return None

    # 生成对比报告
    print(f"\n生成对比报告（{len(stocks)} 只股票）...")
    try:
        html = generate_compare_report(stocks)
        filepath = save_compare_report(html, [s["symbol"] for s in stocks])
        print(f"  [OK] 对比报告已保存：{os.path.basename(filepath)}")

        if failed:
            print(f"  [WARN] 以下股票分析失败，未纳入对比：{', '.join(failed)}")

        print(f"\n{'='*60}")
        print("  对比结果排名（综合评分）")
        print(f"{'='*60}")
        for rank, s in enumerate(sorted(stocks, key=lambda x: x["advice"]["score"], reverse=True), 1):
            print(f"  #{rank} {s['name']}({s['symbol']}) — {s['advice']['score']}分 {s['advice']['conclusion']} {s['advice']['stars']}")
        print(f"{'='*60}\n")

        return filepath
    except Exception as e:
        logger.error("对比报告生成失败: %s", e)
        print(f"  [FAIL] 报告生成失败：{e}")
        return None

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A股智能财报分析师 MVP - 基于 AkShare + WorkBuddy AI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例：
  python main.py 600519                   # 分析贵州茅台（优先读缓存）
  python main.py 600519 --no-cache        # 强制刷新数据（忽略缓存）
  python main.py 600519 --cache-only      # 离线模式（仅读缓存）
  python main.py --cache-stats            # 查看缓存统计
  python main.py --clear-cache 600519     # 清除茅台的缓存
  python main.py --clear-cache all        # 清除全部缓存
  python main.py 600519 --with-pdf        # 开启 PDF 解析（增强版 AI 分析）
  python main.py 600519 --format all      # 同时生成 HTML + Markdown 报告
  python main.py 600519 300750            # 批量分析（各自生成独立报告）
  python main.py 600519 000858 --compare  # 多股票对比报告（雷达图+指标对比）
  python main.py 600519 --verbose         # 详细日志
  python main.py --add-watch 002594       # 添加比亚迪到关注股池
  python main.py --add-watch 002594 --tag 新能源  # 添加并打标签
  python main.py --list-watch             # 查看关注股池
  python main.py --remove-watch 002594    # 从股池移除
        """,
    )
    parser.add_argument(
        "symbols",
        nargs="*",
        help="股票代码，支持多个（空格分隔），如：600519 300750",
    )
    parser.add_argument(
        "--compare",
        action="store_true",
        help="多股票横向对比模式：生成对比报告（不调用AI，含雷达图 + 指标表）",
    )
    parser.add_argument(
        "--with-pdf",
        action="store_true",
        help="开启年报 PDF 解析（下载并提取 MD&A，用于增强版 AI 分析）",
    )
    parser.add_argument(
        "--format", "-f",
        choices=["html", "md", "all"],
        default="html",
        help="报告输出格式：html（默认）/ md（Markdown）/ all（两种格式同时输出）",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="输出详细日志（DEBUG 级别）",
    )
    # ── 通知渠道 ──
    parser.add_argument(
        "--notify",
        choices=["none", "email", "dingtalk", "wecom", "all"],
        default="none",
        metavar="CHANNEL",
        help="分析完成后的通知渠道：none（默认）/ email / dingtalk / wecom / all",
    )
    parser.add_argument(
        "--email",
        action="store_true",
        help="分析完成后发送邮件（等同于 --notify email）",
    )
    parser.add_argument(
        "--dingtalk",
        action="store_true",
        help="分析完成后推送钉钉（等同于 --notify dingtalk）",
    )
    parser.add_argument(
        "--wecom",
        action="store_true",
        help="分析完成后推送企业微信（等同于 --notify wecom）",
    )
    # ── 股池管理 ──
    parser.add_argument(
        "--add-watch",
        metavar="CODE",
        help="将股票代码添加到关注股池（如：--add-watch 002594）",
    )
    parser.add_argument(
        "--remove-watch",
        metavar="CODE",
        help="从关注股池移除股票代码（如：--remove-watch 002594）",
    )
    parser.add_argument(
        "--list-watch",
        action="store_true",
        help="查看当前关注股池内容",
    )
    parser.add_argument(
        "--tag",
        nargs="+",
        help="添加股票时附加标签（配合 --add-watch 使用，如：--tag 新能源 核心仓位）",
    )
    # ── 缓存控制（第四阶段新增）──
    parser.add_argument(
        "--no-cache",
        action="store_true",
        dest="no_cache",
        help="强制从网络刷新数据，忽略本地缓存（确保数据最新）",
    )
    parser.add_argument(
        "--cache-only",
        action="store_true",
        dest="cache_only",
        help="仅使用本地缓存，不发起任何网络请求（离线模式）",
    )
    parser.add_argument(
        "--cache-stats",
        action="store_true",
        dest="cache_stats",
        help="查看本地缓存统计信息（命中率、大小、已缓存股票列表）",
    )
    parser.add_argument(
        "--clear-cache",
        metavar="CODE",
        dest="clear_cache",
        help="清除指定股票的本地缓存（如：--clear-cache 600519，用 all 清除全部）",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(verbose=args.verbose)

    # 启动时静默清理过期缓存
    try:
        get_cache_manager().clear_expired()
    except Exception:
        pass

    # ── 缓存管理命令（独立）──────────────────────────────────────────────
    if args.cache_stats:
        print_cache_stats()
        return

    if args.clear_cache:
        cm = get_cache_manager()
        target = args.clear_cache.strip()
        if target.lower() == "all":
            # 清除全部缓存
            try:
                with cm._connect() as conn:
                    cur = conn.execute("DELETE FROM cache_table")
                    conn.commit()
                    count = cur.rowcount
                print(f"  ✅ 已清除全部缓存（{count} 条记录）")
            except Exception as e:
                print(f"  ❌ 清除失败: {e}")
        else:
            count = cm.invalidate(target)
            if count:
                print(f"  ✅ 已清除 {target} 的缓存（{count} 条记录）")
            else:
                print(f"  ⚠️  {target} 暂无缓存记录")
        return

    # ── 互斥参数校验 ──────────────────────────────────────────────────────
    if args.no_cache and args.cache_only:
        print("错误：--no-cache 和 --cache-only 不能同时使用")
        sys.exit(1)

    # ── 股池操作（独立命令，不需要分析流程）──────────────────────────────
    if args.list_watch:
        print_watchlist()
        return

    if args.add_watch:
        code = args.add_watch.strip()
        tags = args.tag or []
        ok = add_stock(code, tags=tags)
        if ok:
            print(f"  ✅ 已将 {code} 添加到关注股池" + (f"，标签：{', '.join(tags)}" if tags else ""))
        else:
            print(f"  ⚠️  {code} 已在股池中，无需重复添加")
        return

    if args.remove_watch:
        code = args.remove_watch.strip()
        ok = remove_stock(code)
        if ok:
            print(f"  ✅ 已从关注股池移除 {code}")
        else:
            print(f"  ⚠️  {code} 不在股池中")
        return

    # ── 正常分析流程 / 对比分析流程 ─────────────────────────────────────
    symbols = [s.strip() for s in (args.symbols or []) if s.strip()]
    if not symbols:
        print("错误：请提供至少一个股票代码，或使用 --list-watch / --add-watch / --remove-watch 管理股池")
        print("      运行 python main.py --help 查看完整帮助")
        sys.exit(1)

    # ── 对比报告模式 ──────────────────────────────────────────────────────
    if args.compare:
        if len(symbols) < 2:
            print("错误：--compare 模式至少需要 2 只股票，如：python main.py 600519 000858 --compare")
            sys.exit(1)
        filepath = compare_stocks(symbols, no_cache=args.no_cache, cache_only=args.cache_only)
        if filepath:
            print(f"  [报告] {filepath}")
        return

    print(f"\n{'='*60}")
    print(f"  A股智能财报分析师 MVP")
    print(f"  待分析股票：{', '.join(symbols)}")
    print(f"{'='*60}")

    # 显示 LLM 配置状态
    if settings.VOLCENGINE_API_KEY:
        print(f"  [AI] 火山引擎（豆包）已配置，将使用 AI 深度解读")
    elif settings.DASHSCOPE_API_KEY:
        print(f"  [AI] 阿里云百炼已配置，将使用 AI 深度解读")
    else:
        print(f"  [AI] 未配置 LLM API Key，将使用规则模板生成报告")
        print(f"       如需 AI 深度解读，请参考 .env.example 配置")

    # 显示缓存状态
    if args.no_cache:
        print(f"  [缓存] 🔄 强制刷新模式（--no-cache）：忽略本地缓存，全量网络请求")
    elif args.cache_only:
        print(f"  [缓存] 📦 离线模式（--cache-only）：仅使用本地缓存")
    else:
        print(f"  [缓存] ✅ 智能缓存已启用（财务数据缓存 3 天，--no-cache 可强制刷新）")
    print()

    # 确定通知渠道
    if args.email and args.dingtalk and args.wecom:
        notify_channels = "all"
    elif args.email and args.dingtalk:
        notify_channels = "email,dingtalk"
    elif args.email and args.wecom:
        notify_channels = "email,wecom"
    elif args.dingtalk and args.wecom:
        notify_channels = "dingtalk,wecom"
    elif args.email:
        notify_channels = "email"
    elif args.dingtalk:
        notify_channels = "dingtalk"
    elif args.wecom:
        notify_channels = "wecom"
    else:
        notify_channels = args.notify  # 使用 --notify 参数值

    results = []
    for i, symbol in enumerate(symbols):
        if i > 0:
            # 批量分析时，不同股票之间增加间隔，避免请求频繁
            print(f"\n等待 {REQUEST_INTERVAL} 秒后继续...")
            time.sleep(REQUEST_INTERVAL)

        filepath = analyze_stock(
            symbol,
            with_pdf=args.with_pdf,
            fmt=args.format,
            notify_channels=notify_channels,
            no_cache=args.no_cache,
            cache_only=args.cache_only,
        )
        results.append((symbol, filepath))

    # 批量结果汇总
    if len(symbols) > 1:
        print(f"\n{'='*60}")
        print("  批量分析结果汇总")
        print(f"{'='*60}")
        for sym, fp in results:
            status = "[OK]" if fp else "[FAIL]"
            print(f"  {status} {sym}: {fp or '失败'}")
        print(f"{'='*60}\n")


if __name__ == "__main__":
    main()

