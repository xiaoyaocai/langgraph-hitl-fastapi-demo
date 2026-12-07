"""选品报告渲染：Markdown 结论，供前端展示与导出。"""

from __future__ import annotations

from typing import Any

from app.models.schemas import ActionPlan, RankedItem


def render_report(query: str, ranking: list[RankedItem], action_plan: ActionPlan | None, gaps: list[Any], data_mode: str) -> str:
    """生成面向新手卖家的中文选品报告。"""
    lines: list[str] = []
    lines.append("# 德国站新手选品报告")
    lines.append("")
    lines.append(f"**用户问题**：{query}")
    lines.append(f"**数据模式**：`{data_mode}`")
    lines.append("")
    lines.append("## 一、结论摘要")
    viable = [r for r in ranking if not r.veto_reason]
    if not viable:
        lines.append("暂无通过硬约束的候选，请放宽预算/风险偏好或更换种子词后重跑。")
    else:
        top = viable[0]
        lines.append(f"**优先推荐**：{top.title_proto}（`{top.candidate_id}`）")
        lines.append(f"- 综合分：{top.total_score}")
        lines.append(f"- 得分拆解：{top.score_breakdown}")
        lines.append(f"- 摘要：{top.summary}")
        if len(viable) > 1:
            lines.append("")
            lines.append("**备选**：")
            for r in viable[1:3]:
                lines.append(f"- {r.title_proto}（分 {r.total_score}）— {r.summary}")

    lines.append("")
    lines.append("## 二、完整排序")
    lines.append("| 排名 | 商品 | 总分 | 否决 | 说明 |")
    lines.append("| --- | --- | --- | --- | --- |")
    for idx, r in enumerate(ranking, start=1):
        lines.append(f"| {idx} | {r.title_proto} | {r.total_score} | {r.veto_reason or '-'} | {r.summary} |")

    lines.append("")
    lines.append("## 三、7 天 / 30 天执行计划")
    if action_plan:
        lines.append(f"预算估计：€{action_plan.budget_estimate_eur}")
        lines.append("")
        lines.append("### 7 天验证期")
        for t in action_plan.day7:
            lines.append(f"- **{t.day_or_week} {t.title}**：{t.detail}（KPI：{t.kpi}）")
        lines.append("")
        lines.append("### 30 天测款期")
        for t in action_plan.day30:
            lines.append(f"- **{t.day_or_week} {t.title}**：{t.detail}（KPI：{t.kpi}）")
    else:
        lines.append("待 HITL 确认后生成。")

    lines.append("")
    lines.append("## 四、数据缺口声明")
    if not gaps:
        lines.append("本轮未标记高优先级缺口。")
    else:
        for g in gaps:
            if hasattr(g, "model_dump"):
                g = g.model_dump()
            lines.append(f"- `{g.get('field')}`｜{g.get('impact')}｜建议：{g.get('suggested_action')}")

    lines.append("")
    lines.append("---")
    lines.append("数值结论均来自 Tool evidence + 利润引擎；缺口已显式标记，避免幻觉决策。")
    return "\n".join(lines)
