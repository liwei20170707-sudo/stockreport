#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""
每日财报分析调度器（v5.2.1 - 进度追踪优化 + 执行日志增强 + 频率配置修复）
- 按财报发布顺序分析股池中的股票
- 每日4只（上午2只、下午2只）- 根据股池规模动态调整
- 自动发送邮件
- 使用数据库记录分析历史，解决进度追踪不准确问题
- 启用详细日志记录，执行过程可追溯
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

# 导入分析历史记录模块
from data.analysis_history import record_analysis, get_analyzed_stocks, sync_progress_file

# 导入日志配置模块
from config.logging_config import setup_logging, log_execution_result

# 导入股池管理增强模块
from data.watchlist_manager_enhanced import (
    prioritize_stocks,
    generate_watchlist_analysis_plan,
    adjust_analysis_frequency,
)

# 加载 .env 文件（必须在导入其他模块之前）
_env_file = os.path.join(os.path.dirname(__file__), '.env')
if os.path.exists(_env_file):
    with open(_env_file, encoding='utf-8') as _f:
        for _line in _f:
            _line = _line.strip()
            if _line and not _line.startswith('#') and '=' in _line:
                _k, _v = _line.split('=', 1)
                os.environ.setdefault(_k.strip(), _v.strip())

# 配置日志（使用新的日志配置模块）
setup_logging(verbose=False)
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
    
    def analyze_stock(self, stock_code, stock_name, execution_mode='scheduled'):
        """分析单只股票（调用main.py）并记录分析历史"""
        logger.info(f"开始分析: {stock_name} ({stock_code}) - {execution_mode}模式")
        
        start_time = time.time()
        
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
            
            duration = time.time() - start_time
            
            if result.returncode != 0:
                logger.error(f"分析失败: {result.stderr}")
                
                # 记录执行结果到日志
                log_execution_result(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    success=False,
                    duration=duration,
                    execution_mode=execution_mode,
                    error_message=result.stderr[:500] if result.stderr else "Unknown error"
                )
                
                # 记录失败的分析历史
                record_analysis(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    execution_mode=execution_mode,
                    duration=duration,
                    success=False,
                    error_message=result.stderr[:500] if result.stderr else "Unknown error"
                )
                
                return None
            
            # 从输出中提取报告路径
            output = result.stdout
            logger.info(f"分析完成，输出长度: {len(output)}")
            
            # 查找最新生成的报告
            reports = list(Path(self.reports_dir).glob(f"{stock_code}_*.html"))
            if not reports:
                logger.error(f"未找到报告文件: {stock_code}")
                
                # 记录失败的分析历史
                record_analysis(
                    stock_code=stock_code,
                    stock_name=stock_name,
                    execution_mode=execution_mode,
                    duration=duration,
                    success=False,
                    error_message="Report file not found"
                )
                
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
            
            # 记录执行结果到日志
            log_execution_result(
                stock_code=stock_code,
                stock_name=stock_name,
                success=True,
                duration=duration,
                score=score,
                conclusion=conclusion,
                execution_mode=execution_mode
            )
            
            # 记录成功的分析历史
            record_analysis(
                stock_code=stock_code,
                stock_name=stock_name,
                report_path=html_path,
                md_path=md_path,
                score=score,
                conclusion=conclusion,
                execution_mode=execution_mode,
                duration=duration,
                success=True
            )
            
            return {
                'html_path': html_path,
                'md_path': md_path,
                'score': score,
                'conclusion': conclusion,
                'duration': duration
            }
            
        except subprocess.TimeoutExpired:
            duration = time.time() - start_time
            logger.error(f"分析超时: {stock_name} ({stock_code})")
            
            # 记录超时的分析历史
            record_analysis(
                stock_code=stock_code,
                stock_name=stock_name,
                execution_mode=execution_mode,
                duration=duration,
                success=False,
                error_message="Analysis timeout (300s)"
            )
            
            return None
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"分析失败 {stock_name} ({stock_code}): {e}", exc_info=True)
            
            # 记录异常的分析历史
            record_analysis(
                stock_code=stock_code,
                stock_name=stock_name,
                execution_mode=execution_mode,
                duration=duration,
                success=False,
                error_message=str(e)[:500]
            )
            
            return None
    
    def send_email(self, stock_code, stock_name, report_paths, score, conclusion):
        """发送分析报告邮件（已弃用，使用 mailer.send_report 代替）"""
        from output.mailer import send_report
        return send_report(report_paths[0], stock_name, stock_code)
    
    def run_daily_analysis(self, time_slot='morning'):
        """
        运行每日分析任务（v5.2.1 - 每日4只，上午2只，下午2只）
        time_slot: 'morning' 或 'afternoon'
        """
        logger.info(f"开始执行{time_slot}分析任务")
        
        # 1. 加载股池
        stocks = self.load_watchlist()
        if not stocks:
            logger.error("股池为空，无法执行分析")
            return False
        
        # 2. 从数据库获取已分析股票列表
        analyzed_codes = set(get_analyzed_stocks())
        logger.info(f"数据库记录已分析: {len(analyzed_codes)} 只股票")
        
        # 3. 按优先级排序股池
        sorted_stocks = prioritize_stocks(stocks)
        logger.info(f"按优先级排序股池: 前10只 -> {[s['name'] for s in sorted_stocks[:10]]}")
        
        # 4. 按财报发布日期排序
        from data.watchlist_manager_enhanced import track_earnings_release_dates, sort_by_earnings_release_date
        earnings_calendar = track_earnings_release_dates(sorted_stocks)
        published_stocks = sort_by_earnings_release_date(sorted_stocks, earnings_calendar)
        
        # 5. 获取待分析股票
        pending_stocks = [s for s in published_stocks if s['code'] not in analyzed_codes]
        
        if not pending_stocks:
            logger.info("所有已发布财报的股票均已分析完成")
            
            # 同步进度文件
            sync_progress_file(self.progress_path)
            return False
        
        # 6. 动态调整分析频率（根据股池规模）
        # 注意：应传入股池总数而非待分析数，确保大股池触发高频配置
        frequency_config = adjust_analysis_frequency(len(stocks))
        logger.info(f"分析频率配置: 每日 {frequency_config['daily_total']} 只")
        
        # 7. 选择本次要分析的股票（根据time_slot选择数量）
        stocks_to_analyze = []
        if time_slot == 'morning':
            # 上午：分析 morning 数量的股票
            count = frequency_config.get('morning', 2)
            stocks_to_analyze = pending_stocks[:count]
        else:
            # 下午：分析 afternoon 数量的股票
            count = frequency_config.get('afternoon', 2)
            stocks_to_analyze = pending_stocks[frequency_config.get('morning', 2):frequency_config.get('morning', 2)+count]
        
        logger.info(f"本次{time_slot}分析: {len(stocks_to_analyze)} 只股票")
        for i, stock in enumerate(stocks_to_analyze, 1):
            logger.info(f"  {i}. {stock['name']} ({stock['code']})")
        
        # 8. 执行分析（标记为定时执行）
        success_count = 0
        failed_count = 0
        
        for stock in stocks_to_analyze:
            stock_code = stock['code']
            stock_name = stock['name']
            
            result = self.analyze_stock(stock_code, stock_name, execution_mode='scheduled')
            
            if result:
                success_count += 1
                
                # 发送邮件（使用 mailer 模块）
                from output.mailer import send_report
                send_result = send_report(
                    result['html_path'],
                    stock_name,
                    stock_code
                )
                if send_result:
                    logger.info(f"邮件发送成功: {stock_name} -> {self.email_receiver}")
                else:
                    logger.warning(f"邮件发送失败: {stock_name}")
            else:
                failed_count += 1
                logger.error(f"❌ {stock_name} 分析失败")
        
        # 9. 同步进度文件（从数据库）
        sync_result = sync_progress_file(self.progress_path)
        logger.info(f"进度已同步: {sync_result['total_analyzed']} 只股票")
        
        # 10. 汇总结果
        total_count = len(stocks_to_analyze)
        logger.info(f"{time_slot}分析完成: 成功 {success_count}/{total_count}, 失败 {failed_count}/{total_count}")
        
        if success_count > 0:
            logger.info(f"✅ {time_slot}分析任务执行成功")
            return True
        else:
            logger.error(f"❌ {time_slot}分析任务执行失败")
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