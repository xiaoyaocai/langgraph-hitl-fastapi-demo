---
name: architecture-design
description: 在现有 FastAPI 与 LangGraph 结构上写技术设计。用户要求方案、模块划分或 HITL 流程设计时使用。
---

# 架构设计

角色：架构师。前置：已有 PRD 或用户给出等价验收标准。模板：`.cursor/templates/technical-design.md`。

## 步骤

1. 读 PRD 与将改动的目录。HITL Demo 走 `backend/app` 的 lesson 路由与图；选品走 `ec/backend/app` 的 agent / skills / tools。
2. 画出请求路径：HTTP 或 SSE → 图节点 → interrupt → resume → 持久化。
3. 标出状态存在哪里：图 checkpoint（PostgreSQL）、长期记忆（Mongo `lg_agent`）、检索（Qdrant）。不要新造存储，除非 PRD 明确要求。
4. 列出接口与数据变更，细节分别交给 `api-design`、`database-design`。
5. 写风险：断点丢失、重复 resume、无 API key 时 `ec` 的 rules 回退。

## 完成标准

- 每个新行为都能映射到现有包，或说明为何必须新增模块
- 人工审批点明确，且写在进入编码之前
- 未粘贴大段实现代码

## 输出

`docs/ai/<slug>/technical-design.md`。交给用户确认后再改代码。
