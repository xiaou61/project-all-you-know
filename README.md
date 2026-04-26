# GitHub 代码智能平台

[![CI](https://github.com/xiaou61/project-all-you-know/actions/workflows/ci.yml/badge.svg)](https://github.com/xiaou61/project-all-you-know/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

AI-powered code intelligence for public GitHub repositories: generate DeepWiki-style docs, architecture maps, source evidence, and repository-aware chat.

这是一个初版多人 Web 平台。用户输入公开 GitHub 仓库链接后，系统会创建后台分析任务，安全读取公开仓库代码并整理仓库证据，再通过 OpenAI 兼容接口生成两个成品：项目说明文档和版本化项目 Wiki，并在网页中提供基于 Wiki、分析产物和代码片段的 AI 对话能力。

## 项目定位

这个项目的目标不是简单生成一份 README 摘要，而是把一个陌生公开仓库转换成可浏览、可追问、可扩展治理的知识库：

- 面向新人接手项目：快速理解项目目的、目录、入口、模块边界和运行方式。
- 面向维护者做治理：沉淀质量、安全、依赖和架构信号，为后续扫描能力预留扩展点。
- 面向 AI 辅助开发：让对话回答基于 Wiki、源码证据和分析产物，而不是孤立猜测。

## 架构

- `apps/web`：Next.js 前端。
- `services/api`：FastAPI 控制平面、业务 API、Celery Worker、LangGraph 分析引擎。
- `postgres`：业务数据与 pgvector 向量索引。
- `redis`：后台队列和短期状态。

## 本地启动

更完整的开发说明见 `docs/development.md`。

1. 复制环境变量：

```powershell
Copy-Item .env.example .env
```

2. 修改 `.env` 中的 `JWT_SECRET`。`OPENAI_API_KEY` 可以留空，登录网页后在首页的 AI 配置面板中填写 Base URL、API Key 和模型；如果配置了环境变量，则会作为没有用户级配置时的兜底。

本地不想启动 Celery Worker 时，可以把 `.env` 中的 `ANALYSIS_EXECUTION_MODE` 改成 `local`。这会用 API 进程的后台线程执行分析任务，适合开发调试；生产环境仍建议使用默认的 `celery`。

3. 手动启动本地开发环境（当前推荐）：

后端脚本会连接本地 PostgreSQL `127.0.0.1:55432/codeintel`，并以 `local` 模式在 API 进程中执行后台分析：

```powershell
cd services/api
.\run-api-local.ps1
```

前端脚本会先清理占用的 `3001` 端口，再启动 Next.js dev server。dev 与 build 使用不同输出目录：开发产物写入 `.next-dev`，生产构建写入 `.next-build`，避免运行 `npm run build` 后把开发服务器的 CSS 产物覆盖掉。

```powershell
cd apps/web
.\run-web-local.ps1 -Port 3001
```

打开：

- Web: `http://localhost:3001`
- API: `http://localhost:8000/docs`

4. 如需 Docker Compose 启动：

```powershell
docker compose up --build
```

打开：

- Web: `http://localhost:3000`
- API: `http://localhost:8000/docs`

## 本地验证

后端：

```powershell
cd services/api
python -m pip install -e ".[dev]"
python -m ruff check app tests
python -m pytest -q
```

前端：

```powershell
cd apps/web
npm install
npm run typecheck
npm run build
```

`npm run dev`、`npm run build`、`npm run start` 已经通过 `scripts/run-next.mjs` 自动设置不同的 Next 输出目录；本地调试时可以在 dev server 运行期间执行 `npm run build`，不会再破坏当前页面样式。

## 初版能力

- 用户注册和登录。
- 用户可在前端配置 OpenAI 兼容 Base URL、API Key、对话模型和 Embedding 模型。
- AI 配置支持测试连接；后端只返回密钥掩码，不返回完整 API Key。
- 添加公开 GitHub 仓库。
- 删除当前用户添加的仓库；若没有其他用户引用该仓库，会同步清理分析任务、产物、Wiki、代码块和对话数据。
- 创建仓库前会校验 GitHub 仓库是否公开可访问，减少无效后台任务。
- 显示仓库分析状态、最近拉取时间、最近分析时间。
- 手动更新仓库分析。
- 通过 OpenAI 生成项目说明文档，适合新人快速理解项目定位、技术栈、架构和阅读路径。
- 通过 OpenAI 生成版本化项目 Wiki，包括项目总览、项目说明、快速开始、目录结构、架构、核心模块、核心流程、接口、数据模型、依赖、配置部署、AI 与自动化线索、质量、安全、扩展开发、阅读路径和更新记录。
- 项目详情页提供 DeepWiki 风格的阅读工作台：文档、总览、架构、源码、风险、产物六个视图，左侧切换知识视角，中间阅读，右侧保留任务控制和 AI 对话。
- Wiki 会生成目录树 `wiki_catalog`，按 Start Here、Architecture、Implementation、Governance 分组组织页面，方便后续继续扩展漏洞扫描、质量治理和架构规则。
- 每个 Wiki 页面会绑定 `Relevant source files`，页面正文、右侧上下文和 Sources 视图都会展示该页依赖的源码证据。
- 项目详情页提供 Understanding Dashboard，展示理解度、扫描覆盖、AI 上下文覆盖、Wiki 生成计划、源码证据库、推荐追问和当前分析边界。
- 架构分析会输出多阶段分析过程、候选组件、分层视角、组件证据文件、数据流、架构图谱、阅读策略和建议追问问题。
- 生成理解报告 `understanding_report`，把 Wiki 页面计划、源码引用、竞品启发和推荐追问沉淀为结构化 artifact，后续可继续扩展为 DeepWiki 风格的可控 Wiki 规划。
- 生成项目指南、技术栈报告、质量报告和基础安全提示，作为 AI 写作和 AI 对话的证据层。
- 生成依赖图和架构报告，后续可挂载漏洞扫描、质量检查和架构规则。
- 生成符号索引和 API 面报告，帮助定位函数、类、组件、接口和路由。
- 生成治理洞察报告，把质量、安全、依赖和架构信号聚合为可排序问题列表。
- 基于 Wiki 页面、分析产物和代码片段进行 AI 对话，并提供可点击的预设追问入口。
- 项目详情页会自动轮询排队中和分析中的任务状态。

## 扩展机制

- `services/api/app/analysis/workflow.py`：集中定义仓库 Wiki 分析工作流节点顺序。
- `services/api/app/analysis/registries.py`：集中注册 artifact schema、前端 renderer hint、检索优先级和 Wiki 页面模板。
- `services/api/app/analysis/wiki.py`：把结构化分析产物转换为版本化 Wiki 页面。
- `services/api/app/ai/config.py`：统一解析用户级 AI 配置和环境变量兜底配置。
- `services/api/app/services/ai_settings_service.py`：负责 AI 配置保存、加密、掩码和测试连接。

后续接入 Semgrep、Bandit、OSV、CodeQL、Ruff、ESLint 或自定义架构规则时，优先新增扫描器插件和 schema 注册项，再挂入 workflow manifest。

## Roadmap

- 更强的 AI Wiki 规划：按项目类型生成差异化页面结构、阅读路径和源码证据。
- 安全扫描增强：接入 Semgrep、Bandit、OSV、CodeQL 结果导入和依赖漏洞聚合。
- 代码质量治理：接入 Ruff、ESLint、复杂度、重复代码和测试覆盖信号。
- 架构视图增强：展示模块依赖、请求链路、数据流和变更影响面。
- 多仓库知识空间：支持同一组织下多个公开仓库的关联理解。
- 协作能力：团队级配置、评论、收藏、导出和分享 Wiki 页面。

## 重要安全边界

- 只支持公开 GitHub 仓库。
- 不执行用户仓库中的任何代码。
- 仓库 URL 使用白名单校验。
- OpenAI Key 优先使用用户在前端保存的配置；落库前会加密，接口只返回掩码。
- `AI_CREDENTIAL_SECRET` 用于派生密钥加密 Key；未配置时使用 `JWT_SECRET` 兜底，生产环境建议单独配置强随机值。
- 后台分析限制文件数量和单文件大小。

## 文档

- 开发指南：`docs/development.md`
- 贡献指南：`CONTRIBUTING.md`
- 安全策略：`SECURITY.md`
- 设计文档：`docs/plans/2026-04-25-code-intelligence-platform-design.md`
- 实现计划：`docs/plans/2026-04-25-code-intelligence-platform-implementation.md`
- Repo Wiki 重构计划：`docs/plans/2026-04-25-repo-wiki-platform-implementation.md`
- AI 配置与多维 Wiki 设计：`docs/plans/2026-04-26-ai-config-and-rich-wiki-design.md`
- 开源工程化优化：`docs/plans/2026-04-26-open-source-quality-implementation.md`

## 开源协议

本项目使用 MIT License，详见 `LICENSE`。
