---
name: react-dev
description: 修改本仓库 React 前端。用户提到页面、HITL 交互、frontend 或 ec/frontend 时使用。
---

# React 开发

角色：Python 工程师兼任前端实现（本仓库不单设前端角色）。先有 API 契约或用户指出要改的交互。

## 落点

- HITL Demo：`frontend/`，react-scripts，入口 `src/App.js`、`src/AssistantService.js`
- 选品：`ec/frontend/`，Vite，开发端口 5173

## 步骤

1. 对照 API 文档或现有 service 封装请求，不在组件里写死新的后端路径而不更新调用层。
2. HITL：展示暂停原因、收集 feedback/approve，再调用 resume；不要在前端轮询伪造图状态。
3. 保持函数组件。Demo 侧沿用现有 JS，不要为小改动引入 TypeScript 或新 UI 库。
4. 加载、空态、接口错误要可见；流式输出沿用现有 SSE 处理。
5. 只在用户要求时跑 `npm start` / `npm run build`。

## 完成标准

- 交互能完成文档中的人工续跑
- 无新增密钥或写死的内网账号

## 输出

前端 diff。需要说明时补一句到技术设计的「前端」节，不另起模板。
