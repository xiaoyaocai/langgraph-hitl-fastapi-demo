---
name: python-fastapi-dev
description: 在本仓库实现 FastAPI、LangGraph 节点与 Tool。方案已确认或用户明确要求改后端时使用。
---

# Python / FastAPI 开发

角色：Python 工程师。规范：`.cursor/rules/python-function-signature-one-line.mdc`。

## 步骤

1. 确认用户已批准方案，或明确说「直接改」。否则停止并给出设计摘要。
2. 先读相邻模块再改：`backend/app/main.py` 只注册路由；图逻辑放 lesson 或 `ec/backend/app/agent`；`ec` 的可替换能力放 `skills/` 与 `tools/providers`，不要塞进路由。
3. 签名保持单行；类、函数用中文 docstring 写业务作用。
4. 外部 IO 走现有客户端与环境变量（`DATABASE_URL`、`MONGO_URI`、`QDRANT_*`、`OPENAI_API_KEY`）。`ec` 无密钥时保留 rules 回退。
5. 改完用 `testing` Skill 跑相关 pytest 或已有脚本。

## 完成标准

- 行为符合已确认的验收标准
- 无多行函数签名、无仅英文的业务说明
- 未提交密钥，未做未批准的 DDL

## 输出

代码 diff，加上 `docs/ai/<slug>/` 中已有文档的偏差说明（若有）。
