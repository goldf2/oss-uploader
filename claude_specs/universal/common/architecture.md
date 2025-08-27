# 架构设计原则

基于软件工程最佳实践，包括Clean Architecture、SOLID原则、领域驱动设计等成熟理论制定的架构设计规范。

## 核心设计原则

### SOLID原则

#### 单一职责原则 (Single Responsibility Principle)
每个模块、类或函数应该只有一个引起变化的原因。

```python
# 好的设计：职责分离
class EmailValidator:
    """只负责邮箱验证"""
    def validate(self, email: str) -> bool:
        import re
        pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        return bool(re.match(pattern, email))

class EmailSender:
    """只负责邮件发送"""
    def __init__(self, smtp_config: dict):
        self.config = smtp_config
    
    def send(self, to_email: str, subject: str, content: str) -> bool:
        # 邮件发送逻辑
        pass

class NotificationService:
    """组合使用，负责通知流程"""
    def __init__(self, validator: EmailValidator, sender: EmailSender):
        self.validator = validator
        self.sender = sender
    
    def send_notification(self, email: str, subject: str, content: str) -> bool:
        if not self.validator.validate(email):
            raise ValueError(f"无效的邮箱地址: {email}")
        return self.sender.send(email, subject, content)

# 避免：一个类承担太多职责
class EmailService:
    """违反单一职责原则：验证、发送、日志都在一个类中"""
    def send_email(self, email: str, subject: str, content: str) -> bool:
        # 验证邮箱
        if not self._validate_email(email):
            return False
        # 发送邮件
        result = self._send_email(email, subject, content)
        # 记录日志
        self._log_result(email, result)
        return result
```

#### 开放封闭原则 (Open-Closed Principle)
软件实体应该对扩展开放，对修改封闭。

```python
from abc import ABC, abstractmethod
from typing import Dict, Any

# 抽象基类，定义接口
class StorageBackend(ABC):
    @abstractmethod
    def upload(self, local_path: str, remote_path: str) -> Dict[str, Any]:
        pass
    
    @abstractmethod
    def download(self, remote_path: str, local_path: str) -> bool:
        pass

# 具体实现：OSS存储
class OSSStorage(StorageBackend):
    def __init__(self, config: Dict[str, str]):
        self.config = config
    
    def upload(self, local_path: str, remote_path: str) -> Dict[str, Any]:
        # OSS上传逻辑
        return {"success": True, "url": f"https://oss.example.com/{remote_path}"}
    
    def download(self, remote_path: str, local_path: str) -> bool:
        # OSS下载逻辑
        return True

# 具体实现：S3存储
class S3Storage(StorageBackend):
    def __init__(self, config: Dict[str, str]):
        self.config = config
    
    def upload(self, local_path: str, remote_path: str) -> Dict[str, Any]:
        # S3上传逻辑
        return {"success": True, "url": f"https://s3.example.com/{remote_path}"}
    
    def download(self, remote_path: str, local_path: str) -> bool:
        # S3下载逻辑
        return True

# 上传管理器：对扩展开放，对修改封闭
class FileUploader:
    def __init__(self, storage: StorageBackend):
        self.storage = storage  # 依赖抽象而非具体实现
    
    def upload_file(self, local_path: str, remote_path: str) -> Dict[str, Any]:
        # 业务逻辑不需要修改，支持任何StorageBackend实现
        return self.storage.upload(local_path, remote_path)
```

#### 里氏替换原则 (Liskov Substitution Principle)
子类对象应该能够替换父类对象而不破坏程序的正确性。

```python
class Bird:
    def move(self) -> str:
        return "移动"

class FlyingBird(Bird):
    def move(self) -> str:
        return "飞行"
    
    def fly(self) -> str:
        return "在天空中飞翔"

class Penguin(Bird):
    def move(self) -> str:
        return "游泳和走路"  # 企鹅不能飞，但可以正确替换Bird

# 正确的使用方式
def animal_move(bird: Bird) -> None:
    print(f"动物的移动方式: {bird.move()}")

# 任何Bird的子类都可以正确替换
sparrow = FlyingBird()
penguin = Penguin()

animal_move(sparrow)  # 正常工作
animal_move(penguin)  # 也能正常工作，不会破坏程序
```

