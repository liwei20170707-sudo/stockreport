#!/usr/bin/env python
# main.py
"""
AI 新闻简报系统主入口

完整流程：fetch → process → output → save
"""

import argparse
import logging
import os
from datetime import datetime
from config.settings import LOG_LEVEL, LOG_FORMAT, LOG_FILE, OUTPUT_BRIEFS_DIR
from fetchers.news_aggregator import NewsAggregator
from processors.deduplicator import Deduplicator
from processors.news_filter import NewsFilter
from processors.news_ranker import NewsRanker
from processors.summary_generator import SummaryGenerator
from processors.brief_generator import BriefGenerator
from processors.health_monitor import HealthMonitor
from output.email_sender import EmailSender
from output.dingtalk_sender import DingTalkSender
from output.brief_formatter import BriefFormatter
from data.history_db import NewsDatabase

# 配置日志
logging.basicConfig(
    level=getattr(logging, LOG_LEVEL),
    format=LOG_FORMAT,
    handlers=[
        logging.FileHandler(LOG_FILE),
        logging.StreamHandler()
    ]
)

logger = logging.getLogger(__name__)


def run_brief(test_mode=False):
    """
    运行简报生成流程
    
    Args:
        test_mode: 测试模式（不推送）
    """
    logger.info("=" * 50)
    logger.info("开始生成 AI 新闻简报")
    logger.info("=" * 50)
    
    try:
        # 1. 数据获取
        logger.info("Step 1: 数据获取")
        aggregator = NewsAggregator()
        all_news = aggregator.fetch_all()
        logger.info(f"获取到 {len(all_news)} 条原始新闻")
        
        # 2. 数据处理
        logger.info("Step 2: 数据处理")
        
        # 去重
        db = NewsDatabase()
        deduplicator = Deduplicator(db)
        unique_news = deduplicator.deduplicate(all_news)
        
        # 过滤
        news_filter = NewsFilter()
        filtered_news = news_filter.filter(unique_news)
        
        # 排序
        ranker = NewsRanker()
        ranked_news = ranker.rank(filtered_news)
        
        # 生成摘要
        summary_gen = SummaryGenerator()
        for news in ranked_news:
            news["summary"] = summary_gen.generate(news)
        
        logger.info(f"处理后剩余 {len(ranked_news)} 条新闻")
        
        # 3. 生成简报
        logger.info("Step 3: 生成简报")
        brief_gen = BriefGenerator()
        brief_markdown = brief_gen.generate(ranked_news)
        
        # 4. 保存简报
        logger.info("Step 4: 保存简报")
        brief_file = save_brief(brief_markdown)
        
        # 5. 推送（非测试模式）
        if not test_mode:
            logger.info("Step 5: 推送简报")
            
            # 邮件推送
            email_sender = EmailSender()
            email_subject = f"📊 AI 大模型/智能体新闻简报 - {datetime.now().strftime('%Y-%m-%d')}"
            email_body = generate_email_summary(ranked_news)
            email_sender.send(email_subject, email_body, attachment=brief_file)
            
            # 钉钉推送
            dingtalk_sender = DingTalkSender()
            dingtalk_text = generate_dingtalk_summary(ranked_news)
            dingtalk_sender.send_markdown(email_subject, dingtalk_text)
        
        # 6. 记录推送
        db.record_push(len(ranked_news))
        db.close()
        
        logger.info("=" * 50)
        logger.info("简报生成完成！")
        logger.info("=" * 50)
        
        return True
        
    except Exception as e:
        logger.error(f"简报生成失败：{e}", exc_info=True)
        return False


def save_brief(markdown_content):
    """
    保存简报到文件
    
    Args:
        markdown_content: Markdown 内容
        
    Returns:
        str: 文件路径
    """
    filename = f"{datetime.now().strftime('%Y-%m-%d')}_brief.md"
    filepath = os.path.join(OUTPUT_BRIEFS_DIR, filename)
    
    with open(filepath, "w", encoding="utf-8") as f:
        f.write(markdown_content)
    
    logger.info(f"简报已保存：{filepath}")
    return filepath


def generate_email_summary(news_list):
    """
    生成邮件摘要（3-5 条重点）
    
    Args:
        news_list: 新闻列表
        
    Returns:
        str: 邮件正文
    """
    text = f"📊 AI 大模型/智能体新闻简报 - {datetime.now().strftime('%Y-%m-%d')}\n\n"
    text += "【重点新闻】\n\n"
    
    for i, news in enumerate(news_list[:5], 1):
        text += f"{i}. {news['title']}\n"
        text += f"   - {news.get('summary', '')[:100]}...\n"
        text += f"   - 来源：{news.get('source_name', '')}\n\n"
    
    text += f"\n完整简报请查看附件（Markdown 格式）\n"
    text += f"共收录{len(news_list)}条新闻 —— AI 新闻简报系统\n"
    
    return text


def generate_dingtalk_summary(news_list):
    """
    生成钉钉摘要
    
    Args:
        news_list: 新闻列表
        
    Returns:
        str: Markdown 格式
    """
    text = f"## 📊 AI 大模型/智能体新闻简报\n\n"
    text += f"**{datetime.now().strftime('%Y-%m-%d')}**\n\n"
    text += f"**重点新闻**\n\n"
    
    for i, news in enumerate(news_list[:5], 1):
        text += f"{i}. **{news['title']}**\n"
        text += f"   - {news.get('summary', '')[:80]}...\n"
        text += f"   - [查看详情]({news.get('url', '')})\n\n"
    
    text += f"\n---\n"
    text += f"共收录{len(news_list)}条新闻 | 完整版见邮件附件"
    
    return text


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="AI 新闻简报系统")
    parser.add_argument("--run-now", action="store_true", help="立即运行一次")
    parser.add_argument("--test", action="store_true", help="测试模式（不推送）")
    
    args = parser.parse_args()
    
    if args.run_now:
        run_brief(test_mode=args.test)
    else:
        parser.print_help()
