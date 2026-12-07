# MongoDB 与 Qdrant（开发环境 MCP）

配置都在 `.cursor/mcp.json`。二者都是开发环境 `192.168.184.144`，不是生产连接。

## MongoDB

MCP **`dev-mongodb`**。默认 `rag_db.lg_agent`。见 Skill `mongodb`。

写入优先 upsert。不要创建管理员或改认证。

## Qdrant

MCP **`dev-qdrant`**，只读语义检索。见 Skill `qdrant`。

不要用该 MCP 新建 collection 或写入向量。业务向量的维度必须等于应用的 embedding 模型。
