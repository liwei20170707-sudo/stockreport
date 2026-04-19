"""Login and logout routes."""
from flask import Blueprint, render_template, request, redirect, url_for, flash, current_app
from flask_login import login_user, logout_user, login_required
from web.auth import get_user_by_username, DEFAULT_USERS_PATH


bp = Blueprint('login', __name__, url_prefix='')


@bp.route('/login', methods=['GET', 'POST'])
def login_page():
    """Handle login page and authentication."""
    if request.method == 'POST':
        username = request.form.get('username', '').strip()
        password = request.form.get('password', '')

        # Get config path from app config or use default
        config_path = current_app.config.get('USERS_CONFIG_PATH', DEFAULT_USERS_PATH)
        user = get_user_by_username(username, config_path)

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