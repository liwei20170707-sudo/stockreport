"""
advisor_enhanced.py - 投资建议增强模块（新增）

新增功能：
  1. 持仓建议 - 根据用户持仓情况，给出个性化建议
  2. 历史对比 - 对比历史分析报告，发现趋势变化
  3. 评分变化追踪 - 追踪评分变化趋势
"""

from typing import Dict, Any, Optional, List
import os
import json
from datetime import datetime

# 导入分析历史记录模块
from data.analysis_history import get_last_analysis, get_analysis_history


def generate_position_advice(
    stock_code: str,
    stock_name: str,
    score: int,
    conclusion: str,
    user_portfolio: Optional[List[str]] = None,
) -> str:
    """
    生成持仓建议
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        score: 综合评分
        conclusion: 投资建议
        user_portfolio: 用户持仓列表（可选）
    
    Returns:
        持仓建议文本
    """
    # 如果没有提供用户持仓，返回通用建议
    if not user_portfolio:
        return generate_generic_advice(score, conclusion)
    
    # 检查是否在持仓中
    if stock_code in user_portfolio:
        return generate_holding_advice(score, conclusion)
    else:
        return generate_new_position_advice(score, conclusion)


def generate_generic_advice(score: int, conclusion: str) -> str:
    """生成通用建议"""
    if score >= 85:
        return f"**综合评分 {score} 分，建议积极关注。{conclusion}。该股票财务表现优秀，可作为重点研究对象。**"
    elif score >= 70:
        return f"**综合评分 {score} 分，建议适度关注。{conclusion}。该股票财务表现良好，值得持续跟踪。**"
    elif score >= 55:
        return f"**综合评分 {score} 分，建议谨慎观察。{conclusion}。该股票财务表现一般，需关注风险因素。**"
    else:
        return f"**综合评分 {score} 分，建议暂时回避。{conclusion}。该股票财务表现不佳，存在较大风险。**"


def generate_holding_advice(score: int, conclusion: str) -> str:
    """生成持仓建议（已持有）"""
    if score >= 85:
        return f"**【持仓建议】综合评分 {score} 分，建议继续持有或适度加仓。{conclusion}。当前持仓财务表现优秀，可考虑增加配置。**"
    elif score >= 70:
        return f"**【持仓建议】综合评分 {score} 分，建议继续持有。{conclusion}。当前持仓财务表现良好，维持现有仓位即可。**"
    elif score >= 55:
        return f"**【持仓建议】综合评分 {score} 分，建议观察或适度减仓。{conclusion}。当前持仓财务表现一般，需关注后续变化。**"
    else:
        return f"**【持仓建议】综合评分 {score} 分，建议考虑减仓或退出。{conclusion}。当前持仓财务表现不佳，需谨慎应对。**"


def generate_new_position_advice(score: int, conclusion: str) -> str:
    """生成新仓位建议（未持有）"""
    if score >= 85:
        return f"**【新建仓位建议】综合评分 {score} 分，建议考虑新建仓位。{conclusion}。该股票财务表现优秀，可作为新建仓位的候选标的。**"
    elif score >= 70:
        return f"**【新建仓位建议】综合评分 {score} 分，建议适度关注。{conclusion}。该股票财务表现良好，可列入观察名单，等待合适时机。**"
    elif score >= 55:
        return f"**【新建仓位建议】综合评分 {score} 分，建议暂缓决策。{conclusion}。该股票财务表现一般，需进一步研究后再做决定。**"
    else:
        return f"**【新建仓位建议】综合评分 {score} 分，建议暂不考虑。{conclusion}。该股票财务表现不佳，不建议新建仓位。**"


def compare_with_previous_reports(stock_code: str) -> Dict[str, Any]:
    """
    对比历史分析报告
    
    Args:
        stock_code: 股票代码
    
    Returns:
        对比结果字典
    """
    # 获取历史分析记录
    history = get_analysis_history(stock_code, limit=5)
    
    if not history or len(history) < 2:
        return {
            "has_history": False,
            "message": "暂无历史分析记录，无法对比",
        }
    
    # 当前报告
    current = history[0]
    
    # 上一次报告
    previous = history[1]
    
    # 计算变化
    score_change = current.get("score", 0) - previous.get("score", 0)
    conclusion_change = current.get("conclusion") != previous.get("conclusion")
    
    # 生成对比文本
    comparison_text = generate_comparison_text(current, previous, score_change)
    
    return {
        "has_history": True,
        "current_score": current.get("score", 0),
        "previous_score": previous.get("score", 0),
        "score_change": score_change,
        "current_conclusion": current.get("conclusion"),
        "previous_conclusion": previous.get("conclusion"),
        "conclusion_change": conclusion_change,
        "current_time": current.get("analysis_time"),
        "previous_time": previous.get("analysis_time"),
        "comparison_text": comparison_text,
    }


