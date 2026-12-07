"""Full integration test for HITL FastAPI + MongoDB short-term memory."""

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


def record(name: str, ok: bool, detail: str = "") -> None:
    RESULTS.append({"name": name, "ok": ok, "detail": detail})
    status = "PASS" if ok else "FAIL"
    print(f"[{status}] {name}" + (f" — {detail}" if detail else ""))


def http_json(method: str, path: str, body: dict | None = None, timeout: float = 120.0) -> tuple[int, Any]:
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


def read_sse(path: str, timeout: float = 180.0) -> list[tuple[str, str]]:
    req = Request(f"{BASE}{path}", headers={"Accept": "text/event-stream"}, method="GET")
    events: list[tuple[str, str]] = []
    with urlopen(req, timeout=timeout) as resp:
        event = "message"
        data_lines: list[str] = []
        for raw in resp:
            line = raw.decode("utf-8", errors="replace").rstrip("\r\n")
            if line.startswith("event:"):
                event = line[6:].strip()
            elif line.startswith("data:"):
                data_lines.append(line[5:].lstrip())
            elif line == "":
                if data_lines:
                    events.append((event, "\n".join(data_lines)))
                event = "message"
                data_lines = []
    return events


def mongo_thread_count(thread_id: str) -> int:
    from app.mongo import get_short_term_memory_collection

    return get_short_term_memory_collection().count_documents({"thread_id": thread_id})


def test_openapi() -> None:
    code, payload = http_json("GET", "/openapi.json")
    paths = sorted((payload or {}).get("paths", {}).keys()) if isinstance(payload, dict) else []
    expected = {
        "/graph/start",
        "/graph/resume",
        "/graph/stream/create",
        "/graph/stream/resume",
        "/graph/stream/{thread_id}",
        "/mcp/start",
        "/mcp/approve",
    }
    missing = sorted(expected - set(paths))
    record("openapi_routes", code == 200 and not missing, f"status={code} missing={missing} routes={len(paths)}")


def test_mongo_ping() -> None:
    try:
        from app.mongo import get_mongo_client, get_mongo_db, get_short_term_memory_collection

        client = get_mongo_client()
        info = client.server_info()
        col = get_short_term_memory_collection()
        # touch collection (creates if missing after first write elsewhere)
        count = col.count_documents({})
        record(
            "mongo_connectivity",
            True,
            f"version={info.get('version')} db={get_mongo_db()} short_term_memory.count={count}",
        )
    except Exception as e:
        record("mongo_connectivity", False, f"{type(e).__name__}: {e}")


def test_checkpointer_unit() -> None:
    try:
        from langgraph.graph import END, START, StateGraph

        from app.mongo import get_short_term_memory_checkpointer

        cp = get_short_term_memory_checkpointer()
        thread_id = f"unit-{int(time.time())}"
        config = {"configurable": {"thread_id": thread_id}}

        def inc(x: int) -> int:
            return x + 1

        builder = StateGraph(int)
        builder.add_node("inc", inc)
        builder.add_edge(START, "inc")
        builder.add_edge("inc", END)
        graph = builder.compile(checkpointer=cp)
        out = graph.invoke(1, config)
        n = mongo_thread_count(thread_id)
        cp.delete_thread(thread_id)
        record("mongo_checkpointer_unit", out == 2 and n > 0, f"out={out} docs={n}")
    except Exception as e:
        record("mongo_checkpointer_unit", False, f"{type(e).__name__}: {e}\n{traceback.format_exc()}")


