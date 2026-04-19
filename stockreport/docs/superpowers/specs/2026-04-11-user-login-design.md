# 用户登录功能设计文档

**日期**: 2026-04-11

---

## 目标

为 stockreport 系统添加 Web 登录功能，保护财报分析页面，仅允许授权用户访问。

---

## 架构

使用 Flask + Flask-Login 构建 Web 登录系统：

- 新增 `web/` 目录存放 Flask Web 应用
- Session 认证，无需服务端 Session 存储
- 用户信息存储在 `config/users.json`
- 登录页面保护现有功能页面

---

## 文件结构

```
stockreport/
├── web/                      # 新增 Web 应用目录
│   ├── app.py               # Flask 应用入口
│   ├── auth.py              # 认证逻辑（Flask-Login）
│   ├── routes/              # 路由模块
│   │   ├── login.py         # 登录/登出路由
│   │   └── dashboard.py     # 财报分析主页面
│   ├── templates/           # HTML 模板
│   │   ├── login.html       # 登录页面
│   │   └── dashboard.html   # 主页面（嵌入现有报告）
│   └── static/              # CSS/JS 静态资源
│       └── style.css        # 样式
├── config/
│   └── users.json           # 用户配置文件
└── requirements.txt         # 新增 flask, flask-login
```

---

## 组件设计

### 1. 用户模型 (web/auth.py)

```python
class User(UserMixin):
    """用户模型，从 config/users.json 加载"""
    def __init__(self, user_id, username, password_hash):
        self.id = user_id
        self.username = username
        self.password_hash = password_hash
```

职责：
- 实现 Flask-Login 要求的 `UserMixin` 接口
- 提供 `get_id()`, `is_authenticated()` 等方法

### 2. 用户加载器 (web/auth.py)

```python
@login_manager.user_loader
def load_user(user_id):
    """从 users.json 加载用户"""
    users = load_users_from_config()
    return users.get(user_id)
```

### 3. 登录路由 (web/routes/login.py)

| 路由 | 方法 | 功能 |
|------|------|------|
| `/login` | GET | 显示登录页面 |
| `/login` | POST | 处理登录请求，验证用户名密码 |
| `/logout` | GET | 登出，清除 Session |

### 4. 仪表盘路由 (web/routes/dashboard.py)

| 路由 | 方法 | 功能 |
|------|------|------|
| `/` | GET | 主页，重定向到 dashboard（需登录） |
| `/dashboard` | GET | 财报分析主页面（@login_required） |
| `/analyze/<stock_code>` | POST | 分析股票，生成报告（@login_required） |

### 5. 用户配置文件 (config/users.json)

```json
{
  "users": [
    {
      "id": "1",
      "username": "admin",
      "password_hash": "pbkdf2:sha256:..."
    }
  ]
}
```

---

## 数据流

### 登录流程

```
用户提交表单
    ↓
POST /login (username, password)
    ↓
auth.py: verify_user(username, password)
    ↓
    ├─ 用户不存在 → 返回 "用户名或密码错误"
    ├─ 密码错误 → 返回 "用户名或密码错误"
    └─ 验证成功 → login_user(user)
    ↓
Session 设置，重定向到 /dashboard
```

### 访问保护流程

```
用户访问 /dashboard
    ↓
@login_required 装饰器检查
    ↓
    ├─ 未登录 → 重定向到 /login?next=/dashboard
    └─ 已登录 → 渲染 dashboard.html
```

---

## 错误处理

| 错误场景 | 处理方式 |
|----------|----------|
| 用户名不存在 | 统一提示 "用户名或密码错误"（防止枚举攻击） |
| 密码错误 | 统一提示 "用户名或密码错误" |
| users.json 不存在 | 启动时创建默认 admin 账户 |
| Session 过期 | 自动重定向到登录页 |
| 配置文件格式错误 | 启动时校验，报错退出 |

---

## 安全措施

- 密码使用 `pbkdf2:sha256` 哈希存储
- Session 使用 Flask secret_key 加密签名
- 登录表单使用 POST 方法（防止明文传输）
- 错误信息统一，防止用户名枚举
- CSRF 保护（Flask-WTF，可选）

---

## 测试策略

使用 pytest，遵循 TDD 流程：

| 测试类型 | 测试内容 |
|----------|----------|
| 单元测试 | 用户模型、密码验证函数 |
| 集成测试 | 登录/登出路由、Session 管理 |
| 功能测试 | 完整登录流程、页面保护 |
| 边界测试 | 空用户名、空密码、特殊字符 |

测试文件：
- `tests/test_auth.py` — 认证模块测试
- `tests/test_login_routes.py` — 登录路由测试
- `tests/test_user_model.py` — 用户模型测试

---

## 成功标准

完成后验证：

1. 用户可以登录成功，Session 保持
2. 错误用户名/密码返回统一错误提示
3. 未登录访问 dashboard 重定向到登录页
4. 登录后可以访问 dashboard 并使用财报分析功能
5. 登出后 Session 清除，无法访问 dashboard
6. users.json 配置文件正确加载和校验
7. 所有测试通过

---

## 依赖

新增依赖包：
- `flask>=2.0.0`
- `flask-login>=0.6.0`

---

## 风险与限制

- 用户需要手动编辑 `users.json` 添加账号（适合小团队）
- Session 存储在客户端 Cookie，有大小限制（~4KB）
- 无密码找回功能（小团队场景不需要）
- 单机部署，无分布式 Session 支持