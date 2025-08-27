# 代码质量标准

基于Google Style Guide、Airbnb编码规范等业界最佳实践制定的通用代码质量标准。

## 命名约定

### 通用原则
- **描述性命名**：名称应清晰表达其用途和意图
- **避免缩写**：除非是广泛接受的缩写（如HTML、URL、API）
- **一致性**：在同一项目中保持命名风格的一致性
- **避免误导**：不要使用可能引起误解的名称

### 不同语言的命名规范

#### Python命名规范
```python
# 变量和函数：snake_case
user_name = "张三"
def get_user_data():
    pass

# 类名：PascalCase
class UserManager:
    pass

# 常量：UPPER_SNAKE_CASE
MAX_RETRY_COUNT = 3
DEFAULT_CONFIG_PATH = "config.yaml"

# 私有成员：前导下划线
class MyClass:
    def __init__(self):
        self._private_var = None
        self.__very_private_var = None
```

#### JavaScript命名规范
```javascript
// 变量和函数：camelCase
const userName = "张三";
function getUserData() {}

// 类名：PascalCase
class UserManager {}

// 常量：UPPER_SNAKE_CASE
const MAX_RETRY_COUNT = 3;
const DEFAULT_CONFIG_PATH = "config.json";

// 私有成员：前导下划线（约定）
class MyClass {
    constructor() {
        this._privateVar = null;
    }
}
```

### 具体命名指导

#### 布尔变量
```python
# 推荐：使用is/has/can/should前缀
is_valid = True
has_permission = False
can_edit = True
should_retry = False

# 避免：模糊的布尔名称
flag = True  # 不好
status = False  # 不好
```

#### 函数命名
```python
# 动词开头，表明函数的操作
def calculate_total_price():
    pass

def validate_user_input():
    pass

def send_notification_email():
    pass

# 避免：名词开头或模糊的动词
def price():  # 不好，应该是get_price()或calculate_price()
    pass

def process():  # 不好，太模糊
    pass
```

#### 类和模块命名
```python
# 类名：名词，表示实体
class EmailSender:
    pass

class ConfigurationManager:
    pass

# 模块名：简洁的名词或动词
# email_utils.py
# config_loader.py
# data_processor.py
```

## 代码结构与组织

### 文件结构
```python
#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
模块文档字符串
简要描述模块的功能和用途
"""

# 标准库导入
import os
import sys
from datetime import datetime

# 第三方库导入
import requests
import yaml

# 本地模块导入
from .config import Config
from .utils import format_size

# 常量定义
MAX_FILE_SIZE = 100 * 1024 * 1024  # 100MB
DEFAULT_TIMEOUT = 30

# 类定义
class MyClass:
    pass

# 函数定义
def my_function():
    pass

# 主程序入口
if __name__ == "__main__":
    main()
```

### 函数设计原则

#### 单一职责原则
```python
# 好的示例：函数职责单一
def validate_email_format(email: str) -> bool:
    """验证邮箱格式是否正确"""
    import re
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email))

def send_email(to_email: str, subject: str, content: str) -> bool:
    """发送邮件"""
    # 发送邮件的逻辑
    pass

# 避免：一个函数做太多事情
def process_email(email: str, subject: str, content: str) -> bool:
    """验证并发送邮件"""  # 违反单一职责原则
    # 验证邮箱
    if not validate_email_format(email):
        return False
    # 发送邮件
    return send_email(email, subject, content)
```

#### 函数长度控制
- **推荐长度**：20-30行以内
- **最大长度**：50行
- **超长处理**：拆分为多个子函数

#### 参数设计
```python
# 推荐：参数数量适中，有默认值
def create_backup(source_dir: str, 
                  output_dir: str = "./backup",
                  compress: bool = True,
                  exclude_patterns: List[str] = None) -> str:
    if exclude_patterns is None:
        exclude_patterns = []
    pass

# 避免：参数过多
def create_backup(source, output, compress, exclude1, exclude2, 
                 exclude3, format, level, timeout):  # 参数过多
    pass

# 推荐：使用配置对象
@dataclass
class BackupConfig:
    source_dir: str
    output_dir: str = "./backup"
    compress: bool = True
    exclude_patterns: List[str] = field(default_factory=list)

def create_backup(config: BackupConfig) -> str:
    pass
```

