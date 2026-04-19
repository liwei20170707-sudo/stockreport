# fetchers/web_scraper.py
"""
Web Scraping 抓取模块

使用 requests + BeautifulSoup 抓取网页
"""

import requests
from bs4 import BeautifulSoup
import logging
from urllib.parse import urljoin
import time

logger = logging.getLogger(__name__)


class WebScraper:
    """Web Scraping 抓取器"""
    
    def __init__(self, timeout=10, retry_count=3, retry_delay=2):
        self.timeout = timeout
        self.retry_count = retry_count
        self.retry_delay = retry_delay
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
        })
    
    def fetch(self, url, rules):
        """
        抓取网页
        
        Args:
            url: 目标 URL
            rules: 抓取规则（article_selector, title_selector, link_selector, summary_selector）
            
        Returns:
            list: 新闻列表
        """
        for attempt in range(self.retry_count):
            try:
                response = self.session.get(url, timeout=self.timeout)
                response.raise_for_status()
                time.sleep(self.retry_delay)
                
                return self._parse_html(response.text, url, rules)
                
            except Exception as e:
                logger.warning(f"Scraping 失败 (尝试{attempt+1}/{self.retry_count}): {url}, 错误：{e}")
                if attempt == self.retry_count - 1:
                    logger.error(f"Scraping 失败：{url}, 错误：{e}")
                    return []
        
        return []
    
    def _parse_html(self, html, base_url, rules):
        """
        解析 HTML
        
        Args:
            html: HTML 内容
            base_url: 基础 URL
            rules: 抓取规则
            
        Returns:
            list: 新闻列表
        """
        soup = BeautifulSoup(html, "lxml")
        news_list = []
        
        articles = soup.select(rules.get("article_selector", "article"))
        
        for article in articles:
            title_elem = article.select_one(rules.get("title_selector", "h1 a"))
            link_elem = article.select_one(rules.get("link_selector", "a[href]"))
            summary_elem = article.select_one(rules.get("summary_selector", "p"))
            
            if title_elem and link_elem:
                title = title_elem.get_text(strip=True)
                link = urljoin(base_url, link_elem.get("href", ""))
                summary = summary_elem.get_text(strip=True)[:200] if summary_elem else ""
                
                news_list.append({
                    "title": title,
                    "url": link,
                    "summary": summary,
                    "source": base_url,
                    "category": "scraping"
                })
        
        logger.info(f"Scraping 成功：{base_url}, 获取{len(news_list)}条")
        return news_list
