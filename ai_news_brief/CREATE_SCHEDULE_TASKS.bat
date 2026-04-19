@echo off
echo ========================================
echo AI 新闻简报定时任务创建脚本
echo ========================================
echo.
echo 正在创建定时任务...
echo.

REM 周一
schtasks /Create /TN "AI_News_Mon" /TR "\"E:\Program Files (x86)\Python\python.exe\" \"C:\Users\lw\PyCharmMiscProject\ai_news_brief\scheduler\scheduler.py\" --run-now" /SC WEEKLY /D MON /ST 07:30 /RL HIGHEST /F
if %errorlevel% == 0 (
    echo [OK] AI_News_Mon 创建成功（周一 07:30）
) else (
    echo [ERROR] AI_News_Mon 创建失败
)

REM 周三
schtasks /Create /TN "AI_News_Wed" /TR "\"E:\Program Files (x86)\Python\python.exe\" \"C:\Users\lw\PyCharmMiscProject\ai_news_brief\scheduler\scheduler.py\" --run-now" /SC WEEKLY /D WED /ST 07:30 /RL HIGHEST /F
if %errorlevel% == 0 (
    echo [OK] AI_News_Wed 创建成功（周三 07:30）
) else (
    echo [ERROR] AI_News_Wed 创建失败
)

REM 周六
schtasks /Create /TN "AI_News_Sat" /TR "\"E:\Program Files (x86)\Python\python.exe\" \"C:\Users\lw\PyCharmMiscProject\ai_news_brief\scheduler\scheduler.py\" --run-now" /SC WEEKLY /D SAT /ST 07:30 /RL HIGHEST /F
if %errorlevel% == 0 (
    echo [OK] AI_News_Sat 创建成功（周六 07:30）
) else (
    echo [ERROR] AI_News_Sat 创建失败
)

echo.
echo ========================================
echo 完成！
echo ========================================
echo.
echo 查看任务：schtasks /Query | findstr AI_News
echo 删除任务：schtasks /Delete /TN AI_News_Mon /F
echo.
pause
