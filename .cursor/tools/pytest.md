# pytest

本仓库用 pytest 与已有脚本做自动化检查，不用 Maven。

## 使用

在对应后端目录执行，只跑与改动相关的测试：

```bash
python -m pytest
```

选品冒烟可复用 `ec/backend/scripts/test_selection_flow.py`。HITL 脚本在 `backend/scripts/`。

依赖数据库时先确认对应的 `dev-postgresql`、`dev-mongodb` 或 `dev-qdrant` 已连接。MCP 不可用则在报告中标为环境阻塞，不要改用直连脚本，也不要改断言掩盖失败。

前端仅在用户要求时：`frontend` 用 `npm test`，`ec/frontend` 用其 `package.json` 中的脚本。
