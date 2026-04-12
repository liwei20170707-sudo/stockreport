# 用户登录功能实施计划

> **For agentic workers:** REQUIRED SUB-SKILL: Use subagent-driven-development (recommended) or executing-plans to implement this plan task-by-task.

**Goal:** 为 stockreport 系统添加 Flask-Login Web 登录功能

**Architecture:** Flask + Flask-Login Session 认证，用户存储于 config/users.json

**Tech Stack:** Python 3.9+, Flask 2.0+, Flask-Login 0.6+, pytest

---

## 文件结构

```
stockreport/
├── web/                      # 新增
│   ├── __init__.py
│   ├── app.py               # Flask 入口
│   ├── auth.py              # 认证逻辑
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── login.py
│   │   └── dashboard.py
│   ├── templates/
│   │   ├── login.html
│   │   └── dashboard.html
│   └── static/
│       └── style.css
├── config/
│   └── users.json           # 用户配置
└── tests/
    ├── test_auth.py
    └── test_login_routes.py
```

---

## Task 1: 项目结构初始化

**Files:**
- Create: `web/__init__.py`
- Create: `web/routes/__init__.py`
- Modify: `requirements.txt`

- [ ] **Step 1: 创建目录结构**

```bash
mkdir -p web/routes web/templates web/static
```

- [ ] **Step 2: 创建空 __init__.py 文件**

```python
# web/__init__.py
"""Web application package for stockreport."""
```

```python
# web/routes/__init__.py
"""Route modules for web application."""
```

- [ ] **Step 3: 更新 requirements.txt**

在 requirements.txt 末尾添加：

```
flask>=2.0.0
flask-login>=0.6.0
```

- [ ] **Step 4: 安装依赖**

```bash
pip install flask flask-login
```

- [ ] **Step 5: 验证安装**

```bash
python -c "import flask; import flask_login; print('OK')"
```

Expected: `OK`

---

## Task 2: 用户模型与密码验证

**Files:**
- Create: `web/auth.py`
- Create: `tests/test_auth.py`

- [ ] **Step 1: 写失败测试 - User 模型**

```python
# tests/test_auth.py
"""Tests for authentication module."""
import pytest
from web.auth import User


def test_user_creation():
    """Test User model can be created."""
    user = User(user_id="1", username="admin", password_hash="hash123")
    assert user.id == "1"
    assert user.username == "admin"


def test_user_get_id():
    """Test User.get_id returns user_id."""
    user = User(user_id="1", username="admin", password_hash="hash123")
    assert user.get_id() == "1"


def test_user_is_authenticated():
    """Test User.is_authenticated returns True."""
    user = User(user_id="1", username="admin", password_hash="hash123")
    assert user.is_authenticated is True
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_auth.py -v
```

Expected: FAIL - `ModuleNotFoundError: No module named 'web.auth'`

- [ ] **Step 3: 实现 User 模型**

```python
# web/auth.py
"""Authentication logic for web application."""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash


class User(UserMixin):
    """User model implementing Flask-Login UserMixin."""
    
    def __init__(self, user_id: str, username: str, password_hash: str):
        self.id = user_id
        self.username = username
        self.password_hash = password_hash
    
    def get_id(self) -> str:
        """Return user ID as string for Flask-Login."""
        return self.id
    
    def verify_password(self, password: str) -> bool:
        """Verify password against stored hash."""
        return check_password_hash(self.password_hash, password)


def hash_password(password: str) -> str:
    """Generate password hash using pbkdf2:sha256."""
    return generate_password_hash(password)
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_auth.py -v
```

Expected: 3 passed

- [ ] **Step 5: 提交**

```bash
git add web/auth.py tests/test_auth.py
git commit -m "feat: add User model with password verification"
```

---

## Task 3: 用户配置文件管理

**Files:**
- Create: `config/users.json`
- Modify: `web/auth.py`
- Modify: `tests/test_auth.py`

- [ ] **Step 1: 写失败测试 - 加载用户配置**

```python
# tests/test_auth.py (追加)

import json
import tempfile
import os
from web.auth import load_users_from_config, verify_user


def test_load_users_from_config():
    """Test loading users from JSON config file."""
    # Create temp config file
    config_content = {
        "users": [
            {"id": "1", "username": "admin", "password_hash": "pbkdf2:sha256:test"}
        ]
    }
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config_content, f)
        temp_path = f.name
    
    users = load_users_from_config(temp_path)
    assert "1" in users
    assert users["1"].username == "admin"
    
    os.unlink(temp_path)


def test_verify_user_success():
    """Test user verification with correct password."""
    # First create a user with known password
    from web.auth import User, hash_password
    password_hash = hash_password("testpass")
    user = User("1", "admin", password_hash)
    
    assert user.verify_password("testpass") is True
    assert user.verify_password("wrongpass") is False
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_auth.py::test_load_users_from_config -v
```

