#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
定时任务管理模块

这个模块负责管理OSS上传工具的定时任务功能，主要包括：
- 定时任务的创建、启动、停止和管理
- 支持间隔时间和Cron表达式两种定时模式
- 任务执行监控和状态管理
- 自动备份任务的调度和执行
- 任务失败处理和错误恢复

技术实现：
1. 使用APScheduler作为任务调度框架
2. BackgroundScheduler在后台线程中执行任务
3. 支持IntervalTrigger（间隔触发）和CronTrigger（定时触发）
4. 任务监听器监控执行状态和错误处理
5. 配置热重载和任务动态更新

定时模式：
- Interval模式：按固定时间间隔执行（如每6小时执行一次）
- Cron模式：按指定时间点执行（如每日凌晨2点执行）

主要特性：
- 任务执行状态监控
- 失败重试和错误恢复
- 配置动态更新
- 手动执行支持
- 完整的日志记录
"""

import os
import logging
from datetime import datetime
from typing import Optional, Callable, Dict, Any
from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.interval import IntervalTrigger
from apscheduler.triggers.cron import CronTrigger
from apscheduler.events import EVENT_JOB_EXECUTED, EVENT_JOB_ERROR

from .config import Config
from .packager import Packager
from .uploader import OSSUploader


class TaskScheduler:
    """
    定时任务调度器类
    
    负责管理和调度OSS自动上传的定时任务。
    支持多种触发方式和完整的任务生命周期管理。
    
    主要功能：
    - 创建和管理定时任务
    - 监控任务执行状态
    - 处理任务执行错误
    - 支持任务的启动、停止、暂停、恢复
    - 配置更新和任务重载
    """
    
    def __init__(self, config: Config):
        """
        初始化定时任务调度器
        
        创建后台调度器实例，设置任务监听器用于监控任务执行状态。
        调度器在后台线程中运行，不会阻塞主程序。
        
        Args:
            config: 配置管理器实例，用于获取定时任务相关配置
            
        Note:
            - 调度器初始化后处于停止状态，需要调用start()方法启动
            - 任务监听器会自动记录任务执行成功/失败的日志
        """
        self.config = config  # 保存配置管理器引用
        
        # 创建后台调度器，使用后台线程执行任务
        self.scheduler = BackgroundScheduler()
        
        # 创建日志记录器
        self.logger = logging.getLogger(__name__)
        
        # GUI日志回调函数（可选）
        self.gui_logger = None
        
        # 添加任务监听器，监控任务执行状态
        # EVENT_JOB_EXECUTED: 任务执行成功事件
        # EVENT_JOB_ERROR: 任务执行失败事件
        self.scheduler.add_listener(self._job_listener, EVENT_JOB_EXECUTED | EVENT_JOB_ERROR)
    
    def set_gui_logger(self, gui_logger_callback):
        """
        设置GUI日志回调函数
        
        Args:
            gui_logger_callback: GUI日志函数，接收字符串参数
        """
        self.gui_logger = gui_logger_callback
        self.logger.info("GUI日志回调已设置")
    
    def _log_to_gui(self, message):
        """
        发送日志到GUI（如果设置了回调）
        
        Args:
            message: 日志消息
        """
        if self.gui_logger:
            try:
                self.gui_logger(f"[定时任务] {message}")
            except Exception as e:
                # 避免GUI日志错误影响定时任务执行
                self.logger.error(f"GUI日志回调失败: {e}")
    
    def _job_listener(self, event):
        """
        任务执行监听器
        
        监听任务执行事件，记录执行结果和错误信息。
        当任务执行成功或失败时会自动调用此方法。
        
        Args:
            event: APScheduler任务事件对象，包含任务执行信息
                  - event.job_id: 任务ID
                  - event.exception: 异常信息（如果任务失败）
                  - event.retval: 任务返回值（如果任务成功）
        """
        if event.exception:
            # 任务执行失败，记录错误信息
            error_msg = f"定时任务执行失败: {event.exception}"
            self.logger.error(error_msg)
            self._log_to_gui(f"❌ {error_msg}")
        else:
            # 任务执行成功，记录成功信息
            success_msg = f"定时任务执行成功: {event.job_id}"
            self.logger.info(success_msg)
            self._log_to_gui(f"✅ {success_msg}")
    
    def add_backup_job(self, job_id: str = "backup_job"):
        """
        添加自动备份任务到调度器
        
        根据配置文件中的定时设置创建备份任务。
        支持间隔时间和Cron表达式两种触发方式。
        
        Args:
            job_id: 任务唯一标识符，默认为"backup_job"
                   如果已存在同名任务，会被替换
            
        Raises:
            ValueError: 当配置的定时任务类型不支持时抛出
            
        Note:
            - 如果定时任务未启用，方法会直接返回而不添加任务
            - 任务添加后不会立即执行，需要等待下一个触发时间
            - 使用replace_existing=True确保不会重复添加相同任务
        """
        # 获取定时任务配置
        schedule_config = self.config.get_schedule_config()
        
        # 检查定时任务是否启用
        if not schedule_config['enabled']:
            self.logger.info("定时任务未启用")
            return
        
        try:
            # 根据配置选择合适的触发器
            if schedule_config['type'] == 'interval':
                # 间隔时间触发器：按固定时间间隔执行
                interval_config = schedule_config['interval']
                
                # 过滤掉空值和0值的配置
                filtered_config = {k: v for k, v in interval_config.items() 
                                 if v is not None and v > 0}
                
                if not filtered_config:
                    # 如果没有有效的间隔配置，使用默认值
                    filtered_config = {'minutes': 30}
                    self.logger.warning("间隔配置无效，使用默认值：30分钟")
                
                self.logger.info(f"创建间隔触发器，配置: {filtered_config}")
                trigger = IntervalTrigger(**filtered_config)
                
            elif schedule_config['type'] == 'cron':
                # 优先使用cron_expression（标准Cron表达式）
                if 'cron_expression' in schedule_config and schedule_config['cron_expression']:
                    cron_expr = schedule_config['cron_expression']
                    self.logger.info(f"使用Cron表达式: {cron_expr}")
                    
                    # 解析Cron表达式 "秒 分 时 日 月 周"
                    try:
                        parts = cron_expr.split()
                        if len(parts) == 6:
                            trigger = CronTrigger(
                                second=parts[0],
                                minute=parts[1], 
                                hour=parts[2],
                                day=parts[3],
                                month=parts[4],
                                day_of_week=parts[5]
                            )
                        else:
                            raise ValueError(f"Cron表达式格式错误，需要6个字段: {cron_expr}")
                    except Exception as e:
                        self.logger.error(f"解析Cron表达式失败: {e}")
                        raise ValueError(f"无效的Cron表达式: {cron_expr}")
                        
                else:
                    # 使用传统的cron配置方式
                    cron_config = schedule_config['cron']
                    
                    # 过滤掉None值的配置
                    filtered_cron = {k: v for k, v in cron_config.items() if v is not None}
                    
                    self.logger.info(f"使用Cron配置: {filtered_cron}")
                    trigger = CronTrigger(**filtered_cron)
                    
            else:
                # 不支持的触发器类型
                raise ValueError(f"不支持的定时任务类型: {schedule_config['type']}")
            
            # 添加任务到调度器
            self.scheduler.add_job(
                func=self._backup_task,          # 任务执行函数
                trigger=trigger,                 # 触发器
                id=job_id,                      # 任务ID
                name="自动备份任务",              # 任务名称（用于显示）
                replace_existing=True           # 如果已存在同名任务则替换
            )
            
            # 记录任务添加成功的日志
            self.logger.info(f"添加定时任务成功: {job_id}")
            self.logger.info(f"任务类型: {schedule_config['type']}")
            self.logger.info(f"任务配置: {schedule_config}")
            
            # 获取下次执行时间（需要在调度器启动后才能获取）
            try:
                job = self.scheduler.get_job(job_id)
                if job and hasattr(job, 'next_run_time') and job.next_run_time:
                    self.logger.info(f"下次执行时间: {job.next_run_time}")
                else:
                    self.logger.info("下次执行时间: 调度器启动后确定")
            except Exception as e:
                self.logger.debug(f"获取下次执行时间失败: {e}")
            
        except Exception as e:
            self.logger.error(f"添加定时任务失败: {e}")
            raise
    
    def _backup_task(self):
        """备份任务执行函数"""
        try:
            start_msg = "开始执行定时备份任务"
            self.logger.info(start_msg)
            self._log_to_gui(start_msg)
            
            # 获取配置
            paths_config = self.config.get_paths_config()
            compress_config = self.config.get_compress_config()
            oss_config = self.config.get_oss_config()
            
            # 创建打包器
            packager = Packager(exclude_patterns=compress_config['exclude_patterns'])
            
            # 生成文件名
            filename = packager.generate_filename("auto_backup")
            
            # 打包阶段
            pack_msg = f"开始打包目录: {paths_config['source_dir']}"
            self.logger.info(pack_msg)
            self._log_to_gui(pack_msg)
            
            zip_path = packager.compress_directory(
                source_dir=paths_config['source_dir'],
                output_dir=paths_config['output_dir'],
                filename=filename
            )
            
            pack_complete_msg = f"打包完成: {filename}"
            self.logger.info(pack_complete_msg)
            self._log_to_gui(pack_complete_msg)
            
            # 上传到OSS阶段
            uploader = OSSUploader(**oss_config)
            oss_key = os.path.join(paths_config['oss_prefix'], filename).replace('\\', '/')
            
            upload_msg = f"开始上传到OSS: {oss_key}"
            self.logger.info(upload_msg)
            self._log_to_gui(upload_msg)
            
            upload_result = uploader.upload_file(zip_path, oss_key)
            
            upload_complete_msg = f"上传完成，文件大小: {upload_result.get('file_size', 0)} 字节"
            self.logger.info(upload_complete_msg)
            self._log_to_gui(upload_complete_msg)
            
            # 删除本地临时文件
            if os.path.exists(zip_path):
                os.remove(zip_path)
                cleanup_msg = f"删除本地临时文件: {zip_path}"
                self.logger.info(cleanup_msg)
                self._log_to_gui(cleanup_msg)
            
            complete_msg = "✅ 定时备份任务执行完成"
            self.logger.info(complete_msg)
            self._log_to_gui(complete_msg)
            self._log_to_gui(f"备份文件URL: {upload_result.get('url', 'N/A')}")
            
        except Exception as e:
            error_msg = f"❌ 定时备份任务执行失败: {e}"
            self.logger.error(error_msg)
            self._log_to_gui(error_msg)
            raise
    
    def start(self):
        """启动调度器"""
        if not self.scheduler.running:
            self.scheduler.start()
            self.logger.info("任务调度器启动成功")
        else:
            self.logger.warning("任务调度器已经在运行")
    
    def stop(self):
        """停止调度器"""
        if self.scheduler.running:
            self.scheduler.shutdown(wait=False)
            self.logger.info("任务调度器已停止")
        else:
            self.logger.warning("任务调度器未在运行")
    
    def pause_job(self, job_id: str):
        """
        暂停任务
        
        Args:
            job_id: 任务ID
        """
        try:
            self.scheduler.pause_job(job_id)
            self.logger.info(f"任务已暂停: {job_id}")
        except Exception as e:
            self.logger.error(f"暂停任务失败: {e}")
    
    def resume_job(self, job_id: str):
        """
        恢复任务
        
        Args:
            job_id: 任务ID
        """
        try:
            self.scheduler.resume_job(job_id)
            self.logger.info(f"任务已恢复: {job_id}")
        except Exception as e:
            self.logger.error(f"恢复任务失败: {e}")
    
    def remove_job(self, job_id: str):
        """
        移除任务
        
        Args:
            job_id: 任务ID
        """
        try:
            self.scheduler.remove_job(job_id)
            self.logger.info(f"任务已移除: {job_id}")
        except Exception as e:
            self.logger.error(f"移除任务失败: {e}")
    
    def get_jobs(self) -> list:
        """
        获取所有任务
        
        Returns:
            任务列表
        """
        jobs = []
        for job in self.scheduler.get_jobs():
            jobs.append({
                'id': job.id,
                'name': job.name,
                'next_run_time': job.next_run_time,
                'trigger': str(job.trigger),
                'func': job.func.__name__,
                'args': job.args,
                'kwargs': job.kwargs
            })
        return jobs
    
    def run_job_now(self, job_id: str):
        """
        立即执行任务
        
        Args:
            job_id: 任务ID
        """
        try:
            job = self.scheduler.get_job(job_id)
            if job:
                job.func(*job.args, **job.kwargs)
                self.logger.info(f"手动执行任务完成: {job_id}")
            else:
                self.logger.error(f"任务不存在: {job_id}")
        except Exception as e:
            self.logger.error(f"手动执行任务失败: {e}")
    
    def update_schedule_config(self, schedule_config: Dict[str, Any]):
        """
        更新定时配置
        
        Args:
            schedule_config: 定时配置
        """
        # 更新配置文件
        self.config.set('schedule', schedule_config)
        self.config.save_config()
        
        # 重新添加任务
        self.remove_job("backup_job")
        if schedule_config['enabled']:
            self.add_backup_job("backup_job")
        
        self.logger.info("定时配置已更新")


class BackupTask:
    """备份任务执行器（独立版本）"""
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        初始化备份任务
        
        Args:
            config_path: 配置文件路径
        """
        self.config = Config(config_path)
        self.logger = logging.getLogger(__name__)
        
        # 设置日志格式
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            handlers=[
                logging.FileHandler('backup.log', encoding='utf-8'),
                logging.StreamHandler()
            ]
        )
    
    def execute(self, progress_callback: Optional[Callable[[str], None]] = None) -> Dict[str, Any]:
        """
        执行备份任务
        
        Args:
            progress_callback: 进度回调函数
            
        Returns:
            执行结果
        """
        try:
            if progress_callback:
                progress_callback("开始备份任务...")
            
            # 验证配置
            if not self.config.validate_config():
                raise Exception("配置文件验证失败，请检查OSS配置")
            
            # 获取配置
            paths_config = self.config.get_paths_config()
            compress_config = self.config.get_compress_config()
            oss_config = self.config.get_oss_config()
            
            # 检查源目录
            if not os.path.exists(paths_config['source_dir']):
                raise Exception(f"源目录不存在: {paths_config['source_dir']}")
            
            if progress_callback:
                progress_callback("开始压缩文件...")
            
            # 创建打包器并压缩
            packager = Packager(exclude_patterns=compress_config['exclude_patterns'])
            filename = packager.generate_filename("backup")
            zip_path = packager.compress_directory(
                source_dir=paths_config['source_dir'],
                output_dir=paths_config['output_dir'],
                filename=filename
            )
            
            if progress_callback:
                progress_callback("开始上传到OSS...")
            
            # 上传到OSS
            uploader = OSSUploader(**oss_config)
            oss_key = os.path.join(paths_config['oss_prefix'], filename).replace('\\', '/')
            
            upload_result = uploader.upload_file(zip_path, oss_key)
            
            # 清理临时文件
            if os.path.exists(zip_path):
                os.remove(zip_path)
            
            if progress_callback:
                progress_callback("备份任务完成!")
            
            result = {
                'success': True,
                'filename': filename,
                'oss_key': oss_key,
                'file_size': upload_result['file_size'],
                'url': upload_result['url'],
                'message': '备份任务执行成功'
            }
            
            self.logger.info(f"备份任务执行成功: {result}")
            return result
            
        except Exception as e:
            error_msg = f"备份任务执行失败: {e}"
            self.logger.error(error_msg)
            
            if progress_callback:
                progress_callback(f"错误: {e}")
            
            return {
                'success': False,
                'error': str(e),
                'message': error_msg
            }