def test_blocking_hitl() -> str | None:
    # start
    code, start = http_json(
        "POST",
        "/graph/start",
        {"human_request": "Explain HITL in one short sentence."},
    )
    ok_start = code == 200 and isinstance(start, dict) and start.get("run_status") == "user_feedback"
    thread_id = start.get("thread_id") if isinstance(start, dict) else None
    record(
        "blocking_start",
        bool(ok_start and thread_id),
        f"status={code} run_status={(start or {}).get('run_status') if isinstance(start, dict) else start} "
        f"resp_len={len((start or {}).get('assistant_response') or '') if isinstance(start, dict) else 0}",
    )
    if not thread_id:
        record("blocking_feedback", False, "skipped: no thread_id")
        record("blocking_approve", False, "skipped: no thread_id")
        record("blocking_mongo_persist", False, "skipped: no thread_id")
        return None

    docs_after_start = mongo_thread_count(thread_id)
    record("blocking_mongo_after_start", docs_after_start > 0, f"docs={docs_after_start} thread={thread_id}")

    # feedback
    code, fb = http_json(
        "POST",
        "/graph/resume",
        {
            "thread_id": thread_id,
            "review_action": "feedback",
            "human_comment": "Make it even shorter, max 12 words.",
        },
    )
    ok_fb = code == 200 and isinstance(fb, dict) and fb.get("run_status") == "user_feedback"
    record(
        "blocking_feedback",
        bool(ok_fb),
        f"status={code} run_status={(fb or {}).get('run_status') if isinstance(fb, dict) else fb}",
    )

    # approve
    code, done = http_json(
        "POST",
        "/graph/resume",
        {"thread_id": thread_id, "review_action": "approved"},
    )
    ok_done = code == 200 and isinstance(done, dict) and done.get("run_status") == "finished"
    record(
        "blocking_approve",
        bool(ok_done and (done or {}).get("assistant_response")),
        f"status={code} run_status={(done or {}).get('run_status') if isinstance(done, dict) else done} "
        f"resp_len={len((done or {}).get('assistant_response') or '') if isinstance(done, dict) else 0}",
    )

    docs_final = mongo_thread_count(thread_id)
    record("blocking_mongo_persist", docs_final > docs_after_start or docs_final > 0, f"docs={docs_final}")
    return thread_id


def test_streaming_hitl() -> str | None:
    code, created = http_json(
        "POST",
        "/graph/stream/create",
        {"human_request": "What is short-term memory in agents? One sentence."},
    )
    thread_id = created.get("thread_id") if isinstance(created, dict) else None
    record(
        "streaming_create",
        code == 200 and isinstance(created, dict) and created.get("run_status") == "pending" and bool(thread_id),
        f"status={code} body={created}",
    )
    if not thread_id:
        return None

    try:
        events1 = read_sse(f"/graph/stream/{thread_id}")
        kinds1 = [e for e, _ in events1]
        has_tokens = any(k == "token" for k in kinds1)
        has_feedback = any(k == "status" and '"user_feedback"' in d for k, d in events1)
        record(
            "streaming_start_sse",
            "start" in kinds1 and has_tokens and has_feedback,
            f"events={kinds1.count('token')} tokens; kinds={sorted(set(kinds1))}",
        )
    except Exception as e:
        record("streaming_start_sse", False, f"{type(e).__name__}: {e}")
        return thread_id

    docs1 = mongo_thread_count(thread_id)
    record("streaming_mongo_after_start", docs1 > 0, f"docs={docs1}")

    code, resumed = http_json(
        "POST",
        "/graph/stream/resume",
        {
            "thread_id": thread_id,
            "review_action": "feedback",
            "human_comment": "Keep under 15 words.",
        },
    )
    record(
        "streaming_resume_feedback",
        code == 200 and isinstance(resumed, dict) and resumed.get("run_status") == "pending",
        f"status={code} body={resumed}",
    )

    try:
        events2 = read_sse(f"/graph/stream/{thread_id}")
        kinds2 = [e for e, _ in events2]
        has_feedback2 = any(k == "status" and '"user_feedback"' in d for k, d in events2)
        record(
            "streaming_feedback_sse",
            "resume" in kinds2 and any(k == "token" for k in kinds2) and has_feedback2,
            f"kinds={sorted(set(kinds2))}",
        )
    except Exception as e:
        record("streaming_feedback_sse", False, f"{type(e).__name__}: {e}")
        return thread_id

    code, approved = http_json(
        "POST",
        "/graph/stream/resume",
        {"thread_id": thread_id, "review_action": "approved"},
    )
    record(
        "streaming_resume_approve",
        code == 200 and isinstance(approved, dict) and approved.get("run_status") == "pending",
        f"status={code} body={approved}",
    )

    try:
        events3 = read_sse(f"/graph/stream/{thread_id}")
        kinds3 = [e for e, _ in events3]
        finished = any(k == "status" and '"finished"' in d for k, d in events3)
        record(
            "streaming_approve_sse",
            "resume" in kinds3 and any(k == "token" for k in kinds3) and finished,
            f"kinds={sorted(set(kinds3))}",
        )
    except Exception as e:
        record("streaming_approve_sse", False, f"{type(e).__name__}: {e}")

    docs2 = mongo_thread_count(thread_id)
    record("streaming_mongo_persist", docs2 > 0, f"docs={docs2}")
    return thread_id


