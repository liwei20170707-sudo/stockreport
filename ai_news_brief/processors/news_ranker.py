# processors/news_ranker.py
"""
重要性排序器

来源权重 + 时效权重 + 综合排序
"""

import logging
from datetime import datetime, timedelta
from config.settings import MIN_NEWS_COUNT, MAX_NEWS_COUNT, DEFAULT_NEWS_COUNT

logger = logging.getLogger(__name__)


class NewsRanker:
    """重要性排序器"""
    
    def __init__(self):
        """初始化排序器"""
        pass
    
    def _calculate_source_score(self, news):
        """
        计算来源权重分
        
        Args:
            news: 新闻 dict
            
        Returns:
            float: 来源权重分
        """
        category = news.get("category", "")
        weight = news.get("weight", 0.5)
        
        if category == "official":
            return 1.0
        elif category == "rss":
            return weight
        else:
            return 0.5
    
    def _calculate_timeliness_score(self, news):
        """
        计算时效权重分
        
        Args:
            news: 新闻 dict
            
        Returns:
            float: 时效权重分
        """
        publish_date = news.get("publish_date")
        if not publish_date:
            return 0.5
        
        try:
            pub_date = datetime.strptime(publish_date, "%Y-%m-%d")
            days_old = (datetime.now() - pub_date).days
            
            if days_old == 0:
                return 1.0
            elif days_old == 1:
                return 0.8
            elif days_old == 2:
                return 0.6
            else:
                return 0.4
        except Exception:
            return 0.5
    
    def rank(self, news_list, target_count=None):
        """
        排序并返回指定数量的新闻
        
        Args:
            news_list: 新闻列表
            target_count: 目标数量，默认根据配置动态调整
            
        Returns:
            list: 排序后的新闻列表
        """
        if target_count is None:
            target_count = DEFAULT_NEWS_COUNT
        
        # 计算综合分数
        scored_news = []
        for news in news_list:
            source_score = self._calculate_source_score(news)
            timeliness_score = self._calculate_timeliness_score(news)
            
            # 综合分数：来源 60% + 时效 40%
            total_score = source_score * 0.6 + timeliness_score * 0.4
            
            scored_news.append((total_score, news))
        
        # 按分数降序排序
        scored_news.sort(key=lambda x: x[0], reverse=True)
        
        # 动态调整数量
        if len(scored_news) < MIN_NEWS_COUNT:
            result_count = len(scored_news)
        elif len(scored_news) > MAX_NEWS_COUNT:
            result_count = MAX_NEWS_COUNT
        else:
            result_count = min(target_count, len(scored_news))
        
        logger.info(f"排序完成：返回{result_count}条")
        return [news for score, news in scored_news[:result_count]]
