"""
analysis_history.py - 分析历史记录管理模块

功能：
  - SQLite 记录所有分析历史（包括手动执行和定时执行）
  - 记录分析时间、报告路径、评分、结论、执行模式等
  - 支持查询分析历史、统计分析进度
  - 解决进度文件与实际报告不一致的问题

数据库路径：data/cache/analysis_history.db
表结构：
  analysis_history (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    stock_code    TEXT NOT NULL,           -- 股票代码
    stock_name    TEXT NOT NULL,           -- 股票名称
    analysis_time TIMESTAMP NOT NULL,      -- 分析时间
    report_path   TEXT,                    -- 报告路径（HTML）
    md_path       TEXT,                    -- Markdown报告路径
    score         INTEGER,                 -- 综合评分
    conclusion    TEXT,                    -- 投资建议（积极/中性/谨慎）
    execution_mode TEXT NOT NULL,          -- 执行模式（scheduled/manual）
    duration      REAL,                    -- 分析耗时（秒）
    success       INTEGER NOT NULL,        -- 是否成功（1/0）
    error_message TEXT,                    -- 错误信息（失败时）
    api_calls     TEXT,                    -- API调用统计（JSON）
    cache_usage   TEXT,                    -- 缓存使用统计（JSON）
    created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
  )
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
from datetime import datetime
from typing import Dict, List, Optional, Any

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

DB_PATH = os.path.join(
    os.path.dirname(__file__), "cache", "analysis_history.db"
)


# ---------------------------------------------------------------------------
# 数据库初始化
# ---------------------------------------------------------------------------

def init_database() -> None:
    """初始化数据库表"""
    os.makedirs(os.path.dirname(DB_PATH), exist_ok=True)
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS analysis_history (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            stock_code    TEXT NOT NULL,
            stock_name    TEXT NOT NULL,
            analysis_time TIMESTAMP NOT NULL,
            report_path   TEXT,
            md_path       TEXT,
            score         INTEGER,
            conclusion    TEXT,
            execution_mode TEXT NOT NULL,
            duration      REAL,
            success       INTEGER NOT NULL,
            error_message TEXT,
            api_calls     TEXT,
            cache_usage   TEXT,
            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # 创建索引
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_stock_code 
        ON analysis_history(stock_code)
    """)
    
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_analysis_time 
        ON analysis_history(analysis_time)
    """)
    
    conn.commit()
    conn.close()
    logger.info("[分析历史] 数据库初始化完成: %s", DB_PATH)


# ---------------------------------------------------------------------------
# 记录分析历史
# ---------------------------------------------------------------------------

def record_analysis(
    stock_code: str,
    stock_name: str,
    report_path: Optional[str] = None,
    md_path: Optional[str] = None,
    score: Optional[int] = None,
    conclusion: Optional[str] = None,
    execution_mode: str = "manual",
    duration: Optional[float] = None,
    success: bool = True,
    error_message: Optional[str] = None,
    api_calls: Optional[Dict[str, int]] = None,
    cache_usage: Optional[Dict[str, bool]] = None,
) -> int:
    """
    记录一次分析历史
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        report_path: HTML报告路径
        md_path: Markdown报告路径
        score: 综合评分
        conclusion: 投资建议
        execution_mode: 执行模式（scheduled/manual）
        duration: 分析耗时（秒）
        success: 是否成功
        error_message: 错误信息
        api_calls: API调用统计
        cache_usage: 缓存使用统计
    
    Returns:
        记录ID
    """
    init_database()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    analysis_time = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    
    cursor.execute("""
        INSERT INTO analysis_history (
            stock_code, stock_name, analysis_time, report_path, md_path,
            score, conclusion, execution_mode, duration, success,
            error_message, api_calls, cache_usage
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        stock_code,
        stock_name,
        analysis_time,
        report_path,
        md_path,
        score,
        conclusion,
        execution_mode,
        duration,
        1 if success else 0,
        error_message,
        json.dumps(api_calls) if api_calls else None,
        json.dumps(cache_usage) if cache_usage else None,
    ))
    
    record_id = cursor.lastrowid
    conn.commit()
    conn.close()
    
    logger.info(
        "[分析历史] 记录成功: %s (%s) - %s模式 - ID=%d",
        stock_name, stock_code, execution_mode, record_id
    )
    
    return record_id


