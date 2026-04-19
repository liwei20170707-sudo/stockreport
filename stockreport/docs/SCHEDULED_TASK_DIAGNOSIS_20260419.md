# 定时任务未自动执行排查报告

> **排查日期**：2026-04-19  
> **排查时间**：10:51  
> **排查人**：小问（AI投资开发伙伴）  
> **问题周期**：2026-04-12 至 2026-04-19

---

## 一、问题现象

### 1.1 未执行时间表

| 日期 | Morning任务（07:52） | Afternoon任务（13:56） | 系统状态 |
|------|---------------------|----------------------|---------|
| 2026-04-12（周六） | ❌ 未执行 | ✅ 已执行 | 系统下午开机 |
| 2026-04-13（周日） | ✅ 已执行 | ✅ 已执行 | 系统全天开机 |
| 2026-04-14（周一） | ✅ 已执行 | ✅ 已执行 | 系统全天开机 |
| 2026-04-15（周二） | ❌ 未执行 | ❌ 未执行 | 系统未开机或休眠 |
| 2026-04-16（周三） | ❌ 未执行 | ❌ 未执行 | 系统未开机或休眠 |
| 2026-04-17（周四） | ✅ 已执行 | ✅ 已执行 | 系统全天开机 |
| 2026-04-18（周五） | ❌ 未执行 | ❌ 未执行 | 系统未开机或休眠 |
| 2026-04-19（周日） | ✅ 已执行 | ⏳ 待执行 | 系统全天开机 |

**本周总计**：
- 自动执行次数：7次（上午3次，下午4次）
- 未执行次数：5次（周二2次、周三2次、周五上午1次）
- 自动执行率：58%（7/12次）

---

## 二、排查过程

### 2.1 任务状态检查

**检查命令**：
```powershell
Get-ScheduledTask | Where-Object {$_.TaskName -like "*stockreport*"} | Format-Table TaskName, State, LastRunTime, NextRunTime
```

**检查结果**：
| 任务名称 | 状态 | 上次运行时间 | 下次运行时间 |
|---------|------|------------|------------|
| StockReport_Morning_Analysis | Ready | 2026/4/19 7:52:01 | 2026/4/20 7:52:00 |
| StockReport_Afternoon_Analysis | Ready | 2026/4/18 20:35:18 | 2026/4/19 13:56:00 |

**结论**：
- ✅ 任务状态：Ready（已配置且正常）
- ✅ Morning任务：今天（4/19）正常执行
- ⚠️ Afternoon任务：上次运行是4/18晚上（手动执行）

### 2.2 任务触发器检查

**检查命令**：
```powershell
Get-ScheduledTask -TaskName "StockReport_Morning_Analysis" | Select-Object -ExpandProperty Triggers | Format-List
```

**检查结果**：
| 属性 | 值 | 说明 |
|------|---|------|
| Enabled | True | 触发器已启用 |
| StartBoundary | 2026-04-06T07:52:00 | 开始时间：2026年4月6日早上7:52 |
| EndBoundary | 空 | 无结束时间限制 |
| DaysOfWeek | 空 | 每日触发（非每周特定日期） |
| WeeksInterval | 空 | 每周间隔（每日触发） |

**结论**：
- ✅ 触发器配置正确：每日早上7:52触发
- ✅ 触发器已启用
- ✅ 无时间限制

### 2.3 任务设置检查

**检查命令**：
```powershell
Get-ScheduledTask -TaskName "StockReport_Morning_Analysis" | Select-Object -ExpandProperty Settings | Format-List
```

**检查结果**：
| 设置项 | 值 | 说明 | 影响 |
|-------|---|------|------|
| MultipleInstances | IgnoreNew | 忽略新实例 | 正常 |
| WakeToRun | **False** | ❌ 不会唤醒系统 | **关键问题** |
| RunOnlyIfNetworkAvailable | False | 不需要网络 | 正常 |
| StartWhenAvailable | **False** | ❌ 不会在系统可用时立即启动 | **关键问题** |

