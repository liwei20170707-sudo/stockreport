# data/history_db.py
"""
SQLite 数据库管理模块

管理三张表：
1. news_history: 已推送新闻记录
2. push_records: 推送记录
3. source_health: 数据源健康监控
"""

import sqlite3
import os
from datetime import datetime
from config.settings import DATA_DIR


class NewsDatabase:
    """新闻数据库管理类"""
    
    def __init__(self, db_path=None):
        if db_path is None:
            db_path = get_db_path()
        
        self.db_path = db_path
        self.conn = sqlite3.connect(db_path)
        self.cursor = self.conn.cursor()
        self.create_tables()
    
    def create_tables(self):
        """创建数据库表"""
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS news_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                url TEXT UNIQUE NOT NULL,
                title TEXT NOT NULL,
                publish_date TEXT,
                push_date TEXT NOT NULL,
                source_name TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS push_records (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                push_date TEXT NOT NULL,
                news_count INTEGER NOT NULL,
                success_rate REAL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.cursor.execute("""
            CREATE TABLE IF NOT EXISTS source_health (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_name TEXT UNIQUE NOT NULL,
                success_rate REAL NOT NULL,
                total_requests INTEGER DEFAULT 0,
                last_check TEXT,
                updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        
        self.conn.commit()
    
    def add_news(self, url, title, publish_date, source_name=None):
        """添加已推送新闻记录"""
        push_date = datetime.now().strftime("%Y-%m-%d")
        
        try:
            self.cursor.execute(
                "INSERT OR IGNORE INTO news_history (url, title, publish_date, push_date, source_name) VALUES (?, ?, ?, ?, ?)",
                (url, title, publish_date, push_date, source_name)
            )
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"数据库错误：{e}")
    
    def is_news_pushed(self, url):
        """检查新闻是否已推送"""
        self.cursor.execute("SELECT 1 FROM news_history WHERE url = ?", (url,))
        return self.cursor.fetchone() is not None
    
    def get_pushed_urls(self):
        """获取所有已推送的 URL"""
        self.cursor.execute("SELECT url FROM news_history")
        return {row[0] for row in self.cursor.fetchall()}
    
    def record_push(self, news_count, success_rate=None):
        """记录推送"""
        push_date = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        self.cursor.execute(
            "INSERT INTO push_records (push_date, news_count, success_rate) VALUES (?, ?, ?)",
            (push_date, news_count, success_rate)
        )
        self.conn.commit()
    
    def update_source_health(self, source_name, success_rate, total_requests):
        """更新数据源健康度"""
        last_check = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        try:
            self.cursor.execute(
                "INSERT OR REPLACE INTO source_health (source_name, success_rate, total_requests, last_check, updated_at) VALUES (?, ?, ?, ?, ?)",
                (source_name, success_rate, total_requests, last_check, datetime.now())
            )
            self.conn.commit()
        except sqlite3.Error as e:
            print(f"数据库错误：{e}")
    
    def get_source_health(self, source_name):
        """获取数据源健康度"""
        self.cursor.execute(
            "SELECT success_rate, total_requests, last_check FROM source_health WHERE source_name = ?",
            (source_name,)
        )
        
        row = self.cursor.fetchone()
        return {"success_rate": row[0], "total_requests": row[1], "last_check": row[2]} if row else None
    
    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()
    
    def __enter__(self):
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


def get_db_path():
    """获取数据库文件路径"""
    os.makedirs(DATA_DIR, exist_ok=True)
    return os.path.join(DATA_DIR, "news_history.db")


def init_db():
    """初始化数据库并返回实例"""
    return NewsDatabase()
