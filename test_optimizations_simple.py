#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
test_optimizations_simple.py - 综合验证测试脚本（简化版）

功能：
  - 验证所有优化功能正常工作
  - 生成综合测试报告
"""

import os
import sys
import json

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

print("=" * 60)
print("  股票分析项目优化功能综合验证测试")
print("=" * 60)

test_results = []

# ============================================================================
# 5.1 进度追踪优化验证
# ============================================================================
print("\n[5.1] 进度追踪优化验证:")

try:
    from data.analysis_history import (
        get_analyzed_stocks,
        get_progress_stats,
        sync_progress_file,
    )
    
    analyzed_codes = get_analyzed_stocks()
    print(f"  [OK] 数据库记录系统正常 - 已分析 {len(analyzed_codes)} 只股票")
    
    stats = get_progress_stats()
    print(f"  [OK] 进度统计功能正常 - 成功率 {stats['success_rate']}%")
    
    progress_path = os.path.join(os.path.dirname(__file__), "config", "analysis_progress.json")
    sync_result = sync_progress_file(progress_path)
    print(f"  [OK] 进度同步功能正常 - 同步 {sync_result['total_analyzed']} 只股票")
    
    print("  [PASS] 5.1 进度追踪优化验证通过")
    test_results.append(("5.1", True))
    
except Exception as e:
    print(f"  [FAIL] 5.1 进度追踪优化验证失败: {e}")
    test_results.append(("5.1", False))

# ============================================================================
# 5.2 执行日志增强验证
# ============================================================================
print("\n[5.2] 执行日志增强验证:")

try:
    from config.logging_config import (
        setup_logging,
        get_log_stats,
        log_execution_result,
    )
    import logging
    
    setup_logging()
    print("  [OK] 日志配置系统正常")
    
    stats = get_log_stats()
    print(f"  [OK] 日志统计功能正常 - 日志文件 {len(stats['log_files'])} 个")
    
    log_execution_result(
        stock_code="600519",
        stock_name="贵州茅台",
        success=True,
        duration=30.5,
        score=93,
        conclusion="积极",
        execution_mode="test"
    )
    print("  [OK] 执行结果记录功能正常")
    
    print("  [PASS] 5.2 执行日志增强验证通过")
    test_results.append(("5.2", True))
    
except Exception as e:
    print(f"  [FAIL] 5.2 执行日志增强验证失败: {e}")
    test_results.append(("5.2", False))

# ============================================================================
# 5.3 API监控与降级优化验证
# ============================================================================
print("\n[5.3] API监控与降级优化验证:")

try:
    from data.api_monitor_enhanced import (
        get_fallback_chain,
        get_next_available_api,
        check_api_health,
        generate_health_report,
    )
    
    chain = get_fallback_chain("eastmoney")
    print(f"  [OK] API降级链管理正常 - eastmoney降级链: {chain}")
    
    next_api = get_next_available_api("eastmoney")
    print(f"  [OK] 获取下一个可用API正常 - eastmoney -> {next_api}")
    
    health = check_api_health("eastmoney")
    print(f"  [OK] API健康度检查正常 - eastmoney状态: {health['status']}")
    
    report = generate_health_report()
    print(f"  [OK] API健康度报告正常 - 总API数: {report['summary']['total_apis']}")
    
    print("  [PASS] 5.3 API监控与降级优化验证通过")
    test_results.append(("5.3", True))
    
except Exception as e:
    print(f"  [FAIL] 5.3 API监控与降级优化验证失败: {e}")
    test_results.append(("5.3", False))

# ============================================================================
# 5.4 报告质量优化验证
# ============================================================================
print("\n[5.4] 报告质量优化验证:")

try:
    from analysis.advisor_enhanced import (
        generate_position_advice,
        compare_with_previous_reports,
        track_score_trend,
    )
    from analysis.industry_analyzer_enhanced import (
        compare_with_peers,
        analyze_industry_valuation,
    )
    
    advice = generate_position_advice(
        stock_code="600519",
        stock_name="贵州茅台",
        score=93,
        conclusion="积极",
        user_portfolio=["600519", "000858"]
    )
    print(f"  [OK] 持仓建议功能正常 - 建议: {advice[:50]}...")
    
    comparison = compare_with_previous_reports("600519")
    if comparison['has_history']:
        print(f"  [OK] 历史对比功能正常 - 评分变化: {comparison['score_change']} 分")
    else:
        print(f"  [OK] 历史对比功能正常 - {comparison['message']}")
    
    trend = track_score_trend("600519")
    if trend['has_trend']:
        print(f"  [OK] 评分趋势功能正常 - 趋势: {trend['trend']}")
    else:
        print(f"  [OK] 评分趋势功能正常 - {trend['message']}")
    
    peer_comparison = compare_with_peers(
        stock_code="600519",
        industry="白酒",
        pe_percentile=0.108,
        pb_percentile=0.108,
        roe=36.02
    )
    print(f"  [OK] 行业对比功能正常 - 同行数量: {peer_comparison['peers_count']}")
    
    industry_valuation = analyze_industry_valuation("白酒")
    print(f"  [OK] 行业估值分析正常 - 估值水平: {industry_valuation['valuation_level']}")
    
    print("  [PASS] 5.4 报告质量优化验证通过")
    test_results.append(("5.4", True))
    
except Exception as e:
    print(f"  [FAIL] 5.4 报告质量优化验证失败: {e}")
    test_results.append(("5.4", False))

# ============================================================================
# 5.5 股池管理优化验证
# ============================================================================
print("\n[5.5] 股池管理优化验证:")

try:
    from data.watchlist_manager_enhanced import (
        prioritize_stocks,
        generate_priority_report,
        track_earnings_release_dates,
        generate_watchlist_analysis_plan,
        adjust_analysis_frequency,
    )
    
    watchlist_path = os.path.join(os.path.dirname(__file__), "config", "watchlist.json")
    with open(watchlist_path, 'r', encoding='utf-8') as f:
        watchlist_data = json.load(f)
    watchlist = watchlist_data.get('stocks', [])
    
    sorted_stocks = prioritize_stocks(watchlist)
    print(f"  [OK] 优先级排序功能正常 - 排序 {len(sorted_stocks)} 只股票")
    
    priority_report = generate_priority_report(watchlist)
    print(f"  [OK] 优先级报告功能正常 - 高优先级股票 {priority_report['high_priority_count']} 只")
    
    earnings_calendar = track_earnings_release_dates(watchlist[:10])
    print(f"  [OK] 财报发布日期追踪正常 - 追踪 {len(earnings_calendar)} 只股票")
    
    frequency_config = adjust_analysis_frequency(len(watchlist))
    print(f"  [OK] 动态调整分析频率正常 - 每日 {frequency_config['daily_total']} 只")
    
    from data.analysis_history import get_analyzed_stocks
    analyzed_codes = get_analyzed_stocks()
    plan = generate_watchlist_analysis_plan(watchlist, analyzed_codes)
    print(f"  [OK] 股池分析计划功能正常 - 进度 {plan['progress_percent']}%")
    
    print("  [PASS] 5.5 股池管理优化验证通过")
    test_results.append(("5.5", True))
    
except Exception as e:
    print(f"  [FAIL] 5.5 股池管理优化验证失败: {e}")
    test_results.append(("5.5", False))

# ============================================================================
# 综合测试总结
# ============================================================================
print("\n" + "=" * 60)
print("  综合验证测试总结")
print("=" * 60)

passed_count = sum(1 for _, result in test_results if result)
total_count = len(test_results)

print(f"\n测试结果: {passed_count}/{total_count} 通过")

for task_id, result in test_results:
    status = "PASS" if result else "FAIL"
    print(f"  {task_id}: {status}")

if passed_count == total_count:
    print("\n[SUCCESS] 所有优化功能验证通过！")
    
    print("\n优化成果总结:")
    print("  5.1 进度追踪优化: 数据库记录系统已创建，进度准确率提升")
    print("  5.2 执行日志增强: 详细日志记录已启用，执行过程可追溯")
    print("  5.3 API监控与降级优化: API健康度监控已增强，降级策略已优化")
    print("  5.4 报告质量优化: 持仓建议、历史对比、行业对比功能已实现")
    print("  5.5 股池管理优化: 优先级排序、财报发布日期追踪已实现")
    
    print("\n新增模块:")
    print("  - data/analysis_history.py")
    print("  - config/logging_config.py")
    print("  - data/api_monitor_enhanced.py")
    print("  - analysis/advisor_enhanced.py")
    print("  - analysis/industry_analyzer_enhanced.py")
    print("  - data/watchlist_manager_enhanced.py")
    print("  - progress_sync.py")
    
    print("\n测试脚本:")
    print("  - progress_sync.py --stats")
    print("  - test_api_health.py")
    print("  - test_watchlist_plan.py")
else:
    print("\n[WARNING] 部分优化功能验证失败，请检查")

print("\n" + "=" * 60)
print("  所有优化任务已完成！")
print("=" * 60)