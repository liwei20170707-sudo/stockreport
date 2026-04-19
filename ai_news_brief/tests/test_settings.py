# tests/test_settings.py
"""测试配置模块"""

from config.settings import (
    REQUEST_INTERVAL,
    TIME_THRESHOLD,
    MIN_NEWS_COUNT,
    MAX_NEWS_COUNT,
    DEFAULT_NEWS_COUNT,
    TITLE_SIMILARITY_THRESHOLD,
    LOG_LEVEL,
)


def test_request_interval_is_positive():
    """测试请求间隔为正数"""
    assert REQUEST_INTERVAL > 0


def test_time_threshold_is_positive():
    """测试时效阈值为正数"""
    assert TIME_THRESHOLD > 0


def test_news_count_range():
    """测试新闻条数范围合理"""
    assert MIN_NEWS_COUNT <= DEFAULT_NEWS_COUNT <= MAX_NEWS_COUNT


def test_similarity_threshold_range():
    """测试相似度阈值在 0-1 之间"""
    assert 0 <= TITLE_SIMILARITY_THRESHOLD <= 1


def test_log_level_is_valid():
    """测试日志级别有效"""
    assert LOG_LEVEL in ["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"]