# ---------------------------------------------------------------------------
# 查询分析历史
# ---------------------------------------------------------------------------

def get_analyzed_stocks() -> List[str]:
    """获取所有已分析的股票代码列表"""
    init_database()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT DISTINCT stock_code 
        FROM analysis_history 
        WHERE success = 1 
        ORDER BY analysis_time DESC
    """)
    
    codes = [row[0] for row in cursor.fetchall()]
    conn.close()
    
    return codes


def get_last_analysis(stock_code: str) -> Optional[Dict[str, Any]]:
    """获取指定股票的最后一次分析记录"""
    init_database()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    cursor.execute("""
        SELECT * FROM analysis_history 
        WHERE stock_code = ? AND success = 1 
        ORDER BY analysis_time DESC 
        LIMIT 1
    """, (stock_code,))
    
    row = cursor.fetchone()
    conn.close()
    
    if row:
        return {
            "id": row[0],
            "stock_code": row[1],
            "stock_name": row[2],
            "analysis_time": row[3],
            "report_path": row[4],
            "md_path": row[5],
            "score": row[6],
            "conclusion": row[7],
            "execution_mode": row[8],
            "duration": row[9],
            "success": row[10],
            "error_message": row[11],
            "api_calls": json.loads(row[12]) if row[12] else None,
            "cache_usage": json.loads(row[13]) if row[13] else None,
            "created_at": row[14],
        }
    
    return None


def get_analysis_history(
    stock_code: Optional[str] = None,
    limit: int = 100,
    execution_mode: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    查询分析历史
    
    Args:
        stock_code: 股票代码（可选，不指定则查询所有）
        limit: 返回记录数量限制
        execution_mode: 执行模式过滤（可选）
    
    Returns:
        分析历史记录列表
    """
    init_database()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    if stock_code:
        if execution_mode:
            cursor.execute("""
                SELECT * FROM analysis_history 
                WHERE stock_code = ? AND execution_mode = ?
                ORDER BY analysis_time DESC 
                LIMIT ?
            """, (stock_code, execution_mode, limit))
        else:
            cursor.execute("""
                SELECT * FROM analysis_history 
                WHERE stock_code = ?
                ORDER BY analysis_time DESC 
                LIMIT ?
            """, (stock_code, limit))
    else:
        if execution_mode:
            cursor.execute("""
                SELECT * FROM analysis_history 
                WHERE execution_mode = ?
                ORDER BY analysis_time DESC 
                LIMIT ?
            """, (execution_mode, limit))
        else:
            cursor.execute("""
                SELECT * FROM analysis_history 
                ORDER BY analysis_time DESC 
                LIMIT ?
            """, (limit,))
    
    rows = cursor.fetchall()
    conn.close()
    
    history = []
    for row in rows:
        history.append({
            "id": row[0],
            "stock_code": row[1],
            "stock_name": row[2],
            "analysis_time": row[3],
            "report_path": row[4],
            "md_path": row[5],
            "score": row[6],
            "conclusion": row[7],
            "execution_mode": row[8],
            "duration": row[9],
            "success": row[10],
            "error_message": row[11],
            "api_calls": json.loads(row[12]) if row[12] else None,
            "cache_usage": json.loads(row[13]) if row[13] else None,
            "created_at": row[14],
        })
    
    return history


# ---------------------------------------------------------------------------
# 统计分析进度
# ---------------------------------------------------------------------------

