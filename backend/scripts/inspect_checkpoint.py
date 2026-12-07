"""Inspect one short_term_memory checkpoint document structure."""

from __future__ import annotations

import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))

from dotenv import load_dotenv

load_dotenv(BACKEND / ".env")

from app.mongo import (
    get_mongo_client,
    get_mongo_db,
    get_short_term_memory_checkpointer,
    get_short_term_memory_collection,
)


def main() -> None:
    cp = get_short_term_memory_checkpointer()
    col = get_short_term_memory_collection()
    doc = col.find_one({}, sort=[("checkpoint_id", -1)])
    if not doc:
        print("NO_DOCS")
        return

    tid = doc["thread_id"]
    print("thread_id", tid)
    print("mongo_doc_fields", {k: type(doc[k]).__name__ for k in doc})
    print("serde_type", doc.get("type"), "parent", doc.get("parent_checkpoint_id"))

    tup = cp.get_tuple({"configurable": {"thread_id": tid}})
    assert tup is not None
    print("\n=== CheckpointTuple ===")
    print("config", tup.config)
    print("parent_config", tup.parent_config)
    print("metadata", tup.metadata)
    print("pending_writes", len(tup.pending_writes or []))

    ckpt = tup.checkpoint
    print("\n=== Checkpoint ===")
    print("keys", list(ckpt.keys()))
    print("v", ckpt.get("v"))
    print("id", ckpt.get("id"))
    print("ts", ckpt.get("ts"))
    print("updated_channels", ckpt.get("updated_channels"))
    print("channel_versions", ckpt.get("channel_versions"))
    print("versions_seen:")
    for node, seen in (ckpt.get("versions_seen") or {}).items():
        print(f"  [{node}] {seen}")

    print("\nchannel_values:")
    for ch, val in (ckpt.get("channel_values") or {}).items():
        if isinstance(val, list):
            print(f"  {ch}: list[{len(val)}]")
            for i, m in enumerate(val[:4]):
                if hasattr(m, "content"):
                    content = m.content
                    if isinstance(content, str) and len(content) > 100:
                        content = content[:100] + "..."
                    print(
                        f"    [{i}] {type(m).__name__} "
                        f"type={getattr(m, 'type', None)} content={content!r}"
                    )
                else:
                    print(f"    [{i}] {type(m).__name__}={str(m)[:120]}")
        else:
            s = repr(val)
            if len(s) > 220:
                s = s[:220] + "..."
            print(f"  {ch}: {type(val).__name__} = {s}")

    wcol = get_mongo_client()[get_mongo_db()]["short_term_memory_writes"]
    w = wcol.find_one({"thread_id": tid})
    print("\n=== writes sample ===")
    if w:
        print({k: type(v).__name__ for k, v in w.items()})
        print(
            "channel=",
            w.get("channel"),
            "task_id=",
            w.get("task_id"),
            "idx=",
            w.get("idx"),
            "type=",
            w.get("type"),
        )


if __name__ == "__main__":
    main()
