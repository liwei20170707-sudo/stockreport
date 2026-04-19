# tests/test_integration.py
"""
集成测试

端到端测试（不推送模式）
"""

import pytest
from unittest.mock import patch, MagicMock
from main import run_brief, generate_email_summary, generate_dingtalk_summary


@pytest.fixture
def mock_news_list():
    """模拟新闻列表"""
    return [
        {
            "title": "OpenAI 发布 GPT-5",
            "url": "http://openai.com/gpt5",
            "summary": "OpenAI 正式发布新一代模型 GPT-5",
            "source_name": "OpenAI Blog",
            "publish_date": "2026-04-19",
            "category": "official"
        },
        {
            "title": "Claude 4 性能测评",
            "url": "http://anthropic.com/claude4",
            "summary": "Anthropic 发布 Claude 4，性能大幅提升",
            "source_name": "Anthropic Blog",
            "publish_date": "2026-04-18",
            "category": "official"
        }
    ]


@patch("main.NewsAggregator")
@patch("main.NewsDatabase")
def test_run_brief_test_mode(mock_db_cls, mock_aggregator_cls, mock_news_list):
    """测试简报生成流程（测试模式）"""
    # Mock 数据
    mock_aggregator = MagicMock()
    mock_aggregator.fetch_all.return_value = mock_news_list
    mock_aggregator_cls.return_value = mock_aggregator
    
    mock_db = MagicMock()
    mock_db.get_pushed_urls.return_value = set()
    mock_db_cls.return_value = mock_db
    
    # 运行测试
    result = run_brief(test_mode=True)
    
    # 验证
    assert result is True
    mock_aggregator.fetch_all.assert_called_once()
    mock_db.record_push.assert_called_once()


def test_generate_email_summary(mock_news_list):
    """测试邮件摘要生成"""
    email_body = generate_email_summary(mock_news_list)
    
    assert "📊 AI 大模型/智能体新闻简报" in email_body
    assert "OpenAI 发布 GPT-5" in email_body
    assert "Claude 4 性能测评" in email_body


def test_generate_dingtalk_summary(mock_news_list):
    """测试钉钉摘要生成"""
    dingtalk_text = generate_dingtalk_summary(mock_news_list)
    
    assert "## 📊 AI 大模型/智能体新闻简报" in dingtalk_text
    assert "**OpenAI 发布 GPT-5**" in dingtalk_text
    assert "[查看详情]" in dingtalk_text
