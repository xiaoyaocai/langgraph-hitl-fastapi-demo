"""德国站选品 LangGraph Agent：LLM Tool Calling + 代码评分 + HITL。"""

from __future__ import annotations

import json
import os
from datetime import datetime, timezone
from typing import Any, Literal  # noqa: I001 — Any 用于状态 coerce

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.prebuilt import ToolNode

from app.agent.llm import get_chat_model
from app.agent.state import SelectionAgentState
from app.agent.tools import build_selection_tools
from app.analyst.planner import build_action_plan
from app.analyst.report import render_report
from app.analyst.risk import assess_risk
from app.domain.ranker import rank_candidates
from app.models.schemas import (
    CandidateProduct,
    CompetitionReport,
    MarketSnapshot,
    ObjectiveWeights,
    ProfitSheet,
    SupplyQuote,
    UserProfile,
)
from app.skills.competitor import CompetitorSkill
from app.skills.keyword import KeywordSkill
from app.skills.market_research import MarketResearchSkill
from app.skills.profit import ProfitSkill
from app.tools.mock_data import MOCK_CANDIDATES


def _now() -> str:
    """返回当前 UTC 时间的 ISO 字符串，用于事件时间戳。"""
    return datetime.now(timezone.utc).isoformat()


def _event(step: str, event_type: str, **payload: Any) -> dict[str, Any]:
    """构造流水线/Agent 事件字典，供前端 SSE 与任务审计展示。"""
    return {"type": event_type, "step": step, "at": _now(), **payload}


def _as_profile(raw) -> UserProfile:
    """把状态中的卖家画像统一转成 UserProfile（兼容 dict 与模型）。"""
    if isinstance(raw, UserProfile):
        return raw
    if isinstance(raw, dict):
        return UserProfile(**raw)
    return UserProfile()


def _as_objectives(raw) -> ObjectiveWeights:
    """把状态中的三目标权重统一转成 ObjectiveWeights（兼容 dict 与模型）。"""
    if isinstance(raw, ObjectiveWeights):
        return raw
    if isinstance(raw, dict):
        return ObjectiveWeights(**raw)
    return ObjectiveWeights()


def _parse_intent(state: SelectionAgentState) -> dict[str, Any]:
    """LLM 解析用户自然语言：确认站点/约束，并给出调研指令。"""
    model = get_chat_model(temperature=0)
    profile = _as_profile(state.get("profile"))
    objectives = _as_objectives(state.get("objectives"))
    query = state.get("query") or ""
    system = SystemMessage(
        content=(
            "你是德国 Amazon.de 新手卖家选品助手的规划 Agent。"
            "根据用户问题，输出简短中文调研指令（不要编造销量数字）。"
            "明确：目标=低成本/高利润/低风险；站点=DE；需要调用工具做市场与候选调研。"
            "最后一行用 JSON：{\"seed_keywords\":[...],\"focus\":\"...\"}"
        )
    )
    human = HumanMessage(
        content=(
            f"用户问题：{query}\n"
            f"画像：{profile.model_dump()}\n"
            f"权重：{objectives.model_dump()}\n"
            f"已有种子词：{state.get('seed_keywords') or []}"
        )
    )
    resp = model.invoke([system, human])
    text = resp.content if isinstance(resp.content, str) else str(resp.content)
    seeds = list(state.get("seed_keywords") or [])
    try:
        start = text.rfind("{")
        end = text.rfind("}")
        if start >= 0 and end > start:
            parsed = json.loads(text[start : end + 1])
            extra = parsed.get("seed_keywords") or []
            for k in extra:
                if k and k not in seeds:
                    seeds.append(str(k))
    except json.JSONDecodeError:
        pass

    return {
        "messages": [
            system,
            human,
            resp,
            HumanMessage(
                content=(
                    "请使用工具完成德国站选品数据收集："
                    "1) research_german_market 或 discover_candidates；"
                    "2) 对主要候选 analyze_competition；"
                    "3) estimate_supply_and_profit。"
                    "收集足够证据后停止工具调用，用中文简要总结发现（仍不要编造未返回的数字）。"
                    f"种子词建议：{seeds}"
                )
            ),
        ],
        "seed_keywords": seeds,
        "current_step": "S1_market_research",
        "steps_done": ["parse_intent"],
        "events": [_event("parse_intent", "step.finished", note="LLM 已解析意图")],
        "status": "running",
        "llm_model": os.environ.get("OPENAI_MODEL", "gpt-4o-mini"),
    }


