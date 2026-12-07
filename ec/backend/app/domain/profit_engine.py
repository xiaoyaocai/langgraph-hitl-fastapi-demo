"""利润测算引擎：售价/佣金/FBA/广告/物流由代码计算，禁止模型口算。"""

from __future__ import annotations

from typing import Any, Literal

from app.models.schemas import CandidateProduct, ProfitSheet, SupplyQuote

CNY_TO_EUR = 0.13


def _fba_fee(weight_g: float, fee_table: dict[str, Any]) -> float:
    """按重量分段匹配 FBA 费用。"""
    rows = fee_table.get("fba_fee_by_weight") or []
    for row in rows:
        if weight_g <= float(row["max_g"]):
            return float(row["fee"])
    return float(rows[-1]["fee"]) if rows else 3.5


def _referral_rate(category: str, fee_table: dict[str, Any]) -> float:
    """按类目取佣金比例，缺省用默认值。"""
    mapping = fee_table.get("referral_rate_by_category") or {}
    return float(mapping.get(category, fee_table.get("referral_rate_default", 0.15)))


def calculate_profit(candidate: CandidateProduct, supply: SupplyQuote, fee_table: dict[str, Any], scenario: Literal["optimistic", "base", "pessimistic"] = "base") -> ProfitSheet:
    """基于供应链与费用表计算指定情景的净利润与净利率。"""
    low, high = candidate.price_band_eur
    asp = (low + high) / 2.0
    acos = float(fee_table.get("default_acos", 0.25))
    return_rate = float(fee_table.get("return_reserve_rate", 0.04))

    if scenario == "optimistic":
        asp *= 1.08
        acos *= 0.8
        return_rate *= 0.7
    elif scenario == "pessimistic":
        asp *= 0.9
        acos *= 1.25
        return_rate *= 1.4

    unit_cny = supply.unit_cost_cny or 0.0
    pack_cny = supply.packaging_cost_cny or 0.0
    cogs_eur = (unit_cny + pack_cny) * CNY_TO_EUR
    weight_g = supply.weight_g or candidate.approx_weight_g or 300.0
    inbound = (weight_g / 1000.0) * float(fee_table.get("inbound_per_kg_eur", 3.2))
    referral = asp * _referral_rate(candidate.category, fee_table)
    fba = _fba_fee(weight_g, fee_table)
    ads = asp * acos
    returns = asp * return_rate
    other = 0.15
    net = asp - cogs_eur - inbound - referral - fba - ads - returns - other
    margin = net / asp if asp else 0.0
    contribution = asp - cogs_eur - inbound - referral - fba - returns - other
    breakeven = max(0.0, contribution / asp) if asp else None

    return ProfitSheet(
        candidate_id=candidate.candidate_id,
        asp_eur=round(asp, 2),
        cogs_eur=round(cogs_eur, 2),
        inbound_eur=round(inbound, 2),
        referral_fee_eur=round(referral, 2),
        fba_fee_eur=round(fba, 2),
        ads_eur=round(ads, 2),
        return_reserve_eur=round(returns, 2),
        other_eur=other,
        net_profit_eur=round(net, 2),
        net_margin=round(margin, 4),
        breakeven_acos=round(breakeven, 4) if breakeven is not None else None,
        scenario=scenario,
        assumptions={
            "acos": acos,
            "return_rate": return_rate,
            "cny_to_eur": CNY_TO_EUR,
            "fee_table_version": fee_table.get("version"),
        },
    )


def calculate_scenarios(candidate: CandidateProduct, supply: SupplyQuote, fee_table: dict[str, Any]) -> list[ProfitSheet]:
    """输出乐观/基准/悲观三套利润情景。"""
    return [
        calculate_profit(candidate, supply, fee_table, "optimistic"),
        calculate_profit(candidate, supply, fee_table, "base"),
        calculate_profit(candidate, supply, fee_table, "pessimistic"),
    ]
