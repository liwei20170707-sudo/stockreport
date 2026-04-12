"""
api_monitor_enhanced.py - API监控增强功能（新增）

新增功能：
  1. API降级链管理
  2. API健康度报告
  3. 获取下一个可用API
"""

from typing import Dict, Any, List, Optional
from datetime import datetime
import time

# 导入原有的API监控模块
from .api_monitor import get_api_monitor, APIMonitor

# API 降级链配置
FALLBACK_CHAINS = {
    "eastmoney": ["eastmoney", "akshare", "baostock", "cache"],
    "tickflow": ["tickflow", "baostock", "akshare", "cache"],
    "baostock": ["baostock", "akshare", "cache"],
    "akshare": ["akshare", "cache"],
    "aliyun_llm": ["aliyun_llm", "template"],  # AI引擎降级链
}


def get_fallback_chain(api_name: str) -> List[str]:
    """
    获取API降级链
    
    Args:
        api_name: API名称
    
    Returns:
        降级链列表（如 ["eastmoney", "akshare", "baostock", "cache"]）
    """
    return FALLBACK_CHAINS.get(api_name, [api_name, "cache"])


def get_next_available_api(api_name: str) -> Optional[str]:
    """
    获取下一个可用的API（从降级链中）
    
    Args:
        api_name: 当前API名称
    
    Returns:
        下一个可用的API名称，如果没有则返回None
    """
    monitor = get_api_monitor()
    fallback_chain = get_fallback_chain(api_name)
    
    # 找到当前API在降级链中的位置
    try:
        current_index = fallback_chain.index(api_name)
    except ValueError:
        current_index = 0
    
    # 从当前API之后的降级链中找第一个健康的API
    for i in range(current_index + 1, len(fallback_chain)):
        next_api = fallback_chain[i]
        
        # cache和template总是可用
        if next_api in ["cache", "template"]:
            return next_api
        
        # 检查API健康状态
        if next_api in monitor._api_status:
            status = monitor._api_status[next_api]
            if status.is_healthy:
                return next_api
        else:
            # 没有记录的API，假设可用
            return next_api
    
    # 所有API都不健康，返回最后一个降级选项
    return fallback_chain[-1] if fallback_chain else None


def check_api_health(api_name: str) -> Dict[str, Any]:
    """
    检查API健康状态
    
    Args:
        api_name: API名称
    
    Returns:
        健康状态字典
    """
    monitor = get_api_monitor()
    
    if api_name not in monitor._api_status:
        return {
            "api_name": api_name,
            "status": "unknown",
            "is_healthy": True,
            "message": "API未调用过，假设可用"
        }
    
    status = monitor._api_status[api_name]
    
    return {
        "api_name": api_name,
        "status": "healthy" if status.is_healthy else "unhealthy",
        "is_healthy": status.is_healthy,
        "total_calls": status.total_calls,
        "success_calls": status.success_calls,
        "failed_calls": status.failed_calls,
        "success_rate": round(status.success_rate() * 100, 2),
        "consecutive_failures": status.consecutive_failures,
        "avg_duration": round(status.avg_duration, 2),
        "cooldown_remaining": round(status.cooldown_until - time.time(), 2) if status.cooldown_until else 0,
        "message": f"成功率 {status.success_rate()*100:.1f}%，连续失败 {status.consecutive_failures} 次"
    }


def generate_health_report() -> Dict[str, Any]:
    """
    生成所有API的健康度报告
    
    Returns:
        健康度报告字典
    """
    monitor = get_api_monitor()
    
    report = {
        "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "apis": {},
        "summary": {
            "total_apis": len(monitor._api_status),
            "healthy_apis": 0,
            "unhealthy_apis": 0,
            "unknown_apis": 0,
        }
    }
    
    for api_name, status in monitor._api_status.items():
        health_info = check_api_health(api_name)
        report["apis"][api_name] = health_info
        
        if health_info["status"] == "healthy":
            report["summary"]["healthy_apis"] += 1
        elif health_info["status"] == "unhealthy":
            report["summary"]["unhealthy_apis"] += 1
        else:
            report["summary"]["unknown_apis"] += 1
    
    return report


def print_health_report() -> None:
    """打印API健康度报告（用于调试）"""
    report = generate_health_report()
    
    print("=" * 60)
    print("  API 健康度报告")
    print("=" * 60)
    print(f"  生成时间: {report['generated_at']}")
    print(f"  总API数: {report['summary']['total_apis']}")
    print(f"  健康: {report['summary']['healthy_apis']}")
    print(f"  不健康: {report['summary']['unhealthy_apis']}")
    print("=" * 60)
    
    for api_name, health_info in report["apis"].items():
        status_icon = "✅" if health_info["is_healthy"] else "❌"
        print(f"  {status_icon} {api_name}: {health_info['message']}")
    
    print("=" * 60)