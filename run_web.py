"""Start Flask web application."""
from web.app import app

if __name__ == '__main__':
    print("启动 A股智能财报分析师 Web 应用...")
    print("访问地址: http://localhost:5000")
    print("登录页面: http://localhost:5000/login")
    app.run(debug=True, host='0.0.0.0', port=5000)