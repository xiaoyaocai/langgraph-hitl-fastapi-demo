"""关键词分析 Skill：扩展候选商品与种子词。"""

from __future__ import annotations

from app.models.schemas import CandidateProduct, MarketSnapshot, SkillResponse, UserProfile
from app.skills.base import BaseSkill
from app.tools.mock_data import MOCK_CANDIDATES


class KeywordSkill(BaseSkill):
    """候选品发现：把市场快照映射为产品簇。"""

    name = "keyword_analysis"

    def discover_candidates(self, snapshots: list[MarketSnapshot], profile: UserProfile) -> SkillResponse:
        """根据高潜力关键词生成 CandidateProduct 列表。"""
        hot_keywords = {s.keyword.lower() for s in snapshots if (s.search_volume or 0) >= 8000}
        selected: list[CandidateProduct] = []

        for raw in MOCK_CANDIDATES:
            if profile.prefer_lightweight and (raw.get("approx_weight_g") or 0) > 1000:
                continue
            seed_set = {x.lower() for x in raw["seed_keywords"]}
            overlap = bool(hot_keywords.intersection(seed_set)) if hot_keywords else True
            if overlap or len(selected) < 3:
                selected.append(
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
            if len(selected) >= 5:
                break

        uniq = {c.candidate_id: c for c in selected}
        candidates = list(uniq.values())
        return self.ok(
            data={"candidates": [c.model_dump() for c in candidates]},
            confidence=0.75,
            next_actions=["对每个候选做竞争与供应链分析"],
        )
