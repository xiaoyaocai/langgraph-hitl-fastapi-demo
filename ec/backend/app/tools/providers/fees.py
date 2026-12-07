"""Amazon 费用数据 Provider：版本化费用表，供利润引擎计算。"""

from __future__ import annotations

from typing import Any

from app.tools import mock_data
from app.tools.providers.base import BaseProvider


class AmazonFeeProvider(BaseProvider):
    """Amazon.de 佣金 / FBA / 头程等费用假设。"""

    name = "fees"

    def fee_table(self) -> tuple[dict[str, Any], str, list[str]]:
        """返回德国站费用表；当前以版本化本地表为主，可后续替换官方计算器。"""
        warnings: list[str] = []
        table = mock_data.amazon_de_fee_table()
        mode = "mock"
        if self._should_call_live():
            warnings.append("官方费用 API 未接入，使用版本化本地费用表")
            mode = "hybrid"
        return table, mode, warnings
