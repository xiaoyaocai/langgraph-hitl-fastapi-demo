"""竞品分析 Skill：头部集中度、评论门槛、流量结构。"""

from __future__ import annotations

from app.models.schemas import CandidateProduct, CompetitionReport, Evidence, SkillResponse, UserProfile
from app.skills.base import BaseSkill
from app.tools.mock_data import MOCK_CANDIDATES


class CompetitorSkill(BaseSkill):
    """输出每个候选的 CompetitionReport。"""

    name = "competitor_analysis"

    def run(self, candidates: list[CandidateProduct], profile: UserProfile) -> SkillResponse:
        """批量分析竞争结构并计算机会分。"""
        reports: dict[str, CompetitionReport] = {}
        evidence: list[Evidence] = []

        for cand in candidates:
            bundled = self.facade.run(phase="competition", marketplace=profile.marketplace, candidate_id=cand.candidate_id, keyword=cand.seed_keywords[0] if cand.seed_keywords else None)
            raw = ((bundled.get("bundled_dataset") or {}).get("competition") or {}).get("data") or {}
            mock_meta = next((c for c in MOCK_CANDIDATES if c["candidate_id"] == cand.candidate_id), {})
            cr3 = raw.get("cr3", mock_meta.get("cr3"))
            median_reviews = raw.get("median_reviews", mock_meta.get("median_reviews"))
            ad_intensity = raw.get("ad_intensity", mock_meta.get("ad_intensity"))
            new_entrants = raw.get("new_entrants_90d", mock_meta.get("new_entrants_90d"))

            # 机会分：低集中度 + 中等评论门槛 + 适中广告强度
            opp = 0.5
            if cr3 is not None:
                opp += max(0.0, 0.35 - float(cr3) * 0.35)
            if median_reviews is not None:
                opp += 0.2 if float(median_reviews) < 800 else 0.05
            if ad_intensity is not None:
                opp += 0.15 if float(ad_intensity) < 0.6 else 0.0
            opp = max(0.0, min(1.0, opp))

            reports[cand.candidate_id] = CompetitionReport(
                candidate_id=cand.candidate_id,
                cr3=cr3,
                median_reviews=median_reviews,
                new_entrants_90d=new_entrants,
                ad_intensity=ad_intensity,
                opportunity_score=round(opp, 3),
                notes=[f"数据模式={bundled.get('data_mode')}"],
                evidence=[Evidence(source="wenmai:competition", metric="cr3", value=cr3)],
            )
            evidence.append(Evidence(source="wenmai:competition", metric="candidate", value=cand.candidate_id))

        return self.ok(data={"competition": {k: v.model_dump() for k, v in reports.items()}}, evidence=evidence, confidence=0.7)
