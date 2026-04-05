# 阿里云Coding部署方案

## 一、方案概述

使用已订阅的阿里云Coding Plan部署StockReport，实现：
- ✅ 零额外成本（已订阅月套餐）
- ✅ 云端自动运行（无需本地电脑）
- ✅ 定时触发器支持
- ✅ 持久化存储

---

## 二、Coding能力确认

| 功能 | 支持情况 | 说明 |
|------|---------|------|
| **Python环境** | ✅ 支持 | Python 3.7-3.9 |
| **定时触发器** | ✅ 支持 | Cron表达式 |
| **执行时长** | ✅ 满足 | 单次最长900秒（分析约60秒） |
| **云数据库** | ✅ 支持 | MySQL/MongoDB |
| **云存储** | ✅ 支持 | 对象存储 |
| **邮件发送** | ✅ 支持 | SMTP协议 |

---

## 三、部署步骤

### 3.1 登录Coding

1. 访问：https://coding.net/
2. 使用阿里云账号登录
3. 进入你的团队/项目

### 3.2 创建云函数

#### 步骤1：新建函数

```
项目 → 云函数 → 新建函数
```

配置：
- **函数名称**：`stockreport-morning`
- **运行环境**：Python 3.9
- **函数类型**：事件函数
- **内存规格**：512MB
- **超时时间**：300秒
- **执行方法**：index.morning_handler

#### 步骤2：上传代码

**方式1：Git仓库（推荐）**

```bash
# 在Coding创建Git仓库
# 推送代码
git remote add coding https://e.coding.net/your-team/stockreport.git
git push coding main
```

**方式2：直接上传**

打包项目文件上传：
```
stockreport/
├── index.py              # 函数入口（新建）
├── main.py
├── scheduler_daily_analysis.py
├── requirements.txt
├── config/
├── data/
├── analysis/
└── output/
```

### 3.3 创建函数入口文件

在项目根目录创建 `index.py`：

```python
# -*- coding: utf-8 -*-
"""
阿里云Coding云函数入口
"""
import json
import logging
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from scheduler_daily_analysis import DailyAnalysisScheduler

# 配置日志
logger = logging.getLogger()
logger.setLevel(logging.INFO)

# 创建控制台处理器
console_handler = logging.StreamHandler()
console_handler.setLevel(logging.INFO)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
console_handler.setFormatter(formatter)
logger.addHandler(console_handler)


def morning_handler(event, context):
    """
    上午分析函数
    触发时间：每天 07:35
    """
    logger.info("=" * 60)
    logger.info("开始执行上午分析任务")
    logger.info("=" * 60)
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('morning')
        
        result = {
            'statusCode': 200 if success else 500,
            'message': '上午分析完成' if success else '上午分析失败',
            'success': success,
            'timestamp': context.get('time', 'unknown')
        }
        
        logger.info(f"执行结果: {result}")
        return result
        
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'message': f'执行失败: {str(e)}',
            'success': False
        }


def afternoon_handler(event, context):
    """
    下午分析函数
    触发时间：每天 13:57
    """
    logger.info("=" * 60)
    logger.info("开始执行下午分析任务")
    logger.info("=" * 60)
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('afternoon')
        
        result = {
            'statusCode': 200 if success else 500,
            'message': '下午分析完成' if success else '下午分析失败',
            'success': success,
            'timestamp': context.get('time', 'unknown')
        }
        
        logger.info(f"执行结果: {result}")
        return result
        
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'message': f'执行失败: {str(e)}',
            'success': False
        }


def test_handler(event, context):
    """
    测试函数（手动触发）
    """
    logger.info("测试模式：执行分析")
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('morning')
        
        return {
            'statusCode': 200 if success else 500,
            'message': '测试完成' if success else '测试失败',
            'success': success
        }
        
    except Exception as e:
        logger.error(f"测试失败: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'message': f'测试失败: {str(e)}',
            'success': False
        }
```

### 3.4 配置环境变量

在云函数配置中添加环境变量：

```bash
# AI配置
DASHSCOPE_API_KEY=your_api_key_here

# 邮件配置
EMAIL_SENDER=david_lw2012@126.com
EMAIL_AUTH_CODE=your_auth_code_here
EMAIL_SMTP_HOST=smtp.126.com
EMAIL_SMTP_PORT=465
```

### 3.5 安装依赖

创建 `requirements.txt`（如果还没有）：

```txt
akshare>=1.12.0
pandas>=2.0.0
numpy>=1.24.0
requests>=2.31.0
dashscope>=1.14.0
openpyxl>=3.1.0
matplotlib>=3.7.0
```

在Coding控制台上传或使用在线安装。

### 3.6 配置定时触发器

#### 上午触发器

```
触发器类型：定时触发器
触发器名称：morning-trigger
Cron表达式：0 0 7 * * * *  （每天7:00 UTC，即北京时间15:00）
时区：Asia/Shanghai
启用状态：是
```

**注意**：Coding使用UTC时间，需要转换为北京时间：
- 北京时间 7:35 = UTC时间 23:35（前一天）
- Cron表达式：`0 35 23 * * * *`

#### 下午触发器