def generate_comparison_text(
    current: Dict[str, Any],
    previous: Dict[str, Any],
    score_change: int,
) -> str:
    """生成对比文本"""
    if score_change > 10:
        return f"**【历史对比】评分显著上升 {score_change} 分（{previous.get('score', 0)} → {current.get('score', 0)}），财务表现明显改善，建议关注改善原因。**"
    elif score_change > 5:
        return f"**【历史对比】评分上升 {score_change} 分（{previous.get('score', 0)} → {current.get('score', 0)}），财务表现有所改善，可继续跟踪。**"
    elif score_change > -5:
        return f"**【历史对比】评分基本持平（{previous.get('score', 0)} → {current.get('score', 0)}），财务表现稳定。**"
    elif score_change > -10:
        return f"**【历史对比】评分下降 {abs(score_change)} 分（{previous.get('score', 0)} → {current.get('score', 0)}），财务表现有所恶化，需关注风险因素。**"
    else:
        return f"**【历史对比】评分显著下降 {abs(score_change)} 分（{previous.get('score', 0)} → {current.get('score', 0)}），财务表现明显恶化，建议谨慎应对。**"


def track_score_trend(stock_code: str) -> Dict[str, Any]:
    """
    追踪评分变化趋势
    
    Args:
        stock_code: 股票代码
    
    Returns:
        评分趋势字典
    """
    # 获取历史分析记录（最近5次）
    history = get_analysis_history(stock_code, limit=5)
    
    if not history or len(history) < 3:
        return {
            "has_trend": False,
            "message": "历史记录不足，无法分析趋势",
        }
    
    # 提取评分序列
    scores = [h.get("score", 0) for h in history if h.get("score")]
    
    if len(scores) < 3:
        return {
            "has_trend": False,
            "message": "评分数据不足，无法分析趋势",
        }
    
    # 计算趋势
    trend = calculate_trend(scores)
    
    # 生成趋势文本
    trend_text = generate_trend_text(trend, scores)
    
    return {
        "has_trend": True,
        "scores": scores,
        "trend": trend,
        "trend_text": trend_text,
        "latest_score": scores[0],
        "avg_score": sum(scores) / len(scores),
    }


def calculate_trend(scores: List[int]) -> str:
    """计算评分趋势"""
    if len(scores) < 3:
        return "unknown"
    
    # 计算最近3次的变化
    recent_changes = [
        scores[0] - scores[1],
        scores[1] - scores[2],
    ]
    
    # 判断趋势
    if all(change > 0 for change in recent_changes):
        return "rising"  # 上升趋势
    elif all(change < 0 for change in recent_changes):
        return "falling"  # 下降趋势
    else:
        return "stable"  # 稳定趋势


def generate_trend_text(trend: str, scores: List[int]) -> str:
    """生成趋势文本"""
    if trend == "rising":
        return f"**【评分趋势】上升趋势（最近3次评分：{scores[2]} → {scores[1]} → {scores[0]}），财务表现持续改善，值得关注。**"
    elif trend == "falling":
        return f"**【评分趋势】下降趋势（最近3次评分：{scores[2]} → {scores[1]} → {scores[0]}），财务表现持续恶化，需警惕风险。**"
    else:
        return f"**【评分趋势】稳定趋势（最近3次评分：{scores[2]} → {scores[1]} → {scores[0]}），财务表现波动较小。**"


def generate_enhanced_advice(
    stock_code: str,
    stock_name: str,
    score: int,
    conclusion: str,
    user_portfolio: Optional[List[str]] = None,
) -> Dict[str, Any]:
    """
    生成增强的投资建议（整合所有功能）
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        score: 综合评分
        conclusion: 投资建议
        user_portfolio: 用户持仓列表（可选）
    
    Returns:
        增强建议字典
    """
    # 1. 持仓建议
    position_advice = generate_position_advice(
        stock_code, stock_name, score, conclusion, user_portfolio
    )
    
    # 2. 历史对比
    comparison = compare_with_previous_reports(stock_code)
    
    # 3. 评分趋势
    trend = track_score_trend(stock_code)
    
    return {
        "position_advice": position_advice,
        "comparison": comparison,
        "trend": trend,
        "stock_code": stock_code,
        "stock_name": stock_name,
        "score": score,
        "conclusion": conclusion,
    }