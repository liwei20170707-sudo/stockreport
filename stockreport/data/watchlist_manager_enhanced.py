"""
watchlist_manager_enhanced.py - 股池管理增强模块（新增）

新增功能：
  1. 优先级排序 - 按"核心仓位"、"高股息"等标签排序，优先分析重要股票
  2. 财报发布日期追踪 - 追踪财报发布日期，按发布顺序分析
  3. 动态调整分析频率 - 根据股池规模调整分析频率
"""

from typing import Dict, Any, List, Optional
import json
import os
from datetime import datetime, timedelta
from pathlib import Path


# 优先级顺序（从高到低）
PRIORITY_ORDER = [
    "核心仓位",      # 最高优先级
    "高股息",        # 高股息策略
    "新能源",        # 新能源板块
    "科技",          # 科技板块
    "AI算力",        # AI算力板块
    "半导体",        # 半导体板块
    "消费复苏",      # 消费复苏板块
    "低空经济",      # 低空经济板块
    "具身智能",      # 具身智能板块
    "医药",          # 医药板块
    "金融",          # 金融板块
]


def prioritize_stocks(watchlist: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    按优先级排序股票
    
    Args:
        watchlist: 股池列表
    
    Returns:
        排序后的股池列表
    """
    sorted_stocks = []
    
    # 按优先级顺序分组
    for priority_tag in PRIORITY_ORDER:
        stocks_with_tag = []
        for stock in watchlist:
            tags = stock.get('tags', [])
            if priority_tag in tags:
                stocks_with_tag.append(stock)
        
        # 添加到排序列表
        sorted_stocks.extend(stocks_with_tag)
    
    # 添加没有优先级标签的股票（最后）
    remaining_stocks = []
    for stock in watchlist:
        if stock not in sorted_stocks:
            remaining_stocks.append(stock)
    
    sorted_stocks.extend(remaining_stocks)
    
    return sorted_stocks


def get_high_priority_stocks(watchlist: List[Dict[str, Any]], limit: int = 20) -> List[Dict[str, Any]]:
    """
    获取高优先级股票
    
    Args:
        watchlist: 股池列表
        limit: 返回数量限制
    
    Returns:
        高优先级股票列表
    """
    sorted_stocks = prioritize_stocks(watchlist)
    return sorted_stocks[:limit]


def get_stock_priority_level(stock: Dict[str, Any]) -> int:
    """
    获取股票优先级等级
    
    Args:
        stock: 股票信息字典
    
    Returns:
        优先级等级（0=最高，数字越大优先级越低）
    """
    tags = stock.get('tags', [])
    
    for i, priority_tag in enumerate(PRIORITY_ORDER):
        if priority_tag in tags:
            return i
    
    # 没有优先级标签，返回最低优先级
    return len(PRIORITY_ORDER)


def generate_priority_report(watchlist: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    生成优先级报告
    
    Args:
        watchlist: 股池列表
    
    Returns:
        优先级报告字典
    """
    report = {
        "total_stocks": len(watchlist),
        "priority_groups": {},
        "high_priority_count": 0,
    }
    
    # 按优先级分组统计
    for priority_tag in PRIORITY_ORDER:
        count = 0
        for stock in watchlist:
            tags = stock.get('tags', [])
            if priority_tag in tags:
                count += 1
        
        if count > 0:
            report["priority_groups"][priority_tag] = count
    
    # 统计高优先级股票数量（核心仓位 + 高股息）
    high_priority_tags = ["核心仓位", "高股息"]
    for stock in watchlist:
        tags = stock.get('tags', [])
        if any(tag in tags for tag in high_priority_tags):
            report["high_priority_count"] += 1
    
    return report


def track_earnings_release_dates(watchlist: List[Dict[str, Any]]) -> Dict[str, Any]:
    """
    追踪财报发布日期
    
    Args:
        watchlist: 股池列表
    
    Returns:
        财报发布日期追踪字典
    """
    # 模拟财报发布日期（实际应从巨潮资讯API获取）
    earnings_calendar = {}
    
    for stock in watchlist:
        stock_code = stock['code']
        stock_name = stock['name']
        
        # 模拟财报发布日期（2026年3月15日-4月30日之间）
        # 使用股票代码的哈希值生成随机日期
        import hashlib
        hash_value = int(hashlib.md5(stock_code.encode()).hexdigest(), 16)
        day_offset = hash_value % 45  # 0-44天
        
        release_date = datetime(2026, 3, 15) + timedelta(days=day_offset)
        
        earnings_calendar[stock_code] = {
            "stock_code": stock_code,
            "stock_name": stock_name,
            "release_date": release_date.strftime("%Y-%m-%d"),
            "is_released": datetime.now() >= release_date,
        }
    
    return earnings_calendar


def sort_by_earnings_release_date(
    watchlist: List[Dict[str, Any]],
    earnings_calendar: Dict[str, Any],
) -> List[Dict[str, Any]]:
    """
    按财报发布日期排序股票
    
    Args:
        watchlist: 股池列表
        earnings_calendar: 财报发布日历
    
    Returns:
        排序后的股池列表（已发布财报的排前面）
    """
    # 分组：已发布财报 vs 未发布财报
    released_stocks = []
    unreleased_stocks = []
    
    for stock in watchlist:
        stock_code = stock['code']
        earnings_info = earnings_calendar.get(stock_code)
        
        if earnings_info and earnings_info.get('is_released'):
            released_stocks.append({
                **stock,
                'release_date': earnings_info['release_date'],
            })
        else:
            unreleased_stocks.append(stock)
    
    # 按发布日期排序（早发布的排前面）
    released_stocks.sort(key=lambda x: x['release_date'])
    
    # 合并：已发布财报的排前面
    sorted_stocks = released_stocks + unreleased_stocks
    
    return sorted_stocks


def adjust_analysis_frequency(total_stocks: int) -> Dict[str, int]:
    """
    根据股池规模调整分析频率
    
    Args:
        total_stocks: 股池总数
    
    Returns:
        分析频率配置字典
    """
    if total_stocks > 100:
        # 大股池：每日4只（上午2只，下午2只）
        return {
            "morning": 2,
            "afternoon": 2,
            "daily_total": 4,
            "estimated_days": total_stocks // 4,
        }
    elif total_stocks > 50:
        # 中股池：每日2只
        return {
            "morning": 1,
            "afternoon": 1,
            "daily_total": 2,
            "estimated_days": total_stocks // 2,
        }
    else:
        # 小股池：每日1只
        return {
            "morning": 1,
            "afternoon": 0,
            "daily_total": 1,
            "estimated_days": total_stocks,
        }


def generate_watchlist_analysis_plan(
    watchlist: List[Dict[str, Any]],
    analyzed_codes: List[str],
) -> Dict[str, Any]:
    """
    生成股池分析计划
    
    Args:
        watchlist: 股池列表
        analyzed_codes: 已分析股票代码列表
    
    Returns:
        分析计划字典
    """
    # 1. 优先级排序
    sorted_stocks = prioritize_stocks(watchlist)
    
    # 2. 财报发布日期追踪
    earnings_calendar = track_earnings_release_dates(sorted_stocks)
    
    # 3. 按财报发布日期排序
    sorted_by_earnings = sort_by_earnings_release_date(sorted_stocks, earnings_calendar)
    
    # 4. 过滤已分析股票
    pending_stocks = [
        stock for stock in sorted_by_earnings
        if stock['code'] not in analyzed_codes
    ]
    
    # 5. 调整分析频率
    frequency_config = adjust_analysis_frequency(len(pending_stocks))
    
    # 6. 生成分析计划
    plan = {
        "total_stocks": len(watchlist),
        "analyzed_count": len(analyzed_codes),
        "pending_count": len(pending_stocks),
        "progress_percent": round(len(analyzed_codes) / len(watchlist) * 100, 2),
        "frequency_config": frequency_config,
        "priority_report": generate_priority_report(watchlist),
        "earnings_calendar": earnings_calendar,
        "pending_stocks": pending_stocks[:10],  # 前10只待分析股票
        "next_stock": pending_stocks[0] if pending_stocks else None,
    }
    
    return plan


def print_watchlist_analysis_plan(plan: Dict[str, Any]) -> None:
    """打印股池分析计划（用于调试）"""
    print("=" * 60)
    print("  股池分析计划")
    print("=" * 60)
    print(f"  股池总数: {plan['total_stocks']} 只")
    print(f"  已分析: {plan['analyzed_count']} 只")
    print(f"  待分析: {plan['pending_count']} 只")
    print(f"  进度: {plan['progress_percent']}%")
    print("=" * 60)
    
    print("\n[优先级分组]")
    for tag, count in plan['priority_report']['priority_groups'].items():
        print(f"  {tag}: {count} 只")
    
    print("\n[分析频率]")
    freq = plan['frequency_config']
    print(f"  上午: {freq['morning']} 只")
    print(f"  下午: {freq['afternoon']} 只")
    print(f"  每日总计: {freq['daily_total']} 只")
    print(f"  预计完成天数: {freq['estimated_days']} 天")
    
    print("\n[待分析股票（前10只）]")
    for i, stock in enumerate(plan['pending_stocks'][:10], 1):
        release_date = stock.get('release_date', '未知')
        print(f"  {i}. {stock['name']} ({stock['code']}) - 财报发布: {release_date}")
    
    if plan['next_stock']:
        print(f"\n[下次分析] {plan['next_stock']['name']} ({plan['next_stock']['code']})")
    
    print("=" * 60)