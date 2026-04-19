# Superpowers 定制版工作流配置

> 基于 obra/superpowers 项目定制，继承其核心理念：设计先行、TDD、系统化调试、验证优先。

---

## 核心理念

```
设计先行 → 计划拆解 → TDD实现 → 双重审查 → 验证完成
```

**四大铁律：**

1. **无设计不编码** — 任何任务必须先设计、获批准，才能写代码
2. **无测试不实现** — 先写失败测试，看它失败，才能写代码
3. **无根因不修复** — 必须找到根因，才能提出修复方案
4. **无验证不宣称** — 必须运行验证命令并确认输出，才能声称完成

---

## 工作流触发规则

以下情况**必须**触发对应技能：

| 场景 | 触发技能 |
|------|---------|
| 用户提出新功能/修改需求 | `brainstorming` |
| 设计获批准，准备实施 | `writing-plans` |
| 开始实现任务 | `test-driven-development` |
| 遇到 bug/错误/异常行为 | `systematic-debugging` |
| 任务完成准备提交 | `verification-before-completion` |
| 所有任务完成 | `finishing-a-development-branch` |

---

## 禁止行为

**永远不要：**
- 直接跳进写代码（必须先设计）
- 先写代码后补测试（删除重来）
- 猜测性修复 bug（必须找根因）
- 声称完成但未运行验证（必须跑命令看输出）
- 提交未审查的代码
- 在 main/master 分支直接开发

---

## 项目配置

### 技术栈
- **语言**: Python
- **测试**: pytest
- **虚拟环境**: .venv (已存在)

### 工作目录约定
- **设计文档**: `docs/superpowers/specs/YYYY-MM-DD-<topic>-design.md`
- **实施计划**: `docs/superpowers/plans/YYYY-MM-DD-<feature>-plan.md`
- **Worktree 目录**: `.worktrees/` (如使用 git worktree)

### 常用命令
```bash
# 运行测试
pytest

# 激活虚拟环境 (Windows)
.venv\Scripts\activate

# 安装依赖
pip install -r requirements.txt
```

---

## 技能文件位置

所有技能定义在 `.superpowers/skills/` 目录：

- `brainstorming/SKILL.md` — 设计头脑风暴
- `writing-plans/SKILL.md` — 编写实施计划
- `test-driven-development/SKILL.md` — TDD 流程
- `systematic-debugging/SKILL.md` — 系统化调试
- `verification-before-completion/SKILL.md` — 完成前验证
- `requesting-code-review/SKILL.md` — 代码审查
- `finishing-a-development-branch/SKILL.md` — 完成分支

---

## 如果你是 AI 助手

**停止。阅读这条：**

在执行任何开发任务前，你必须：

1. **检查是否需要设计** — 新功能/修改行为 = 先用 brainstorming
2. **检查是否需要计划** — 多步骤任务 = 先用 writing-plans
3. **检查是否需要 TDD** — 写代码 = 先写测试
4. **检查是否需要调试流程** — bug/错误 = 先用 systematic-debugging
5. **检查是否需要验证** — 完成前 = 运行验证命令

**跳过任何步骤 = 失败，不是效率。**