#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
一键部署到阿里云服务器
"""

import os
import sys
import subprocess
import paramiko
from pathlib import Path


class AliyunDeployer:
    """阿里云部署器"""
    
    def __init__(self, host, username='root', key_file=None, password=None):
        """
        初始化部署器
        
        Args:
            host: 服务器IP
            username: 用户名（默认root）
            key_file: SSH私钥文件路径
            password: SSH密码
        """
        self.host = host
        self.username = username
        self.key_file = key_file
        self.password = password
        self.ssh = None
        self.sftp = None
        
        # 项目路径
        self.local_project = Path(__file__).parent
        self.remote_project = '/opt/stockreport'
    
    def connect(self):
        """连接服务器"""
        print(f"正在连接服务器 {self.host}...")
        
        self.ssh = paramiko.SSHClient()
        self.ssh.set_missing_host_key_policy(paramiko.AutoAddPolicy())
        
        try:
            if self.key_file:
                self.ssh.connect(self.host, username=self.username, key_filename=self.key_file)
            else:
                self.ssh.connect(self.host, username=self.username, password=self.password)
            
            self.sftp = self.ssh.open_sftp()
            print("✅ 服务器连接成功")
            return True
        except Exception as e:
            print(f"❌ 连接失败: {e}")
            return False
    
    def disconnect(self):
        """断开连接"""
        if self.sftp:
            self.sftp.close()
        if self.ssh:
            self.ssh.close()
        print("已断开服务器连接")
    
    def execute_command(self, command):
        """执行远程命令"""
        print(f"执行命令: {command}")
        stdin, stdout, stderr = self.ssh.exec_command(command)
        
        exit_code = stdout.channel.recv_exit_status()
        output = stdout.read().decode('utf-8')
        error = stderr.read().decode('utf-8')
        
        if exit_code != 0:
            print(f"❌ 命令执行失败: {error}")
            return False
        
        print(f"✅ 命令执行成功")
        if output:
            print(output)
        return True
    
    def upload_file(self, local_path, remote_path):
        """上传文件"""
        try:
            # 确保远程目录存在
            remote_dir = os.path.dirname(remote_path)
            try:
                self.sftp.stat(remote_dir)
            except:
                self.execute_command(f"mkdir -p {remote_dir}")
            
            self.sftp.put(local_path, remote_path)
            print(f"✅ 上传成功: {local_path} -> {remote_path}")
            return True
        except Exception as e:
            print(f"❌ 上传失败: {e}")
            return False
    
    def upload_directory(self, local_dir, remote_dir, exclude=None):
        """上传目录"""
        if exclude is None:
            exclude = ['.git', '__pycache__', '*.pyc', '.env', 'output/reports']
        
        print(f"正在上传目录: {local_dir} -> {remote_dir}")
        
        # 创建远程目录
        self.execute_command(f"mkdir -p {remote_dir}")
        
        # 遍历本地目录
        local_path = Path(local_dir)
        uploaded_count = 0
        
        for item in local_path.rglob('*'):
            if item.is_file():
                # 检查是否在排除列表
                relative_path = item.relative_to(local_path)
                should_exclude = False
                
                for pattern in exclude:
                    if pattern.startswith('*'):
                        if item.name.endswith(pattern[1:]):
                            should_exclude = True
                            break
                    elif pattern in str(relative_path):
                        should_exclude = True
                        break
                
                if should_exclude:
                    continue
                
                # 上传文件
                remote_file = f"{remote_dir}/{relative_path}"
                if self.upload_file(str(item), remote_file):
                    uploaded_count += 1
        
        print(f"✅ 共上传 {uploaded_count} 个文件")
        return uploaded_count
    
    def setup_environment(self):
        """配置服务器环境"""
        print("\n=== 配置服务器环境 ===")
        
        commands = [
            "apt update",
            "apt install -y python3.11 python3.11-venv python3.11-dev git",
            f"mkdir -p {self.remote_project}",
            f"python3.11 -m venv {self.remote_project}/venv",
        ]
        
        for cmd in commands:
            if not self.execute_command(cmd):
                return False
        
        return True
    
    def install_dependencies(self):
        """安装项目依赖"""
        print("\n=== 安装项目依赖 ===")
        
        cmd = f"source {self.remote_project}/venv/bin/activate && pip install --upgrade pip && pip install -r {self.remote_project}/requirements.txt"
        return self.execute_command(cmd)
    
    def create_env_file(self, api_key, email_auth_code):
        """创建环境变量文件"""
        print("\n=== 创建环境变量文件 ===")
        
        env_content = f"""# AI配置
DASHSCOPE_API_KEY={api_key}

