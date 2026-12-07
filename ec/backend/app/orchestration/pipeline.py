"""选品 8 步编排流水线：Skill/Analyst 解耦调用，支持 HITL 中断续跑。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Callable

from app.analyst.planner import build_action_plan
from app.analyst.report import render_report
from app.analyst.risk import assess_risk
from app.domain.ranker import rank_candidates
from app.models.schemas import (
    CandidateProduct,
    CompetitionReport,
    HumanFeedback,
    MarketSnapshot,
    ProfitSheet,
    RiskProfile,
    SelectionStartRequest,
    SelectionStateView,
    SupplyQuote,
)
from app.orchestration.state_store import STORE
from app.skills.competitor import CompetitorSkill
from app.skills.keyword import KeywordSkill
from app.skills.market_research import MarketResearchSkill
from app.skills.profit import ProfitSkill


def _now() -> str:
    """返回当前 UTC 时间 ISO 字符串，用于规则流水线事件打点。"""
    return datetime.now(timezone.utc).isoformat()


def _emit(state: SelectionStateView, event_type: str, **payload) -> None:
    """写入步骤事件，供 SSE 推送（只改 state，避免与 STORE 同对象时重复追加）。"""
    event = {"type": event_type, "at": _now(), **payload}
    state.events = list(state.events) + [event]


def run_until_hitl(req: SelectionStartRequest, on_event: Callable[[dict], None] | None = None) -> SelectionStateView:
    """执行 S1–S7，完成后进入 awaiting_human，等待 HITL 确认。"""
    state = STORE.create(
        SelectionStateView(
            task_id="pending",
            status="running",
            current_step="parse_intent",
            query=req.query,
            profile=req.profile,
            objectives=req.objectives,
            data_mode="mock",
        )
    )
    use_live = req.use_live_data

    def notify(event: dict):
        """向调用方回调推送单条步骤事件（可选，用于实时进度）。"""
        if on_event:
            on_event(event)

    try:
        # S1 市场调研
        state.current_step = "S1_market_research"
        _emit(state, "step.started", step="S1_market_research")
        notify({"type": "step.started", "step": "S1_market_research"})
        market_skill = MarketResearchSkill(use_live=use_live)
        market_res = market_skill.run(req.profile, req.seed_keywords)
        snapshots = [MarketSnapshot(**s) for s in (market_res.data or {}).get("snapshots", [])]
        state.market_snapshots = snapshots
        state.gaps = list(state.gaps) + list(market_res.gaps)
        state.data_mode = (market_res.data or {}).get("data_mode") or state.data_mode
        state.steps_done = list(state.steps_done) + ["S1_market_research"]
        _emit(state, "step.finished", step="S1_market_research", count=len(snapshots))
        notify({"type": "step.finished", "step": "S1_market_research", "count": len(snapshots)})
        STORE.save(state)

        # S2 候选发现
        state.current_step = "S2_discover_candidates"
        _emit(state, "step.started", step="S2_discover_candidates")
        notify({"type": "step.started", "step": "S2_discover_candidates"})
        keyword_skill = KeywordSkill(use_live=use_live)
        disc = keyword_skill.discover_candidates(snapshots, req.profile)
        candidates = [CandidateProduct(**c) for c in (disc.data or {}).get("candidates", [])]
        state.candidates = candidates
        state.steps_done = list(state.steps_done) + ["S2_discover_candidates"]
        _emit(state, "step.finished", step="S2_discover_candidates", count=len(candidates))
        notify({"type": "step.finished", "step": "S2_discover_candidates", "count": len(candidates)})
        STORE.save(state)

        # S3 竞争分析
        state.current_step = "S3_competition"
        _emit(state, "step.started", step="S3_competition")
        notify({"type": "step.started", "step": "S3_competition"})
        comp_skill = CompetitorSkill(use_live=use_live)
        comp_res = comp_skill.run(candidates, req.profile)
        competition = {k: CompetitionReport(**v) for k, v in ((comp_res.data or {}).get("competition") or {}).items()}
        state.competition = competition
        state.steps_done = list(state.steps_done) + ["S3_competition"]
        _emit(state, "step.finished", step="S3_competition", count=len(competition))
        notify({"type": "step.finished", "step": "S3_competition", "count": len(competition)})
        STORE.save(state)

        # S4+S5 供应链与利润
        state.current_step = "S4_S5_supply_profit"
        _emit(state, "step.started", step="S4_S5_supply_profit")
        notify({"type": "step.started", "step": "S4_S5_supply_profit"})
        profit_skill = ProfitSkill(use_live=use_live)
        profit_res = profit_skill.run(candidates, req.profile)
        supply = {k: SupplyQuote(**v) for k, v in ((profit_res.data or {}).get("supply") or {}).items()}
        profits = {k: [ProfitSheet(**p) for p in sheets] for k, sheets in ((profit_res.data or {}).get("profits") or {}).items()}
        state.supply = supply
        state.profits = profits
        state.steps_done = list(state.steps_done) + ["S4_supply", "S5_profit"]
        _emit(state, "step.finished", step="S4_S5_supply_profit", count=len(supply))
        notify({"type": "step.finished", "step": "S4_S5_supply_profit", "count": len(supply)})
        STORE.save(state)

        # S6 风险
        state.current_step = "S6_risk"
        _emit(state, "step.started", step="S6_risk")
        notify({"type": "step.started", "step": "S6_risk"})
        risks: dict[str, RiskProfile] = {}
        for cand in candidates:
            risks[cand.candidate_id] = assess_risk(cand, competition.get(cand.candidate_id), supply.get(cand.candidate_id))
        state.risks = risks
        state.steps_done = list(state.steps_done) + ["S6_risk"]
        _emit(state, "step.finished", step="S6_risk", count=len(risks))
        notify({"type": "step.finished", "step": "S6_risk", "count": len(risks)})
        STORE.save(state)

        # S7 排序
        state.current_step = "S7_rank"
        _emit(state, "step.started", step="S7_rank")
        notify({"type": "step.started", "step": "S7_rank"})
        ranking = rank_candidates(candidates, competition, supply, profits, risks, req.profile, req.objectives)
        state.ranking = ranking
        state.steps_done = list(state.steps_done) + ["S7_rank"]
        _emit(state, "ranking.updated", top=[r.model_dump() for r in ranking[:3]])
        notify({"type": "ranking.updated", "top": [r.model_dump() for r in ranking[:3]]})
        STORE.save(state)

        state.status = "awaiting_human"
        state.current_step = "hitl_review"
        _emit(state, "hitl.required", message="请确认 Top 候选或调整目标权重")
        notify({"type": "hitl.required", "message": "请确认 Top 候选或调整目标权重"})
        STORE.save(state)
        return state
    except Exception as exc:  # noqa: BLE001 - 编排层需捕获并写入任务失败态
        state.status = "failed"
        state.error = str(exc)
        _emit(state, "error.fatal", message=str(exc))
        notify({"type": "error.fatal", "message": str(exc)})
        STORE.save(state)
        return state


def resume_after_hitl(task_id: str, feedback: HumanFeedback, on_event: Callable[[dict], None] | None = None) -> SelectionStateView:
    """HITL 反馈后执行 S8 执行计划与报告生成。"""
    state = STORE.get(task_id)
    if not state:
        raise KeyError(f"task not found: {task_id}")

    def notify(event: dict):
        """向调用方回调推送 HITL 续跑过程中的步骤事件。"""
        if on_event:
            on_event(event)

    state.status = "running"
    state.current_step = "apply_feedback"
    STORE.save(state)

    weights = feedback.weight_overrides or state.objectives
    state.objectives = weights

    candidates = state.candidates
    if feedback.approved_ids:
        approved = set(feedback.approved_ids)
        candidates = [c for c in state.candidates if c.candidate_id in approved] or state.candidates

    # 按可能更新的权重重排
    ranking = rank_candidates(
        candidates,
        {k: v for k, v in state.competition.items() if k in {c.candidate_id for c in candidates}},
        {k: v for k, v in state.supply.items() if k in {c.candidate_id for c in candidates}},
        {k: v for k, v in state.profits.items() if k in {c.candidate_id for c in candidates}},
        {k: v for k, v in state.risks.items() if k in {c.candidate_id for c in candidates}},
        state.profile,
        weights,
    )
    state.ranking = ranking
    _emit(state, "ranking.updated", top=[r.model_dump() for r in ranking[:3]])
    notify({"type": "ranking.updated", "top": [r.model_dump() for r in ranking[:3]]})

    # S8
    state.current_step = "S8_action_plan"
    _emit(state, "step.started", step="S8_action_plan")
    notify({"type": "step.started", "step": "S8_action_plan"})
    plan = build_action_plan(ranking, candidates, state.profits, state.profile)
    state.action_plan = plan
    state.steps_done = list(state.steps_done) + ["S8_action_plan"]
    report = render_report(state.query, ranking, plan, state.gaps, state.data_mode)
    if feedback.comments:
        report += f"\n\n## 人工备注\n{feedback.comments}\n"
    state.report_markdown = report
    _emit(state, "step.finished", step="S8_action_plan")
    _emit(state, "report.ready")
    notify({"type": "step.finished", "step": "S8_action_plan"})
    notify({"type": "report.ready"})

    state.status = "completed"
    state.current_step = "done"
    STORE.save(state)
    return state