def _build_research_node(tools: list):
    """构造带工具绑定的研究 Agent 节点。"""
    model = get_chat_model(temperature=0.2).bind_tools(tools)

    def research_agent(state: SelectionAgentState) -> dict[str, Any]:
        """LLM 根据上下文决定继续调工具或给出阶段结论。"""
        messages = state.get("messages") or []
        # 限制工具轮次：过多 tool 消息则强制收束
        tool_rounds = sum(1 for m in messages if isinstance(m, ToolMessage))
        if tool_rounds >= 8:
            forced = model.invoke(
                messages
                + [
                    HumanMessage(
                        content="工具调用已达上限，请基于已有工具结果给出中文小结，不要再调用工具。"
                    )
                ]
            )
            # 清掉可能残留的 tool_calls
            if getattr(forced, "tool_calls", None):
                forced = AIMessage(content=forced.content or "基于已收集数据进入评分阶段。")
            return {
                "messages": [forced],
                "current_step": "research_agent",
                "events": [_event("research_agent", "step.finished", tool_rounds=tool_rounds, forced=True)],
            }

        resp = model.invoke(messages)
        return {
            "messages": [resp],
            "current_step": "research_agent",
            "events": [_event("research_agent", "tool.decision", has_tools=bool(getattr(resp, "tool_calls", None)))],
        }

    return research_agent


def _route_after_agent(state: SelectionAgentState) -> Literal["tools", "materialize"]:
    """若模型发起 tool_calls 则进入 ToolNode，否则物化评分。"""
    messages = state.get("messages") or []
    if not messages:
        return "materialize"
    last = messages[-1]
    if isinstance(last, AIMessage) and getattr(last, "tool_calls", None):
        return "tools"
    return "materialize"


def _candidates_from_ids(ids: list[str]) -> list[CandidateProduct]:
    """按候选 ID 从 Mock 商品池还原完整 CandidateProduct，供 Agent 提到的 ID 优先排序。"""
    out: list[CandidateProduct] = []
    for cid in ids:
        raw = next((c for c in MOCK_CANDIDATES if c["candidate_id"] == cid), None)
        if not raw:
            continue
        out.append(
            CandidateProduct(
                candidate_id=raw["candidate_id"],
                title_proto=raw["title_proto"],
                category=raw["category"],
                seed_keywords=list(raw["seed_keywords"]),
                price_band_eur=tuple(raw["price_band_eur"]),
                sample_asins=list(raw["sample_asins"]),
                why_candidate=list(raw["why_candidate"]),
                approx_weight_g=raw.get("approx_weight_g"),
            )
        )
    return out


def _coerce_candidates(raw_list: list[Any]) -> list[CandidateProduct]:
    """把状态中的候选 dict / 模型统一转为 CandidateProduct。"""
    out: list[CandidateProduct] = []
    for item in raw_list or []:
        if isinstance(item, CandidateProduct):
            out.append(item)
        elif isinstance(item, dict):
            data = dict(item)
            if isinstance(data.get("price_band_eur"), list):
                data["price_band_eur"] = tuple(data["price_band_eur"])
            out.append(CandidateProduct(**data))
    return out


def _coerce_map(raw_map: dict[str, Any], cls):
    """把状态中的映射 dict 转为指定模型。"""
    out = {}
    for key, value in (raw_map or {}).items():
        if isinstance(value, cls):
            out[key] = value
        elif isinstance(value, dict):
            out[key] = cls(**value)
        elif isinstance(value, list) and cls is ProfitSheet:
            out[key] = [x if isinstance(x, ProfitSheet) else ProfitSheet(**x) for x in value]
    return out


def _coerce_ranking(raw_list: list[Any]):
    """把状态中的排序结果统一转为 RankedItem 列表，供 HITL 与报告使用。"""
    from app.models.schemas import RankedItem

    out = []
    for item in raw_list or []:
        if isinstance(item, RankedItem):
            out.append(item)
        elif isinstance(item, dict):
            out.append(RankedItem(**item))
    return out


