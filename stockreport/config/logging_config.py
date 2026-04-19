"""
logging_config.py - 日志配置模块

功能：
  - 配置详细的执行日志
  - 支持日志文件轮转（避免日志文件过大）
  - 支持不同日志级别（DEBUG/INFO/WARNING/ERROR）
  - 支持日志文件分类（执行日志/错误日志/API日志）

日志文件路径：
  - logs/daily_analysis.log      # 执行日志（INFO级别）
  - logs/error.log               # 错误日志（ERROR级别）
  - logs/api_monitor.log         # API监控日志（DEBUG级别）
"""

import os
import logging
from logging.handlers import RotatingFileHandler
from datetime import datetime

# ---------------------------------------------------------------------------
# 常量
# ---------------------------------------------------------------------------

LOGS_DIR = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), "logs"
)

# 日志文件路径
LOG_FILE_MAIN = os.path.join(LOGS_DIR, "daily_analysis.log")
LOG_FILE_ERROR = os.path.join(LOGS_DIR, "error.log")
LOG_FILE_API = os.path.join(LOGS_DIR, "api_monitor.log")

# 日志格式
LOG_FORMAT = "%(asctime)s [%(levelname)s] %(name)s - %(message)s"
LOG_FORMAT_SIMPLE = "%(asctime)s [%(levelname)s] %(message)s"

# 日志文件大小限制（10MB）
MAX_LOG_SIZE = 10 * 1024 * 1024

# 日志文件备份数量
BACKUP_COUNT = 7


# ---------------------------------------------------------------------------
# 日志配置函数
# ---------------------------------------------------------------------------

def setup_logging(verbose: bool = False) -> None:
    """
    配置日志系统
    
    Args:
        verbose: 是否启用详细日志（DEBUG级别）
    """
    # 确保日志目录存在
    os.makedirs(LOGS_DIR, exist_ok=True)
    
    # 获取根日志器
    root_logger = logging.getLogger()
    root_logger.setLevel(logging.DEBUG if verbose else logging.INFO)
    
    # 清除现有处理器
    root_logger.handlers.clear()
    
    # 1. 控制台日志处理器（INFO级别）
    console_handler = logging.StreamHandler()
    console_handler.setLevel(logging.INFO if not verbose else logging.DEBUG)
    console_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root_logger.addHandler(console_handler)
    
    # 2. 执行日志文件处理器（INFO级别，轮转）
    main_handler = RotatingFileHandler(
        LOG_FILE_MAIN,
        maxBytes=MAX_LOG_SIZE,
        backupCount=BACKUP_COUNT,
        encoding="utf-8"
    )
    main_handler.setLevel(logging.INFO)
    main_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root_logger.addHandler(main_handler)
    
    # 3. 错误日志文件处理器（ERROR级别，轮转）
    error_handler = RotatingFileHandler(
        LOG_FILE_ERROR,
        maxBytes=MAX_LOG_SIZE,
        backupCount=BACKUP_COUNT,
        encoding="utf-8"
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    root_logger.addHandler(error_handler)
    
    # 4. API监控日志处理器（DEBUG级别，单独文件）
    api_logger = logging.getLogger("data.api_monitor")
    api_logger.setLevel(logging.DEBUG)
    api_logger.handlers.clear()
    
    api_handler = RotatingFileHandler(
        LOG_FILE_API,
        maxBytes=MAX_LOG_SIZE,
        backupCount=BACKUP_COUNT,
        encoding="utf-8"
    )
    api_handler.setLevel(logging.DEBUG)
    api_handler.setFormatter(logging.Formatter(LOG_FORMAT))
    api_logger.addHandler(api_handler)
    
    logging.info("[日志系统] 日志配置完成，日志目录: %s", LOGS_DIR)


def get_logger(name: str) -> logging.Logger:
    """
    获取指定名称的日志器
    
    Args:
        name: 日志器名称
    
    Returns:
        Logger对象
    """
    return logging.getLogger(name)


# ---------------------------------------------------------------------------
# 执行结果记录
# ---------------------------------------------------------------------------

def log_execution_result(
    stock_code: str,
    stock_name: str,
    success: bool,
    duration: float,
    score: int = None,
    conclusion: str = None,
    execution_mode: str = "scheduled",
    error_message: str = None,
) -> None:
    """
    记录执行结果到日志
    
    Args:
        stock_code: 股票代码
        stock_name: 股票名称
        success: 是否成功
        duration: 执行耗时
        score: 综合评分
        conclusion: 投资建议
        execution_mode: 执行模式
        error_message: 错误信息
    """
    logger = get_logger("execution_result")
    
    if success:
        logger.info(
            "[执行成功] %s (%s) - %s模式 - 耗时 %.1f秒 - 评分 %d - 建议: %s",
            stock_name, stock_code, execution_mode, duration, score or 0, conclusion or "未知"
        )
    else:
        logger.error(
            "[执行失败] %s (%s) - %s模式 - 耗时 %.1f秒 - 错误: %s",
            stock_name, stock_code, execution_mode, duration, error_message or "未知错误"
        )


def log_api_call(
    api_name: str,
    stock_code: str,
    success: bool,
    response_time: float = None,
    error_message: str = None,
) -> None:
    """
    记录API调用
    
    Args:
        api_name: API名称
        stock_code: 股票代码
        success: 是否成功
        response_time: 响应时间
        error_message: 错误信息
    """
    logger = get_logger("data.api_monitor")
    
    if success:
        logger.debug(
            "[API成功] %s - %s - 响应时间 %.2f秒",
            api_name, stock_code, response_time or 0
        )
    else:
        logger.warning(
            "[API失败] %s - %s - 错误: %s",
            api_name, stock_code, error_message or "未知错误"
        )


def log_cache_usage(
    stock_code: str,
    cache_type: str,
    cache_hit: bool,
) -> None:
    """
    记录缓存使用
    
    Args:
        stock_code: 股票代码
        cache_type: 缓存类型
        cache_hit: 是否命中缓存
    """
    logger = get_logger("data.cache_manager")
    
    if cache_hit:
        logger.debug("[缓存命中] %s - %s", stock_code, cache_type)
    else:
        logger.debug("[缓存未命中] %s - %s", stock_code, cache_type)


# ---------------------------------------------------------------------------
# 日志统计
# ---------------------------------------------------------------------------

def get_log_stats() -> dict:
    """
    获取日志统计信息
    
    Returns:
        日志统计字典
    """
    stats = {
        "logs_dir": LOGS_DIR,
        "log_files": [],
        "total_size": 0,
    }
    
    if os.path.exists(LOGS_DIR):
        for file in os.listdir(LOGS_DIR):
            if file.endswith(".log"):
                file_path = os.path.join(LOGS_DIR, file)
                file_size = os.path.getsize(file_path)
                stats["log_files"].append({
                    "name": file,
                    "size": file_size,
                    "size_mb": round(file_size / 1024 / 1024, 2),
                })
                stats["total_size"] += file_size
    
    stats["total_size_mb"] = round(stats["total_size"] / 1024 / 1024, 2)
    
    return stats


# ---------------------------------------------------------------------------
# 初始化
# ---------------------------------------------------------------------------

# 模块加载时不自动配置，由调用方决定何时配置