# AI 配置与多维 Wiki 设计

## 目标

把平台从“使用后端环境变量调用 OpenAI”升级为“用户在前端配置 OpenAI 兼容 Base URL、API Key 与模型”，并把 Wiki 从基础页面扩展成更接近 DeepWiki/OpenDeepWiki 的多维项目知识库。

## 设计选择

1. 用户级 AI 配置优先，环境变量兜底。
   - 每个用户可以保存自己的 OpenAI 兼容配置。
   - 后端不会把完整 API Key 返回给前端，只返回是否已配置和掩码。
   - 后台分析任务通过 `AnalysisJob.requested_by_user_id` 读取触发用户的 AI 配置。

2. AI 调用统一走配置解析层。
   - 文档生成、项目摘要、Embedding、仓库对话都不再直接读取 `settings.openai_api_key`。
   - 所有 OpenAI 兼容调用接收同一个配置对象，便于以后接 Azure OpenAI、代理网关或团队级配置。

3. Wiki 页面通过 registry 扩展。
   - 页面 slug、标题、顺序、证据来源继续由 `WIKI_PAGE_TEMPLATES` 驱动。
   - fallback 页面由通用模板生成，重点页面保留更细的结构化 builder。
   - AI prompt 从 registry 自动获取期望页面，避免写死 slug。

4. 安全边界。
   - 只支持公开 GitHub 仓库。
   - 不执行用户仓库代码。
   - API Key 加密后落库；没有配置加密密钥时使用 `jwt_secret` 派生本地开发密钥。
   - 测试连接只返回通用错误，不泄露 key 或供应商细节。

## 首版实现点

- 新增 `UserAiSetting` 表，保存 base_url、model、embedding_model、加密后的 api_key、测试状态。
- 新增 `/api/ai-settings`：
  - `GET`：读取当前用户配置状态。
  - `PUT`：保存配置。
  - `POST /test`：测试 OpenAI 兼容连接。
- 前端首页新增 AI 设置面板，支持输入 Base URL、API Key、模型并测试连接。
- 后端 AI 文档生成和对话优先使用用户配置。
- Wiki 扩展到 15 个维度：总览、项目说明、快速开始、目录结构、架构、核心模块、核心流程、接口、数据模型、依赖、配置部署、AI 分析逻辑、质量、安全、扩展开发、更新记录。

