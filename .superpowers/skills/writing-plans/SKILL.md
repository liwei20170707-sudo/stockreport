---
name: writing-plans
description: 有规格或需求的多步骤任务，在写代码前使用。
---

# 编写实施计划

**核心原则：每个步骤是一个动作（2-5分钟）。**

## 计划文档头

```markdown
# [功能名称] 实施计划

**目标**: 一句话描述要构建什么。

**架构**: 2-3 句方案概述。

**技术栈**: 关键技术/库。

---
```

## 任务结构模板

```markdown
### Task N: [组件名称]

**文件:**
- 创建: `exact/path/to/file.py`
- 修改: `exact/path/to/existing.py:123-145`
- 测试: `tests/exact/path/to/test.py`

- [ ] **Step 1: 写失败测试**

```python
def test_specific_behavior():
    result = function(input)
    assert result == expected
```

- [ ] **Step 2: 运行测试确认失败**

运行: `pytest tests/path/test.py::test_name -v`
预期: FAIL

- [ ] **Step 3: 写最小实现**

```python
def function(input):
    return expected
```

- [ ] **Step 4: 运行测试确认通过**

运行: `pytest tests/path/test.py::test_name -v`
预期: PASS

- [ ] **Step 5: 提交**

```bash
git add tests/path/test.py src/path/file.py
git commit -m "feat: add specific feature"
```
```

## 禁止的占位符

**计划失败 — 永远不要写：**
- "TBD", "TODO", "implement later"
- "添加适当的错误处理"（无具体内容）
- "为上述写测试"（无测试代码）
- "类似 Task N"（必须重复代码）
- 无代码块的步骤描述

## 自检清单

写完计划后检查：

1. **规格覆盖** — 每个需求有对应任务
2. **占位符扫描** — 搜索并消除占位符
3. **类型一致性** — 函数名/签名在各任务间一致

---

## 保存位置

`docs/superpowers/plans/YYYY-MM-DD-<feature>-plan.md`

---

## 执行选择

计划完成后询问：

> "计划已保存。执行方式：
> 1. 子智能体驱动（推荐）— 每任务派发子智能体，两阶段审查
> 2. 内联执行 — 当前会话批量执行
> 
> 选择哪种？"