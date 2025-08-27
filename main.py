#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OSS上传工具 - GUI版本

这是OSS自动上传工具的图形用户界面版本，提供直观的操作界面。
主要功能包括：

界面功能：
- 基础设置：源目录、输出目录、OSS前缀配置
- OSS设置：访问凭证、连接测试和配置验证
- 定时任务：定时备份的启用/禁用和参数配置
- 执行监控：实时任务执行、进度显示和日志查看

技术特性：
1. 使用tkinter构建跨平台GUI界面
2. 多标签页设计，功能模块化组织
3. 实时进度显示和状态反馈
4. 后台线程执行任务，避免界面冻结
5. 完整的配置管理和数据持久化
6. 集成定时调度器，支持自动化运行

界面结构：
- 基础设置标签：文件路径和排除模式配置
- OSS设置标签：连接配置和测试功能
- 定时任务标签：调度器管理和触发器配置
- 执行日志标签：任务执行和实时日志显示

使用流程：
1. 配置OSS连接信息并测试连接
2. 设置备份源目录和排除模式
3. 可选配置定时任务（间隔或Cron模式）
4. 执行立即备份或启动定时调度器
5. 通过日志标签监控执行状态
"""

import os
import sys
import tkinter as tk
from tkinter import ttk, filedialog, messagebox, scrolledtext
import threading
import logging
from datetime import datetime

from core.config import Config
from core.scheduler import BackupTask, TaskScheduler


class OSSUploaderGUI:
    """
    OSS上传工具的图形用户界面主类
    
    提供完整的GUI操作界面，包括配置管理、任务执行和状态监控。
    使用tkinter构建跨平台的桌面应用程序界面。
    
    主要组件：
    - 配置管理界面：OSS设置、路径配置、排除模式
    - 定时任务控制：调度器启停、任务配置
    - 执行监控界面：进度显示、日志查看、状态反馈
    - 文件选择对话框：目录浏览和路径选择
    
    技术实现：
    - 多线程执行：避免长时间任务阻塞UI线程
    - 事件驱动：响应用户操作和系统事件
    - 数据绑定：界面组件与配置数据的双向同步
    - 状态管理：任务状态和界面状态的统一管理
    """
    
    def __init__(self, root):
        """
        初始化GUI主界面
        
        创建并配置主窗口，初始化所有组件和数据管理器。
        设置窗口属性、加载配置、创建界面布局。
        
        Args:
            root: tkinter根窗口对象，作为主界面容器
            
        初始化流程：
        1. 配置主窗口属性（标题、大小等）
        2. 创建配置管理器和任务执行器
        3. 设置日志系统
        4. 构建界面组件
        5. 加载并显示现有配置
        """
        # 保存根窗口引用
        self.root = root
        
        # 设置主窗口属性
        self.root.title("OSS自动上传工具 v1.0")  # 窗口标题
        self.root.geometry("800x600")             # 窗口大小

        # 初始化核心组件
        self.config = Config()              # 配置管理器
        self.backup_task = BackupTask()     # 备份任务执行器  
        self.scheduler = None               # 定时调度器（延迟初始化）
        
        # 设置日志系统
        self.setup_logging()
        
        # 创建用户界面
        self.create_widgets()
        
        # 加载配置到界面
        self.load_config_to_gui()
    
    def setup_logging(self):
        """
        设置日志系统
        
        配置应用程序的日志记录器，用于记录用户操作、任务执行和错误信息。
        采用标准的日志格式，便于调试和问题追踪。
        
        日志配置：
        - 日志级别：INFO及以上级别
        - 日志格式：时间戳 - 日志级别 - 消息内容
        - 输出目标：控制台（可扩展到文件）
        """
        # 创建当前模块的日志记录器
        self.logger = logging.getLogger(__name__)
        
        # 配置基础日志设置
        logging.basicConfig(
            level=logging.INFO,                              # 设置日志级别为INFO
            format='%(asctime)s - %(levelname)s - %(message)s'  # 设置日志格式
        )
    
    def create_widgets(self):
        """
        创建主界面的所有组件
        
        构建基于标签页的用户界面，每个标签页负责不同的功能模块。
        使用ttk.Notebook组件实现标签页切换，提供清晰的功能分区。
        
        界面布局：
        1. 基础设置标签：源目录、输出目录、排除模式等基本配置
        2. OSS设置标签：连接配置、凭证设置、连接测试
        3. 定时任务标签：调度器配置、启停控制
        4. 执行日志标签：立即执行、进度显示、日志查看
        """
        # 创建标签页容器组件
        notebook = ttk.Notebook(self.root)
        # 使用fill='both'和expand=True使标签页填满整个窗口
        # padx和pady设置外边距
        notebook.pack(fill='both', expand=True, padx=10, pady=10)
        
        # 依次创建各个功能标签页
        self.create_basic_tab(notebook)     # 基础设置标签页
        self.create_oss_tab(notebook)       # OSS设置标签页  
        self.create_schedule_tab(notebook)  # 定时任务标签页
        self.create_execute_tab(notebook)   # 执行和日志标签页
    
    def create_basic_tab(self, notebook):
        """
        创建基础设置标签页
        
        构建基础配置界面，包括文件路径设置和排除模式配置。
        用户可以在这里配置备份的源目录、输出目录和文件过滤规则。
        
        界面组件：
        - 源目录选择：要备份的目录路径，支持浏览按钮选择
        - 输出目录选择：压缩包临时存放目录
        - OSS前缀设置：上传到OSS时的路径前缀
        - 排除模式配置：多行文本框，支持通配符模式
        
        Args:
            notebook: 父级标签页容器
        """
        # 创建基础设置标签页的框架
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="基础设置")  # 添加到标签页容器
        
        # 第一行：源目录选择
        # 标签：显示"源目录:"文字，sticky='w'表示左对齐
        ttk.Label(frame, text="源目录:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        # 文本变量：绑定到输入框，用于获取和设置值
        self.source_dir_var = tk.StringVar()
        # 输入框：width=50设置宽度，textvariable绑定变量
        ttk.Entry(frame, textvariable=self.source_dir_var, width=50).grid(row=0, column=1, padx=5, pady=5)
        # 浏览按钮：点击时调用browse_source_dir方法
        ttk.Button(frame, text="浏览", command=self.browse_source_dir).grid(row=0, column=2, padx=5, pady=5)
        
        # 第二行：输出目录选择（布局与源目录类似）
        ttk.Label(frame, text="输出目录:").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        self.output_dir_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.output_dir_var, width=50).grid(row=1, column=1, padx=5, pady=5)
        ttk.Button(frame, text="浏览", command=self.browse_output_dir).grid(row=1, column=2, padx=5, pady=5)
        
        # 第三行：OSS前缀设置
        # OSS前缀用于指定在OSS中的存储路径前缀
        ttk.Label(frame, text="OSS前缀:").grid(row=2, column=0, sticky='w', padx=5, pady=5)
        self.oss_prefix_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.oss_prefix_var, width=50).grid(row=2, column=1, padx=5, pady=5)
        
        # 第四行：排除模式配置
        # 排除模式用于指定哪些文件或目录不需要备份
        ttk.Label(frame, text="排除模式:").grid(row=3, column=0, sticky='w', padx=5, pady=5)
        # 使用ScrolledText创建带滚动条的多行文本框
        self.exclude_text = scrolledtext.ScrolledText(frame, height=8, width=60)
        # columnspan=2表示跨越2列，sticky='ew'表示水平填充
        self.exclude_text.grid(row=3, column=1, columnspan=2, padx=5, pady=5, sticky='ew')
        
        # 第五行：帮助说明文字
        # 提供排除模式的使用示例，foreground='gray'设置灰色文字
        help_text = "排除模式示例:\n*.log\n*.tmp\n__pycache__\n.git\n.DS_Store"
        ttk.Label(frame, text=help_text, foreground='gray').grid(row=4, column=1, sticky='w', padx=5)
    
    def create_oss_tab(self, notebook):
        """
        创建OSS设置标签页
        
        构建阿里云对象存储服务(OSS)的配置界面。
        用户需要在这里填入正确的OSS访问凭证和连接信息。
        
        界面组件：
        - Endpoint：OSS服务端点URL
        - AccessKey ID：访问密钥ID
        - AccessKey Secret：访问密钥Secret（密码框显示）
        - Bucket名称：OSS存储桶名称
        - 测试连接按钮：验证配置是否正确
        - 保存配置按钮：保存设置到配置文件
        
        Args:
            notebook: 父级标签页容器
        """
        # 创建OSS设置标签页的框架
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="OSS设置")
        
        # 第一行：OSS服务端点配置
        # Endpoint是OSS服务的访问地址，如https://oss-cn-hangzhou.aliyuncs.com
        ttk.Label(frame, text="Endpoint:").grid(row=0, column=0, sticky='w', padx=5, pady=5)
        self.endpoint_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.endpoint_var, width=60).grid(row=0, column=1, padx=5, pady=5)
        
        # 第二行：访问密钥ID配置
        # AccessKey ID是阿里云账户的访问凭证标识符
        ttk.Label(frame, text="AccessKey ID:").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        self.access_key_id_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.access_key_id_var, width=60).grid(row=1, column=1, padx=5, pady=5)
        
        # 第三行：访问密钥Secret配置
        # AccessKey Secret是访问凭证的密钥，使用show='*'隐藏显示内容
        ttk.Label(frame, text="AccessKey Secret:").grid(row=2, column=0, sticky='w', padx=5, pady=5)
        self.access_key_secret_var = tk.StringVar()
        # show='*'参数使输入框显示为密码框，保护敏感信息
        ttk.Entry(frame, textvariable=self.access_key_secret_var, width=60, show='*').grid(row=2, column=1, padx=5, pady=5)
        
        # 第四行：OSS存储桶名称配置
        # Bucket是OSS中的存储容器，类似文件夹的概念
        ttk.Label(frame, text="Bucket名称:").grid(row=3, column=0, sticky='w', padx=5, pady=5)
        self.bucket_name_var = tk.StringVar()
        ttk.Entry(frame, textvariable=self.bucket_name_var, width=60).grid(row=3, column=1, padx=5, pady=5)
        
        # 第五行：测试连接按钮
        # 用户可以点击此按钮验证OSS配置是否正确
        ttk.Button(frame, text="测试连接", command=self.test_oss_connection).grid(row=4, column=1, pady=10, sticky='w')
        
        # 第六行：保存配置按钮
        # 将当前设置保存到配置文件中
        ttk.Button(frame, text="保存配置", command=self.save_config).grid(row=5, column=1, pady=10, sticky='w')
    
    def create_schedule_tab(self, notebook):
        """创建定时任务标签页"""
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="定时任务")
        
        # 启用定时任务
        self.schedule_enabled_var = tk.BooleanVar()
        ttk.Checkbutton(frame, text="启用定时任务", variable=self.schedule_enabled_var,
                       command=self.toggle_schedule).grid(row=0, column=0, sticky='w', padx=5, pady=5)
        
        # 定时类型选择
        ttk.Label(frame, text="定时类型:").grid(row=1, column=0, sticky='w', padx=5, pady=5)
        self.schedule_type_var = tk.StringVar(value="interval")
        type_frame = ttk.Frame(frame)
        type_frame.grid(row=1, column=1, sticky='w', padx=5, pady=5)
        ttk.Radiobutton(type_frame, text="间隔时间", variable=self.schedule_type_var,
                       value="interval", command=self.update_schedule_widgets).pack(side='left')
        ttk.Radiobutton(type_frame, text="Cron表达式", variable=self.schedule_type_var,
                       value="cron", command=self.update_schedule_widgets).pack(side='left')
        
        # 间隔时间设置
        self.interval_frame = ttk.LabelFrame(frame, text="间隔时间设置")
        self.interval_frame.grid(row=2, column=0, columnspan=2, sticky='ew', padx=5, pady=5)
        
        # 第一行：分钟间隔
        ttk.Label(self.interval_frame, text="间隔分钟:").grid(row=0, column=0, padx=5, pady=5)
        self.interval_minutes_var = tk.IntVar(value=0)
        ttk.Spinbox(self.interval_frame, from_=0, to=59, textvariable=self.interval_minutes_var,
                   width=10).grid(row=0, column=1, padx=5, pady=5)
        
        # 第一行：小时间隔
        ttk.Label(self.interval_frame, text="间隔小时:").grid(row=0, column=2, padx=5, pady=5)
        self.interval_hours_var = tk.IntVar(value=6)
        ttk.Spinbox(self.interval_frame, from_=0, to=24, textvariable=self.interval_hours_var,
                   width=10).grid(row=0, column=3, padx=5, pady=5)
        
        # 第二行：天间隔
        ttk.Label(self.interval_frame, text="间隔天数:").grid(row=1, column=0, padx=5, pady=5)
        self.interval_days_var = tk.IntVar(value=0)
        ttk.Spinbox(self.interval_frame, from_=0, to=30, textvariable=self.interval_days_var,
                   width=10).grid(row=1, column=1, padx=5, pady=5)
        
        # 说明文字
        ttk.Label(self.interval_frame, text="注：至少设置一个非零值", 
                 foreground='gray').grid(row=1, column=2, columnspan=2, padx=5, pady=5)
        
        # Cron设置
        self.cron_frame = ttk.LabelFrame(frame, text="Cron设置")
        self.cron_frame.grid(row=3, column=0, columnspan=2, sticky='ew', padx=5, pady=5)
        
        # 第一行：基础时间设置
        ttk.Label(self.cron_frame, text="小时:").grid(row=0, column=0, padx=5, pady=5)
        self.cron_hour_var = tk.IntVar(value=2)
        ttk.Spinbox(self.cron_frame, from_=0, to=23, textvariable=self.cron_hour_var,
                   width=10).grid(row=0, column=1, padx=5, pady=5)
        
        ttk.Label(self.cron_frame, text="分钟:").grid(row=0, column=2, padx=5, pady=5)
        self.cron_minute_var = tk.IntVar(value=0)
        ttk.Spinbox(self.cron_frame, from_=0, to=59, textvariable=self.cron_minute_var,
                   width=10).grid(row=0, column=3, padx=5, pady=5)
        
        ttk.Label(self.cron_frame, text="秒:").grid(row=0, column=4, padx=5, pady=5)
        self.cron_second_var = tk.IntVar(value=0)
        ttk.Spinbox(self.cron_frame, from_=0, to=59, textvariable=self.cron_second_var,
                   width=10).grid(row=0, column=5, padx=5, pady=5)
        
        # 第二行：Cron表达式输入
        ttk.Label(self.cron_frame, text="Cron表达式:").grid(row=1, column=0, padx=5, pady=5)
        self.cron_expression_var = tk.StringVar()
        ttk.Entry(self.cron_frame, textvariable=self.cron_expression_var, width=30).grid(
            row=1, column=1, columnspan=4, padx=5, pady=5, sticky='ew')
        
        # 第三行：说明文字
        ttk.Label(self.cron_frame, text="格式: 秒 分 时 日 月 周 (如: 0 */5 * * * * 表示每5分钟)", 
                 foreground='gray').grid(row=2, column=0, columnspan=6, padx=5, pady=2, sticky='w')
        ttk.Label(self.cron_frame, text="留空则使用上方时分秒设置", 
                 foreground='gray').grid(row=3, column=0, columnspan=6, padx=5, pady=2, sticky='w')
        
        # 任务控制按钮
        control_frame = ttk.Frame(frame)
        control_frame.grid(row=4, column=0, columnspan=2, pady=10)
        
        # 配置保存按钮
        ttk.Button(control_frame, text="保存配置", 
                  command=self.save_config).pack(side='left', padx=5)
        
        self.start_scheduler_btn = ttk.Button(control_frame, text="启动调度器",
                                            command=self.start_scheduler)
        self.start_scheduler_btn.pack(side='left', padx=5)
        
        self.stop_scheduler_btn = ttk.Button(control_frame, text="停止调度器",
                                           command=self.stop_scheduler)
        self.stop_scheduler_btn.pack(side='left', padx=5)
        
        # 初始化组件状态
        self.update_schedule_widgets()
    
    def create_execute_tab(self, notebook):
        """创建执行和日志标签页"""
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="执行和日志")
        
        # 执行按钮
        execute_frame = ttk.Frame(frame)
        execute_frame.pack(fill='x', padx=5, pady=5)
        
        ttk.Button(execute_frame, text="立即执行备份",
                  command=self.execute_backup).pack(side='left', padx=5)
        
        # 进度条
        self.progress_var = tk.StringVar(value="就绪")
        ttk.Label(execute_frame, textvariable=self.progress_var).pack(side='left', padx=20)
        
        self.progress_bar = ttk.Progressbar(execute_frame, mode='indeterminate')
        self.progress_bar.pack(side='right', padx=5, fill='x', expand=True)
        
        # 日志显示
        ttk.Label(frame, text="执行日志:").pack(anchor='w', padx=5, pady=(10, 0))
        self.log_text = scrolledtext.ScrolledText(frame, height=20)
        self.log_text.pack(fill='both', expand=True, padx=5, pady=5)
    
    def browse_source_dir(self):
        """浏览源目录"""
        directory = filedialog.askdirectory(title="选择源目录")
        if directory:
            self.source_dir_var.set(directory)
    
    def browse_output_dir(self):
        """浏览输出目录"""
        directory = filedialog.askdirectory(title="选择输出目录")
        if directory:
            self.output_dir_var.set(directory)
    
    def load_config_to_gui(self):
        """加载配置到GUI"""
        try:
            # 基础设置
            paths_config = self.config.get_paths_config()
            self.source_dir_var.set(paths_config['source_dir'])
            self.output_dir_var.set(paths_config['output_dir'])
            self.oss_prefix_var.set(paths_config['oss_prefix'])
            
            # 排除模式
            exclude_patterns = self.config.get('compress.exclude_patterns', [])
            self.exclude_text.delete(1.0, tk.END)
            self.exclude_text.insert(1.0, '\n'.join(exclude_patterns))
            
            # OSS设置
            oss_config = self.config.get_oss_config()
            self.endpoint_var.set(oss_config['endpoint'])
            self.access_key_id_var.set(oss_config['access_key_id'])
            self.access_key_secret_var.set(oss_config['access_key_secret'])
            self.bucket_name_var.set(oss_config['bucket_name'])
            
            # 定时任务设置
            schedule_config = self.config.get_schedule_config()
            self.schedule_enabled_var.set(schedule_config['enabled'])
            self.schedule_type_var.set(schedule_config['type'])
            
            # 间隔时间设置
            interval_config = schedule_config.get('interval', {})
            self.interval_minutes_var.set(interval_config.get('minutes', 0))
            self.interval_hours_var.set(interval_config.get('hours', 6))
            self.interval_days_var.set(interval_config.get('days', 0))
            
            # Cron时间设置
            cron_config = schedule_config.get('cron', {})
            self.cron_hour_var.set(cron_config.get('hour', 2))
            self.cron_minute_var.set(cron_config.get('minute', 0))
            self.cron_second_var.set(cron_config.get('second', 0))
            
            # Cron表达式
            self.cron_expression_var.set(schedule_config.get('cron_expression', ''))
            
            self.update_schedule_widgets()
            
        except Exception as e:
            self.log_message(f"加载配置失败: {e}")
    
    def save_config(self):
        """保存配置"""
        try:
            # 保存基础设置
            self.config.set('paths.source_dir', self.source_dir_var.get())
            self.config.set('paths.output_dir', self.output_dir_var.get())
            self.config.set('paths.oss_prefix', self.oss_prefix_var.get())
            
            # 保存排除模式
            exclude_patterns = [line.strip() for line in self.exclude_text.get(1.0, tk.END).split('\n') 
                              if line.strip()]
            self.config.set('compress.exclude_patterns', exclude_patterns)
            
            # 保存OSS设置
            self.config.set('oss.endpoint', self.endpoint_var.get())
            self.config.set('oss.access_key_id', self.access_key_id_var.get())
            self.config.set('oss.access_key_secret', self.access_key_secret_var.get())
            self.config.set('oss.bucket_name', self.bucket_name_var.get())
            
            # 保存定时任务设置
            self.config.set('schedule.enabled', self.schedule_enabled_var.get())
            self.config.set('schedule.type', self.schedule_type_var.get())
            
            # 保存间隔时间设置
            self.config.set('schedule.interval.minutes', self.interval_minutes_var.get())
            self.config.set('schedule.interval.hours', self.interval_hours_var.get())
            self.config.set('schedule.interval.days', self.interval_days_var.get())
            
            # 保存Cron时间设置
            self.config.set('schedule.cron.hour', self.cron_hour_var.get())
            self.config.set('schedule.cron.minute', self.cron_minute_var.get())
            self.config.set('schedule.cron.second', self.cron_second_var.get())
            
            # 保存Cron表达式
            self.config.set('schedule.cron_expression', self.cron_expression_var.get())
            
            # 保存配置文件
            self.config.save_config()
            
            messagebox.showinfo("成功", "配置保存成功！")
            self.log_message("配置保存成功")
            
        except Exception as e:
            error_msg = f"保存配置失败: {e}"
            messagebox.showerror("错误", error_msg)
            self.log_message(error_msg)
    
    def test_oss_connection(self):
        """测试OSS连接"""
        try:
            # 先保存当前OSS配置
            oss_config = {
                'endpoint': self.endpoint_var.get(),
                'access_key_id': self.access_key_id_var.get(),
                'access_key_secret': self.access_key_secret_var.get(),
                'bucket_name': self.bucket_name_var.get()
            }
            
            from core.uploader import OSSUploader
            uploader = OSSUploader(**oss_config)
            
            if uploader.test_connection():
                messagebox.showinfo("成功", "OSS连接测试成功！")
                self.log_message("OSS连接测试成功")
            else:
                messagebox.showerror("失败", "OSS连接测试失败！")
                self.log_message("OSS连接测试失败")
                
        except Exception as e:
            error_msg = f"OSS连接测试失败: {e}"
            messagebox.showerror("错误", error_msg)
            self.log_message(error_msg)
    
    def toggle_schedule(self):
        """切换定时任务启用状态"""
        enabled = self.schedule_enabled_var.get()
        for widget in [self.interval_frame, self.cron_frame]:
            if enabled:
                widget.configure(state='normal')
            else:
                widget.configure(state='disabled')
    
    def update_schedule_widgets(self):
        """更新定时任务组件显示"""
        schedule_type = self.schedule_type_var.get()
        
        if schedule_type == "interval":
            for child in self.interval_frame.winfo_children():
                child.configure(state='normal')
            for child in self.cron_frame.winfo_children():
                child.configure(state='disabled')
        else:
            for child in self.interval_frame.winfo_children():
                child.configure(state='disabled')
            for child in self.cron_frame.winfo_children():
                child.configure(state='normal')
    
    def start_scheduler(self):
        """启动调度器"""
        try:
            if not self.scheduler:
                self.scheduler = TaskScheduler(self.config)
                # 设置GUI日志回调
                self.scheduler.set_gui_logger(self.log_message)
            
            self.scheduler.add_backup_job()
            self.scheduler.start()
            
            self.start_scheduler_btn.configure(state='disabled')
            self.stop_scheduler_btn.configure(state='normal')
            
            self.log_message("定时调度器已启动")
            
        except Exception as e:
            error_msg = f"启动调度器失败: {e}"
            messagebox.showerror("错误", error_msg)
            self.log_message(error_msg)
    
    def stop_scheduler(self):
        """停止调度器"""
        try:
            if self.scheduler:
                self.scheduler.stop()
                self.scheduler = None
            
            self.start_scheduler_btn.configure(state='normal')
            self.stop_scheduler_btn.configure(state='disabled')
            
            self.log_message("定时调度器已停止")
            
        except Exception as e:
            error_msg = f"停止调度器失败: {e}"
            messagebox.showerror("错误", error_msg)
            self.log_message(error_msg)
    
    def execute_backup(self):
        """执行备份任务"""
        def run_backup():
            try:
                self.progress_bar.start()
                self.progress_var.set("执行中...")
                
                result = self.backup_task.execute(self.log_message)
                
                if result['success']:
                    self.log_message(f"备份完成: {result['filename']}")
                    self.log_message(f"文件大小: {self.format_size(result['file_size'])}")
                    self.log_message(f"OSS路径: {result['oss_key']}")
                    messagebox.showinfo("成功", "备份任务执行成功！")
                else:
                    messagebox.showerror("失败", f"备份任务执行失败: {result.get('error', '未知错误')}")
                
            except Exception as e:
                error_msg = f"执行备份失败: {e}"
                self.log_message(error_msg)
                messagebox.showerror("错误", error_msg)
            finally:
                self.progress_bar.stop()
                self.progress_var.set("就绪")
        
        # 在新线程中执行备份
        thread = threading.Thread(target=run_backup)
        thread.daemon = True
        thread.start()
    
    def log_message(self, message):
        """记录日志消息"""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        log_line = f"[{timestamp}] {message}\n"
        
        self.log_text.insert(tk.END, log_line)
        self.log_text.see(tk.END)
        
        # 记录到文件日志
        self.logger.info(message)
    
    @staticmethod
    def format_size(size_bytes):
        """格式化文件大小"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        import math
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return f"{s} {size_names[i]}"


def main():
    """主函数"""
    root = tk.Tk()
    app = OSSUploaderGUI(root)
    
    # 处理窗口关闭事件
    def on_closing():
        if app.scheduler:
            app.stop_scheduler()
        root.quit()
    
    root.protocol("WM_DELETE_WINDOW", on_closing)
    root.mainloop()


if __name__ == "__main__":
    main()