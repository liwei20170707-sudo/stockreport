# 阿里云函数计算FC部署方案

## 一、方案概述

使用阿里云函数计算FC（Function Compute）部署StockReport，实现：
- 每日定时触发（上午7:35、下午13:57）
- 按量付费，成本极低
- 无需服务器运维

## 二、成本估算

| 项目 | 费用 |
|------|------|
| 函数调用 | 0元（每月前100万次免费） |
| 执行时间 | 约2元/月（每日2次×60秒） |
| 网络流量 | 0元（每月前1GB免费） |
| OSS存储 | 约1元/月（报告存储） |
| **总计** | **约3元/月** |

**对比ECS节省95%成本！**

## 三、部署步骤

### 3.1 开通服务

1. 登录阿里云控制台
2. 开通函数计算FC：https://fc.console.aliyun.com/
3. 开通对象存储OSS：https://oss.console.aliyun.com/

### 3.2 创建函数

```bash
# 安装Fun工具
npm install -g @alicloud/fun

# 初始化项目
fun init -n stockreport python3

# 进入项目目录
cd stockreport
```

### 3.3 项目结构

```
stockreport/
├── template.yml          # 函数配置
├── index.py             # 函数入口
├── requirements.txt     # Python依赖
└── stockreport/         # 项目代码
    ├── main.py
    ├── scheduler_daily_analysis.py
    ├── config/
    ├── data/
    ├── analysis/
    └── output/
```

### 3.4 配置文件 template.yml

```yaml
ROSTemplateFormatVersion: '2015-09-01'
Transform: 'Aliyun::Serverless-2018-04-03'
Resources:
  stockreport:
    Type: 'Aliyun::Serverless::Service'
    Properties:
      Description: A股智能财报分析师
      LogConfig:
        Project: stockreport-logs
        Logstore: function-logs
      NasConfig:
        UserId: 10003
        GroupId: 10003
        MountPoints:
          - ServerAddr: xxx.cn-hangzhou.nas.aliyuncs.com:/stockreport
            MountDir: /mnt/stockreport

  morning-analysis:
    Type: 'Aliyun::Serverless::Function'
    Properties:
      Handler: index.morning_handler
      Runtime: python3.9
      CodeUri: ./
      MemorySize: 512
      Timeout: 300
      EnvironmentVariables:
        DASHSCOPE_API_KEY: your_api_key
        EMAIL_SENDER: david_lw2012@126.com
        EMAIL_AUTH_CODE: your_auth_code
        EMAIL_SMTP_HOST: smtp.126.com
        EMAIL_SMTP_PORT: 465
      Events:
        timer:
          Type: Timer
          Properties:
            CronExpression: '0 35 7 * * * *'  # 每天7:35
            Enable: true

  afternoon-analysis:
    Type: 'Aliyun::Serverless::Function'
    Properties:
      Handler: index.afternoon_handler
      Runtime: python3.9
      CodeUri: ./
      MemorySize: 512
      Timeout: 300
      EnvironmentVariables:
        DASHSCOPE_API_KEY: your_api_key
        EMAIL_SENDER: david_lw2012@126.com
        EMAIL_AUTH_CODE: your_auth_code
        EMAIL_SMTP_HOST: smtp.126.com
        EMAIL_SMTP_PORT: 465
      Events:
        timer:
          Type: Timer
          Properties:
            CronExpression: '0 57 13 * * * *'  # 每天13:57
            Enable: true
```

### 3.5 函数入口 index.py

```python
import json
import logging
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'stockreport'))

from scheduler_daily_analysis import DailyAnalysisScheduler

logger = logging.getLogger()
logger.setLevel(logging.INFO)


def morning_handler(event, context):
    """上午分析函数"""
    logger.info("开始执行上午分析任务")
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('morning')
        
        return {
            'statusCode': 200 if success else 500,
            'body': json.dumps({
                'message': '上午分析完成' if success else '上午分析失败',
                'success': success
            }, ensure_ascii=False)
        }
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'message': f'执行失败: {str(e)}',
                'success': False
            }, ensure_ascii=False)
        }


def afternoon_handler(event, context):
    """下午分析函数"""
    logger.info("开始执行下午分析任务")
    
    try:
        scheduler = DailyAnalysisScheduler()
        success = scheduler.run_daily_analysis('afternoon')
        
        return {
            'statusCode': 200 if success else 500,
            'body': json.dumps({
                'message': '下午分析完成' if success else '下午分析失败',
                'success': success
            }, ensure_ascii=False)
        }
    except Exception as e:
        logger.error(f"执行失败: {e}", exc_info=True)
        return {
            'statusCode': 500,
            'body': json.dumps({
                'message': f'执行失败: {str(e)}',
                'success': False
            }, ensure_ascii=False)
        }
```

