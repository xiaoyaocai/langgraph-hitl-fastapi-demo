"""稳卖（Wenmai）标准 API 客户端：对接 wenmai-skills 同源网关。"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.request
from typing import Any


DEFAULT_ORIGIN = "https://all-api.wenmai-ai.com"
BASE_PATH = "/wmapi/v1"


class WenmaiApiError(RuntimeError):
    """Wenmai API 调用失败时抛出，消息已脱敏。"""


class WenmaiClient:
    """调用 Wenmai `/wmapi/v1/*` 固定端点，供各 Provider 复用。"""

    def __init__(self, api_key: str | None = None, origin: str | None = None, timeout: int | None = None):
        """初始化客户端：优先读环境变量 WENMAI_API_KEY / WENMAI_SECRET_KEY。"""
        self.api_key = api_key or os.environ.get("WENMAI_API_KEY") or os.environ.get("WENMAI_SECRET_KEY")
        self.origin = (origin or os.environ.get("WENMAI_API_ORIGIN") or DEFAULT_ORIGIN).rstrip("/")
        self.timeout = timeout or int(os.environ.get("WENMAI_API_TIMEOUT", "120"))

    @property
    def available(self) -> bool:
        """是否已配置可用 API Key。"""
        return bool(self.api_key)

    def post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        """向指定相对路径发起 POST，返回解析后的 JSON 对象。"""
        if not self.api_key:
            raise WenmaiApiError("缺少 WENMAI_API_KEY，请到 https://agent.wenmai-ai.com/ 获取 secret-key")
        url = f"{self.origin}{BASE_PATH}/{path.strip('/')}"
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        request = urllib.request.Request(
            url,
            data=body,
            method="POST",
            headers={
                "Content-Type": "application/json",
                "secret-key": self.api_key,
                "User-Agent": "EC-Selection-Agent/1.0",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=self.timeout) as response:
                raw = response.read().decode("utf-8")
        except urllib.error.HTTPError as exc:
            detail = exc.read().decode("utf-8", errors="replace") if exc.fp else str(exc.reason)
            raise WenmaiApiError(f"Wenmai HTTP {exc.code}: {detail[:300]}") from exc
        except urllib.error.URLError as exc:
            raise WenmaiApiError(f"Wenmai 连接失败: {exc.reason}") from exc
        except TimeoutError as exc:
            raise WenmaiApiError("Wenmai 请求超时") from exc

        try:
            result = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise WenmaiApiError("Wenmai 返回非 JSON") from exc
        if not isinstance(result, dict):
            raise WenmaiApiError("Wenmai 返回顶层类型异常")
        return result
