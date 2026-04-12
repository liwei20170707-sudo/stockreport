"""
api_monitor.py - API 调用监控与频率限制（v5.3 增强）

功能：
  1. 请求频率限制（Rate Limiting）- 防止请求过快被封禁
  2. API 状态监控 - 记录 API 调用成功/失败率
  3. 全局请求间隔控制 - 确保所有 API 调用之间有最小间隔
  4. API 健康度检测 - 自动识别不稳定的 API 并调整策略
  5. API 降级链管理 - 支持多级降级策略
  6. API 健康度报告 - 生成健康度统计报告
"""

import logging
import time
import json
import threading
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Optional, Callable, Any, List
from dataclasses import dataclass, field
from functools import wraps

logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────────────────────────────────────
# 配置参数
# ─────────────────────────────────────────────────────────────────────────────

# 最小请求间隔（秒）- 防止请求过快
MIN_REQUEST_INTERVAL = 0.5  # 每次请求至少间隔 0.5 秒

# 每分钟最大请求次数
MAX_REQUESTS_PER_MINUTE = 30

# API 健康度阈值（连续失败次数）
API_HEALTH_THRESHOLD = 5  # 连续失败 5 次，标记为不健康

# 不健康 API 的冷却时间（秒）
UNHEALTHY_API_COOLDOWN = 60  # 60 秒内不调用该 API

# 监控数据保存路径
MONITOR_DATA_FILE = Path(__file__).parent / "cache" / "api_monitor.json"

# API 降级链配置
FALLBACK_CHAINS = {
    "eastmoney": ["eastmoney", "akshare", "baostock", "cache"],
    "tickflow": ["tickflow", "baostock", "akshare", "cache"],
    "baostock": ["baostock", "akshare", "cache"],
    "akshare": ["akshare", "cache"],
    "aliyun_llm": ["aliyun_llm", "template"],  # AI引擎降级链
}


# ─────────────────────────────────────────────────────────────────────────────
# 数据结构
# ─────────────────────────────────────────────────────────────────────────────

@dataclass
class APICallRecord:
    """单次 API 调用记录"""
    timestamp: float
    api_name: str
    success: bool
    duration: float  # 耗时（秒）
    error_msg: Optional[str] = None


@dataclass
class APIHealthStatus:
    """API 健康状态"""
    api_name: str
    total_calls: int = 0
    success_calls: int = 0
    failed_calls: int = 0
    consecutive_failures: int = 0  # 连续失败次数
    last_success_time: Optional[float] = None
    last_failure_time: Optional[float] = None
    avg_duration: float = 0.0
    is_healthy: bool = True
    cooldown_until: Optional[float] = None  # 冷却结束时间
    
    def success_rate(self) -> float:
        """成功率"""
        if self.total_calls == 0:
            return 0.0
        return self.success_calls / self.total_calls
    
    def update_success(self, duration: float):
        """更新成功记录"""
        self.total_calls += 1
        self.success_calls += 1
        self.consecutive_failures = 0
        self.last_success_time = time.time()
        self.avg_duration = (self.avg_duration * (self.success_calls - 1) + duration) / self.success_calls
        self.is_healthy = True
        self.cooldown_until = None
    
    def update_failure(self, error_msg: str):
        """更新失败记录"""
        self.total_calls += 1
        self.failed_calls += 1
        self.consecutive_failures += 1
        self.last_failure_time = time.time()
        
        # 判断是否不健康
        if self.consecutive_failures >= API_HEALTH_THRESHOLD:
            self.is_healthy = False
            self.cooldown_until = time.time() + UNHEALTHY_API_COOLDOWN
            logger.warning("[API监控] %s 连续失败 %d 次，标记为不健康，冷却 %d 秒",
                         self.api_name, self.consecutive_failures, UNHEALTHY_API_COOLDOWN)


# ─────────────────────────────────────────────────────────────────────────────
# API 监控器
# ─────────────────────────────────────────────────────────────────────────────

