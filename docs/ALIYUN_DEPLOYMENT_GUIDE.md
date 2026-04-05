# 阿里云服务器部署指南

## 一、服务器准备

### 1.1 购买阿里云ECS服务器

| 配置项 | 推荐配置 | 说明 |
|--------|---------|------|
| **实例规格** | ecs.t6-c1m1.large（1核1G） | 最低配置即可，成本低 |
| **操作系统** | Ubuntu 22.04 LTS | 稳定性好，社区支持强 |
| **地域** | 华东1（杭州） | 国内访问快 |
| **带宽** | 1Mbps | 够用 |
| **存储** | 40GB高效云盘 | 足够 |

**预估成本**：约 50-80 元/月

### 1.2 连接服务器

```bash
# Windows使用PowerShell
ssh root@你的服务器IP

# 或使用阿里云控制台远程连接
```

---

## 二、环境配置

### 2.1 更新系统

```bash
apt update && apt upgrade -y
```

### 2.2 安装Python 3.11

```bash
# 安装依赖
apt install -y software-properties-common

# 添加Python PPA
add-apt-repository ppa:deadsnakes/ppa -y

# 安装Python 3.11
apt install -y python3.11 python3.11-venv python3.11-dev

# 创建虚拟环境
python3.11 -m venv /opt/stockreport/venv

# 激活虚拟环境
source /opt/stockreport/venv/bin/activate
```

### 2.3 安装项目依赖

```bash
# 创建项目目录
mkdir -p /opt/stockreport
cd /opt/stockreport

# 上传项目文件（从本地上传）
# 方式1：使用scp（在本地Windows PowerShell执行）
# scp -r C:\Users\lw\PyCharmMiscProject\stockreport\* root@你的服务器IP:/opt/stockreport/

# 方式2：使用Git（推荐）
apt install -y git
git clone https://github.com/liwei20170707-sudo/stockreport.git .

# 安装依赖
pip install -r requirements.txt
```

### 2.4 配置环境变量

```bash
# 创建.env文件
cat > /opt/stockreport/.env << 'EOF'
# AI配置
DASHSCOPE_API_KEY=your_api_key_here

# 邮件配置
EMAIL_SENDER=david_lw2012@126.com
EMAIL_AUTH_CODE=your_auth_code_here
EMAIL_SMTP_HOST=smtp.126.com
EMAIL_SMTP_PORT=465
EOF

# 设置权限
chmod 600 /opt/stockreport/.env
```

---

## 三、项目配置

### 3.1 创建启动脚本

```bash
cat > /opt/stockreport/run_analysis.sh << 'EOF'
#!/bin/bash
# 每日财报分析启动脚本

# 激活虚拟环境
source /opt/stockreport/venv/bin/activate

# 切换到项目目录
cd /opt/stockreport

# 执行分析
python scheduler_daily_analysis.py --time-slot $1

# 记录日志
echo "$(date): 分析完成" >> /var/log/stockreport.log
EOF

# 添加执行权限
chmod +x /opt/stockreport/run_analysis.sh
```

### 3.2 测试运行

```bash
# 测试模式（不发送邮件）
cd /opt/stockreport
source venv/bin/activate
python scheduler_daily_analysis.py --time-slot morning --test
```

---

## 四、配置定时任务（Cron）

### 4.1 编辑Cron配置

```bash
crontab -e
```

### 4.2 添加定时任务

```bash
# 每日财报分析定时任务
# 上午分析：7:30-8:00随机（这里设置为7:35）
35 7 * * * /opt/stockreport/run_analysis.sh morning >> /var/log/stockreport_morning.log 2>&1

# 下午分析：13:30-14:00随机（这里设置为13:57）
57 13 * * * /opt/stockreport/run_analysis.sh afternoon >> /var/log/stockreport_afternoon.log 2>&1
```

### 4.3 保存并验证

```bash
# 查看定时任务
crontab -l

# 查看Cron服务状态
systemctl status cron
```

---

## 五、日志管理

### 5.1 创建日志目录

```bash
mkdir -p /var/log/stockreport
chmod 755 /var/log/stockreport
```

### 5.2 配置日志轮转

```bash
cat > /etc/logrotate.d/stockreport << 'EOF'
/var/log/stockreport/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0644 root root
}
EOF
```

---

## 六、监控与告警

### 6.1 创建健康检查脚本

```bash
cat > /opt/stockreport/health_check.sh << 'EOF'
#!/bin/bash
# 健康检查脚本

LOG_FILE="/var/log/stockreport/stockreport.log"
ALERT_EMAIL="liwei0@huawei.com"

# 检查最近24小时是否有分析记录
if ! grep -q "$(date +%Y-%m-%d)" "$LOG_FILE" 2>/dev/null; then
    echo "警告：今日未执行分析任务" | mail -s "StockReport告警" $ALERT_EMAIL
fi
EOF

chmod +x /opt/stockreport/health_check.sh
```

