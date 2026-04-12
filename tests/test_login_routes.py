"""Tests for login routes."""
import pytest
import sys
import os
import json
import tempfile

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from flask import Flask
from flask_login import LoginManager
from web.auth import User, load_users_from_config, hash_password


def create_test_app_with_config(config_path: str):
    """Create test Flask app with custom config."""
    from web.app import create_app
    app = create_app(config_path)
    app.config['TESTING'] = True
    return app


def test_login_page_get():
    """Test login page renders on GET."""
    # Create test user config
    password_hash = hash_password('testpass')
    config = {"users": [{"id": "1", "username": "test", "password_hash": password_hash}]}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config, f)
        temp_path = f.name

    app = create_test_app_with_config(temp_path)
    client = app.test_client()

    response = client.get('/login')
    assert response.status_code == 200
    assert '登录' in response.data.decode('utf-8')

    os.unlink(temp_path)


def test_login_post_invalid_user():
    """Test login with invalid username."""
    password_hash = hash_password('testpass')
    config = {"users": [{"id": "1", "username": "test", "password_hash": password_hash}]}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config, f)
        temp_path = f.name

    app = create_test_app_with_config(temp_path)
    client = app.test_client()

    response = client.post('/login', data={
        'username': 'nonexistent',
        'password': 'wrong'
    })

    assert response.status_code == 200
    assert '用户名或密码错误' in response.data.decode('utf-8')

    os.unlink(temp_path)


def test_dashboard_requires_login():
    """Test dashboard redirects to login when not authenticated."""
    password_hash = hash_password('testpass')
    config = {"users": [{"id": "1", "username": "test", "password_hash": password_hash}]}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config, f)
        temp_path = f.name

    app = create_test_app_with_config(temp_path)
    client = app.test_client()

    response = client.get('/dashboard', follow_redirects=False)
    assert response.status_code == 302
    assert '/login' in response.location

    os.unlink(temp_path)


def test_complete_login_flow():
    """Test complete login flow: login -> dashboard -> logout."""
    password_hash = hash_password('testflow')
    config = {"users": [{"id": "1", "username": "flowuser", "password_hash": password_hash}]}

    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config, f)
        temp_path = f.name

    app = create_test_app_with_config(temp_path)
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