#### 接口隔离原则 (Interface Segregation Principle)
客户端不应该依赖它不需要的接口。

```python
# 好的设计：接口隔离
from abc import ABC, abstractmethod

class Readable(ABC):
    @abstractmethod
    def read(self, path: str) -> str:
        pass

class Writable(ABC):
    @abstractmethod
    def write(self, path: str, content: str) -> bool:
        pass

class Compressible(ABC):
    @abstractmethod
    def compress(self, source_path: str, target_path: str) -> bool:
        pass

# 文件处理器只实现需要的接口
class FileReader:
    """只需要读功能的类，不用实现不需要的接口"""
    def __init__(self, readable: Readable):
        self.readable = readable
    
    def process_file(self, path: str) -> str:
        return self.readable.read(path).upper()

class BackupManager:
    """需要读取和压缩功能"""
    def __init__(self, readable: Readable, compressible: Compressible):
        self.readable = readable
        self.compressible = compressible
    
    def create_backup(self, source: str, backup: str) -> bool:
        # 先读取验证文件，再压缩
        content = self.readable.read(source)
        if content:
            return self.compressible.compress(source, backup)
        return False

# 避免：胖接口
class FileOperations(ABC):
    """违反接口隔离原则：强迫客户端依赖不需要的方法"""
    @abstractmethod
    def read(self, path: str) -> str:
        pass
    
    @abstractmethod
    def write(self, path: str, content: str) -> bool:
        pass
    
    @abstractmethod
    def compress(self, source: str, target: str) -> bool:
        pass
    
    @abstractmethod
    def encrypt(self, data: str) -> str:
        pass
    
    @abstractmethod
    def send_email(self, recipient: str, content: str) -> bool:
        pass  # 与文件操作无关，不应该在这个接口中
```

#### 依赖反转原则 (Dependency Inversion Principle)
高层模块不应该依赖低层模块，两者都应该依赖抽象。

```python
from abc import ABC, abstractmethod
from typing import List, Dict, Any

# 抽象层
class Logger(ABC):
    @abstractmethod
    def log(self, message: str, level: str = "INFO") -> None:
        pass

class ConfigReader(ABC):
    @abstractmethod
    def read_config(self, path: str) -> Dict[str, Any]:
        pass

class NotificationSender(ABC):
    @abstractmethod
    def send(self, message: str, recipients: List[str]) -> bool:
        pass

# 高层业务逻辑（依赖抽象）
class BackupService:
    """高层业务逻辑，依赖抽象而非具体实现"""
    def __init__(self, logger: Logger, config_reader: ConfigReader, 
                 notification_sender: NotificationSender):
        self.logger = logger
        self.config_reader = config_reader
        self.notification_sender = notification_sender
    
    def perform_backup(self, config_path: str) -> bool:
        try:
            # 读取配置
            config = self.config_reader.read_config(config_path)
            self.logger.log("开始执行备份任务")
            
            # 执行备份逻辑
            success = self._do_backup(config)
            
            if success:
                self.logger.log("备份任务完成")
                self.notification_sender.send("备份成功", config.get("admins", []))
            else:
                self.logger.log("备份任务失败", "ERROR")
                self.notification_sender.send("备份失败", config.get("admins", []))
            
            return success
        except Exception as e:
            self.logger.log(f"备份任务异常: {e}", "ERROR")
            return False
    
    def _do_backup(self, config: Dict[str, Any]) -> bool:
        # 具体的备份逻辑
        return True

# 低层实现（具体的实现细节）
class FileLogger(Logger):
    def __init__(self, log_file: str):
        self.log_file = log_file
    
    def log(self, message: str, level: str = "INFO") -> None:
        with open(self.log_file, 'a') as f:
            f.write(f"[{level}] {message}\n")

class YamlConfigReader(ConfigReader):
    def read_config(self, path: str) -> Dict[str, Any]:
        import yaml
        with open(path, 'r') as f:
            return yaml.safe_load(f)

class EmailNotificationSender(NotificationSender):
    def send(self, message: str, recipients: List[str]) -> bool:
        # 邮件发送逻辑
        return True

# 依赖注入（在应用启动时组装）
def create_backup_service() -> BackupService:
    logger = FileLogger("backup.log")
    config_reader = YamlConfigReader()
    notification_sender = EmailNotificationSender()
    
    return BackupService(logger, config_reader, notification_sender)
```