# 邮件配置
EMAIL_SENDER=david_lw2012@126.com
EMAIL_AUTH_CODE={email_auth_code}
EMAIL_SMTP_HOST=smtp.126.com
EMAIL_SMTP_PORT=465
"""
        
        # 写入本地临时文件
        temp_file = '/tmp/stockreport_env'
        with open(temp_file, 'w') as f:
            f.write(env_content)
        
        # 上传到服务器
        result = self.upload_file(temp_file, f"{self.remote_project}/.env")
        
        # 删除临时文件
        os.remove(temp_file)
        
        return result
    
    def setup_cron(self):
        """配置定时任务"""
        print("\n=== 配置定时任务 ===")
        
        # 创建启动脚本
        script_content = f"""#!/bin/bash
source {self.remote_project}/venv/bin/activate
cd {self.remote_project}
python scheduler_daily_analysis.py --time-slot $1
echo "$(date): 分析完成" >> /var/log/stockreport.log
"""
        
        # 写入临时文件
        temp_file = '/tmp/run_analysis.sh'
        with open(temp_file, 'w') as f:
            f.write(script_content)
        
        # 上传脚本
        self.upload_file(temp_file, f"{self.remote_project}/run_analysis.sh")
        os.remove(temp_file)
        
        # 设置权限
        self.execute_command(f"chmod +x {self.remote_project}/run_analysis.sh")
        
        # 添加Cron任务
        cron_content = f"""# StockReport定时任务
35 7 * * * {self.remote_project}/run_analysis.sh morning >> /var/log/stockreport_morning.log 2>&1
57 13 * * * {self.remote_project}/run_analysis.sh afternoon >> /var/log/stockreport_afternoon.log 2>&1
"""
        
        # 写入临时文件
        temp_file = '/tmp/stockreport_cron'
        with open(temp_file, 'w') as f:
            f.write(cron_content)
        
        # 上传并安装Cron
        self.upload_file(temp_file, '/tmp/stockreport_cron')
        os.remove(temp_file)
        
        # 安装Cron任务
        self.execute_command("crontab /tmp/stockreport_cron")
        
        return True
    
    def deploy(self, api_key, email_auth_code):
        """完整部署流程"""
        print("=" * 60)
        print("开始部署 StockReport 到阿里云服务器")
        print("=" * 60)
        
        # 1. 连接服务器
        if not self.connect():
            return False
        
        try:
            # 2. 配置环境
            if not self.setup_environment():
                return False
            
            # 3. 上传项目文件
            print("\n=== 上传项目文件 ===")
            if not self.upload_directory(self.local_project, self.remote_project):
                return False
            
            # 4. 安装依赖
            if not self.install_dependencies():
                return False
            
            # 5. 创建环境变量
            if not self.create_env_file(api_key, email_auth_code):
                return False
            
            # 6. 配置定时任务
            if not self.setup_cron():
                return False
            
            print("\n" + "=" * 60)
            print("✅ 部署完成！")
            print("=" * 60)
            print(f"项目路径: {self.remote_project}")
            print("定时任务: 每天 7:35 和 13:57 自动分析")
            print("日志路径: /var/log/stockreport*.log")
            print("\n测试命令:")
            print(f"  ssh root@{self.host}")
            print(f"  source {self.remote_project}/venv/bin/activate")
            print(f"  cd {self.remote_project}")
            print("  python scheduler_daily_analysis.py --time-slot morning --test")
            
            return True
            
        finally:
            self.disconnect()


def main():
    """主函数"""
    import getpass
    
    print("=" * 60)
    print("StockReport 阿里云一键部署工具")
    print("=" * 60)
    print()
    
    # 获取服务器信息
    host = input("请输入服务器IP: ").strip()
    if not host:
        print("❌ 服务器IP不能为空")
        return
    
    print("\n选择认证方式:")
    print("1. SSH密码")
    print("2. SSH私钥")
    auth_choice = input("请选择 (1/2): ").strip()
    
    key_file = None
    password = None
    
    if auth_choice == '1':
        password = getpass.getpass("请输入SSH密码: ")
    elif auth_choice == '2':
        key_file = input("请输入私钥文件路径: ").strip()
    else:
        print("❌ 无效选择")
        return
    
    # 获取API配置
    print("\n=== 配置信息 ===")
    api_key = input("请输入阿里云百炼API Key: ").strip()
    email_auth_code = getpass.getpass("请输入邮箱授权码: ")
    
    if not api_key or not email_auth_code:
        print("❌ 配置信息不能为空")
        return
    
    # 确认部署
    print("\n即将部署到服务器，是否继续？")
    confirm = input("确认部署 (yes/no): ").strip().lower()
    
    if confirm != 'yes':
        print("已取消部署")
        return
    
    # 开始部署
    deployer = AliyunDeployer(host, 'root', key_file, password)
    deployer.deploy(api_key, email_auth_code)


if __name__ == '__main__':
    main()