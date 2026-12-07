---
name: api-design
description: 设计 FastAPI 请求、响应、错误与权限。用户要求接口、路由、SSE 或 REST 契约时使用。
---

# API 设计

角色：架构师起草，Python 工程师实现。模板：`.cursor/templates/api-doc.md`。

## 约定

- HITL Demo 前缀保持现有风格：`/graph/...`、`/mcp/...`，响应可流式（SSE）
- `ec` 接口放在 `ec/backend/app/api/routes.py`，Schema 用 `models/schemas.py`
- 错误返回稳定 `code` + `message`；校验失败用 422，业务拒绝用 4xx，图未恢复用明确状态而不是 500
- 写操作要有幂等说明（`thread_id`、重复 resume）

## 步骤

1. 从验收标准列出端点，不增加 PRD 没有的能力。
2. 每个端点写方法、路径、请求体、响应、错误码、是否需要人工续跑。
3. 与 `backend/app` 或 `ec/backend/app/api` 对照，标出新增还是修改。
4. 实现时 Pydantic 模型与文档字段一致。

## 完成标准

- 测试工程师只看文档就能写请求
- 未把密钥、内网口令写入示例

## 输出

`docs/ai/<slug>/api.md`