def get_progress_stats() -> Dict[str, Any]:
    """获取分析进度统计"""
    init_database()
    
    conn = sqlite3.connect(DB_PATH)
    cursor = conn.cursor()
    
    # 总分析次数
    cursor.execute("SELECT COUNT(*) FROM analysis_history")
    total_count = cursor.fetchone()[0]
    
    # 成功分析次数
    cursor.execute("SELECT COUNT(*) FROM analysis_history WHERE success = 1")
    success_count = cursor.fetchone()[0]
    
    # 已分析股票数量（去重）
    cursor.execute("""
        SELECT COUNT(DISTINCT stock_code) 
        FROM analysis_history 
        WHERE success = 1
    """)
    analyzed_stocks = cursor.fetchone()[0]
    
    # 定时执行次数
    cursor.execute("""
        SELECT COUNT(*) FROM analysis_history 
        WHERE execution_mode = 'scheduled' AND success = 1
    """)
    scheduled_count = cursor.fetchone()[0]
    
    # 手动执行次数
    cursor.execute("""
        SELECT COUNT(*) FROM analysis_history 
        WHERE execution_mode = 'manual' AND success = 1
    """)
    manual_count = cursor.fetchone()[0]
    
    # 平均评分
    cursor.execute("""
        SELECT AVG(score) FROM analysis_history 
        WHERE success = 1 AND score IS NOT NULL
    """)
    avg_score = cursor.fetchone()[0] or 0
    
    # 平均耗时
    cursor.execute("""
        SELECT AVG(duration) FROM analysis_history 
        WHERE success = 1 AND duration IS NOT NULL
    """)
    avg_duration = cursor.fetchone()[0] or 0
    
    # 最近一次分析时间
    cursor.execute("""
        SELECT MAX(analysis_time) FROM analysis_history
    """)
    last_analysis_time = cursor.fetchone()[0]
    
    conn.close()
    
    return {
        "total_count": total_count,
        "success_count": success_count,
        "analyzed_stocks": analyzed_stocks,
        "scheduled_count": scheduled_count,
        "manual_count": manual_count,
        "avg_score": round(avg_score, 2),
        "avg_duration": round(avg_duration, 2),
        "last_analysis_time": last_analysis_time,
        "success_rate": round(success_count / total_count * 100, 2) if total_count > 0 else 0,
    }


# ---------------------------------------------------------------------------
# 同步进度文件
# ---------------------------------------------------------------------------

def sync_progress_file(progress_path: str) -> Dict[str, Any]:
    """
    从数据库同步进度文件
    
    Args:
        progress_path: 进度文件路径
    
    Returns:
        同步结果
    """
    import json
    
    # 从数据库获取已分析股票列表
    analyzed_codes = get_analyzed_stocks()
    
    # 读取现有进度文件
    if os.path.exists(progress_path):
        with open(progress_path, 'r', encoding='utf-8') as f:
            progress = json.load(f)
    else:
        progress = {
            'last_date': None,
            'analyzed_stocks': [],
            'pending_stocks': [],
            'report_dates': {}
        }
    
    # 合并已分析股票（去重）
    existing_codes = set(progress.get('analyzed_stocks', []))
    new_codes = set(analyzed_codes)
    all_codes = list(existing_codes | new_codes)
    
    # 更新进度文件
    progress['analyzed_stocks'] = all_codes
    progress['last_date'] = datetime.now().strftime('%Y-%m-%d')
    
    # 保存进度文件
    os.makedirs(os.path.dirname(progress_path), exist_ok=True)
    with open(progress_path, 'w', encoding='utf-8') as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)
    
    logger.info(
        "[进度同步] 已同步进度文件: %d 只股票（原有 %d + 新增 %d）",
        len(all_codes), len(existing_codes), len(new_codes - existing_codes)
    )
    
    return {
        "total_analyzed": len(all_codes),
        "existing_count": len(existing_codes),
        "new_count": len(new_codes - existing_codes),
        "progress_path": progress_path,
    }


# ---------------------------------------------------------------------------
# 初始化
# ---------------------------------------------------------------------------

# 模块加载时自动初始化数据库
init_database()