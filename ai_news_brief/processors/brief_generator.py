# processors/brief_generator.py
"""
简报生成器

生成 8-12 条精选新闻，分类整理
"""

import logging
from datetime import datetime

logger = logging.getLogger(__name__)


class BriefGenerator:
    """简报生成器"""
    
    def __init__(self):
        """初始化简报生成器"""
        self.categories = {
            "official": "📰 官方动态",
            "review": "🔬 测评报告",
            "agent": "🤖 Agent 应用",
            "application": "💡 应用范例"
        }
    
    def categorize(self, news_list):
        """
        对新闻分类
        
        Args:
            news_list: 新闻列表
            
        Returns:
            dict: 分类后的新闻
        """
        categorized = {
            "official": [],
            "review": [],
            "agent": [],
            "application": []
        }
        
        for news in news_list:
            category = self._classify_news(news)
            categorized[category].append(news)
        
        return categorized
    
    def _classify_news(self, news):
        """
        判断新闻分类
        
        Args:
            news: 新闻 dict
            
        Returns:
            str: 分类
        """
        title = news.get("title", "").lower()
        summary = news.get("summary", "").lower()
        text = f"{title} {summary}"
        
        # 官方动态
        if news.get("category") == "official" or "发布" in title or "升级" in title:
            return "official"
        
        # 测评报告
        if "测评" in text or "评测" in text or "benchmark" in text.lower():
            return "review"
        
        # Agent 应用
        if "agent" in text or "智能体" in text or "auto" in text.lower():
            return "agent"
        
        # 应用范例
        return "application"
    
    def generate(self, news_list):
        """
        生成简报
        
        Args:
            news_list: 新闻列表
            
        Returns:
            str: Markdown 格式的简报
        """
        categorized = self.categorize(news_list)
        
        markdown = f"# AI 大模型/智能体新闻简报\n"
        markdown += f"**日期**：{datetime.now().strftime('%Y-%m-%d')}  \n"
        markdown += f"**收录**：{len(news_list)}条新闻\n\n"
        markdown += "---\n\n"
        
        for category_key, category_name in self.categories.items():
            news_in_category = categorized.get(category_key, [])
            if not news_in_category:
                continue
            
            markdown += f"## {category_name}\n\n"
            
            for i, news in enumerate(news_in_category, 1):
                markdown += f"### {i}. {news['title']}\n"
                markdown += f"- **摘要**：{news.get('summary', '')}\n"
                markdown += f"- **来源**：{news.get('source_name', '')}\n"
                markdown += f"- **链接**：{news.get('url', '')}\n"
                markdown += f"- **发布时间**：{news.get('publish_date', '')}\n\n"
            
            markdown += "---\n\n"
        
        markdown += f"**数据源**：官方博客 + 权威媒体  \n"
        markdown += f"**推送时间**：{datetime.now().strftime('%Y-%m-%d %H:%M')}  \n"
        markdown += f"**系统版本**：v1.0\n"
        
        return markdown