### 3.6 部署函数

```bash
# 安装依赖到本地
fun install --runtime python3.9 --package-type pip requirements.txt

# 部署到阿里云
fun deploy

# 查看函数
fun list
```

## 四、NAS持久化存储配置

### 4.1 创建NAS文件系统

1. 开通NAS服务：https://nas.console.aliyun.com/
2. 创建文件系统（容量型）
3. 挂载到函数计算

### 4.2 存储结构

```
/mnt/stockreport/
├── config/
│   ├── watchlist.json          # 股池配置
│   └── analysis_progress.json  # 分析进度
├── output/
│   └── reports/                # 生成的报告
└── logs/                       # 日志文件
```

## 五、OSS存储报告（可选）

### 5.1 创建OSS Bucket

```bash
# 安装ossutil
wget http://gosspublic.alicdn.com/ossutil/1.7.7/ossutil64
chmod 755 ossutil64

# 配置
./ossutil64 config

# 创建bucket
./ossutil64 mb oss://stockreport-reports
```

### 5.2 修改代码上传报告

```python
import oss2

def upload_to_oss(local_file, remote_name):
    """上传报告到OSS"""
    auth = oss2.Auth(os.environ.get('OSS_ACCESS_KEY'), os.environ.get('OSS_SECRET_KEY'))
    bucket = oss2.Bucket(auth, 'oss-cn-hangzhou.aliyuncs.com', 'stockreport-reports')
    bucket.put_object_from_file(remote_name, local_file)
    return f"https://stockreport-reports.oss-cn-hangzhou.aliyuncs.com/{remote_name}"
```

## 六、监控与日志

### 6.1 查看日志

```bash
# 实时查看日志
fun logs -f

# 查看历史日志
fun logs --start-time '2026-04-06 07:00:00' --end-time '2026-04-06 08:00:00'
```

### 6.2 配置告警

1. 开通云监控
2. 配置函数执行失败告警
3. 发送到邮箱/短信

## 七、测试验证

### 7.1 本地测试

```bash
# 本地运行函数
fun local invoke morning-analysis

# 模拟定时触发
fun local invoke morning-analysis -e '{"triggerTime":"2026-04-06T07:35:00Z"}'
```

### 7.2 在线测试

```bash
# 手动触发函数
fun invoke stockreport/morning-analysis

# 查看执行结果
fun logs --tail
```

## 八、常见问题

### Q1: 函数执行超时？

A: 调整Timeout参数（最长900秒），或优化代码性能。

### Q2: 内存不足？

A: 调整MemorySize参数（支持128MB-3072MB）。

### Q3: 依赖安装失败？

A: 使用fun install命令安装，或打包依赖上传。

### Q4: NAS挂载失败？

A: 检查NAS配置和VPC网络设置。

## 九、成本优化建议

1. **使用预留实例**：高频调用可降低成本
2. **合并调用**：减少函数调用次数
3. **精简依赖**：减少代码包大小
4. **合理配置内存**：避免过度配置

## 十、对比总结

| 方案 | 月成本 | 运维难度 | 可靠性 | 推荐场景 |
|------|--------|---------|--------|---------|
| **ECS服务器** | 50-80元 | 高 | 高 | 长期稳定运行 |
| **函数计算FC** | **3元** | **低** | **高** | **定时任务（推荐）** |
| **云开发** | 10-20元 | 低 | 中 | 快速原型 |

---

**结论：函数计算FC是最佳选择，成本仅3元/月，无需运维！**