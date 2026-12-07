"""任务状态仓储：进程内字典实现，可替换为 Mongo/Redis。"""

from __future__ import annotations

import threading
import uuid
from typing import Any

from app.models.schemas import SelectionStateView


class InMemoryStateStore:
    """线程安全的内存任务存储，便于本地演示与单机开发。"""

    def __init__(self):
        """初始化锁与任务字典。"""
        self._lock = threading.Lock()
        self._tasks: dict[str, SelectionStateView] = {}

    def create(self, initial: SelectionStateView | None = None) -> SelectionStateView:
        """创建新任务并返回视图。"""
        task_id = str(uuid.uuid4())
        state = initial or SelectionStateView(task_id=task_id)
        state.task_id = task_id
        with self._lock:
            self._tasks[task_id] = state
        return state

    def get(self, task_id: str) -> SelectionStateView | None:
        """按 ID 读取任务状态。"""
        with self._lock:
            return self._tasks.get(task_id)

    def save(self, state: SelectionStateView) -> SelectionStateView:
        """覆盖保存任务状态。"""
        with self._lock:
            self._tasks[state.task_id] = state
        return state

    def append_event(self, task_id: str, event: dict[str, Any]) -> None:
        """追加 SSE/审计事件。"""
        with self._lock:
            state = self._tasks.get(task_id)
            if not state:
                return
            events = list(state.events)
            events.append(event)
            state.events = events
            self._tasks[task_id] = state


STORE = InMemoryStateStore()
