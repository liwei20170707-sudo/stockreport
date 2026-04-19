# fetchers/rss_fetcher.py
"""
RSS 源抓取模块

使用 feedparser 解析 RSS feeds
"""

import feedparser
import logging
from datetime import datetime
from email.utils import parsedate_to_datetime

logger = logging.getLogger(__name__)


class RSSFetcher:
    """RSS 源抓取器"""
    
    def __init__(self, timeout=10):
        self.timeout = timeout
    
    def fetch(self, url):
        """
        抓取 RSS 源
        
        Args:
            url: RSS 源 URL
            
        Returns:
            list: 新闻列表
        """
        try:
            # feedparser 不直接支持 timeout，需要通过 agent 设置
            import socket
            old_timeout = socket.getdefaulttimeout()
            socket.setdefaulttimeout(self.timeout)
            try:
                feed = feedparser.parse(url)
            finally:
                socket.setdefaulttimeout(old_timeout)
            news_list = []
            
            for entry in feed.entries:
                news = {
                    "title": entry.get("title", ""),
                    "url": entry.get("link", ""),
                    "summary": entry.get("summary", entry.get("description", "")),
                    "publish_date": self._parse_date(entry.get("published")),
                    "source": feed.feed.get("title", ""),
                    "category": "rss"
                }
                if news["title"] and news["url"]:
                    news_list.append(news)
            
            logger.info(f"RSS 抓取成功：{url}, 获取{len(news_list)}条")
            return news_list
            
        except Exception as e:
            logger.error(f"RSS 抓取失败：{url}, 错误：{e}")
            return []
    
    def _parse_date(self, date_str):
        """
        解析日期字符串
        
        Args:
            date_str: RSS 日期字符串
            
        Returns:
            str: YYYY-MM-DD 格式
        """
        if not date_str:
            return datetime.now().strftime("%Y-%m-%d")
        try:
            dt = parsedate_to_datetime(date_str)
            return dt.strftime("%Y-%m-%d")
        except Exception:
            return datetime.now().strftime("%Y-%m-%d")