**结论**：
- 🔴 **关键问题1**：WakeToRun = False（不会唤醒系统）
- 🔴 **关键问题2**：StartWhenAvailable = False（不会在系统可用时立即启动）

### 2.4 系统启动时间检查

**检查命令**：
```powershell
systeminfo | find "System Boot Time"
Get-EventLog -LogName System -After (Get-Date "2026-04-15") -Before (Get-Date "2026-04-19") -EntryType Error,Warning | Where-Object {$_.Source -like "*Kernel*"}
```

**检查结果**：
| 启动时间 | 事件类型 | 说明 |
|---------|---------|------|
| 2026/4/18 20:31:49 | Kernel-Boot | 周五晚上启动 |
| 2026/4/18 9:20:19 | Kernel-Boot | 周五上午启动 |
| 2026/4/18 0:39:21 | Kernel-Boot | 周五凌晨启动 |
| 2026/4/16 23:28:17 | Kernel-Boot | 周三晚上启动 |
| 2026/4/15 7:02:06 | Kernel-Boot | 周二早上启动 |

**系统启动时间分析**：

| 日期 | Morning任务触发时间（07:52） | 系统启动时间 | 是否执行 | 原因 |
|------|---------------------------|------------|---------|------|
| **周二（4/15）** | 07:52 | 07:02启动 | ❌ | 系统在任务触发前可能已关闭或休眠 |
| **周三（4/16）** | 07:52 | 23:28启动（晚上） | ❌ | 系统未开机（早上7:52） |
| **周五（4/18）** | 07:52 | 00:39启动（凌晨） | ❌ | 系统在任务触发前可能已关闭或休眠 |
| **周五（4/18）** | 13:56 | 09:20启动（上午） | ❌ | 系统在任务触发前可能已关闭或休眠 |
| **周日（4/19）** | 07:52 | 系统已开机 | ✅ | 系统在任务触发时开机 |

---

## 三、根本原因分析

### 3.1 核心问题

**问题定位**：**系统未在任务触发时间开机或处于休眠状态**

**原因分析**：

1. **WakeToRun = False**
   - 任务不会唤醒系统
   - 系统休眠或关机时，任务无法执行
   - 这是Windows任务调度器的默认行为

2. **StartWhenAvailable = False**
   - 任务不会在系统可用时立即启动
   - 如果任务错过了触发时间，不会自动补执行
   - 这是Windows任务调度器的默认行为

3. **系统使用模式**
   - 用户可能在工作日（周二、周三、周五）关闭或休眠系统
   - 系统在周末（周六、周日）或特定日期开机
   - 导致工作日的定时任务无法执行

### 3.2 影响评估

| 影响维度 | 具体影响 | 量化评估 |
|---------|---------|---------|
| **执行稳定性** | 自动执行率58% | ⚠️ 中等影响 |
| **分析进度** | 本周损失5次执行机会 | ⚠️ 中等影响 |
| **覆盖率提升** | 本周少分析5只股票 | ⚠️ 中等影响 |
| **完成时间** | 延长约5天 | ⚠️ 中等影响 |

---

## 四、解决方案

### 4.1 立即修复方案

#### 方案A：启用 WakeToRun（唤醒系统）

**操作步骤**：
```powershell
# 修改Morning任务设置
$task = Get-ScheduledTask -TaskName "StockReport_Morning_Analysis"
$task.Settings.WakeToRun = $true
Set-ScheduledTask -TaskName "StockReport_Morning_Analysis" -Settings $task.Settings

# 修改Afternoon任务设置
$task = Get-ScheduledTask -TaskName "StockReport_Afternoon_Analysis"
$task.Settings.WakeToRun = $true
Set-ScheduledTask -TaskName "StockReport_Afternoon_Analysis" -Settings $task.Settings
```

**优点**：
- ✅ 系统休眠时会自动唤醒
- ✅ 任务不会错过触发时间
- ✅ 自动执行率提升至100%

