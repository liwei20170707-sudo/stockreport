"""
统一通知接口 - 第三阶段 Task 4

支持多渠道发送财报分析摘要：
  1. 邮件（已有，复用 mailer.py）
  2. 钉钉 Webhook（Markdown 消息卡片）
  3. 企业微信 Webhook（Markdown 消息卡片）

配置方式（.env 文件）：
  DINGTALK_WEBHOOK=https://oapi.dingtalk.com/robot/send?access_token=xxx
  DINGTALK_SECRET=SECxxx           # 可选，配置了加签则必填
  WECOM_WEBHOOK=https://qyapi.weixin.qq.com/cgi-bin/webhook/send?key=xxx

命令行用法（通过 main.py 参数）：
  python main.py 600519 --dingtalk      # 分析完成后推送钉钉
  python main.py 600519 --wecom         # 分析完成后推送企业微信
  python main.py 600519 --email         # 分析完成后发送邮件
  python main.py 600519 --notify all    # 所有渠道同时推送

消息格式（钉钉/企业微信）：
  ### 贵州茅台(600519) 财报分析完成
  **投资建议**：积极 ★★★★（评分：82）
  **营收CAGR**：16.84%　**ROE**：36.02%　**负债率**：19.04%
  **风险级别**：正常
  > 核心亮点：ROE=36.1%，盈利能力极强；营收CAGR=16.8%，稳健增长
"""

from __future__ import annotations

import hashlib
import hmac
import base64
import json
import logging
import math
import time
import urllib.parse
from datetime import datetime
from typing import Any

import requests

from config import settings

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# 工具函数
# ---------------------------------------------------------------------------

def _fmt_pct(v: Any, decimals: int = 2) -> str:
    if v is None or (isinstance(v, float) and math.isnan(float(v))):
        return "N/A"
    return f"{float(v):.{decimals}f}%"


def _is_valid(v: Any) -> bool:
    return v is not None and not (isinstance(v, float) and math.isnan(float(v)))


# ---------------------------------------------------------------------------
# 消息构建
# ---------------------------------------------------------------------------

def _build_message(
    analysis: dict[str, Any],
    advice: dict[str, Any] | None,
    stock_name: str,
    symbol: str,
) -> dict[str, str]:
    """
    构建钉钉/企业微信的 Markdown 消息内容。

    Returns:
        {"title": str, "text": str}  供发送函数直接使用
    """
    growth  = analysis.get("growth", {})
    prof    = analysis.get("profitability", {})
    sol     = analysis.get("solvency", {})
    risk    = analysis.get("risk_signals", {})
    now     = datetime.now().strftime("%Y-%m-%d %H:%M")

    # 投资建议
    if advice:
        conclusion = advice.get("conclusion", "N/A")
        stars      = advice.get("stars", "")
        score      = advice.get("score", 0)
        summary    = advice.get("summary", "")
        pos_reasons= advice.get("positive_reasons", [])[:3]
        risk_flags = advice.get("risk_flags", [])
        advice_line = f"**投资建议**：{conclusion} {stars}（综合评分：{score}/100）"
    else:
        advice_line = ""
        summary     = ""
        pos_reasons = []
        risk_flags  = []

    # 核心指标
    rev_cagr   = _fmt_pct(growth.get("revenue_cagr"))
    roe_latest = _fmt_pct(prof.get("roe_latest"))
    debt_ratio = _fmt_pct(sol.get("debt_ratio_latest"))
    risk_level = risk.get("risk_level", "N/A")

    # 正面亮点
    pos_text = ""
    if pos_reasons:
        pos_text = "\n> **核心亮点**：" + "；".join(pos_reasons)

    # 风险提示
    risk_text = ""
    if risk_flags:
        risk_text = "\n> ⚠️ **风险**：" + "；".join(risk_flags[:2])

    title = f"{stock_name}({symbol}) 财报分析完成"

    text = f"""### 📊 {stock_name}（{symbol}）财报分析完成

{advice_line}

**营收CAGR**：{rev_cagr}　**ROE**：{roe_latest}　**负债率**：{debt_ratio}　**风险级别**：{risk_level}
{pos_text}{risk_text}

> {summary}

*生成时间：{now}*"""

    return {"title": title, "text": text.strip()}


# ---------------------------------------------------------------------------
# 钉钉发送
# ---------------------------------------------------------------------------

def _dingtalk_sign(secret: str) -> tuple[str, str]:
    """生成钉钉加签所需的 timestamp 和 sign。"""
    timestamp = str(round(time.time() * 1000))
    string_to_sign = f"{timestamp}\n{secret}"
    hmac_code = hmac.new(
        secret.encode("utf-8"),
        string_to_sign.encode("utf-8"),
        digestmod=hashlib.sha256,
    ).digest()
    sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
    return timestamp, sign


