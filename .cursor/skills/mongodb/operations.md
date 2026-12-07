# dev-mongodb 操作

工具以当前 `dev-mongodb` 会话实际列出的为准。下面用官方服务器常见工具名；名称不一致时选语义相同的工具，不要改连别的服务器。

所有调用的 database 都是 `rag_db`。写操作先在回复里写出过滤条件，破坏性操作还要等用户同意。

## 只读

核对集合：

```json
{ "database": "rag_db" }
```

工具：`list-collections`。

按线程看最新短期记忆：

```json
{
  "database": "rag_db",
  "collection": "short_term_memory",
  "filter": { "thread_id": "<thread_id>" },
  "projection": { "checkpoint": 0 },
  "sort": { "步骤": -1 },
  "limit": 5
}
```

工具：`find`。投影去掉 `checkpoint`，避免把序列化状态整包拉进上下文。

统计某用户长期记忆：

```json
{
  "database": "rag_db",
  "collection": "long_term_memory",
  "query": { "user_id": "default" }
}
```

工具：`count`。抽样再用 `find`，`limit` 不超过 20，按 `updated_at` 降序。

看某次写入落在哪个节点：

```json
{
  "database": "rag_db",
  "collection": "short_term_memory_writes",
  "filter": { "thread_id": "<thread_id>", "checkpoint_id": "<checkpoint_id>" },
  "projection": { "通道": 1, "节点": 1, "内容": 1, "idx": 1 },
  "limit": 50
}
```

结构不清楚时用 `collection-schema` 或 `collection-indexes`，不要猜字段类型。

## 写入

长期记忆与代码保持同一过滤条件，避免同一句话插成多条：

```json
{
  "database": "rag_db",
  "collection": "long_term_memory",
  "filter": { "user_id": "<user_id>", "content": "<content>" },
  "update": {
    "$set": {
      "user_id": "<user_id>",
      "content": "<content>",
      "memory_type": "long_term",
      "reason": "<reason>",
      "source_thread_id": "<thread_id>",
      "updated_at": "<UTC datetime>"
    },
    "$setOnInsert": {
      "memory_id": "<uuid>",
      "created_at": "<UTC datetime>"
    }
  },
  "upsert": true
}
```

工具：`update-many`。能改应用代码时，优先调用 `save_long_term_memory`，不要两处各写一套字段。

不要用 `insert-many` 补 checkpoint 或 writes。那两个集合只由 `ChineseIOMongoDBSaver` 写，手工插入会破坏 `thread_id`、`checkpoint_ns`、`checkpoint_id` 的对应关系。

## 禁止直接调用

- `drop-database`、`drop-collection`
- 不带 `user_id` 或 `thread_id` 的 `delete-many`
- `create-collection` 去新建业务集合
- 任何用户、角色、认证相关工具

索引以 `collection-indexes` 的结果为准。代码没有集中建索引，不要为了排查临时 `create-index`，除非用户要求。