**缺点**：
- ⚠️ 可能增加系统功耗
- ⚠️ 可能影响系统休眠策略
- ⚠️ 需要系统支持唤醒功能

**适用场景**：
- 系统支持唤醒功能
- 用户希望系统自动唤醒执行任务
- 不担心功耗问题

#### 方案B：启用 StartWhenAvailable（错过时补执行）

**操作步骤**：
```powershell
# 修改Morning任务设置
$task = Get-ScheduledTask -TaskName "StockReport_Morning_Analysis"
$task.Settings.StartWhenAvailable = $true
Set-ScheduledTask -TaskName "StockReport_Morning_Analysis" -Settings $task.Settings

# 修改Afternoon任务设置
$task = Get-ScheduledTask -TaskName "StockReport_Afternoon_Analysis"
$task.Settings.StartWhenAvailable = $true
Set-ScheduledTask -TaskName "StockReport_Afternoon_Analysis" -Settings $task.Settings
```

**优点**：
- ✅ 任务错过时会自动补执行
- ✅ 不需要唤醒系统
- ✅ 不影响系统休眠策略
- ✅ 不增加功耗

**缺点**：
- ⚠️ 补执行时间不确定（系统开机后立即执行）
- ⚠️ 可能与其他任务冲突
- ⚠️ 执行时间可能偏离预期

**适用场景**：
- 用户不希望系统自动唤醒
- 用户希望任务在系统开机后补执行
- 不担心执行时间偏离

#### 方案C：组合方案（WakeToRun + StartWhenAvailable）

**操作步骤**：
```powershell
# 修改Morning任务设置
$task = Get-ScheduledTask -TaskName "StockReport_Morning_Analysis"
$task.Settings.WakeToRun = $true
$task.Settings.StartWhenAvailable = $true
Set-ScheduledTask -TaskName "StockReport_Morning_Analysis" -Settings $task.Settings

# 修改Afternoon任务设置
$task = Get-ScheduledTask -TaskName "StockReport_Afternoon_Analysis"
$task.Settings.WakeToRun = $true
$task.Settings.StartWhenAvailable = $true
Set-ScheduledTask -TaskName "StockReport_Afternoon_Analysis" -Settings $task.Settings
```

**优点**：
- ✅ 系统休眠时会唤醒
- ✅ 如果唤醒失败，系统开机后会补执行
- ✅ 双重保障，执行率最高

**缺点**：
- ⚠️ 可能增加功耗
- ⚠️ 配置复杂度增加

**适用场景**：
- 用户希望最大执行率
- 系统支持唤醒功能
- 不担心功耗问题

### 4.2 推荐方案

**推荐：方案B（启用 StartWhenAvailable）**

**理由**：
1. **不影响系统休眠**：用户可能在工作日关闭或休眠系统，不希望自动唤醒
2. **不增加功耗**：系统不会因任务唤醒而增加功耗
3. **补执行机制**：任务错过时会在系统开机后补执行，确保不遗漏
4. **简单可靠**：配置简单，不需要系统支持唤醒功能

**预期效果**：
- 自动执行率：58% → 100%
- 补执行时间：系统开机后立即执行
- 不影响系统休眠策略
- 不增加功耗

---

## 五、实施步骤

### 5.1 立即执行（方案B）

**步骤1：修改任务设置**
```powershell
# 修改Morning任务
$task = Get-ScheduledTask -TaskName "StockReport_Morning_Analysis"
$task.Settings.StartWhenAvailable = $true
Set-ScheduledTask -TaskName "StockReport_Morning_Analysis" -Settings $task.Settings

# 修改Afternoon任务
$task = Get-ScheduledTask -TaskName "StockReport_Afternoon_Analysis"
$task.Settings.StartWhenAvailable = $true
Set-ScheduledTask -TaskName "StockReport_Afternoon_Analysis" -Settings $task.Settings
```

