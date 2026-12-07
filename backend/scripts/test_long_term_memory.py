"""Full tests for long-term memory extraction + MongoDB persistence."""

from __future__ import annotations

import json
import os
import sys
import time
import traceback
from pathlib import Path
from typing import Any
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from dotenv import load_dotenv

load_dotenv(BACKEND / ".env")

BASE = os.getenv("TEST_BASE_URL", "http://127.0.0.1:8000")
RESULTS: list[dict[str, Any]] = []
PY = sys.executable


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append({"name": name, "ok": ok, "detail": detail})
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))


def http_json(method: str, path: str, body: dict | None = None, timeout: float = 180.0) -> tuple[int, Any]:
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = Request(f"{BASE}{path}", data=data, headers=headers, method=method)
    try:
        with urlopen(req, timeout=timeout) as resp:
            raw = resp.read().decode("utf-8")
            return resp.status, json.loads(raw) if raw else None
    except HTTPError as e:
        raw = e.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(raw) if raw else {"detail": str(e)}
        except json.JSONDecodeError:
            payload = {"detail": raw or str(e)}
        return e.code, payload


def ltm_count(user_id: str) -> int:
    from app.mongo import get_long_term_memory_collection

    return get_long_term_memory_collection().count_documents({"user_id": user_id})


def ltm_contents(user_id: str) -> list[str]:
    from app.mongo import get_long_term_memory_collection

    docs = list(
        get_long_term_memory_collection()
        .find({"user_id": user_id})
        .sort("updated_at", -1)
    )
    return [str(d.get("content") or "") for d in docs]


def cleanup(user_id: str) -> None:
    from app.mongo import get_long_term_memory_collection

    get_long_term_memory_collection().delete_many({"user_id": user_id})


def test_imports_and_prompt() -> None:
    try:
        from app.memory import MEMORY_SYSTEM_PROMPT, MemoryExtractionResult, MemoryItem
        from app.mongo import get_long_term_memory_collection

        markers = [
            "short_term",
            "long_term",
            "不需要记忆",
            "不要把所有用户输入都存入长期记忆",
            "忘记或删除",
            "结构化 Schema",
        ]
        missing = [m for m in markers if m not in MEMORY_SYSTEM_PROMPT]
        col = get_long_term_memory_collection()
        record(
            "prompt_and_collection",
            not missing and col.name == "long_term_memory",
            f"missing={missing} collection={col.full_name}",
        )
        # schema sanity
        item = MemoryItem(
            action="save",
            memory_type="long_term",
            content="x",
            reason="y",
        )
        result = MemoryExtractionResult(items=[item])
        record("schema_roundtrip", result.items[0].memory_type == "long_term", result.model_dump_json())
    except Exception as e:
        record("prompt_and_collection", False, f"{type(e).__name__}: {e}")
        record("schema_roundtrip", False, "skipped")


def test_apply_rules_without_llm() -> None:
    uid = f"ltm-unit-{int(time.time())}"
    cleanup(uid)
    try:
        from app.memory import MemoryExtractionResult, MemoryItem, apply_memory_extraction

        applied = apply_memory_extraction(
            MemoryExtractionResult(
                items=[
                    MemoryItem(
                        action="save",
                        memory_type="long_term",
                        content="用户偏好简洁回答",
                        reason="长期偏好",
                    ),
                    MemoryItem(
                        action="save",
                        memory_type="short_term",
                        content="正在调试第3课",
                        reason="当前任务",
                    ),
                    MemoryItem(
                        action="skip",
                        memory_type="none",
                        content="你好",
                        reason="问候",
                    ),
                    MemoryItem(
                        action="save",
                        memory_type="long_term",
                        content="用户是 Python 工程师",
                        reason="职业背景",
                    ),
                ]
            ),
            user_id=uid,
            source_thread_id="t-unit",
        )
        contents = ltm_contents(uid)
        ok = (
            applied["saved"] == ["用户偏好简洁回答", "用户是 Python 工程师"]
            and applied["skipped"] == 2
            and set(contents) == {"用户偏好简洁回答", "用户是 Python 工程师"}
        )
        record("apply_save_filters", ok, f"applied={applied} contents={contents}")

        deleted = apply_memory_extraction(
            MemoryExtractionResult(
                items=[
                    MemoryItem(
                        action="delete",
                        memory_type="long_term",
                        content="用户偏好简洁回答",
                        reason="用户要求忘记",
                    )
                ]
            ),
            user_id=uid,
        )
        contents2 = ltm_contents(uid)
        ok_del = (
            deleted["deleted"] == ["用户偏好简洁回答"]
            and contents2 == ["用户是 Python 工程师"]
        )
        record("apply_delete_flow", ok_del, f"deleted={deleted} remaining={contents2}")
    except Exception as e:
        record("apply_save_filters", False, f"{type(e).__name__}: {e}\n{traceback.format_exc()}")
        record("apply_delete_flow", False, "skipped")
    finally:
        cleanup(uid)


