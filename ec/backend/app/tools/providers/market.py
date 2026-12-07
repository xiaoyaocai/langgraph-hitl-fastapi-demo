"""市场数据 Provider：映射 wenmai-sellersprite-market-research / keyword trends。"""

from __future__ import annotations

from typing import Any

from app.tools import mock_data
from app.tools.providers.base import BaseProvider
from app.tools.wenmai_client import WenmaiApiError


class MarketDataProvider(BaseProvider):
    """跨境电商市场数据：类目规模、趋势入口。"""

    name = "market"

    def fetch_market_research(self, marketplace: str = "DE", department_keyword: str | None = None) -> tuple[dict[str, Any], str, list[str]]:
        """拉取类目市场研究；live 模式直连 `/sellersprite/market-research`，不再静默降级 mock。"""

        def live():
            """调用稳卖卖家精灵 market-research 真实接口。"""
            payload: dict[str, Any] = {"request": {"marketplace": marketplace, "page": 1, "size": 20}}
            if department_keyword:
                payload["request"]["departmentKeyword"] = department_keyword
            return self.client.post("sellersprite/market-research", payload)

        def mock():
            """仅在显式 mock/hybrid 降级路径返回本地假数据。"""
            return mock_data.mock_market_research(marketplace)

        if self.mode == "live":
            if not self.client.available:
                raise WenmaiApiError("market 未配置 WENMAI_API_KEY，无法拉取真实数据")
            return live(), "live", []
        return self.call_or_mock(live, mock)
