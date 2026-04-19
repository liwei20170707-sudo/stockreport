"""
cache_manager.py - 本地数据缓存模块（第四阶段 Task 4）

功能：
  - SQLite 缓存财务数据，按 symbol + 数据类型 + 日期 唯一存储
  - 财务报表数据：缓存有效期 3 天（数据更新慢）
  - 股票基本信息：缓存有效期 1 天
  - 支持 --no-cache 强制刷新 / --cache-only 离线模式
  - 完全透明：cache_manager 包装 fetcher，main.py 无感知

数据库路径：data/cache/stockreport_cache.db
表结构：
  cache_table (
    cache_key   TEXT PRIMARY KEY,   -- symbol:data_type
    data        TEXT,               -- JSON 序列化的 DataFrame
    cached_at   REAL,               -- Unix timestamp
    expires_at  REAL,               -- 过期时间 Unix timestamp
    symbol      TEXT,               -- 股票代码
    data_type   TEXT                -- 数据类型
  )
"""

from __future__ import annotations

import json
import logging
import os
import sqlite3
import time
from typing import Any, Callable, Optional

import pandas as pd

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

# 缓存有效期（秒）
TTL_FINANCIAL = 3 * 24 * 3600   # 财务报表：3 天
TTL_STOCK_INFO = 1 * 24 * 3600  # 股票基本信息：1 天
TTL_INDICATORS = 3 * 24 * 3600  # 关键财务指标：3 天

# 数据类型标识
DT_INCOME     = "income"
DT_BALANCE    = "balance"
DT_CASHFLOW   = "cashflow"
DT_INDICATORS = "indicators"
DT_STOCK_INFO = "stock_info"

_TTL_MAP = {
    DT_INCOME:     TTL_FINANCIAL,
    DT_BALANCE:    TTL_FINANCIAL,
    DT_CASHFLOW:   TTL_FINANCIAL,
    DT_INDICATORS: TTL_INDICATORS,
    DT_STOCK_INFO: TTL_STOCK_INFO,
}


# ---------------------------------------------------------------------------
# CacheManager 类
# ---------------------------------------------------------------------------

