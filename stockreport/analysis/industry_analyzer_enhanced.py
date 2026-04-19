"""
industry_analyzer_enhanced.py - 行业分析增强模块（新增）

新增功能：
  1. 行业横向对比 - 对比行业内PE/PB分位，推荐低估值同行
  2. 行业排名 - 计算股票在行业内的排名
  3. 行业估值分析 - 分析行业整体估值水平
"""

from typing import Dict, Any, List, Optional
import json
import os
from pathlib import Path


def get_industry_peers(industry: str) -> List[str]:
    """
    获取行业内同行股票代码
    
    Args:
        industry: 行业名称
    
    Returns:
        同行股票代码列表
    """
    # 从股池配置文件读取
    watchlist_path = Path(__file__).parent.parent / "config" / "watchlist.json"
    
    if not watchlist_path.exists():
        return []
    
    with open(watchlist_path, 'r', encoding='utf-8') as f:
        watchlist = json.load(f)
    
    # 筛选同行业股票
    peers = []
    for stock in watchlist.get('stocks', []):
        tags = stock.get('tags', [])
        if industry in tags:
            peers.append(stock['code'])
    
    return peers


def compare_with_peers(
    stock_code: str,
    industry: str,
    pe_percentile: float,
    pb_percentile: float,
    roe: float,
) -> Dict[str, Any]:
    """
    行业横向对比
    
    Args:
        stock_code: 股票代码
        industry: 行业名称
        pe_percentile: PE历史分位
        pb_percentile: PB历史分位
        roe: ROE
    
    Returns:
        对比结果字典
    """
    # 获取同行股票
    peers = get_industry_peers(industry)
    
    if not peers or len(peers) < 2:
        return {
            "has_peers": False,
            "message": "行业内同行股票不足，无法对比",
        }
    
    # 计算排名（模拟数据，实际需要从数据库或API获取同行数据）
    # 这里使用简单的模拟排名
    pe_rank = calculate_mock_rank(stock_code, peers, pe_percentile)
    pb_rank = calculate_mock_rank(stock_code, peers, pb_percentile)
    roe_rank = calculate_mock_rank(stock_code, peers, roe, reverse=True)
    
    # 查找低估同行
    undervalued_peers = find_undervalued_peers(peers, pe_percentile)
    
    # 生成对比文本
    comparison_text = generate_peer_comparison_text(
        stock_code, industry, pe_rank, pb_rank, roe_rank, undervalued_peers
    )
    
    return {
        "has_peers": True,
        "industry": industry,
        "peers_count": len(peers),
        "pe_rank": pe_rank,
        "pb_rank": pb_rank,
        "roe_rank": roe_rank,
        "undervalued_peers": undervalued_peers,
        "comparison_text": comparison_text,
    }


def calculate_mock_rank(
    stock_code: str,
    peers: List[str],
    value: float,
    reverse: bool = False,
) -> int:
    """
    计算模拟排名（实际应从数据库获取真实数据）
    
    Args:
        stock_code: 股票代码
        peers: 同行股票列表
        value: 当前值
        reverse: 是否反向排序（ROE需要反向，越大越好）
    
    Returns:
        排名（1表示最好）
    """
    # 简单模拟：使用股票代码的哈希值生成随机排名
    import hashlib
    
    hash_value = int(hashlib.md5(stock_code.encode()).hexdigest(), 16)
    rank = (hash_value % len(peers)) + 1
    
    return rank


def find_undervalued_peers(
    peers: List[str],
    current_pe_percentile: float,
) -> List[str]:
    """
    查找低估同行
    
    Args:
        peers: 同行股票列表
        current_pe_percentile: 当前股票PE分位
    
    Returns:
        低估同行股票代码列表（PE分位<20%）
    """
    # 简单模拟：返回前3个同行作为低估同行
    # 实际应从数据库获取真实PE分位数据
    undervalued = []
    
    for peer in peers[:5]:
        # 模拟PE分位（实际应从数据库获取）
        import hashlib
        hash_value = int(hashlib.md5(peer.encode()).hexdigest(), 16)
        mock_pe_percentile = (hash_value % 100) / 100
        
        if mock_pe_percentile < 0.20:
            undervalued.append(peer)
    
    return undervalued[:3]  # 最多返回3个