Expected: FAIL - `NameError: name 'load_users_from_config' is not defined`

- [ ] **Step 3: 实现用户配置加载**

```python
# web/auth.py (追加)

import json
import os


DEFAULT_USERS_PATH = os.path.join(
    os.path.dirname(os.path.dirname(__file__)), 
    'config', 'users.json'
)


def load_users_from_config(config_path: str = None) -> dict:
    """Load users from JSON config file.
    
    Args:
        config_path: Path to users.json. Defaults to config/users.json.
    
    Returns:
        Dict mapping user_id to User object.
    """
    if config_path is None:
        config_path = DEFAULT_USERS_PATH
    
    if not os.path.exists(config_path):
        return {}
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)
    
    users = {}
    for user_data in config.get('users', []):
        user = User(
            user_id=user_data['id'],
            username=user_data['username'],
            password_hash=user_data['password_hash']
        )
        users[user.id] = user
    
    return users


def get_user_by_username(username: str, config_path: str = None) -> User:
    """Find user by username."""
    users = load_users_from_config(config_path)
    for user in users.values():
        if user.username == username:
            return user
    return None
```

- [ ] **Step 4: 运行测试确认通过**

```bash
pytest tests/test_auth.py -v
```

Expected: 5 passed

- [ ] **Step 5: 创建默认用户配置文件**

```json
# config/users.json
{
  "users": [
    {
      "id": "1",
      "username": "admin",
      "password_hash": "pbkdf2:sha256:260000$default$placeholder"
    }
  ],
  "_comment": "Password hash will be generated on first run"
}
```

- [ ] **Step 6: 提交**

```bash
git add web/auth.py tests/test_auth.py config/users.json
git commit -m "feat: add user config loading from JSON"
```

---

## Task 4: Flask 应用初始化

**Files:**
- Create: `web/app.py`

- [ ] **Step 1: 写 Flask 应用入口**

```python
# web/app.py
"""Flask application entry point."""
import os
from flask import Flask
from flask_login import LoginManager
from web.auth import load_users_from_config, DEFAULT_USERS_PATH


def create_app(config_path: str = None):
    """Create and configure Flask application."""
    app = Flask(__name__)
    
    # Secret key for session signing
    app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    
    # Flask-Login setup
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login.login_page'
    login_manager.login_message = '请登录后访问此页面'
    
    # User loader callback
    @login_manager.user_loader
    def load_user(user_id: str):
        users = load_users_from_config(config_path or DEFAULT_USERS_PATH)
        return users.get(user_id)
    
    # Register routes
    from web.routes import login, dashboard
    app.register_blueprint(login.bp)
    app.register_blueprint(dashboard.bp)
    
    return app


# Create default app instance
app = create_app()
```

- [ ] **Step 2: 验证应用可启动**

```bash
python -c "from web.app import app; print('Flask app created:', app.name)"
```

Expected: `Flask app created: web.app`

- [ ] **Step 3: 提交**

```bash
git add web/app.py
git commit -m "feat: add Flask app with Flask-Login setup"
```

---

## Task 5: 登录路由

**Files:**
- Create: `web/routes/login.py`
- Create: `tests/test_login_routes.py`

- [ ] **Step 1: 写失败测试 - 登录路由**

```python
# tests/test_login_routes.py
"""Tests for login routes."""
import pytest
from flask import Flask
from flask_login import LoginManager
from web.routes.login import bp as login_bp


def create_test_app():
    """Create test Flask app."""
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'test-secret'
    app.config['TESTING'] = True
    
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login.login_page'
    
    app.register_blueprint(login_bp)
    return app


def test_login_page_get():
    """Test login page renders on GET."""
    app = create_test_app()
    client = app.test_client()
    
    response = client.get('/login')
    assert response.status_code == 200
    assert '登录' in response.data.decode('utf-8')


def test_login_post_invalid_user():
    """Test login with invalid username."""
    app = create_test_app()
    client = app.test_client()
    
    response = client.post('/login', data={
        'username': 'nonexistent',
        'password': 'wrong'
    }, follow_redirects=False)
    
    assert response.status_code == 200  # Stays on login page
    assert '用户名或密码错误' in response.data.decode('utf-8')
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_login_routes.py -v
```

Expected: FAIL - 路由不存在或模板不存在

- [ ] **Step 3: 实现登录路由**

