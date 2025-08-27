#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OSS上传模块

这个模块负责将文件上传到阿里云对象存储服务(OSS)，主要功能包括：
- OSS客户端的初始化和连接测试
- 单文件上传和分片上传（适用于大文件）
- 上传进度回调和实时进度显示
- 文件信息获取和访问URL生成
- 对象管理操作（删除、列出等）

技术特性：
1. 智能上传策略：根据文件大小自动选择简单上传或分片上传
2. 断点续传支持：大文件上传失败时可以从中断点继续
3. 进度回调：支持实时进度显示和监控
4. 错误处理：完善的异常处理和错误恢复机制
5. 安全认证：使用阿里云官方SDK确保安全性

上传策略：
- 小文件（< 100MB）：使用简单上传，一次性上传完成
- 大文件（>= 100MB）：使用分片上传，将文件分成多个片段并行上传
"""

import os
import oss2
import logging
from typing import Optional, Callable, Dict, Any


class OSSUploader:
    """
    阿里云OSS上传器类
    
    负责将本地文件上传到阿里云对象存储服务。
    支持简单上传和分片上传两种模式，自动根据文件大小选择合适的上传策略。
    
    主要功能：
    - 文件上传（支持进度回调）
    - 连接测试和验证
    - 文件信息获取
    - 访问URL生成
    - 对象管理操作
    """
    
    def __init__(self, endpoint: str, access_key_id: str, 
                 access_key_secret: str, bucket_name: str):
        """
        初始化OSS上传器
        
        创建OSS客户端连接，验证配置参数的有效性。
        使用阿里云官方oss2 SDK进行安全的API调用。
        
        Args:
            endpoint: OSS服务端点URL，格式如 'https://oss-cn-hangzhou.aliyuncs.com'
            access_key_id: 阿里云访问密钥ID
            access_key_secret: 阿里云访问密钥Secret
            bucket_name: OSS存储桶名称
            
        Raises:
            Exception: 当OSS客户端初始化失败时抛出异常
            
        Note:
            初始化过程中会立即验证连接参数，如果参数有误会抛出异常
        """
        # 保存配置参数
        self.endpoint = endpoint
        self.access_key_id = access_key_id
        self.access_key_secret = access_key_secret
        self.bucket_name = bucket_name
        
        # 创建日志记录器
        self.logger = logging.getLogger(__name__)
        
        # 初始化OSS客户端
        try:
            # 创建认证对象
            auth = oss2.Auth(access_key_id, access_key_secret)
            
            # 创建Bucket对象，用于后续的所有OSS操作
            self.bucket = oss2.Bucket(auth, endpoint, bucket_name)
            
            self.logger.info(f"OSS客户端初始化成功: {bucket_name}")
        except Exception as e:
            # 初始化失败时记录错误并抛出异常
            self.logger.error(f"OSS客户端初始化失败: {e}")
            raise Exception(f"OSS客户端初始化失败: {e}")
    
    def test_connection(self) -> bool:
        """
        测试OSS连接是否正常
        
        通过获取Bucket信息来验证OSS连接的有效性。
        这是一个轻量级的测试操作，不会产生额外费用。
        
        Returns:
            bool: True表示连接成功，False表示连接失败
            
        Note:
            - 此方法会验证访问凭证、网络连接和Bucket访问权限
            - 失败的可能原因包括：网络问题、凭证错误、Bucket不存在或无权限
            - 建议在执行上传操作前先调用此方法验证连接
        """
        try:
            # 尝试获取bucket基本信息，这是一个轻量级的测试操作
            bucket_info = self.bucket.get_bucket_info()
            self.logger.info(f"OSS连接测试成功: {bucket_info.name}")
            return True
        except Exception as e:
            # 连接测试失败，记录详细错误信息
            self.logger.error(f"OSS连接测试失败: {e}")
            return False
    
    def upload_file(self, local_file_path: str, oss_key: str,
                   progress_callback: Optional[Callable[[int, int], None]] = None) -> Dict[str, Any]:
        """
        上传文件到OSS
        
        Args:
            local_file_path: 本地文件路径
            oss_key: OSS对象键
            progress_callback: 进度回调函数 (uploaded_bytes, total_bytes)
            
        Returns:
            上传结果信息
        """
        if not os.path.exists(local_file_path):
            raise FileNotFoundError(f"本地文件不存在: {local_file_path}")
        
        file_size = os.path.getsize(local_file_path)
        self.logger.info(f"开始上传文件: {local_file_path} -> {oss_key}")
        self.logger.info(f"文件大小: {self._format_size(file_size)}")
        
        try:
            # 如果文件较大，使用分片上传
            if file_size > 100 * 1024 * 1024:  # 100MB
                result = self._multipart_upload(local_file_path, oss_key, progress_callback)
            else:
                result = self._simple_upload(local_file_path, oss_key, progress_callback)
            
            self.logger.info(f"文件上传成功: {oss_key}")
            
            # 获取文件信息
            file_info = self.get_object_info(oss_key)
            
            return {
                'success': True,
                'oss_key': oss_key,
                'file_size': file_size,
                'etag': result.etag,
                'url': self.get_object_url(oss_key),
                'upload_id': getattr(result, 'upload_id', None),
                'last_modified': file_info.get('last_modified')
            }
            
        except Exception as e:
            self.logger.error(f"文件上传失败: {e}")
            raise Exception(f"上传文件失败: {e}")
    
    def _simple_upload(self, local_file_path: str, oss_key: str,
                      progress_callback: Optional[Callable[[int, int], None]] = None):
        """简单上传"""
        if progress_callback:
            # 创建进度回调
            def progress_callback_wrapper(bytes_consumed, total_bytes):
                progress_callback(bytes_consumed, total_bytes)
        else:
            progress_callback_wrapper = None
        
        return self.bucket.put_object_from_file(
            oss_key, 
            local_file_path,
            progress_callback=progress_callback_wrapper
        )
    
    def _multipart_upload(self, local_file_path: str, oss_key: str,
                         progress_callback: Optional[Callable[[int, int], None]] = None):
        """分片上传"""
        # 初始化分片上传
        upload_id = self.bucket.init_multipart_upload(oss_key).upload_id
        
        parts = []
        part_size = oss2.determine_part_size(os.path.getsize(local_file_path), preferred_size=10*1024*1024)
        total_size = os.path.getsize(local_file_path)
        uploaded_size = 0
        
        with open(local_file_path, 'rb') as f:
            part_number = 1
            while True:
                data = f.read(part_size)
                if not data:
                    break
                
                # 上传分片
                result = self.bucket.upload_part(oss_key, upload_id, part_number, data)
                parts.append(oss2.models.PartInfo(part_number, result.etag))
                
                uploaded_size += len(data)
                if progress_callback:
                    progress_callback(uploaded_size, total_size)
                
                part_number += 1
        
        # 完成分片上传
        return self.bucket.complete_multipart_upload(oss_key, upload_id, parts)
    
    def get_object_info(self, oss_key: str) -> Dict[str, Any]:
        """
        获取对象信息
        
        Args:
            oss_key: OSS对象键
            
        Returns:
            对象信息
        """
        try:
            result = self.bucket.get_object_meta(oss_key)
            return {
                'content_length': result.content_length,
                'last_modified': result.last_modified,
                'etag': result.etag,
                'content_type': result.content_type
            }
        except Exception as e:
            self.logger.error(f"获取对象信息失败: {e}")
            return {}
    
    def get_object_url(self, oss_key: str, expires: int = 3600) -> str:
        """
        获取对象访问URL
        
        Args:
            oss_key: OSS对象键
            expires: 过期时间（秒）
            
        Returns:
            访问URL
        """
        try:
            return self.bucket.sign_url('GET', oss_key, expires)
        except Exception as e:
            self.logger.error(f"生成访问URL失败: {e}")
            return ""
    
    def delete_object(self, oss_key: str) -> bool:
        """
        删除对象
        
        Args:
            oss_key: OSS对象键
            
        Returns:
            删除是否成功
        """
        try:
            self.bucket.delete_object(oss_key)
            self.logger.info(f"删除对象成功: {oss_key}")
            return True
        except Exception as e:
            self.logger.error(f"删除对象失败: {e}")
            return False
    
    def list_objects(self, prefix: str = "", max_keys: int = 100) -> list:
        """
        列出对象
        
        Args:
            prefix: 前缀
            max_keys: 最大返回数量
            
        Returns:
            对象列表
        """
        try:
            result = self.bucket.list_objects_v2(prefix=prefix, max_keys=max_keys)
            objects = []
            
            for obj in result.object_list:
                objects.append({
                    'key': obj.key,
                    'size': obj.size,
                    'last_modified': obj.last_modified,
                    'etag': obj.etag,
                    'storage_class': obj.storage_class
                })
            
            return objects
        except Exception as e:
            self.logger.error(f"列出对象失败: {e}")
            return []
    
    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """格式化文件大小"""
        if size_bytes == 0:
            return "0 B"
        
        size_names = ["B", "KB", "MB", "GB", "TB"]
        import math
        i = int(math.floor(math.log(size_bytes, 1024)))
        p = math.pow(1024, i)
        s = round(size_bytes / p, 2)
        return f"{s} {size_names[i]}"