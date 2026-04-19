# tests/test_web_scraper.py
"""测试 Web Scraping 抓取器"""

import pytest
from unittest.mock import patch, MagicMock
from fetchers.web_scraper import WebScraper


@pytest.fixture
def mock_response():
    """模拟 HTTP 响应"""
    mock = MagicMock()
    mock.status_code = 200
    mock.text = """
    <html>
        <article>
            <h1><a href="/post/1">标题 1</a></h1>
            <p>摘要 1</p>
        </article>
        <article>
            <h1><a href="/post/2">标题 2</a></h1>
            <p>摘要 2</p>
        </article>
    </html>
    """
    return mock


def test_fetch_success(mock_response):
    """测试成功抓取"""
    with patch("requests.get") as mock_get:
        mock_get.return_value = mock_response
        
        scraper = WebScraper()
        news_list = scraper.fetch("https://test.com/blog", {
            "article_selector": "article",
            "title_selector": "h1 a",
            "summary_selector": "p"
        })
        
        assert len(news_list) == 2
        assert news_list[0]["title"] == "标题 1"


def test_fetch_with_error():
    """测试网络错误"""
    with patch("requests.get") as mock_get:
        mock_get.side_effect = Exception("Network error")
        
        scraper = WebScraper()
        news_list = scraper.fetch("https://test.com/blog", {})
        
        assert len(news_list) == 0