def test_llm_extraction_classification() -> None:
    if not os.getenv("OPENAI_API_KEY"):
        record("llm_extract_long_term", False, "skipped: no OPENAI_API_KEY")
        record("llm_extract_greeting_skip", False, "skipped")
        record("llm_extract_forget", False, "skipped")
        return

    from app.memory import extract_memories, apply_memory_extraction

    uid = f"ltm-llm-{int(time.time())}"
    cleanup(uid)
    try:
        # Should produce at least one long_term save
        ext1 = extract_memories(
            [],
            human_request="请长期记住：我是一名专注 FastAPI 与 LangGraph 的后端工程师，回答请尽量简洁。",
            assistant_response="好的，我已记下您的职业背景和简洁回答偏好。",
        )
        has_lt = any(
            i.action == "save" and i.memory_type == "long_term" for i in ext1.items
        )
        record(
            "llm_extract_long_term",
            has_lt,
            f"items={ext1.model_dump()}",
        )
        apply_memory_extraction(ext1, user_id=uid, source_thread_id="t-llm")
        after_save = ltm_count(uid)
        record("llm_persist_mongo", after_save > 0, f"count={after_save} contents={ltm_contents(uid)}")

        # Greeting should not force long_term saves (allow empty or skip-only)
        ext2 = extract_memories(
            [],
            human_request="你好",
            assistant_response="你好！有什么可以帮你的？",
        )
        bad_saves = [
            i for i in ext2.items if i.action == "save" and i.memory_type == "long_term"
        ]
        record(
            "llm_extract_greeting_skip",
            len(bad_saves) == 0,
            f"items={ext2.model_dump()}",
        )

        # Forget flow
        seed_contents = ltm_contents(uid)
        forget_target = seed_contents[0] if seed_contents else "后端工程师"
        ext3 = extract_memories(
            [],
            human_request=f"请忘记：{forget_target}",
            assistant_response="好的，已删除相关长期记忆。",
        )
        has_delete = any(i.action == "delete" for i in ext3.items)
        record("llm_extract_forget", has_delete, f"items={ext3.model_dump()}")
        if has_delete:
            apply_memory_extraction(ext3, user_id=uid)
            record(
                "llm_delete_mongo",
                forget_target not in ltm_contents(uid),
                f"remaining={ltm_contents(uid)}",
            )
        else:
            record("llm_delete_mongo", False, "skipped: no delete action from LLM")
    except Exception as e:
        record("llm_extract_long_term", False, f"{type(e).__name__}: {e}\n{traceback.format_exc()}")
        record("llm_extract_greeting_skip", False, "skipped")
        record("llm_extract_forget", False, "skipped")
        record("llm_persist_mongo", False, "skipped")
        record("llm_delete_mongo", False, "skipped")
    finally:
        cleanup(uid)


