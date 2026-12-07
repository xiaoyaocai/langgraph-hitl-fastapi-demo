"""关键词 Provider：映射 wenmai-sellersprite-keyword-research / sif-keyword-overview。"""

from __future__ import annotations

from typing import Any

from app.tools import mock_data
from app.tools.providers.base import BaseProvider
from app.tools.wenmai_client import WenmaiApiError


class KeywordDataProvider(BaseProvider):
    """关键词及搜索量数据源。"""

    name = "keyword"

    def research(self, marketplace: str = "DE", keywords: str | None = None, min_searches: int = 3000) -> tuple[dict[str, Any], str, list[str]]:
        """调用卖家精灵 keyword-research；live 模式只走真实 API，不降级 mock。"""

        def live():
            """调用卖家精灵 keyword-research 真实接口拉取搜索量等指标。"""
            request: dict[str, Any] = {
                "marketplace": marketplace,
                "minSearches": min_searches,
                "page": 1,
                "size": 15,
                "order": {"field": "searches", "desc": True},
            }
            if keywords:
                request["keywords"] = keywords
            return self.client.post("sellersprite/keyword-research", {"request": request})

        if self.mode == "live":
            if not self.client.available:
                raise WenmaiApiError("keyword 未配置 WENMAI_API_KEY，无法拉取真实数据")
            return live(), "live", []
        return self.call_or_mock(live, lambda: mock_data.mock_keyword_research(marketplace))

    def sif_overview(self, marketplace: str, keyword: str) -> tuple[dict[str, Any], str, list[str]]:
        """可选：SIF 关键词需求概览，作为趋势补充。"""

        def live():
            """调用 SIF keyword-overview 真实接口补充关键词生命周期判断。"""
            return self.client.post(
                "sif/keyword-overview",
                {"request": {"marketplace": marketplace, "keyword": keyword}},
            )

        def mock():
            """SIF 不可用时返回占位结果，避免阻断主流程。"""
            return {"code": "OK", "data": {"keyword": keyword, "note": "sif mock skipped"}, "message": "mock"}

        return self.call_or_mock(live, mock)