### DRY原则 (Don't Repeat Yourself)

避免代码重复，每个知识点在系统中应该有且仅有一个权威表示。

```python
# 好的设计：消除重复
class FileValidator:
    """集中处理文件验证逻辑"""
    
    @staticmethod
    def validate_file_exists(file_path: str) -> None:
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
    
    @staticmethod
    def validate_file_readable(file_path: str) -> None:
        if not os.access(file_path, os.R_OK):
            raise PermissionError(f"文件不可读: {file_path}")
    
    @staticmethod
    def validate_file_size(file_path: str, max_size: int) -> None:
        size = os.path.getsize(file_path)
        if size > max_size:
            raise ValueError(f"文件过大: {size} > {max_size}")
    
    @classmethod
    def validate_upload_file(cls, file_path: str, max_size: int = 100*1024*1024) -> None:
        """验证上传文件的完整流程"""
        cls.validate_file_exists(file_path)
        cls.validate_file_readable(file_path)
        cls.validate_file_size(file_path, max_size)

# 使用统一的验证逻辑
class FileUploader:
    def upload(self, file_path: str) -> bool:
        FileValidator.validate_upload_file(file_path)
        # 上传逻辑
        return True

class BackupCreator:
    def create_backup(self, source_files: List[str]) -> bool:
        for file_path in source_files:
            FileValidator.validate_upload_file(file_path)
        # 备份逻辑
        return True

# 避免：重复的验证逻辑
class FileUploader:
    def upload(self, file_path: str) -> bool:
        # 重复的验证代码
        if not os.path.exists(file_path):
            raise FileNotFoundError(f"文件不存在: {file_path}")
        if not os.access(file_path, os.R_OK):
            raise PermissionError(f"文件不可读: {file_path}")
        return True

class BackupCreator:
    def create_backup(self, source_files: List[str]) -> bool:
        for file_path in source_files:
            # 同样的验证代码再次出现
            if not os.path.exists(file_path):
                raise FileNotFoundError(f"文件不存在: {file_path}")
            if not os.access(file_path, os.R_OK):
                raise PermissionError(f"文件不可读: {file_path}")
        return True
```

## 分层架构

### 经典三层架构

```python
# 表示层 (Presentation Layer)
class WebAPI:
    def __init__(self, business_service: BusinessService):
        self.business_service = business_service
    
    def upload_file(self, request: dict) -> dict:
        try:
            file_path = request['file_path']
            result = self.business_service.process_upload(file_path)
            return {"success": True, "data": result}
        except Exception as e:
            return {"success": False, "error": str(e)}

# 业务逻辑层 (Business Logic Layer)
class BusinessService:
    def __init__(self, data_access: DataAccess):
        self.data_access = data_access
    
    def process_upload(self, file_path: str) -> dict:
        # 业务验证
        self._validate_business_rules(file_path)
        
        # 处理业务逻辑
        upload_record = self._create_upload_record(file_path)
        
        # 保存数据
        self.data_access.save_upload_record(upload_record)
        
        return upload_record

    def _validate_business_rules(self, file_path: str) -> None:
        # 业务规则验证
        pass
    
    def _create_upload_record(self, file_path: str) -> dict:
        # 创建业务对象
        return {
            "file_path": file_path,
            "upload_time": datetime.now(),
            "status": "pending"
        }

# 数据访问层 (Data Access Layer)
class DataAccess:
    def save_upload_record(self, record: dict) -> None:
        # 数据持久化逻辑
        pass
    
    def get_upload_record(self, record_id: str) -> dict:
        # 数据查询逻辑
        pass
```

### 六边形架构 (Hexagonal Architecture)

