# 工具

工具只提供执行能力，不决定流程。账号与 URI 以对应 Skill 为准，此处不复制口令。

| 工具 | 替代文档中的 | 何时用 | 说明 |
|------|----------------|--------|------|
| Git | Git | 分支、diff、提交 | [git.md](git.md) |
| dev-postgresql | MySQL | 开发库 `dev` | [postgresql.md](postgresql.md) |
| pytest | Maven / 自动化测试 | 后端验收 | [pytest.md](pytest.md) |
| dev-mongodb、dev-qdrant | 文档库与检索 | 开发环境记忆与向量 | [document-stores.md](document-stores.md) |

数据库只通过 `.cursor/mcp.json` 里带 `dev-` 前缀的 MCP 访问。这些条目都是开发环境，不能当作生产连接。

写入、DDL、`git push` 只有用户明确要求才执行。
