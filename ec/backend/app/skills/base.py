"""Skill 基类：统一信封与证据/缺口收集。"""

from __future__ import annotations

from app.models.schemas import DataGap, Evidence, SkillResponse
from app.tools.facade import GermanyProductResearchFacade


class BaseSkill:
    """业务 Skill 基类，内部通过门面调用 Tool，不直连第三方字段。"""

    name: str = "base"

    def __init__(self, use_live: bool = False):
        """注入德国选品数据门面。"""
        self.facade = GermanyProductResearchFacade(use_live=use_live)

    def ok(self, data, evidence: list[Evidence] | None = None, gaps: list[DataGap] | None = None, confidence: float = 0.7, next_actions: list[str] | None = None) -> SkillResponse:
        """构造成功响应。"""
        return SkillResponse(ok=True, data=data, evidence=evidence or [], gaps=gaps or [], confidence=confidence, next_actions=next_actions or [])
