"""Tests for authentication module."""
import pytest
import sys
import os
import json
import tempfile

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from web.auth import User, load_users_from_config, get_user_by_username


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


def test_load_users_from_nonexistent_file():
    """Test loading users when config file doesn't exist."""
    users = load_users_from_config("/nonexistent/path/users.json")
    assert users == {}


def test_get_user_by_username():
    """Test finding user by username."""
    config_content = {
        "users": [
            {"id": "1", "username": "admin", "password_hash": "hash1"},
            {"id": "2", "username": "user", "password_hash": "hash2"}
        ]
    }
    with tempfile.NamedTemporaryFile(mode='w', suffix='.json', delete=False) as f:
        json.dump(config_content, f)
        temp_path = f.name

    user = get_user_by_username("admin", temp_path)
    assert user is not None
    assert user.username == "admin"

    user = get_user_by_username("nonexistent", temp_path)
    assert user is None

    os.unlink(temp_path)