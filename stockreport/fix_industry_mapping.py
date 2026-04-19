"""
fix_industry_mapping.py - 补充缺失的行业映射

功能：
1. 从 watchlist.json 读取所有股票
2. 从 industry_manual_mapping.json 读取已有映射
3. 找出缺失的股票
4. 从 watchlist 的 tags 字段推断行业（用户已标注）
5. 更新手动映射表
"""

import json
import os

# 行业标签映射规则（从 tag 推断行业）
TAG_TO_INDUSTRY = {
    '白酒': '白酒Ⅱ',
    '煤炭': '煤炭开采',
    '钢铁': '钢铁',
    '石化': '石油开采',
    '建筑': '建筑',
    '银行': '银行',
    '航运': '航运',
    '家电': '家电',
    '汽车': '汽车整车',
    '服装': '服装家纺',
    '游戏': '游戏Ⅱ',
    '建材': '建材',
    '地产': '房地产',
    '商贸': '商贸零售',
    '交通': '铁路运输',
    '传媒': '传媒',
    '电力': '电力',
    '保险': '保险',
    '券商': '证券',
    '安防': '安防设备',
    '重工': '工程机械',
    '液压': '工程机械',
    '化工': '化学制品',
    '通信': '通信设备',
    '矿业': '黄金',
    '黄金': '黄金',
    '铜': '工业金属',
    '免税': '旅游零售',
    '家居': '家居用品',
    '环保': '环保',
    '美妆': '化妆品',
    '日化': '化妆品',
    '新能源': '电池',
    '光伏': '光伏设备',
    '电池': '电池',
    '风电': '风电设备',
    '电子': '电子',
    '农业': '农业',
    '饲料': '饲料',
    '物流': '物流',
    '金融科技': '证券',
    '航空航天': '航空装备',
    '军工': '国防军工',
    '连接器': '电子元件',
    '科技': '电子',
    '消费电子': '消费电子',
    '医疗器械': '医疗器械',
    '锂电': '电池',
    '锂矿': '能源金属',
    '钴': '能源金属',
    '工控': '自动化设备',
    '自动化': '自动化设备',
    '医药': '化学制药',
    '创新药': '化学制药',
    'CRO': '医疗研发外包',
    '半导体': '半导体',
    '设备': '半导体设备',
    'AI 芯片': '半导体',
    '科创板': '半导体',
    'AI': '计算机设备',
    '语音识别': '计算机设备',
    'CIS': '半导体',
    '光模块': '通信设备',
    '光器件': '通信设备',
    '服务器': '计算机设备',
    'AI 算力': '计算机设备',
    '网络设备': '计算机设备',
    'IT': '计算机设备',
    'PCB': '电子元件',
}

def extract_industry_from_tags(tags: list[str], name: str) -> str:
    """从 tags 中提取行业信息"""
    if not tags:
        return ""
    
    # 优先匹配明确的行业标签
    for tag in tags:
        if tag in TAG_TO_INDUSTRY:
            return TAG_TO_INDUSTRY[tag]
    
    # 如果没有匹配到，返回第一个 tag（兜底）
    return tags[0] if tags else ""

def main():
    # 读取股池
    with open('config/watchlist.json', 'r', encoding='utf-8') as f:
        watchlist = json.load(f)
    
    stocks = watchlist.get('stocks', [])
    print(f"股池股票数量：{len(stocks)}")
    
    # 读取已有手动映射
    with open('config/industry_manual_mapping.json', 'r', encoding='utf-8') as f:
        mapping_data = json.load(f)
    manual_mapping = mapping_data.get('mapping', {})
    print(f"手动映射表数量：{len(manual_mapping)}")
    
    # 找出缺失的股票
    missing_stocks = []
    for stock in stocks:
        code = stock['code']
        name = stock['name']
        tags = stock.get('tags', [])
        if code not in manual_mapping:
            missing_stocks.append({
                'code': code,
                'name': name,
                'tags': tags
            })
    
    print(f"\n缺失行业映射的股票数量：{len(missing_stocks)}")
    print("=" * 80)
    
    # 从 tags 推断行业
    new_mappings = {}
    for stock in missing_stocks:
        code = stock['code']
        name = stock['name']
        tags = stock.get('tags', [])
        
        industry = extract_industry_from_tags(tags, name)
        if industry:
            new_mappings[code] = industry
            print(f"  {code} {name:<15} | tags={tags} => {industry}")
        else:
            print(f"  {code} {name:<15} | 无法推断行业 (tags={tags})")
    
    # 更新手动映射表
    if new_mappings:
        print(f"\n{'='*80}")
        print(f"新增 {len(new_mappings)} 条行业映射")
        
        # 追加新数据
        mapping_data['mapping'].update(new_mappings)
        mapping_data['updated_at'] = '2026-03-30 (自动补充)'
        
        # 保存
        mapping_file = 'config/industry_manual_mapping.json'
        with open(mapping_file, 'w', encoding='utf-8') as f:
            json.dump(mapping_data, f, ensure_ascii=False, indent=2)
        
        print(f"映射表已更新：{mapping_file}")
    else:
        print(f"\n没有新增映射")

if __name__ == '__main__':
    main()
