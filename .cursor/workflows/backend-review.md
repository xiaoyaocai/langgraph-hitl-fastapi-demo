# 后端代码审查

这是流程说明，不是会自动跑的工作流引擎。由 `/backend-review`，或用户要求按模块审查后端时触发。先读本文件，再读 Skill `code-review`。默认只出报告，不改业务代码。

审查窗口固定为四块：目标模块、它前面 2 个模块、它后面 2 个相关模板、这些对象里的数据流及其分支。表结构只与这段代码对照，不整库铺开当缺陷。

## 输入

目标模块按下面顺序取，取到就停：

1. 用户提示词里的模块名、步骤号（如 `S5`）、包或文件路径。
2. 否则取需求文档。有 `docs/ai/<slug>/prd.md` 时用其中的功能与 `technical-design.md` 的模块表。没有 slug 时，选品用 `docs/德国站新手卖家选品智能体-系统架构设计说明书.md` 第 3 节；HITL Demo 用 `backend/app` 的 lesson 与 `graph.py`。

用户点名的模块与需求文档不一致时，以提示词为准，并在报告里记下文档差异。

## 模块序

下标按代码真实调用序编号，不按文档标题编号。文档顺序与代码不一致时，以代码为准，差异写入报告。

选品（`ec/backend`）默认序：

| 序 | 模块 | 代码 | 本步契约 |
|----|------|------|----------|
| 0 | 意图解析 | `app/agent/graph.py` `_parse_intent` | `UserProfile`、`ObjectiveWeights` |
| 1 | S1 市场调研 | `app/skills/market_research.py` | `MarketSnapshot` |
| 2 | S2 候选发现 | `app/skills/keyword.py` | `CandidateProduct` |
| 3 | S3 竞争分析 | `app/skills/competitor.py` | `CompetitionReport` |
| 4 | S4 供应链 | `app/skills/profit.py`、`app/tools/providers/supply.py` | `SupplyQuote` |
| 5 | S5 利润 | `app/skills/profit.py`、`app/domain/profit_engine.py` | `ProfitSheet` |
| 6 | S6 风险 | `app/analyst/risk.py` | `RiskProfile` |
| 7 | S7 排序 | `app/domain/ranker.py` | `RankedItem` |
| 8 | HITL | `app/orchestration/pipeline.py` 的 `awaiting_human`；图上 `interrupt_before=["hitl_review"]` | `HumanFeedback` |
| 9 | S8 计划与报告 | `app/analyst/planner.py`、`app/analyst/report.py` | `ActionPlan`、报告正文 |

规则流水线在 `app/orchestration/pipeline.py`，Agent 图在 `app/agent/graph.py`。两条路径都碰到目标模块时，两条都列入数据流。

HITL Demo（`backend/app`）另序，不要套 S1–S8：

| 序 | 模块 | 代码 | 本步契约 |
|----|------|------|----------|
| 0 | 入口 | `app/main.py` 与对应 lesson 路由 | 请求体 |
| 1 | 图推进 | `app/graph.py` 或被点名的 lesson | 图状态 |
| 2 | 人工打断 | `interrupt_before=["human_feedback"]`，或 `app/mcp_agent.py` 的 `interrupt` | 批准或驳回 |
| 3 | 续跑落库 | `app/mongo.py`、`app/memory.py` | checkpoint、长期记忆 |

点名 lesson、`thread_id` 或 MCP 工具审批时用这条序。

## 阶段

### 1. 划窗口

角色：架构师。设目标模块下标为 `i`。

- 前 2 个模块：`i-2`、`i-1`。不足 2 个就全取，并写明已经到序列开头。只核它们交给目标模块的产出，不再往它们的上游展开。
- 后 2 个相关模板：`i+1`、`i+2` 的契约，不是再审两份无关交付文档。契约以代码模型为准，选品在 `ec/backend/app/models/schemas.py`，并与需求文档第 8 节字段对照。没有后继就写明已经到序列末尾，不另找模板凑数。
- 这两份契约若会改接口或落库，再打开已填写的 `.cursor/templates/api-doc.md`、`database-design.md` 里同名字段。两步都只改行为时，对照 `technical-design.md` 与 `test-report.md`。模板目录里没有对应成品时，只审代码里的模型，不要新写这些文档。

审查范围 = 目标模块的实现 + 前 2 个模块的产出代码 + 后 2 个契约的字段。

### 2. 数据流

沿状态字段和函数返回值画出范围内的流。每条写清：生产者、字段或返回值、消费者、缺字段时的行为。

选品主链：

`query` / `profile` → `MarketSnapshot` → `CandidateProduct` → `CompetitionReport` → `SupplyQuote` + `ProfitSheet` → `RiskProfile` → `RankedItem` → `HumanFeedback` → `ActionPlan` / 报告

