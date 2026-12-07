# 数据库设计：<功能名>

- 存储：PostgreSQL `dev` | Mongo `rag_db.lg_agent` | Qdrant
- 连接方式：环境变量名（不要写口令）

## 现状

已有表、集合或 collection。附查询来源（information_schema / 抽样 / get_collections）。

## 变更

### 关系表

| 表 | 字段 | 类型 | 约束 | 说明 |
|----|------|------|------|------|
|  |  |  |  |  |

索引与预估行数：

### 文档

关键字段、查询条件、更新方式（优先 upsert）。

### 向量

collection、维度、distance、payload 过滤字段。维度必须与 embedding 模型一致。

## SQL / 操作草案

只列草案。执行 DDL 或删除前需用户同意。

## 回滚

如何撤销本次结构变更。
