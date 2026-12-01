# 第 3 课：带 HITL 审批的异步 MCP 工具
# 使用 ainvoke() 的异步 API，支持 MCP 工具审批

from fastapi import APIRouter
from uuid import uuid4
from app.models import StartRequest, GraphResponse, ApproveRequest
from app.mcp_agent import get_agent
from app.memory import (
    DEFAULT_USER_ID,
    process_conversation_memories,
    resolve_user_id,
)
from langgraph.types import Command
from langchain_core.messages import HumanMessage

router = APIRouter()


async def run_agent_and_response(input_data, config, *, user_id: str):
    """运行 MCP Agent 并根据状态返回响应；同时覆盖首次请求与审批后的恢复执行。"""
    agent = await get_agent(user_id=user_id)
    response = await agent.ainvoke(input_data, config)
    thread_id = config["configurable"]["thread_id"]

    # 检查是否因工具审批而中断
    if "__interrupt__" in response:
        interrupts = response["__interrupt__"]
        interrupt_data = interrupts[0].value

        # 提取工具详情
        tool_name = interrupt_data.get("awaiting", "unknown")
        tool_args = interrupt_data.get("args", {})
        assistant_response = (
            f"我希望调用工具「{tool_name}」，参数为：{tool_args}"
        )

        return GraphResponse(
            thread_id=thread_id,
            run_status="user_feedback",
            assistant_response=assistant_response,
        )

    # 图已跑完：取出最终回复并更新长期记忆
    assistant_response = response["messages"][-1].content
    try:
        process_conversation_memories(
            response.get("messages") or [],
            user_id=user_id,
            source_thread_id=thread_id,
            assistant_response=(
                assistant_response
                if isinstance(assistant_response, str)
                else str(assistant_response)
            ),
        )
    except Exception:
        pass

    return GraphResponse(
        thread_id=thread_id,
        run_status="finished",
        assistant_response=assistant_response,
    )


@router.post("/mcp/start", response_model=GraphResponse)
async def start_mcp_agent(request: StartRequest):
    """启动新的 MCP Agent 对话：创建 thread，提交用户消息并异步执行到中断或结束。"""
    thread_id = str(uuid4())
    user_id = resolve_user_id(explicit=request.user_id) or DEFAULT_USER_ID
    config = {"configurable": {"thread_id": thread_id, "user_id": user_id}}
    input_data = {"messages": [HumanMessage(content=request.human_request)]}

    return await run_agent_and_response(input_data, config, user_id=user_id)


@router.post("/mcp/approve", response_model=GraphResponse)
async def approve_mcp_tool(request: ApproveRequest):
    """批准或拒绝工具执行，并以 Command(resume=...) 继续 Agent。"""
    user_id = resolve_user_id(explicit=request.user_id) or DEFAULT_USER_ID
    config = {
        "configurable": {
            "thread_id": request.thread_id,
            "user_id": user_id,
        }
    }
    decision = {"approved": request.approve_action == "approved"}
    input_data = Command(resume=decision)

    return await run_agent_and_response(input_data, config, user_id=user_id)
