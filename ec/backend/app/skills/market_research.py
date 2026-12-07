"""市场研究 Skill：搜索量、趋势、季节性快照。"""

from __future__ import annotations

from typing import Any

from app.models.schemas import DataGap, Evidence, MarketSnapshot, SkillResponse, UserProfile
from app.skills.base import BaseSkill
from app.tools.wenmai_client import WenmaiApiError

_MONTH_CODE = {
    "S1": "Jan",
    "S2": "Feb",
    "S3": "Mar",
    "S4": "Apr",
    "S5": "May",
    "S6": "Jun",
    "S7": "Jul",
    "S8": "Aug",
    "S9": "Sep",
    "S10": "Oct",
    "S11": "Nov",
    "S12": "Dec",
}


def _parse_market_period(market_period: Any) -> tuple[float | None, list[str]]:
    """从卖家精灵 marketPeriod 字段解析季节性指数与旺季月份，替代原先 mock 候选补全。"""
    if not market_period or not isinstance(market_period, str):
        return None, []
    parts = [p.strip() for p in market_period.replace(" ", "").split(",") if p.strip()]
    if not parts:
        return None, []
    if "N" in parts:
        return 0.2, ["All-year"]
    if "I" in parts:
        return 0.35, ["All-year"]
    if "D" in parts:
        return 0.25, ["All-year"]
    months = [_MONTH_CODE[p] for p in parts if p in _MONTH_CODE]
    if not months:
        return None, []
    return min(0.9, 0.4 + 0.1 * len(months)), months


class MarketResearchSkill(BaseSkill):
    """从 Wenmai 真实 keyword/market API 构建 MarketSnapshot 列表，不再使用 mock 数据。"""

    name = "market_research"

    def __init__(self, use_live: bool = True):
        """强制注入 live 门面；忽略外部 mock 开关与 EC_DATA_MODE=mock，确保只拉真实环境数据。"""
        super().__init__(use_live=True)
        self.facade.market.mode = "live"
        self.facade.keyword.mode = "live"

    def run(self, profile: UserProfile, seed_keywords: list[str] | None = None) -> SkillResponse:
        """执行市场需求调研：直连卖家精灵 keyword-research / market-research，标准化为快照。"""
        gaps: list[DataGap] = []
        evidence: list[Evidence] = []
        snapshots: list[MarketSnapshot] = []

        try:
            bundled = self.facade.run(
                phase="keyword",
                marketplace=profile.marketplace,
                keyword=(seed_keywords or [None])[0] if seed_keywords else None,
            )
        except WenmaiApiError as exc:
            gaps.append(
                DataGap(
                    field="keyword_provider",
                    impact=str(exc),
                    severity="high",
                    suggested_action="配置有效的 WENMAI_API_KEY 并确认能访问 Wenmai 网关",
                )
            )
            return self.ok(
                data={"snapshots": [], "data_mode": "live", "sources": []},
                evidence=evidence,
                gaps=gaps,
                confidence=0.1,
                next_actions=["修复 Wenmai 凭证后重跑市场需求调研"],
            )

        keyword_payload = (bundled.get("bundled_dataset") or {}).get("keyword") or {}
        items = ((keyword_payload.get("data") or {}).get("items")) or []

        for item in items[:8]:
            keyword = item.get("keywords") or item.get("keyword") or ""
            volume = item.get("searches")
            growth = item.get("growth") or item.get("searchNearlyCr")
            seasonality, peak_months = _parse_market_period(item.get("marketPeriod"))
            if seasonality is None:
                gaps.append(
                    DataGap(
                        field=f"seasonality:{keyword}",
                        impact="真实接口未返回 marketPeriod，季节性无法量化",
                        severity="low",
                        suggested_action="后续可补采 keyword-research/trends",
                    )
                )
                peak_months = peak_months or ["Unknown"]
            if volume is None:
                gaps.append(
                    DataGap(
                        field=f"search_volume:{keyword}",
                        impact="无法判断真实需求规模",
                        severity="high",
                        suggested_action="检查 keyword-research 返回字段或换种子词重试",
                    )
                )
            snapshots.append(
                MarketSnapshot(
                    keyword=keyword,
                    search_volume=volume,
                    trend_score=float(growth) / 100.0 if isinstance(growth, (int, float)) else None,
                    yoy_growth=float(growth) if isinstance(growth, (int, float)) else None,
                    seasonality_index=seasonality,
                    peak_months=peak_months,
                    confidence=0.85,
                    evidence=[Evidence(source="wenmai:keyword-research", metric="searches", value=volume)],
                )
            )
            evidence.append(Evidence(source="wenmai:keyword-research", metric="keyword", value=keyword))
            if item.get("marketPeriod") is not None:
                evidence.append(Evidence(source="wenmai:keyword-research", metric="marketPeriod", value=item.get("marketPeriod")))

        try:
            market_bundle = self.facade.run(phase="market", marketplace=profile.marketplace)
            evidence.append(Evidence(source="wenmai:market-research", metric="bundle_mode", value=market_bundle.get("data_mode")))
            for w in market_bundle.get("warnings") or []:
                gaps.append(DataGap(field="market_provider", impact=w, severity="medium", suggested_action="检查 WENMAI_API_KEY 与 market-research 权限"))
        except WenmaiApiError as exc:
            gaps.append(
                DataGap(
                    field="market_provider",
                    impact=str(exc),
                    severity="medium",
                    suggested_action="配置有效的 WENMAI_API_KEY 并确认 market-research 可用",
                )
            )

        for w in bundled.get("warnings") or []:
            gaps.append(DataGap(field="keyword_provider", impact=w, severity="medium", suggested_action="检查 WENMAI_API_KEY 与 keyword-research 权限"))

        return self.ok(
            data={"snapshots": [s.model_dump() for s in snapshots], "data_mode": "live", "sources": bundled.get("sources")},
            evidence=evidence,
            gaps=gaps,
            confidence=0.75 if snapshots else 0.25,
            next_actions=["基于高搜索+正增长关键词进入候选发现"],
        )
