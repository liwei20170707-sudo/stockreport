# processors/health_monitor.py
"""
数据源健康监控

监控成功率，失败率>30% 告警
"""

import logging
from data.history_db import NewsDatabase
from config.settings import ALERT_THRESHOLD

logger = logging.getLogger(__name__)


class HealthMonitor:
    """健康监控器"""
    
    def __init__(self, db=None):
        """
        初始化监控器
        
        Args:
            db: NewsDatabase 实例
        """
        self.db = db if db else NewsDatabase()
        self.alert_threshold = ALERT_THRESHOLD
    
    def record_success(self, source_name):
        """
        记录成功请求
        
        Args:
            source_name: 数据源名称
        """
        health = self.db.get_source_health(source_name)
        if health:
            total = health["total_requests"] + 1
            success_rate = (health["success_rate"] * health["total_requests"] + 1) / total
        else:
            total = 1
            success_rate = 1.0
        
        self.db.update_source_health(source_name, success_rate, total)
    
    def record_failure(self, source_name):
        """
        记录失败请求
        
        Args:
            source_name: 数据源名称
        """
        health = self.db.get_source_health(source_name)
        if health:
            total = health["total_requests"] + 1
            success_rate = (health["success_rate"] * health["total_requests"]) / total
        else:
            total = 1
            success_rate = 0.0
        
        self.db.update_source_health(source_name, success_rate, total)
        
        # 检查是否需要告警
        if success_rate < (1 - self.alert_threshold):
            logger.warning(f"数据源 {source_name} 成功率过低：{success_rate:.2%}")
    
    def get_health_report(self):
        """
        获取健康报告
        
        Returns:
            list: 健康报告列表
        """
        return self.db.get_all_source_health()
