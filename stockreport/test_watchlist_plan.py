#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
test_watchlist_plan.py - 股池分析计划测试脚本

功能：
  - 测试优先级排序功能
  - 测试财报发布日期追踪功能
  - 测试动态调整分析频率功能
  - 生成股池分析计划

用法：
  python test_watchlist_plan.py
"""

import os
import sys
import json

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.watchlist_manager_enhanced import (
    prioritize_stocks,
    get_high_priority_stocks,
    generate_priority_report,
    track_earnings_release_dates,
    generate_watchlist_analysis_plan,
    print_watchlist_analysis_plan,
)
from data.analysis_history import get_analyzed_stocks


def main():
    """主函数"""
    print("=" * 60)
    print("  股池管理优化测试")
    print("=" * 60)
    
    # 1. 加载股池
    watchlist_path = os.path.join(os.path.dirname(__file__), "config", "watchlist.json")
    
    if not os.path.exists(watchlist_path):
        print("[ERROR] 股池文件不存在")
        return
    
    with open(watchlist_path, 'r', encoding='utf-8') as f:
        watchlist_data = json.load(f)
    
    watchlist = watchlist_data.get('stocks', [])
    print(f"\n[股池] 加载 {len(watchlist)} 只股票")
    
    # 2. 测试优先级排序
    print("\n[测试] 优先级排序:")
    sorted_stocks = prioritize_stocks(watchlist)
    print(f"  排序完成，前10只:")
    for i, stock in enumerate(sorted_stocks[:10], 1):
        tags = stock.get('tags', [])
        print(f"  {i}. {stock['name']} ({stock['code']}) - {tags}")
    
    # 3. 测试优先级报告
    print("\n[测试] 优先级报告:")
    priority_report = generate_priority_report(watchlist)
    print(f"  总股票数: {priority_report['total_stocks']}")
    print(f"  高优先级股票数: {priority_report['high_priority_count']}")
    for tag, count in priority_report['priority_groups'].items():
        print(f"  {tag}: {count} 只")
    
    # 4. 测试财报发布日期追踪
    print("\n[测试] 财报发布日期追踪:")
    earnings_calendar = track_earnings_release_dates(watchlist[:10])
    for stock_code, info in earnings_calendar.items():
        print(f"  {info['stock_name']} ({stock_code}): {info['release_date']} - {'已发布' if info['is_released'] else '未发布'}")
    
    # 5. 测试股池分析计划
    print("\n[测试] 股池分析计划:")
    analyzed_codes = get_analyzed_stocks()
    plan = generate_watchlist_analysis_plan(watchlist, analyzed_codes)
    print_watchlist_analysis_plan(plan)
    
    print("\n[完成] 股池管理优化测试完成")


if __name__ == "__main__":
    main()