```python
# web/routes/login.py
"""Login and logout routes."""
from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_user, logout_user, login_required
from web.auth import get_user_by_username, DEFAULT_USERS_PATH


bp = Blueprint('login', __name__, url_prefix='')


@bp.route('/login', methods=['GET', 'POST'])
def login_page():
    """Handle login page and authentication."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')
        
        user = get_user_by_username(username, DEFAULT_USERS_PATH)
        
        if user is None or not user.verify_password(password):
            flash('用户名或密码错误', 'error')
            return render_template('login.html'), 200
        
        # Login success
        login_user(user)
        next_url = request.args.get('next') or url_for('dashboard.dashboard_page')
        return redirect(next_url)
    
    return render_template('login.html')


@bp.route('/logout')
@login_required
def logout():
    """Handle user logout."""
    logout_user()
    return redirect(url_for('login.login_page'))
```

- [ ] **Step 4: 创建登录页面模板**

```html
<!-- web/templates/login.html -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>登录 - A股智能财报分析师</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
    <div class="login-container">
        <h1>A股智能财报分析师</h1>
        <h2>用户登录</h2>
        
        {% with messages = get_flashed_messages(with_categories=true) %}
            {% if messages %}
                {% for category, message in messages %}
                    <div class="flash-{{ category }}">{{ message }}</div>
                {% endfor %}
            {% endif %}
        {% endwith %}
        
        <form method="POST" action="{{ url_for('login.login_page') }}">
            <div class="form-group">
                <label for="username">用户名</label>
                <input type="text" id="username" name="username" required>
            </div>
            <div class="form-group">
                <label for="password">密码</label>
                <input type="password" id="password" name="password" required>
            </div>
            <button type="submit" class="login-btn">登录</button>
        </form>
    </div>
</body>
</html>
```

- [ ] **Step 5: 创建样式文件**

```css
/* web/static/style.css */
body {
    font-family: 'Microsoft YaHei', sans-serif;
    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
    min-height: 100vh;
    display: flex;
    justify-content: center;
    align-items: center;
}

.login-container {
    background: white;
    padding: 40px;
    border-radius: 10px;
    box-shadow: 0 10px 40px rgba(0,0,0,0.2);
    width: 350px;
}

.login-container h1 {
    color: #333;
    margin-bottom: 10px;
    font-size: 24px;
}

.login-container h2 {
    color: #666;
    margin-bottom: 30px;
    font-size: 18px;
}

.form-group {
    margin-bottom: 20px;
}

.form-group label {
    display: block;
    color: #333;
    margin-bottom: 8px;
}

.form-group input {
    width: 100%;
    padding: 12px;
    border: 1px solid #ddd;
    border-radius: 5px;
    font-size: 14px;
}

.login-btn {
    width: 100%;
    padding: 12px;
    background: #667eea;
    color: white;
    border: none;
    border-radius: 5px;
    font-size: 16px;
    cursor: pointer;
}

.login-btn:hover {
    background: #764ba2;
}

.flash-error {
    background: #ffe6e6;
    color: #d63031;
    padding: 10px;
    border-radius: 5px;
    margin-bottom: 20px;
}
```

- [ ] **Step 6: 运行测试确认通过**

```bash
pytest tests/test_login_routes.py -v
```

Expected: 2 passed

- [ ] **Step 7: 提交**

```bash
git add web/routes/login.py web/templates/login.html web/static/style.css tests/test_login_routes.py
git commit -m "feat: add login route and login page template"
```

---

## Task 6: Dashboard 路由与页面保护

**Files:**
- Create: `web/routes/dashboard.py`

- [ ] **Step 1: 写失败测试 - Dashboard 页面保护**

```python
# tests/test_login_routes.py (追加)

from flask_login import current_user


def test_dashboard_requires_login():
    """Test dashboard redirects to login when not authenticated."""
    app = create_test_app()
    client = app.test_client()
    
    response = client.get('/dashboard', follow_redirects=False)
    assert response.status_code == 302  # Redirect
    assert '/login' in response.location


def test_dashboard_accessible_after_login():
    """Test dashboard accessible after successful login."""
    from web.auth import User, hash_password
    import tempfile
    import json
    import os
    
    # Create temp users config
    password_hash = hash_password('testpass')
    config = {"users": [{"id": "1", "username": "test", "password_hash": password_hash}]}
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config, f)
        temp_path = f.name
    
    # Create app with temp config
    from web.app import create_app
    app = create_app(temp_path)
    app.config['TESTING'] = True
    client = app.test_client()
    
    # Login first
    client.post('/login', data={'username': 'test', 'password': 'testpass'})
    
    # Access dashboard
    response = client.get('/dashboard')
    assert response.status_code == 200
    
    os.unlink(temp_path)
```

