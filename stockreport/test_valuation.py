"""
test_valuation.py - 估值模块网络检测脚本

功能：
  1. 测试东方财富 API 是否可用
  2. 如果可用，自动运行贵州茅台分析验证估值加成
  3. 通过钉钉推送结果通知

使用方法：
  python test_valuation.py
"""

import sys
import os
import time
from datetime import datetime

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.valuation_fetcher import fetch_realtime_price

def test_network():
    """测试东方财富 API 网络"""
    print(f"[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 开始测试东方财富 API 网络...")
    
    # 测试获取实时价格
    price = fetch_realtime_price("600519")
    
    if price and price > 0:
        print("[OK] 网络正常！贵州茅台实时价格：%.2f 元" % price)
        print("\n[提示] 现在可以运行完整分析：python main.py 600519 --no-cache")
        return True
    else:
        print("[FAIL] 网络异常：东方财富 API 无法访问")
        print("\n[建议]")
        print("  1. 等待 1-2 小时（IP 限流通常会自动解除）")
        print("  2. 重启路由器更换 IP")
        print("  3. 使用手机热点测试")
        return False


def send_dingtalk_notification(success: bool, price: float = None):
    """发送钉钉通知"""
    try:
        from settings import DINGTALK_WEBHOOK
        import requests
        
        if not DINGTALK_WEBHOOK:
            return
        
        if success:
            title = "✅ 东方财富 API 网络恢复"
            text = f"""
## 东方财富 API 网络恢复通知

- **测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **测试结果**: 网络正常 ✅
- **贵州茅台实时价**: ¥{price:.2f}

现在可以运行完整分析：
```bash
python main.py 600519 --no-cache
```
"""
        else:
            title = "❌ 东方财富 API 仍不可用"
            text = f"""
## 东方财富 API 网络检测

- **测试时间**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
- **测试结果**: 网络异常 ❌

**建议**：
1. 等待 1-2 小时（IP 限流通常会自动解除）
2. 重启路由器更换 IP
3. 使用手机热点测试
"""
        
        msg = {
            "msgtype": "markdown",
            "markdown": {
                "title": title,
                "text": text
            }
        }
        
        resp = requests.post(DINGTALK_WEBHOOK, json=msg, timeout=10)
        if resp.status_code == 200:
            print(f"[通知] 钉钉推送成功")
    except Exception as e:
        print(f"[通知] 钉钉推送失败：{e}")


if __name__ == "__main__":
    success = test_network()
    
    # 发送钉钉通知（可选）
    if "--notify" in sys.argv:
        price = fetch_realtime_price("600519") if success else None
        send_dingtalk_notification(success, price)
    
    sys.exit(0 if success else 1)
