# output/brief_formatter.py
"""
简报格式化模块

Markdown/HTML/纯文本 三种格式
"""

import logging

logger = logging.getLogger(__name__)


class BriefFormatter:
    """简报格式化器"""
    
    def __init__(self):
        """初始化格式化器"""
        pass
    
    def format_markdown(self, brief_content):
        """
        格式化为 Markdown
        
        Args:
            brief_content: 简报内容（已生成的 Markdown）
            
        Returns:
            str: Markdown 格式
        """
        return brief_content
    
    def format_html(self, brief_content):
        """
        格式化为 HTML
        
        Args:
            brief_content: Markdown 内容
            
        Returns:
            str: HTML 格式
        """
        # 简化的 Markdown 转 HTML
        html = brief_content
        html = html.replace("# ", "<h1>")
        html = html.replace("## ", "<h2>")
        html = html.replace("### ", "<h3>")
        html = html.replace("**", "<strong>")
        html = html.replace("\n\n", "</p><p>")
        
        return f"""<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>AI 新闻简报</title>
    <style>
        body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 0 auto; padding: 20px; }}
        h1 {{ color: #333; }}
        h2 {{ color: #666; border-bottom: 1px solid #ddd; padding-bottom: 10px; }}
        h3 {{ color: #999; }}
        p {{ line-height: 1.6; }}
        strong {{ color: #007bff; }}
    </style>
</head>
<body>
{html}
</body>
</html>"""
    
    def format_plain_text(self, brief_content):
        """
        格式化为纯文本
        
        Args:
            brief_content: Markdown 内容
            
        Returns:
            str: 纯文本格式
        """
        # 移除 Markdown 标记
        text = brief_content
        text = text.replace("# ", "")
        text = text.replace("## ", "")
        text = text.replace("### ", "")
        text = text.replace("**", "")
        text = text.replace("- ", "")
        
        return text
