"""竞争商品数据 Provider：映射 product-search / competitor / concentration。"""

from __future__ import annotations

from typing import Any

from app.tools import mock_data
from app.tools.providers.base import BaseProvider


class CompetitionDataProvider(BaseProvider):
    """竞争商品与头部集中度相关数据。"""

    name = "competition"

    def product_search(self, marketplace: str, keyword: str) -> tuple[dict[str, Any], str, list[str]]:
        """按关键词搜索商品池，对接 `/sellersprite/product-search`。"""

        def live():
            """调用卖家精灵 product-search 拉取关键词商品池。"""
            return self.client.post(
                "sellersprite/product-search",
                {"request": {"marketplace": marketplace, "keyword": keyword, "page": 1, "size": 20}},
            )

        return self.call_or_mock(live, lambda: mock_data.mock_product_search(keyword))

    def competitor_lookup(self, marketplace: str, asin: str) -> tuple[dict[str, Any], str, list[str]]:
        """按 ASIN 查竞品，对接 `/sellersprite/competitor`。"""

        def live():
            """调用卖家精灵 competitor 接口查询指定 ASIN 竞品指标。"""
            return self.client.post(
                "sellersprite/competitor",
                {"request": {"marketplace": marketplace, "asin": asin}},
            )

        return self.call_or_mock(live, lambda: mock_data.mock_competition(asin if asin.startswith("c_") else "c_spatula"))

    def competition_for_candidate(self, candidate_id: str, marketplace: str = "DE", sample_asin: str | None = None) -> tuple[dict[str, Any], str, list[str]]:
        """按候选取竞争指标：有 sample ASIN 时走竞品 API，否则用结构化 mock。"""
        if sample_asin:
            return self.competitor_lookup(marketplace, sample_asin)
        warnings = ["内部候选无 ASIN，使用结构化竞争 mock"]
        return mock_data.mock_competition(candidate_id), "mock", warnings