- [ ] **Step 2: 运行测试确认失败**

```bash
pytest tests/test_login_routes.py::test_dashboard_requires_login -v
```

Expected: FAIL - 路由不存在

- [ ] **Step 3: 实现 Dashboard 路由**

```python
# web/routes/dashboard.py
"""Dashboard routes with login protection."""
from flask import Blueprint, render_template
from flask_login import login_required


bp = Blueprint('dashboard', __name__, url_prefix='')


@bp.route('/')
def index():
    """Root redirects to dashboard."""
    return render_template('dashboard.html')


@bp.route('/dashboard')
@login_required
def dashboard_page():
    """Main dashboard page - requires login."""
    return render_template('dashboard.html')
```

- [ ] **Step 4: 创建 Dashboard 模板**

```html
<!-- web/templates/dashboard.html -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>Dashboard - A股智能财报分析师</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
    <nav class="navbar">
        <span class="nav-title">A股智能财报分析师</span>
        <span class="nav-user">用户: {{ current_user.username }}</span>
        <a href="{{ url_for('login.logout') }}" class="nav-logout">登出</a>
    </nav>
    
    <div class="dashboard-container">
        <h1>财报分析 Dashboard</h1>
        <p>欢迎使用A股智能财报分析系统。</p>
        <p>功能开发中...</p>
    </div>
</body>
</html>
```

- [ ] **Step 5: 更新样式添加 Dashboard 样式**

```css
/* web/static/style.css (追加) */

.navbar {
    background: #333;
    padding: 15px 30px;
    display: flex;
    justify-content: space-between;
    align-items: center;
}

.nav-title {
    color: white;
    font-size: 18px;
}

.nav-user {
    color: #ddd;
}

.nav-logout {
    color: #667eea;
    text-decoration: none;
}

.dashboard-container {
    padding: 40px;
    max-width: 1200px;
    margin: 0 auto;
}

.dashboard-container h1 {
    color: #333;
    margin-bottom: 20px;
}
```

- [ ] **Step 6: 运行测试确认通过**

```bash
pytest tests/test_login_routes.py -v
```

Expected: 4 passed

- [ ] **Step 7: 提交**

```bash
git add web/routes/dashboard.py web/templates/dashboard.html web/static/style.css tests/test_login_routes.py
git commit -m "feat: add dashboard route with login protection"
```

---

## Task 7: 集成现有财报分析功能

**Files:**
- Modify: `web/routes/dashboard.py`
- Modify: `web/templates/dashboard.html`

- [ ] **Step 1: 在 Dashboard 添加股票分析表单**

```html
<!-- web/templates/dashboard.html (更新) -->
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <title>Dashboard - A股智能财报分析师</title>
    <link rel="stylesheet" href="{{ url_for('static', filename='style.css') }}">
</head>
<body>
    <nav class="navbar">
        <span class="nav-title">A股智能财报分析师</span>
        <span class="nav-user">用户: {{ current_user.username }}</span>
        <a href="{{ url_for('login.logout') }}" class="nav-logout">登出</a>
    </nav>
    
    <div class="dashboard-container">
        <h1>财报分析 Dashboard</h1>
        
        <div class="analyze-form">
            <h2>股票分析</h2>
            <form method="POST" action="{{ url_for('dashboard.analyze_stock') }}">
                <div class="form-group">
                    <label for="stock_code">股票代码</label>
                    <input type="text" id="stock_code" name="stock_code" 
                           placeholder="例如: 600519" required>
                </div>
                <button type="submit" class="analyze-btn">开始分析</button>
            </form>
        </div>
        
        {% if result %}
        <div class="result-area">
            <h2>分析结果</h2>
            <pre>{{ result }}</pre>
        </div>
        {% endif %}
    </div>
</body>
</html>
```

- [ ] **Step 2: 实现股票分析路由**

```python
# web/routes/dashboard.py (更新)

import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from flask import Blueprint, render_template, request
from flask_login import login_required
from main import main as analyze_main


bp = Blueprint('dashboard', __name__, url_prefix='')


@bp.route('/')
def index():
    """Root redirects to dashboard."""
    return render_template('dashboard.html')


@bp.route('/dashboard')
@login_required
def dashboard_page():
    """Main dashboard page - requires login."""
    return render_template('dashboard.html')


@bp.route('/analyze', methods=['POST'])
@login_required
def analyze_stock():
    """Analyze stock and return results."""
    stock_code = request.form.get('stock_code', '').strip()
    
    if not stock_code:
        return render_template('dashboard.html', result="请输入股票代码")
    
    try:
        # Call existing analysis function
        # Note: This is a placeholder - actual integration depends on main.py structure
        result = f"分析股票 {stock_code}...\n功能集成待实现"
    except Exception as e:
        result = f"分析失败: {str(e)}"
    
    return render_template('dashboard.html', result=result)
```

