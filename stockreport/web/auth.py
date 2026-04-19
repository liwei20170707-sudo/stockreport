"""Authentication logic for web application."""
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
import json
import os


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