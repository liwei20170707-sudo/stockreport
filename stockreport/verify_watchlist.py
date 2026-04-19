#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
验证股池清单 - 检查是否达到 116 只股票
"""

import json
from collections import Counter

WATCHLIST_FILE = "C:/Users/lw/PyCharmMiscProject/stockreport/config/watchlist.json"

def main():
    with open(WATCHLIST_FILE, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    stocks = data['stocks']
    print("=" * 80)
    print("股池清单验证")
    print("=" * 80)
    print(f"\n股票总数: {len(stocks)} 只")
    
    # 统计行业分布
    industries = []
    for s in stocks:
        tags = s.get('tags', [])
        if tags:
            industries.append(tags[0])
    
    counter = Counter(industries)
    print("\n行业分布（前10）:")
    for ind, cnt in counter.most_common(10):
        print(f"  {ind}: {cnt} 只")
    
    # 检查新增的股票是否存在
    new_stocks_codes = [
        "002463", "600584", "688012", "688521", "603986",
        "003021", "688017", "688322", "601698", "002465",
        "688297", "600118", "688331", "601600", "603993",
        "600547", "600989", "600938", "002648", "601288",
        "601988", "601006", "300015", "600754", "300144",
        "603233", "300014", "002074"
    ]
    
    existing_codes = [s['code'] for s in stocks]
    missing = [code for code in new_stocks_codes if code not in existing_codes]
    
    print("\n新增股票检查:")
    if missing:
        print(f"  [WARNING] 缺失 {len(missing)} 只: {', '.join(missing)}")
    else:
        print(f"  [OK] 所有 28 只新股票都已添加")
    
    # 最终结论
    print("\n" + "=" * 80)
    if len(stocks) == 116:
        print("[SUCCESS] 股池已达到 116 只股票，符合预期！")
    else:
        print(f"[WARNING] 股池数量为 {len(stocks)}，与预期不符")
    print("=" * 80)

if __name__ == "__main__":
    main()