"""
data_source_manager.py - 统一数据源管理器

功能：
  1. 统一管理多个数据源（TickFlow、BaoStock、AkShare）
  2. 自动选择最优数据源
  3. 提供降级策略
  4. 统一接口调用

数据源优先级：
  - 实时行情：TickFlow（实时）→ BaoStock（日级）→ AkShare
  - 历史K线：TickFlow（高质量）→ BaoStock（稳定）→ AkShare
  - 财务报表：BaoStock（免费）→ AkShare（新浪）→ TickFlow
"""

import logging
from typing import Optional, List, Dict, Any
from datetime import datetime, timedelta

import pandas as pd

from .tickflow_fetcher import TickFlowFetcher
from .baostock_fetcher import BaoStockFetcher
from .valuation_fetcher import fetch_realtime_price as akshare_fetch_realtime_price
from .valuation_fetcher import fetch_hist_price as akshare_fetch_hist_price

logger = logging.getLogger(__name__)


class DataSourceManager:
    """统一数据源管理器"""
    
    def __init__(self):
        """初始化数据源"""
        self.tickflow = None
        self.baostock = None
        
        # 尝试初始化各个数据源
        self._init_data_sources()
    
    def _init_data_sources(self):
        """初始化数据源"""
        # 1. 尝试初始化 TickFlow
        try:
            self.tickflow = TickFlowFetcher()
            logger.info("[数据源管理器] TickFlow 初始化成功")
        except Exception as e:
            logger.warning(f"[数据源管理器] TickFlow 初始化失败: {e}")
        
        # 2. 尝试初始化 BaoStock
        try:
            self.baostock = BaoStockFetcher()
            logger.info("[数据源管理器] BaoStock 初始化成功")
        except Exception as e:
            logger.warning(f"[数据源管理器] BaoStock 初始化失败: {e}")
    
    def fetch_realtime_price(self, symbol: str) -> Optional[float]:
        """
        获取实时价格（带降级策略）
        
        数据源优先级：
          1. TickFlow（实时行情）
          2. BaoStock（最新收盘价）
          3. AkShare（实时行情）
        
        Args:
            symbol: 6 位股票代码
        
        Returns:
            最新价格，失败返回 None
        """
        logger.info(f"[数据源管理器] 获取 {symbol} 实时价格")
        
        # 1. 尝试 TickFlow（实时行情）
        if self.tickflow:
            try:
                price = self.tickflow.fetch_latest_close(symbol)
                if price:
                    logger.info(f"[数据源管理器] TickFlow 成功: {price:.2f}")
                    return price
            except Exception as e:
                logger.warning(f"[数据源管理器] TickFlow 失败: {e}")
        
        # 2. 降级到 BaoStock（最新收盘价）
        if self.baostock:
            try:
                price = self.baostock.fetch_latest_close(symbol)
                if price:
                    logger.info(f"[数据源管理器] BaoStock 成功: {price:.2f}")
                    return price
            except Exception as e:
                logger.warning(f"[数据源管理器] BaoStock 失败: {e}")
        
        # 3. 降级到 AkShare
        try:
            price = akshare_fetch_realtime_price(symbol)
            if price:
                logger.info(f"[数据源管理器] AkShare 成功: {price:.2f}")
                return price
        except Exception as e:
            logger.warning(f"[数据源管理器] AkShare 失败: {e}")
        
        logger.error(f"[数据源管理器] 所有数据源均失败")
        return None
    
    def fetch_hist_price(
        self,
        symbol: str,
        years: int = 3,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None
    ) -> Optional[pd.DataFrame]:
        """
        获取历史K线数据（带降级策略）
        
        数据源优先级：
          1. TickFlow（高质量）
          2. BaoStock（稳定）
          3. AkShare（备用）
        
        Args:
            symbol: 6 位股票代码
            years: 取多少年历史数据
            start_date: 开始日期（格式：YYYY-MM-DD）
            end_date: 结束日期（格式：YYYY-MM-DD）
        
        Returns:
            DataFrame，列：date, open, high, low, close, volume
        """
        logger.info(f"[数据源管理器] 获取 {symbol} 历史K线，{years} 年")
        
        # 1. 尝试 TickFlow
        if self.tickflow:
            try:
                df = self.tickflow.fetch_hist_klines(
                    symbol,
                    start_date=start_date,
                    end_date=end_date,
                    period="1d",
                    count=years * 365
                )
                if df is not None and not df.empty:
                    logger.info(f"[数据源管理器] TickFlow 成功: {len(df)} 条")
                    return df
            except Exception as e:
                logger.warning(f"[数据源管理器] TickFlow 失败: {e}")
        
        # 2. 降级到 BaoStock
        if self.baostock:
            try:
                df = self.baostock.fetch_hist_price(symbol, years=years)
                if df is not None and not df.empty:
                    logger.info(f"[数据源管理器] BaoStock 成功: {len(df)} 条")
                    return df
            except Exception as e:
                logger.warning(f"[数据源管理器] BaoStock 失败: {e}")
        
        # 3. 降级到 AkShare
        try:
            df = akshare_fetch_hist_price(symbol, years=years)
            if df is not None and not df.empty:
                logger.info(f"[数据源管理器] AkShare 成功: {len(df)} 条")
                return df
        except Exception as e:
            logger.warning(f"[数据源管理器] AkShare 失败: {e}")
        
        logger.error(f"[数据源管理器] 所有数据源均失败")
        return None
    
    def fetch_realtime_quotes(
        self,
        symbols: List[str]
    ) -> Optional[pd.DataFrame]:
        """
        批量获取实时行情
        
        Args:
            symbols: 股票代码列表（6 位）
        
        Returns:
            DataFrame，包含实时行情数据
        """
        logger.info(f"[数据源管理器] 批量获取 {len(symbols)} 只股票实时行情")
        
        # 优先使用 TickFlow（支持批量查询）
        if self.tickflow:
            try:
                df = self.tickflow.fetch_realtime_quotes(symbols)
                if df is not None and not df.empty:
                    logger.info(f"[数据源管理器] TickFlow 批量成功: {len(df)} 条")
                    return df
            except Exception as e:
                logger.warning(f"[数据源管理器] TickFlow 批量失败: {e}")
        
        # 降级：逐个获取
        logger.warning("[数据源管理器] 降级到逐个获取")
        results = []
        for symbol in symbols:
            price = self.fetch_realtime_price(symbol)
            if price:
                results.append({
                    'symbol': symbol,
                    'price': price
                })
        
        if results:
            return pd.DataFrame(results)
        
        return None
    
    def get_data_source_status(self) -> Dict[str, Any]:
        """获取数据源状态"""
        status = {
            'tickflow': {
                'available': self.tickflow is not None,
                'status': None
            },
            'baostock': {
                'available': self.baostock is not None,
                'status': None
            },
            'akshare': {
                'available': True,  # AkShare 总是可用
                'status': None
            }
        }
        
        # 获取 TickFlow 状态
        if self.tickflow:
            try:
                status['tickflow']['status'] = self.tickflow.get_api_status()
            except:
                pass
        
        return status


# 全局单例
_data_source_manager = None


def get_data_source_manager() -> DataSourceManager:
    """获取全局数据源管理器实例"""
    global _data_source_manager
    if _data_source_manager is None:
        _data_source_manager = DataSourceManager()
    return _data_source_manager


# 使用示例
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s - %(message)s'
    )
    
    manager = get_data_source_manager()
    
    # 获取实时价格
    price = manager.fetch_realtime_price("600519")
    print(f"实时价格: {price}")
    
    # 获取历史K线
    df = manager.fetch_hist_price("600519", years=1)
    if df is not None:
        print(df.head())
    
    # 批量获取实时行情
    quotes = manager.fetch_realtime_quotes(["600519", "000001"])
    if quotes is not None:
        print(quotes)
    
    # 查看数据源状态
    status = manager.get_data_source_status()
    print(f"数据源状态: {status}")