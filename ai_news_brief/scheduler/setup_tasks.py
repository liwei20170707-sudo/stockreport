#!/usr/bin/env python
# scheduler/setup_tasks.py
"""
Windows 定时任务创建脚本

创建 3 个定时任务：AI_News_Mon, AI_News_Wed, AI_News_Sat
"""

import subprocess
import sys
import os


def get_python_path():
    """获取 Python 解释器路径"""
    return sys.executable


def get_script_path():
    """获取调度器脚本路径"""
    current_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(current_dir, "scheduler.py")


def create_task(task_name, day_of_week):
    """
    创建 Windows 定时任务
    
    Args:
        task_name: 任务名称
        day_of_week: 星期几（1-7，1=周一）
    """
    python_path = get_python_path()
    script_path = get_script_path()
    
    # schtasks 命令
    command = [
        "schtasks", "/Create",
        "/TN", task_name,
        "/TR", f'"{python_path}" "{script_path}" --run-now',
        "/SC", "WEEKLY",
        "/D", day_of_week,
        "/ST", "12:30",
        "/RL", "HIGHEST",
        "/F"
    ]
    
    try:
        subprocess.run(command, check=True)
        print(f"[OK] 定时任务已创建：{task_name}（每周{day_of_week} 12:30）")
    except subprocess.CalledProcessError as e:
        print(f"[ERROR] 创建失败：{task_name}, 错误：{e}")
        print("提示：请以管理员身份运行此脚本")


def main():
    """主函数"""
    print("开始创建 AI 新闻简报定时任务...\n")
    
    # 创建 3 个任务
    create_task("AI_News_Mon", "MON")
    create_task("AI_News_Wed", "WED")
    create_task("AI_News_Sat", "SAT")
    
    print("\n[OK] 所有定时任务创建完成！")
    print("\n查看任务：打开 '任务计划程序' 或运行 'schtasks /Query | findstr AI_News'")
    print("删除任务：schtasks /Delete /TN AI_News_Mon /F")
    print("\n注意：如需以管理员身份运行，请右键点击 PowerShell -> 以管理员身份运行")


if __name__ == "__main__":
    main()
