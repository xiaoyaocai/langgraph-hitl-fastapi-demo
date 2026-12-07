# 新功能开发

这是流程说明，不是会自动跑的工作流引擎。由 `/feature-development` 或用户的功能请求触发。Agent 按阶段读 Skill 与模板。小改动不要走本流程。

## 阶段

1. 需求。角色产品经理，Skill `requirement-analysis`，模板 `prd.md`。输出 `docs/ai/<slug>/prd.md`。
2. 评审。产品经理与架构师核对范围与验收标准。有待确认项则停下来问。
3. 技术设计。架构师，Skill `architecture-design`，必要时 `database-design`、`api-design`。输出技术设计、API、数据库设计。
4. 人工审批。把方案给用户。用户确认前禁止改业务代码。
5. 实现。Python 工程师，Skill `python-fastapi-dev`、`react-dev`。只实现已确认范围。
6. 测试。测试工程师，Skill `testing`，工具 pytest。输出测试报告。
7. 审查。架构师，Skill `code-review`。必须改项修完再结束。

## 顺序原则

Workflow 定顺序，Role 定职责，Skill 定步骤，Template 定文档，Tool 只在该阶段提供 Git、库和测试能力。

## 完成

验收项均有通过或明确的未测原因，且审查无未关闭的「必须改」。
