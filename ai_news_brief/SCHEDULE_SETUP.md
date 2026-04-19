# 定时任务设置指南

## 自动设置（推荐）

### Windows 系统

**以管理员身份运行 PowerShell**：
1. 右键点击 PowerShell
2. 选择"以管理员身份运行"
3. 执行以下命令：

```powershell
cd C:\Users\lw\PyCharmMiscProject\ai_news_brief
python scheduler/setup_tasks.py
```

**预期输出**：
```
开始创建 AI 新闻简报定时任务...

[OK] 定时任务已创建：AI_News_Mon（每周一 12:30）
[OK] 定时任务已创建：AI_News_Wed（每周三 12:30）
[OK] 定时任务已创建：AI_News_Sat（每周六 12:30）

[OK] 所有定时任务创建完成！

查看任务：打开 '任务计划程序' 或运行 'schtasks /Query | findstr AI_News'
删除任务：schtasks /Delete /TN AI_News_Mon /F
```

---

## 手动设置

### 方法 1：使用任务计划程序 GUI

1. 按 `Win + R`，输入 `taskschd.msc`，回车
2. 点击"创建基本任务"
3. 名称：`AI_News_Mon`
4. 触发器：每周，周一，12:30
5. 操作：启动程序
   - 程序：`E:\Program Files (x86)\Python\python.exe`
   - 参数：`scheduler/scheduler.py --run-now`
   - 起始位置：`C:\Users\lw\PyCharmMiscProject\ai_news_brief`
6. 完成

重复以上步骤创建周三和周六的任务。

---

### 方法 2：使用命令行（管理员权限）

```powershell
# 周一
schtasks /Create /TN "AI_News_Mon" /TR "\"E:\Program Files (x86)\Python\python.exe\" \"C:\Users\lw\PyCharmMiscProject\ai_news_brief\scheduler\scheduler.py\" --run-now" /SC WEEKLY /D MON /ST 12:30 /RL HIGHEST /F

# 周三
schtasks /Create /TN "AI_News_Wed" /TR "\"E:\Program Files (x86)\Python\python.exe\" \"C:\Users\lw\PyCharmMiscProject\ai_news_brief\scheduler\scheduler.py\" --run-now" /SC WEEKLY /D WED /ST 12:30 /RL HIGHEST /F

# 周六
schtasks /Create /TN "AI_News_Sat" /TR "\"E:\Program Files (x86)\Python\python.exe\" \"C:\Users\lw\PyCharmMiscProject\ai_news_brief\scheduler\scheduler.py\" --run-now" /SC WEEKLY /D SAT /ST 12:30 /RL HIGHEST /F
```

---

## 验证任务

### 查看已创建的任务
```powershell
schtasks /Query | findstr AI_News
```

### 在任务计划程序中查看
1. 打开"任务计划程序"
2. 左侧选择"任务计划程序库"
3. 查找 `AI_News_Mon`, `AI_News_Wed`, `AI_News_Sat`

---

## 运行测试

### 手动运行一次（测试模式）
```powershell
cd C:\Users\lw\PyCharmMiscProject\ai_news_brief
python main.py --run-now --test
```

### 手动运行一次（正式推送）
```powershell
cd C:\Users\lw\PyCharmMiscProject\ai_news_brief
python main.py --run-now
```

---

## 删除任务

### 删除单个任务
```powershell
schtasks /Delete /TN AI_News_Mon /F
schtasks /Delete /TN AI_News_Wed /F
schtasks /Delete /TN AI_News_Sat /F
```

### 删除所有任务
```powershell
schtasks /Delete /TN AI_News_Mon /F && schtasks /Delete /TN AI_News_Wed /F && schtasks /Delete /TN AI_News_Sat /F
```

---

## 调度时间说明

**当前配置**：每周一、三、六 **07:30** 执行

如需修改时间，编辑 `scheduler/scheduler.py`：
```python
# 修改此行的小时和分钟
trigger = CronTrigger(day_of_week="mon,wed,sat", hour="7", minute="30")
```

---

## 故障排查

### 问题 1：权限不足
**错误**：`Access is denied`
**解决**：以管理员身份运行 PowerShell

### 问题 2：Python 路径错误
**错误**：系统找不到指定的文件
**解决**：确认 Python 路径正确
```powershell
where python
```

### 问题 3：任务不执行
**检查**：
1. 任务状态是否为"就绪"
2. 查看"历史记录"选项卡
3. 检查日志文件：`logs/ai_news.log`

---

## 日志查看

运行日志位置：`logs/ai_news.log`

```powershell
# 查看最新日志
Get-Content logs/ai_news.log -Tail 50

# 实时监控日志
Get-Content logs/ai_news.log -Wait -Tail 20
```
