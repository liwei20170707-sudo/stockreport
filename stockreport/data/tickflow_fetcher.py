"""
tickflow_fetcher.py - TickFlow 数据获取模块

功能：
  1. 封装 TickFlow API 调用
  2. 集成 API 监控系统（避免频繁调用）
  3. 提供降级策略（失败时使用备用数据源）
  4. 支持批量查询（提高效率）

数据源优先级：
  TickFlow（完整服务）→ BaoStock（免费）→ AkShare（备用）
"""

import json
import logging
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Optional, List, Dict, Any

import pandas as pd

# 导入 API 监控模块
from .api_monitor import get_api_monitor, monitor_api_call

logger = logging.getLogger(__name__)

# 配置文件路径
CONFIG_FILE = Path(__file__).parent.parent / "config" / "tickflow_config.json"


class TickFlowConfig:
    """TickFlow 配置管理"""
    
    def __init__(self):
        self.config = self._load_config()
        self.api_key = self.config.get('api_key', '')
        self.base_url = self.config.get('base_url', 'https://api.tickflow.org/v1')
        self.rate_limit = self.config.get('rate_limit', {})
        
        # 推荐的请求间隔
        self.recommended_interval = self.rate_limit.get('recommended_interval_seconds', 0.5)
        self.max_requests_per_minute = self.rate_limit.get('max_requests_per_minute', 60)
    
    def _load_config(self) -> dict:
        """加载配置文件"""
        if not CONFIG_FILE.exists():
            logger.warning(f"TickFlow 配置文件不存在: {CONFIG_FILE}")
            return {}
        
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"加载 TickFlow 配置失败: {e}")
            return {}


