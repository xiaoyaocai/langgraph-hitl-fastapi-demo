---
name: database-design
description: 设计 PostgreSQL 表、Mongo 文档或 Qdrant collection。用户提到表结构、checkpoint、记忆、向量或索引时使用。
---

# 数据库设计

角色：DBA。模板：`.cursor/templates/database-design.md`。现状只通过开发环境 MCP 查看：`dev-postgresql`、`dev-mongodb`、`dev-qdrant`（见 Skill `postgresql`、`mongodb`、`qdrant`）。

## 步骤

1. 确认数据落点：关系型用 PostgreSQL `dev`；Agent 文档用 `rag_db.lg_agent`；向量用已有 collection，维度跟 embedding 模型，不猜测。
2. 用开发环境 MCP 查看现状（`dev-postgresql` 的表、`dev-mongodb` 的集合、`dev-qdrant` 只按已有 collection 检索），再写增量设计。
3. 表要有主键、必要索引、预估量级；文档要有 `_id` 与查询字段；向量要有 distance 与 payload 过滤字段。
4. SQL 只写在设计文档中。执行 DDL、删除、清库前必须等用户明确同意。
5. 文档中不重复账号口令，改为指向 Skill 与环境变量名。

## 完成标准

- 与现有库对象不重名冲突，或说明迁移
- 查询路径有索引或过滤字段
- 未执行未批准的写操作

## 输出

`docs/ai/<slug>/database-design.md`
