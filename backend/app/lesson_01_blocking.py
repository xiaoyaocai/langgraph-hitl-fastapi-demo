# 第 1 课：基础阻塞式 API
# 传统 RESTful 请求/响应阻塞模式

from fastapi import APIRouter
from uuid import uuid4
from app.models import StartRequest, GraphResponse, ResumeRequest
from app.graph import graph
from app.memory import DEFAULT_USER_ID, resolve_user_id

router = APIRouter()


def run_graph_and_response(input_state, config):
    """调用图执行当前状态，并根据是否停在人工反馈节点组装 API 响应。"""
    result = graph.invoke(input_state, config)
    state = graph.get_state(config)
    next_nodes = state.next
    thread_id = config["configurable"]["thread_id"]
    if next_nodes and "human_feedback" in next_nodes:
        run_status = "user_feedback"
    else:
        run_status = "finished"
    return GraphResponse(
        thread_id=thread_id,
        run_status=run_status,
        assistant_response=result["assistant_response"]
    )

@router.post("/graph/start", response_model=GraphResponse)
def start_graph(request: StartRequest):
    """启动新的 HITL 草稿审核图：创建 thread，写入用户请求并阻塞执行到下一中断点。"""
    thread_id = str(uuid4())
    user_id = resolve_user_id(explicit=request.user_id) or DEFAULT_USER_ID
    config = {"configurable": {"thread_id": thread_id, "user_id": user_id}}
    initial_state = {"human_request": request.human_request}

    return run_graph_and_response(initial_state, config)

@router.post("/graph/resume", response_model=GraphResponse)
def resume_graph(request: ResumeRequest):
    """根据人工批准或反馈更新图状态，并继续阻塞执行直至下一中断或结束。"""
    user_id = resolve_user_id(explicit=request.user_id) or DEFAULT_USER_ID
    config = {
        "configurable": {
            "thread_id": request.thread_id,
            "user_id": user_id,
        }
    }
    state = {"status": request.review_action}
    if request.human_comment is not None:
        state["human_comment"] = request.human_comment
    print(f"待更新状态: {state}")
    graph.update_state(config, state)

    return run_graph_and_response(None, config)
