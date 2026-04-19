# tests/test_rss_fetcher.py
"""测试 RSS 抓取器"""

import pytest
from unittest.mock import patch
from fetchers.rss_fetcher import RSSFetcher


@pytest.fixture
def mock_feed():
    """模拟 RSS feed 数据"""
    return {
        "entries": [
            {
                "title": "测试新闻 1",
                "link": "http://test.com/1",
                "summary": "摘要 1",
                "published": "Sun, 19 Apr 2026 10:00:00 GMT"
            },
            {
                "title": "测试新闻 2",
                "link": "http://test.com/2",
                "summary": "摘要 2",
                "published": "Sun, 19 Apr 2026 11:00:00 GMT"
            }
        ],
        "feed": {"title": "测试数据源"}
    }


def test_fetch_success(mock_feed):
    """测试成功抓取 RSS"""
    with patch("feedparser.parse") as mock_parse:
        mock_parse.return_value = mock_feed
        
        fetcher = RSSFetcher()
        news_list = fetcher.fetch("http://test.com/rss")
        
        assert len(news_list) == 2
        assert news_list[0]["title"] == "测试新闻 1"
        assert news_list[0]["url"] == "http://test.com/1"


def test_fetch_empty_feed():
    """测试空 RSS 源"""
    with patch("feedparser.parse") as mock_parse:
        mock_parse.return_value = {"entries": [], "feed": {}}
        
        fetcher = RSSFetcher()
        news_list = fetcher.fetch("http://test.com/rss")
        
        assert len(news_list) == 0


def test_fetch_with_error():
    """测试网络错误"""
    with patch("feedparser.parse") as mock_parse:
        mock_parse.side_effect = Exception("Network error")
        
        fetcher = RSSFetcher()
        news_list = fetcher.fetch("http://test.com/rss")
        
        assert len(news_list) == 0
