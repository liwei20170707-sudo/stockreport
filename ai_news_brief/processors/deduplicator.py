# processors/deduplicator.py
"""
智能去重器

URL 去重 + 标题相似度去重
"""

import difflib
import logging
from data.history_db import NewsDatabase
from config.settings import TITLE_SIMILARITY_THRESHOLD

logger = logging.getLogger(__name__)


class Deduplicator:
    """智能去重器"""
    
    def __init__(self, db=None, similarity_threshold=None):
        """
        初始化去重器
        
        Args:
            db: NewsDatabase 实例
            similarity_threshold: 标题相似度阈值，默认使用配置值
        """
        self.db = db if db else NewsDatabase()
        self.similarity_threshold = similarity_threshold or TITLE_SIMILARITY_THRESHOLD
    
    def deduplicate(self, news_list):
        """
        去重
        
        Args:
            news_list: 新闻列表
            
        Returns:
            list: 去重后的新闻列表
        """
        pushed_urls = self.db.get_pushed_urls()
        unique_news = []
        seen_titles = []
        
        for news in news_list:
            # URL 去重
            if news["url"] in pushed_urls:
                logger.debug(f"URL 去重：{news['url']}")
                continue
            
            # 标题相似度去重
            is_similar = False
            for seen_title in seen_titles:
                similarity = difflib.SequenceMatcher(None, news["title"], seen_title).ratio()
                if similarity > self.similarity_threshold:
                    is_similar = True
                    logger.debug(f"标题相似去重：{news['title']} ~ {seen_title}")
                    break
            
            if not is_similar:
                unique_news.append(news)
                seen_titles.append(news["title"])
        
        logger.info(f"去重完成：{len(news_list)} -> {len(unique_news)}")
        return unique_news
