#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OSS上传工具 - 定时服务版本
"""

import os
import sys
import signal
import time
import argparse
import logging
from datetime import datetime

from core.config import Config
from core.scheduler import TaskScheduler
from core import __version__


class SchedulerService:
    """定时调度服务"""
    
    def __init__(self, config_path="config.yaml"):
        """
        初始化定时调度服务
        
        Args:
            config_path: 配置文件路径
        """
        self.config_path = config_path
        self.config = Config(config_path)
        self.scheduler = None
        self.running = False
        
        # 设置日志
        self.setup_logging()
        self.logger = logging.getLogger(__name__)
        
        # 注册信号处理
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def setup_logging(self):
        """设置日志"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('scheduler.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
    
    def _signal_handler(self, signum, frame):
        """信号处理函数"""
        self.logger.info(f"收到信号 {signum}，正在停止服务...")
        self.stop()
    
    def start(self):
        """启动定时调度服务"""
        try:
            self.logger.info("=" * 60)
            self.logger.info("OSS自动上传工具 - 定时调度服务启动")
            self.logger.info(f"配置文件: {self.config_path}")
            self.logger.info(f"启动时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
            self.logger.info("=" * 60)
            
            # 验证配置
            if not self.config.validate_config():
                self.logger.error("配置验证失败，请检查OSS配置")
                return False
            
            # 检查定时任务是否启用
            schedule_config = self.config.get_schedule_config()
            if not schedule_config['enabled']:
                self.logger.error("定时任务未启用，请在配置文件中启用")
                return False
            
            self.logger.info(f"定时任务类型: {schedule_config['type']}")
            if schedule_config['type'] == 'interval':
                self.logger.info(f"执行间隔: 每 {schedule_config['interval']['hours']} 小时")
            elif schedule_config['type'] == 'cron':
                self.logger.info(f"执行时间: 每日 {schedule_config['cron']['hour']:02d}:{schedule_config['cron']['minute']:02d}")
            
            # 创建并启动调度器
            self.scheduler = TaskScheduler(self.config)
            self.scheduler.add_backup_job()
            self.scheduler.start()
            
            self.running = True
            self.logger.info("定时调度服务启动成功，等待任务执行...")
            
            # 主循环
            while self.running:
                time.sleep(1)
            
            return True
            
        except Exception as e:
            self.logger.error(f"启动定时调度服务失败: {e}")
            return False
    
    def stop(self):
        """停止定时调度服务"""
        self.logger.info("正在停止定时调度服务...")
        self.running = False
        
        if self.scheduler:
            self.scheduler.stop()
            self.scheduler = None
        
        self.logger.info("定时调度服务已停止")
    
    def status(self):
        """获取服务状态"""
        if not self.scheduler:
            return "服务未运行"
        
        jobs = self.scheduler.get_jobs()
        if not jobs:
            return "服务运行中，但没有活动任务"
        
        status_info = ["服务运行中:"]
        for job in jobs:
            next_run = job['next_run_time']
            if next_run:
                status_info.append(f"  任务 {job['id']}: 下次执行 {next_run}")
            else:
                status_info.append(f"  任务 {job['id']}: 暂停中")
        
        return "\n".join(status_info)
    
    def reload_config(self):
        """重新加载配置"""
        try:
            self.logger.info("重新加载配置...")
            self.config.load_config()
            
            if self.scheduler:
                # 重新设置定时任务
                self.scheduler.remove_job("backup_job")
                schedule_config = self.config.get_schedule_config()
                if schedule_config['enabled']:
                    self.scheduler.add_backup_job()
                    self.logger.info("定时任务配置已更新")
                else:
                    self.logger.info("定时任务已禁用")
            
            return True
            
        except Exception as e:
            self.logger.error(f"重新加载配置失败: {e}")
            return False


def install_service():
    """安装系统服务（仅支持systemd）"""
    service_content = f"""[Unit]
Description=OSS Auto Upload Scheduler
After=network.target

[Service]
Type=simple
User={os.getenv('USER', 'root')}
WorkingDirectory={os.getcwd()}
ExecStart={sys.executable} {os.path.abspath(__file__)} --start
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
    
    service_path = "/etc/systemd/system/oss-uploader.service"
    
    try:
        with open(service_path, 'w') as f:
            f.write(service_content)
        
        os.system("systemctl daemon-reload")
        os.system("systemctl enable oss-uploader.service")
        
        print(f"服务安装成功: {service_path}")
        print("使用以下命令管理服务:")
        print("  sudo systemctl start oss-uploader    # 启动服务")
        print("  sudo systemctl stop oss-uploader     # 停止服务")
        print("  sudo systemctl status oss-uploader   # 查看状态")
        print("  sudo systemctl restart oss-uploader  # 重启服务")
        
        return True
        
    except Exception as e:
        print(f"安装服务失败: {e}")
        print("请确保以root权限运行")
        return False


def uninstall_service():
    """卸载系统服务"""
    try:
        os.system("systemctl stop oss-uploader.service")
        os.system("systemctl disable oss-uploader.service")
        
        service_path = "/etc/systemd/system/oss-uploader.service"
        if os.path.exists(service_path):
            os.remove(service_path)
        
        os.system("systemctl daemon-reload")
        
        print("服务卸载成功")
        return True
        
    except Exception as e:
        print(f"卸载服务失败: {e}")
        return False


def run_once(config_path):
    """运行一次备份任务"""
    from core.scheduler import BackupTask
    
    try:
        print("执行一次性备份任务...")
        backup_task = BackupTask(config_path)
        result = backup_task.execute()
        
        if result['success']:
            print("备份任务执行成功!")
            print(f"文件名: {result['filename']}")
            print(f"OSS路径: {result['oss_key']}")
            return True
        else:
            print(f"备份任务执行失败: {result.get('error')}")
            return False
            
    except Exception as e:
        print(f"执行备份任务失败: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="OSS自动上传工具 - 定时调度服务",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s --start                   # 启动定时调度服务（前台运行）
  %(prog)s --start --daemon          # 启动定时调度服务（后台运行）
  %(prog)s --run-once                # 执行一次备份任务
  %(prog)s --install-service         # 安装系统服务
  %(prog)s --uninstall-service       # 卸载系统服务
        """
    )
    
    parser.add_argument('--config', '-c', default='config.yaml',
                       help='配置文件路径 (默认: config.yaml)')
    
    parser.add_argument('--start', action='store_true',
                       help='启动定时调度服务')
    
    parser.add_argument('--daemon', action='store_true',
                       help='后台运行模式')
    
    parser.add_argument('--run-once', action='store_true',
                       help='执行一次备份任务')
    
    parser.add_argument('--install-service', action='store_true',
                       help='安装系统服务（需要root权限）')
    
    parser.add_argument('--uninstall-service', action='store_true',
                       help='卸载系统服务（需要root权限）')
    
    parser.add_argument('--version', action='version',
                       version=f'OSS上传工具定时服务 v{__version__}')
    
    args = parser.parse_args()
    
    # 如果没有指定操作，显示帮助
    if not any([args.start, args.run_once, args.install_service, args.uninstall_service]):
        parser.print_help()
        return
    
    success = True
    
    if args.install_service:
        success = install_service() and success
    
    if args.uninstall_service:
        success = uninstall_service() and success
    
    if args.run_once:
        success = run_once(args.config) and success
    
    if args.start:
        # 检查配置文件
        if not os.path.exists(args.config):
            print(f"配置文件不存在: {args.config}")
            print("请先创建配置文件:")
            print(f"  python cli.py --init --config {args.config}")
            sys.exit(1)
        
        # 后台运行模式
        if args.daemon:
            # 简单的守护进程实现
            try:
                pid = os.fork()
                if pid > 0:
                    # 父进程退出
                    print(f"定时调度服务已在后台启动，PID: {pid}")
                    sys.exit(0)
            except OSError as e:
                print(f"创建守护进程失败: {e}")
                sys.exit(1)
            
            # 子进程继续执行
            os.setsid()
            os.chdir("/")
            os.umask(0)
            
            # 重定向标准输入输出
            with open('/dev/null', 'r') as f:
                os.dup2(f.fileno(), sys.stdin.fileno())
            
            # 标准输出和错误输出重定向到日志文件
            with open('scheduler.log', 'a') as f:
                os.dup2(f.fileno(), sys.stdout.fileno())
                os.dup2(f.fileno(), sys.stderr.fileno())
        
        # 启动服务
        service = SchedulerService(args.config)
        success = service.start() and success
    
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()