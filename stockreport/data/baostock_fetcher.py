"""
baostock_fetcher.py - BaoStock 数据获取模块

功能：
  1. 封装 BaoStock API 调用
  2. 集成 API 监控系统
  3. 提供历史K线、财务数据获取

优势：
  - 完全免费、无需注册、无需 token
  - 数据质量高、稳定性好
  - 提供标准复权
"""

import logging
import time
from datetime import datetime, timedelta
from typing import Optional

import pandas as pd

# 导入 API 监控模块
from .api_monitor import get_api_monitor, monitor_api_call

logger = logging.getLogger(__name__)


class BaoStockFetcher:
    """BaoStock 数据获取器（无需注册）"""
    
    def __init__(self):
        """初始化并登录"""
        self._bs = None
        self._login()
        self.monitor = get_api_monitor()
    
    def _login(self):
        """登录 BaoStock 系统"""
        try:
            import baostock as bs
            self._bs = bs
            
            lg = bs.login()
            if lg.error_code != '0':
                raise Exception(f'BaoStock 登录失败: {lg.error_msg}')
            logger.info("[BaoStock] 登录成功")
        except ImportError:
            logger.warning("[BaoStock] 未安装 baostock 库，请运行: pip install baostock")
            raise
        except Exception as e:
            logger.error(f"[BaoStock] 登录失败: {e}")
            raise
    
    def _logout(self):
        """退出登录"""
        if self._bs:
            try:
                self._bs.logout()
                logger.info("[BaoStock] 退出登录")
            except:
                pass
    
    def _convert_symbol(self, symbol: str) -> str:
        """
        将 6 位股票代码转换为 BaoStock 格式
        
        Args:
            symbol: 6 位股票代码（如 "600519"）
        
        Returns:
            BaoStock 格式代码（如 "sh.600519"）
        """
        s = symbol.strip().zfill(6)
        if s.startswith(("60", "68", "90")):
            return f"sh.{s}"
        elif s.startswith(("00", "30", "20")):
            return f"sz.{s}"
        elif s.startswith(("43", "83", "87", "88")):
            return f"bj.{s}"
        else:
            return f"sh.{s}"
    
    @monitor_api_call("baostock_klines")
    def fetch_hist_price(self, symbol: str, years: int = 3) -> Optional[pd.DataFrame]:
        """
        获取历史行情（日线）
        
        Args:
            symbol: 6 位股票代码
            years: 取多少年历史数据
        
        Returns:
            DataFrame，列：date, open, high, low, close, volume
        """
        if self._bs is None:
            logger.warning("[BaoStock] 未初始化，跳过")
            return None
        
        # 检查频率限制
        if not self.monitor.wait_for_rate_limit("baostock_klines"):
            logger.warning("[BaoStock] API 不健康或冷却中，跳过")
            return None
        
        bs_code = self._convert_symbol(symbol)
        start_date = (datetime.now() - timedelta(days=years * 365)).strftime('%Y-%m-%d')
        end_date = datetime.now().strftime('%Y-%m-%d')
        
        logger.info(f"[BaoStock] 获取 {symbol} 历史行情，{start_date} ~ {end_date}")
        
        try:
            rs = self._bs.query_history_k_data_plus(
                bs_code,
                "date,code,open,high,low,close,volume,amount",
                start_date=start_date,
                end_date=end_date,
                frequency="d",
                adjustflag="2"  # 前复权
            )
            
            if rs.error_code != '0':
                logger.error(f"[BaoStock] 查询失败: {rs.error_msg}")
                return None
            
            # 转换为 DataFrame
            data_list = []
            while (rs.error_code == '0') & rs.next():
                data_list.append(rs.get_row_data())
            
            if not data_list:
                logger.warning(f"[BaoStock] {symbol} 无数据")
                return None
            
            df = pd.DataFrame(data_list, columns=rs.fields)
            
            # 数据类型转换
            numeric_cols = ['open', 'high', 'low', 'close', 'volume', 'amount']
            for col in numeric_cols:
                if col in df.columns:
                    df[col] = pd.to_numeric(df[col], errors='coerce')
            
            # 过滤停牌数据
            df = df[df['volume'] > 0]
            
            logger.info(f"[BaoStock] 获取成功，共 {len(df)} 条记录")
            return df
        
        except Exception as e:
            logger.error(f"[BaoStock] 获取失败: {e}")
            return None
    
    def fetch_latest_close(self, symbol: str) -> Optional[float]:
        """
        获取最新收盘价
        
        Args:
            symbol: 6 位股票代码
        
        Returns:
            最新收盘价，失败返回 None
        """
        df = self.fetch_hist_price(symbol, years=1)
        if df is not None and not df.empty:
            return float(df.iloc[-1]['close'])
        return None
    
    def __del__(self):
        """析构时退出登录"""
        try:
            self._logout()
        except:
            pass


# 使用示例
if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    
    fetcher = BaoStockFetcher()
    
    # 获取历史行情
    df = fetcher.fetch_hist_price("600519", years=1)
    if df is not None:
        print(df.head())
    
    # 获取最新收盘价
    price = fetcher.fetch_latest_close("600519")
    print(f"最新收盘价: {price}")