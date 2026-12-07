---
name: qdrant
description: 通过开发环境 MCP dev-qdrant 检索 Qdrant。用户提到 Qdrant、向量库、embedding 或 RAG 时使用。不要把该 MCP 当作生产库。
---

# 开发环境 Qdrant（MCP）

Agent 访问向量库只用 Cursor MCP **`dev-qdrant`**（`.cursor/mcp.json`）。这是开发环境 `http://192.168.184.144:6333`，不是生产连接。启动依赖本机 `uvx`。

`QDRANT_READ_ONLY=true`：只有 `qdrant-find`。官方服务用 FastEmbed（默认 MiniLM）生成向量，和业务 embedding 维度不一定相同，因此禁止用它 `qdrant-store` 或新建 collection。未设置默认 `COLLECTION_NAME`，调用时必须传入已有 collection 名，先向用户或代码确认，不要猜测。

未启用 `dev-qdrant` 时不要用 curl 或 Python 客户端代替，先告诉用户启用该 MCP。

## 边界

- 业务写入、建 collection、按指定向量检索仍放在应用代码，客户端走 `QDRANT_HOST`、`QDRANT_PORT`、`QDRANT_API_KEY`，REST 端口 6333，`https=False`。
- 维度必须与应用所用 embedding 模型一致。
- API key 只留在 `dev-qdrant` 的 env 中。

Collection 设计用 `database-design` Skill 与 `.cursor/templates/database-design.md`。