```python
# 领域模型 (Domain)
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

@dataclass
class UploadTask:
    """上传任务领域模型"""
    file_path: str
    destination: str
    created_at: datetime
    status: str = "pending"
    upload_id: Optional[str] = None
    
    def mark_completed(self, upload_id: str) -> None:
        self.status = "completed"
        self.upload_id = upload_id
    
    def mark_failed(self, error_message: str) -> None:
        self.status = "failed"
        self.error_message = error_message

# 端口 (Ports) - 抽象接口
class UploadRepository(ABC):
    @abstractmethod
    def save(self, task: UploadTask) -> None:
        pass
    
    @abstractmethod
    def find_by_id(self, task_id: str) -> Optional[UploadTask]:
        pass

class FileStorage(ABC):
    @abstractmethod
    def upload(self, local_path: str, remote_path: str) -> str:
        pass

class NotificationService(ABC):
    @abstractmethod
    def notify_completion(self, task: UploadTask) -> None:
        pass

# 应用服务 (Application Service)
class UploadApplicationService:
    """应用服务，编排业务流程"""
    def __init__(self, repository: UploadRepository, 
                 storage: FileStorage, 
                 notification: NotificationService):
        self.repository = repository
        self.storage = storage
        self.notification = notification
    
    def upload_file(self, file_path: str, destination: str) -> str:
        # 创建领域对象
        task = UploadTask(
            file_path=file_path,
            destination=destination,
            created_at=datetime.now()
        )
        
        try:
            # 执行上传
            upload_id = self.storage.upload(file_path, destination)
            
            # 更新领域对象状态
            task.mark_completed(upload_id)
            
            # 持久化
            self.repository.save(task)
            
            # 发送通知
            self.notification.notify_completion(task)
            
            return upload_id
            
        except Exception as e:
            task.mark_failed(str(e))
            self.repository.save(task)
            raise

# 适配器 (Adapters) - 具体实现
class DatabaseUploadRepository(UploadRepository):
    def save(self, task: UploadTask) -> None:
        # 数据库保存逻辑
        pass
    
    def find_by_id(self, task_id: str) -> Optional[UploadTask]:
        # 数据库查询逻辑
        pass

class OSSFileStorage(FileStorage):
    def upload(self, local_path: str, remote_path: str) -> str:
        # OSS上传逻辑
        return "oss_upload_id_123"

class EmailNotificationService(NotificationService):
    def notify_completion(self, task: UploadTask) -> None:
        # 邮件通知逻辑
        pass
```

## 模块化设计

### 模块职责分离

```python
# config/ 模块 - 配置管理
class ConfigManager:
    def load_config(self, path: str) -> dict:
        pass
    
    def validate_config(self, config: dict) -> bool:
        pass

# storage/ 模块 - 存储抽象
class StorageProvider:
    def upload(self, source: str, destination: str) -> str:
        pass
    
    def download(self, source: str, destination: str) -> bool:
        pass

# notification/ 模块 - 通知服务
class NotificationManager:
    def send_success_notification(self, details: dict) -> None:
        pass
    
    def send_failure_notification(self, error: Exception) -> None:
        pass

# core/ 模块 - 核心业务逻辑
class BackupService:
    def __init__(self, config: ConfigManager, 
                 storage: StorageProvider,
                 notification: NotificationManager):
        self.config = config
        self.storage = storage
        self.notification = notification
    
    def execute_backup(self) -> bool:
        # 组合各模块完成业务流程
        pass
```

### 依赖方向管理

```
┌─────────────────┐
│   Presentation  │  (CLI, GUI, Web API)
└─────────────────┘
         │
         ▼
┌─────────────────┐
│   Application   │  (Application Services)
└─────────────────┘
         │
         ▼
┌─────────────────┐
│     Domain      │  (Business Logic, Entities)
└─────────────────┘
         ▲
         │
┌─────────────────┐
│  Infrastructure │  (Database, File System, Network)
└─────────────────┘
```

**依赖规则**:
- 外层可以依赖内层
- 内层不能依赖外层
- 领域层是最核心的，不依赖任何外部设施

## 设计模式应用

### 策略模式 (Strategy Pattern)
处理算法族的选择问题。

```python
from abc import ABC, abstractmethod

class CompressionStrategy(ABC):
    @abstractmethod
    def compress(self, source_path: str, target_path: str) -> bool:
        pass

class ZipCompressionStrategy(CompressionStrategy):
    def compress(self, source_path: str, target_path: str) -> bool:
        # ZIP压缩实现
        return True

class TarGzCompressionStrategy(CompressionStrategy):
    def compress(self, source_path: str, target_path: str) -> bool:
        # TAR.GZ压缩实现
        return True

class FileCompressor:
    def __init__(self, strategy: CompressionStrategy):
        self.strategy = strategy
    
    def compress_file(self, source: str, target: str) -> bool:
        return self.strategy.compress(source, target)
    
    def set_strategy(self, strategy: CompressionStrategy) -> None:
        self.strategy = strategy
```