def _materialize_and_score(state: SelectionAgentState) -> dict[str, Any]:
    """把 Agent 工具结果/兜底 Skill 结果物化为结构化字段，并跑代码利润与排序。"""
    use_live = bool(state.get("use_live"))
    profile = _as_profile(state.get("profile"))
    objectives = _as_objectives(state.get("objectives"))
    seeds = state.get("seed_keywords") or []

    market_res = MarketResearchSkill(use_live=use_live).run(profile, seeds or None)
    snapshots = [MarketSnapshot(**s) for s in (market_res.data or {}).get("snapshots", [])]
    disc = KeywordSkill(use_live=use_live).discover_candidates(snapshots, profile)
    candidates = [CandidateProduct(**c) for c in (disc.data or {}).get("candidates", [])]

    # 从工具消息中抓取 agent 提到的 candidate_id，优先保留
    mentioned: list[str] = []
    for m in state.get("messages") or []:
        content = m.content if isinstance(getattr(m, "content", None), str) else ""
        for raw in MOCK_CANDIDATES:
            cid = raw["candidate_id"]
            if cid in content and cid not in mentioned:
                mentioned.append(cid)
    if mentioned:
        preferred = _candidates_from_ids(mentioned)
        ids = {c.candidate_id for c in preferred}
        for c in candidates:
            if c.candidate_id not in ids:
                preferred.append(c)
        candidates = preferred[:5] or candidates

    comp_res = CompetitorSkill(use_live=use_live).run(candidates, profile)
    competition = {k: CompetitionReport(**v) for k, v in ((comp_res.data or {}).get("competition") or {}).items()}
    profit_res = ProfitSkill(use_live=use_live).run(candidates, profile)
    supply = {k: SupplyQuote(**v) for k, v in ((profit_res.data or {}).get("supply") or {}).items()}
    profits = {k: [ProfitSheet(**p) for p in sheets] for k, sheets in ((profit_res.data or {}).get("profits") or {}).items()}
    risks = {
        c.candidate_id: assess_risk(c, competition.get(c.candidate_id), supply.get(c.candidate_id)) for c in candidates
    }
    ranking = rank_candidates(candidates, competition, supply, profits, risks, profile, objectives)
    data_mode = (market_res.data or {}).get("data_mode") or ("live" if use_live else "mock")

    return {
        # 存 dict，避免 MemorySaver msgpack 反序列化 Pydantic 告警
        "market_snapshots": [s.model_dump() for s in snapshots],
        "candidates": [c.model_dump() for c in candidates],
        "competition": {k: v.model_dump() for k, v in competition.items()},
        "supply": {k: v.model_dump() for k, v in supply.items()},
        "profits": {k: [p.model_dump() for p in sheets] for k, sheets in profits.items()},
        "risks": {k: v.model_dump() for k, v in risks.items()},
        "ranking": [r.model_dump() for r in ranking],
        "gaps": [g.model_dump() for g in market_res.gaps],
        "data_mode": data_mode,
        "current_step": "S7_rank",
        "steps_done": [
            "S1_market_research",
            "S2_discover_candidates",
            "S3_competition",
            "S4_supply",
            "S5_profit",
            "S6_risk",
            "S7_rank",
        ],
        "events": [
            _event("materialize_and_score", "ranking.updated", top=[r.model_dump() for r in ranking[:3]]),
            _event("S7_rank", "step.finished", count=len(ranking)),
        ],
        "status": "running",
    }


def _analyst_brief(state: SelectionAgentState) -> dict[str, Any]:
    """LLM Analyst：基于结构化证据做多维比较与缺口说明，禁止编造数字。"""
    model = get_chat_model(temperature=0.2)
    ranking = _coerce_ranking(state.get("ranking") or [])
    profits = state.get("profits") or {}
    risks = state.get("risks") or {}
    evidence = {
        "ranking": [r.model_dump() if hasattr(r, "model_dump") else r for r in ranking[:5]],
        "profits_base": {
            cid: next((p if isinstance(p, dict) else p.model_dump() for p in sheets if (p.get("scenario") if isinstance(p, dict) else p.scenario) == "base"), None)
            for cid, sheets in list(profits.items())[:5]
        },
        "risks": {cid: (r if isinstance(r, dict) else r.model_dump()) for cid, r in list(risks.items())[:5]},
        "gaps": [g.model_dump() if hasattr(g, "model_dump") else g for g in (state.get("gaps") or [])],
        "data_mode": state.get("data_mode"),
    }
    system = SystemMessage(
        content=(
            "你是选品 Analyst Agent。只能基于提供的 JSON 证据做比较与解释，"
            "识别需求/竞争机会、成本利润与风险；缺失项明确标记为数据缺口。"
            "不要编造搜索量、利润或其他数字。输出简洁中文 Markdown。"
        )
    )
    human = HumanMessage(content=f"用户问题：{state.get('query')}\n证据 JSON：\n{json.dumps(evidence, ensure_ascii=False, default=str)}")
    resp = model.invoke([system, human])
    notes = resp.content if isinstance(resp.content, str) else str(resp.content)
    return {
        "messages": [resp],
        "analyst_notes": notes,
        "current_step": "hitl_review",
        "steps_done": ["analyst_brief"],
        "events": [_event("analyst_brief", "step.finished"), _event("hitl_review", "hitl.required")],
        "status": "awaiting_human",
    }