### 6.2 添加健康检查定时任务

```bash
# 每天晚上22:00检查
0 22 * * * /opt/stockreport/health_check.sh
```

---

## 七、安全配置

### 7.1 防火墙设置

```bash
# 允许SSH
ufw allow 22/tcp

# 启用防火墙
ufw enable
```

### 7.2 定期备份

```bash
# 创建备份脚本
cat > /opt/stockreport/backup.sh << 'EOF'
#!/bin/bash
# 备份脚本

BACKUP_DIR="/opt/stockreport/backups"
DATE=$(date +%Y%m%d)

mkdir -p $BACKUP_DIR

# 备份进度文件和配置
tar -czf $BACKUP_DIR/stockreport_$DATE.tar.gz \
    /opt/stockreport/config/analysis_progress.json \
    /opt/stockreport/.env

# 删除30天前的备份
find $BACKUP_DIR -name "*.tar.gz" -mtime +30 -delete
EOF

chmod +x /opt/stockreport/backup.sh

# 每天凌晨3点备份
0 3 * * * /opt/stockreport/backup.sh
```

---

## 八、项目上传（从本地Windows）

### 方式1：使用SCP上传

```powershell
# 在本地Windows PowerShell执行
$SERVER_IP = "你的服务器IP"

# 上传整个项目
scp -r C:\Users\lw\PyCharmMiscProject\stockreport\* root@$SERVER_IP:/opt/stockreport/

# 上传.env文件（需要手动创建）
scp C:\Users\lw\PyCharmMiscProject\stockreport\.env root@$SERVER_IP:/opt/stockreport/
```

### 方式2：使用Git（推荐）

```bash
# 在服务器上执行
cd /opt/stockreport
git clone https://github.com/liwei20170707-sudo/stockreport.git .

# 后续更新
git pull origin main
```

---

## 九、验证部署

### 9.1 手动测试

```bash
# 激活虚拟环境
source /opt/stockreport/venv/bin/activate

# 切换目录
cd /opt/stockreport

# 测试运行（不发送邮件）
python scheduler_daily_analysis.py --time-slot morning --test

# 正式运行（发送邮件）
python scheduler_daily_analysis.py --time-slot morning
```

### 9.2 检查日志

```bash
# 查看分析日志
tail -f /var/log/stockreport/stockreport.log

# 查看Cron日志
tail -f /var/log/syslog | grep CRON
```

### 9.3 检查报告

```bash
# 查看生成的报告
ls -lh /opt/stockreport/output/reports/

# 查看进度
cat /opt/stockreport/config/analysis_progress.json
```

---

## 十、常见问题

### Q1: Cron任务不执行？

```bash
# 检查Cron服务
systemctl status cron

# 检查脚本权限
ls -l /opt/stockreport/run_analysis.sh

# 检查环境变量
# 在crontab中添加环境变量
crontab -e
# 在文件开头添加：
SHELL=/bin/bash
PATH=/opt/stockreport/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin
```

### Q2: 邮件发送失败？

```bash
# 安装mailutils
apt install -y mailutils

# 测试邮件发送
echo "测试邮件" | mail -s "测试" liwei0@huawei.com
```

### Q3: Python依赖问题？

```bash
# 重新安装依赖
source /opt/stockreport/venv/bin/activate
pip install --upgrade pip
pip install -r requirements.txt
```

---

## 十一、成本估算

| 项目 | 费用 |
|------|------|
| 阿里云ECS（1核1G） | 50-80 元/月 |
| 域名（可选） | 10-50 元/年 |
| SSL证书（可选） | 免费 |
| **总计** | **约 50-80 元/月** |

---

## 十二、一键部署脚本

创建自动化部署脚本：

```bash
cat > /opt/deploy_stockreport.sh << 'EOF'
#!/bin/bash
# 一键部署脚本

set -e

echo "=== 开始部署StockReport ==="

# 1. 更新系统
apt update && apt upgrade -y

# 2. 安装依赖
apt install -y python3.11 python3.11-venv python3.11-dev git

# 3. 创建项目目录
mkdir -p /opt/stockreport
cd /opt/stockreport

# 4. 克隆项目
if [ ! -d ".git" ]; then
    git clone https://github.com/liwei20170707-sudo/stockreport.git .
fi

# 5. 创建虚拟环境
python3.11 -m venv venv
source venv/bin/activate

# 6. 安装依赖
pip install --upgrade pip
pip install -r requirements.txt

# 7. 创建必要目录
mkdir -p output/reports config logs

# 8. 设置权限
chmod +x run_analysis.sh

echo "=== 部署完成 ==="
echo "请手动配置 .env 文件"
echo "然后运行: crontab -e 添加定时任务"
EOF

chmod +x /opt/deploy_stockreport.sh
```

---

**部署完成后，系统将24小时自动运行，无需本地电脑开机！** 🚀