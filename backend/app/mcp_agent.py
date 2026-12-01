import json
import os
from pathlib import Path
from typing import Callable, Optional

from langchain_core.runnables import RunnableConfig
from langchain_core.tools import BaseTool, tool
from langchain_mcp_adapters.client import MultiServerMCPClient
from langgraph.prebuilt import create_react_agent
from langgraph.types import interrupt

from app.memory import format_long_term_context, resolve_user_id
from app.mongo import get_short_term_memory_checkpointer
from app.rag import get_rag_tools


def load_mcp_servers(config_path):
    """从 JSON 配置加载 MCP Server 定义，补齐默认 transport。"""
    if not os.path.exists(config_path):
        raise FileNotFoundError(f"配置文件未找到: {config_path}")
    with open(config_path, "r") as f:
        config = json.load(f)
    servers = config.get("mcpServers", {})
    # 若未指定 transport，按连接方式补齐默认值
    for name, server in servers.items():
        if "command" in server and "transport" not in server:
            server["transport"] = "stdio"
        if "url" in server and "transport" not in server:
            server["transport"] = "streamable_http"
    return servers


def add_approval(main_tool: Callable | BaseTool) -> BaseTool:
    """为写操作类 MCP 工具增加 HITL 审批包装：执行前 interrupt 等待人工批准。"""
    if not isinstance(main_tool, BaseTool):
        main_tool = tool(main_tool)

    @tool(
        main_tool.name,
        description=main_tool.description,
        args_schema=main_tool.args_schema,
    )
    async def call_main_tool_with_hitl(config: RunnableConfig, **tool_input):
        decision = interrupt(
            {
                "awaiting": main_tool.name,
                "args": tool_input,
            }
        )

        # 工具已批准
        if isinstance(decision, dict) and decision.get("approved"):
            result = await main_tool.ainvoke(tool_input, config)
            return result

        # 工具被拒绝
        return (
            "已被人工取消。请勿执行该工具，继续后续步骤并给出下一步建议。"
        )

    return call_main_tool_with_hitl


# 缓存已加载的工具，避免每次请求重复加载
_cached_tools: Optional[list] = None
_cached_checkpointer = None

BASE_AGENT_PROMPT = (
    "你是一名 GitHub 助手，帮助用户管理 GitHub 仓库与工作流。"
    "当用户询问微信（WeChat）的使用方法、设置、支付或相关操作指引时，"
    "请调用 search_wechat_manual 工具，并基于检索到的手册片段作答。"
)


def build_agent_prompt(user_id: str | None = None) -> str:
    """组合 Agent 系统提示：基础人设 + 可选长期记忆上下文。"""
    uid = user_id or resolve_user_id()
    memory_block = format_long_term_context(uid)
    if not memory_block:
        return BASE_AGENT_PROMPT
    return f"{BASE_AGENT_PROMPT}\n\n{memory_block}"


async def get_mcp_tools_with_hitl():
    """加载 MCP 工具并套 HITL 审批；同时附带只读 RAG 检索工具（无需人工批准）。"""
    global _cached_tools

    if _cached_tools is not None:
        return _cached_tools

    config_path = Path(__file__).parent.parent / "config" / "mcp_servers.json"

    mcp_servers = load_mcp_servers(str(config_path))
    client = MultiServerMCPClient(mcp_servers)
    mcp_tools = await client.get_tools()
    tools_with_hitl = [add_approval(t) for t in mcp_tools]
    # 只读知识库检索不走审批，避免为查手册打断用户
    tools_with_hitl.extend(list(get_rag_tools()))

    _cached_tools = tools_with_hitl
    return tools_with_hitl


async def get_agent(user_id: str | None = None):
    """创建带 HITL MCP 工具与 Qdrant RAG 检索能力的 ReAct Agent（共享 Mongo checkpointer）。"""
    global _cached_checkpointer

    # 共享的 MongoDB 短期记忆 checkpointer（进程重启后仍可恢复）
    if _cached_checkpointer is None:
        _cached_checkpointer = get_short_term_memory_checkpointer()

    tools_with_hitl = await get_mcp_tools_with_hitl()

    agent = create_react_agent(
        model="openai:gpt-4o-mini",
        prompt=build_agent_prompt(user_id),
        tools=tools_with_hitl,
        checkpointer=_cached_checkpointer,
    )

    return agent


# --- 导出 ---
__all__ = ["get_agent", "build_agent_prompt"]