class APIMonitor:
    """API 调用监控器（单例模式）"""
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self._initialized = True
        self._api_status: Dict[str, APIHealthStatus] = {}
        self._call_history: list[APICallRecord] = []
        self._last_request_time: float = 0.0
        self._request_count_per_minute: int = 0
        self._minute_start_time: float = time.time()
        self._global_lock = threading.Lock()
        
        # 加载历史数据
        self._load_monitor_data()
        
        logger.info("[API监控] 监控器已启动")
    
    def _load_monitor_data(self):
        """加载历史监控数据"""
        if not MONITOR_DATA_FILE.exists():
            return
        
        try:
            with open(MONITOR_DATA_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 恢复 API 健康状态
            for api_name, status_data in data.get('api_status', {}).items():
                self._api_status[api_name] = APIHealthStatus(
                    api_name=api_name,
                    total_calls=status_data.get('total_calls', 0),
                    success_calls=status_data.get('success_calls', 0),
                    failed_calls=status_data.get('failed_calls', 0),
                    consecutive_failures=status_data.get('consecutive_failures', 0),
                    last_success_time=status_data.get('last_success_time'),
                    last_failure_time=status_data.get('last_failure_time'),
                    avg_duration=status_data.get('avg_duration', 0.0),
                    is_healthy=status_data.get('is_healthy', True),
                    cooldown_until=status_data.get('cooldown_until')
                )
            
            logger.info("[API监控] 加载历史数据成功，共 %d 个 API", len(self._api_status))
        
        except Exception as e:
            logger.warning("[API监控] 加载历史数据失败：%s", e)
    
    def _save_monitor_data(self):
        """保存监控数据"""
        try:
            MONITOR_DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
            
            data = {
                'updated_at': datetime.now().isoformat(),
                'api_status': {
                    api_name: {
                        'total_calls': status.total_calls,
                        'success_calls': status.success_calls,
                        'failed_calls': status.failed_calls,
                        'consecutive_failures': status.consecutive_failures,
                        'last_success_time': status.last_success_time,
                        'last_failure_time': status.last_failure_time,
                        'avg_duration': status.avg_duration,
                        'is_healthy': status.is_healthy,
                        'cooldown_until': status.cooldown_until
                    }
                    for api_name, status in self._api_status.items()
                }
            }
            
            with open(MONITOR_DATA_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
        
        except Exception as e:
            logger.warning("[API监控] 保存监控数据失败：%s", e)
    
    def wait_for_rate_limit(self, api_name: str) -> bool:
        """
        等待频率限制（在调用 API 前执行）
        
        Returns:
            True: 可以调用
            False: API 不健康或冷却中，不应调用
        """
        with self._global_lock:
            current_time = time.time()
            
            # 1. 检查 API 健康状态
            if api_name in self._api_status:
                status = self._api_status[api_name]
                
                # 检查是否在冷却期
                if not status.is_healthy and status.cooldown_until:
                    if current_time < status.cooldown_until:
                        remaining = status.cooldown_until - current_time
                        logger.warning("[API监控] %s 不健康，冷却剩余 %.1f 秒，跳过调用",
                                     api_name, remaining)
                        return False
                    else:
                        # 冷却期结束，重置状态
                        status.is_healthy = True
                        status.consecutive_failures = 0
                        status.cooldown_until = None
                        logger.info("[API监控] %s 冷却期结束，重新启用", api_name)
            
            # 2. 检查每分钟请求次数
            if current_time - self._minute_start_time >= 60:
                # 新的一分钟，重置计数
                self._minute_start_time = current_time
                self._request_count_per_minute = 0
            
            if self._request_count_per_minute >= MAX_REQUESTS_PER_MINUTE:
                # 超过每分钟限制，等待
                wait_time = 60 - (current_time - self._minute_start_time)
                logger.warning("[API监控] 每分钟请求次数已达上限 %d，等待 %.1f 秒",
                             MAX_REQUESTS_PER_MINUTE, wait_time)
                time.sleep(wait_time)
                self._minute_start_time = time.time()
                self._request_count_per_minute = 0
            
            # 3. 检查最小请求间隔
            elapsed = current_time - self._last_request_time
            if elapsed < MIN_REQUEST_INTERVAL:
                wait_time = MIN_REQUEST_INTERVAL - elapsed
                logger.debug("[API监控] 请求间隔不足 %.2f 秒，等待 %.2f 秒",
                           MIN_REQUEST_INTERVAL, wait_time)
                time.sleep(wait_time)
            
            # 更新请求时间
            self._last_request_time = time.time()
            self._request_count_per_minute += 1
            
            return True
    
    def record_call(self, api_name: str, success: bool, duration: float, 
                    error_msg: Optional[str] = None):
        """记录 API 调用结果"""
        with self._global_lock:
            # 初始化 API 状态
            if api_name not in self._api_status:
                self._api_status[api_name] = APIHealthStatus(api_name=api_name)
            
            # 更新状态
            status = self._api_status[api_name]
            if success:
                status.update_success(duration)
            else:
                status.update_failure(error_msg or "未知错误")
            
            # 记录调用历史（只保留最近 1000 条）
            record = APICallRecord(
                timestamp=time.time(),
                api_name=api_name,
                success=success,
                duration=duration,
                error_msg=error_msg
            )
            self._call_history.append(record)
            if len(self._call_history) > 1000:
                self._call_history = self._call_history[-1000:]
            
            # 每 10 次调用保存一次数据
            if status.total_calls % 10 == 0:
                self._save_monitor_data()
    
    def get_api_status(self, api_name: str) -> Optional[APIHealthStatus]:
        """获取 API 状态"""
        return self._api_status.get(api_name)
    
    def get_all_status(self) -> Dict[str, APIHealthStatus]:
        """获取所有 API 状态"""
        return self._api_status.copy()
    
    def get_summary(self) -> Dict[str, Any]:
        """获取监控摘要"""
        summary = {
            'total_apis': len(self._api_status),
            'healthy_apis': sum(1 for s in self._api_status.values() if s.is_healthy),
            'unhealthy_apis': sum(1 for s in self._api_status.values() if not s.is_healthy),
            'total_calls_today': sum(s.total_calls for s in self._api_status.values()),
            'success_rate_today': 0.0,
            'api_details': {}
        }
        
        # 计算整体成功率
        total_success = sum(s.success_calls for s in self._api_status.values())
        total_calls = sum(s.total_calls for s in self._api_status.values())
        if total_calls > 0:
            summary['success_rate_today'] = total_success / total_calls
        
        # 各 API 详情
        for api_name, status in self._api_status.items():
            summary['api_details'][api_name] = {
                'success_rate': status.success_rate(),
                'avg_duration': status.avg_duration,
                'is_healthy': status.is_healthy,
                'consecutive_failures': status.consecutive_failures
            }
        
        return summary
    
    def print_status_report(self):
        """打印状态报告"""
        summary = self.get_summary()
        
        logger.info("=" * 60)
        logger.info("[API监控] 状态报告")
        logger.info("=" * 60)
        logger.info("总 API 数量：%d（健康：%d，不健康：%d）",
                   summary['total_apis'], summary['healthy_apis'], summary['unhealthy_apis'])
        logger.info("今日总调用：%d 次，成功率：%.2f%%",
                   summary['total_calls_today'], summary['success_rate_today'] * 100)
        logger.info("-" * 60)
        
        for api_name, details in summary['api_details'].items():
            status_str = "✅ 健康" if details['is_healthy'] else "❌ 不健康"
            logger.info("%s [%s] 成功率：%.2f%%，平均耗时：%.2f秒，连续失败：%d",
                       api_name, status_str, details['success_rate'] * 100,
                       details['avg_duration'], details['consecutive_failures'])
        
        logger.info("=" * 60)


# ─────────────────────────────────────────────────────────────────────────────
# 装饰器：自动监控 API 调用
# ─────────────────────────────────────────────────────────────────────────────

def monitor_api_call(api_name: str):
    """
    装饰器：自动监控 API 调用
    
    Args:
        api_name: API 名称（如 "eastmoney_bid_ask", "eastmoney_spot"）
    
    Usage:
        @monitor_api_call("eastmoney_bid_ask")
        def fetch_realtime_price(symbol: str):
            ...
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            monitor = APIMonitor()
            
            # 1. 检查频率限制
            if not monitor.wait_for_rate_limit(api_name):
                # API 不健康，直接返回失败
                logger.warning("[API监控] %s 不健康，跳过调用", api_name)
                return None
            
            # 2. 执行调用
            start_time = time.time()
            try:
                result = func(*args, **kwargs)
                duration = time.time() - start_time
                
                # 记录成功
                monitor.record_call(api_name, success=True, duration=duration)
                
                return result
            
            except Exception as e:
                duration = time.time() - start_time
                
                # 记录失败
                monitor.record_call(api_name, success=False, duration=duration, 
                                   error_msg=str(e))
                
                # 继续抛出异常，让上层处理
                raise
        
        return wrapper
    return decorator


# ─────────────────────────────────────────────────────────────────────────────
# 全局单例
# ─────────────────────────────────────────────────────────────────────────────

# 获取全局监控器实例
def get_api_monitor() -> APIMonitor:
    """获取全局 API 监控器实例"""
    return APIMonitor()


# ─────────────────────────────────────────────────────────────────────────────
# CLI 入口
# ─────────────────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s: %(message)s'
    )
    
    monitor = get_api_monitor()
    monitor.print_status_report()