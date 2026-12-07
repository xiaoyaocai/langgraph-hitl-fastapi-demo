"""选品流水线共享数据结构：请求、中间产物、评分结果与 HITL 反馈。"""

from __future__ import annotations

from typing import Any, Literal, Optional

from pydantic import BaseModel, Field


class ObjectiveWeights(BaseModel):
    """低成本 / 高利润 / 低风险三目标权重，默认和为 1。"""

    low_cost: float = 0.30
    high_margin: float = 0.40
    low_risk: float = 0.30


class UserProfile(BaseModel):
    """卖家画像与硬约束，驱动过滤与执行计划预算。"""

    experience: Literal["newbie", "intermediate", "pro"] = "newbie"
    budget_eur: float = 1500.0
    max_unit_cost_cny: float = 40.0
    prefer_lightweight: bool = True
    avoid_electronics: bool = True
    marketplace: str = "DE"
    locale: str = "de-DE"


class SelectionStartRequest(BaseModel):
    """创建选品任务的入口请求。"""

    query: str = Field(default="我是新手卖家，请分析现在哪个品在德国好卖？需要低成本、高利润、风险低")
    profile: UserProfile = Field(default_factory=UserProfile)
    objectives: ObjectiveWeights = Field(default_factory=ObjectiveWeights)
    seed_keywords: list[str] = Field(default_factory=list)
    use_live_data: bool = False


class Evidence(BaseModel):
    """单条证据引用，保证结论可追溯到工具返回。"""

    source: str
    metric: str
    value: Any = None
    fetched_at: Optional[str] = None
    raw_ref: Optional[str] = None


class DataGap(BaseModel):
    """数据缺口标记：缺失指标、影响与建议补采动作。"""

    field: str
    impact: str
    severity: Literal["low", "medium", "high"] = "medium"
    suggested_action: str = ""


class MarketSnapshot(BaseModel):
    """市场需求快照：搜索量、趋势与季节性。"""

    keyword: str
    search_volume: Optional[int] = None
    trend_score: Optional[float] = None
    yoy_growth: Optional[float] = None
    seasonality_index: Optional[float] = None
    peak_months: list[str] = Field(default_factory=list)
    confidence: float = 0.5
    evidence: list[Evidence] = Field(default_factory=list)
    gaps: list[DataGap] = Field(default_factory=list)


class CandidateProduct(BaseModel):
    """候选商品簇，供后续竞争/供应链/利润分析。"""

    candidate_id: str
    title_proto: str
    category: str = ""
    seed_keywords: list[str] = Field(default_factory=list)
    price_band_eur: tuple[float, float] = (10.0, 30.0)
    sample_asins: list[str] = Field(default_factory=list)
    why_candidate: list[str] = Field(default_factory=list)
    approx_weight_g: Optional[float] = None


class CompetitionReport(BaseModel):
    """竞争结构报告：集中度、评论门槛与流量结构。"""

    candidate_id: str
    cr3: Optional[float] = None
    median_reviews: Optional[float] = None
    new_entrants_90d: Optional[int] = None
    ad_intensity: Optional[float] = None
    opportunity_score: float = 0.0
    notes: list[str] = Field(default_factory=list)
    evidence: list[Evidence] = Field(default_factory=list)
    gaps: list[DataGap] = Field(default_factory=list)


class SupplyQuote(BaseModel):
    """1688 供应链报价摘要。"""

    candidate_id: str
    unit_cost_cny: Optional[float] = None
    unit_cost_eur: Optional[float] = None
    moq: Optional[int] = None
    weight_g: Optional[float] = None
    packaging_cost_cny: Optional[float] = None
    lead_days: Optional[int] = None
    supplier_name: Optional[str] = None
    product_url: Optional[str] = None
    evidence: list[Evidence] = Field(default_factory=list)
    gaps: list[DataGap] = Field(default_factory=list)


class ProfitSheet(BaseModel):
    """德国站利润测算表（代码引擎产出，非模型口算）。"""

    candidate_id: str
    asp_eur: float
    cogs_eur: float
    inbound_eur: float
    referral_fee_eur: float
    fba_fee_eur: float
    ads_eur: float
    return_reserve_eur: float
    other_eur: float = 0.0
    net_profit_eur: float
    net_margin: float
    breakeven_acos: Optional[float] = None
    scenario: Literal["optimistic", "base", "pessimistic"] = "base"
    assumptions: dict[str, Any] = Field(default_factory=dict)


class RiskProfile(BaseModel):
    """风险画像：阻断项、警告与缓解建议。"""

    candidate_id: str
    level: Literal["low", "mid", "high"] = "mid"
    blockers: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    cert_needed: list[str] = Field(default_factory=list)
    mitigations: list[str] = Field(default_factory=list)


class RankedItem(BaseModel):
    """综合排序结果项，含得分拆解与否决原因。"""

    candidate_id: str
    title_proto: str
    total_score: float
    score_breakdown: dict[str, float] = Field(default_factory=dict)
    veto_reason: Optional[str] = None
    summary: str = ""


class ActionTask(BaseModel):
    """执行计划中的单条任务。"""

    day_or_week: str
    title: str
    detail: str
    estimated_cost_eur: float = 0.0
    kpi: str = ""
    exit_condition: str = ""


class ActionPlan(BaseModel):
    """7 天验证期 + 30 天测款期行动建议。"""

    candidate_ids: list[str] = Field(default_factory=list)
    day7: list[ActionTask] = Field(default_factory=list)
    day30: list[ActionTask] = Field(default_factory=list)
    budget_estimate_eur: float = 0.0
    kpis: list[str] = Field(default_factory=list)


class SkillResponse(BaseModel):
    """Skill 统一响应信封。"""

    ok: bool = True
    data: Any = None
    evidence: list[Evidence] = Field(default_factory=list)
    gaps: list[DataGap] = Field(default_factory=list)
    confidence: float = 0.5
    next_actions: list[str] = Field(default_factory=list)


class HumanFeedback(BaseModel):
    """HITL 人工反馈：勾选候选、覆盖权重、评语。"""

    approved_ids: list[str] = Field(default_factory=list)
    weight_overrides: Optional[ObjectiveWeights] = None
    comments: str = ""
    action: Literal["approve", "adjust", "reject"] = "approve"


class SelectionStateView(BaseModel):
    """对外暴露的任务状态视图。"""

    task_id: str
    status: Literal["running", "awaiting_human", "completed", "failed"] = "running"
    current_step: str = ""
    steps_done: list[str] = Field(default_factory=list)
    query: str = ""
    profile: UserProfile = Field(default_factory=UserProfile)
    objectives: ObjectiveWeights = Field(default_factory=ObjectiveWeights)
    market_snapshots: list[MarketSnapshot] = Field(default_factory=list)
    candidates: list[CandidateProduct] = Field(default_factory=list)
    competition: dict[str, CompetitionReport] = Field(default_factory=dict)
    supply: dict[str, SupplyQuote] = Field(default_factory=dict)
    profits: dict[str, list[ProfitSheet]] = Field(default_factory=dict)
    risks: dict[str, RiskProfile] = Field(default_factory=dict)
    ranking: list[RankedItem] = Field(default_factory=list)
    action_plan: Optional[ActionPlan] = None
    gaps: list[DataGap] = Field(default_factory=list)
    events: list[dict[str, Any]] = Field(default_factory=list)
    report_markdown: str = ""
    data_mode: Literal["mock", "live", "hybrid"] = "mock"
    error: Optional[str] = None
    agent_mode: Literal["llm", "rules"] = "rules"
    agent_notes: str = ""
    llm_model: str = ""
