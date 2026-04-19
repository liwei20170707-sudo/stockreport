"""
industry_mapper.py - 行业映射工具
解决 ak.stock_individual_info_em 行业字段缺失问题
数据源：
  1. 手动维护的核心股票行业映射表（降级方案）
  2. 东方财富行业板块接口（主方案，网络恢复后启用）
"""

import os
import json
import time
import logging
from pathlib import Path
from typing import Dict, Optional

import akshare as ak
import pandas as pd

logger = logging.getLogger(__name__)

# 行业数据缓存路径
INDUSTRY_CACHE_FILE = Path(__file__).parent / "industry_mapping.json"
MANUAL_MAPPING_FILE = Path(__file__).parent.parent / "config" / "industry_manual_mapping.json"
CACHE_EXPIRE_SECONDS = 7 * 24 * 3600  # 7 天有效期


def _retry_request(func, *args, retries=3, delay=2, **kwargs):
    """带重试机制的请求（指数退避）"""
    last_err = None
    for attempt in range(1, retries + 1):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            last_err = e
            logger.warning(f"第 {attempt}/{retries} 次请求失败：{e}")
            if attempt < retries:
                wait_time = delay * (2 ** (attempt - 1))  # 指数退避：2s, 4s, 8s
                logger.info(f"等待 {wait_time}秒后重试...")
                time.sleep(wait_time)
    raise RuntimeError(f"重试{retries}次后仍失败：{last_err}") from last_err


