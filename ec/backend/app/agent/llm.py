"""LLM 工厂：从环境变量创建 ChatOpenAI，供选品 Agent 调用。"""

from __future__ import annotations

import os

from langchain_openai import ChatOpenAI


def llm_configured() -> bool:
    """是否已配置可用的 OpenAI 兼容密钥。"""
    return bool(os.environ.get("OPENAI_API_KEY"))


def get_chat_model(*, temperature: float = 0.2, model: str | None = None) -> ChatOpenAI:
    """创建选品 Agent 使用的聊天模型；支持 OPENAI_BASE_URL 兼容网关。"""
    if not llm_configured():
        raise RuntimeError("缺少 OPENAI_API_KEY，无法启动 LLM Agent。请在 ec/backend/.env 或仓库 backend/.env 配置。")
    kwargs: dict = {
        "model": model or os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
        "temperature": temperature,
    }
    base_url = os.environ.get("OPENAI_BASE_URL")
    if base_url:
        kwargs["base_url"] = base_url
    return ChatOpenAI(**kwargs)
