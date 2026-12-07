"""利润计算 Skill：拉供应链报价并调用利润引擎。"""

from __future__ import annotations

from app.domain.profit_engine import calculate_scenarios
from app.models.schemas import CandidateProduct, Evidence, SkillResponse, SupplyQuote, UserProfile
from app.skills.base import BaseSkill


class ProfitSkill(BaseSkill):
    """供应链分析 + 三情景利润测算。"""

    name = "profit_calculation"

    def run(self, candidates: list[CandidateProduct], profile: UserProfile) -> SkillResponse:
        """为每个候选生成 SupplyQuote 与 ProfitSheet 列表。"""
        supply_map: dict[str, SupplyQuote] = {}
        profit_map: dict[str, list] = {}
        evidence: list[Evidence] = []

        fee_bundle = self.facade.run(phase="fees", marketplace=profile.marketplace)
        fee_table = (fee_bundle.get("bundled_dataset") or {}).get("fees") or {}

        for cand in candidates:
            bundled = self.facade.run(phase="supply", marketplace=profile.marketplace, candidate_id=cand.candidate_id)
            raw = ((bundled.get("bundled_dataset") or {}).get("supply") or {}).get("data") or {}
            unit_cny = raw.get("price") or raw.get("unit_cost_cny")
            quote = SupplyQuote(
                candidate_id=cand.candidate_id,
                unit_cost_cny=float(unit_cny) if unit_cny is not None else None,
                unit_cost_eur=round(float(unit_cny) * 0.13, 2) if unit_cny is not None else None,
                moq=raw.get("moq"),
                weight_g=raw.get("weight_g") or cand.approx_weight_g,
                packaging_cost_cny=raw.get("packaging_cost_cny"),
                lead_days=raw.get("lead_days"),
                supplier_name=raw.get("store_name"),
                product_url=raw.get("url"),
                evidence=[Evidence(source="wenmai:ali1688", metric="price_cny", value=unit_cny)],
            )
            supply_map[cand.candidate_id] = quote
            sheets = calculate_scenarios(cand, quote, fee_table)
            profit_map[cand.candidate_id] = sheets
            evidence.append(Evidence(source="profit_engine", metric="base_margin", value=next(s.net_margin for s in sheets if s.scenario == "base")))

        return self.ok(
            data={
                "supply": {k: v.model_dump() for k, v in supply_map.items()},
                "profits": {k: [p.model_dump() for p in v] for k, v in profit_map.items()},
                "fee_table_version": fee_table.get("version"),
            },
            evidence=evidence,
            confidence=0.8,
        )
