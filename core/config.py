#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置文件处理模块

这个模块负责管理整个OSS上传工具的配置文件，包括：
- YAML配置文件的读取和写入
- 配置项的获取和设置
- 配置验证和默认配置创建
- 各个功能模块的配置获取接口

主要功能：
1. 配置文件的加载和保存
2. 支持嵌套配置项的点分割访问方式（如'oss.bucket_name'）
3. 配置验证确保必需的OSS参数已正确设置
4. 为不同功能模块提供专门的配置获取方法
"""

import os
import yaml
from typing import Dict, Any, Optional


class Config:
    """
    配置管理类
    
    负责管理应用程序的所有配置信息，使用YAML格式存储。
    支持配置的读取、写入、验证和默认值设置。
    
    配置文件结构：
    - oss: OSS连接配置
    - compress: 压缩相关配置
    - schedule: 定时任务配置
    - paths: 文件路径配置
    """
    
    def __init__(self, config_path: str = "config.yaml"):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径，默认为当前目录下的config.yaml
        """
        self.config_path = config_path  # 配置文件路径
        self._config_data = {}          # 内存中的配置数据字典
        self.load_config()              # 立即加载配置
    
    def load_config(self) -> None:
        """
        从文件加载配置到内存
        
        如果配置文件不存在，会自动创建默认配置文件。
        使用UTF-8编码读取YAML格式的配置文件。
        
        Raises:
            Exception: 当配置文件读取失败时抛出异常
        """
        # 如果配置文件不存在，创建默认配置
        if not os.path.exists(self.config_path):
            self.create_default_config()
        
        try:
            # 使用UTF-8编码打开配置文件
            with open(self.config_path, 'r', encoding='utf-8') as f:
                # 使用yaml.safe_load()安全地加载YAML内容
                self._config_data = yaml.safe_load(f)
        except Exception as e:
            raise Exception(f"读取配置文件失败: {e}")
    
    def save_config(self) -> None:
        """
        将内存中的配置保存到文件
        
        使用UTF-8编码和YAML格式保存配置，设置合适的格式参数：
        - default_flow_style=False: 使用块格式而不是流格式
        - allow_unicode=True: 允许Unicode字符
        - indent=2: 使用2个空格缩进
        
        Raises:
            Exception: 当配置文件保存失败时抛出异常
        """
        try:
            with open(self.config_path, 'w', encoding='utf-8') as f:
                yaml.dump(self._config_data, f, default_flow_style=False, 
                         allow_unicode=True, indent=2)
        except Exception as e:
            raise Exception(f"保存配置文件失败: {e}")
    
    def create_default_config(self) -> None:
        """
        创建默认配置文件
        
        生成一个包含所有必要配置项的默认配置，用户需要根据实际情况修改：
        - OSS配置需要填入真实的访问凭证
        - 路径配置需要根据实际使用情况调整
        - 定时任务默认关闭，需要手动启用
        """
        default_config = {
            # OSS（对象存储）配置
            'oss': {
                'endpoint': 'https://oss-cn-hangzhou.aliyuncs.com',  # OSS访问端点
                'access_key_id': 'your_access_key_id',               # 访问密钥ID（需要用户填写）
                'access_key_secret': 'your_access_key_secret',       # 访问密钥Secret（需要用户填写）
                'bucket_name': 'your_bucket_name'                    # Bucket名称（需要用户填写）
            },
            # 压缩配置
            'compress': {
                'format': 'zip',                    # 压缩格式，目前只支持zip
                'exclude_patterns': [               # 排除模式列表，支持通配符
                    '*.log',                        # 排除所有日志文件
                    '*.tmp',                        # 排除临时文件
                    '__pycache__',                  # 排除Python缓存目录
                    '.git',                         # 排除Git版本控制目录
                    '.DS_Store'                     # 排除macOS系统文件
                ]
            },
            # 定时任务配置
            'schedule': {
                'enabled': False,                   # 默认禁用定时任务
                'type': 'interval',                 # 定时类型：interval（间隔）或cron（定时表达式）
                'interval': {                       # 间隔时间配置（支持多种时间单位）
                    'minutes': 30,                  # 每30分钟执行一次（可选）
                    'hours': 6,                     # 每6小时执行一次（可选）
                    'days': 1                       # 每1天执行一次（可选）
                },
                'cron': {                          # Cron定时配置
                    'hour': 2,                     # 每日2点执行
                    'minute': 0,                   # 0分
                    'second': 0                    # 0秒
                },
                'cron_expression': '0 0 2 * * *'   # 标准Cron表达式（可选，优先级更高）
            },
            # 文件路径配置
            'paths': {
                'source_dir': './data',            # 源目录（要备份的目录）
                'output_dir': './output',          # 输出目录（临时存放压缩包）
                'oss_prefix': 'backups/'          # OSS存储路径前缀
            }
        }
        
        # 将默认配置保存到内存和文件
        self._config_data = default_config
        self.save_config()
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        获取配置值，支持嵌套键访问
        
        支持使用点分割的方式访问嵌套配置，例如：
        - 'oss.bucket_name' 获取 config['oss']['bucket_name']
        - 'schedule.interval.hours' 获取 config['schedule']['interval']['hours']
        
        Args:
            key: 配置键，支持点分割的嵌套键，如 'oss.bucket_name'
            default: 默认值，当键不存在时返回
            
        Returns:
            配置值，如果键不存在则返回默认值
            
        Examples:
            >>> config.get('oss.bucket_name')
            'my-bucket'
            >>> config.get('oss.nonexistent', 'default-value')
            'default-value'
        """
        keys = key.split('.')           # 按点分割键名
        data = self._config_data        # 从根配置开始
        
        # 逐级访问嵌套字典
        for k in keys:
            if isinstance(data, dict) and k in data:
                data = data[k]          # 进入下一级
            else:
                return default          # 键不存在，返回默认值
        
        return data
    
    def set(self, key: str, value: Any) -> None:
        """
        设置配置值，支持嵌套键设置
        
        支持使用点分割的方式设置嵌套配置，如果中间层级不存在会自动创建。
        
        Args:
            key: 配置键，支持点分割的嵌套键，如 'oss.bucket_name'
            value: 要设置的配置值
            
        Examples:
            >>> config.set('oss.bucket_name', 'my-new-bucket')
            >>> config.set('schedule.enabled', True)
        """
        keys = key.split('.')           # 按点分割键名
        data = self._config_data        # 从根配置开始
        
        # 遍历到倒数第二级，确保中间层级存在
        for k in keys[:-1]:
            if k not in data:
                data[k] = {}            # 创建中间层级
            data = data[k]              # 进入下一级
        
        # 设置最后一级的值
        data[keys[-1]] = value
    
    def get_oss_config(self) -> Dict[str, str]:
        """获取OSS配置"""
        return {
            'endpoint': self.get('oss.endpoint'),
            'access_key_id': self.get('oss.access_key_id'),
            'access_key_secret': self.get('oss.access_key_secret'),
            'bucket_name': self.get('oss.bucket_name')
        }
    
    def get_compress_config(self) -> Dict[str, Any]:
        """获取压缩配置"""
        return {
            'format': self.get('compress.format', 'zip'),
            'exclude_patterns': self.get('compress.exclude_patterns', [])
        }
    
    def get_schedule_config(self) -> Dict[str, Any]:
        """获取定时任务配置"""
        return {
            'enabled': self.get('schedule.enabled', False),
            'type': self.get('schedule.type', 'interval'),
            'interval': self.get('schedule.interval', {'hours': 6}),
            'cron': self.get('schedule.cron', {'hour': 2, 'minute': 0})
        }
    
    def get_paths_config(self) -> Dict[str, str]:
        """获取路径配置"""
        return {
            'source_dir': self.get('paths.source_dir', './data'),
            'output_dir': self.get('paths.output_dir', './output'),
            'oss_prefix': self.get('paths.oss_prefix', 'backups/')
        }
    
    def validate_config(self) -> bool:
        """
        验证配置文件
        
        Returns:
            验证是否通过
        """
        required_keys = [
            'oss.endpoint',
            'oss.access_key_id', 
            'oss.access_key_secret',
            'oss.bucket_name'
        ]
        
        for key in required_keys:
            value = self.get(key)
            if not value or value.startswith('your_'):
                return False
        
        return True