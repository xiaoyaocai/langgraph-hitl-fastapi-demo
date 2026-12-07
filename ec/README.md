# 德国站新手卖家选品智能体（`ec/`）

独立于原 HITL Demo 页面的分层实现：编排 / Analyst / Skill / Tool，前端全新开发。

## Agent 架构（已接 LLM）

```text
用户问题
  → LangGraph Agent
      parse_intent (LLM)
      research_agent ↔ Tool Calling（市场/候选/竞争/供应链利润/门面）
      materialize_and_score（代码：利润引擎 + 风险 + 排序）
      analyst_brief (LLM Analyst)
      [HITL interrupt]
      finalize（执行计划 + LLM 报告润色）
```

- 有 `OPENAI_API_KEY`：走 LLM Agent（`agent_mode=llm`）
- 无密钥：自动回退规则流水线（`agent_mode=rules`）

## 分层结构

```text
ec/
  backend/app/
    api/              # 交互层 HTTP/SSE
    agent/            # LangGraph + LLM + Tools
    orchestration/    # 规则流水线回退 + 状态仓储
    analyst/          # 风险、计划、报告
    skills/           # 市场/关键词/竞品/利润/Listing/创意
    tools/            # Wenmai 门面 + Provider（可 mock）
    domain/           # 利润引擎、排序算法
    models/           # 共享 Schema
  frontend/           # Vite React 新页面（端口 5173）
```

## 数据源（Wenmai Skills）

对接 [wenmai-ai/wenmai-skills](https://github.com/wenmai-ai/wenmai-skills) 同源标准 API：

- 卖家精灵 keyword-research / market-research / product-search / competitor
- SIF keyword-overview（可选）
- Sorftime 1688 product-search
- 本地版本化 Amazon.de 费用表

未配置 `WENMAI_API_KEY` 时默认 `mock`，保证演示闭环。

## 启动

### 后端（8001）

```bash
cd ec/backend
python -m venv .venv
# Windows:
.venv\Scripts\activate
pip install -r requirements.txt
copy .env.example .env
python -m app.main
# 或：python -m uvicorn app.main:app --host 0.0.0.0 --port 8001 --ws none
```

> 说明：本目录为全新实现，**不会修改**仓库原有 `frontend/` 页面。原 Demo 仍走 8000/3000。

### 前端（5173）

```bash
cd ec/frontend
npm install
npm run dev
```

浏览器打开 http://localhost:5173

## 主要 API

- `POST /selection/start` 跑 S1–S7，进入 HITL
- `POST /selection/{task_id}/resume` 确认候选，生成 S8 + 报告
- `GET /selection/{task_id}/state`
- `GET /selection/{task_id}/report`
- `GET /selection/{task_id}/stream` SSE

## 环境变量

见 `backend/.env.example`：

- `EC_DATA_MODE=mock|live|hybrid`
- `WENMAI_API_KEY`（或 `WENMAI_SECRET_KEY`）
