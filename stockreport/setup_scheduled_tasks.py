#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
创建Windows定时任务
- 上午分析：7:30-8:00 随机时间
- 下午分析：13:30-14:00 随机时间
"""

import os
import random
import subprocess
import sys
from datetime import datetime, timedelta


def create_scheduled_task(task_name, python_exe, script_path, time_hour, time_minute):
    """创建Windows定时任务"""
    
    # 构建命令
    cmd = [
        'schtasks', '/create',
        '/tn', task_name,
        '/tr', f'"{python_exe}" "{script_path}"',
        '/sc', 'daily',
        '/st', f'{time_hour:02d}:{time_minute:02d}',
        '/f'  # 强制覆盖已存在的任务
    ]
    
    try:
        result = subprocess.run(cmd, capture_output=True, text=True, check=True)
        print(f"[OK] 定时任务创建成功: {task_name} ({time_hour:02d}:{time_minute:02d})")
        return True
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] 定时任务创建失败: {task_name}")
        print(f"错误信息: {e.stderr}")
        return False


def main():
    """主函数"""
    print("=" * 60)
    print("创建每日财报分析定时任务")
    print("=" * 60)
    
    # 获取Python解释器路径
    python_exe = r"C:\Users\lw\.workbuddy\binaries\python\envs\stockreport\Scripts\python.exe"
    script_path = r"C:\Users\lw\PyCharmMiscProject\stockreport\scheduler_daily_analysis.py"
    
    # 检查文件是否存在
    if not os.path.exists(python_exe):
        print(f"[ERROR] Python解释器不存在: {python_exe}")
        return
    
    if not os.path.exists(script_path):
        print(f"[ERROR] 脚本文件不存在: {script_path}")
        return
    
    print(f"Python解释器: {python_exe}")
    print(f"分析脚本: {script_path}")
    print()
    
    # 生成随机时间
    morning_minute = random.randint(30, 59)  # 7:30-7:59
    afternoon_minute = random.randint(30, 59)  # 13:30-13:59
    
    print(f"上午分析时间: 07:{morning_minute:02d}")
    print(f"下午分析时间: 13:{afternoon_minute:02d}")
    print()
    
    # 创建上午任务
    print("创建上午分析任务...")
    morning_success = create_scheduled_task(
        "StockReport_Morning_Analysis",
        python_exe,
        f"{script_path} --time-slot morning",
        7,
        morning_minute
    )
    
    # 创建下午任务
    print("\n创建下午分析任务...")
    afternoon_success = create_scheduled_task(
        "StockReport_Afternoon_Analysis",
        python_exe,
        f"{script_path} --time-slot afternoon",
        13,
        afternoon_minute
    )
    
    print()
    print("=" * 60)
    if morning_success and afternoon_success:
        print("[SUCCESS] 所有定时任务创建成功！")
        print()
        print("定时任务详情:")
        print(f"  - 上午分析: 每天 07:{morning_minute:02d}")
        print(f"  - 下午分析: 每天 13:{afternoon_minute:02d}")
        print()
        print("查看任务: 打开「任务计划程序」搜索 'StockReport'")
        print("手动测试: python scheduler_daily_analysis.py --time-slot morning --test")
    else:
        print("[ERROR] 部分定时任务创建失败，请检查权限")
    print("=" * 60)


if __name__ == '__main__':
    main()