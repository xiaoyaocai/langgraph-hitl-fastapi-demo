---
name: code-review
description: 按本仓库边界审查 diff。用户要求代码审查、Review，或功能开发进入审查阶段时使用。
---

# 代码审查

角色：架构师。不改写风格偏好以外的大段代码；问题先列出，再按严重程度修。

用户要求按模块做后端审查，或调用 `/backend-review` 时，先执行 `.cursor/workflows/backend-review.md`。范围改为该流程划定的模块窗口、后 2 个契约、数据流、分支和表；下面的检查项与严重程度仍然适用。

## 检查

- 正确性：HITL interrupt/resume 是否可能重复执行副作用；状态是否可恢复
- 边界：`ec` 是否仍是 api / agent / skill / tool；路由是否变厚
- 数据：SQL 是否参数绑定；是否误连非 `dev` / 非 `lg_agent`；向量维度是否被写死猜测
- 安全：diff 是否含 `.env`、口令、token
- 规范：Python 签名单行，业务注释为中文
- 测试：验收标准是否有对应检查

## 严重程度

- 必须改：错误行为、数据破坏、泄密
- 建议：边界被打破但有临时理由
- 可选：命名与局部可读性

## 完成标准

报告含文件路径与具体问题，无问题则写明已核对的范围。

## 输出

`docs/ai/<slug>/review.md`，仅在走 feature / release 流程时落盘；用户只要口头审查时直接回复。
