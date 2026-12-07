"""LangGraph 选品 Agent 状态定义。"""

from __future__ import annotations

from typing import Annotated, Any, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages

from app.models.schemas import (
    ActionPlan,
    CandidateProduct,
    CompetitionReport,
    DataGap,
    MarketSnapshot,
    ObjectiveWeights,
    ProfitSheet,
    RankedItem,
    RiskProfile,
    SupplyQuote,
    UserProfile,
)


def _merge_lists(left: list, right: list) -> list:
    """合并列表字段（步骤日志等）。"""
    return list(left or []) + list(right or [])


class SelectionAgentState(TypedDict, total=False):
    """选品 Agent 图状态：消息、结构化产物与 HITL 反馈。"""

    messages: Annotated[list[BaseMessage], add_messages]
    query: str
    profile: UserProfile
    objectives: ObjectiveWeights
    use_live: bool
    seed_keywords: list[str]
    current_step: str
    steps_done: Annotated[list[str], _merge_lists]
    events: Annotated[list[dict[str, Any]], _merge_lists]
    market_snapshots: list[MarketSnapshot]
    candidates: list[CandidateProduct]
    competition: dict[str, CompetitionReport]
    supply: dict[str, SupplyQuote]
    profits: dict[str, list[ProfitSheet]]
    risks: dict[str, RiskProfile]
    ranking: list[RankedItem]
    gaps: list[DataGap]
    analyst_notes: str
    action_plan: Optional[ActionPlan]
    report_markdown: str
    data_mode: str
    approved_ids: list[str]
    human_comments: str
    status: str
    error: Optional[str]
    llm_model: str
