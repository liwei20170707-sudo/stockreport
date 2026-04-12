#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
test_api_health.py - API健康度测试脚本

功能：
  - 测试API健康度监控功能
  - 测试API降级链管理功能
  - 生成API健康度报告

用法：
  python test_api_health.py
"""

import os
import sys

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from data.api_monitor_enhanced import (
    get_fallback_chain,
    get_next_available_api,
    check_api_health,
    generate_health_report,
    print_health_report,
)


def main():
    """主函数"""
    print("=" * 60)
    print("  API健康度监控测试")
    print("=" * 60)
    
    # 1. 测试降级链
    print("\n[测试] API降级链:")
    for api_name in ["eastmoney", "tickflow", "baostock", "aliyun_llm"]:
        chain = get_fallback_chain(api_name)
        print(f"  {api_name}: {chain}")
    
    # 2. 测试获取下一个可用API
    print("\n[测试] 获取下一个可用API:")
    for api_name in ["eastmoney", "tickflow", "baostock"]:
        next_api = get_next_available_api(api_name)
        print(f"  {api_name} -> {next_api}")
    
    # 3. 测试健康度检查
    print("\n[测试] API健康度检查:")
    for api_name in ["eastmoney", "tickflow", "baostock", "akshare"]:
        health = check_api_health(api_name)
        print(f"  {api_name}: {health['status']} - {health['message']}")
    
    # 4. 生成健康度报告
    print("\n[测试] API健康度报告:")
    print_health_report()
    
    print("\n[完成] API健康度监控测试完成")


if __name__ == "__main__":
    main()