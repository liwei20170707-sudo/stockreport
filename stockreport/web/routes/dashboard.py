"""Dashboard routes with login protection."""
import sys
import os

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))

from flask import Blueprint, render_template, request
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