### 工厂模式 (Factory Pattern)
创建对象的统一接口。

```python
class StorageFactory:
    @staticmethod
    def create_storage(storage_type: str, config: dict) -> StorageProvider:
        if storage_type == "oss":
            return OSSStorage(config)
        elif storage_type == "s3":
            return S3Storage(config)
        elif storage_type == "local":
            return LocalStorage(config)
        else:
            raise ValueError(f"不支持的存储类型: {storage_type}")

# 使用工厂创建对象
config = {"endpoint": "...", "access_key": "..."}
storage = StorageFactory.create_storage("oss", config)
```

### 观察者模式 (Observer Pattern)
事件通知机制。

```python
from abc import ABC, abstractmethod
from typing import List

class UploadObserver(ABC):
    @abstractmethod
    def on_upload_start(self, file_path: str) -> None:
        pass
    
    @abstractmethod
    def on_upload_progress(self, file_path: str, progress: float) -> None:
        pass
    
    @abstractmethod
    def on_upload_complete(self, file_path: str, result: dict) -> None:
        pass

class ProgressLogger(UploadObserver):
    def on_upload_start(self, file_path: str) -> None:
        print(f"开始上传: {file_path}")
    
    def on_upload_progress(self, file_path: str, progress: float) -> None:
        print(f"上传进度: {file_path} - {progress:.1%}")
    
    def on_upload_complete(self, file_path: str, result: dict) -> None:
        print(f"上传完成: {file_path} - {result}")

class EmailNotifier(UploadObserver):
    def on_upload_start(self, file_path: str) -> None:
        pass  # 开始时不发邮件
    
    def on_upload_progress(self, file_path: str, progress: float) -> None:
        pass  # 进度更新时不发邮件
    
    def on_upload_complete(self, file_path: str, result: dict) -> None:
        # 只在完成时发邮件通知
        self.send_notification_email(file_path, result)

class FileUploader:
    def __init__(self):
        self.observers: List[UploadObserver] = []
    
    def add_observer(self, observer: UploadObserver) -> None:
        self.observers.append(observer)
    
    def remove_observer(self, observer: UploadObserver) -> None:
        self.observers.remove(observer)
    
    def notify_start(self, file_path: str) -> None:
        for observer in self.observers:
            observer.on_upload_start(file_path)
    
    def notify_progress(self, file_path: str, progress: float) -> None:
        for observer in self.observers:
            observer.on_upload_progress(file_path, progress)
    
    def notify_complete(self, file_path: str, result: dict) -> None:
        for observer in self.observers:
            observer.on_upload_complete(file_path, result)
    
    def upload(self, file_path: str) -> dict:
        self.notify_start(file_path)
        
        # 模拟上传过程
        for i in range(0, 101, 10):
            self.notify_progress(file_path, i / 100)
        
        result = {"success": True, "url": "https://example.com/file"}
        self.notify_complete(file_path, result)
        return result
```

## 架构质量评估

### 可维护性指标
- **模块耦合度**：模块间依赖的紧密程度
- **模块内聚度**：模块内部功能的相关程度
- **复杂度控制**：圈复杂度、认知复杂度
- **测试覆盖率**：代码的测试覆盖程度

### 可扩展性评估
- **新功能添加**：添加新功能需要修改的模块数量
- **接口稳定性**：公开接口的变更频率
- **配置灵活性**：通过配置改变行为的能力

### 性能考虑
- **响应时间**：关键操作的执行时间
- **吞吐量**：单位时间内处理的请求数
- **资源使用**：CPU、内存、存储的使用效率
- **可伸缩性**：系统处理负载增长的能力

---

**版本**: v1.0.0  
**创建日期**: 2024-12-24  
**最后更新**: 2024-12-24  
**适用范围**: 所有软件架构设计  
**依赖规范**: base.md, code_quality.md