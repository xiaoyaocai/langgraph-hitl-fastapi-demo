"""选品排序：硬约束否决 + 三目标加权软评分。"""

from __future__ import annotations

from app.models.schemas import (
    CandidateProduct,
    CompetitionReport,
    ObjectiveWeights,
    ProfitSheet,
    RankedItem,
    RiskProfile,
    SupplyQuote,
    UserProfile,
)


def _clamp01(value: float) -> float:
    """将分数截断到 0~1，避免加权后越界。"""
    return max(0.0, min(1.0, value))


def _cost_score(supply: SupplyQuote, profile: UserProfile) -> float:
    """采购成本越低、MOQ 越友好，分数越高。"""
    cost = supply.unit_cost_cny or profile.max_unit_cost_cny
    cost_part = _clamp01(1.0 - cost / max(profile.max_unit_cost_cny * 1.5, 1.0))
    moq = supply.moq or 100
    moq_part = _clamp01(1.0 - moq / 300.0)
    weight = supply.weight_g or 500
    light_part = _clamp01(1.0 - weight / 1200.0) if profile.prefer_lightweight else 0.7
    return 0.5 * cost_part + 0.25 * moq_part + 0.25 * light_part


def _margin_score(profits: list[ProfitSheet]) -> float:
    """取基准情景净利率映射到 0~1。"""
    base = next((p for p in profits if p.scenario == "base"), profits[0] if profits else None)
    if not base:
        return 0.0
    # 15% 净利率视为满分附近
    return _clamp01(base.net_margin / 0.15)


def _risk_score(risk: RiskProfile, competition: CompetitionReport | None) -> float:
    """风险越低分数越高；有 blocker 时由上层否决。"""
    level_map = {"low": 0.9, "mid": 0.55, "high": 0.2}
    score = level_map.get(risk.level, 0.5)
    if competition and competition.cr3 is not None:
        score *= _clamp01(1.1 - competition.cr3)
    if risk.warnings:
        score *= 0.9
    return _clamp01(score)


def rank_candidates(candidates: list[CandidateProduct], competition: dict[str, CompetitionReport], supply: dict[str, SupplyQuote], profits: dict[str, list[ProfitSheet]], risks: dict[str, RiskProfile], profile: UserProfile, weights: ObjectiveWeights) -> list[RankedItem]:
    """对候选综合排序；硬否决项写入 veto_reason 并沉底。"""
    ranked: list[RankedItem] = []
    for cand in candidates:
        risk = risks.get(cand.candidate_id) or RiskProfile(candidate_id=cand.candidate_id, level="mid")
        comp = competition.get(cand.candidate_id)
        sup = supply.get(cand.candidate_id) or SupplyQuote(candidate_id=cand.candidate_id)
        profs = profits.get(cand.candidate_id) or []

        veto = None
        if risk.blockers:
            veto = "；".join(risk.blockers)
        elif profile.avoid_electronics and "electronic" in (cand.category or "").lower():
            veto = "新手默认规避带电类目"
        elif (sup.unit_cost_cny or 0) > profile.max_unit_cost_cny * 1.8:
            veto = "采购成本远超新手预算"
        elif profs:
            base = next((p for p in profs if p.scenario == "base"), profs[0])
            if base.net_margin < 0:
                veto = "基准情景净利率为负"

        cost_s = _cost_score(sup, profile)
        margin_s = _margin_score(profs)
        risk_s = _risk_score(risk, comp)
        total = weights.low_cost * cost_s + weights.high_margin * margin_s + weights.low_risk * risk_s
        if veto:
            total = -1.0

        summary_bits = [
            f"成本分 {cost_s:.2f}",
            f"利润分 {margin_s:.2f}",
            f"风险分 {risk_s:.2f}",
        ]
        if profs:
            base = next((p for p in profs if p.scenario == "base"), profs[0])
            summary_bits.append(f"基准净利率 {base.net_margin:.1%}")

        ranked.append(
            RankedItem(
                candidate_id=cand.candidate_id,
                title_proto=cand.title_proto,
                total_score=round(total, 4),
                score_breakdown={"low_cost": round(cost_s, 4), "high_margin": round(margin_s, 4), "low_risk": round(risk_s, 4)},
                veto_reason=veto,
                summary="；".join(summary_bits),
            )
        )

    ranked.sort(key=lambda x: (x.veto_reason is not None, -x.total_score))
    return ranked
