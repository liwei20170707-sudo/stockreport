---
name: finishing-a-development-branch
description: 实现完成、所有测试通过时使用，决定如何集成工作。
---

# 完成开发分支

## 流程

### Step 1: 验证测试

**提出选项前必须验证测试通过：**

```bash
pytest
```

**测试失败：**
```
测试失败（N 个失败）。必须修复才能继续：

[显示失败]

无法合并/PR 直到测试通过。
```

停止。不继续 Step 2。

### Step 2: 确定基础分支

```bash
git merge-base HEAD main 2>/dev/null || git merge-base HEAD master 2>/dev/null
```

### Step 3: 提出选项

```
实现完成。你想怎么做？

1. 本地合并到 <base-branch>
2. Push 并创建 Pull Request
3. 保持分支现状（稍后处理）
4. 丢弃这项工作

选择哪个？
```

### Step 4: 执行选择

#### 选项 1: 本地合并

```bash
git checkout <base-branch>
git pull
git merge <feature-branch>
pytest  # 验证合并结果
git branch -d <feature-branch>
```

然后：清理 worktree

#### 选项 2: Push 并创建 PR

```bash
git push -u origin <feature-branch>
gh pr create --title "<title>" --body "## Summary\n<要点>\n\n## Test Plan\n- [ ] <验证步骤>"
```

保留 worktree

#### 选项 3: 保持现状

报告："保持分支 <name>。Worktree 在 <path>。"

不清理 worktree

#### 选项 4: 丢弃

**先确认：**
```
这会永久删除：
- 分支 <name>
- 所有提交: <commit-list>
- Worktree 在 <path>

输入 'discard' 确认。
```

等精确确认。

确认后：
```bash
git checkout <base-branch>
git branch -D <feature-branch>
```

清理 worktree

---

## 快速参考

| 选项 | 合并 | Push | 保Worktree | 清理分支 |
|------|------|------|-----------|---------|
| 1. 本地合并 | ✓ | - | - | ✓ |
| 2. 创建PR | - | ✓ | ✓ | - |
| 3. 保持 | - | - | ✓ | - |
| 4. 丢弃 | - | - | - | ✓ (强制) |

---

## 红线 — 禁止

- 测试失败继续
- 合并未验证测试结果
- 无确认删除工作
- 未请求强制 push