def test_mcp() -> None:
    token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN")
    if not token or token.startswith("${"):
        record("mcp_start", False, "skipped: GITHUB_PERSONAL_ACCESS_TOKEN not set in environment")
        record("mcp_approve", False, "skipped")
        return

    code, start = http_json(
        "POST",
        "/mcp/start",
        {"human_request": "Provide info about my account on github"},
        timeout=180.0,
    )
    ok = code == 200 and isinstance(start, dict) and start.get("thread_id")
    record(
        "mcp_start",
        bool(ok),
        f"status={code} run_status={(start or {}).get('run_status') if isinstance(start, dict) else start}",
    )
    if not ok or not isinstance(start, dict):
        record("mcp_approve", False, "skipped")
        return

    thread_id = start["thread_id"]
    docs = mongo_thread_count(thread_id)
    record("mcp_mongo_persist", docs > 0, f"docs={docs}")

    if start.get("run_status") != "user_feedback":
        record("mcp_approve", True, f"no interrupt needed; run_status={start.get('run_status')}")
        return

    code, approved = http_json(
        "POST",
        "/mcp/approve",
        {"thread_id": thread_id, "approve_action": "approved"},
        timeout=180.0,
    )
    record(
        "mcp_approve",
        code == 200 and isinstance(approved, dict),
        f"status={code} run_status={(approved or {}).get('run_status') if isinstance(approved, dict) else approved}",
    )


def test_import_graph() -> None:
    try:
        from langgraph.checkpoint.mongodb import MongoDBSaver

        from app.graph import graph
        from app.mongo import get_short_term_memory_checkpointer

        cp = get_short_term_memory_checkpointer()
        same = graph.checkpointer is cp
        name = type(graph.checkpointer).__name__
        # ChineseIOMongoDBSaver subclasses MongoDBSaver
        ok = same and isinstance(graph.checkpointer, MongoDBSaver)
        record(
            "graph_uses_mongodb_checkpointer",
            ok,
            f"type={name} shared={same}",
        )
    except Exception as e:
        record("graph_uses_mongodb_checkpointer", False, f"{type(e).__name__}: {e}")


def main() -> int:
    print(f"BASE={BASE}")
    print(f"OPENAI_API_KEY set={bool(os.getenv('OPENAI_API_KEY'))}")
    print("=" * 60)

    # Ensure API is reachable
    try:
        code, _ = http_json("GET", "/openapi.json")
        if code != 200:
            print(f"API not healthy at {BASE} (status={code})")
            return 2
    except URLError as e:
        print(f"API unreachable at {BASE}: {e}")
        return 2

    test_openapi()
    test_mongo_ping()
    test_checkpointer_unit()
    test_import_graph()
    test_blocking_hitl()
    test_streaming_hitl()
    test_mcp()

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
