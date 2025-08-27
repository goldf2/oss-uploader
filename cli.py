#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
OSS上传工具 - 命令行版本

这个模块提供OSS自动上传工具的命令行界面(CLI)版本，主要功能包括：
- 命令行参数解析和处理
- 配置文件的创建、验证和管理
- 备份任务的执行和监控
- OSS连接测试和状态检查
- 详细的日志输出和错误处理

主要特性：
1. 丰富的命令行参数支持，覆盖所有常用操作
2. 交互式配置验证，提供清晰的状态反馈
3. 灵活的参数覆盖机制，可在运行时调整配置
4. 完整的错误处理和用户友好的提示信息
5. 支持详细输出模式，便于调试和监控

使用场景：
- 服务器环境的自动化备份脚本
- CI/CD流水线中的文件上传任务
- 批量文件处理和定期备份作业
- 配置管理和系统维护操作

命令示例：
1. 初始化配置：cli.py --init
2. 执行备份：cli.py --execute
3. 验证配置：cli.py --validate
4. 测试连接：cli.py --test-oss
"""

import os
import sys
import argparse
import logging
from datetime import datetime

from core.config import Config
from core.scheduler import BackupTask
from core import __version__


def setup_logging(log_level="INFO"):
    """
    设置命令行日志系统
    
    配置双重输出的日志系统，同时输出到文件和控制台。
    为CLI版本提供合适的日志格式和输出策略。
    
    Args:
        log_level: 日志级别字符串，支持DEBUG、INFO、WARNING、ERROR等
                  默认为"INFO"级别
    
    日志配置：
    - 文件输出：backup_cli.log，UTF-8编码，持久化保存所有日志
    - 控制台输出：实时显示，便于用户监控执行过程
    - 日志格式：时间戳 - 日志级别 - 消息内容
    
    Note:
        文件日志会累积保存，建议定期清理或使用日志轮转
    """
    # 配置日志系统，使用basicConfig进行基础设置
    logging.basicConfig(
        # 动态设置日志级别，使用getattr从logging模块获取对应的级别常量
        level=getattr(logging, log_level.upper()),
        
        # 设置日志消息格式：时间戳 - 级别 - 消息
        format='%(asctime)s - %(levelname)s - %(message)s',
        
        # 配置双重输出处理器
        handlers=[
            # 文件处理器：将日志保存到backup_cli.log文件，使用UTF-8编码
            logging.FileHandler('backup_cli.log', encoding='utf-8'),
            # 控制台处理器：将日志实时输出到控制台
            logging.StreamHandler()
        ]
    )


def format_size(size_bytes):
    """
    格式化文件大小显示
    
    将字节数转换为人类可读的文件大小格式。
    使用1024作为换算单位，符合计算机存储的二进制标准。
    
    Args:
        size_bytes: 文件大小（字节数）
        
    Returns:
        str: 格式化后的大小字符串，如"1.5 MB"、"256 KB"等
        
    Examples:
        >>> format_size(1024)
        '1.0 KB'
        >>> format_size(1048576)
        '1.0 MB'
        >>> format_size(0)
        '0 B'
    """
    # 处理零字节的特殊情况
    if size_bytes == 0:
        return "0 B"
    
    # 定义文件大小单位数组，从字节到TB
    size_names = ["B", "KB", "MB", "GB", "TB"]
    
    # 动态导入math模块（也可以在文件顶部导入）
    import math
    
    # 计算合适的单位级别：log₁₀₂₄(size_bytes)
    # 例如：1024字节 → log₁₀₂₄(1024) = 1 → 对应KB级别
    i = int(math.floor(math.log(size_bytes, 1024)))
    
    # 计算除数：1024^i
    p = math.pow(1024, i)
    
    # 计算实际数值并四舍五入到2位小数
    s = round(size_bytes / p, 2)
    
    # 返回格式化的字符串
    return f"{s} {size_names[i]}"


def execute_backup(config_path="config.yaml", source_dir=None, output_dir=None, 
                  oss_prefix=None, verbose=False):
    """
    执行备份任务
    
    Args:
        config_path: 配置文件路径
        source_dir: 源目录（可选，覆盖配置文件）
        output_dir: 输出目录（可选，覆盖配置文件）
        oss_prefix: OSS前缀（可选，覆盖配置文件）
        verbose: 详细输出
    """
    if verbose:
        setup_logging("DEBUG")
    else:
        setup_logging("INFO")
    
    logger = logging.getLogger(__name__)
    
    try:
        # 检查配置文件
        if not os.path.exists(config_path):
            logger.error(f"配置文件不存在: {config_path}")
            logger.info("使用 --init 参数创建默认配置文件")
            return False
        
        # 加载配置
        config = Config(config_path)
        
        # 覆盖配置参数
        if source_dir:
            config.set('paths.source_dir', source_dir)
        if output_dir:
            config.set('paths.output_dir', output_dir)
        if oss_prefix:
            config.set('paths.oss_prefix', oss_prefix)
        
        # 验证配置
        if not config.validate_config():
            logger.error("配置验证失败，请检查OSS配置")
            return False
        
        # 检查源目录
        paths_config = config.get_paths_config()
        if not os.path.exists(paths_config['source_dir']):
            logger.error(f"源目录不存在: {paths_config['source_dir']}")
            return False
        
        logger.info("开始执行备份任务...")
        logger.info(f"源目录: {paths_config['source_dir']}")
        logger.info(f"输出目录: {paths_config['output_dir']}")
        logger.info(f"OSS前缀: {paths_config['oss_prefix']}")
        
        # 创建备份任务并执行
        backup_task = BackupTask(config_path)
        result = backup_task.execute()
        
        if result['success']:
            logger.info("=" * 50)
            logger.info("备份任务执行成功!")
            logger.info(f"文件名: {result['filename']}")
            logger.info(f"OSS路径: {result['oss_key']}")
            logger.info(f"文件大小: {format_size(result['file_size'])}")
            if 'url' in result:
                logger.info(f"访问URL: {result['url']}")
            logger.info("=" * 50)
            return True
        else:
            logger.error("备份任务执行失败!")
            logger.error(f"错误信息: {result.get('error', '未知错误')}")
            return False
            
    except KeyboardInterrupt:
        logger.info("用户取消操作")
        return False
    except Exception as e:
        logger.error(f"执行备份时发生错误: {e}")
        return False


def init_config(config_path="config.yaml", force=False):
    """
    初始化配置文件
    
    Args:
        config_path: 配置文件路径
        force: 是否强制覆盖现有配置
    """
    if os.path.exists(config_path) and not force:
        print(f"配置文件已存在: {config_path}")
        print("使用 --force 参数强制覆盖")
        return False
    
    try:
        config = Config(config_path)
        config.create_default_config()
        print(f"默认配置文件已创建: {config_path}")
        print("请编辑配置文件，设置您的OSS信息")
        return True
    except Exception as e:
        print(f"创建配置文件失败: {e}")
        return False


def validate_config(config_path="config.yaml"):
    """
    验证配置文件
    
    Args:
        config_path: 配置文件路径
    """
    if not os.path.exists(config_path):
        print(f"配置文件不存在: {config_path}")
        return False
    
    try:
        config = Config(config_path)
        
        print("=" * 50)
        print("配置文件验证结果")
        print("=" * 50)
        
        # 验证基本配置
        if config.validate_config():
            print("✓ OSS配置有效")
        else:
            print("✗ OSS配置无效，请检查以下项目:")
            print("  - endpoint")
            print("  - access_key_id")
            print("  - access_key_secret")
            print("  - bucket_name")
        
        # 检查路径配置
        paths_config = config.get_paths_config()
        print(f"源目录: {paths_config['source_dir']}", end="")
        if os.path.exists(paths_config['source_dir']):
            print(" ✓")
        else:
            print(" ✗ (目录不存在)")
        
        print(f"输出目录: {paths_config['output_dir']}", end="")
        if os.path.exists(paths_config['output_dir']):
            print(" ✓")
        else:
            print(" ✗ (将自动创建)")
        
        print(f"OSS前缀: {paths_config['oss_prefix']}")
        
        # 检查压缩配置
        compress_config = config.get_compress_config()
        print(f"压缩格式: {compress_config['format']}")
        print(f"排除模式: {len(compress_config['exclude_patterns'])} 项")
        
        # 检查定时配置
        schedule_config = config.get_schedule_config()
        print(f"定时任务: {'启用' if schedule_config['enabled'] else '禁用'}")
        if schedule_config['enabled']:
            print(f"定时类型: {schedule_config['type']}")
            if schedule_config['type'] == 'interval':
                print(f"间隔时间: 每 {schedule_config['interval']['hours']} 小时")
            elif schedule_config['type'] == 'cron':
                print(f"Cron设置: {schedule_config['cron']['hour']:02d}:{schedule_config['cron']['minute']:02d} 每日")
        
        print("=" * 50)
        return True
        
    except Exception as e:
        print(f"验证配置文件失败: {e}")
        return False


def test_oss_connection(config_path="config.yaml"):
    """
    测试OSS连接
    
    Args:
        config_path: 配置文件路径
    """
    if not os.path.exists(config_path):
        print(f"配置文件不存在: {config_path}")
        return False
    
    try:
        config = Config(config_path)
        oss_config = config.get_oss_config()
        
        print("正在测试OSS连接...")
        print(f"Endpoint: {oss_config['endpoint']}")
        print(f"Bucket: {oss_config['bucket_name']}")
        
        from core.uploader import OSSUploader
        uploader = OSSUploader(**oss_config)
        
        if uploader.test_connection():
            print("✓ OSS连接测试成功!")
            return True
        else:
            print("✗ OSS连接测试失败!")
            return False
            
    except Exception as e:
        print(f"OSS连接测试失败: {e}")
        return False


def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="OSS自动上传工具 - 命令行版本",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
使用示例:
  %(prog)s --init                    # 创建默认配置文件
  %(prog)s --execute                 # 执行备份任务
  %(prog)s --execute --verbose       # 详细输出模式执行
  %(prog)s --validate                # 验证配置文件
  %(prog)s --test-oss                # 测试OSS连接
  %(prog)s --execute --source /data  # 指定源目录执行备份
        """
    )
    
    # 添加参数
    parser.add_argument('--config', '-c', default='config.yaml',
                       help='配置文件路径 (默认: config.yaml)')
    
    parser.add_argument('--init', action='store_true',
                       help='创建默认配置文件')
    
    parser.add_argument('--force', action='store_true',
                       help='强制覆盖现有配置文件')
    
    parser.add_argument('--execute', '-e', action='store_true',
                       help='执行备份任务')
    
    parser.add_argument('--validate', action='store_true',
                       help='验证配置文件')
    
    parser.add_argument('--test-oss', action='store_true',
                       help='测试OSS连接')
    
    parser.add_argument('--source', '-s',
                       help='源目录路径（覆盖配置文件设置）')
    
    parser.add_argument('--output', '-o',
                       help='输出目录路径（覆盖配置文件设置）')
    
    parser.add_argument('--prefix', '-p',
                       help='OSS前缀（覆盖配置文件设置）')
    
    parser.add_argument('--verbose', '-v', action='store_true',
                       help='详细输出模式')
    
    parser.add_argument('--version', action='version',
                       version=f'OSS上传工具 v{__version__}')
    
    # 解析参数
    args = parser.parse_args()
    
    # 如果没有指定任何操作，显示帮助
    if not any([args.init, args.execute, args.validate, args.test_oss]):
        parser.print_help()
        return
    
    # 执行对应操作
    success = True
    
    if args.init:
        success = init_config(args.config, args.force) and success
    
    if args.validate:
        success = validate_config(args.config) and success
    
    if args.test_oss:
        success = test_oss_connection(args.config) and success
    
    if args.execute:
        success = execute_backup(
            config_path=args.config,
            source_dir=args.source,
            output_dir=args.output,
            oss_prefix=args.prefix,
            verbose=args.verbose
        ) and success
    
    # 设置退出代码
    sys.exit(0 if success else 1)


if __name__ == "__main__":
    main()