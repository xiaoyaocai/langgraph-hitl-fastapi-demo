"""Listing Skill：基于关键词与卖点生成标题/五点大纲。"""

from __future__ import annotations

from app.models.schemas import CandidateProduct, SkillResponse


class ListingSkill:
    """产出上架文案草案，供 7/30 天执行计划引用。"""

    name = "listing"

    def draft(self, candidate: CandidateProduct) -> SkillResponse:
        """生成德站 Listing 结构化草案（中文策划 + 德文占位）。"""
        seeds = ", ".join(candidate.seed_keywords[:3])
        draft = {
            "candidate_id": candidate.candidate_id,
            "title_zh": f"{candidate.title_proto}｜适合 Amazon.de 新手测款",
            "title_de_placeholder": f"[DE] {candidate.title_proto} – {seeds}",
            "bullet_points_zh": [
                "核心卖点：围绕搜索意图与差评痛点改写",
                "材质/尺寸/包装信息透明，降低退货",
                "强调轻小件、易安装/易清洁等德国站偏好",
                "合规：包装法/GPSR 责任人信息预留位",
                "差异化：配件组合或收纳场景图",
            ],
            "backend_keywords": candidate.seed_keywords,
            "a_plus_outline": ["品牌故事简版", "场景对比图", "规格表", "常见问题"],
        }
        return SkillResponse(ok=True, data=draft, confidence=0.6, next_actions=["人工校对德文与商标风险"])
