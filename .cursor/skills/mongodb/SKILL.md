---
name: mongodb
description: 通过开发环境 MCP dev-mongodb 检查和变更 rag_db 的短期记忆、写入记录与长期记忆。用户提到 MongoDB、mongo、checkpoint、short_term_memory、long_term_memory、thread_id 或 Agent 持久化时使用。不要把该 MCP 当作生产库。
---

# 开发环境 MongoDB

Agent 只通过 Cursor MCP **`dev-mongodb`** 访问 MongoDB。这是开发环境 `192.168.184.144:27017` 的库 **`rag_db`**，`MDB_MCP_READ_ONLY=false`。口令只在 `.cursor/mcp.json`，不要抄进代码、文档或回复。

未启用 `dev-mongodb` 时停止并说明。不要改用 pymongo、`mongosh` 或临时脚本直连。Windows 上 `npx` 起不来时，把该服务器的 `command` 改为 `npx.cmd`。

## 本仓库的集合

默认只操作下面三个集合。实现在 `backend/app/mongo.py` 与 `backend/app/memory.py`。不要把 `lg_agent` 当默认集合，除非用户点名。

| 集合 | 作用 |
|------|------|
| `short_term_memory` | LangGraph checkpoint，外加中文可读字段 |
| `short_term_memory_writes` | 节点待写入记录 |
| `long_term_memory` | 按用户保存的长期记忆 |

字段、键和查询见 [collections.md](collections.md)。MCP 调用示例见 [operations.md](operations.md)。

## 步骤

1. 确认 MCP 工具来自 `dev-mongodb`，库是 `rag_db`。
2. 先 `list-collections` 或等价工具，核对三个集合是否存在。
3. 只读排查用 `count`、`find`、`aggregate`、`collection-schema`、`collection-indexes`。`find` 必须带 `limit`，checkpoint 查询用投影，不要整份返回二进制 `checkpoint`。
4. 写入只在用户明确要求时做，并且优先走应用函数 `save_long_term_memory`。直接写库时用 `update-many` 加 `upsert`，过滤条件必须含 `user_id` 与 `content`，或 checkpoint 的三元组键。
5. 删除、清集合、`drop-collection`、`drop-database`、建用户、改认证：先说明影响范围，等用户同意后再调用。

## 判定

- 查到的库是 `rag_db`，集合名与上表一致，或与环境变量覆盖一致。
- 短期记忆按 `thread_id` 能定位；长期记忆按 `user_id` 能列出。
- 没有对未点名的集合或库执行写操作。

## 应用代码

运行时读环境变量，缺省值只在 `backend/app/mongo.py`：

- `MONGO_URI` 或 `MONGODB_URI`
- `MONGO_DB`，默认 `rag_db`
- `MONGO_SHORT_TERM_COLLECTION`，默认 `short_term_memory`
- `MONGO_SHORT_TERM_WRITES_COLLECTION`，默认 `short_term_memory_writes`
- `MONGO_LONG_TERM_COLLECTION`，默认 `long_term_memory`

新增持久化走已有 `get_mongo_client()` 与集合访问函数，不要在路由里新建 `MongoClient`。
