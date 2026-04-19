# output/email_sender.py
"""
邮件推送模块

SMTP 发送邮件，正文摘要 + 附件完整版
"""

import smtplib
import logging
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from config.settings import (
    EMAIL_SENDER, EMAIL_AUTH_CODE, EMAIL_RECEIVER,
    EMAIL_SMTP_HOST, EMAIL_SMTP_PORT
)

logger = logging.getLogger(__name__)


class EmailSender:
    """邮件发送器"""
    
    def __init__(self):
        """初始化邮件发送器"""
        self.sender = EMAIL_SENDER
        self.auth_code = EMAIL_AUTH_CODE
        self.receiver = EMAIL_RECEIVER
        self.smtp_host = EMAIL_SMTP_HOST
        self.smtp_port = EMAIL_SMTP_PORT
    
    def send(self, subject, body_text, body_html=None, attachment=None):
        """
        发送邮件
        
        Args:
            subject: 邮件主题
            body_text: 正文（纯文本）
            body_html: 正文（HTML，可选）
            attachment: 附件路径（可选）
            
        Returns:
            bool: 是否成功
        """
        if not self.sender or not self.auth_code:
            logger.error("邮件配置缺失，无法发送")
            return False
        
        try:
            msg = MIMEMultipart("alternative")
            msg["Subject"] = subject
            msg["From"] = self.sender
            msg["To"] = self.receiver
            
            # 添加纯文本正文
            msg.attach(MIMEText(body_text, "plain", "utf-8"))
            
            # 添加 HTML 正文（如果有）
            if body_html:
                msg.attach(MIMEText(body_html, "html", "utf-8"))
            
            # 添加附件（如果有）
            if attachment:
                from email.mime.base import MIMEBase
                from email import encoders
                import os
                
                with open(attachment, "rb") as f:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(f.read())
                    encoders.encode_base64(part)
                    part.add_header(
                        "Content-Disposition",
                        f"attachment; filename={os.path.basename(attachment)}"
                    )
                    msg.attach(part)
            
            # 发送邮件
            server = smtplib.SMTP_SSL(self.smtp_host, self.smtp_port)
            server.login(self.sender, self.auth_code)
            server.sendmail(self.sender, [self.receiver], msg.as_string())
            server.quit()
            
            logger.info(f"邮件发送成功：{subject}")
            return True
            
        except Exception as e:
            logger.error(f"邮件发送失败：{e}")
            return False