## 注释和文档

### 文档字符串规范

#### Python文档字符串
```python
def upload_file(file_path: str, remote_path: str, 
                progress_callback: Optional[Callable] = None) -> Dict[str, Any]:
    """
    上传文件到远程存储
    
    这个函数将本地文件上传到指定的远程路径，支持进度回调。
    大文件会自动使用分片上传以提高可靠性。
    
    Args:
        file_path: 本地文件的完整路径，文件必须存在
        remote_path: 远程存储的目标路径
        progress_callback: 可选的进度回调函数，接收(已上传字节数, 总字节数)参数
        
    Returns:
        Dict[str, Any]: 上传结果信息
            - success (bool): 上传是否成功
            - file_size (int): 文件大小（字节）
            - remote_url (str): 远程访问URL
            
    Raises:
        FileNotFoundError: 当本地文件不存在时抛出
        UploadError: 当上传过程中发生错误时抛出
        
    Examples:
        >>> result = upload_file("/path/to/file.txt", "remote/file.txt")
        >>> print(f"上传成功: {result['success']}")
        
        >>> def show_progress(uploaded, total):
        ...     print(f"进度: {uploaded/total*100:.1f}%")
        >>> upload_file("/path/to/big_file.zip", "remote/big_file.zip", show_progress)
    """
    pass
```

#### 类文档字符串
```python
class FileUploader:
    """
    文件上传管理器
    
    这个类负责处理各种文件上传任务，支持多种存储后端和上传策略。
    提供统一的上传接口和进度监控功能。
    
    主要功能：
    - 支持多种存储后端（OSS、S3、FTP等）
    - 自动选择上传策略（简单上传、分片上传）
    - 提供详细的上传进度和状态反馈
    - 支持断点续传和失败重试
    
    使用示例：
        >>> uploader = FileUploader(backend="oss", config=oss_config)
        >>> result = uploader.upload("/local/file.txt", "/remote/file.txt")
        >>> if result['success']:
        ...     print(f"文件上传成功: {result['remote_url']}")
    
    Attributes:
        backend_type: 存储后端类型
        config: 后端配置信息
        max_retry: 最大重试次数
        timeout: 上传超时时间（秒）
    """
    
    def __init__(self, backend: str, config: Dict[str, Any]):
        """
        初始化文件上传器
        
        Args:
            backend: 存储后端类型，如'oss'、's3'、'ftp'
            config: 后端特定的配置字典
        """
        pass
```

### 代码注释规范

#### 好的注释示例
```python
def calculate_backup_size(source_dir: str, exclude_patterns: List[str]) -> int:
    """计算备份文件的预估大小"""
    total_size = 0
    
    # 遍历源目录，统计所有需要备份的文件大小
    for root, dirs, files in os.walk(source_dir):
        # 过滤掉被排除的目录，避免不必要的遍历
        dirs[:] = [d for d in dirs if not should_exclude(d, exclude_patterns)]
        
        for file in files:
            file_path = os.path.join(root, file)
            
            # 跳过符合排除模式的文件
            if should_exclude(file_path, exclude_patterns):
                continue
                
            try:
                # 累加文件大小，处理可能的权限错误
                file_size = os.path.getsize(file_path)
                total_size += file_size
            except OSError:
                # 忽略无法访问的文件（如权限不足）
                continue
    
    # 考虑压缩率，ZIP压缩通常能达到30-70%的压缩率
    # 这里使用保守估计50%
    estimated_compressed_size = int(total_size * 0.5)
    
    return estimated_compressed_size
```

#### 避免的注释模式
```python
# 不好的注释：说明显而易见的事情
x = x + 1  # 增加x的值

# 不好的注释：过时的注释
# TODO: 这个功能将在下个版本实现（注释写于2年前，功能已实现）

# 不好的注释：误导性注释
def get_users():
    """获取所有用户"""
    return get_active_users()  # 实际只返回活跃用户，注释与实现不符
```

