#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
获取高股息组合近5年股息率数据
"""

import requests
import json
import pandas as pd
from datetime import datetime

# 高股息组合股票列表
HIGH_DIVIDEND_STOCKS = [
    ("601088.SH", "中国神华"),
    ("601225.SH", "陕西煤业"),
    ("601898.SH", "中煤能源"),
    ("600019.SH", "宝钢股份"),
    ("600028.SH", "中国石化"),
    ("601857.SH", "中国石油"),
    ("601668.SH", "中国建筑"),
    ("601186.SH", "中国铁建"),
    ("601390.SH", "中国中铁"),
    ("601398.SH", "工商银行"),
    ("601939.SH", "建设银行"),
    ("000651.SZ", "格力电器"),
    ("600104.SH", "上汽集团"),
    ("600398.SH", "海澜之家"),
    ("600585.SH", "海螺水泥"),
    ("600704.SH", "物产中大"),
    ("601816.SH", "京沪高铁"),
    ("002027.SZ", "分众传媒"),
    ("601138.SH", "工业富联"),
]

def fetch_dividend_yield(ts_code, start_date="20210101", end_date="20251231"):
    """获取单只股票股息率数据"""
    url = "https://www.codebuddy.cn/v2/tool/financedata"
    
    payload = {
        "api_name": "daily_basic",
        "params": {
            "ts_code": ts_code,
            "start_date": start_date,
            "end_date": end_date
        },
        "fields": "ts_code,trade_date,dv_ratio,dv_ttm"
    }
    
    try:
        response = requests.post(url, json=payload, timeout=30)
        result = response.json()
        
        if result.get("code") == 0:
            data = result.get("data", {})
            fields = data.get("fields", [])
            items = data.get("items", [])
            
            # 转换为DataFrame
            df = pd.DataFrame(items, columns=fields)
            return df
        else:
            print(f"  API错误 [{ts_code}]: {result.get('msg')}")
            return None
    except Exception as e:
        print(f"  请求失败 [{ts_code}]: {e}")
        return None

def main():
    all_data = []
    
    # 逐只股票获取数据
    for code, name in HIGH_DIVIDEND_STOCKS:
        print(f"正在获取 {name} ({code}) 数据...")
        df = fetch_dividend_yield(code)
        
        if df is not None and not df.empty:
            all_data.append(df)
            print(f"  成功获取 {len(df)} 条记录")
        else:
            print(f"  未获取到数据")
    
    if not all_data:
        print("未获取到数据")
        return
    
    # 合并数据
    df_all = pd.concat(all_data, ignore_index=True)
    
    # 转换日期
    df_all['trade_date'] = pd.to_datetime(df_all['trade_date'], format='%Y%m%d')
    
    # 提取年末数据（每年最后一个交易日）
    df_all['year'] = df_all['trade_date'].dt.year
    year_end_dates = df_all.groupby('year')['trade_date'].max()
    
    # 筛选年末数据
    df_year_end = df_all[df_all['trade_date'].isin(year_end_dates.values)]
    
    # 创建股票名称映射
    code_name_map = {code: name for code, name in HIGH_DIVIDEND_STOCKS}
    df_year_end['name'] = df_year_end['ts_code'].map(code_name_map)
    
    # 转换股息率为百分比数值
    df_year_end['dv_ratio'] = pd.to_numeric(df_year_end['dv_ratio'], errors='coerce')
    df_year_end['dv_ttm'] = pd.to_numeric(df_year_end['dv_ttm'], errors='coerce')
    
    # 创建透视表
    pivot_df = df_year_end.pivot_table(
        index=['ts_code', 'name'],
        columns='year',
        values='dv_ratio',
        aggfunc='first'
    ).reset_index()
    
    # 排序列
    pivot_df = pivot_df.sort_values('ts_code')
    
    # 输出结果
    print("\n" + "="*100)
    print("高股息组合近5年股息率（%）")
    print("="*100)
    
    # 格式化输出
    for _, row in pivot_df.iterrows():
        name = row['name']
        code = row['ts_code']
        values = []
        for year in [2021, 2022, 2023, 2024, 2025]:
            if year in row.index:
                val = row[year]
                if pd.notna(val):
                    values.append(f"{val:.2f}")
                else:
                    values.append("-")
            else:
                values.append("-")
        
        print(f"{code:12s} {name:8s} " + " ".join([f"{v:>8s}" for v in values]))
    
    # 计算平均值
    print("\n" + "="*100)
    print("平均股息率统计")
    print("="*100)
    
    avg_by_year = {}
    for year in [2021, 2022, 2023, 2024, 2025]:
        if year in pivot_df.columns:
            avg = pivot_df[year].mean()
            avg_by_year[year] = avg
            print(f"{year}年平均股息率: {avg:.2f}%")
    
    # 按平均股息率排序
    pivot_df['avg_dv'] = pivot_df[[2021, 2022, 2023, 2024, 2025]].mean(axis=1)
    pivot_df_sorted = pivot_df.sort_values('avg_dv', ascending=False)
    
    print("\n" + "="*100)
    print("按平均股息率排序（近5年平均）")
    print("="*100)
    
    for i, (_, row) in enumerate(pivot_df_sorted.iterrows(), 1):
        name = row['name']
        code = row['ts_code']
        avg = row['avg_dv']
        print(f"{i:2d}. {code:12s} {name:8s} 平均股息率: {avg:.2f}%")

if __name__ == "__main__":
    main()