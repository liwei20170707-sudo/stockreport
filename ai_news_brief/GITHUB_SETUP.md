# GitHub 推送指南

## 前提条件

- 已安装 Git
- 已创建 GitHub 账号
- 已创建 GitHub 仓库（公开或私有）

---

## 方式 1：使用 HTTPS（推荐）

### 1. 创建 GitHub 仓库

访问 https://github.com/new 创建新仓库，仓库名建议为：
- `ai-news-brief`
- `ai-news-daily`
- `llm-news-digest`

**不要勾选** "Initialize this repository with a README"（因为我们已经有代码了）

### 2. 添加远程仓库

```bash
cd C:\Users\lw\PyCharmMiscProject\ai_news_brief

# 添加远程仓库（替换为你的仓库地址）
git remote add origin https://github.com/YOUR_USERNAME/ai-news-brief.git

# 验证
git remote -v
```

### 3. 推送到 GitHub

```bash
# 推送主分支
git push -u origin master

# 或者如果使用 main 作为默认分支
git branch -M main
git push -u origin main
```

### 4. 输入凭证

- **Username**：你的 GitHub 用户名
- **Password**：GitHub Personal Access Token（不是密码）

**获取 Token**：
1. 访问 https://github.com/settings/tokens
2. Generate new token (classic)
3. 勾选 `repo` 权限
4. 生成并复制 Token

---

## 方式 2：使用 SSH

### 1. 生成 SSH Key

```bash
# 生成 SSH key
ssh-keygen -t ed25519 -C "your_email@example.com"

# 查看公钥
cat ~/.ssh/id_ed25519.pub
```

### 2. 添加 SSH Key 到 GitHub

1. 复制公钥内容
2. 访问 https://github.com/settings/keys
3. New SSH key
4. 粘贴公钥内容

### 3. 添加远程仓库

```bash
cd C:\Users\lw\PyCharmMiscProject\ai_news_brief

# 添加 SSH 远程仓库
git remote add origin git@github.com:YOUR_USERNAME/ai-news-brief.git

# 验证
git remote -v
```

### 4. 推送

```bash
git push -u origin master
```

---

## 推送后验证

### 1. 访问 GitHub 仓库

打开 https://github.com/YOUR_USERNAME/ai-news-brief

### 2. 检查文件

确认以下文件已上传：
- ✅ main.py
- ✅ config/
- ✅ data/
- ✅ fetchers/
- ✅ processors/
- ✅ output/
- ✅ scheduler/
- ✅ tests/
- ✅ README.md
- ✅ PROJECT_COMPLETION_REPORT.md
- ✅ requirements.txt
- ✅ LICENSE

### 3. 检查提交历史

应该看到 14 次提交：
```
5056106 docs: 添加项目完成情况报告和更新 README
9552ebc feat: 添加定时任务批处理脚本
ddb10e9 feat: 优化数据源并修复定时任务编码问题
1473458 feat: 完成首次测试运行
a9aa142 fix: 修复 feedparser timeout 问题和 lxml 版本
f63b369 feat: 调度层和主入口
8f491f7 feat: 输出层（邮件/钉钉/格式化）
4b42dbc feat: 数据处理层（去重/过滤/排序/摘要/简报/监控）
0237641 feat: RSS 和 Web Scraping 抓取器
7e0d6b6 feat: SQLite 数据库管理
1d97adc feat: 数据源配置文件
3e7d66c feat: 配置模块
30486e5 feat: 初始化项目基础结构
23e7796 Initial commit: .gitignore
```

---

## 常见问题

### Q1: 推送失败 - Permission denied

**错误**：`remote: Permission denied (publickey).`

**解决**：
- HTTPS 方式：确认使用了 Personal Access Token 而不是密码
- SSH 方式：确认 SSH key 已添加到 GitHub

### Q2: 推送失败 - Authentication failed

**错误**：`Authentication failed`

**解决**：
1. 清除缓存的凭证
   ```bash
   git credential-manager uninstall
   git credential-manager install
   ```
2. 重新推送

### Q3: 仓库已存在文件冲突

**错误**：`failed to push some refs`

**解决**：
```bash
# 拉取远程更改
git pull origin master --allow-unrelated-histories

# 解决冲突（如有）

# 再次推送
git push origin master
```

---

## 后续同步

### 本地修改后推送到 GitHub

```bash
# 查看更改
git status

# 添加更改
git add -A

# 提交
git commit -m "feat: 添加新功能"

# 推送
git push origin master
```

### 从 GitHub 拉取更新

```bash
git pull origin master
```

---

## 推荐项目描述

**Name**: AI News Brief  
**Description**:  AI 大模型/智能体新闻简报系统 | 每周 3 次自动推送精选新闻 | RSS + Scraping + AI 摘要

**Topics**:
- ai-news
- news-aggregator
- rss-reader
- web-scraping
- automation
- python
- apscheduler

---

## 完成检查

- [ ] 创建 GitHub 仓库
- [ ] 添加远程仓库
- [ ] 推送到 GitHub
- [ ] 验证文件完整
- [ ] 验证提交历史
- [ ] 更新 README 添加 GitHub 链接

---

**指南版本**：v1.0  
**最后更新**：2026-04-19