## 错误处理

### 异常处理原则

#### 具体异常优于通用异常
```python
# 推荐：抛出具体的异常
class ConfigFileNotFoundError(Exception):
    """配置文件未找到异常"""
    pass

class InvalidConfigFormatError(Exception):
    """配置文件格式无效异常"""
    pass

def load_config(config_path: str) -> dict:
    if not os.path.exists(config_path):
        raise ConfigFileNotFoundError(f"配置文件不存在: {config_path}")
    
    try:
        with open(config_path, 'r') as f:
            return yaml.safe_load(f)
    except yaml.YAMLError as e:
        raise InvalidConfigFormatError(f"配置文件格式错误: {e}")

# 避免：使用过于通用的异常
def load_config(config_path: str) -> dict:
    if not os.path.exists(config_path):
        raise Exception("配置文件问题")  # 太模糊
```

#### 异常信息应该有用
```python
# 推荐：提供有用的错误信息
def upload_file(file_path: str, remote_path: str) -> None:
    try:
        with open(file_path, 'rb') as f:
            # 上传逻辑
            pass
    except FileNotFoundError:
        raise FileNotFoundError(
            f"无法找到要上传的文件: {file_path}。"
            f"请检查文件路径是否正确，以及是否有读取权限。"
        )
    except PermissionError:
        raise PermissionError(
            f"没有权限读取文件: {file_path}。"
            f"请检查文件权限设置。"
        )

# 避免：模糊的错误信息
def upload_file(file_path: str, remote_path: str) -> None:
    try:
        with open(file_path, 'rb') as f:
            pass
    except Exception as e:
        raise Exception("文件操作失败")  # 信息不够详细
```

### 资源管理

#### 使用上下文管理器
```python
# 推荐：使用with语句确保资源释放
def process_file(file_path: str) -> str:
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()
        # 文件会自动关闭，即使发生异常
        return process_content(content)

# 推荐：自定义上下文管理器
class DatabaseConnection:
    def __enter__(self):
        self.conn = create_connection()
        return self.conn
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        self.conn.close()

with DatabaseConnection() as conn:
    # 数据库操作
    pass  # 连接会自动关闭
```

## 性能考虑

### 算法复杂度
- **时间复杂度**：优先选择O(n)或O(log n)的算法
- **空间复杂度**：避免不必要的内存占用
- **权衡**：在时间和空间之间找到合适的平衡点

### 常见性能陷阱
```python
# 避免：在循环中进行重复计算
def process_items(items: List[str]) -> List[str]:
    results = []
    for item in items:
        # 每次循环都调用expensive_function，效率低
        if expensive_function() > 10:
            results.append(item.upper())
    return results

# 推荐：将重复计算提取到循环外
def process_items(items: List[str]) -> List[str]:
    threshold = expensive_function()  # 只计算一次
    results = []
    for item in items:
        if threshold > 10:
            results.append(item.upper())
    return results

# 推荐：使用列表推导或生成器
def process_items(items: List[str]) -> List[str]:
    threshold = expensive_function()
    return [item.upper() for item in items if threshold > 10]
```

## 代码审查清单

### 功能正确性
- [ ] 代码实现符合需求规格
- [ ] 处理了所有边界条件
- [ ] 异常情况有适当的处理
- [ ] 输入验证充分

### 代码质量
- [ ] 命名清晰且一致
- [ ] 函数职责单一，长度适中
- [ ] 代码结构清晰，逻辑易懂
- [ ] 注释和文档完整准确

### 性能与安全
- [ ] 没有明显的性能瓶颈
- [ ] 资源使用合理，无内存泄漏
- [ ] 输入验证防止安全漏洞
- [ ] 敏感信息处理安全

### 可维护性
- [ ] 代码遵循项目约定
- [ ] 易于测试和调试
- [ ] 变更对系统影响最小
- [ ] 文档更新及时

---

**版本**: v1.0.0  
**创建日期**: 2024-12-24  
**最后更新**: 2024-12-24  
**适用范围**: 所有编程语言项目  
**依赖规范**: base.md