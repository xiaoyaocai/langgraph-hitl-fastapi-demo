"""选品智能体 HTTP/SSE 路由：默认走 LLM Agent，独立于原项目 lesson 接口。"""

from __future__ import annotations

import asyncio
import json
from typing import AsyncGenerator

from fastapi import APIRouter, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from app.agent.llm import llm_configured
from app.agent.runner import resume_agent_task, start_agent_task
from app.models.schemas import HumanFeedback, ObjectiveWeights, SelectionStartRequest, SelectionStateView
from app.orchestration.state_store import STORE

router = APIRouter(prefix="/selection", tags=["ec-selection"])


class ResumeBody(BaseModel):
    """HITL 续跑请求体。"""

    action: str = "approve"
    approved_ids: list[str] = Field(default_factory=list)
    comments: str = ""
    weight_overrides: ObjectiveWeights | None = None


@router.get("/health")
def health() -> dict:
    """健康检查，并返回 LLM Agent 是否已配置。"""
    return {
        "ok": True,
        "service": "ec-selection",
        "llm_configured": llm_configured(),
        "agent": "langgraph" if llm_configured() else "rules-fallback",
    }


@router.post("/start", response_model=SelectionStateView)
def start_selection(body: SelectionStartRequest) -> SelectionStateView:
    """创建并执行选品 Agent 至 HITL 前。"""
    return start_agent_task(body)


@router.get("/{task_id}/state", response_model=SelectionStateView)
def get_state(task_id: str) -> SelectionStateView:
    """查询任务完整状态。"""
    state = STORE.get(task_id)
    if not state:
        raise HTTPException(status_code=404, detail="task not found")
    return state


@router.post("/{task_id}/resume", response_model=SelectionStateView)
def resume_selection(task_id: str, body: ResumeBody) -> SelectionStateView:
    """提交人工反馈并继续 Agent 生成执行计划/报告。"""
    if not STORE.get(task_id):
        raise HTTPException(status_code=404, detail="task not found")
    feedback = HumanFeedback(
        action=body.action if body.action in {"approve", "adjust", "reject"} else "approve",
        approved_ids=body.approved_ids,
        comments=body.comments,
        weight_overrides=body.weight_overrides,
    )
    try:
        return resume_agent_task(task_id, feedback)
    except KeyError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.get("/{task_id}/report")
def get_report(task_id: str) -> dict:
    """返回 Markdown 报告文本。"""
    state = STORE.get(task_id)
    if not state:
        raise HTTPException(status_code=404, detail="task not found")
    return {
        "task_id": task_id,
        "report_markdown": state.report_markdown,
        "status": state.status,
        "agent_mode": state.agent_mode,
        "agent_notes": state.agent_notes,
    }


@router.get("/{task_id}/stream")
async def stream_events(task_id: str) -> StreamingResponse:
    """以 SSE 推送已产生事件，并短轮询直至任务结束。"""

    async def event_generator() -> AsyncGenerator[str, None]:
        """轮询任务事件并按 SSE data 帧输出，直到完成/失败/等待人工。"""
        seen = 0
        for _ in range(300):
            state = STORE.get(task_id)
            if not state:
                yield f"data: {json.dumps({'type': 'error.fatal', 'message': 'task not found'}, ensure_ascii=False)}\n\n"
                break
            events = state.events[seen:]
            for event in events:
                yield f"data: {json.dumps(event, ensure_ascii=False)}\n\n"
                seen += 1
            if state.status in {"completed", "failed", "awaiting_human"} and seen >= len(state.events):
                yield f"data: {json.dumps({'type': 'stream.end', 'status': state.status, 'agent_mode': state.agent_mode}, ensure_ascii=False)}\n\n"
                break
            await asyncio.sleep(0.4)

    return StreamingResponse(event_generator(), media_type="text/event-stream")
