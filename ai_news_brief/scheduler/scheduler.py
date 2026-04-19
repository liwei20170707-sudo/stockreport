#!/usr/bin/env python
# scheduler/scheduler.py
"""
定时调度器

APScheduler 定时任务，每周一、三、六 12:30 触发
"""

import argparse
import logging
from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.cron import CronTrigger
from config.settings import LOG_LEVEL, LOG_FORMAT, LOG_FILE
from main import run_brief

# 配置日志
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def create_scheduler():
    """创建调度器"""
    scheduler = BlockingScheduler()
    
    # 添加定时任务：每周一、三、六 07:30（与 Claw 项目保持一致）
    trigger = CronTrigger(day_of_week="mon,wed,sat", hour="7", minute="30")
    scheduler.add_job(run_brief, trigger=trigger, id="ai_news_brief")
    
    logger.info("调度器已创建：每周一、三、六 07:30 执行")
    return scheduler


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description="AI 新闻简报调度器")
    parser.add_argument("--run-now", action="store_true", help="立即运行一次")
    parser.add_argument("--test", action="store_true", help="测试模式（不推送）")
    
    args = parser.parse_args()
    
    if args.run_now:
        logger.info("手动运行简报生成")
        run_brief(test_mode=args.test)
        return
    
    # 启动调度器
    scheduler = create_scheduler()
    
    try:
        logger.info("启动调度器...")
        scheduler.start()
    except (KeyboardInterrupt, SystemExit):
        logger.info("调度器已停止")


if __name__ == "__main__":
    main()
