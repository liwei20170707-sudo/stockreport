---
name: requesting-code-review
description: 完成任务、实现主要功能、或合并前使用，验证工作满足要求。
---

# 请求代码审查

**核心原则：早审查、勤审查。**

---

##何时请求

**必须：**
- 子智能体开发中每个任务后
- 完成主要功能后
- 合并到 main 前

**可选但有价值：**
- 卡住时（新视角）
- 重构前（基线检查）
- 修复复杂 bug 后

---

## 如何请求

### 1. 获取 git SHAs

```bash
BASE_SHA=$(git rev-parse HEAD~1)  # 或 origin/main
HEAD_SHA=$(git rev-parse HEAD)
```

### 2. 分派审查子智能体

使用 Agent 工具，提供：
- 实现了什么
- 计划/要求
- BASE_SHA 和 HEAD_SHA
- 简要描述

### 3. 处理反馈

- **Critical** — 立即修复
- **Important** — 继续前修复
- **Minor** — 记录稍后处理
- **审查者错误** — 带理由反驳

---

## 审查模板

```markdown
## 审查请求

**实现内容**: {WHAT_WAS_IMPLEMENTED}
**计划/要求**: {PLAN_OR_REQUIREMENTS}
**提交范围**: {BASE_SHA} → {HEAD_SHA}
**简要描述**: {DESCRIPTION}

请审查以下方面：
1. 符合计划要求？
2. 代码质量？
3. 测试覆盖？
4. 有过度实现？
5. 有遗漏功能？
```

---

## 红线 — 禁止

- 以"简单"为由跳过审查
- 忽略 Critical 问题
- 带未修复 Important 问题继续
- 反驳有效技术反馈

---

## 子智能体开发集成

审查时机：
- 每个任务后
- 问题叠加前捕获
- 继续下任务前修复