def load_manual_mapping() -> Dict[str, str]:
    """
    加载手动维护的行业映射表（降级方案）
    
    Returns:
        Dict[code -> industry]
    """
    if not MANUAL_MAPPING_FILE.exists():
        logger.debug("手动行业映射表不存在")
        return {}
    
    try:
        with open(MANUAL_MAPPING_FILE, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        mapping = data.get('mapping', {})
        logger.info(f"加载手动行业映射表成功，共{len(mapping)}只股票")
        return mapping
    
    except Exception as e:
        logger.warning(f"加载手动行业映射表失败：{e}")
        return {}


def load_industry_mapping() -> Dict[str, str]:
    """
    加载行业映射缓存（股票代码 -> 行业名称）
    优先级：动态缓存 > 手动映射表
    
    Returns:
        Dict[code -> industry]
    """
    # 1. 尝试加载动态缓存
    if INDUSTRY_CACHE_FILE.exists():
        try:
            with open(INDUSTRY_CACHE_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
            
            # 检查缓存是否过期
            cache_time = data.get('cache_time', 0)
            if time.time() - cache_time <= CACHE_EXPIRE_SECONDS:
                logger.info(f"加载行业映射缓存成功，共{len(data.get('mapping', {}))}只股票")
                return data.get('mapping', {})
            else:
                logger.info("行业映射缓存已过期")
        except Exception as e:
            logger.warning(f"加载行业映射缓存失败：{e}")
    
    # 2. 降级：使用手动映射表
    logger.info("使用手动维护的行业映射表（降级方案）")
    return load_manual_mapping()


def save_industry_mapping(mapping: Dict[str, str]):
    """保存行业映射到缓存"""
    try:
        data = {
            'cache_time': time.time(),
            'mapping': mapping
        }
        with open(INDUSTRY_CACHE_FILE, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        logger.info(f"行业映射缓存已保存，共{len(mapping)}只股票")
    except Exception as e:
        logger.error(f"保存行业映射缓存失败：{e}")


def fetch_industry_components(industry_name: str) -> pd.DataFrame:
    """
    获取某行业的成分股列表
    
    Args:
        industry_name: 行业名称（如"白酒Ⅱ"、"煤炭开采"）
    
    Returns:
        DataFrame with columns: code, name
    """
    try:
        df = _retry_request(
            ak.stock_board_industry_cons_em,
            symbol=industry_name
        )
        
        if df is None or df.empty:
            logger.warning(f"行业 {industry_name} 无成分股数据")
            return pd.DataFrame()
        
        # 标准化列名
        if '代码' in df.columns:
            df = df.rename(columns={'代码': 'code', '名称': 'name'})
        
        return df[['code', 'name']] if 'code' in df.columns else df
    
    except Exception as e:
        logger.error(f"获取行业 {industry_name} 成分股失败：{e}")
        return pd.DataFrame()


def build_industry_mapping(force_refresh: bool = False) -> Dict[str, str]:
    """
    构建完整的行业映射表（股票代码 -> 行业名称）
    
    Args:
        force_refresh: 是否强制刷新（忽略缓存）
    
    Returns:
        Dict[code -> industry]
    """
    # 尝试加载缓存
    if not force_refresh:
        cached = load_industry_mapping()
        if cached:
            return cached
    
    # 获取所有行业板块
    logger.info("正在获取东方财富行业板块列表...")
    try:
        industry_list_df = _retry_request(ak.stock_board_industry_name_em)
        
        if industry_list_df is None or industry_list_df.empty:
            logger.error("无法获取行业板块列表")
            return {}
        
        # 标准化列名
        if '板块名称' in industry_list_df.columns:
            industry_list_df = industry_list_df.rename(columns={'板块名称': 'industry'})
        
        industry_names = industry_list_df['industry'].tolist() if 'industry' in industry_list_df.columns else []
        logger.info(f"共获取到 {len(industry_names)} 个行业板块")
        
    except Exception as e:
        logger.error(f"获取行业板块列表失败：{e}")
        return {}
    
    # 遍历所有行业，获取成分股
    industry_mapping = {}
    total_components = 0
    
    for idx, industry_name in enumerate(industry_names, 1):
        logger.info(f"[{idx}/{len(industry_names)}] 获取行业 {industry_name} 的成分股...")
        
        components_df = fetch_industry_components(industry_name)
        
        if components_df.empty:
            continue
        
        # 建立映射关系
        for _, row in components_df.iterrows():
            code = str(row['code']).zfill(6)
            if code and code.isdigit():  # 只处理有效的 6 位代码
                industry_mapping[code] = industry_name
                total_components += 1
        
        # 避免请求过快
        if idx % 10 == 0:
            logger.info(f"已处理{idx}个行业，{total_components}只股票，休息 3 秒...")
            time.sleep(3)
    
    logger.info(f"行业映射构建完成：{len(industry_mapping)}只股票，{total_components}条记录")
    
    # 保存到缓存
    save_industry_mapping(industry_mapping)
    
    return industry_mapping


def get_stock_industry(symbol: str, use_cache: bool = True) -> Optional[str]:
    """
    获取单只股票的行业信息
    
    Args:
        symbol: 股票代码（6 位数字）
        use_cache: 是否使用缓存（False 则强制刷新）
    
    Returns:
        行业名称，失败返回 None
    """
    code = str(symbol).strip().zfill(6)
    
    # 1. 优先从手动映射表获取（降级方案，100% 可靠）
    manual_mapping = load_manual_mapping()
    if code in manual_mapping:
        logger.debug(f"从手动映射表获取 {code} 行业：{manual_mapping[code]}")
        return manual_mapping[code]
    
    # 2. 尝试从动态缓存获取
    if use_cache:
        dynamic_mapping = load_industry_mapping()
        if code in dynamic_mapping:
            logger.debug(f"从动态缓存获取 {code} 行业：{dynamic_mapping[code]}")
            return dynamic_mapping[code]
    
    # 3. 实时获取（通过个股资料，网络恢复后启用）
    try:
        logger.info(f"缓存未命中，实时获取 {code} 行业信息...")
        df_info = _retry_request(ak.stock_individual_info_em, symbol=code)
        
        if df_info is not None and not df_info.empty:
            item_col = df_info.columns[0]
            val_col = df_info.columns[1] if len(df_info.columns) > 1 else df_info.columns[0]
            
            for _, row in df_info.iterrows():
                item_val = str(row.get(item_col, ""))
                if "行业" in item_val:
                    industry = str(row.get(val_col, "")).strip()
                    if industry and industry not in ["", "nan", "None"]:
                        logger.info(f"实时获取 {code} 行业成功：{industry}")
                        # 更新手动映射表
                        _append_manual_mapping(code, industry)
                        return industry
    except Exception as e:
        logger.debug(f"实时获取行业失败：{e}")
    
    logger.warning(f"无法获取 {code} 行业信息")
    return None


def _append_manual_mapping(code: str, industry: str):
    """将新获取的行业信息追加到手动映射表"""
    try:
        if MANUAL_MAPPING_FILE.exists():
            with open(MANUAL_MAPPING_FILE, 'r', encoding='utf-8') as f:
                data = json.load(f)
        else:
            data = {'mapping': {}}
        
        if code not in data.get('mapping', {}):
            data['mapping'][code] = industry
            data['updated_at'] = time.strftime('%Y-%m-%d')
            with open(MANUAL_MAPPING_FILE, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            logger.info(f"已将 {code} 行业信息追加到手动映射表：{industry}")
    except Exception as e:
        logger.debug(f"更新手动映射表失败：{e}")


def refresh_industry_cache():
    """强制刷新行业映射缓存"""
    logger.info("开始强制刷新行业映射缓存...")
    mapping = build_industry_mapping(force_refresh=True)
    logger.info(f"刷新完成，共{len(mapping)}只股票")
    return mapping


# ─────────────────────────────────────────
#  CLI 入口
# ─────────────────────────────────────────

if __name__ == "__main__":
    import sys
    
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s %(levelname)s: %(message)s'
    )
    
    if len(sys.argv) > 1 and sys.argv[1] == '--refresh':
        # 强制刷新缓存
        refresh_industry_cache()
    else:
        # 测试模式
        test_codes = ['600519', '002594', '601088', '000001']
        for code in test_codes:
            industry = get_stock_industry(code)
            print(f"{code}: {industry or 'N/A'}")
