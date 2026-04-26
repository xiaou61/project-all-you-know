# GitHub 代码智能平台设计文档

## 目标

构建一个可部署的多人 Web 平台。用户输入公开 GitHub 仓库链接后，系统在后台拉取代码、解析项目结构、生成项目理解页面，并提供基于仓库知识的 AI 对话能力。

初版要先跑通“仓库接入、AI 分析、索引、项目页、聊天、手动更新”的闭环。后续要自然扩展到代码漏洞扫描、代码质量检查、依赖风险分析、架构治理和自动改造建议。

## 设计原则

- 初版可用，但架构按长期产品设计。
- AI 分析模块是核心，不把它写成零散的 OpenAI 调用。
- 仓库分析必须可追踪、可重试、可版本化。
- 不执行用户仓库代码，只做静态读取和分析。
- 同一个公开仓库的分析结果可以被多个用户复用。
- 所有高成本能力通过后台任务执行，前端只显示状态和结果。

## 总体架构

```text
Next.js Web
  |
  | HTTP / SSE
  v
FastAPI Control Plane
  |
  +-- Auth Service
  +-- Repository Service
  +-- Analysis Job Service
  +-- Artifact Service
  +-- Chat Service
  |
  | Redis Queue
  v
Python Worker
  |
  v
LangGraph Analysis Engine
  |
  +-- Repo Fetch Node
  +-- File Inventory Node
  +-- Stack Detect Node
  +-- Symbol Extract Node
  +-- Dependency Graph Node
  +-- File Summary Node
  +-- Module Summary Node
  +-- Architecture Reasoning Node
  +-- Index Builder Node
  +-- Quality Check Node
  +-- Publish Artifact Node
  |
  v
Storage Layer
  |
  +-- PostgreSQL: 用户、仓库、任务、聊天、分析产物
  +-- pgvector: 代码块、摘要、向量索引
  +-- Redis: 队列、缓存、任务状态
  +-- Object Storage: 仓库快照、分析文件、大型产物
```

## 服务边界

### Web 应用

使用 Next.js。职责包括登录、仓库列表、项目详情、分析进度、手动更新、AI 对话和分析结果展示。

前端不直接访问数据库，也不持有 OpenAI Key。所有操作都经过 FastAPI。

### FastAPI 控制平面

FastAPI 是平台的业务入口，负责：

- 用户注册、登录、鉴权。
- 校验公开 GitHub 仓库 URL。
- 创建仓库和用户收藏关系。
- 创建分析任务。
- 查询任务状态。
- 查询分析产物。
- 处理 AI 对话请求。
- 对高成本接口做用户级限流。

### LangGraph 分析引擎

LangGraph 是仓库理解流程的核心。每次分析都绑定：

- `repository_id`
- `analysis_job_id`
- `commit_sha`
- `analysis_version`
- `force_rebuild`

分析图节点必须幂等。节点输出要写入结构化 artifact，避免后续聊天每次重新分析。

### Worker

Worker 从 Redis 队列消费分析任务，执行 LangGraph 图。Worker 可以横向扩展，但同一仓库同一 commit 的分析任务要去重。

### 存储层

PostgreSQL 存业务数据和结构化分析结果。pgvector 存代码块、文件摘要、模块摘要、架构摘要的 embedding。Redis 存队列、短期状态和缓存。对象存储用于保存仓库快照和大型分析产物，初版可以用本地文件系统，后续替换为 S3 或 MinIO。

## 核心数据模型

### User

- `id`
- `email`
- `password_hash`
- `created_at`

### Repository

- `id`
- `provider`
- `owner`
- `name`
- `url`
- `default_branch`
- `last_commit_sha`
- `last_fetched_at`
- `last_analyzed_at`
- `analysis_status`
- `created_at`
- `updated_at`

### UserRepository

- `id`
- `user_id`
- `repository_id`
- `role`
- `created_at`

### AnalysisJob

- `id`
- `repository_id`
- `requested_by_user_id`
- `status`
- `stage`
- `commit_sha`
- `force_rebuild`
- `error_message`
- `started_at`
- `finished_at`
- `created_at`

### AnalysisArtifact

- `id`
- `repository_id`
- `analysis_job_id`
- `artifact_type`
- `content`
- `created_at`

Artifact 类型包括：

- `file_inventory`
- `stack_report`
- `symbol_index`
- `dependency_graph`
- `module_map`
- `architecture_report`
- `project_guide`
- `quality_report`
- `security_report`

### CodeChunk

- `id`
- `repository_id`
- `analysis_job_id`
- `file_path`
- `symbol_name`
- `language`
- `content`
- `content_hash`
- `embedding`
- `metadata`
- `created_at`

### ChatSession / ChatMessage

保存用户和仓库维度的对话记录。AI 回复要保存引用的文件路径和代码片段来源。

## LangGraph 分析流程

```text
ValidateRepo
 -> FetchRepository
 -> DetectCommitChange
 -> BuildFileInventory
 -> DetectStack
 -> ExtractSymbols
 -> BuildDependencyGraph
 -> RankImportantFiles
 -> SummarizeFiles
 -> SummarizeModules
 -> InferArchitecture
 -> BuildRetrievalIndexes
 -> RunQualityChecks
 -> RunSecurityChecks
 -> GenerateProjectGuide
 -> QualityGate
 -> PublishArtifacts
```