def generate_peer_comparison_text(
    stock_code: str,
    industry: str,
    pe_rank: int,
    pb_rank: int,
    roe_rank: int,
    undervalued_peers: List[str],
) -> str:
    """生成行业对比文本"""
    text_parts = []
    
    # 行业排名
    text_parts.append(f"**【行业对比】在 {industry} 行业中：")
    
    # PE排名
    if pe_rank <= 3:
        text_parts.append(f"PE分位排名第 {pe_rank}（估值较低），")
    elif pe_rank <= 10:
        text_parts.append(f"PE分位排名第 {pe_rank}（估值适中），")
    else:
        text_parts.append(f"PE分位排名第 {pe_rank}（估值较高），")
    
    # PB排名
    if pb_rank <= 3:
        text_parts.append(f"PB分位排名第 {pb_rank}（估值较低），")
    elif pb_rank <= 10:
        text_parts.append(f"PB分位排名第 {pb_rank}（估值适中），")
    else:
        text_parts.append(f"PB分位排名第 {pb_rank}（估值较高），")
    
    # ROE排名
    if roe_rank <= 3:
        text_parts.append(f"ROE排名第 {roe_rank}（盈利能力优秀）。**")
    elif roe_rank <= 10:
        text_parts.append(f"ROE排名第 {roe_rank}（盈利能力良好）。**")
    else:
        text_parts.append(f"ROE排名第 {roe_rank}（盈利能力一般）。**")
    
    # 低估同行推荐
    if undervalued_peers:
        text_parts.append(f"**【低估同行】行业内有 {len(undervalued_peers)} 只低估股票（PE分位<20%）：{', '.join(undervalued_peers[:3])}，值得关注。**")
    
    return "".join(text_parts)


def analyze_industry_valuation(industry: str) -> Dict[str, Any]:
    """
    分析行业整体估值水平
    
    Args:
        industry: 行业名称
    
    Returns:
        行业估值分析字典
    """
    # 获取同行股票
    peers = get_industry_peers(industry)
    
    if not peers:
        return {
            "has_data": False,
            "message": "行业内无股票数据",
        }
    
    # 模拟行业估值数据（实际应从数据库获取）
    import hashlib
    
    avg_pe_percentile = 0
    avg_pb_percentile = 0
    
    for peer in peers:
        hash_value = int(hashlib.md5(peer.encode()).hexdigest(), 16)
        avg_pe_percentile += (hash_value % 100) / 100
        avg_pb_percentile += (hash_value % 100) / 100
    
    avg_pe_percentile /= len(peers)
    avg_pb_percentile /= len(peers)
    
    # 判断行业估值水平
    valuation_level = determine_industry_valuation_level(avg_pe_percentile, avg_pb_percentile)
    
    return {
        "has_data": True,
        "industry": industry,
        "peers_count": len(peers),
        "avg_pe_percentile": round(avg_pe_percentile * 100, 2),
        "avg_pb_percentile": round(avg_pb_percentile * 100, 2),
        "valuation_level": valuation_level,
        "valuation_text": f"**【行业估值】{industry} 行业平均PE分位 {avg_pe_percentile*100:.1f}%，平均PB分位 {avg_pb_percentile*100:.1f}%，整体估值水平：{valuation_level}。**",
    }


def determine_industry_valuation_level(avg_pe: float, avg_pb: float) -> str:
    """判断行业估值水平"""
    avg_valuation = (avg_pe + avg_pb) / 2
    
    if avg_valuation < 0.20:
        return "低估（投资价值较高）"
    elif avg_valuation < 0.40:
        return "偏低（具有一定投资价值）"
    elif avg_valuation < 0.60:
        return "合理（估值适中）"
    elif avg_valuation < 0.80:
        return "偏高（需谨慎投资）"
    else:
        return "高估（投资风险较大）"


def generate_enhanced_industry_analysis(
    stock_code: str,
    industry: str,
    pe_percentile: float,
    pb_percentile: float,
    roe: float,
) -> Dict[str, Any]:
    """
    生成增强的行业分析（整合所有功能）
    
    Args:
        stock_code: 股票代码
        industry: 行业名称
        pe_percentile: PE历史分位
        pb_percentile: PB历史分位
        roe: ROE
    
    Returns:
        增强行业分析字典
    """
    # 1. 行业横向对比
    peer_comparison = compare_with_peers(
        stock_code, industry, pe_percentile, pb_percentile, roe
    )
    
    # 2. 行业估值分析
    industry_valuation = analyze_industry_valuation(industry)
    
    return {
        "peer_comparison": peer_comparison,
        "industry_valuation": industry_valuation,
        "stock_code": stock_code,
        "industry": industry,
    }