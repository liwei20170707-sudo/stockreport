# fetchers/__init__.py
from .rss_fetcher import RSSFetcher
from .web_scraper import WebScraper
from .news_aggregator import NewsAggregator

__all__ = ["RSSFetcher", "WebScraper", "NewsAggregator"]
