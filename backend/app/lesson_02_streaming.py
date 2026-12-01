# 第 2 课：基于 Server-Sent Events（SSE）的流式 API
# 使用 SSE 实时推送 LangGraph 输出

from fastapi import APIRouter, Request
from uuid import uuid4
from app.models import StartRequest, GraphResponse, ResumeRequest
from app.graph import graph
from app.memory import DEFAULT_USER_ID, resolve_user_id
from sse_starlette.sse import EventSourceResponse
import json
import orjson
from rich.console import Console
from rich.json import JSON

router = APIRouter()
console = Console()

# 内存中保存各次运行的配置（创建/恢复后供 SSE 端点读取）
run_configs = {}

@router.post("/graph/stream/create", response_model=GraphResponse)
def create_graph_streaming(request: StartRequest):
    """创建流式运行：登记初始请求与 thread_id，状态为 pending，等待 SSE 拉取执行。"""
    thread_id = str(uuid4())
    user_id = resolve_user_id(explicit=request.user_id) or DEFAULT_USER_ID

    run_configs[thread_id] = {
        "type": "start",
        "human_request": request.human_request,
        "user_id": user_id,
    }
    
    return GraphResponse(
        thread_id=thread_id,
        run_status="pending", 
        assistant_response=None
    )

@router.post("/graph/stream/resume", response_model=GraphResponse)
def resume_graph_streaming(request: ResumeRequest):
    """登记人工审核结果以恢复流式运行：状态为 pending，等待 SSE 继续执行。"""
    thread_id = request.thread_id
    user_id = resolve_user_id(explicit=request.user_id) or DEFAULT_USER_ID

    run_configs[thread_id] = {
        "type": "resume",
        "review_action": request.review_action,
        "human_comment": request.human_comment,
        "user_id": user_id,
    }
    
    return GraphResponse(
        thread_id=thread_id,
        run_status="pending",
        assistant_response=None
    )

@router.get("/graph/stream/{thread_id}")
async def stream_graph(request: Request, thread_id: str):
    """按 thread_id 以 SSE 流式推送草稿/定稿 token，并在结束后返回反馈或完成状态。"""
    # 检查 thread_id 是否已在配置中登记
    if thread_id not in run_configs:
        return {"error": "未找到 Thread ID。请先调用 /graph/stream/create 或 /graph/stream/resume"}
    
    # 读取已保存的运行配置
    run_data = run_configs[thread_id]
    user_id = run_data.get("user_id") or DEFAULT_USER_ID
    config = {"configurable": {"thread_id": thread_id, "user_id": user_id}}
    
    input_state = None
    if run_data["type"] == "start":
        event_type = "start"
        input_state = {"human_request": run_data["human_request"]}
    else:
        event_type = "resume"

        state_update = {"status": run_data["review_action"]}
        if run_data["human_comment"] is not None:
            state_update["human_comment"] = run_data["human_comment"]
        
        graph.update_state(config, state_update)
        # 恢复运行时 input_state 传 None（已默认为 None）
    
    async def event_generator():       
        # 首个事件携带 thread_id
        initial_data = json.dumps({"thread_id": thread_id})
        print(f"调试: 发送初始 {event_type} 事件，数据: {initial_data}")

        yield {"event": event_type, "data": initial_data}
        
        try:
            print(f"调试: 开始按消息流式推送图输出，thread_id={thread_id}")
            # rich.JSON 需用 Console.print 渲染；msg 为 LangChain 消息，先转可序列化结构
            console.print("调用graph入参:", JSON.from_data(input_state))
            for msg, metadata in graph.stream(input_state, config, stream_mode="messages"):
                if hasattr(msg, "model_dump"):
                    msg_data = msg.model_dump()
                elif hasattr(msg, "dict"):
                    msg_data = msg.dict()
                else:
                    msg_data = {"repr": str(msg)}
                console.print("调用graph返回:", JSON.from_data(msg_data), JSON.from_data(metadata))
                if await request.is_disconnected():
                    print("调试: 客户端已断开，结束流式循环")
                    break
                    
                if metadata.get('langgraph_node') in ['assistant_draft', 'assistant_finalize']:
                    token_data = json.dumps({"content": msg.content})
                    print(f"调试: 发送 token 事件，数据: {token_data[:30]}...")
                    yield {"event": "token", "data": token_data}
            
            # 流式结束后检查是否需要人工反馈
            state = graph.get_state(config)
            if state.next and 'human_feedback' in state.next:
                status_data = json.dumps({"status": "user_feedback"})
                print(f"调试: 发送状态事件（需反馈）: {status_data}")
                yield {"event": "status", "data": status_data}
            else:
                status_data = json.dumps({"status": "finished"})
                print(f"调试: 发送状态事件（已完成）: {status_data}")
                yield {"event": "status", "data": status_data}
                
            # 流式结束后清理该 thread 的运行配置
            if thread_id in run_configs:
                print(f"调试: 从 run_configs 清理 thread_id={thread_id}")
                del run_configs[thread_id]
                
        except Exception as e:
            print(f"调试: event_generator 异常: {str(e)}")
            yield {"event": "error", "data": json.dumps({"error": str(e)})}
            
            # 出错时同样清理配置
            if thread_id in run_configs:
                print(f"调试: 异常后从 run_configs 清理 thread_id={thread_id}")
                del run_configs[thread_id]
    
    return EventSourceResponse(event_generator())