def test_graph_finalize_writes_ltm() -> None:
    """End-to-end via /graph/start + approve with memorable user_id."""
    uid = f"ltm-api-{int(time.time())}"
    cleanup(uid)
    try:
        code, start = http_json(
            "POST",
            "/graph/start",
            {
                "human_request": (
                    "请长期记住：我叫测试用户甲，职业是数据工程师，"
                    "技术栈是 Spark 和 Python，回答请用中文且简短。"
                ),
                "user_id": uid,
            },
        )
        thread_id = start.get("thread_id") if isinstance(start, dict) else None
        record(
            "api_graph_start",
            code == 200 and bool(thread_id) and start.get("run_status") == "user_feedback",
            f"status={code} body_keys={list(start) if isinstance(start, dict) else start}",
        )
        if not thread_id:
            record("api_graph_approve_ltm", False, "skipped: no thread_id")
            return

        # Before approve, finalize has not run → ideally no LTM yet
        before = ltm_count(uid)
        record("api_ltm_before_finalize", before == 0, f"count={before}")

        code, done = http_json(
            "POST",
            "/graph/resume",
            {
                "thread_id": thread_id,
                "review_action": "approved",
                "user_id": uid,
            },
        )
        ok_done = code == 200 and isinstance(done, dict) and done.get("run_status") == "finished"
        record(
            "api_graph_approve",
            bool(ok_done),
            f"status={code} run_status={(done or {}).get('run_status') if isinstance(done, dict) else done}",
        )

        # give a moment for sync write (should already be sync)
        after = ltm_count(uid)
        contents = ltm_contents(uid)
        # Expect at least one long-term memory about user/preferences
        joined = " ".join(contents)
        meaningful = after > 0 and (
            "数据" in joined
            or "工程师" in joined
            or "Spark" in joined
            or "Python" in joined
            or "简洁" in joined
            or "简短" in joined
            or "中文" in joined
            or "测试用户" in joined
        )
        record(
            "api_graph_approve_ltm",
            meaningful,
            f"count={after} contents={contents}",
        )

        # Injection: new thread should see prior memory in behavior (soft check via format)
        from app.memory import format_long_term_context

        ctx = format_long_term_context(uid)
        record("api_format_context", "长期记忆" in ctx and len(contents) > 0, ctx[:300])
    except URLError as e:
        record("api_graph_start", False, f"API unreachable: {e}")
        record("api_ltm_before_finalize", False, "skipped")
        record("api_graph_approve", False, "skipped")
        record("api_graph_approve_ltm", False, "skipped")
        record("api_format_context", False, "skipped")
    except Exception as e:
        record("api_graph_approve_ltm", False, f"{type(e).__name__}: {e}\n{traceback.format_exc()}")
    finally:
        cleanup(uid)


def test_checkpointer_type() -> None:
    try:
        from app.graph import graph
        from app.mongo import ChineseIOMongoDBSaver, get_short_term_memory_checkpointer

        cp = get_short_term_memory_checkpointer()
        ok = isinstance(graph.checkpointer, ChineseIOMongoDBSaver) and graph.checkpointer is cp
        record(
            "graph_checkpointer_type",
            ok,
            f"type={type(graph.checkpointer).__name__}",
        )
    except Exception as e:
        record("graph_checkpointer_type", False, f"{type(e).__name__}: {e}")


def main() -> int:
    print(f"BASE={BASE}")
    print(f"OPENAI_API_KEY set={bool(os.getenv('OPENAI_API_KEY'))}")
    print("=" * 60)

    test_imports_and_prompt()
    test_apply_rules_without_llm()
    test_checkpointer_type()
    test_llm_extraction_classification()

    # API-dependent tests
    try:
        code, _ = http_json("GET", "/openapi.json", timeout=5.0)
        api_up = code == 200
    except Exception as e:
        api_up = False
        print(f"API unreachable at {BASE}: {e}")

    if api_up:
        test_graph_finalize_writes_ltm()
    else:
        record("api_graph_start", False, f"skipped: API down at {BASE}")
        record("api_ltm_before_finalize", False, "skipped")
        record("api_graph_approve", False, "skipped")
        record("api_graph_approve_ltm", False, "skipped")
        record("api_format_context", False, "skipped")

    print("=" * 60)
    passed = sum(1 for r in RESULTS if r["ok"])
    failed = sum(1 for r in RESULTS if not r["ok"])
    print(f"TOTAL {len(RESULTS)}  PASS {passed}  FAIL {failed}")
    if failed:
        print("\nFailed cases:")
        for r in RESULTS:
            if not r["ok"]:
                print(f" - {r['name']}: {r['detail']}")
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