状态定义在 `ec/backend/app/agent/state.py` 与 `SelectionStateView`。规则流水线经 `STORE.save` 留在进程内；Agent 图经 checkpointer 留在编译图时传入的存储器。两条流不要并成一条。

HITL Demo 主链：

请求 → 图状态 → interrupt → resume → `short_term_memory` 与 `short_term_memory_writes` → 按需 `long_term_memory`

### 3. 分支

每条数据流只列代码里真实存在的分叉。需求文档有、代码没有的分支标成「文档有、未实现」，不算通过。每条分支写：触发条件、写入的状态或表、不走该分支时哪些字段保持空。

选品至少核对：

- `research_agent` 条件边：有 `tool_calls` 进 `tools`，否则进 `materialize_and_score`；`tools` 回到 `research_agent`
- 工具消息轮次达到上限后强制收束，不再调用工具
- `interrupt_before=["hitl_review"]`；规则流水线在 S7 后进入 `awaiting_human`，`resume_after_hitl` 才写 S8
- resume：`approved_ids` 过滤候选；滤空则退回全部候选；`weight_overrides` 后重排
- `use_live_data` 与 mock；缺口是继续带 `gaps`、回退补采，还是不进推荐
- 排序硬约束：阻断风险或利润无法估算时不得进入 Top
- 编排异常：状态改为 `failed` 并写入 `error`

HITL Demo 至少核对：

- `human_feedback` 之前打断；同一 `thread_id` 续跑是否会重复副作用
- MCP 写工具在 `interrupt` 批准后才执行
- `lesson_03` 对 `__interrupt__` 的读取是否覆盖驳回与缺字段

### 4. 表结构对照

角色：DBA。Skill：`postgresql`、`mongodb`、`qdrant`。只读开发库。未启用对应 MCP 时停止查库，只列代码中的结构，并写明库未核对。不执行 DDL，不 `DROP`，不清集合。

先从窗口内代码收集表、集合、collection、以及 Pydantic 模型。再查库，不猜名字。

- PostgreSQL `dev`：`list_tables` 后，只打开代码里出现的表。用 `information_schema` 对字段、类型、主键、索引。SQL 必须参数绑定。
- Mongo `rag_db`：默认只核 `short_term_memory`、`short_term_memory_writes`、`long_term_memory`。字段以 `.cursor/skills/mongodb/collections.md` 与 `backend/app/mongo.py` 为准。`lg_agent` 仅当代码或用户点名。用 `collection-schema` 与索引核对写入字段。查询 checkpoint 时投影去掉二进制 `checkpoint`。
- Qdrant：只核代码里的 collection、维度、payload 过滤字段。不新建，不写入。维度必须与 embedding 模型一致，不能按常识填写。
- 选品中间态若只在内存 `STORE` 或图状态里，标成逻辑结构，并说明进程重启或未接 checkpointer 时会丢。

对照规则：

- 模型字段有明确映射，或能说明为何不落库
- 库中多出来的字段标明谁写入；窗口内无人写入则标成「库有、本次代码未引用」，不升成必须改
- 每个会写库的分支都能对上键：checkpoint 是 `thread_id` + `checkpoint_ns` + `checkpoint_id`；长期记忆是 `user_id` + `content`
- 分支未执行时，不得把缺行读成默认成功

### 5. 判定

角色：架构师。Skill `code-review` 的检查项仍适用，但只评本窗口。严重程度沿用该 Skill。

- 必须改：分支漏写状态或写错表、续跑读错字段、interrupt 后重复副作用、SQL 拼接、密钥进审查范围
- 建议：文档契约与模型字段不一致，但调用方尚未读到
- 可选：命名与局部可读性

前 2 个模块里与目标模块无关的问题只记一笔，不展开修。

## 报告

默认写在回复里。用户要求落盘，或本次审查属于 feature / release 时，才写 `docs/ai/<slug>/review.md`。不要为审查另写 PRD 或技术设计。

报告按此顺序：

1. 目标模块与来源（提示词或需求文档路径）
2. 前 2 个模块、后 2 个模板；不足 2 个时写明边界
3. 数据流
4. 每条流的分支
5. 表结构对照：库对象、代码位置、哪条分支写入
6. 问题（文件路径、严重程度）
7. 已核对且无问题的范围；未核对的库要写原因

## 完成

窗口内每条数据流都有分支说明，每张被这段代码读或写的表都有字段对照。无问题时明确写出已核对的模块、模板和库对象。

用户若要求修「必须改」，再按 `.cursor/workflows/bugfix.md` 做最小修复。本流程内不重构窗口外代码。
