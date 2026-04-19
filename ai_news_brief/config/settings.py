# config/settings.py
"""
全局配置模块

从环境变量加载配置，提供默认值
"""

import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

# ========== 数据获取配置 ==========
REQUEST_INTERVAL = int(os.getenv("REQUEST_INTERVAL", "3"))
TIME_THRESHOLD = int(os.getenv("TIME_THRESHOLD", "3"))

# ========== 简报配置 ==========
MIN_NEWS_COUNT = 5
MAX_NEWS_COUNT = 15
DEFAULT_NEWS_COUNT = 10

# ========== 去重配置 ==========
TITLE_SIMILARITY_THRESHOLD = 0.8

# ========== 健康监控配置 ==========
HEALTH_CHECK_INTERVAL = 3600
ALERT_THRESHOLD = 0.3

# ========== 日志配置 ==========
LOG_LEVEL = os.getenv("LOG_LEVEL", "INFO")
LOG_FORMAT = "%(asctime)s - %(name)s - %(levelname)s - %(message)s"
LOG_FILE = "logs/ai_news.log"

# ========== 邮件配置 ==========
EMAIL_SENDER = os.getenv("EMAIL_SENDER", "")
EMAIL_AUTH_CODE = os.getenv("EMAIL_AUTH_CODE", "")
EMAIL_RECEIVER = os.getenv("EMAIL_RECEIVER", "")
EMAIL_SMTP_HOST = os.getenv("EMAIL_SMTP_HOST", "smtp.126.com")
EMAIL_SMTP_PORT = int(os.getenv("EMAIL_SMTP_PORT", "465"))

# ========== 钉钉配置 ==========
DINGTALK_WEBHOOK = os.getenv("DINGTALK_WEBHOOK", "")
DINGTALK_SECRET = os.getenv("DINGTALK_SECRET", "")

# ========== AI API 配置（可选） ==========
AI_API_KEY = os.getenv("AI_API_KEY", "")
AI_API_URL = os.getenv("AI_API_URL", "https://dashscope.aliyuncs.com/api/v1")

# ========== 路径配置 ==========
BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LOGS_DIR = os.path.join(BASE_DIR, "logs")
OUTPUT_BRIEFS_DIR = os.path.join(BASE_DIR, "output_briefs")
DATA_DIR = os.path.join(BASE_DIR, "data")

# 确保目录存在
os.makedirs(LOGS_DIR, exist_ok=True)
os.makedirs(OUTPUT_BRIEFS_DIR, exist_ok=True)
