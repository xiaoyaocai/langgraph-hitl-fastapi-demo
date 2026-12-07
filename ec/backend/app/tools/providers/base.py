"""Provider 基类：统一 live/mock 切换与缺口记录。"""

from __future__ import annotations

import os
from typing import Any, Literal

from app.tools.wenmai_client import WenmaiApiError, WenmaiClient


DataMode = Literal["mock", "live", "hybrid"]


def resolve_data_mode(use_live: bool = False) -> DataMode:
    """根据请求与环境变量决定数据模式。"""
    env_mode = (os.environ.get("EC_DATA_MODE") or "").strip().lower()
    if env_mode in {"mock", "live", "hybrid"}:
        return env_mode  # type: ignore[return-value]
    if use_live:
        return "live"
    return "mock"


class BaseProvider:
    """所有数据 Provider 的公共能力：Wenmai 客户端与降级策略。"""

    name: str = "base"

    def __init__(self, use_live: bool = False):
        """初始化 Provider，注入 Wenmai 客户端。"""
        self.use_live = use_live
        self.mode = resolve_data_mode(use_live)
        self.client = WenmaiClient()

    def _should_call_live(self) -> bool:
        """判断当前是否应尝试真实 API。"""
        if self.mode == "mock":
            return False
        if self.mode == "live":
            return True
        return self.client.available

    def call_or_mock(self, live_fn, mock_fn) -> tuple[dict[str, Any], str, list[str]]:
        """按模式调用：live 只走真实 API（失败直接抛错）；hybrid 失败可降级 mock；mock 仅本地假数据。"""
        warnings: list[str] = []
        if self._should_call_live() and self.client.available:
            try:
                return live_fn(), "live", warnings
            except WenmaiApiError as exc:
                if self.mode == "live":
                    raise
                warnings.append(f"{self.name} live 失败，降级 mock：{exc}")
                return mock_fn(), "hybrid", warnings
        if self._should_call_live() and not self.client.available:
            if self.mode == "live":
                raise WenmaiApiError(f"{self.name} 未配置 WENMAI_API_KEY，无法拉取真实数据")
            warnings.append(f"{self.name} 未配置 WENMAI_API_KEY，使用 mock")
            return mock_fn(), "hybrid", warnings
        return mock_fn(), "mock", warnings