def send_dingtalk(
    analysis: dict[str, Any],
    advice: dict[str, Any] | None,
    stock_name: str,
    symbol: str,
    webhook: str | None = None,
    secret: str | None = None,
) -> bool:
    """
    推送钉钉 Webhook 消息。

    Args:
        analysis:   六维度分析结果
        advice:     投资建议（可选）
        stock_name: 股票名称
        symbol:     股票代码
        webhook:    钉钉 Webhook URL（不传时从 .env 读取 DINGTALK_WEBHOOK）
        secret:     钉钉加签密钥（不传时从 .env 读取 DINGTALK_SECRET）

    Returns:
        True 表示发送成功
    """
    webhook = webhook or getattr(settings, "DINGTALK_WEBHOOK", None)
    secret  = secret  or getattr(settings, "DINGTALK_SECRET",  None)

    if not webhook:
        logger.warning("钉钉 Webhook 未配置，跳过推送。请在 .env 中设置 DINGTALK_WEBHOOK=...")
        return False

    msg = _build_message(analysis, advice, stock_name, symbol)

    url = webhook
    if secret:
        ts, sign = _dingtalk_sign(secret)
        url = f"{webhook}&timestamp={ts}&sign={sign}"

    payload = {
        "msgtype": "markdown",
        "markdown": {
            "title": msg["title"],
            "text":  msg["text"],
        },
    }

    try:
        resp = requests.post(
            url, json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        data = resp.json()
        if data.get("errcode") == 0:
            logger.info("钉钉推送成功: %s %s", symbol, stock_name)
            return True
        else:
            logger.error("钉钉推送失败: %s", data)
            return False
    except Exception as e:
        logger.error("钉钉推送异常: %s", e)
        return False


# ---------------------------------------------------------------------------
# 企业微信发送
# ---------------------------------------------------------------------------

def send_wecom(
    analysis: dict[str, Any],
    advice: dict[str, Any] | None,
    stock_name: str,
    symbol: str,
    webhook: str | None = None,
) -> bool:
    """
    推送企业微信 Webhook 消息。

    Args:
        analysis:   六维度分析结果
        advice:     投资建议（可选）
        stock_name: 股票名称
        symbol:     股票代码
        webhook:    企业微信 Webhook URL（不传时从 .env 读取 WECOM_WEBHOOK）

    Returns:
        True 表示发送成功
    """
    webhook = webhook or getattr(settings, "WECOM_WEBHOOK", None)

    if not webhook:
        logger.warning("企业微信 Webhook 未配置，跳过推送。请在 .env 中设置 WECOM_WEBHOOK=...")
        return False

    msg = _build_message(analysis, advice, stock_name, symbol)

    payload = {
        "msgtype": "markdown",
        "markdown": {
            "content": msg["text"],
        },
    }

    try:
        resp = requests.post(
            webhook, json=payload,
            headers={"Content-Type": "application/json"},
            timeout=10,
        )
        data = resp.json()
        if data.get("errcode") == 0:
            logger.info("企业微信推送成功: %s %s", symbol, stock_name)
            return True
        else:
            logger.error("企业微信推送失败: %s", data)
            return False
    except Exception as e:
        logger.error("企业微信推送异常: %s", e)
        return False


# ---------------------------------------------------------------------------
# 统一通知接口
# ---------------------------------------------------------------------------

def notify(
    analysis: dict[str, Any],
    advice: dict[str, Any] | None,
    stock_name: str,
    symbol: str,
    report_filepath: str | None = None,
    channels: str = "none",
) -> dict[str, bool]:
    """
    统一通知接口，根据 channels 参数决定发送渠道。

    Args:
        analysis:        六维度分析结果
        advice:          投资建议字典
        stock_name:      股票名称
        symbol:          股票代码
        report_filepath: HTML 报告文件路径（供邮件使用）
        channels:        发送渠道，可选值：
                           "none"     不发送（默认）
                           "email"    只发邮件
                           "dingtalk" 只发钉钉
                           "wecom"    只发企业微信
                           "all"      全渠道发送

    Returns:
        各渠道发送结果 {"email": bool, "dingtalk": bool, "wecom": bool}
    """
    from output.mailer import send_report  # 避免循环导入

    results = {"email": False, "dingtalk": False, "wecom": False}

    if channels == "none":
        return results

    active = set()
    if channels == "all":
        active = {"email", "dingtalk", "wecom"}
    else:
        active = {ch.strip() for ch in channels.split(",")}

    if "email" in active and report_filepath:
        try:
            results["email"] = send_report(report_filepath, stock_name, symbol)
            if results["email"]:
                print(f"  [通知] ✅ 邮件发送成功")
            else:
                print(f"  [通知] ❌ 邮件发送失败")
        except Exception as e:
            logger.error("邮件发送异常: %s", e)
            print(f"  [通知] ❌ 邮件发送异常: {e}")

    if "dingtalk" in active:
        results["dingtalk"] = send_dingtalk(analysis, advice, stock_name, symbol)
        status = "✅" if results["dingtalk"] else "❌（未配置或发送失败）"
        print(f"  [通知] {status} 钉钉推送")

    if "wecom" in active:
        results["wecom"] = send_wecom(analysis, advice, stock_name, symbol)
        status = "✅" if results["wecom"] else "❌（未配置或发送失败）"
        print(f"  [通知] {status} 企业微信推送")

    return results
