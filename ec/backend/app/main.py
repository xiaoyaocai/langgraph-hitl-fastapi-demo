"""EC 选品智能体 FastAPI 入口：LangGraph LLM Agent + Skill/Tool 分层。"""

from __future__ import annotations

import sys
from pathlib import Path

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

_BACKEND_ROOT = Path(__file__).resolve().parent.parent
_REPO_BACKEND = _BACKEND_ROOT.parent.parent / "backend"
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

# 优先加载 ec/backend/.env，其次复用仓库 backend/.env（OPENAI_API_KEY 等）
load_dotenv(_REPO_BACKEND / ".env")
load_dotenv(_BACKEND_ROOT / ".env", override=True)

from app.api.routes import router as selection_router  # noqa: E402

app = FastAPI(title="EC Germany Product Selection Agent", version="1.1.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:3001",
        "http://127.0.0.1:3001",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(selection_router)


@app.get("/")
def root() -> dict:
    """服务根路径，提示前端与文档入口。"""
    from app.agent.llm import llm_configured

    return {
        "service": "ec-selection",
        "docs": "/docs",
        "health": "/selection/health",
        "llm_configured": llm_configured(),
        "frontend_hint": "cd ec/frontend && npm install && npm run dev",
    }


def _debugger_attached() -> bool:
    """检测是否已挂上调试器（如 PyCharm pydevd），避免与 uvicorn reload 子进程冲突。"""
    if sys.gettrace() is not None:
        return True
    return "pydevd" in sys.modules


if __name__ == "__main__":
    import uvicorn

    # Debug 模式下关闭 reload：PyCharm 会把 pydevd 路径错误注入子进程，触发 SyntaxError。
    # Python 3.14 + 部分 websockets 版本组合会在默认 WS 协议导入失败，HTTP/SSE 仍可用。
    use_reload = not _debugger_attached()
    uvicorn.run("app.main:app", host="0.0.0.0", port=8001, reload=use_reload, ws="none")
