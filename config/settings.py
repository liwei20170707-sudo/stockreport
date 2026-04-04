"""
settings.py - 系统常量配置

LLM 调用优先级：
  1. 外部 LLM（火山引擎豆包 / 阿里云百炼）—— 通过 .env 文件配置
  2. WorkBuddy 本地 API（localhost:8080）
  3. 模板降级方案（无需任何 API）

配置方式：在项目根目录创建 .env 文件，填入下方示例内容。
"""

import os

# ─────────────────────────────────────────
#  读取 .env 文件（不依赖 python-dotenv）
# ─────────────────────────────────────────
_BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_env_file = os.path.join(_BASE, ".env")
if os.path.exists(_env_file):
    with open(_env_file, encoding="utf-8") as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith("#") and "=" in _line:
                _k, _v = _line.split("=", 1)
                os.environ.setdefault(_k.strip(), _v.strip())

# ─────────────────────────────────────────
#  外部 LLM 配置（从环境变量读取）
# ─────────────────────────────────────────

# ── 火山引擎（豆包 / Doubao）──────────────────────────────────
# 文档：https://www.volcengine.com/docs/82379/1302008
# .env 示例：
#   LLM_PROVIDER=volcengine
#   VOLCENGINE_API_KEY=your_api_key_here
#   VOLCENGINE_MODEL=doubao-1-5-pro-32k-250115   # 或 ep-xxxxxxxx（推理接入点）
VOLCENGINE_API_KEY   = os.environ.get("VOLCENGINE_API_KEY", "")
VOLCENGINE_MODEL     = os.environ.get("VOLCENGINE_MODEL", "doubao-1-5-pro-32k-250115")
VOLCENGINE_BASE_URL  = "https://ark.cn-beijing.volces.com/api/v3"

# ── 阿里云百炼（通义千问）──────────────────────────────────────
# 文档：https://help.aliyun.com/zh/model-studio/developer-reference/use-qwen-by-calling-api
# .env 示例：
#   LLM_PROVIDER=dashscope
#   DASHSCOPE_API_KEY=sk-xxxxxxxxxxxxxxxx
#   DASHSCOPE_MODEL=qwen-plus   # 免费额度最多的模型
DASHSCOPE_API_KEY    = os.environ.get("DASHSCOPE_API_KEY", "")
DASHSCOPE_MODEL      = os.environ.get("DASHSCOPE_MODEL", "qwen-plus")
DASHSCOPE_BASE_URL   = "https://dashscope.aliyuncs.com/compatible-mode/v1"

# ── LLM 提供商选择 ─────────────────────────────────────────────
# 可选值：volcengine / dashscope / workbuddy / auto
# auto = 按优先级自动探测（有 key 就用，没有就降级）
LLM_PROVIDER = os.environ.get("LLM_PROVIDER", "auto")

# ── 通用 AI 参数 ───────────────────────────────────────────────
AI_TIMEOUT      = int(os.environ.get("AI_TIMEOUT", "60"))
AI_MAX_TOKENS   = int(os.environ.get("AI_MAX_TOKENS", "2000"))
AI_TEMPERATURE  = float(os.environ.get("AI_TEMPERATURE", "0.3"))
AI_RETRY        = 2   # 失败重试次数

# ─────────────────────────────────────────
#  WorkBuddy AI 配置（本地备用）
# ─────────────────────────────────────────
WORKBUDDY_API_URL = "http://localhost:8080/api/chat"
WORKBUDDY_MODEL   = "workbuddy-default"
WORKBUDDY_TIMEOUT = 60

# ─────────────────────────────────────────
#  数据获取配置
# ─────────────────────────────────────────

# AkShare 请求间隔（秒），避免触发反爬
REQUEST_INTERVAL = 3

# ─────────────────────────────────────────
#  本地缓存配置（第四阶段新增）
# ─────────────────────────────────────────

# 是否启用缓存（全局开关，False = 禁用缓存）
CACHE_ENABLED = os.environ.get("CACHE_ENABLED", "true").lower() != "false"

# 财务报表缓存有效期（秒），默认 3 天
CACHE_TTL_FINANCIAL = int(os.environ.get("CACHE_TTL_FINANCIAL", str(3 * 24 * 3600)))

# 股票基本信息缓存有效期（秒），默认 1 天
CACHE_TTL_STOCK_INFO = int(os.environ.get("CACHE_TTL_STOCK_INFO", str(1 * 24 * 3600)))

# 网络请求超时（秒）
FETCH_TIMEOUT = 15

# 最大重试次数
MAX_RETRY = 3

# 财报年数（近 N 年）
REPORT_YEARS = 3

# 本地缓存目录
BASE_DIR = _BASE
CACHE_DIR = os.path.join(BASE_DIR, "data", "cache")
REPORT_DIR = os.path.join(BASE_DIR, "output", "reports")
REPORTS_DIR = REPORT_DIR   # 别名（reporter.py 使用）
LOGS_DIR = os.path.join(BASE_DIR, "logs")
LOG_FILE = os.path.join(LOGS_DIR, "stockreport.log")

# ─────────────────────────────────────────
#  日志配置
# ─────────────────────────────────────────
LOG_LEVEL = "INFO"
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"

# ─────────────────────────────────────────
#  报告生成配置
# ─────────────────────────────────────────
COMPANY_NAME_MAX_LEN = 10   # 文件名中公司名称最大字符数

# ─────────────────────────────────────────
#  财务指标判断阈值
# ─────────────────────────────────────────

# 成长性（CAGR）
GROWTH_EXCELLENT = 0.15         # >15% 优秀
GROWTH_STABLE = 0.05            # 5-15% 稳健，<5% 停滞

# 盈利质量（现金流/净利润）
CASHFLOW_QUALITY_HEALTHY = 1.0  # >1 健康
CASHFLOW_QUALITY_WARNING = 0.5  # <0.5 预警

# 偿债能力
DEBT_RATIO_SAFE = 0.60          # <60% 安全
CURRENT_RATIO_HEALTHY = 1.5     # >1.5 健康

# 盈利能力
ROE_EXCELLENT = 0.15            # >15% 优秀

# 风险信号
GOODWILL_RATIO_WARNING = 0.30   # 商誉占总资产 >30% 高风险

# ─────────────────────────────────────────
#  通知渠道配置（第三阶段新增）
# ─────────────────────────────────────────

# ── 钉钉 Webhook ───────────────────────────────────────────────
# 在钉钉群 → 群设置 → 智能群助手 → 添加机器人 → 自定义，复制 Webhook URL
# .env 示例：
#   DINGTALK_WEBHOOK=https://oapi.dingtalk.com/robot/send?access_token=xxx
#   DINGTALK_SECRET=SECxxx   # 开启"加签"安全设置时必填
DINGTALK_WEBHOOK = os.environ.get("DINGTALK_WEBHOOK", "")
DINGTALK_SECRET  = os.environ.get("DINGTALK_SECRET",  "")

# ── 企业微信 Webhook ───────────────────────────────────────────
# 在企业微信群 → 添加群机器人 → 复制 Webhook URL
# .env 示例：
#   WECOM_WEBHOOK=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx
WECOM_WEBHOOK = os.environ.get("WECOM_WEBHOOK", "")

# ─────────────────────────────────────────
#  报告配置
# ─────────────────────────────────────────

# 报告文件名格式：{股票代码}_{日期}.md
REPORT_FILENAME_FORMAT = "{symbol}_{date}.md"

# 控制台摘要最大行数
CONSOLE_SUMMARY_LINES = 20
