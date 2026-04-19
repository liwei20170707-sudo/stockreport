# processors/summary_generator.py
"""
摘要生成器（混合方案）

优先级：
1. RSS 提供的摘要
2. 正文提取前 200 字
3. AI API 生成（可选）
"""

import logging
import os
from config.settings import AI_API_KEY, AI_API_URL

logger = logging.getLogger(__name__)


class SummaryGenerator:
    """摘要生成器"""
    
    def __init__(self, api_key=None, api_url=None):
        """
        初始化摘要生成器
        
        Args:
            api_key: AI API Key（可选）
            api_url: AI API URL（可选）
        """
        self.api_key = api_key or AI_API_KEY
        self.api_url = api_url or AI_API_URL
    
    def generate(self, news):
        """
        生成摘要
        
        Args:
            news: 新闻 dict
            
        Returns:
            str: 摘要
        """
        # 优先级 1: RSS 提供的摘要
        if news.get("summary"):
            logger.debug("使用 RSS 摘要")
            return news["summary"]
        
        # 优先级 2: 正文提取（如果有）
        if news.get("content"):
            summary = news["content"][:200]
            logger.debug("使用正文提取")
            return summary
        
        # 优先级 3: AI 生成（如果配置了 API Key）
        if self.api_key:
            try:
                return self._ai_generate(news)
            except Exception as e:
                logger.warning(f"AI 摘要生成失败，使用默认摘要：{e}")
        
        # 降级：返回标题或空字符串
        logger.debug("使用默认摘要")
        return news.get("title", "")
    
    def _ai_generate(self, news):
        """
        AI 生成摘要
        
        Args:
            news: 新闻 dict
            
        Returns:
            str: AI 生成的摘要
        """
        # 简化的 AI 调用（实际实现需要 requests）
        # 这里只返回占位符，实际使用时需要实现 API 调用
        logger.warning("AI API 调用未实现，返回默认摘要")
        return news.get("title", "")
