# 阿里云函数计算 FC 快速开通指南

## 一、开通服务（2分钟）

### 1.1 登录阿里云控制台

访问：**https://fc.console.aliyun.com/**

使用你的阿里云账号登录

### 1.2 开通函数计算

如果是首次访问，会会1. 点击 **"立即开通"**
2. 选择 **"按量付费"**（推荐）
3. 勾选 **"我已阅读并同意《函数计算服务协议》**
4. 点击 **"立即开通"**

### 1.3 开通对象存储 OSS

访问：**https://oss.console.aliyun.com/**

1. 点击 **"创建 Bucket"**
2. Bucket 名称：`stockreport-reports`
3. 地域：华东1（杭州）
4. 存储类型：标准存储
5. 读写权限：公共读
6. 点击 **"确定"**

---

## 二、创建函数（5分钟）

### 2.1 进入函数计算控制台

访问：**https://fc.console.aliyun.com/**

### 2.2 创建服务

1. 点击左侧 **"服务及函数"** → **"创建服务"**
2. 填写配置：

| 字段 | 填写内容 |
|------|---------|
| **服务名称** | stockreport-service |
| **地域** | 华东1（杭州） |
| **服务类型** | 按量付费 |

3. 点击 **"创建"**

### 2.3 创建函数

在刚创建的服务中，点击 **"创建函数"**

#### 函数 1：上午分析

| 字段 | 填写内容 |
|------|---------|
| **函数名称** | morning-analysis |
| **运行环境** | Python 3.9 |
| **请求处理程序类型** | 处理事件请求 |
| **函数代码** | 选择"使用示例代码" |

点击 **"下一步"**

配置：

| 字段 | 填写内容 |
|------|---------|
| **内存规格** | 512 MB |
| **超时时间** | 300 秒 |
| **实例并发度** | 1 |

点击 **"创建"**

#### 函数 2：下午分析

重复上述步骤，创建第二个函数：

| 字段 | 填写内容 |
|------|---------|
| **函数名称** | afternoon-analysis |

---

## 三、配置环境变量（2分钟）

### 3.1 进入函数配置

```
函数 → morning-analysis → 配置 → 环境变量
```

### 3.2 添加环境变量

点击 **"添加环境变量"**，依次添加：

| 变量名 | 变量值 | 说明 |
|--------|-------|------|
| `DASHSCOPE_API_KEY` | 你的百炼 API Key | AI 模型调用 |
| `EMAIL_SENDER` | david_lw2012@126.com | 发件邮箱 |
| `EMAIL_AUTH_CODE` | 你的授权码 | 邮箱授权 |
| `EMAIL_SMTP_HOST` | smtp.126.com | SMTP 服务器 |
| `EMAIL_SMTP_PORT` | 465 | SMTP 端口 |

### 3.3 为下午函数配置相同的环境变量

重复上述步骤，为 `afternoon-analysis` 添加相同的 5 个环境变量

---

## 四、上传代码（3分钟）

### 4.1 准备代码包

在本地项目根目录创建 `fc_handler.py`：

```python
# -*- coding: utf-8 -*-
"""
阿里云函数计算 FC 入口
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

def handler(event, context):
    """
    函数计算入口
    
    Args:
        event: 触发事件
        context: 运行上下文
    
    Returns:
        dict: 执行结果
    """
    logger.info("=" * 60)
    logger.info("开始执行分析任务")
    logger.info("=" * 60)
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('morning')
        
        result = {
            'statusCode': 200 if success else 500,
            'message': '分析完成' if success else '分析失败',
            'success': success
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
```

### 4.2 打包项目

在本地执行：

```powershell
cd C:\Users\lw\PyCharmMiscProject\stockreport

# 安装依赖到本地
pip install -r requirements.txt -t ./lib

# 创建部署包
Compress-Archive -Path .\fc_handler.py, .\scheduler_daily_analysis.py, .\main.py, .\config, .\data, .\analysis, .\output, .\lib -DestinationPath .\deploy.zip -Force
```

### 4.3 上传代码

在函数计算控制台：

```
函数 → morning-analysis → 代码配置 → 上传代码
```

选择 **"上传代码"**，上传 `deploy.zip`

---

## 五、配置定时触发器（2分钟）

### 5.1 为上午函数配置触发器

```
函数 → morning-analysis → 触发器 → 创建触发器
```

配置：

| 字段 | 填写内容 |
|------|---------|
| **触发器类型** | 时间触发器 |
| **触发器名称** | morning-trigger |
| **Cron 表达式** | `0 35 7 * * * *` |
| **时区** | Asia/Shanghai |
| **启用** | 勾选 |

**说明**：每天北京时间 7:35 触发

点击 **"确定"**

### 5.2 为下午函数配置触发器

重复上述步骤：

| 字段 | 填写内容 |
|------|---------|
| **触发器名称** | afternoon-trigger |
| **Cron 表达式** | `0 57 13 * * * *` |

**说明**：每天北京时间 13:57 触发

---

## 六、测试验证（2分钟）

### 6.1 手动测试

```
函数 → morning-analysis → 测试函数
```

输入测试事件：
```json
{}
```

点击 **"测试函数"**

### 6.2 查看日志

```
函数 → morning-analysis → 日志查询
```

查看执行日志

### 6.3 验证邮件

检查 liwei0@huawei.com 是否收到分析报告

---

## 七、成本估算

| 项目 | 费用 |
|------|------|
| **函数调用** | 约 2 元/月（每日 2 次） |
| **网络流量** | 约 1 元/月 |
| **OSS 存储** | 约 1 元/月 |
| **总计** | **约 4 元/月** |

---

## 八、常见问题

### Q1: 函数执行超时？

调整超时时间：
```
函数 → 配置 → 超时时间 → 300
```

### Q2: 内存不足?

调整内存规格：
```
函数 → 配置 → 内存规格 → 512 MB
```

### Q3: 如何查看执行记录?

```
函数 → 日志查询 → 选择时间范围
```

### Q4: 如何暂停定时任务?

```
函数 → 触发器 → 禁用
```

---

## 九、部署检查清单

- [ ] 函数计算 FC 已开通
- [ ] OSS Bucket 已创建
- [ ] 服务已创建
- [ ] 上午函数已创建
- [ ] 下午函数已创建
- [ ] 环境变量已配置
- [ ] 代码已上传
- [ ] 定时触发器已配置
- [ ] 手动测试成功
- [ ] 邮件发送成功

---

**完成以上步骤后，系统将每天自动运行！** 🚀