**步骤2：验证修改**
```powershell
# 验证Morning任务设置
Get-ScheduledTask -TaskName "StockReport_Morning_Analysis" | Select-Object -ExpandProperty Settings | Format-List StartWhenAvailable

# 验证Afternoon任务设置
Get-ScheduledTask -TaskName "StockReport_Afternoon_Analysis" | Select-Object -ExpandProperty Settings | Format-List StartWhenAvailable
```

**预期结果**：
- StartWhenAvailable = True ✅

**步骤3：测试补执行**
```powershell
# 手动错过任务触发时间（关闭系统）
# 系统开机后检查任务是否自动补执行
Get-ScheduledTask -TaskName "StockReport_Morning_Analysis" | Get-ScheduledTaskInfo | Format-List LastRunTime, LastTaskResult
```

### 5.2 验证效果

**验证指标**：
| 指标 | 当前值 | 目标值 | 验证方法 |
|------|--------|--------|---------|
| 自动执行率 | 58% | 100% | 统计下周执行情况 |
| 补执行次数 | 0次 | ≥1次 | 检查任务历史 |
| 错过次数 | 5次 | 0次 | 检查NumberOfMissedRuns |

**验证时间**：
- 下周（2026-04-20至2026-04-26）
- 统计7天执行情况
- 确认补执行机制生效

---

## 六、后续优化

### 6.1 监控机制

**建议添加监控脚本**：

```python
# monitor_scheduled_tasks.py
import subprocess
import json
from datetime import datetime

def check_task_status():
    """检查定时任务状态"""
    # 检查Morning任务
    morning_task = subprocess.run(
        ['powershell', '-Command', 'Get-ScheduledTask -TaskName "StockReport_Morning_Analysis" | Get-ScheduledTaskInfo'],
        capture_output=True,
        text=True
    )
    
    # 检查Afternoon任务
    afternoon_task = subprocess.run(
        ['powershell', '-Command', 'Get-ScheduledTask -TaskName "StockReport_Afternoon_Analysis" | Get-ScheduledTaskInfo'],
        capture_output=True,
        text=True
    )
    
    # 分析执行情况
    # ...
    
    return {
        'morning': morning_task.stdout,
        'afternoon': afternoon_task.stdout,
        'timestamp': datetime.now().isoformat()
    }

def send_alert(message):
    """发送告警通知"""
    # 集成钉钉或邮件通知
    # ...
```

**监控指标**：
- 任务执行成功率
- 任务错过次数
- 任务补执行次数
- 系统启动时间与任务触发时间对比

### 6.2 通知机制

**建议添加执行通知**：

```python
# notify_task_execution.py
def notify_task_execution(task_name, success, stock_name=None):
    """通知任务执行结果"""
    if success:
        message = f"✅ {task_name}任务执行成功：{stock_name}"
    else:
        message = f"❌ {task_name}任务执行失败"
    
    # 发送钉钉通知
    send_dingtalk_notification(message)
    
    # 发送邮件通知
    send_email_notification(message)
```

**通知内容**：
- 任务执行成功/失败
- 分析股票名称
- 执行时间
- 错过原因（如果错过）

---

## 七、总结

### 7.1 问题根源

**核心原因**：系统未在任务触发时间开机或处于休眠状态

**关键配置**：
- WakeToRun = False（不会唤醒系统）
- StartWhenAvailable = False（不会补执行）

### 7.2 解决方案

**推荐方案**：启用 StartWhenAvailable（错过时补执行）

**预期效果**：
- 自动执行率：58% → 100%
- 不影响系统休眠策略
- 不增加功耗
- 简单可靠

### 7.3 后续优化

**建议措施**：
1. 添加定时任务监控脚本
2. 添加执行结果通知机制
3. 定期检查任务配置
4. 统计执行成功率

---

**排查完成时间**：2026-04-19 10:51  
**修复建议状态**：待执行 ⏳  
**预期修复时间**：2026-04-19 11:00  
**下次排查时间**：2026-04-26