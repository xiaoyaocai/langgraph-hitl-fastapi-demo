from typing import Literal, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_core.runnables import RunnableConfig
from langchain_openai import ChatOpenAI
from langgraph.graph import END, START, MessagesState, StateGraph

from app.memory import (
    format_long_term_context,
    process_conversation_memories,
    resolve_user_id,
)
from app.mongo import get_short_term_memory_checkpointer
from app.rag import format_rag_context

# --- 模型定义 ---
# OpenAI API 密钥在 .env 文件中配置
model = ChatOpenAI(model="gpt-4o-mini")


# --- 图状态定义 ---
class DraftReviewState(MessagesState):
    """人工审核草稿流程的图状态：保存用户请求、人工反馈、审批状态与助手回复。"""

    human_request: str
    human_comment: Optional[str]
    status: Literal["approved", "feedback"]
    assistant_response: str


def _memory_system_prefix(config: RunnableConfig) -> str:
    """拼装长期记忆前缀，注入到草稿/定稿节点的系统提示中。"""
    user_id = resolve_user_id(config)
    context = format_long_term_context(user_id)
    if not context:
        return ""
    return f"{context}\n\n"


def _rag_system_prefix(query: str | None) -> str:
    """按当前用户问题检索 Qdrant 知识库，拼装可注入系统提示的 RAG 上下文前缀。"""
    if not query or not str(query).strip():
        return ""
    try:
        context = format_rag_context(str(query))
    except Exception:
        # RAG 故障不得阻断主对话流程
        return ""
    if not context:
        return ""
    return f"{context}\n\n"


# --- 图节点定义 ---
def assistant_draft(state: DraftReviewState, config: RunnableConfig) -> DraftReviewState:
    """根据用户请求生成或按反馈修订草稿，并注入长期记忆与 Qdrant RAG 知识库上下文。"""
    user_message = HumanMessage(content=state["human_request"])
    status = state.get("status", "approved")
    memory_prefix = _memory_system_prefix(config)
    rag_prefix = _rag_system_prefix(state.get("human_request"))
    context_prefix = f"{memory_prefix}{rag_prefix}"

    if status == "feedback" and state.get("human_comment"):
        # 将人工反馈写入系统提示作为修订指令，而不是作为单独的 human 消息传入
        system_message = SystemMessage(
            content=(
                f"""
        {context_prefix}你是一名 AI 助手，正在根据人工反馈修订上一版草稿。

        人工反馈："{state["human_comment"]}"

        请仔细将上述反馈融入你的回复：逐条回应所有意见、更正与建议；
        确保修订后的内容完整吸收反馈、提升表达清晰度，并解决所指出的问题。

        不要在回复中原样复述反馈内容。
        """
            )
        )

        # 仅保留原始消息与已嵌入反馈的系统提示
        messages = [user_message] + state["messages"] + [system_message]

        # 不要把人工评语写入消息历史
        all_messages = state["messages"]

    else:
        system_message = SystemMessage(
            content=(
                f"""
        {context_prefix}你是一名 AI 助手。目标是充分理解并满足用户请求，
        准备一份相关、清晰、有帮助的草稿回复。请直接、全面地回应用户需求。
        本阶段不要引用任何此前的人工反馈。
        """
            )
        )
        messages = [system_message, user_message]
        all_messages = state["messages"]

    response = model.invoke(messages)

    all_messages = all_messages + [response]

    return {
        **state,
        "messages": all_messages,
        "assistant_response": response.content,
    }


def human_feedback(state: DraftReviewState):
    """人工审核中断占位节点：图在此暂停，等待人工批准或填写反馈后再继续。"""
    pass


def assistant_finalize(state: DraftReviewState, config: RunnableConfig) -> DraftReviewState:
    """在人工批准后润色定稿，并再次注入记忆与 RAG 上下文，最后写入长期记忆。"""
    # 从状态中取出最近一次助手回复
    latest_response = state["assistant_response"]
    memory_prefix = _memory_system_prefix(config)
    rag_prefix = _rag_system_prefix(state.get("human_request"))
    context_prefix = f"{memory_prefix}{rag_prefix}"

    system_message = SystemMessage(
        content=f"""
    {context_prefix}你是一名 AI 助手。用户已批准你的草稿。请仔细审阅回复，
    对清晰度、语气与完整性做最终润色，确保内容专业、完善，
    可作为最终答案交付。

    不要大幅扩写，也不要回退到更早版本。
    请聚焦于润色刚刚被批准的那一版草稿。
    """
    )

    # 仅用原始请求与最新草稿构建聚焦的消息列表
    user_message = HumanMessage(content=state["human_request"])
    assistant_message = HumanMessage(content=f"我上一版草稿：{latest_response}")

    # 定稿步骤使用更精简的消息集合
    messages = [system_message, user_message, assistant_message]
    response = model.invoke(messages)

    # 将定稿回复追加到消息历史
    all_messages = state["messages"] + [response]

    # 从本轮已完成对话中抽取并持久化长期记忆
    user_id = resolve_user_id(config)
    thread_id = (config.get("configurable") or {}).get("thread_id")
    try:
        process_conversation_memories(
            all_messages,
            user_id=user_id,
            source_thread_id=str(thread_id) if thread_id else None,
            human_request=state.get("human_request"),
            assistant_response=(
                response.content if hasattr(response, "content") else str(response)
            ),
        )
    except Exception:
        # 记忆写入失败不得影响主图返回
        pass

    return {
        **state,
        "messages": all_messages,
        "assistant_response": response.content,
    }


# --- 路由函数 ---
def feedback_router(state: DraftReviewState) -> str:
    """根据人工审核状态路由：批准则定稿，有反馈则回到草稿修订。"""
    if state["status"] == "approved":
        return "assistant_finalize"
    else:
        return "assistant_draft"


# --- 图构建 ---
builder = StateGraph(DraftReviewState)

# builder.add_node('start', start_node)
builder.add_node("assistant_draft", assistant_draft)
builder.add_node("human_feedback", human_feedback)
builder.add_node("assistant_finalize", assistant_finalize)

builder.add_edge(START, "assistant_draft")
builder.add_edge("assistant_draft", "human_feedback")
builder.add_conditional_edges(
    "human_feedback",
    feedback_router,
    {
        "assistant_finalize": "assistant_finalize",
        "assistant_draft": "assistant_draft",
    },
)
builder.add_edge("assistant_finalize", END)

memory = get_short_term_memory_checkpointer()
graph = builder.compile(interrupt_before=["human_feedback"], checkpointer=memory)

# --- 导出 ---
__all__ = ["graph", "DraftReviewState"]
