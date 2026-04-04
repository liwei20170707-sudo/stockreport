"""
mailer.py - 报告邮件发送模块（第二阶段升级版）

支持将 HTML 报告以「内嵌正文 + 附件」形式发送到指定邮箱。

第二阶段升级：
  - send_report：已有单报告发送（保持向下兼容）
  - send_reports_batch：新增批量报告发送（多股票合并到一封邮件）
  - 邮件标题含分析模式标记（普通版 / 增强版PDF）
"""

from __future__ import annotations

import os
import smtplib
import logging
from datetime import datetime
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from typing import List, Tuple

logger = logging.getLogger(__name__)


def _load_email_config() -> Tuple[str, str, str, int, str]:
    """读取邮件配置（sender, auth, smtp_host, smtp_port, receiver）"""
    sender    = os.environ.get("EMAIL_SENDER", "")
    auth      = os.environ.get("EMAIL_AUTH_CODE", "")
    smtp_host = os.environ.get("EMAIL_SMTP_HOST", "smtp.126.com")
    smtp_port = int(os.environ.get("EMAIL_SMTP_PORT", "465"))
    receiver  = os.environ.get("EMAIL_RECEIVER", "")
    return sender, auth, smtp_host, smtp_port, receiver


def _send_email(
    sender: str,
    auth: str,
    smtp_host: str,
    smtp_port: int,
    receiver: str,
    subject: str,
    msg: MIMEMultipart,
) -> bool:
    """底层 SMTP 发送，统一处理异常。"""
    try:
        with smtplib.SMTP_SSL(smtp_host, smtp_port, timeout=30) as server:
            server.login(sender, auth)
            server.sendmail(sender, [receiver], msg.as_string())
        logger.info("邮件已发送至 %s（主题：%s）", receiver, subject)
        return True
    except smtplib.SMTPAuthenticationError:
        logger.error("邮件发送失败：认证错误，请检查邮箱地址和授权码")
        return False
    except smtplib.SMTPException as e:
        logger.error("邮件发送失败（SMTP异常）: %s", e)
        return False
    except Exception as e:
        logger.error("邮件发送异常: %s", e)
        return False


def send_report(
    report_path: str,
    stock_name:  str = "",
    stock_code:  str = "",
    with_pdf:    bool = False,
) -> bool:
    """
    发送单份 HTML 分析报告到邮箱（正文内嵌 + 附件）。

    Args:
        report_path: 报告文件路径（.html 文件）
        stock_name:  股票名称（用于邮件标题）
        stock_code:  股票代码（用于邮件标题）
        with_pdf:    是否使用了 PDF 增强模式（用于标题标记）
    Returns:
        发送成功返回 True，否则 False
    """
    sender, auth, smtp_host, smtp_port, receiver = _load_email_config()

    if not sender or not auth or not receiver:
        logger.warning("邮件配置不完整，跳过发送（EMAIL_SENDER / EMAIL_AUTH_CODE / EMAIL_RECEIVER）")
        return False

    if not os.path.exists(report_path):
        logger.error("报告文件不存在：%s", report_path)
        return False

    with open(report_path, encoding="utf-8") as f:
        html_content = f.read()

    filename   = os.path.basename(report_path)
    mode_label = "【增强版·PDF解析】" if with_pdf else ""
    subject    = f"【A股财报分析】{mode_label}{stock_name}（{stock_code}）分析报告"

    msg                  = MIMEMultipart("mixed")
    msg["From"]          = sender
    msg["To"]            = receiver
    msg["Subject"]       = subject

    # 正文：HTML 内嵌
    alternative = MIMEMultipart("alternative")
    plain_body  = (
        f"{stock_name}（{stock_code}）财务分析报告已完成，请查收。\n"
        f"{'本次报告包含年报 MD&A 深度解析（PDF增强模式）。' if with_pdf else ''}"
        f"\n\n——A股智能财报分析师"
    )
    alternative.attach(MIMEText(plain_body, "plain", "utf-8"))
    alternative.attach(MIMEText(html_content, "html", "utf-8"))
    msg.attach(alternative)

    # 附件（.html 文件）
    part = MIMEBase("application", "octet-stream")
    part.set_payload(html_content.encode("utf-8"))
    encoders.encode_base64(part)
    part.add_header("Content-Disposition", f'attachment; filename="{filename}"')
    msg.attach(part)

    return _send_email(sender, auth, smtp_host, smtp_port, receiver, subject, msg)


def send_reports_batch(
    reports: List[Tuple[str, str, str]],
    with_pdf: bool = False,
) -> bool:
    """
    批量发送：多份报告合并到一封邮件（正文摘要 + 多个附件）。

    Args:
        reports:  列表，每项为 (report_path, stock_name, stock_code)
        with_pdf: 是否使用了 PDF 增强模式
    Returns:
        发送成功返回 True，否则 False
    """
    if not reports:
        logger.warning("批量发送：报告列表为空，跳过")
        return False

    sender, auth, smtp_host, smtp_port, receiver = _load_email_config()
    if not sender or not auth or not receiver:
        logger.warning("邮件配置不完整，跳过发送")
        return False

    today      = datetime.now().strftime("%Y年%m月%d日")
    mode_label = "【增强版·PDF解析】" if with_pdf else ""
    if len(reports) == 1:
        _, name, code = reports[0]
        subject = f"【A股财报分析】{mode_label}{name}（{code}）分析报告"
    else:
        names = "、".join(f"{n}({c})" for _, n, c in reports[:3])
        if len(reports) > 3:
            names += f" 等{len(reports)}支"
        subject = f"【A股财报分析】{mode_label}{today} 批量报告 - {names}"

    msg            = MIMEMultipart("mixed")
    msg["From"]    = sender
    msg["To"]      = receiver
    msg["Subject"] = subject

    # 正文摘要
    summary_lines = [f"本次共分析 {len(reports)} 支股票，报告已作为附件发送：\n"]
    for path, name, code in reports:
        if os.path.exists(path):
            size_kb = os.path.getsize(path) / 1024
            summary_lines.append(f"  ✅ {name}（{code}）- {size_kb:.0f} KB")
        else:
            summary_lines.append(f"  ❌ {name}（{code}）- 报告文件不存在")
    if with_pdf:
        summary_lines.append("\n本次报告包含年报 MD&A 深度解析（PDF增强模式）。")
    summary_lines.append("\n——A股智能财报分析师")
    plain_body = "\n".join(summary_lines)

    alternative = MIMEMultipart("alternative")
    alternative.attach(MIMEText(plain_body, "plain", "utf-8"))

    # 第一份报告内嵌正文（若只有一份）
    if len(reports) == 1:
        path, _, _ = reports[0]
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                alternative.attach(MIMEText(f.read(), "html", "utf-8"))

    msg.attach(alternative)

    # 所有报告作为附件
    for path, name, code in reports:
        if not os.path.exists(path):
            continue
        with open(path, encoding="utf-8") as f:
            content = f.read()
        part = MIMEBase("application", "octet-stream")
        part.set_payload(content.encode("utf-8"))
        encoders.encode_base64(part)
        filename = os.path.basename(path)
        part.add_header("Content-Disposition", f'attachment; filename="{filename}"')
        msg.attach(part)

    return _send_email(sender, auth, smtp_host, smtp_port, receiver, subject, msg)
