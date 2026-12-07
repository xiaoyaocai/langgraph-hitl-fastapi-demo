# -*- coding: utf-8 -*-
"""EC 选品智能体功能回归：直连模块 + HTTP API。"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app.domain.profit_engine import calculate_scenarios
from app.domain.ranker import rank_candidates
from app.models.schemas import (
    CandidateProduct,
    CompetitionReport,
    HumanFeedback,
    ObjectiveWeights,
    RiskProfile,
    SelectionStartRequest,
    SupplyQuote,
    UserProfile,
)
from app.orchestration.pipeline import resume_after_hitl, run_until_hitl
from app.tools.facade import GermanyProductResearchFacade
from app.tools.mock_data import MOCK_CANDIDATES, amazon_de_fee_table


API = "http://127.0.0.1:8001"
PASS = 0
FAIL = 0


def check(name: str, cond: bool, detail: str = "") -> None:
    global PASS, FAIL
    if cond:
        PASS += 1
        print(f"[PASS] {name}")
    else:
        FAIL += 1
        print(f"[FAIL] {name} {detail}")


def http_json(method: str, path: str, payload: dict | None = None) -> tuple[int, dict]:
    data = None if payload is None else json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = urllib.request.Request(
        f"{API}{path}",
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if payload is not None else {},
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as res:
            return res.status, json.loads(res.read().decode("utf-8"))
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")
        try:
            parsed = json.loads(body)
        except json.JSONDecodeError:
            parsed = {"raw": body}
        return exc.code, parsed


def test_profit_engine() -> None:
    cand = CandidateProduct(
        candidate_id="c_spatula",
        title_proto="硅胶铲",
        category="Kitchen",
        price_band_eur=(11.0, 18.0),
        approx_weight_g=280,
    )
    supply = SupplyQuote(candidate_id="c_spatula", unit_cost_cny=12.5, packaging_cost_cny=1.2, weight_g=280, moq=50)
    sheets = calculate_scenarios(cand, supply, amazon_de_fee_table())
    check("profit scenarios count=3", len(sheets) == 3)
    base = next(s for s in sheets if s.scenario == "base")
    opt = next(s for s in sheets if s.scenario == "optimistic")
    pes = next(s for s in sheets if s.scenario == "pessimistic")
    check("optimistic margin >= base", opt.net_margin >= base.net_margin)
    check("pessimistic margin <= base", pes.net_margin <= base.net_margin)
    check("base net reconstructed", abs((base.asp_eur - base.cogs_eur - base.inbound_eur - base.referral_fee_eur - base.fba_fee_eur - base.ads_eur - base.return_reserve_eur - base.other_eur) - base.net_profit_eur) < 0.05)


def test_ranker_veto() -> None:
    cand = CandidateProduct(candidate_id="x", title_proto="测试", category="Kitchen", price_band_eur=(10, 20))
    risks = {"x": RiskProfile(candidate_id="x", level="high", blockers=["专利高风险"])}
    ranking = rank_candidates(
        [cand],
        {"x": CompetitionReport(candidate_id="x", cr3=0.9, opportunity_score=0.1)},
        {"x": SupplyQuote(candidate_id="x", unit_cost_cny=10)},
        {},
        risks,
        UserProfile(),
        ObjectiveWeights(),
    )
    check("blocker becomes veto", ranking[0].veto_reason is not None and ranking[0].total_score == -1.0)


def test_facade_mock() -> None:
    facade = GermanyProductResearchFacade(use_live=False)
    out = facade.run(phase="all", marketplace="DE", candidate_id="c_spatula", keyword="silicone")
    check("facade mock mode", out["data_mode"] == "mock")
    check("facade has keyword+fees", "keyword" in out["bundled_dataset"] and "fees" in out["bundled_dataset"])


def test_pipeline_module() -> None:
    state = run_until_hitl(SelectionStartRequest(query="德国新手选品测试", use_live_data=False))
    check("pipeline awaiting_human", state.status == "awaiting_human")
    check("pipeline has ranking", len(state.ranking) >= 1)
    check("pipeline steps include S7", "S7_rank" in state.steps_done)
    check("pipeline events non-empty", len(state.events) >= 5)
    viable = [r.candidate_id for r in state.ranking if not r.veto_reason][:2]
    final = resume_after_hitl(state.task_id, HumanFeedback(approved_ids=viable, comments="review-test"))
    check("pipeline completed", final.status == "completed")
    check("action plan exists", final.action_plan is not None and len(final.action_plan.day7) == 7)
    check("report contains 人工备注", "人工备注" in final.report_markdown)
    check("report contains 结论", "结论摘要" in final.report_markdown)


def test_http_api() -> None:
    code, health = http_json("GET", "/selection/health")
    check("http health", code == 200 and health.get("ok") is True, str(health))

    code, started = http_json(
        "POST",
        "/selection/start",
        {
            "query": "我是新手卖家，请分析现在哪个品在德国好卖？低成本高利润低风险",
            "use_live_data": False,
            "profile": {"marketplace": "DE", "budget_eur": 1500, "max_unit_cost_cny": 40},
            "objectives": {"low_cost": 0.3, "high_margin": 0.4, "low_risk": 0.3},
        },
    )
    check("http start 200", code == 200, str(started)[:200])
    if code != 200:
        return
    check("http start status", started.get("status") == "awaiting_human")
    check("http start ranking", isinstance(started.get("ranking"), list) and len(started["ranking"]) > 0)
    task_id = started["task_id"]

    code, state = http_json("GET", f"/selection/{task_id}/state")
    check("http state", code == 200 and state.get("task_id") == task_id)

    approved = [r["candidate_id"] for r in started["ranking"] if not r.get("veto_reason")][:2]
    code, done = http_json(
        "POST",
        f"/selection/{task_id}/resume",
        {"action": "approve", "approved_ids": approved, "comments": "http-test"},
    )
    check("http resume", code == 200 and done.get("status") == "completed", str(done)[:200])
    check("http report field", bool(done.get("report_markdown")))

    code, report = http_json("GET", f"/selection/{task_id}/report")
    check("http report endpoint", code == 200 and "http-test" in (report.get("report_markdown") or ""))

    code, missing = http_json("GET", "/selection/not-exist/state")
    check("http 404 state", code == 404)

    # weight tilt should still complete
    code, started2 = http_json(
        "POST",
        "/selection/start",
        {
            "query": "偏避险选品",
            "use_live_data": False,
            "objectives": {"low_cost": 0.2, "high_margin": 0.2, "low_risk": 0.6},
        },
    )
    check("http weight variant start", code == 200 and started2.get("status") == "awaiting_human")


def test_mock_candidates_integrity() -> None:
    ids = [c["candidate_id"] for c in MOCK_CANDIDATES]
    check("mock candidates unique", len(ids) == len(set(ids)))
    check("mock candidates >= 3", len(MOCK_CANDIDATES) >= 3)


def main() -> int:
    print("=== EC Selection Review Tests ===")
    test_mock_candidates_integrity()
    test_profit_engine()
    test_ranker_veto()
    test_facade_mock()
    test_pipeline_module()
    test_http_api()
    print(f"\nResult: {PASS} passed, {FAIL} failed")
    return 1 if FAIL else 0


if __name__ == "__main__":
    raise SystemExit(main())