class TickFlowFetcher:
    """TickFlow 数据获取器（带监控和降级策略）"""
    
    def __init__(self):
        """初始化"""
        self.config = TickFlowConfig()
        self.monitor = get_api_monitor()
        self._client = None
        
        # 检查是否安装了 tickflow
        try:
            from tickflow import TickFlow
            self._client = TickFlow(api_key=self.config.api_key)
            logger.info("[TickFlow] 客户端初始化成功")
        except ImportError:
            logger.warning("[TickFlow] 未安装 tickflow 库，请运行: pip install tickflow[all]")
        except Exception as e:
            logger.error(f"[TickFlow] 客户端初始化失败: {e}")
    
    def _convert_symbol(self, symbol: str) -> str:
        """
        将 6 位股票代码转换为 TickFlow 格式
        
        Args:
            symbol: 6 位股票代码（如 "600519"）
        
        Returns:
            TickFlow 格式代码（如 "600519.SH"）
        """
        s = symbol.strip().zfill(6)
        if s.startswith(("60", "68", "90")):
            return f"{s}.SH"
        elif s.startswith(("00", "30", "20")):
            return f"{s}.SZ"
        elif s.startswith(("43", "83", "87", "88")):
            return f"{s}.BJ"
        else:
            return f"{s}.SH"  # 默认上交所
    
    @monitor_api_call("tickflow_klines")
    def fetch_hist_klines(
        self,
        symbol: str,
        start_date: Optional[str] = None,
        end_date: Optional[str] = None,
        period: str = "1d",
        count: Optional[int] = None
    ) -> Optional[pd.DataFrame]:
        """
        获取历史 K 线数据
        
        Args:
            symbol: 6 位股票代码
            start_date: 开始日期（格式：YYYY-MM-DD）
            end_date: 结束日期（格式：YYYY-MM-DD）
            period: K 线周期（1d=日线，1w=周线，1M=月线）
            count: 获取数量（与 start_date/end_date 二选一）
        
        Returns:
            DataFrame，列：date, open, high, low, close, volume 等
        """
        if self._client is None:
            logger.warning("[TickFlow] 客户端未初始化，跳过")
            return None
        
        # 检查频率限制
        if not self.monitor.wait_for_rate_limit("tickflow_klines"):
            logger.warning("[TickFlow] API 不健康或冷却中，跳过")
            return None
        
        tf_symbol = self._convert_symbol(symbol)
        
        logger.info(f"[TickFlow] 获取 {symbol} 历史K线，周期={period}")
        
        try:
            # 调用 TickFlow API
            if count:
                df = self._client.klines.get(
                    tf_symbol,
                    period=period,
                    count=count,
                    as_dataframe=True
                )
            else:
                # 如果没有指定 count，使用日期范围
                if not end_date:
                    end_date = datetime.now().strftime('%Y-%m-%d')
                if not start_date:
                    start_date = (datetime.now() - timedelta(days=365)).strftime('%Y-%m-%d')
                
                # TickFlow SDK 可能不支持日期范围，使用 count 替代
                df = self._client.klines.get(
                    tf_symbol,
                    period=period,
                    count=10000,  # 获取足够多的数据
                    as_dataframe=True
                )
                
                # 过滤日期范围
                if df is not None and not df.empty:
                    df['date'] = pd.to_datetime(df['date'])
                    df = df[(df['date'] >= start_date) & (df['date'] <= end_date)]
            
            if df is not None and not df.empty:
                logger.info(f"[TickFlow] 获取成功，共 {len(df)} 条记录")
                return df
            else:
                logger.warning(f"[TickFlow] {symbol} 无数据")
                return None
        
        except Exception as e:
            logger.error(f"[TickFlow] 获取失败: {e}")
            return None
    
    @monitor_api_call("tickflow_quotes")
    def fetch_realtime_quotes(
        self,
        symbols: List[str]
    ) -> Optional[pd.DataFrame]:
        """
        获取实时行情
        
        Args:
            symbols: 股票代码列表（6 位）
        
        Returns:
            DataFrame，包含实时行情数据
        """
        if self._client is None:
            logger.warning("[TickFlow] 客户端未初始化，跳过")
            return None
        
        # 检查频率限制
        if not self.monitor.wait_for_rate_limit("tickflow_quotes"):
            logger.warning("[TickFlow] API 不健康或冷却中，跳过")
            return None
        
        # 转换股票代码格式
        tf_symbols = [self._convert_symbol(s) for s in symbols]
        
        logger.info(f"[TickFlow] 获取 {len(symbols)} 只股票实时行情")
        
        try:
            df = self._client.quotes.get(
                symbols=tf_symbols,
                as_dataframe=True
            )
            
            if df is not None and not df.empty:
                logger.info(f"[TickFlow] 获取成功，共 {len(df)} 条记录")
                return df
            else:
                logger.warning("[TickFlow] 无实时行情数据")
                return None
        
        except Exception as e:
            logger.error(f"[TickFlow] 获取实时行情失败: {e}")
            return None
    
    @monitor_api_call("tickflow_intraday")
    def fetch_intraday_klines(
        self,
        symbol: str
    ) -> Optional[pd.DataFrame]:
        """
        获取当日分钟 K 线数据
        
        Args:
            symbol: 6 位股票代码
        
        Returns:
            DataFrame，包含当日分钟级数据
        """
        if self._client is None:
            logger.warning("[TickFlow] 客户端未初始化，跳过")
            return None
        
        # 检查频率限制
        if not self.monitor.wait_for_rate_limit("tickflow_intraday"):
            logger.warning("[TickFlow] API 不健康或冷却中，跳过")
            return None
        
        tf_symbol = self._convert_symbol(symbol)
        
        logger.info(f"[TickFlow] 获取 {symbol} 当日分钟K线")
        
        try:
            df = self._client.klines.intraday(
                tf_symbol,
                as_dataframe=True
            )
            
            if df is not None and not df.empty:
                logger.info(f"[TickFlow] 获取成功，共 {len(df)} 条记录")
                return df
            else:
                logger.warning(f"[TickFlow] {symbol} 无当日分钟数据")
                return None
        
        except Exception as e:
            logger.error(f"[TickFlow] 获取分钟K线失败: {e}")
            return None
    
    def fetch_latest_close(self, symbol: str) -> Optional[float]:
        """
        获取最新收盘价（优先实时行情，降级到历史K线）
        
        Args:
            symbol: 6 位股票代码
        
        Returns:
            最新收盘价，失败返回 None
        """
        # 方式 1：尝试获取实时行情
        df_quotes = self.fetch_realtime_quotes([symbol])
        if df_quotes is not None and not df_quotes.empty:
            # 从实时行情中提取最新价
            if 'close' in df_quotes.columns:
                return float(df_quotes.iloc[0]['close'])
        
        # 方式 2：降级到历史K线
        df_klines = self.fetch_hist_klines(symbol, count=1)
        if df_klines is not None and not df_klines.empty:
            return float(df_klines.iloc[-1]['close'])
        
        return None
    
    def get_api_status(self) -> Dict[str, Any]:
        """获取 API 状态"""
        status = {
            'client_initialized': self._client is not None,
            'api_key_configured': bool(self.config.api_key),
            'apis': {}
        }
        
        for api_name in ['tickflow_klines', 'tickflow_quotes', 'tickflow_intraday']:
            api_status = self.monitor.get_api_status(api_name)
            if api_status:
                status['apis'][api_name] = {
                    'success_rate': api_status.success_rate(),
                    'avg_duration': api_status.avg_duration,
                    'is_healthy': api_status.is_healthy,
                    'consecutive_failures': api_status.consecutive_failures
                }
        
        return status


# 使用示例
if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s [%(levelname)s] %(name)s - %(message)s'
    )
    
    fetcher = TickFlowFetcher()
    
    # 获取历史K线
    df = fetcher.fetch_hist_klines("600519", count=100)
    if df is not None:
        print(df.head())
    
    # 获取实时行情
    df_quotes = fetcher.fetch_realtime_quotes(["600519", "000001"])
    if df_quotes is not None:
        print(df_quotes.head())
    
    # 获取最新收盘价
    price = fetcher.fetch_latest_close("600519")
    print(f"最新收盘价: {price}")
    
    # 查看 API 状态
    status = fetcher.get_api_status()
    print(f"API 状态: {status}")