def _hitl_review(state: SelectionAgentState) -> dict[str, Any]:
    """应用人工勾选与评语，必要时按原权重重排已批准集合。"""
    approved = state.get("approved_ids") or []
    candidates = _coerce_candidates(state.get("candidates") or [])
    if approved:
        allow = set(approved)
        candidates = [c for c in candidates if c.candidate_id in allow] or candidates
    ids = {c.candidate_id for c in candidates}
    from app.models.schemas import RiskProfile as RiskProfileModel

    competition = _coerce_map({k: v for k, v in (state.get("competition") or {}).items() if k in ids}, CompetitionReport)
    supply = _coerce_map({k: v for k, v in (state.get("supply") or {}).items() if k in ids}, SupplyQuote)
    profits = _coerce_map({k: v for k, v in (state.get("profits") or {}).items() if k in ids}, ProfitSheet)
    risks = _coerce_map({k: v for k, v in (state.get("risks") or {}).items() if k in ids}, RiskProfileModel)
    profile = state.get("profile") or UserProfile()
    if isinstance(profile, dict):
        profile = UserProfile(**profile)
    objectives = state.get("objectives") or ObjectiveWeights()
    if isinstance(objectives, dict):
        objectives = ObjectiveWeights(**objectives)
    ranking = rank_candidates(candidates, competition, supply, profits, risks, profile, objectives)
    return {
        "candidates": [c.model_dump() for c in candidates],
        "ranking": [r.model_dump() for r in ranking],
        "current_step": "S8_action_plan",
        "steps_done": ["hitl_review"],
        "events": [_event("hitl_review", "step.finished", approved=approved)],
        "status": "running",
    }


def _finalize(state: SelectionAgentState) -> dict[str, Any]:
    """生成执行计划，并由 LLM 润色最终选品报告。"""
    ranking = _coerce_ranking(state.get("ranking") or [])
    candidates = _coerce_candidates(state.get("candidates") or [])
    profile = state.get("profile") or UserProfile()
    if isinstance(profile, dict):
        profile = UserProfile(**profile)
    profits = _coerce_map(state.get("profits") or {}, ProfitSheet)
    plan = build_action_plan(ranking, candidates, profits, profile)
    base_report = render_report(
        state.get("query") or "",
        ranking,
        plan,
        state.get("gaps") or [],
        state.get("data_mode") or "mock",
    )
    if state.get("analyst_notes"):
        base_report = f"## Analyst Agent 研判\n\n{state.get('analyst_notes')}\n\n---\n\n{base_report}"
    if state.get("human_comments"):
        base_report += f"\n\n## 人工备注\n{state.get('human_comments')}\n"

    model = get_chat_model(temperature=0.3)
    system = SystemMessage(
        content=(
            "你是选品报告润色 Agent。在不改动任何数字与否决结论的前提下，"
            "把报告组织得更适合新手卖家阅读，保留 Markdown 标题结构，可补充行动口吻，"
            "禁止新增无证据的销量/利润数字。"
        )
    )
    resp = model.invoke([system, HumanMessage(content=base_report)])
    final_report = resp.content if isinstance(resp.content, str) else base_report

    return {
        "action_plan": plan.model_dump(),
        "report_markdown": final_report,
        "messages": [resp],
        "current_step": "done",
        "steps_done": ["S8_action_plan"],
        "events": [_event("S8_action_plan", "step.finished"), _event("finalize", "report.ready")],
        "status": "completed",
    }


_CHECKPOINTER = MemorySaver()
_SELECTION_GRAPH = None


def build_selection_graph():
    """编译选品 Agent 图；HITL 前中断，使用共享内存 checkpointer。"""
    tools = build_selection_tools()
    tool_node = ToolNode(tools)
    research_agent = _build_research_node(tools)

    builder = StateGraph(SelectionAgentState)
    builder.add_node("parse_intent", _parse_intent)
    builder.add_node("research_agent", research_agent)
    builder.add_node("tools", tool_node)
    builder.add_node("materialize_and_score", _materialize_and_score)
    builder.add_node("analyst_brief", _analyst_brief)
    builder.add_node("hitl_review", _hitl_review)
    builder.add_node("finalize", _finalize)

    builder.add_edge(START, "parse_intent")
    builder.add_edge("parse_intent", "research_agent")
    builder.add_conditional_edges("research_agent", _route_after_agent, {"tools": "tools", "materialize": "materialize_and_score"})
    builder.add_edge("tools", "research_agent")
    builder.add_edge("materialize_and_score", "analyst_brief")
    builder.add_edge("analyst_brief", "hitl_review")
    builder.add_edge("hitl_review", "finalize")
    builder.add_edge("finalize", END)

    return builder.compile(checkpointer=_CHECKPOINTER, interrupt_before=["hitl_review"])


def get_selection_graph():
    """懒加载单例选品 Agent 图。"""
    global _SELECTION_GRAPH
    if _SELECTION_GRAPH is None:
        _SELECTION_GRAPH = build_selection_graph()
    return _SELECTION_GRAPH
