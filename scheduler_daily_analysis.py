#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
每日财报分析调度器
- 按财报发布顺序分析股池中的股票
- 每日2只（上午1只、下午1只）
- 自动发送邮件
"""

import os
import sys
import json
import time
import random
import logging
import smtplib
import subprocess
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from pathlib import Path

# 添加项目根目录到路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s [%(levelname)s] %(name)s - %(message)s'
)
logger = logging.getLogger(__name__)


class DailyAnalysisScheduler:
    """每日财报分析调度器"""
    
    def __init__(self):
        self.watchlist_path = os.path.join(os.path.dirname(__file__), 'config', 'watchlist.json')
        self.progress_path = os.path.join(os.path.dirname(__file__), 'config', 'analysis_progress.json')
        self.reports_dir = os.path.join(os.path.dirname(__file__), 'output', 'reports')
        
        # 邮件配置
        self.email_sender = os.environ.get('EMAIL_SENDER', 'david_lw2012@126.com')
        self.email_auth_code = os.environ.get('EMAIL_AUTH_CODE', '')
        self.email_receiver = 'liwei0@huawei.com'
        self.email_smtp_host = os.environ.get('EMAIL_SMTP_HOST', 'smtp.126.com')
        self.email_smtp_port = int(os.environ.get('EMAIL_SMTP_PORT', 465))
        
        # 确保目录存在
        os.makedirs(self.reports_dir, exist_ok=True)
        os.makedirs(os.path.dirname(self.progress_path), exist_ok=True)
    
    def load_watchlist(self):
        """加载股池"""
        if not os.path.exists(self.watchlist_path):
            logger.error(f"股池文件不存在: {self.watchlist_path}")
            return []
        
        with open(self.watchlist_path, 'r', encoding='utf-8') as f:
            data = json.load(f)
        
        stocks = data.get('stocks', [])
        logger.info(f"加载股池: {len(stocks)} 只股票")
        return stocks
    
    def load_progress(self):
        """加载分析进度"""
        if not os.path.exists(self.progress_path):
            return {
                'last_date': None,
                'analyzed_stocks': [],
                'pending_stocks': [],
                'report_dates': {}  # 记录每只股票的财报发布日期
            }
        
        with open(self.progress_path, 'r', encoding='utf-8') as f:
            return json.load(f)
    
    def save_progress(self, progress):
        """保存分析进度"""
        with open(self.progress_path, 'w', encoding='utf-8') as f:
            json.dump(progress, f, ensure_ascii=False, indent=2)
        logger.info(f"进度已保存: {len(progress['analyzed_stocks'])} 只已分析")
    
    def get_report_date(self, stock_code):
        """
        获取股票的2025年财报发布日期
        返回: (发布日期, 是否已发布)
        
        简化版本：假设所有股票都已发布2025年年报
        实际发布日期按股票代码排序（随机化处理）
        """
        # 简化处理：假设所有股票都已发布2025年年报
        # 实际应用中可以调用Tushare等API查询准确的发布日期
        
        # 使用股票代码的哈希值作为排序依据（保证每次运行顺序一致）
        hash_value = hash(stock_code)
        
        # 生成一个模拟的发布日期（2026年3月15日-4月30日之间）
        day_offset = abs(hash_value) % 45  # 0-44天
        report_date = datetime(2026, 3, 15) + timedelta(days=day_offset)
        
        return report_date, True
    
    def sort_stocks_by_report_date(self, stocks):
        """按财报发布日期排序股票"""
        published = []  # 已发布财报
        unpublished = []  # 未发布财报
        
        for stock in stocks:
            code = stock['code']
            report_date, is_published = self.get_report_date(code)
            
            if is_published:
                published.append({
                    **stock,
                    'report_date': report_date
                })
            else:
                unpublished.append(stock)
        
        # 按发布日期排序（早发布的排前面）
        published.sort(key=lambda x: x['report_date'])
        
        logger.info(f"已发布2025年财报: {len(published)} 只")
        logger.info(f"未发布2025年财报: {len(unpublished)} 只")
        
        return published, unpublished
    
    def analyze_stock(self, stock_code, stock_name):
        """分析单只股票（调用main.py）"""
        logger.info(f"开始分析: {stock_name} ({stock_code})")
        
        try:
            # 调用main.py进行分析
            cmd = [
                sys.executable,
                os.path.join(os.path.dirname(__file__), 'main.py'),
                stock_code,
                '--format', 'all'
            ]
            
            result = subprocess.run(
                cmd, 
                capture_output=True, 
                encoding='utf-8',
                errors='ignore',
                timeout=300
            )
            
            if result.returncode != 0:
                logger.error(f"分析失败: {result.stderr}")
                return None
            
            # 从输出中提取报告路径
            output = result.stdout
            logger.info(f"分析完成，输出长度: {len(output)}")
            
            # 查找最新生成的报告
            reports = list(Path(self.reports_dir).glob(f"{stock_code}_*.html"))
            if not reports:
                logger.error(f"未找到报告文件: {stock_code}")
                return None
            
            # 获取最新的报告
            latest_report = max(reports, key=lambda x: x.stat().st_mtime)
            html_path = str(latest_report)
            md_path = html_path.replace('.html', '.md')
            
            # 从输出中提取评分和建议
            score = 0
            conclusion = "未知"
            if output:
                for line in output.split('\n'):
                    if '综合评分' in line:
                        try:
                            score = int(line.split('综合评分')[1].split('分')[0].strip())
                        except:
                            pass
                    if '建议' in line and '★' in line:
                        try:
                            conclusion = line.split(']')[1].strip() if ']' in line else line.strip()
                        except:
                            pass
            
            logger.info(f"报告生成成功: {html_path}")
            
            return {
                'html_path': html_path,
                'md_path': md_path,
                'score': score,
                'conclusion': conclusion
            }
            
        except subprocess.TimeoutExpired:
            logger.error(f"分析超时: {stock_name} ({stock_code})")
            return None
        except Exception as e:
            logger.error(f"分析失败 {stock_name} ({stock_code}): {e}", exc_info=True)
            return None
    
    def send_email(self, stock_code, stock_name, report_paths, score, conclusion):
        """发送分析报告邮件"""
        try:
            msg = MIMEMultipart()
            msg['From'] = self.email_sender
            msg['To'] = self.email_receiver
            msg['Subject'] = f"【财报分析】{stock_name}({stock_code}) - {conclusion} {score}分"
            
            # 邮件正文
            body = f"""
