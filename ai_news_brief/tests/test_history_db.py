# tests/test_history_db.py
"""测试数据库模块"""

from data.history_db import NewsDatabase


def test_db_initialization():
    """测试数据库初始化"""
    db = NewsDatabase(":memory:")
    assert db.conn is not None
    assert db.cursor is not None
    db.close()


def test_create_tables():
    """测试表创建"""
    db = NewsDatabase(":memory:")
    db.create_tables()
    
    db.cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
    tables = [row[0] for row in db.cursor.fetchall()]
    assert "news_history" in tables
    assert "push_records" in tables
    assert "source_health" in tables
    db.close()


def test_add_and_query_news():
    """测试添加和查询新闻"""
    db = NewsDatabase(":memory:")
    db.create_tables()
    
    db.add_news("http://test.com/1", "测试标题", "2026-04-19")
    
    assert db.is_news_pushed("http://test.com/1") is True
    assert db.is_news_pushed("http://test.com/2") is False
    db.close()


def test_get_pushed_urls():
    """测试获取已推送 URL 列表"""
    db = NewsDatabase(":memory:")
    db.create_tables()
    
    db.add_news("http://test.com/1", "标题 1", "2026-04-19")
    db.add_news("http://test.com/2", "标题 2", "2026-04-18")
    
    urls = db.get_pushed_urls()
    assert len(urls) == 2
    assert "http://test.com/1" in urls
    assert "http://test.com/2" in urls
    db.close()


def test_record_push():
    """测试记录推送"""
    db = NewsDatabase(":memory:")
    db.create_tables()
    
    db.record_push(10, 0.95)
    
    db.cursor.execute("SELECT COUNT(*) FROM push_records")
    count = db.cursor.fetchone()[0]
    assert count == 1
    db.close()


def test_update_source_health():
    """测试更新数据源健康度"""
    db = NewsDatabase(":memory:")
    db.create_tables()
    
    db.update_source_health("test_source", 0.9, 10)
    
    health = db.get_source_health("test_source")
    assert health is not None
    assert health["success_rate"] == 0.9
    assert health["total_requests"] == 10
    db.close()
