# Git

用仓库内 `git` 查看状态与差异。不改 git config，不 `push --force`，不跳过钩子。

## 常用

```bash
git status --short
git diff
git log -8 --oneline
```

只在用户要求提交时 `git add` 与 `git commit`。不要提交 `.env`、凭据或本地数据库文件。

## 完成标准

提交说明说明原因。提交后 `git status` 确认结果。
