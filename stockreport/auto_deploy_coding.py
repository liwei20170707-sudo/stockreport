#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
阿里云Coding一键部署脚本

使用方法：
1. 安装依赖：pip install requests
2. 运行脚本：python auto_deploy_coding.py
3. 按提示输入API密钥
4. 等待自动部署完成
"""

import os
import sys
import json
import time
import requests
from pathlib import Path


class CodingAutoDeployer:
    """Coding自动部署器"""
    
    def __init__(self):
        self.api_base = "https://e.coding.net/open-api"
        self.headers = {}
        self.project_name = "stockreport"
        self.repo_url = "https://github.com/liwei20170707-sudo/stockreport.git"
        
    def set_api_token(self, token):
        """设置API Token"""
        self.headers = {
            "Authorization": f"token {token}",
            "Content-Type": "application/json"
        }
        
    def create_project(self):
        """创建项目"""
        print("\n📦 步骤1: 创建项目...")
        
        url = f"{self.api_base}/api/projects"
        data = {
            "name": self.project_name,
            "description": "A股智能财报分析师",
            "visibility": "private",
            "import_from": self.repo_url
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=data)
            
            if response.status_code == 201:
                project = response.json()
                print(f"✅ 项目创建成功: {project.get('name')}")
                return project.get('id')
            elif response.status_code == 409:
                print("⚠️ 项目已存在，跳过创建")
                # 获取已存在的项目ID
                projects = self.list_projects()
                for p in projects:
                    if p.get('name') == self.project_name:
                        return p.get('id')
                return None
            else:
                print(f"❌ 创建失败: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ 请求失败: {e}")
            return None
    
    def list_projects(self):
        """列出所有项目"""
        url = f"{self.api_base}/api/projects"
        try:
            response = requests.get(url, headers=self.headers)
            if response.status_code == 200:
                return response.json().get('data', [])
        except:
            pass
        return []
    
    def create_function(self, project_id, func_name, handler, cron_expr):
        """创建云函数"""
        print(f"\n⚡ 步骤: 创建云函数 {func_name}...")
        
        url = f"{self.api_base}/api/projects/{project_id}/functions"
        data = {
            "name": func_name,
            "runtime": "python3.9",
            "handler": handler,
            "memory": 512,
            "timeout": 300,
            "code_source": "git",
            "git_url": self.repo_url,
            "triggers": [
                {
                    "type": "timer",
                    "name": f"{func_name}-trigger",
                    "cron": cron_expr,
                    "enable": True
                }
            ]
        }
        
        try:
            response = requests.post(url, headers=self.headers, json=data)
            
            if response.status_code in [200, 201]:
                func = response.json()
                print(f"✅ 函数创建成功: {func_name}")
                return func.get('id')
            elif response.status_code == 409:
                print(f"⚠️ 函数已存在: {func_name}")
                return None
            else:
                print(f"❌ 创建失败: {response.text}")
                return None
                
        except Exception as e:
            print(f"❌ 请求失败: {e}")
            return None
    
    def set_env_vars(self, project_id, func_name, env_vars):
        """设置环境变量"""
        print(f"\n🔧 步骤: 配置环境变量...")
        
        url = f"{self.api_base}/api/projects/{project_id}/functions/{func_name}/env"
        
        try:
            response = requests.put(url, headers=self.headers, json={"envs": env_vars})
            
            if response.status_code == 200:
                print(f"✅ 环境变量配置成功")
                return True
            else:
                print(f"❌ 配置失败: {response.text}")
                return False
                
        except Exception as e:
            print(f"❌ 请求失败: {e}")
            return False
    
    def deploy(self, api_token, dashscope_key, email_auth_code):
        """执行完整部署"""
        print("=" * 60)
        print("🚀 开始自动部署到阿里云Coding")
        print("=" * 60)
        
        # 设置API Token
        self.set_api_token(api_token)
        
        # 1. 创建项目
        project_id = self.create_project()
        if not project_id:
            print("❌ 项目创建失败，部署终止")
            return False
        
        # 等待项目初始化
        print("⏳ 等待项目初始化...")
        time.sleep(5)
        
        # 2. 创建上午分析函数
        morning_func_id = self.create_function(
            project_id,
            "stockreport-morning",
            "index.morning_handler",
            "0 35 23 * * * *"  # UTC 23:35 = 北京 07:35
        )
        
        # 3. 创建下午分析函数
        afternoon_func_id = self.create_function(
            project_id,
            "stockreport-afternoon",
            "index.afternoon_handler",
            "0 57 5 * * * *"  # UTC 05:57 = 北京 13:57
        )
        
        # 4. 配置环境变量
        env_vars = [
            {"key": "DASHSCOPE_API_KEY", "value": dashscope_key},
            {"key": "EMAIL_SENDER", "value": "david_lw2012@126.com"},
            {"key": "EMAIL_AUTH_CODE", "value": email_auth_code},
            {"key": "EMAIL_SMTP_HOST", "value": "smtp.126.com"},
            {"key": "EMAIL_SMTP_PORT", "value": "465"}
        ]
        
        if morning_func_id:
            self.set_env_vars(project_id, "stockreport-morning", env_vars)
        
        if afternoon_func_id:
            self.set_env_vars(project_id, "stockreport-afternoon", env_vars)
        
        print("\n" + "=" * 60)
        print("✅ 部署完成！")
        print("=" * 60)
        print(f"项目ID: {project_id}")
        print(f"上午函数: stockreport-morning (每天 07:35)")
        print(f"下午函数: stockreport-afternoon (每天 13:57)")
        print("\n访问项目: https://e.coding.net/你的团队/stockreport")
        
        return True


def get_env_values():
    """从本地.env文件读取配置"""
    env_path = Path(__file__).parent / ".env"
    
    if not env_path.exists():
        return None, None
    
    dashscope_key = None
    email_auth_code = None
    
    with open(env_path, 'r', encoding='utf-8') as f:
        for line in f:
            line = line.strip()
            if line.startswith('DASHSCOPE_API_KEY='):
                dashscope_key = line.split('=', 1)[1]
            elif line.startswith('EMAIL_AUTH_CODE='):
                email_auth_code = line.split('=', 1)[1]
    
    return dashscope_key, email_auth_code


def main():
    """主函数"""
    print("=" * 60)
    print("阿里云Coding一键部署工具")
    print("=" * 60)
    print()
    
    # 读取本地配置
    dashscope_key, email_auth_code = get_env_values()
    
    if not dashscope_key or not email_auth_code:
        print("❌ 未找到本地配置文件，请手动输入")
        dashscope_key = input("请输入阿里云百炼API Key: ").strip()
        email_auth_code = input("请输入126邮箱授权码: ").strip()
    
    # 获取Coding API Token
    print("\n📝 需要Coding API Token")
    print("获取方式：")
    print("1. 登录 https://coding.net/")
    print("2. 点击右上角头像 → 个人设置 → 访问令牌")
    print("3. 创建新令牌，勾选所有权限")
    print("4. 复制生成的Token")
    print()
    
    api_token = input("请输入Coding API Token: ").strip()
    
    if not api_token:
        print("❌ API Token不能为空")
        return
    
    # 确认部署
    print("\n" + "=" * 60)
    print("即将执行以下操作：")
    print("1. 创建项目 stockreport")
    print("2. 创建云函数 stockreport-morning (每天07:35)")
    print("3. 创建云函数 stockreport-afternoon (每天13:57)")
    print("4. 配置环境变量")
    print("=" * 60)
    
    confirm = input("\n确认部署？(yes/no): ").strip().lower()
    if confirm != 'yes':
        print("已取消部署")
        return
    
    # 执行部署
    deployer = CodingAutoDeployer()
    deployer.deploy(api_token, dashscope_key, email_auth_code)


if __name__ == '__main__':
    main()