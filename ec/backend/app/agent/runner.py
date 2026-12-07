"""选品 Agent 运行器：把 LangGraph 状态同步到 API 视图，并支持 HITL 续跑。"""

from __future__ import annotations

from typing import Any

from app.agent.graph import get_selection_graph
from app.agent.llm import llm_configured
from app.agent.runtime_context import set_runtime
from app.models.schemas import (
    ActionPlan,
    CandidateProduct,
    CompetitionReport,
    DataGap,
    HumanFeedback,
    MarketSnapshot,
    ObjectiveWeights,
    ProfitSheet,
    RankedItem,
    RiskProfile,
    SelectionStartRequest,
    SelectionStateView,
    SupplyQuote,
    UserProfile,
)
from app.orchestration.pipeline import resume_after_hitl, run_until_hitl
from app.orchestration.state_store import STORE


def _as_models(items: list[Any], cls):
    """把列表中的 dict/模型项统一构造成指定 Pydantic 类实例。"""
    out = []
    for item in items or []:
        if isinstance(item, cls):
            out.append(item)
        elif isinstance(item, dict):
            out.append(cls(**item))
    return out


def _sync_view(task_id: str, query: str, profile: UserProfile, objectives: ObjectiveWeights, values: dict[str, Any], status_fallback: str) -> SelectionStateView:
    """将 LangGraph values 同步写入 SelectionStateView。"""
    ranking = values.get("ranking") or []
    if ranking and isinstance(ranking[0], dict):
        ranking = [RankedItem(**r) for r in ranking]
    competition = values.get("competition") or {}
    if competition and not isinstance(next(iter(competition.values())), CompetitionReport):
        competition = {k: CompetitionReport(**v) for k, v in competition.items()}
    supply = values.get("supply") or {}
    if supply and not isinstance(next(iter(supply.values())), SupplyQuote):
        supply = {k: SupplyQuote(**v) for k, v in supply.items()}
    profits = values.get("profits") or {}
    if profits:
        first = next(iter(profits.values()))
        if first and isinstance(first[0], dict):
            profits = {k: [ProfitSheet(**p) for p in sheets] for k, sheets in profits.items()}
    risks = values.get("risks") or {}
    if risks and not isinstance(next(iter(risks.values())), RiskProfile):
        risks = {k: RiskProfile(**v) for k, v in risks.items()}

    action_plan = values.get("action_plan")
    if isinstance(action_plan, dict):
        action_plan = ActionPlan(**action_plan)

    gaps = values.get("gaps") or []
    if gaps and isinstance(gaps[0], dict):
        gaps = [DataGap(**g) for g in gaps]

    status = values.get("status") or status_fallback
    profile_val = values.get("profile") or profile
    if isinstance(profile_val, dict):
        profile_val = UserProfile(**profile_val)
    objectives_val = values.get("objectives") or objectives
    if isinstance(objectives_val, dict):
        objectives_val = ObjectiveWeights(**objectives_val)

    view = SelectionStateView(
        task_id=task_id,
        status=status if status in {"running", "awaiting_human", "completed", "failed"} else status_fallback,
        current_step=values.get("current_step") or "",
        steps_done=list(values.get("steps_done") or []),
        query=query,
        profile=profile_val if isinstance(profile_val, UserProfile) else profile,
        objectives=objectives_val if isinstance(objectives_val, ObjectiveWeights) else objectives,
        market_snapshots=_as_models(values.get("market_snapshots") or [], MarketSnapshot),
        candidates=_as_models(values.get("candidates") or [], CandidateProduct),
        competition=competition,
        supply=supply,
        profits=profits,
        risks=risks,
        ranking=ranking,
        action_plan=action_plan,
        gaps=gaps,
        events=list(values.get("events") or []),
        report_markdown=values.get("report_markdown") or "",
        data_mode=values.get("data_mode") or "mock",
        error=values.get("error"),
        agent_notes=values.get("analyst_notes") or "",
        llm_model=values.get("llm_model") or "",
        agent_mode="llm" if llm_configured() else "rules",
    )
    STORE.save(view)
    return view


def start_agent_task(req: SelectionStartRequest) -> SelectionStateView:
    """启动选品任务：优先走 LLM Agent；无密钥时回退规则流水线。"""
    if not llm_configured():
        view = run_until_hitl(req)
        view.agent_mode = "rules"
        view.agent_notes = "未配置 OPENAI_API_KEY，已回退规则流水线（无 LLM Tool Calling）。"
        STORE.save(view)
        return view

    view = STORE.create(
        SelectionStateView(
            task_id="pending",
            status="running",
            current_step="parse_intent",
            query=req.query,
            profile=req.profile,
            objectives=req.objectives,
            data_mode="mock",
            agent_mode="llm",
        )
    )
    set_runtime(req.use_live_data, req.profile)
    graph = get_selection_graph()
    config = {"configurable": {"thread_id": view.task_id}}
    initial: dict[str, Any] = {
        "messages": [],
        "query": req.query,
        "profile": req.profile.model_dump(),
        "objectives": req.objectives.model_dump(),
        "use_live": req.use_live_data,
        "seed_keywords": list(req.seed_keywords or []),
        "steps_done": [],
        "events": [],
        "status": "running",
    }
    try:
        graph.invoke(initial, config=config)
        snapshot = graph.get_state(config)
        values = dict(snapshot.values or {})
        interrupted = bool(snapshot.next)
        status = "awaiting_human" if interrupted else (values.get("status") or "completed")
        return _sync_view(view.task_id, req.query, req.profile, req.objectives, {**values, "status": status}, status)
    except Exception as exc:  # noqa: BLE001
        view.status = "failed"
        view.error = str(exc)
        STORE.save(view)
        return view


def resume_agent_task(task_id: str, feedback: HumanFeedback) -> SelectionStateView:
    """HITL 后续跑 Agent；规则模式下回退旧流水线。"""
    view = STORE.get(task_id)
    if not view:
        raise KeyError(f"task not found: {task_id}")

    if view.agent_mode != "llm" or not llm_configured():
        return resume_after_hitl(task_id, feedback)

    set_runtime(view.data_mode == "live", view.profile)
    graph = get_selection_graph()
    config = {"configurable": {"thread_id": task_id}}

    weights = feedback.weight_overrides or view.objectives
    graph.update_state(
        config,
        {
            "approved_ids": list(feedback.approved_ids or []),
            "human_comments": feedback.comments or "",
            "objectives": weights.model_dump() if hasattr(weights, "model_dump") else weights,
            "status": "running",
        },
    )
    try:
        graph.invoke(None, config=config)
        snapshot = graph.get_state(config)
        values = dict(snapshot.values or {})
        status = values.get("status") or ("awaiting_human" if snapshot.next else "completed")
        return _sync_view(task_id, view.query, view.profile, weights, {**values, "status": status}, status)
    except Exception as exc:  # noqa: BLE001
        view.status = "failed"
        view.error = str(exc)
        STORE.save(view)
        return view
