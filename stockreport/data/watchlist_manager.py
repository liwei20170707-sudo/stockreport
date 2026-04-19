"""
股池管理器 - 第三阶段 Task 3

管理"关注股池"（Watchlist），支持：
  1. 增删查股票
  2. 持久化到 config/watchlist.json
  3. 提供财报季判断工具（1/4/7/10月为财报季）
  4. 为 scheduler.py 提供动态股票列表和调度参数

命令行用法（通过 main.py 代理）：
  python main.py --add-watch 002594          # 添加比亚迪
  python main.py --add-watch 002594 --tag 新能源  # 添加并打标签
  python main.py --list-watch                # 查看股池
  python main.py --remove-watch 002594       # 移除

定时任务集成：
  python scheduler.py --from-watchlist       # 从股池读取股票列表
"""

from __future__ import annotations

import json
import logging
import os
from datetime import datetime
from typing import Any

logger = logging.getLogger(__name__)

# 股池文件路径（相对项目根目录）
_WATCHLIST_FILE = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    "config", "watchlist.json"
)


# ---------------------------------------------------------------------------
# 文件读写
# ---------------------------------------------------------------------------

def _load() -> dict[str, Any]:
    """加载股池 JSON 文件，文件不存在则返回空结构。"""
    if not os.path.exists(_WATCHLIST_FILE):
        return {"stocks": [], "schedule": _default_schedule()}
    try:
        with open(_WATCHLIST_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        if "stocks" not in data:
            data["stocks"] = []
        if "schedule" not in data:
            data["schedule"] = _default_schedule()
        return data
    except Exception as e:
        logger.error("读取股池文件失败: %s", e)
        return {"stocks": [], "schedule": _default_schedule()}


def _save(data: dict[str, Any]) -> None:
    """持久化股池 JSON 文件。"""
    os.makedirs(os.path.dirname(_WATCHLIST_FILE), exist_ok=True)
    try:
        with open(_WATCHLIST_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.debug("股池已保存: %s", _WATCHLIST_FILE)
    except Exception as e:
        logger.error("保存股池文件失败: %s", e)


def _default_schedule() -> dict:
    return {
        "regular_day_of_week":          "mon",
        "regular_hour":                  8,
        "regular_minute":                0,
        "earnings_season_months":        [1, 4, 7, 10],
        "earnings_season_day_of_week":   "*",
        "earnings_season_hour":          8,
        "earnings_season_minute":        30,
    }


# ---------------------------------------------------------------------------
# 股池操作
# ---------------------------------------------------------------------------

def add_stock(code: str, name: str = "", tags: list[str] | None = None, note: str = "") -> bool:
    """
    向股池添加一只股票。

    Args:
        code:  股票代码（纯数字，如 600519）
        name:  股票名称（可选，不填时留空，实际运行时从 AkShare 获取）
        tags:  标签列表（如 ["白酒", "核心仓位"]）
        note:  备注（如 "高ROE白马龙头"）

    Returns:
        True 表示新增成功，False 表示已存在（重复）
    """
    data = _load()
    stocks = data["stocks"]

    # 检查是否已存在
    existing = [s for s in stocks if s["code"] == code]
    if existing:
        logger.info("股票 %s 已在股池中，跳过添加", code)
        return False

    entry = {
        "code":     code,
        "name":     name,
        "added_at": datetime.now().strftime("%Y-%m-%d"),
        "tags":     tags or [],
        "note":     note,
    }
    stocks.append(entry)
    _save(data)
    logger.info("已添加股票到股池: %s %s", code, name)
    return True


def remove_stock(code: str) -> bool:
    """
    从股池移除一只股票。

    Returns:
        True 表示移除成功，False 表示股票不在股池中
    """
    data = _load()
    original_len = len(data["stocks"])
    data["stocks"] = [s for s in data["stocks"] if s["code"] != code]
    if len(data["stocks"]) == original_len:
        logger.info("股票 %s 不在股池中", code)
        return False
    _save(data)
    logger.info("已从股池移除: %s", code)
    return True


def list_stocks() -> list[dict[str, Any]]:
    """返回股池中所有股票列表（按添加时间升序）。"""
    data = _load()
    return data.get("stocks", [])


def get_symbols() -> list[str]:
    """返回股池中的纯股票代码列表（用于定时任务）。"""
    return [s["code"] for s in list_stocks()]


def update_stock_name(code: str, name: str) -> None:
    """更新股票名称（通常在分析完成后回填）。"""
    data = _load()
    for s in data["stocks"]:
        if s["code"] == code and not s.get("name"):
            s["name"] = name
            _save(data)
            logger.debug("已更新股池股票名称: %s -> %s", code, name)
            return


# ---------------------------------------------------------------------------
# 财报季判断
# ---------------------------------------------------------------------------

def is_earnings_season(month: int | None = None) -> bool:
    """
    判断当前（或指定）月份是否为财报季。

    A股财报季：
      - 1月：上年三季报 + 年报预告密集期
      - 4月：年报 + 一季报披露截止
      - 7月：半年报预披露
      - 10月：三季报披露截止

    Args:
        month: 月份（1-12），默认为当前月份

    Returns:
        True 表示财报季
    """
    if month is None:
        month = datetime.now().month
    data = _load()
    earnings_months = data.get("schedule", {}).get("earnings_season_months", [1, 4, 7, 10])
    return month in earnings_months


def get_schedule_params() -> dict[str, Any]:
    """
    根据当前月份，返回适合的定时调度参数。

    财报季：频率更高（可每天）
    非财报季：每周一次

    Returns:
        dict，含 day_of_week / hour / minute 字段，可直接传给 start_scheduler
    """
    data   = _load()
    sched  = data.get("schedule", _default_schedule())
    month  = datetime.now().month
    is_es  = month in sched.get("earnings_season_months", [1, 4, 7, 10])

    if is_es:
        return {
            "day_of_week": sched.get("earnings_season_day_of_week", "*"),
            "hour":        sched.get("earnings_season_hour",        8),
            "minute":      sched.get("earnings_season_minute",      30),
            "is_earnings_season": True,
        }
    else:
        return {
            "day_of_week": sched.get("regular_day_of_week", "mon"),
            "hour":        sched.get("regular_hour",         8),
            "minute":      sched.get("regular_minute",       0),
            "is_earnings_season": False,
        }


# ---------------------------------------------------------------------------
# 控制台打印（供 main.py 调用）
# ---------------------------------------------------------------------------

def print_watchlist() -> None:
    """在控制台打印当前股池内容。"""
    stocks = list_stocks()
    month  = datetime.now().month
    is_es  = is_earnings_season(month)
    params = get_schedule_params()

    print(f"\n{'='*60}")
    print(f"  关注股池（共 {len(stocks)} 只）")
    print(f"{'='*60}")

    if not stocks:
        print("  [空] 股池为空，请使用 --add-watch <代码> 添加股票")
    else:
        print(f"  {'代码':<8} {'名称':<12} {'添加日期':<12} {'标签'}")
        print(f"  {'-'*50}")
        for s in stocks:
            tags_str = "、".join(s.get("tags", [])) or "—"
            name     = s.get("name", "—")
            print(f"  {s['code']:<8} {name:<12} {s.get('added_at','—'):<12} {tags_str}")

    print(f"\n  当前月份：{month}月  |  财报季：{'✅ 是' if is_es else '❌ 否'}")
    if is_es:
        print(f"  触发频率：每天 {params['hour']:02d}:{params['minute']:02d}（财报季加密触发）")
    else:
        day_map = {"mon":"周一","tue":"周二","wed":"周三","thu":"周四","fri":"周五","sat":"周六","sun":"周日","*":"每天"}
        print(f"  触发频率：{day_map.get(params['day_of_week'], params['day_of_week'])} {params['hour']:02d}:{params['minute']:02d}")
    print(f"{'='*60}\n")