- [ ] **Step 3: 更新样式添加分析表单样式**

```css
/* web/static/style.css (追加) */

.analyze-form {
    background: white;
    padding: 30px;
    border-radius: 10px;
    box-shadow: 0 5px 20px rgba(0,0,0,0.1);
    margin-bottom: 30px;
}

.analyze-form h2 {
    color: #333;
    margin-bottom: 20px;
}

.analyze-btn {
    padding: 12px 30px;
    background: #667eea;
    color: white;
    border: none;
    border-radius: 5px;
    font-size: 16px;
    cursor: pointer;
}

.analyze-btn:hover {
    background: #764ba2;
}

.result-area {
    background: #f5f5f5;
    padding: 20px;
    border-radius: 10px;
}

.result-area pre {
    white-space: pre-wrap;
    font-family: 'Consolas', monospace;
}
```

- [ ] **Step 4: 手动验证集成**

```bash
cd stockreport
python -c "from web.app import app; app.run(debug=True)"
```

浏览器访问 http://localhost:5000/login 测试登录和 Dashboard。

- [ ] **Step 5: 提交**

```bash
git add web/routes/dashboard.py web/templates/dashboard.html web/static/style.css
git commit -m "feat: integrate stock analysis form in dashboard"
```

---

## Task 8: 创建启动脚本

**Files:**
- Create: `run_web.py`

- [ ] **Step 1: 创建 Web 应用启动脚本**

```python
# run_web.py
"""Start Flask web application."""
from web.app import app

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
```

- [ ] **Step 2: 验证启动脚本**

```bash
python run_web.py
```

Expected: Flask development server starts

- [ ] **Step 3: 提交**

```bash
git add run_web.py
git commit -m "feat: add web application startup script"
```

---

## Task 9: 完整测试验证

**Files:**
- Modify: `tests/test_auth.py`
- Modify: `tests/test_login_routes.py`

- [ ] **Step 1: 添加完整登录流程测试**

```python
# tests/test_login_routes.py (追加)

def test_complete_login_flow():
    """Test complete login flow: login -> dashboard -> logout."""
    from web.auth import hash_password
    import tempfile
    import json
    import os
    
    # Create test user config
    password_hash = hash_password('testflow')
    config = {"users": [{"id": "1", "username": "flowuser", "password_hash": password_hash}]}
    
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config, f)
        temp_path = f.name
    
    from web.app import create_app
    app = create_app(temp_path)
    app.config['TESTING'] = True
    client = app.test_client()
    
    # Step 1: Access dashboard without login - should redirect
    response = client.get('/dashboard', follow_redirects=False)
    assert response.status_code == 302
    
    # Step 2: Login
    response = client.post('/login', data={
        'username': 'flowuser',
        'password': 'testflow'
    }, follow_redirects=True)
    assert response.status_code == 200
    assert 'Dashboard' in response.data.decode('utf-8')
    
    # Step 3: Access dashboard after login - should succeed
    response = client.get('/dashboard')
    assert response.status_code == 200
    
    # Step 4: Logout
    response = client.get('/logout', follow_redirects=True)
    assert response.status_code == 200
    assert '登录' in response.data.decode('utf-8')
    
    # Step 5: Access dashboard after logout - should redirect
    response = client.get('/dashboard', follow_redirects=False)
    assert response.status_code == 302
    
    os.unlink(temp_path)
```

- [ ] **Step 2: 运行所有测试**

```bash
pytest tests/test_auth.py tests/test_login_routes.py -v
```

Expected: All tests pass

- [ ] **Step 3: 提交**

```bash
git add tests/test_auth.py tests/test_login_routes.py
git commit -m "test: add complete login flow test"
```

---

## 完成验证清单

全部任务完成后验证：

- [ ] 运行 `pytest tests/` 全部通过
- [ ] 运行 `python run_web.py` 服务正常启动
- [ ] 浏览器访问 `/login` 可以登录
- [ ] 登录后可以访问 `/dashboard`
- [ ] 未登录访问 `/dashboard` 重定向到登录页
- [ ] 登出后无法访问 `/dashboard`

---

## 执行选择

计划完成。执行方式：

1. **子智能体驱动（推荐）** — 每任务派发子智能体，两阶段审查
2. **内联执行** — 当前会话批量执行

选择哪种？