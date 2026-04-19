# -*- coding: utf-8 -*-
"""
阿里云Coding云函数入口

用于部署到阿里云Coding云函数环境
"""
import json
import logging
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scheduler_daily_analysis import DailyAnalysisScheduler

# 配置日志
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# 创建控制台处理器
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)


def morning_handler(event, context):
    """
    上午分析函数
    触发时间：每天 07:35（北京时间）
    
    Args:
        event: 触发事件
        context: 运行上下文
    
    Returns:
        dict: 执行结果
    """
    logger.info("=" * 60)
    logger.info("开始执行上午分析任务")
    logger.info("=" * 60)
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('morning')
        
        result = {
            'statusCode': 200 if success else 500,
            'message': '上午分析完成' if success else '上午分析失败',
            'success': success,
            'timestamp': context.get('time', 'unknown') if context else 'local'
        }
        
        logger.info(f"执行结果: {result}")
        return result
        
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'message': f'执行失败: {str(e)}',
            'success': False
        }


def afternoon_handler(event, context):
    """
    下午分析函数
    触发时间：每天 13:57（北京时间）
    
    Args:
        event: 触发事件
        context: 运行上下文
    
    Returns:
        dict: 执行结果
    """
    logger.info("=" * 60)
    logger.info("开始执行下午分析任务")
    logger.info("=" * 60)
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('afternoon')
        
        result = {
            'statusCode': 200 if success else 500,
            'message': '下午分析完成' if success else '下午分析失败',
            'success': success,
            'timestamp': context.get('time', 'unknown') if context else 'local'
        }
        
        logger.info(f"执行结果: {result}")
        return result
        
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'message': f'执行失败: {str(e)}',
            'success': False
        }


def test_handler(event, context):
    """
    测试函数（手动触发）
    
    Args:
        event: 触发事件
        context: 运行上下文
    
    Returns:
        dict: 执行结果
    """
    logger.info("=" * 60)
    logger.info("测试模式：执行分析")
    logger.info("=" * 60)
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('morning')
        
        result = {
            'statusCode': 200 if success else 500,
            'message': '测试完成' if success else '测试失败',
            'success': success,
            'timestamp': context.get('time', 'unknown') if context else 'local'
        }
        
        logger.info(f"测试结果: {result}")
        return result
        
    except Exception as e:
        logger.error(f"测试失败: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'message': f'测试失败: {str(e)}',
            'success': False
        }


# 本地测试入口
if __name__ == '__main__':
    print("本地测试模式")
    result = test_handler({}, {})
    print(f"结果: {json.dumps(result, ensure_ascii=False, indent=2)}")