<html>
<body>
<h2>📊 {stock_name} ({stock_code}) 财报分析报告</h2>
<p><strong>综合评分:</strong> {score} 分</p>
<p><strong>投资建议:</strong> {conclusion}</p>
<p><strong>分析时间:</strong> {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}</p>
<hr>
<p>详细分析报告请查看附件。</p>
<p>此邮件由A股智能财报分析师自动发送，请勿回复。</p>
</body>
</html>
"""
            msg.attach(MIMEText(body, 'html', 'utf-8'))
            
            # 添加附件
            for report_path in report_paths:
                if os.path.exists(report_path):
                    with open(report_path, 'rb') as f:
                        part = MIMEBase('application', 'octet-stream')
                        part.set_payload(f.read())
                        encoders.encode_base64(part)
                        filename = os.path.basename(report_path)
                        part.add_header(
                            'Content-Disposition',
                            f'attachment; filename= {filename}'
                        )
                        msg.attach(part)
                    logger.info(f"已添加附件: {report_path}")
            
            # 发送邮件
            with smtplib.SMTP_SSL(self.email_smtp_host, self.email_smtp_port) as server:
                server.login(self.email_sender, self.email_auth_code)
                server.send_message(msg)
            
            logger.info(f"邮件发送成功: {stock_name} -> {self.email_receiver}")
            return True
            
        except Exception as e:
            logger.error(f"邮件发送失败: {e}", exc_info=True)
            return False
    
    def run_daily_analysis(self, time_slot='morning'):
        """
        运行每日分析任务
        time_slot: 'morning' 或 'afternoon'
        """
        logger.info(f"开始执行{time_slot}分析任务")
        
        # 1. 加载股池
        stocks = self.load_watchlist()
        if not stocks:
            logger.error("股池为空，无法执行分析")
            return False
        
        # 2. 加载进度
        progress = self.load_progress()
        
        # 3. 按财报发布日期排序
        published, unpublished = self.sort_stocks_by_report_date(stocks)
        
        # 4. 获取待分析股票
        analyzed_codes = set(progress['analyzed_stocks'])
        pending_stocks = [s for s in published if s['code'] not in analyzed_codes]
        
        if not pending_stocks:
            logger.info("所有已发布财报的股票均已分析完成")
            return False
        
        # 5. 选择本次要分析的股票（按顺序取第一只）
        stock = pending_stocks[0]
        stock_code = stock['code']
        stock_name = stock['name']
        
        logger.info(f"本次分析股票: {stock_name} ({stock_code})")
        
        # 6. 执行分析
        result = self.analyze_stock(stock_code, stock_name)
        
        if result:
            # 7. 发送邮件
            self.send_email(
                stock_code, stock_name,
                [result['html_path'], result['md_path']],
                result['score'], result['conclusion']
            )
            
            # 8. 更新进度
            progress['analyzed_stocks'].append(stock_code)
            progress['last_date'] = datetime.now().strftime('%Y-%m-%d')
            self.save_progress(progress)
            
            logger.info(f"✅ {stock_name} 分析完成并已发送邮件")
            return True
        else:
            logger.error(f"❌ {stock_name} 分析失败")
            return False


def main():
    """主函数"""
    import argparse
    
    parser = argparse.ArgumentParser(description='每日财报分析调度器')
    parser.add_argument('--time-slot', choices=['morning', 'afternoon'], 
                       default='morning', help='时间槽（morning/afternoon）')
    parser.add_argument('--test', action='store_true', help='测试模式（不发送邮件）')
    
    args = parser.parse_args()
    
    scheduler = DailyAnalysisScheduler()
    
    if args.test:
        # 测试模式：只分析不发送邮件
        logger.info("测试模式：跳过邮件发送")
        original_send = scheduler.send_email
        scheduler.send_email = lambda *args, **kwargs: logger.info("测试模式：邮件已跳过")
    
    success = scheduler.run_daily_analysis(args.time_slot)
    
    if success:
        logger.info("✅ 每日分析任务执行成功")
        sys.exit(0)
    else:
        logger.error("❌ 每日分析任务执行失败")
        sys.exit(1)


if __name__ == '__main__':
    main()