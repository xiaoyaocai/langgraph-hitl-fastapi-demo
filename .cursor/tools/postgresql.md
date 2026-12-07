# PostgreSQL（开发环境 MCP）

Agent 使用 MCP **`dev-postgresql`**，只连接开发库 `dev`（`192.168.184.144:5432`）。配置在 `.cursor/mcp.json`。用法见 Skill `postgresql`。

没有名为生产的 Postgres MCP。不要把 `dev-postgresql` 改去连其他环境。

## 禁止

未经用户明确要求：`DROP`、`TRUNCATE`、改角色、改认证、切换数据库。
