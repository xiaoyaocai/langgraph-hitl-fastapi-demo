"""请求级运行时上下文：向 Tool 注入 use_live 与卖家画像。"""

from __future__ import annotations

import contextvars

from app.models.schemas import UserProfile

use_live_var: contextvars.ContextVar[bool] = contextvars.ContextVar("ec_use_live", default=False)
profile_var: contextvars.ContextVar[UserProfile] = contextvars.ContextVar("ec_profile", default=UserProfile())


def set_runtime(use_live: bool, profile: UserProfile | None = None) -> None:
    """设置当前任务的数据模式与卖家画像。"""
    use_live_var.set(bool(use_live))
    profile_var.set(profile or UserProfile())


def get_use_live() -> bool:
    """读取当前是否走 live 数据。"""
    return bool(use_live_var.get())


def get_profile() -> UserProfile:
    """读取当前卖家画像。"""
    return profile_var.get() or UserProfile()
