#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
progress_sync.py - 进度同步工具

功能：
  - 从报告文件扫描并同步进度
  - 从数据库同步进度文件
  - 清理重复分析记录
  - 显示进度统计信息

用法：
  python progress_sync.py                    # 同步进度文件
  python progress_sync.py --scan-reports     # 从报告文件扫描
  python progress_sync.py --stats            # 显示统计信息
  python progress_sync.py --cleanup          # 清理重复记录
"""

import os
import sys
import json
import argparse
from datetime import datetime
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.analysis_history import (
    get_analyzed_stocks,
    get_progress_stats,
    sync_progress_file,
    record_analysis,
)


def scan_reports_and_sync():
    """从报告文件扫描并同步到数据库"""
    reports_dir = os.path.join(
        os.path.dirname(__file__), "output", "reports"
    )
    
    if not os.path.exists(reports_dir):
        print(f"[ERROR] 报告目录不存在: {reports_dir}")
        return
    
    # 扫描所有HTML报告
    html_files = list(Path(reports_dir).glob("*.html"))
    
    print(f"[扫描] 发现 {len(html_files)} 个HTML报告")
    
    # 提取股票代码和名称
    records = []
    for html_file in html_files:
        filename = html_file.name
        # 格式：002832_比音勒芬_20260410_135701.html
        parts = filename.replace(".html", "").split("_")
        
        if len(parts) >= 2:
            stock_code = parts[0]
            stock_name = parts[1]
            analysis_time_str = parts[2] + "_" + parts[3] if len(parts) >= 4 else parts[2]
            
            # 解析时间
            try:
                analysis_time = datetime.strptime(analysis_time_str, "%Y%m%d_%H%M%S")
            except:
                analysis_time = datetime.strptime(parts[2], "%Y%m%d")
            
            records.append({
                "stock_code": stock_code,
                "stock_name": stock_name,
                "analysis_time": analysis_time,
                "report_path": str(html_file),
                "md_path": str(html_file).replace(".html", ".md"),
            })
    
    # 按时间排序
    records.sort(key=lambda x: x["analysis_time"])
    
    print(f"[扫描] 解析成功 {len(records)} 条记录")
    
    # 记录到数据库（标记为历史导入）
    new_count = 0
    for record in records:
        # 检查是否已存在
        existing = get_analyzed_stocks()
        if record["stock_code"] not in existing:
            record_analysis(
                stock_code=record["stock_code"],
                stock_name=record["stock_name"],
                report_path=record["report_path"],
                md_path=record["md_path"],
                execution_mode="history_import",  # 标记为历史导入
                success=True,
            )
            new_count += 1
    
    print(f"[同步] 新增 {new_count} 条历史记录到数据库")
    
    # 同步进度文件
    progress_path = os.path.join(
        os.path.dirname(__file__), "config", "analysis_progress.json"
    )
    sync_result = sync_progress_file(progress_path)
    
    print(f"[完成] 进度文件已更新: {sync_result['total_analyzed']} 只股票")


def show_stats():
    """显示进度统计信息"""
    stats = get_progress_stats()
    
    print("=" * 60)
    print("  分析进度统计")
    print("=" * 60)
    print(f"  总分析次数:     {stats['total_count']}")
    print(f"  成功分析次数:   {stats['success_count']}")
    print(f"  成功率:         {stats['success_rate']}%")
    print(f"  已分析股票数:   {stats['analyzed_stocks']} 只")
    print(f"  定时执行次数:   {stats['scheduled_count']}")
    print(f"  手动执行次数:   {stats['manual_count']}")
    print(f"  平均评分:       {stats['avg_score']}")
    print(f"  平均耗时:       {stats['avg_duration']} 秒")
    print(f"  最近分析时间:   {stats['last_analysis_time']}")
    print("=" * 60)
    
    # 显示股池信息
    watchlist_path = os.path.join(
        os.path.dirname(__file__), "config", "watchlist.json"
    )
    if os.path.exists(watchlist_path):
        with open(watchlist_path, 'r', encoding='utf-8') as f:
            watchlist = json.load(f)
        
        total_stocks = len(watchlist.get('stocks', []))
        analyzed_stocks = stats['analyzed_stocks']
        coverage = round(analyzed_stocks / total_stocks * 100, 2) if total_stocks > 0 else 0
        
        print(f"  股池总数:       {total_stocks} 只")
        print(f"  覆盖率:         {coverage}%")
        print("=" * 60)


def cleanup_duplicates():
    """清理重复分析记录"""
    import sqlite3
    from data.analysis_history import DB_PATH, init_database
    
    init_database()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 查找重复记录（同一股票、同一天、同一模式）
    cursor.execute("""
        SELECT stock_code, analysis_time, execution_mode, COUNT(*) as count
        FROM analysis_history
        WHERE success = 1
        GROUP BY stock_code, DATE(analysis_time), execution_mode
        HAVING count > 1
    """)
    
    duplicates = cursor.fetchall()
    
    if not duplicates:
        print("[清理] 未发现重复记录")
        conn.close()
        return
    
    print(f"[清理] 发现 {len(duplicates)} 组重复记录")
    
    # 删除重复记录（保留最早的）
    for stock_code, analysis_time, execution_mode, count in duplicates:
        cursor.execute("""
            DELETE FROM analysis_history
            WHERE stock_code = ? 
            AND DATE(analysis_time) = DATE(?)
            AND execution_mode = ?
            AND id NOT IN (
                SELECT MIN(id) FROM analysis_history
                WHERE stock_code = ?
                AND DATE(analysis_time) = DATE(?)
                AND execution_mode = ?
                AND success = 1
            )
        """, (stock_code, analysis_time, execution_mode, 
              stock_code, analysis_time, execution_mode))
    
    deleted_count = cursor.rowcount
    conn.commit()
    conn.close()
    
    print(f"[清理] 已删除 {deleted_count} 条重复记录")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="进度同步工具")
    
    parser.add_argument(
        "--scan-reports",
        action="store_true",
        help="从报告文件扫描并同步到数据库"
    )
    
    parser.add_argument(
        "--stats",
        action="store_true",
        help="显示进度统计信息"
    )
    
    parser.add_argument(
        "--cleanup",
        action="store_true",
        help="清理重复分析记录"
    )
    
    parser.add_argument(
        "--sync",
        action="store_true",
        help="从数据库同步进度文件"
    )
    
    args = parser.parse_args()
    
    if args.scan_reports:
        scan_reports_and_sync()
    elif args.stats:
        show_stats()
    elif args.cleanup:
        cleanup_duplicates()
    elif args.sync:
        progress_path = os.path.join(
            os.path.dirname(__file__), "config", "analysis_progress.json"
        )
        sync_result = sync_progress_file(progress_path)
        print(f"[同步] 进度文件已更新: {sync_result['total_analyzed']} 只股票")
    else:
        # 默认：显示统计 + 同步进度
        show_stats()
        print()
        progress_path = os.path.join(
            os.path.dirname(__file__), "config", "analysis_progress.json"
        )
        sync_result = sync_progress_file(progress_path)
        print(f"[同步] 进度文件已更新: {sync_result['total_analyzed']} 只股票")


if __name__ == "__main__":
    main()