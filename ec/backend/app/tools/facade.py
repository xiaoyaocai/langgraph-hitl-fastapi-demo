"""门面工具：对 Agent/编排层只暴露 germany_product_research，内部多 Provider。"""

from __future__ import annotations

from typing import Any, Literal

from app.tools.providers.competition import CompetitionDataProvider
from app.tools.providers.fees import AmazonFeeProvider
from app.tools.providers.keyword import KeywordDataProvider
from app.tools.providers.market import MarketDataProvider
from app.tools.providers.supply import SupplyChainProvider

Phase = Literal["market", "keyword", "competition", "supply", "fees", "all"]


class GermanyProductResearchFacade:
    """德国选品数据门面：一次调用可按 phase 拉取捆绑数据集。"""

    def __init__(self, use_live: bool = False):
        """注入各 Provider，统一 live/mock 开关。"""
        self.use_live = use_live
        self.market = MarketDataProvider(use_live=use_live)
        self.keyword = KeywordDataProvider(use_live=use_live)
        self.competition = CompetitionDataProvider(use_live=use_live)
        self.supply = SupplyChainProvider(use_live=use_live)
        self.fees = AmazonFeeProvider(use_live=use_live)

    def run(self, phase: Phase, marketplace: str = "DE", query: str = "", candidate_id: str | None = None, keyword: str | None = None) -> dict[str, Any]:
        """按阶段执行内部工具调用，返回 bundled_dataset + gaps/sources/warnings。"""
        sources: list[dict[str, Any]] = []
        warnings: list[str] = []
        data: dict[str, Any] = {}

        def _record(name: str, payload: dict[str, Any], mode: str, warns: list[str]):
            """汇总单个 Provider 的结果、数据模式与告警到门面返回包。"""
            sources.append({"tool": name, "mode": mode})
            warnings.extend(warns)
            data[name] = payload

        if phase in ("market", "all"):
            payload, mode, warns = self.market.fetch_market_research(marketplace=marketplace)
            _record("market", payload, mode, warns)

        if phase in ("keyword", "all"):
            payload, mode, warns = self.keyword.research(marketplace=marketplace, keywords=keyword or None)
            _record("keyword", payload, mode, warns)

        if phase in ("competition", "all"):
            cid = candidate_id or "c_spatula"
            payload, mode, warns = self.competition.competition_for_candidate(cid, marketplace=marketplace)
            _record("competition", payload, mode, warns)
            if keyword:
                ps, pmode, pwarns = self.competition.product_search(marketplace, keyword)
                _record("product_search", ps, pmode, pwarns)

        if phase in ("supply", "all"):
            cid = candidate_id or keyword or "c_spatula"
            payload, mode, warns = self.supply.quote_for_candidate(cid, keyword=keyword)
            _record("supply", payload, mode, warns)

        if phase in ("fees", "all"):
            payload, mode, warns = self.fees.fee_table()
            _record("fees", payload, mode, warns)

        modes = {s["mode"] for s in sources}
        if modes == {"live"}:
            data_mode = "live"
        elif modes == {"mock"} or not modes:
            data_mode = "mock"
        else:
            data_mode = "hybrid"

        return {
            "phase": phase,
            "query": query,
            "marketplace": marketplace,
            "bundled_dataset": data,
            "sources": sources,
            "warnings": warnings,
            "data_mode": data_mode,
        }
