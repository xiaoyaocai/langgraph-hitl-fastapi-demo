"""执行计划生成：7 天验证期与 30 天测款期。"""

from __future__ import annotations

from app.models.schemas import ActionPlan, ActionTask, CandidateProduct, ProfitSheet, RankedItem, UserProfile
from app.skills.creative import CreativeSkill
from app.skills.listing import ListingSkill


def build_action_plan(ranking: list[RankedItem], candidates: list[CandidateProduct], profits: dict[str, list[ProfitSheet]], profile: UserProfile) -> ActionPlan:
    """基于 Top 可推品生成可执行 7/30 天清单。"""
    viable = [r for r in ranking if not r.veto_reason][:3]
    cand_map = {c.candidate_id: c for c in candidates}
    top = [cand_map[r.candidate_id] for r in viable if r.candidate_id in cand_map]
    if not top and candidates:
        top = candidates[:1]

    listing = ListingSkill()
    creative = CreativeSkill()
    listing_notes = []
    for c in top[:1]:
        listing_notes.append(listing.draft(c).data)
        listing_notes.append(creative.brief(c).data)

    day7 = [
        ActionTask(day_or_week="Day1", title="锁定 Top 品与关键词", detail=f"确认：{', '.join(c.title_proto for c in top)}", estimated_cost_eur=0, kpi="关键词清单完成", exit_condition="存在 blocker 则换品"),
        ActionTask(day_or_week="Day2", title="1688 询价小样", detail="找 3 家货源比价，核对重量包装", estimated_cost_eur=80, kpi="拿到报价与样品单号", exit_condition="成本超预算 20% 则换货源"),
        ActionTask(day_or_week="Day3", title="利润表复核", detail="按实测重量重跑 FBA/头程三情景", estimated_cost_eur=0, kpi="基准净利率>8%", exit_condition="基准净利为负则 No-Go"),
        ActionTask(day_or_week="Day4", title="竞品痛点拆解", detail="差评主题 + Listing 差异点", estimated_cost_eur=0, kpi="卖点卡 5 条", exit_condition="无法差异化则降级候选"),
        ActionTask(day_or_week="Day5", title="视觉拍摄清单", detail=str((listing_notes[1] if len(listing_notes) > 1 else {}).get("shooting_checklist", [])), estimated_cost_eur=100, kpi="主图草图完成", exit_condition="侵权风险则停"),
        ActionTask(day_or_week="Day6", title="合规路径确认", detail="GPSR 责任人 / 包装法 / 食品接触材料", estimated_cost_eur=50, kpi="合规清单勾选", exit_condition="无法完成强制认证则淘汰"),
        ActionTask(day_or_week="Day7", title="Go / No-Go", detail="决定试销采购量", estimated_cost_eur=profile.budget_eur * 0.25, kpi="下单或止损", exit_condition="No-Go 归档复盘"),
    ]

    day30 = [
        ActionTask(day_or_week="Week1", title="到货质检与包装优化", detail="测重测体积、标签合规", estimated_cost_eur=30, kpi="可发 FBA", exit_condition="品质不合格退货"),
        ActionTask(day_or_week="Week2", title="上架 + 自动广告", detail="Listing/A+ 基础上线，小预算测试", estimated_cost_eur=150, kpi="有曝光与点击", exit_condition="CTR 极低则改主图"),
        ActionTask(day_or_week="Week3", title="搜索词优化", detail="淘汰低效词，加投转化词", estimated_cost_eur=120, kpi="ACOS 可控", exit_condition="ACOS 持续高于盈亏平衡"),
        ActionTask(day_or_week="Week4", title="TOC 决策", detail="出单/退货/评论综合评估", estimated_cost_eur=0, kpi="决定补货或换品", exit_condition="未达标则止损"),
    ]

    budget = sum(t.estimated_cost_eur for t in day7 + day30)
    return ActionPlan(
        candidate_ids=[c.candidate_id for c in top],
        day7=day7,
        day30=day30,
        budget_estimate_eur=round(min(budget, profile.budget_eur), 2),
        kpis=["基准净利率", "ACOS vs 盈亏平衡", "退货率", "主图 CTR"],
    )
