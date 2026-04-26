# Contributing

感谢你愿意参与这个项目。这个仓库目前是早期版本，优先欢迎以下方向：

- 改进 GitHub 仓库分析流程和 Wiki 生成质量。
- 新增代码质量、安全扫描、依赖漏洞扫描等分析器。
- 优化 DeepWiki 风格阅读器、源码证据视图和 AI 对话体验。
- 补充测试、文档和部署说明。

## 本地开发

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

## 提交建议

- 不要提交 `.env`、本地数据库、被分析仓库副本、截图或构建缓存。
- 新增后端分析能力时，优先补充对应测试。
- 新增前端交互时，请确认移动端和桌面端布局都不会溢出。
- 涉及安全、认证、密钥、仓库读取逻辑时，请同时更新 `SECURITY.md`。