```
触发器类型：定时触发器
触发器名称：afternoon-trigger
Cron表达式：0 57 5 * * * *  （UTC时间5:57，即北京时间13:57）
时区：Asia/Shanghai
启用状态：是
```

### 3.7 配置持久化存储

#### 方式1：使用云数据库MySQL

```python
# 修改 scheduler_daily_analysis.py

import pymysql

def save_progress_to_mysql(progress):
    """保存进度到MySQL"""
    conn = pymysql.connect(
        host=os.environ.get('MYSQL_HOST'),
        user=os.environ.get('MYSQL_USER'),
        password=os.environ.get('MYSQL_PASSWORD'),
        database=os.environ.get('MYSQL_DATABASE')
    )
    
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO analysis_progress (date, analyzed_stocks, last_stock)
        VALUES (%s, %s, %s)
        ON DUPLICATE KEY UPDATE analyzed_stocks = %s, last_stock = %s
    """, (progress['last_date'], json.dumps(progress['analyzed_stocks']), 
         progress.get('last_stock'), json.dumps(progress['analyzed_stocks']), 
         progress.get('last_stock')))
    
    conn.commit()
    conn.close()
```

#### 方式2：使用云存储（推荐）

```python
# 修改 scheduler_daily_analysis.py

import oss2

def save_progress_to_oss(progress):
    """保存进度到OSS"""
    auth = oss2.Auth(
        os.environ.get('OSS_ACCESS_KEY_ID'),
        os.environ.get('OSS_ACCESS_KEY_SECRET')
    )
    bucket = oss2.Bucket(auth, 'oss-cn-hangzhou.aliyuncs.com', 'stockreport')
    
    # 保存进度
    bucket.put_object('progress/analysis_progress.json', json.dumps(progress, ensure_ascii=False))
    
    # 保存报告
    for report_file in report_files:
        bucket.put_object_from_file(f'reports/{os.path.basename(report_file)}', report_file)
```

---

## 四、创建第二个函数

重复步骤3.2-3.6，创建下午分析函数：

- **函数名称**：`stockreport-afternoon`
- **执行方法**：`index.afternoon_handler`
- **触发器**：下午13:57

---

## 五、测试验证

### 5.1 手动测试

在Coding控制台：

```
云函数 → stockreport-morning → 测试
```

输入测试事件：
```json
{
  "test": true
}
```

点击"执行"按钮。

### 5.2 查看日志

```
云函数 → stockreport-morning → 日志
```

查看执行日志和错误信息。

### 5.3 验证邮件

检查 liwei0@huawei.com 是否收到分析报告。

---

## 六、监控与告警

### 6.1 配置日志告警

```
日志服务 → 告警规则 → 新建告警
```

配置：
- **告警条件**：函数执行失败
- **通知方式**：邮件/短信
- **接收人**：liwei0@huawei.com

### 6.2 查看统计

```
云函数 → 统计 → 调用次数/执行时长/错误率
```

---

## 七、常见问题

### Q1: 依赖安装失败？

**方案1**：使用Coding在线安装
```
云函数 → 依赖管理 → 安装依赖
```

**方案2**：打包依赖上传
```bash
pip install -r requirements.txt -t ./lib
zip -r function.zip ./*
```

### Q2: 函数执行超时？

调整超时时间：
```
云函数 → 配置 → 超时时间 → 300秒
```

### Q3: 环境变量读取失败？

检查变量名是否正确：
```python
import os
api_key = os.environ.get('DASHSCOPE_API_KEY')
```

### Q4: 邮件发送失败？

检查邮箱配置：
- SMTP服务器地址
- 授权码（非密码）
- 端口号（SSL用465）

### Q5: 进度丢失？

使用持久化存储：
- 云数据库MySQL
- 云存储OSS

---

## 八、成本说明

| 项目 | 费用 |
|------|------|
| **Coding月套餐** | 已订阅（0元额外） |
| 云函数调用 | 包含在套餐内 |
| 云存储OSS | 约1元/月 |
| 云数据库MySQL | 约10元/月（可选） |
| **总计** | **约1-11元/月** |

---

## 九、优化建议

### 9.1 使用云存储替代本地文件

```python
# 修改所有文件读写为OSS操作
def save_report(content, filename):
    bucket.put_object(f'reports/{filename}', content)

def load_progress():
    try:
        obj = bucket.get_object('progress/analysis_progress.json')
        return json.loads(obj.read())
    except:
        return {'analyzed_stocks': []}
```

### 9.2 分离配置和代码

将配置文件存储到OSS：
```
stockreport-config/
├── watchlist.json
├── industry_mapping.json
└── .env
```

### 9.3 错误重试机制

```python
def run_with_retry(func, max_retries=3):
    for i in range(max_retries):
        try:
            return func()
        except Exception as e:
            if i == max_retries - 1:
                raise
            time.sleep(2 ** i)
```

---

## 十、部署检查清单

- [ ] 创建云函数（morning/afternoon）
- [ ] 上传项目代码
- [ ] 配置环境变量
- [ ] 安装Python依赖
- [ ] 配置定时触发器
- [ ] 配置云存储OSS
- [ ] 测试函数执行
- [ ] 验证邮件发送
- [ ] 配置日志告警
- [ ] 检查进度持久化

---

**部署完成后，系统将自动运行，无需本地电脑开机！** 🚀