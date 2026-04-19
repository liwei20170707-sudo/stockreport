# fetchers/news_aggregator.py
"""
新闻聚合器

统一 RSS 和 Scraping 接口，实现降级策略
"""

import json
import logging
from .rss_fetcher import RSSFetcher
from .web_scraper import WebScraper
from config.settings import REQUEST_INTERVAL

logger = logging.getLogger(__name__)


class NewsAggregator:
    """新闻聚合器"""
    
    def __init__(self, sources_file="config/sources.json"):
        """
        初始化聚合器
        
        Args:
            sources_file: 数据源配置文件路径
        """
        with open(sources_file, "r", encoding="utf-8") as f:
            self.sources = json.load(f)
        
        self.rss_fetcher = RSSFetcher()
        self.web_scraper = WebScraper()
    
    def fetch_all(self):
        """
        获取所有新闻
        
        Returns:
            list: 新闻列表
        """
        all_news = []
        
        # RSS 源
        for source in self.sources.get("rss_sources", []):
            if source.get("enabled"):
                news_list = self.rss_fetcher.fetch(source["url"])
                for news in news_list:
                    news["source_name"] = source["name"]
                    news["weight"] = source["weight"]
                all_news.extend(news_list)
        
        # Scraping 源
        for source in self.sources.get("scraping_sources", []):
            if source.get("enabled"):
                rules = source.get("scraping_rules", {})
                news_list = self.web_scraper.fetch(source["url"], rules)
                for news in news_list:
                    news["source_name"] = source["name"]
                    news["weight"] = source["weight"]
                all_news.extend(news_list)
        
        logger.info(f"聚合完成：共{len(all_news)}条新闻")
        return all_news
