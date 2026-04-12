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

    # Users config path (for login route to use)
    app.config['USERS_CONFIG_PATH'] = config_path or DEFAULT_USERS_PATH

    # Flask-Login setup
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'login.login_page'
    login_manager.login_message = '请登录后访问此页面'

    # User loader callback
    @login_manager.user_loader
    def load_user(user_id: str):
        users = load_users_from_config(app.config['USERS_CONFIG_PATH'])
        return users.get(user_id)

    # Register routes (will be added in Task 5-6)
    try:
        from web.routes import login, dashboard
        app.register_blueprint(login.bp)
        app.register_blueprint(dashboard.bp)
    except ImportError:
        pass  # Routes not yet created

    return app


# Create default app instance
app = create_app()