# 通用开发规范库

这是一个基于业界最佳实践的通用开发规范库，旨在提供标准化、可复用的开发指导。

## 规范体系架构

```
universal/
├── common/                    # 基础通用规范
│   ├── base.md               # 核心开发流程
│   ├── code_quality.md       # 代码质量标准
│   ├── architecture.md       # 架构设计原则
│   ├── security.md           # 安全开发规范
│   ├── testing.md            # 测试策略标准
│   └── documentation.md      # 文档编写规范
├── application_types/         # 应用类型专门规范
│   ├── desktop_app.md        # 桌面应用开发
│   ├── cli_tool.md           # 命令行工具开发
│   ├── web_service.md        # Web服务开发
│   ├── daemon_service.md     # 后台服务开发
│   ├── microservice.md       # 微服务架构
│   └── hybrid_app.md         # 混合应用开发
├── deployment/                # 部署环境规范
│   ├── standalone.md         # 单机部署
│   ├── distributed.md        # 分布式部署
│   └── cloud_native.md       # 云原生部署
├── tech_stacks/               # 技术栈专门规范
│   ├── python.md             # Python开发规范
│   ├── javascript.md         # JavaScript开发规范
│   └── database.md           # 数据库设计规范
└── backup/                    # 历史版本备份
```

## 规范特色

### 基于成熟标准
- **Google Style Guides** - 代码风格和最佳实践
- **Airbnb Style Guide** - JavaScript/Python编码规范
- **12-Factor App** - 现代应用开发方法论
- **Clean Architecture** - 软件架构设计原则
- **DevOps Best Practices** - 部署和运维标准

### 适配中国开发环境
- 中文注释和文档规范
- 国内云服务集成指导
- 中国法律法规合规要求
- 本土化开发工具链支持

### 保持通用性
- 语言无关的设计原则
- 跨平台兼容性考虑
- 可扩展的规范框架
- 模块化规范组织

## 使用方式

### 1. 选择基础规范
从 `common/` 目录选择适用的基础规范：
- 所有项目必读：`base.md`
- 代码质量要求：`code_quality.md`
- 架构设计指导：`architecture.md`

### 2. 选择应用类型规范
根据项目类型选择对应规范：
- 桌面GUI应用 → `application_types/desktop_app.md`
- 命令行工具 → `application_types/cli_tool.md`
- Web API服务 → `application_types/web_service.md`
- 混合类型应用 → 组合多个规范

### 3. 选择部署环境规范
根据部署方式选择：
- 单机部署 → `deployment/standalone.md`
- 分布式系统 → `deployment/distributed.md`
- 容器化部署 → `deployment/cloud_native.md`

### 4. 选择技术栈规范
根据主要技术栈选择：
- Python项目 → `tech_stacks/python.md`
- JavaScript项目 → `tech_stacks/javascript.md`
- 数据库相关 → `tech_stacks/database.md`

## 规范层级

### 优先级顺序
1. **项目私有规范** (项目根目录的CLAUDE.md)
2. **应用类型规范** (application_types/)
3. **基础通用规范** (common/)
4. **技术栈规范** (tech_stacks/)

### 规范冲突处理
- 高优先级规范覆盖低优先级规范
- 具体规范覆盖通用规范
- 项目特定需求优于标准化要求

## 版本管理

### 版本号规则
- **Major.Minor.Patch** (语义版本控制)
- **Major**: 重大架构变更，可能破坏兼容性
- **Minor**: 新增规范内容，保持向后兼容
- **Patch**: 修复和小幅调整

### 历史版本
- 所有变更前的版本自动备份到 `backup/` 目录
- 备份文件命名：`{文件名}_v{版本号}_{日期}.md`
- 保留最近3个版本的完整备份

## 贡献指南

### 规范更新原则
1. **基于实践验证** - 必须经过实际项目验证
2. **保持通用性** - 避免过于具体的项目需求
3. **参考业界标准** - 优先采用成熟的行业规范
4. **保持简洁性** - 避免过度复杂的规则

### 更新流程
1. 备份当前版本到 `backup/` 目录
2. 更新规范内容
3. 更新版本号和变更日志
4. 验证规范的完整性和一致性

---

**版本**: v1.0.0  
**更新日期**: 2024-12-24  
**维护者**: Claude AI Assistant