"""
scheduler.py - 定时调度模块（第三阶段升级）

基于 APScheduler 实现定时财报分析任务调度。

功能：
  1. 支持配置化的股票列表（config/settings.py 或命令行参数）
  2. 支持从关注股池自动读取股票列表（--from-watchlist）
  3. 支持 Cron 表达式定时调度（默认每周一 8:00 AM）
  4. 财报季自动切换高频触发（1/4/7/10 月每天触发）
  5. 支持 --with-pdf 开关（启用 PDF 增强模式）
  6. 分析完成后自动发送邮件报告

用法：
  python scheduler.py                          # 启动定时服务（每周一 8:00）
  python scheduler.py --run-now               # 立即运行一次，不启动定时
  python scheduler.py --run-now --with-pdf    # 立即运行（增强版）
  python scheduler.py --from-watchlist        # 从股池读取股票列表
  python scheduler.py --symbols 600519 000858 # 指定股票列表
  python scheduler.py --hour 9 --minute 30   # 自定义运行时间（每天 09:30）
  python scheduler.py --cron "0 9 * * MON"  # 完整 cron 表达式
  python scheduler.py --auto-season          # 根据财报季自动切换频率
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
import time
from datetime import datetime
from typing import List

# ── Windows 控制台 UTF-8 ────────────────────────────────────────────────────
import io
if sys.stdout.encoding and sys.stdout.encoding.lower() in ("gbk", "gb2312", "cp936", "ascii"):
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from config import settings
from config.settings import LOG_LEVEL, LOG_FORMAT, LOG_FILE, LOGS_DIR
from main import analyze_stock
from output.mailer import send_report
from data.watchlist_manager import get_symbols, get_schedule_params, is_earnings_season

logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────────────────────
#  日志配置
# ─────────────────────────────────────────────────────────────────────────────

def setup_logging(verbose: bool = False) -> None:
    os.makedirs(LOGS_DIR, exist_ok=True)
    level = logging.DEBUG if verbose else getattr(logging, LOG_LEVEL, logging.INFO)
    handlers: list[logging.Handler] = [logging.StreamHandler(sys.stdout)]
    try:
        handlers.append(logging.FileHandler(LOG_FILE, encoding="utf-8"))
    except Exception:
        pass
    logging.basicConfig(level=level, format=LOG_FORMAT, handlers=handlers, force=True)


# ─────────────────────────────────────────────────────────────────────────────
#  核心任务函数（APScheduler 调用此函数）
# ─────────────────────────────────────────────────────────────────────────────

def run_analysis_job(
    symbols: List[str],
    with_pdf: bool = False,
    auto_send_email: bool = False,
) -> None:
    """
    执行一次完整的批量分析任务。

    Args:
        symbols:         股票代码列表
        with_pdf:        是否开启 PDF 年报解析
        auto_send_email: 是否分析完成后自动发邮件
    """
    start_time = datetime.now()
    logger.info("=" * 60)
    logger.info("[定时任务] 开始执行批量分析，股票: %s", ", ".join(symbols))
    logger.info("[定时任务] PDF增强模式: %s，自动发邮件: %s", with_pdf, auto_send_email)
    logger.info("=" * 60)

    success_list = []
    fail_list    = []

    for i, symbol in enumerate(symbols):
        if i > 0:
            time.sleep(settings.REQUEST_INTERVAL)

        try:
            filepath = analyze_stock(symbol, with_pdf=with_pdf)
            if filepath:
                success_list.append((symbol, filepath))
                logger.info("[定时任务] %s 分析完成: %s", symbol, filepath)

                # 自动发邮件
                if auto_send_email:
                    try:
                        # 从文件名提取股票名称（格式：600519_贵州茅台_20260328_001047.html）
                        basename = os.path.basename(filepath)
                        parts    = basename.replace(".html", "").split("_")
                        name     = parts[1] if len(parts) >= 2 else symbol

                        sent = send_report(filepath, name, symbol)
                        if sent:
                            logger.info("[定时任务] %s 报告已发送至邮箱", symbol)
                        else:
                            logger.warning("[定时任务] %s 邮件发送失败", symbol)
                    except Exception as e:
                        logger.error("[定时任务] %s 邮件发送异常: %s", symbol, e)
            else:
                fail_list.append(symbol)
                logger.error("[定时任务] %s 分析失败", symbol)

        except Exception as e:
            fail_list.append(symbol)
            logger.exception("[定时任务] %s 执行异常: %s", symbol, e)

    # 任务汇总
    elapsed = (datetime.now() - start_time).total_seconds()
    logger.info("=" * 60)
    logger.info("[定时任务] 执行完毕，耗时 %.0f 秒", elapsed)
    logger.info("  成功: %d 个 → %s", len(success_list), [s for s, _ in success_list])
    logger.info("  失败: %d 个 → %s", len(fail_list), fail_list)
    logger.info("=" * 60)


# ─────────────────────────────────────────────────────────────────────────────
#  定时调度器
# ─────────────────────────────────────────────────────────────────────────────

def start_scheduler(
    symbols: List[str],
    with_pdf:        bool = False,
    auto_send_email: bool = False,
    hour:   int = 8,
    minute: int = 0,
    day_of_week: str = "mon",  # 每周几，'mon'/'tue'/'wed'/'thu'/'fri'/'sat'/'sun' 或 '*'
    cron: str | None = None,
) -> None:
    """
    启动 APScheduler 定时调度。

    Args:
        symbols:         分析的股票列表
        with_pdf:        是否开启 PDF 模式
        auto_send_email: 是否自动发邮件
        hour:            触发小时（0-23）
        minute:          触发分钟（0-59）
        day_of_week:     触发的星期（'mon' 或 '*'）
        cron:            完整 cron 表达式（如设置，覆盖以上参数）
    """
    try:
        from apscheduler.schedulers.blocking import BlockingScheduler
        from apscheduler.triggers.cron import CronTrigger
    except ImportError:
        logger.error("APScheduler 未安装，请运行：pip install apscheduler")
        sys.exit(1)

    scheduler = BlockingScheduler(timezone="Asia/Shanghai")

    # 解析 cron 表达式（格式：minute hour day month day_of_week）
    if cron:
        parts = cron.strip().split()
        if len(parts) == 5:
            trigger = CronTrigger(
                minute=parts[0], hour=parts[1], day=parts[2],
                month=parts[3], day_of_week=parts[4],
                timezone="Asia/Shanghai",
            )
        else:
            logger.error("cron 表达式格式不正确（应为 5 段：分 时 日 月 周），已使用默认调度")
            trigger = CronTrigger(
                hour=hour, minute=minute,
                day_of_week=day_of_week,
                timezone="Asia/Shanghai",
            )
    else:
        trigger = CronTrigger(
            hour=hour, minute=minute,
            day_of_week=day_of_week,
            timezone="Asia/Shanghai",
        )

    scheduler.add_job(
        func=run_analysis_job,
        trigger=trigger,
        kwargs={
            "symbols":         symbols,
            "with_pdf":        with_pdf,
            "auto_send_email": auto_send_email,
        },
        id="stock_analysis",
        name="A股财报分析定时任务",
        misfire_grace_time=300,   # 允许5分钟内补跑
        max_instances=1,          # 同时只允许一个实例运行
        coalesce=True,            # 积压时只跑一次
    )

    # 显示下次触发时间
    job = scheduler.get_job("stock_analysis")
    if job and job.next_run_time:
        logger.info("[定时任务] 下次执行时间: %s", job.next_run_time.strftime("%Y-%m-%d %H:%M:%S"))
    else:
        logger.info("[定时任务] 调度已设置，等待触发...")

    print(f"\n{'='*60}")
    print(f"  A股财报定时分析服务已启动")
    print(f"  股票列表：{', '.join(symbols)}")
    if cron:
        print(f"  调度规则：{cron}")
    elif day_of_week == "*":
        print(f"  调度规则：每天 {hour:02d}:{minute:02d}")
    else:
        print(f"  调度规则：每周{day_of_week.upper()} {hour:02d}:{minute:02d}")
    print(f"  PDF增强：{'是' if with_pdf else '否'}")
    print(f"  自动发邮件：{'是' if auto_send_email else '否'}")
    print(f"  按 Ctrl+C 停止服务")
    print(f"{'='*60}\n")

    try:
        scheduler.start()
    except KeyboardInterrupt:
        logger.info("[定时任务] 收到停止信号，服务退出")
        scheduler.shutdown(wait=False)


# ─────────────────────────────────────────────────────────────────────────────
#  命令行入口
# ─────────────────────────────────────────────────────────────────────────────

def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="A股财报分析定时调度服务",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""示例：
  python scheduler.py                            # 启动定时服务（每周一 08:00）
  python scheduler.py --run-now                 # 立即运行一次后退出
  python scheduler.py --run-now --with-pdf      # 立即运行（含 PDF 增强）
  python scheduler.py --run-now --auto-email    # 立即运行并自动发邮件
  python scheduler.py --from-watchlist          # 从关注股池读取股票列表
  python scheduler.py --auto-season             # 财报季自动切换高频触发
  python scheduler.py --symbols 600519 000858   # 自定义股票列表
  python scheduler.py --hour 9 --day-of-week *  # 每天 09:00 运行
  python scheduler.py --cron "0 8 * * MON"      # cron 表达式（每周一 08:00）
        """,
    )
    parser.add_argument(
        "--symbols", "-s",
        nargs="+",
        default=None,
        help="股票代码列表（默认使用 settings.DEFAULT_SYMBOLS 或内置列表）",
    )
    parser.add_argument(
        "--from-watchlist",
        action="store_true",
        help="从关注股池（config/watchlist.json）读取股票列表",
    )
    parser.add_argument(
        "--auto-season",
        action="store_true",
        help="根据当前月份自动判断是否为财报季，自动切换触发频率（财报季每天，非财报季每周一）",
    )
    parser.add_argument(
        "--with-pdf",
        action="store_true",
        help="开启 PDF 年报解析（增强版 AI 分析）",
    )
    parser.add_argument(
        "--auto-email",
        action="store_true",
        help="分析完成后自动发送邮件报告",
    )
    parser.add_argument(
        "--run-now",
        action="store_true",
        help="立即执行一次分析，不启动定时服务",
    )
    parser.add_argument(
        "--hour",
        type=int,
        default=8,
        help="定时触发小时（0-23，默认 8）",
    )
    parser.add_argument(
        "--minute",
        type=int,
        default=0,
        help="定时触发分钟（0-59，默认 0）",
    )
    parser.add_argument(
        "--day-of-week",
        type=str,
        default="mon",
        help="触发星期（mon/tue/wed/thu/fri/sat/sun 或 * 代表每天，默认 mon）",
    )
    parser.add_argument(
        "--cron",
        type=str,
        default=None,
        help="完整 cron 表达式（5段，如 '0 8 * * MON'），覆盖 --hour/--minute/--day-of-week",
    )
    parser.add_argument(
        "--verbose", "-v",
        action="store_true",
        help="输出详细日志",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    setup_logging(verbose=args.verbose)

    # ── 确定股票列表 ──────────────────────────────────────────────────────
    symbols = args.symbols

    if not symbols and args.from_watchlist:
        # 从关注股池读取
        symbols = get_symbols()
        if symbols:
            logger.info("从关注股池加载股票列表: %s", ", ".join(symbols))
            print(f"  [股池] 加载 {len(symbols)} 只股票: {', '.join(symbols)}")
        else:
            logger.warning("关注股池为空，请先使用 python main.py --add-watch <代码> 添加股票")
            print("  [股池] 关注股池为空，请先添加股票：python main.py --add-watch 600519")
            return

    if not symbols:
        # 尝试从 settings 读取
        default_symbols = getattr(settings, "DEFAULT_SYMBOLS", None)
        if default_symbols:
            symbols = list(default_symbols)
        else:
            symbols = ["600519", "000858", "300750"]
            logger.info("未指定股票列表，使用内置默认列表: %s", symbols)

    # ── 财报季自动切换频率 ────────────────────────────────────────────────
    hour        = args.hour
    minute      = args.minute
    day_of_week = args.day_of_week

    if args.auto_season:
        season_params = get_schedule_params()
        hour        = season_params["hour"]
        minute      = season_params["minute"]
        day_of_week = season_params["day_of_week"]
        if season_params["is_earnings_season"]:
            print(f"  [财报季] 当前为财报季，切换为每天 {hour:02d}:{minute:02d} 触发")
        else:
            day_map = {"mon":"周一","tue":"周二","*":"每天"}
            print(f"  [调度] 非财报季，{day_map.get(day_of_week, day_of_week)} {hour:02d}:{minute:02d} 触发")

    if args.run_now:
        # 立即运行一次
        logger.info("=== 立即运行模式 ===")
        run_analysis_job(
            symbols=symbols,
            with_pdf=args.with_pdf,
            auto_send_email=args.auto_email,
        )
    else:
        # 启动定时服务
        start_scheduler(
            symbols=symbols,
            with_pdf=args.with_pdf,
            auto_send_email=args.auto_email,
            hour=hour,
            minute=minute,
            day_of_week=day_of_week,
            cron=args.cron,
        )


if __name__ == "__main__":
    main()
