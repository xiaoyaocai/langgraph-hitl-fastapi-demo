# rag_db 集合

库名来自 `MONGO_DB`，默认 `rag_db`。集合名可被环境变量覆盖，排查时先读 `backend/app/mongo.py` 的当前默认值。

## short_term_memory

LangGraph `MongoDBSaver` 的 checkpoint 集合。`ChineseIOMongoDBSaver.put` 在官方文档之上再 `$set` 中文投影。

定位一条 checkpoint 的键：

- `thread_id`
- `checkpoint_ns`（主图一般为 `""`）
- `checkpoint_id`

业务排查优先看这些字段，不要依赖二进制 `checkpoint`：

| 字段 | 含义 |
|------|------|
| `输入` | `human_request`，没有则取最后一条用户消息 |
| `输出` | `assistant_response`，没有则取最后一条助手消息 |
| `对话` | `{角色, 内容}` 列表。角色为用户、助手、系统、工具、函数 |
| `状态` | 已批准、待反馈、已完成、处理中、等待人工反馈，或原值 |
| `人工反馈` | `human_comment` |
| `来源` | 输入、循环、更新、分叉 |
| `步骤` | metadata.step |
| `时间` | checkpoint 的 `ts` |
| `输入输出` | 上面这组字段的完整投影 |

同一 `thread_id` 会有多条 checkpoint。按 `时间` 或 `步骤` 区分先后，不要只 `find_one` 就当成最新状态。

## short_term_memory_writes

`put_writes` 写入。更新过滤条件：

- `thread_id`
- `checkpoint_ns`
- `checkpoint_id`
- `task_id`
- `task_path`
- `idx`（通道在 `WRITES_IDX_MAP` 中则用映射值，否则用枚举下标）

中文投影：

| 字段 | 含义 |
|------|------|
| `通道` | 对话、用户请求、助手回复、人工反馈、状态、路由或中断 |
| `通道英文` | 原始 channel，如 `messages`、`__interrupt__` |
| `内容` | 已转成可读结构的值 |
| `节点` | 草稿节点、人工反馈节点、定稿节点、开始节点，或路径末段 |
| `写入内容` | 通道、内容、节点的打包副本 |

## long_term_memory

`save_long_term_memory` 按 `user_id` + `content` upsert。

| 字段 | 何时写入 |
|------|----------|
| `user_id` | 每次。缺省用户是 `default` |
| `content` | 每次，已 strip |
| `memory_type` | 固定 `long_term` |
| `reason` | 每次 |
| `source_thread_id` | 每次，可为 null |
| `updated_at` | 每次，UTC |
| `memory_id` | 仅插入时生成 UUID |
| `created_at` | 仅插入时，UTC |

列表查询是 `find({user_id}).sort(updated_at, -1)`。删除先按 `content` 精确匹配，再按大小写不敏感的包含关系删除。Agent 不要自行编造正则去批量删。

## 不要当作默认目标

`lg_agent` 不是 `backend/app/mongo.py` 的集合。只有用户明确给出这个名字时才查询它。
