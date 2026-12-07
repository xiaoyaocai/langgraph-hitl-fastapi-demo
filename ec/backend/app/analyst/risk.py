"""风险评估：认证、专利/侵权警示、退货与季节性。"""

from __future__ import annotations

from app.models.schemas import CandidateProduct, CompetitionReport, RiskProfile, SupplyQuote
from app.tools.mock_data import MOCK_CANDIDATES


def assess_risk(candidate: CandidateProduct, competition: CompetitionReport | None, supply: SupplyQuote | None) -> RiskProfile:
    """基于类目规则与竞争/供应链信号生成风险画像。"""
    meta = next((c for c in MOCK_CANDIDATES if c["candidate_id"] == candidate.candidate_id), {})
    level = meta.get("risk_level") or "mid"
    cert_needed = list(meta.get("cert_needed") or ["GPSR 责任人标签"])
    warnings = list(meta.get("warnings") or [])
    blockers: list[str] = []
    mitigations: list[str] = []

    seasonality = float(meta.get("seasonality_index") or 0.3)
    if seasonality >= 0.6:
        warnings.append("季节性偏强，注意备货窗口")
        mitigations.append("先小批量测款，避开过季压货")

    if competition and competition.median_reviews and competition.median_reviews >= 1200:
        warnings.append("评论门槛偏高，冷启动成本可能上升")
        mitigations.append("强化差异化卖点 + 精准长尾词")

    if supply and supply.weight_g and supply.weight_g >= 900:
        warnings.append("重量偏大，FBA 与头程侵蚀利润")
        mitigations.append("优化包装减重或改组合策略")

    if "electronic" in (candidate.category or "").lower() or "battery" in candidate.title_proto.lower():
        blockers.append("带电/电池类目对新手风险高")
        level = "high"

    if level == "low" and not warnings:
        mitigations.append("按 GPSR 完善标签与责任人信息即可推进")

    return RiskProfile(
        candidate_id=candidate.candidate_id,
        level=level if level in {"low", "mid", "high"} else "mid",
        blockers=blockers,
        warnings=warnings,
        cert_needed=cert_needed,
        mitigations=mitigations,
    )