### ValidateRepo

只允许公开 GitHub URL，格式为 `https://github.com/{owner}/{repo}`。不允许携带用户名、密码、token 或任意 shell 参数。

### FetchRepository

使用 Git CLI 或 GitPython 拉取仓库。clone 到隔离工作目录。不得执行仓库内脚本。

### DetectCommitChange

比较远端最新 commit 和 `Repository.last_commit_sha`。如果没有变化且不是强制重建，则跳过高成本分析。

### BuildFileInventory

扫描文件树，排除：

- `.git`
- `node_modules`
- `dist`
- `build`
- `.next`
- `target`
- `vendor`
- 二进制文件
- 超大文件
- 常见 lock 文件可记录但不进入 AI 摘要

### DetectStack

根据配置文件识别语言、框架、包管理器、启动命令和入口文件。

### ExtractSymbols

初版用轻量正则和文件规则，后续接入 tree-sitter。目标是提取函数、类、React 组件、API route、数据库模型和服务类。

### BuildDependencyGraph

初版解析包依赖和内部 import，生成模块依赖关系。后续可接入更完整的静态分析。

### SummarizeFiles / SummarizeModules

先摘要核心文件，再聚合目录和模块摘要。摘要结果写入 artifact，并进入向量索引。

### InferArchitecture

基于文件树、依赖、符号、模块摘要推断系统架构、数据流、启动方式、核心业务流程。

### BuildRetrievalIndexes

构建多路检索：

- 向量检索
- 关键词检索
- 文件路径检索
- 符号检索
- 模块摘要检索
- 架构 artifact 检索

### RunQualityChecks

初版输出基础质量报告：

- 文件规模异常
- 复杂目录
- 缺少 README
- 缺少测试目录
- 重复配置
- 过大的核心文件

后续扩展：

- Ruff / ESLint / mypy / pyright / biome
- 单元测试覆盖率
- 圈复杂度
- 依赖健康度
- 架构规则检查

### RunSecurityChecks

初版输出基础安全报告：

- 疑似硬编码密钥
- `.env` 文件风险提示
- 危险函数模式
- 高风险依赖文件提示
- 公开仓库敏感信息提醒

后续扩展：

- Semgrep
- Bandit
- npm audit
- pip-audit
- OSV
- Trivy
- CodeQL
- secret scanning

### QualityGate

检查关键 artifact 是否齐全。如果缺少架构报告、项目指南或索引失败，则标记为部分完成或失败。

## AI 对话架构

对话不直接读取整个仓库，而是通过检索增强生成。

```text
User Question
 -> Classify Question
 -> Retrieve Context
 -> Rerank Context
 -> Compose Prompt
 -> OpenAI Response
 -> Save Message
 -> Return Answer With Citations
```

问题类型包括：

- 项目是什么
- 如何启动
- 某个文件做什么
- 某个模块怎么工作
- 哪里可能有 bug
- 如何修改某个功能
- 代码质量如何
- 安全风险在哪里

回答必须尽量包含文件引用，例如 `apps/web/app/page.tsx` 或 `services/api/app/main.py`。

## 更新机制

项目页显示：

- `last_fetched_at`
- `last_analyzed_at`
- `last_commit_sha`
- `analysis_status`

用户点击手动更新后：

1. 创建新的 `AnalysisJob`。
2. Worker fetch 远端仓库。
3. 如果 commit 没变化，任务标记为 `skipped`，除非用户选择强制重建。
4. 如果 commit 有变化，重新分析并构建索引。
5. 成功后更新仓库当前分析版本。
6. 旧 artifact 暂时保留，后续支持版本对比。

## 安全设计

- 不支持私有仓库。
- 不执行用户仓库代码。
- clone 使用参数数组，不拼接 shell 字符串。
- 限制仓库大小、文件数量、单文件大小。
- OpenAI Key 只从环境变量读取。
- 用户输入用 Pydantic 校验。
- 数据库查询使用 ORM 或参数化查询。
- API 返回错误不暴露堆栈。
- 日志中不记录 token、密码、OpenAI Key。
- 对仓库导入、手动更新、聊天接口做限流。

## 后续扩展路线

### 阶段 1：项目理解 MVP

- 公开仓库导入
- 后台分析
- 项目理解页
- AI 对话
- 手动更新
- 基础质量和安全提示

### 阶段 2：代码治理

- Semgrep / Bandit / ESLint / Ruff 集成
- 质量评分
- 漏洞和坏味道列表
- AI 解释问题和修复建议

### 阶段 3：架构智能

- 模块依赖图
- API 地图
- 数据模型地图
- 版本差异分析
- 架构漂移检测

### 阶段 4：自动协作

- AI 生成 issue
- AI 生成改造计划
- AI 辅助 PR
- 接入 GitHub App
- 支持私有仓库和团队权限

## 初版验收标准

- 用户可以注册和登录。
- 用户可以添加公开 GitHub 仓库。
- 系统可以创建后台分析任务。
- 页面可以看到分析状态和最近更新时间。
- 分析完成后可以看到项目概览、技术栈、目录说明、质量报告、安全报告。
- 用户可以在项目页对 AI 提问。
- 用户可以点击手动更新。
- 项目可以通过 Docker Compose 启动。
