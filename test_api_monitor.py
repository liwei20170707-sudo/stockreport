"""
test_api_monitor.py - 测试 API 监控功能

测试内容：
  1. API 监控器初始化
  2. 频率限制功能
  3. API 健康状态检测
  4. 装饰器自动监控
"""

import logging
import time
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from data.api_monitor import get_api_monitor, APIMonitor
from data.valuation_fetcher import fetch_realtime_price

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_api_monitor_basic():
    """测试 API 监控器基本功能"""
    logger.info("=" * 60)
    logger.info("测试 1：API 监控器基本功能")
    logger.info("=" * 60)
    
    monitor = get_api_monitor()
    
    # 测试状态报告
    monitor.print_status_report()
    
    # 测试频率限制
    logger.info("\n测试频率限制：连续调用 5 次")
    for i in range(5):
        can_call = monitor.wait_for_rate_limit("test_api")
        logger.info(f"  第 {i+1} 次：{'✅ 可以调用' if can_call else '❌ 不允许'}")
    
    logger.info("✅ 测试 1 完成\n")


def test_api_health_status():
    """测试 API 健康状态检测"""
    logger.info("=" * 60)
    logger.info("测试 2：API 健康状态检测")
    logger.info("=" * 60)
    
    monitor = get_api_monitor()
    
    # 模拟 API 调用（成功）
    logger.info("\n模拟成功调用：")
    for i in range(3):
        monitor.record_call("test_success_api", success=True, duration=0.5)
        status = monitor.get_api_status("test_success_api")
        logger.info(f"  第 {i+1} 次：成功率 {status.success_rate()*100:.1f}%，连续失败 {status.consecutive_failures}")
    
    # 模拟 API 调用（失败）
    logger.info("\n模拟失败调用（连续 5 次）：")
    for i in range(5):
        monitor.record_call("test_fail_api", success=False, duration=0.3, error_msg="测试错误")
        status = monitor.get_api_status("test_fail_api")
        logger.info(f"  第 {i+1} 次：成功率 {status.success_rate()*100:.1f}%，连续失败 {status.consecutive_failures}，健康状态 {'✅' if status.is_healthy else '❌'}")
    
    # 检查不健康 API 的冷却状态
    status = monitor.get_api_status("test_fail_api")
    if status.cooldown_until:
        remaining = status.cooldown_until - time.time()
        logger.info(f"  冷却剩余时间：{remaining:.1f} 秒")
    
    logger.info("✅ 测试 2 完成\n")


def test_real_api_call():
    """测试真实 API 调用（带监控）"""
    logger.info("=" * 60)
    logger.info("测试 3：真实 API 调用（带监控）")
    logger.info("=" * 60)
    
    # 测试股票代码（贵州茅台）
    test_symbol = "600519"
    
    logger.info(f"\n获取 {test_symbol} 实时价格...")
    try:
        price = fetch_realtime_price(test_symbol)
        if price:
            logger.info(f"✅ 成功获取价格：{price:.2f} 元")
        else:
            logger.warning("⚠️ 价格获取失败，返回 None")
    except Exception as e:
        logger.error(f"❌ 获取价格异常：{e}")
    
    # 查看监控状态
    monitor = get_api_monitor()
    logger.info("\nAPI 监控状态：")
    for api_name in ["eastmoney_bid_ask", "eastmoney_spot"]:
        status = monitor.get_api_status(api_name)
        if status:
            logger.info(f"  {api_name}：成功率 {status.success_rate()*100:.1f}%，平均耗时 {status.avg_duration:.2f}秒")
    
    logger.info("✅ 测试 3 完成\n")


def test_summary_report():
    """测试监控摘要报告"""
    logger.info("=" * 60)
    logger.info("测试 4：监控摘要报告")
    logger.info("=" * 60)
    
    monitor = get_api_monitor()
    summary = monitor.get_summary()
    
    logger.info(f"\n总 API 数量：{summary['total_apis']}")
    logger.info(f"健康 API：{summary['healthy_apis']}")
    logger.info(f"不健康 API：{summary['unhealthy_apis']}")
    logger.info(f"今日总调用：{summary['total_calls_today']} 次")
    logger.info(f"成功率：{summary['success_rate_today']*100:.2f}%")
    
    logger.info("\n各 API 详情：")
    for api_name, details in summary['api_details'].items():
        status_str = "✅ 健康" if details['is_healthy'] else "❌ 不健康"
        logger.info(f"  {api_name} [{status_str}]")
        logger.info(f"    成功率：{details['success_rate']*100:.2f}%")
        logger.info(f"    平均耗时：{details['avg_duration']:.2f}秒")
        logger.info(f"    连续失败：{details['consecutive_failures']} 次")
    
    logger.info("✅ 测试 4 完成\n")


def main():
    """运行所有测试"""
    logger.info("\n" + "=" * 60)
    logger.info("API 监控功能测试")
    logger.info("=" * 60 + "\n")
    
    try:
        test_api_monitor_basic()
        test_api_health_status()
        test_real_api_call()
        test_summary_report()
        
        logger.info("=" * 60)
        logger.info("✅ 所有测试完成")
        logger.info("=" * 60)
        
        # 最终状态报告
        monitor = get_api_monitor()
        monitor.print_status_report()
        
    except Exception as e:
        logger.error(f"❌ 测试失败：{e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()