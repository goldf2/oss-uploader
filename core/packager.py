#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
文件打包模块

这个模块负责将指定目录中的文件打包成压缩文件，主要功能包括：
- 遍历目录树，收集需要压缩的文件
- 根据排除模式过滤不需要的文件和目录
- 创建ZIP格式的压缩包
- 提供打包进度回调和日志记录
- 生成带时间戳的文件名

支持的排除模式：
- 通配符模式：*.log, *.tmp
- 目录名匹配：__pycache__, .git
- 路径匹配：支持相对路径和绝对路径匹配

主要特性：
1. 智能文件过滤，避免打包不必要的文件
2. 进度回调支持，可实时显示打包进度
3. 压缩包大小统计和格式化显示
4. 异常处理和错误回滚机制
"""

import os
import zipfile
import fnmatch
import logging
from datetime import datetime
from typing import List, Optional, Callable


class Packager:
    """
    文件打包器类
    
    负责将目录中的文件打包成ZIP格式的压缩文件。
    支持文件过滤、进度回调和详细的日志记录。
    
    主要功能：
    - 根据排除模式过滤文件
    - 创建ZIP压缩包
    - 提供打包进度回调
    - 自动生成文件名
    """
    
    def __init__(self, exclude_patterns: List[str] = None):
        """
        初始化文件打包器
        
        Args:
            exclude_patterns: 排除的文件模式列表，支持通配符
                例如：['*.log', '*.tmp', '__pycache__', '.git']
        """
        # 设置排除模式，如果没有提供则使用空列表
        self.exclude_patterns = exclude_patterns or []
        
        # 创建日志记录器，用于记录打包过程
        self.logger = logging.getLogger(__name__)
    
    def should_exclude(self, file_path: str) -> bool:
        """
        检查文件或目录是否应该被排除
        
        根据预设的排除模式判断文件是否需要被过滤掉。
        支持两种匹配方式：
        1. 文件名匹配：只匹配文件名部分（如 *.log）
        2. 路径匹配：匹配完整的文件路径（如 temp/*.tmp）
        
        Args:
            file_path: 文件或目录的完整路径
            
        Returns:
            bool: True表示应该排除，False表示应该包含
            
        Examples:
            >>> packager.should_exclude('/path/to/file.log')
            True  # 如果排除模式包含 '*.log'
            >>> packager.should_exclude('/path/to/data.txt')
            False # 如果排除模式不匹配
        """
        # 获取文件名（不含路径）
        file_name = os.path.basename(file_path)
        
        # 遍历所有排除模式
        for pattern in self.exclude_patterns:
            # 尝试匹配文件名或完整路径
            if fnmatch.fnmatch(file_name, pattern) or fnmatch.fnmatch(file_path, pattern):
                return True  # 匹配到排除模式，应该排除
        
        return False  # 没有匹配到排除模式，不排除
    
    def get_files_to_compress(self, source_dir: str) -> List[str]:
        """
        递归遍历源目录，获取需要压缩的文件列表
        
        使用os.walk()递归遍历目录树，根据排除模式过滤文件和目录。
        被排除的目录不会被进一步遍历，提高效率。
        
        Args:
            source_dir: 源目录路径，必须存在
            
        Returns:
            List[str]: 需要压缩的文件路径列表（绝对路径）
            
        Raises:
            FileNotFoundError: 当源目录不存在时抛出
            
        Note:
            - 目录过滤：如果目录匹配排除模式，其子目录和文件都会被跳过
            - 文件过滤：每个文件都会单独检查是否匹配排除模式
        """
        files_to_compress = []  # 存储所有需要压缩的文件路径
        
        # 检查源目录是否存在
        if not os.path.exists(source_dir):
            raise FileNotFoundError(f"源目录不存在: {source_dir}")
        
        # 使用os.walk递归遍历目录树
        # root: 当前遍历的目录路径
        # dirs: 当前目录下的子目录列表（可修改以控制遍历）
        # files: 当前目录下的文件列表
        for root, dirs, files in os.walk(source_dir):
            
            # 过滤目录：检查哪些目录应该被排除
            dirs_to_remove = []
            for dir_name in dirs:
                dir_path = os.path.join(root, dir_name)
                if self.should_exclude(dir_path):
                    dirs_to_remove.append(dir_name)  # 标记待移除的目录
            
            # 从dirs列表中移除被排除的目录，这样os.walk就不会进入这些目录
            for dir_name in dirs_to_remove:
                dirs.remove(dir_name)
            
            # 过滤文件：检查每个文件是否应该被包含
            for file_name in files:
                file_path = os.path.join(root, file_name)
                if not self.should_exclude(file_path):
                    files_to_compress.append(file_path)  # 添加到压缩列表
        
        return files_to_compress
    
    def create_zip(self, source_dir: str, output_path: str, 
                   progress_callback: Optional[Callable[[int, int], None]] = None) -> str:
        """
        创建ZIP格式的压缩包
        
        这是核心的压缩方法，将源目录中的文件打包成ZIP格式。
        使用ZIP_DEFLATED压缩算法以获得较好的压缩比。
        支持进度回调和错误恢复机制。
        
        Args:
            source_dir: 源目录路径，将压缩此目录下的所有文件
            output_path: 输出ZIP文件的完整路径
            progress_callback: 可选的进度回调函数，签名为 (current: int, total: int)
                             current为当前已处理的文件数，total为总文件数
            
        Returns:
            str: 创建的压缩包文件路径（与output_path相同）
            
        Raises:
            ValueError: 当源目录中没有可压缩的文件时
            Exception: 当压缩过程中发生错误时
            
        Note:
            - 压缩包内的文件路径是相对于源目录的相对路径
            - 如果压缩过程中发生错误，会自动清理部分创建的文件
            - 每处理100个文件会记录一次进度日志
        """
        # 获取所有需要压缩的文件列表
        files_to_compress = self.get_files_to_compress(source_dir)
        total_files = len(files_to_compress)
        
        # 检查是否有文件需要压缩
        if total_files == 0:
            raise ValueError(f"源目录中没有可压缩的文件: {source_dir}")
        
        # 确保输出目录存在（如果不存在则创建）
        os.makedirs(os.path.dirname(output_path), exist_ok=True)
        
        # 记录开始压缩的日志
        self.logger.info(f"开始创建压缩包: {output_path}")
        self.logger.info(f"共需要压缩 {total_files} 个文件")
        
        try:
            # 创建ZIP文件，使用DEFLATE压缩算法
            with zipfile.ZipFile(output_path, 'w', zipfile.ZIP_DEFLATED) as zipf:
                # 遍历所有需要压缩的文件
                for i, file_path in enumerate(files_to_compress, 1):
                    # 计算压缩包内的相对路径（相对于源目录）
                    # 这确保压缩包内的目录结构与源目录一致
                    arcname = os.path.relpath(file_path, source_dir)
                    
                    # 将文件添加到压缩包
                    zipf.write(file_path, arcname)
                    
                    # 如果提供了进度回调函数，调用它
                    if progress_callback:
                        progress_callback(i, total_files)
                    
                    # 每100个文件记录一次进度日志，避免日志过多
                    if i % 100 == 0:
                        self.logger.info(f"已压缩 {i}/{total_files} 个文件")
        
        except Exception as e:
            # 如果压缩过程中发生错误，删除部分创建的文件
            if os.path.exists(output_path):
                os.remove(output_path)
            raise Exception(f"创建压缩包失败: {e}")
        
        # 获取最终压缩包的大小并记录
        zip_size = os.path.getsize(output_path)
        self.logger.info(f"压缩包创建完成: {output_path}")
        self.logger.info(f"压缩包大小: {self.format_size(zip_size)}")
        
        return output_path
    
    def generate_filename(self, prefix: str = "backup", extension: str = "zip") -> str:
        """
        生成文件名
        
        Args:
            prefix: 文件名前缀
            extension: 文件扩展名
            
        Returns:
            生成的文件名
        """
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"{prefix}_{timestamp}.{extension}"
    
    @staticmethod
    def format_size(size_bytes: int) -> str:
        """
        格式化文件大小
        
        Args:
            size_bytes: 字节数
            
        Returns:
            格式化的大小字符串
        """
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        import math
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return f"{s} {size_names[i]}"
    
    def compress_directory(self, source_dir: str, output_dir: str, 
                          filename: Optional[str] = None,
                          progress_callback: Optional[Callable[[int, int], None]] = None) -> str:
        """
        压缩目录
        
        Args:
            source_dir: 源目录
            output_dir: 输出目录
            filename: 文件名（可选）
            progress_callback: 进度回调函数
            
        Returns:
            压缩包完整路径
        """
        if not filename:
            filename = self.generate_filename()
        
        output_path = os.path.join(output_dir, filename)
        return self.create_zip(source_dir, output_path, progress_callback)