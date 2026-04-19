#!/usr/bin/env python
"""测试环境变量加载"""

from config.settings import EMAIL_SENDER, EMAIL_AUTH_CODE, EMAIL_RECEIVER

print("=" * 50)
print("邮件配置验证")
print("=" * 50)
print(f"发件人：{EMAIL_SENDER}")
print(f"授权码：{'*' * len(EMAIL_AUTH_CODE) if EMAIL_AUTH_CODE else '未配置'}")
print(f"收件人：{EMAIL_RECEIVER}")
print("=" * 50)

if EMAIL_SENDER and EMAIL_AUTH_CODE:
    print("[OK] 邮件配置完整，可以发送")
else:
    print("[ERROR] 邮件配置缺失")
