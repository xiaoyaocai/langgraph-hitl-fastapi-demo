"""供应链 Provider：映射 wenmai-sorftime-ali1688-product-search。"""

from __future__ import annotations

from typing import Any

from app.tools import mock_data
from app.tools.providers.base import BaseProvider


class SupplyChainProvider(BaseProvider):
    """1688 供应链价格、重量、包装相关数据。"""

    name = "supply"

    def search_products(self, keyword: str | None = None, page: int = 1) -> tuple[dict[str, Any], str, list[str]]:
        """1688 多维搜索；无 keyword 时退回 mock 候选报价。"""

        def live():
            """调用 Sorftime 1688 商品搜索真实接口。"""
            payload: dict[str, Any] = {"page": page}
            # 部分网关实现可能接受 keyword 扩展字段；仅透传已文档化字段时保持空对象+page
            return self.client.post("sorftime/ali1688-product-search", payload)

        return self.call_or_mock(live, lambda: mock_data.mock_supply(keyword or "c_spatula"))

    def quote_for_candidate(self, candidate_id: str, keyword: str | None = None) -> tuple[dict[str, Any], str, list[str]]:
        """按候选获取报价：live 时尝试 1688 搜索，失败降级为候选结构化 mock。"""

        def live():
            """live 模式下请求 1688 搜索一页结果，供后续匹配报价。"""
            # 文档化字段不含 keyword；先拉一页再由上层按标题近似匹配，当前保留原始响应供分析
            return self.client.post("sorftime/ali1688-product-search", {"page": 1})

        def mock():
            """返回与候选 ID 对应的结构化 Mock 供应链报价。"""
            return mock_data.mock_supply(candidate_id)

        return self.call_or_mock(live, mock)
