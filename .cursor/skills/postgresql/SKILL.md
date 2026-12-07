---
name: postgresql
description: 通过开发环境 MCP dev-postgresql 访问 PostgreSQL 库 dev。用户提到 PostgreSQL、Postgres、checkpoint、SQL 或 dev 库时使用。不要把该 MCP 当作生产库。
---

# 开发环境 PostgreSQL（MCP）

Agent 查库只用 Cursor MCP **`dev-postgresql`**（`.cursor/mcp.json`）。这是开发环境 `192.168.184.144:5432` 上的数据库 **`dev`**，不是生产连接。

未配置或未启用 `dev-postgresql` 时，不要改用脚本或临时客户端连库，先告诉用户在 Cursor MCP 设置里启用它。Windows 上若 `npx` 无法启动，把该服务器的 `command` 改为 `npx.cmd`。

## 边界

- 只操作数据库 `dev`。不要改连接串去连其他库。
- 用 MCP 的 `list_tables` / `execute_sql`。SQL 必须参数化，禁止把用户输入拼进语句。
- `DROP`、`TRUNCATE`、改角色、改认证必须先得到用户明确同意。
- 应用代码读 `DATABASE_URL` 或 `POSTGRES_*`，不要把口令写进源码。口令只留在 `dev-postgresql` 的 env 中。

表结构设计用 `database-design` Skill 与 `.cursor/templates/database-design.md`。
