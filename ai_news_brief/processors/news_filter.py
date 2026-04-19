# processors/news_filter.py
"""
相关性过滤器

关键词匹配 + 黑名单过滤 + 时效性判断
"""

import json
import logging
from datetime import datetime, timedelta
from config.settings import TIME_THRESHOLD

logger = logging.getLogger(__name__)


class NewsFilter:
    """相关性过滤器"""
    
    def __init__(self, keywords_file="config/keywords.json"):
        """
        初始化过滤器
        
        Args:
            keywords_file: 关键词配置文件路径
        """
        with open(keywords_file, "r", encoding="utf-8") as f:
            self.keywords = json.load(f)
    
    def is_relevant(self, news):
        """
        判断新闻是否相关
        
        Args:
            news: 新闻 dict
            
        Returns:
            bool: 是否相关
        """
        text = f"{news.get('title', '')} {news.get('summary', '')}".lower()
        
        # 黑名单过滤
        for keyword in self.keywords.get("blacklist_keywords", []):
            if keyword.lower() in text:
                logger.debug(f"黑名单过滤：{keyword}")
                return False
        
        # 关键词匹配
        primary_match = any(kw.lower() in text for kw in self.keywords.get("primary_keywords", []))
        secondary_match = any(kw.lower() in text for kw in self.keywords.get("secondary_keywords", []))
        
        if primary_match:
            return True
        if secondary_match:
            return True
        
        logger.debug(f"关键词不匹配：{news.get('title', '')}")
        return False
    
    def is_timely(self, news):
        """
        判断新闻是否有时效性
        
        Args:
            news: 新闻 dict
            
        Returns:
            bool: 是否有时效性
        """
        publish_date = news.get("publish_date")
        if not publish_date:
            return True
        
        try:
            pub_date = datetime.strptime(publish_date, "%Y-%m-%d")
            days_old = (datetime.now() - pub_date).days
            return days_old <= TIME_THRESHOLD
        except Exception:
            return True
    
    def filter(self, news_list):
        """
        过滤新闻列表
        
        Args:
            news_list: 新闻列表
            
        Returns:
            list: 过滤后的新闻列表
        """
        filtered = []
        
        for news in news_list:
            if self.is_relevant(news) and self.is_timely(news):
                filtered.append(news)
        
        logger.info(f"过滤完成：{len(news_list)} -> {len(filtered)}")
        return filtered