class CacheManager:
    """SQLite 缓存管理器，支持 DataFrame 和 dict 的透明序列化/反序列化。"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        os.makedirs(os.path.dirname(db_path), exist_ok=True)
        self._init_db()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(self.db_path, timeout=10)
        conn.execute("PRAGMA journal_mode=WAL")  # 并发写安全
        return conn

    def _init_db(self) -> None:
        """初始化数据库表结构。"""
        with self._connect() as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS cache_table (
                    cache_key  TEXT PRIMARY KEY,
                    data       TEXT NOT NULL,
                    data_meta  TEXT,
                    cached_at  REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    symbol     TEXT NOT NULL,
                    data_type  TEXT NOT NULL
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_symbol_type
                ON cache_table (symbol, data_type)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_expires
                ON cache_table (expires_at)
            """)
            conn.commit()
        logger.debug("缓存数据库初始化完成: %s", self.db_path)

    # ── 序列化 / 反序列化 ────────────────────────────────────────────────

    @staticmethod
    def _serialize(obj: Any) -> tuple[str, str]:
        """序列化 DataFrame 或 dict，返回 (data_json, meta_json)。"""
        if isinstance(obj, pd.DataFrame):
            # DataFrame → records JSON（日期转 ISO 字符串）
            records = []
            for _, row in obj.iterrows():
                rec = {}
                for col, val in row.items():
                    if pd.isna(val):
                        rec[col] = None
                    elif hasattr(val, "isoformat"):
                        rec[col] = val.isoformat()
                    else:
                        rec[col] = val
                records.append(rec)
            data_json = json.dumps(records, ensure_ascii=False)
            meta = {
                "type": "dataframe",
                "columns": list(obj.columns),
                "dtypes": {col: str(dtype) for col, dtype in obj.dtypes.items()},
            }
            return data_json, json.dumps(meta)
        elif isinstance(obj, dict):
            data_json = json.dumps(obj, ensure_ascii=False, default=str)
            meta = {"type": "dict"}
            return data_json, json.dumps(meta)
        else:
            raise TypeError(f"不支持缓存类型: {type(obj)}")

    @staticmethod
    def _deserialize(data_json: str, meta_json: str) -> Any:
        """反序列化，还原 DataFrame 或 dict。"""
        meta = json.loads(meta_json) if meta_json else {}
        obj_type = meta.get("type", "dict")

        if obj_type == "dataframe":
            records = json.loads(data_json)
            if not records:
                return pd.DataFrame()
            df = pd.DataFrame(records)
            # 还原日期列
            for col in df.columns:
                if "date" in col.lower() or "time" in col.lower():
                    try:
                        df[col] = pd.to_datetime(df[col], errors="coerce")
                    except Exception:
                        pass
            return df
        else:
            return json.loads(data_json)

    # ── 核心读写 ─────────────────────────────────────────────────────────

    def get(self, symbol: str, data_type: str) -> Optional[Any]:
        """
        读取缓存。未命中或已过期返回 None。

        Args:
            symbol:    股票代码
            data_type: 数据类型（见 DT_* 常量）

        Returns:
            缓存的 DataFrame / dict，或 None
        """
        cache_key = f"{symbol}:{data_type}"
        now = time.time()

        try:
            with self._connect() as conn:
                row = conn.execute(
                    "SELECT data, data_meta, expires_at FROM cache_table WHERE cache_key=?",
                    (cache_key,),
                ).fetchone()

            if row is None:
                logger.debug("[缓存] MISS  %s:%s", symbol, data_type)
                return None

            data_json, meta_json, expires_at = row
            if now > expires_at:
                logger.debug("[缓存] STALE %s:%s（已过期 %.0f 秒）",
                             symbol, data_type, now - expires_at)
                return None

            obj = self._deserialize(data_json, meta_json)
            remaining = int((expires_at - now) / 3600)
            logger.info("[缓存] HIT   %s:%s（剩余有效期 %d 小时）",
                        symbol, data_type, remaining)
            return obj

        except Exception as e:
            logger.warning("[缓存] 读取失败 %s:%s: %s", symbol, data_type, e)
            return None

    def set(self, symbol: str, data_type: str, obj: Any) -> bool:
        """
        写入缓存。

        Args:
            symbol:    股票代码
            data_type: 数据类型
            obj:       DataFrame 或 dict

        Returns:
            True 表示写入成功
        """
        cache_key = f"{symbol}:{data_type}"
        now = time.time()
        ttl = _TTL_MAP.get(data_type, TTL_FINANCIAL)
        expires_at = now + ttl

        try:
            data_json, meta_json = self._serialize(obj)
            with self._connect() as conn:
                conn.execute("""
                    INSERT OR REPLACE INTO cache_table
                    (cache_key, data, data_meta, cached_at, expires_at, symbol, data_type)
                    VALUES (?, ?, ?, ?, ?, ?, ?)
                """, (cache_key, data_json, meta_json, now, expires_at,
                      symbol, data_type))
                conn.commit()
            logger.debug("[缓存] SET   %s:%s（TTL=%ds）", symbol, data_type, ttl)
            return True
        except Exception as e:
            logger.warning("[缓存] 写入失败 %s:%s: %s", symbol, data_type, e)
            return False

    def invalidate(self, symbol: str, data_type: Optional[str] = None) -> int:
        """
        使缓存失效（删除）。

        Args:
            symbol:    股票代码
            data_type: 数据类型，None 表示删除该股票所有缓存

        Returns:
            删除的记录数
        """
        try:
            with self._connect() as conn:
                if data_type:
                    cur = conn.execute(
                        "DELETE FROM cache_table WHERE symbol=? AND data_type=?",
                        (symbol, data_type),
                    )
                else:
                    cur = conn.execute(
                        "DELETE FROM cache_table WHERE symbol=?",
                        (symbol,),
                    )
                conn.commit()
                count = cur.rowcount
            logger.info("[缓存] 已清除 %s %s，共 %d 条", symbol,
                        data_type or "全部", count)
            return count
        except Exception as e:
            logger.warning("[缓存] 清除失败: %s", e)
            return 0

    def clear_expired(self) -> int:
        """清除所有过期缓存，返回删除记录数。"""
        try:
            now = time.time()
            with self._connect() as conn:
                cur = conn.execute(
                    "DELETE FROM cache_table WHERE expires_at < ?", (now,)
                )
                conn.commit()
                count = cur.rowcount
            if count:
                logger.info("[缓存] 清理过期记录 %d 条", count)
            return count
        except Exception as e:
            logger.warning("[缓存] 清理过期失败: %s", e)
            return 0

    def stats(self) -> dict:
        """返回缓存统计信息。"""
        try:
            now = time.time()
            with self._connect() as conn:
                total = conn.execute(
                    "SELECT COUNT(*) FROM cache_table"
                ).fetchone()[0]
                valid = conn.execute(
                    "SELECT COUNT(*) FROM cache_table WHERE expires_at >= ?", (now,)
                ).fetchone()[0]
                expired = total - valid
                by_type = conn.execute(
                    "SELECT data_type, COUNT(*) FROM cache_table GROUP BY data_type"
                ).fetchall()
                symbols = conn.execute(
                    "SELECT DISTINCT symbol FROM cache_table WHERE expires_at >= ?"
                    " ORDER BY symbol", (now,)
                ).fetchall()
            return {
                "total": total,
                "valid": valid,
                "expired": expired,
                "by_type": dict(by_type),
                "symbols": [r[0] for r in symbols],
                "db_size_kb": round(os.path.getsize(self.db_path) / 1024, 1)
                              if os.path.exists(self.db_path) else 0,
            }
        except Exception as e:
            return {"error": str(e)}


