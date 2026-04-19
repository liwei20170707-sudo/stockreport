# output/dingtalk_sender.py
"""
钉钉推送模块

Webhook 发送 Markdown 卡片消息
"""

import requests
import hmac
import hashlib
import base64
import urllib.parse
import logging
import time
from config.settings import DINGTALK_WEBHOOK, DINGTALK_SECRET

logger = logging.getLogger(__name__)


class DingTalkSender:
    """钉钉消息发送器"""
    
    def __init__(self, webhook=None, secret=None):
        """
        初始化钉钉发送器
        
        Args:
            webhook: Webhook URL
            secret: 加签密钥
        """
        self.webhook = webhook or DINGTALK_WEBHOOK
        self.secret = secret or DINGTALK_SECRET
    
    def _generate_sign(self):
        """
        生成加签
        
        Returns:
            str: 加签参数
        """
        if not self.secret:
            return ""
        
        timestamp = str(round(time.time() * 1000))
        secret_enc = self.secret.encode("utf-8")
        string_to_sign = f"{timestamp}\n{self.secret}"
        string_to_sign_enc = string_to_sign.encode("utf-8")
        
        hmac_code = hmac.new(secret_enc, string_to_sign_enc, digestmod=hashlib.sha256).digest()
        sign = urllib.parse.quote_plus(base64.b64encode(hmac_code))
        
        return f"&timestamp={timestamp}&sign={sign}"
    
    def send_markdown(self, title, text):
        """
        发送 Markdown 消息
        
        Args:
            title: 消息标题
            text: Markdown 内容
            
        Returns:
            bool: 是否成功
        """
        if not self.webhook:
            logger.error("钉钉 Webhook 未配置")
            return False
        
        url = self.webhook
        if self.secret:
            url += self._generate_sign()
        
        data = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": text
            }
        }
        
        try:
            response = requests.post(url, json=data, headers={"Content-Type": "application/json"})
            result = response.json()
            
            if result.get("errcode") == 0:
                logger.info(f"钉钉消息发送成功：{title}")
                return True
            else:
                logger.error(f"钉钉消息发送失败：{result}")
                return False
                
        except Exception as e:
            logger.error(f"钉钉消息发送异常：{e}")
            return False
