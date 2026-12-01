"""Qdrant RAG：对接 wechat_manual 等知识库，提供向量检索与 Prompt 上下文拼装。"""

from __future__ import annotations

import os
from functools import lru_cache
from typing import Any, Optional

from langchain_core.tools import tool
from openai import OpenAI
from qdrant_client import QdrantClient

DEFAULT_QDRANT_HOST = "192.168.184.144"
DEFAULT_QDRANT_PORT = 6333
DEFAULT_QDRANT_API_KEY = "langgraph"
DEFAULT_COLLECTION = "wechat_manual"
DEFAULT_EMBED_MODEL = "text-embedding-3-small"
DEFAULT_TOP_K = 3
DEFAULT_SCORE_THRESHOLD = 0.35

_qdrant: Optional[QdrantClient] = None
_openai: Optional[OpenAI] = None


def get_qdrant_host() -> str:
    """读取 Qdrant 主机地址，优先环境变量，默认项目内网节点。"""
    return os.getenv("QDRANT_HOST", DEFAULT_QDRANT_HOST)


def get_qdrant_port() -> int:
    """读取 Qdrant REST 端口，优先环境变量。"""
    return int(os.getenv("QDRANT_PORT", str(DEFAULT_QDRANT_PORT)))


def get_qdrant_api_key() -> str:
    """读取 Qdrant API Key；未配置时使用项目约定密钥。"""
    return os.getenv("QDRANT_API_KEY", DEFAULT_QDRANT_API_KEY)


def get_rag_collection() -> str:
    """读取当前 RAG 默认集合名（微信使用手册向量库）。"""
    return os.getenv("QDRANT_COLLECTION", DEFAULT_COLLECTION)


def get_embed_model() -> str:
    """读取用于查询向量化的 Embedding 模型名，须与入库时一致。"""
    return os.getenv("RAG_EMBED_MODEL", DEFAULT_EMBED_MODEL)


def get_qdrant_client() -> QdrantClient:
    """获取进程内复用的 Qdrant REST 客户端（强制 HTTP，避免 SSL 握手失败）。"""
    global _qdrant
    if _qdrant is None:
        _qdrant = QdrantClient(
            host=get_qdrant_host(),
            port=get_qdrant_port(),
            api_key=get_qdrant_api_key(),
            https=False,
            timeout=30,
        )
    return _qdrant


def get_embedding_client() -> OpenAI:
    """获取用于生成查询向量的 OpenAI 兼容客户端（支持自定义 BASE_URL）。"""
    global _openai
    if _openai is None:
        _openai = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY"),
            base_url=os.getenv("OPENAI_BASE_URL") or None,
        )
    return _openai


def embed_query(text: str) -> list[float]:
    """将用户查询文本转为向量，供 Qdrant 相似度检索使用。"""
    text = (text or "").strip()
    if not text:
        return []
    resp = get_embedding_client().embeddings.create(
        model=get_embed_model(),
        input=[text],
    )
    return list(resp.data[0].embedding)


def search_knowledge(query: str, *, collection: str | None = None, limit: int = DEFAULT_TOP_K, score_threshold: float = DEFAULT_SCORE_THRESHOLD) -> list[dict[str, Any]]:
    """按语义相似度检索知识库片段，返回含章节、正文、得分的结构化命中列表。"""
    query = (query or "").strip()
    if not query:
        return []

    vector = embed_query(query)
    if not vector:
        return []

    collection_name = collection or get_rag_collection()
    result = get_qdrant_client().query_points(
        collection_name=collection_name,
        query=vector,
        limit=limit,
        with_payload=True,
        score_threshold=score_threshold,
    )

    hits: list[dict[str, Any]] = []
    for point in result.points:
        payload = point.payload or {}
        text = str(payload.get("text") or "").strip()
        if not text:
            continue
        hits.append(
            {
                "id": str(point.id),
                "score": float(point.score) if point.score is not None else 0.0,
                "chapter": str(payload.get("chapter") or ""),
                "text": text,
                "source": str(payload.get("source") or ""),
                "chunk_index": payload.get("chunk_index"),
            }
        )
    return hits


def format_rag_context(query: str, *, collection: str | None = None, limit: int = DEFAULT_TOP_K, score_threshold: float = DEFAULT_SCORE_THRESHOLD) -> str:
    """根据用户问题检索知识库，并拼成可注入 System Prompt 的中文参考上下文。"""
    hits = search_knowledge(
        query,
        collection=collection,
        limit=limit,
        score_threshold=score_threshold,
    )
    if not hits:
        return ""

    lines = [
        "以下是与用户问题相关的知识库检索结果，请优先依据这些内容作答；"
        "若不足以回答，可说明知识库未覆盖，不要编造手册中不存在的操作步骤：",
    ]
    for i, hit in enumerate(hits, start=1):
        chapter = hit.get("chapter") or "未分章"
        source = hit.get("source") or "知识库"
        score = hit.get("score", 0.0)
        text = str(hit.get("text") or "").strip()
        lines.append(
            f"[{i}] 来源={source} | 章节={chapter} | 相关度={score:.3f}\n{text}"
        )
    return "\n\n".join(lines)


@lru_cache(maxsize=1)
def get_rag_tools() -> tuple:
    """创建只读知识库检索工具列表，供 ReAct Agent 在需要时主动查手册。"""

    @tool("search_wechat_manual")
    def search_wechat_manual(query: str) -> str:
        """从微信使用手册知识库中检索与问题相关的说明片段。

        适用于：注册登录、加好友、聊天、朋友圈、公众号/小程序、微信支付、隐私安全等操作问题。
        传入简洁的中文查询（例如「如何开通微信支付」），返回相关手册原文摘要。
        """
        hits = search_knowledge(query)
        if not hits:
            return "知识库未检索到相关内容。请换一种问法，或说明该问题可能不在微信使用手册覆盖范围内。"
        parts: list[str] = []
        for i, hit in enumerate(hits, start=1):
            chapter = hit.get("chapter") or "未分章"
            text = str(hit.get("text") or "").strip()
            parts.append(f"### 命中 {i}（{chapter}，score={hit['score']:.3f}）\n{text}")
        return "\n\n".join(parts)

    return (search_wechat_manual,)


__all__ = [
    "DEFAULT_COLLECTION",
    "get_qdrant_client",
    "get_rag_collection",
    "embed_query",
    "search_knowledge",
    "format_rag_context",
    "get_rag_tools",
]