# ---------------------------------------------------------------------------
# 全局单例
# ---------------------------------------------------------------------------

_instance: Optional[CacheManager] = None


def get_cache_manager() -> CacheManager:
    """获取全局 CacheManager 单例。"""
    global _instance
    if _instance is None:
        from config.settings import CACHE_DIR
        db_path = os.path.join(CACHE_DIR, "stockreport_cache.db")
        _instance = CacheManager(db_path)
    return _instance


# ---------------------------------------------------------------------------
# 带缓存的 fetch 包装函数
# ---------------------------------------------------------------------------

def cached_fetch(
    symbol: str,
    data_type: str,
    fetch_func: Callable[[], Any],
    no_cache: bool = False,
    cache_only: bool = False,
) -> Any:
    """
    通用缓存包装器。

    Args:
        symbol:     股票代码
        data_type:  数据类型（DT_* 常量）
        fetch_func: 实际数据获取函数（无参数，返回 DataFrame/dict）
        no_cache:   True 时忽略缓存，强制从网络获取
        cache_only: True 时只读缓存，缓存未命中时抛出异常

    Returns:
        DataFrame 或 dict

    Raises:
        RuntimeError: cache_only=True 且缓存未命中时
    """
    cm = get_cache_manager()

    # 1. 尝试读缓存（除非 no_cache）
    if not no_cache:
        cached = cm.get(symbol, data_type)
        if cached is not None:
            return cached

    # 2. 离线模式：缓存未命中直接报错
    if cache_only:
        raise RuntimeError(
            f"[--cache-only 模式] {symbol}:{data_type} 缓存未命中，"
            "请先在有网络的情况下运行一次以填充缓存"
        )

    # 3. 从网络获取
    obj = fetch_func()

    # 4. 写入缓存
    if obj is not None:
        if isinstance(obj, pd.DataFrame) and not obj.empty:
            cm.set(symbol, data_type, obj)
        elif isinstance(obj, dict) and obj:
            cm.set(symbol, data_type, obj)

    return obj


# ---------------------------------------------------------------------------
# 缓存状态打印
# ---------------------------------------------------------------------------

def print_cache_stats() -> None:
    """打印缓存统计信息到控制台。"""
    cm = get_cache_manager()
    s = cm.stats()
    if "error" in s:
        print(f"  [缓存] 读取统计失败: {s['error']}")
        return

    print(f"\n{'─'*50}")
    print(f"  📦 本地缓存统计")
    print(f"{'─'*50}")
    print(f"  总记录: {s['total']} 条（有效: {s['valid']}，过期: {s['expired']}）")
    print(f"  数据库大小: {s['db_size_kb']} KB")
    if s['by_type']:
        print(f"  各类型记录:")
        for dt, cnt in sorted(s['by_type'].items()):
            print(f"    {dt}: {cnt} 条")
    if s['symbols']:
        print(f"  已缓存股票: {', '.join(s['symbols'])}")
    print(f"{'─'*50}\n")
