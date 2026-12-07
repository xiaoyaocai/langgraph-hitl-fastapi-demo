"""将 Skill/Tool 门面封装为 LangChain Tools，供 Agent Tool Calling。"""

from __future__ import annotations

import json
from typing import Any, Literal

from langchain_core.tools import StructuredTool
from pydantic import BaseModel, Field

from app.agent.runtime_context import get_profile, get_use_live
from app.models.schemas import CandidateProduct, MarketSnapshot, UserProfile
from app.skills.competitor import CompetitorSkill
from app.skills.keyword import KeywordSkill
from app.skills.market_research import MarketResearchSkill
from app.skills.profit import ProfitSkill
from app.tools.facade import GermanyProductResearchFacade
from app.tools.mock_data import MOCK_CANDIDATES


class ResearchArgs(BaseModel):
    """德国市场/关键词调研参数。"""

    marketplace: str = Field(default="DE", description="Amazon 站点，德国站用 DE")
    keywords: str = Field(default="", description="可选种子关键词，逗号分隔")


class CompetitionArgs(BaseModel):
    """竞争分析参数。"""

    candidate_id: str = Field(description="内部候选 ID，如 c_spatula")
    keyword: str = Field(default="", description="关联关键词")
    marketplace: str = Field(default="DE")


class SupplyProfitArgs(BaseModel):
    """供应链与利润测算参数。"""

    candidate_ids: str = Field(description="逗号分隔的候选 ID 列表")
    marketplace: str = Field(default="DE")


class FacadeArgs(BaseModel):
    """底层数据门面调用参数。"""

    phase: Literal["market", "keyword", "competition", "supply", "fees", "all"] = Field(
        description="数据阶段：market/keyword/competition/supply/fees/all"
    )
    marketplace: str = Field(default="DE")
    keyword: str = Field(default="")
    candidate_id: str = Field(default="")


def _dumps(payload: Any) -> str:
    """将工具返回对象序列化为 JSON 字符串，供 LLM 阅读工具结果。"""
    return json.dumps(payload, ensure_ascii=False, default=str)


def _profile(marketplace: str | None = None) -> UserProfile:
    """读取请求级卖家画像，并可覆盖 marketplace 站点编码。"""
    profile = get_profile()
    if marketplace:
        return profile.model_copy(update={"marketplace": marketplace})
    return profile


def research_german_market(marketplace: str = "DE", keywords: str = "") -> str:
    """调研德国站市场需求：搜索量、趋势、季节性；返回结构化快照。"""
    seeds = [k.strip() for k in keywords.split(",") if k.strip()]
    res = MarketResearchSkill(use_live=get_use_live()).run(_profile(marketplace), seeds or None)
    return _dumps(res.model_dump())


def discover_candidates(marketplace: str = "DE", keywords: str = "") -> str:
    """基于市场快照发现德国站潜在候选商品与关键词簇。"""
    seeds = [k.strip() for k in keywords.split(",") if k.strip()]
    use_live = get_use_live()
    p = _profile(marketplace)
    market = MarketResearchSkill(use_live=use_live).run(p, seeds or None)
    snapshots = [MarketSnapshot(**s) for s in (market.data or {}).get("snapshots", [])]
    disc = KeywordSkill(use_live=use_live).discover_candidates(snapshots, p)
    return _dumps({"market": market.model_dump(), "discovery": disc.model_dump()})


def analyze_competition(candidate_id: str, keyword: str = "", marketplace: str = "DE") -> str:
    """分析单个候选的头部集中度、评论门槛、广告强度与机会分。"""
    cand = CandidateProduct(candidate_id=candidate_id, title_proto=candidate_id, seed_keywords=[keyword] if keyword else [])
    res = CompetitorSkill(use_live=get_use_live()).run([cand], _profile(marketplace))
    return _dumps(res.model_dump())


def estimate_supply_and_profit(candidate_ids: str, marketplace: str = "DE") -> str:
    """查询 1688 供应链成本并计算 Amazon.de 三情景净利润（代码引擎）。"""
    ids = [x.strip() for x in candidate_ids.split(",") if x.strip()]
    candidates: list[CandidateProduct] = []
    for cid in ids:
        raw = next((c for c in MOCK_CANDIDATES if c["candidate_id"] == cid), None)
        if raw:
            candidates.append(
                CandidateProduct(
                    candidate_id=raw["candidate_id"],
                    title_proto=raw["title_proto"],
                    category=raw["category"],
                    seed_keywords=list(raw["seed_keywords"]),
                    price_band_eur=tuple(raw["price_band_eur"]),
                    sample_asins=list(raw["sample_asins"]),
                    why_candidate=list(raw["why_candidate"]),
                    approx_weight_g=raw.get("approx_weight_g"),
                )
            )
        else:
            candidates.append(CandidateProduct(candidate_id=cid, title_proto=cid))
    res = ProfitSkill(use_live=get_use_live()).run(candidates, _profile(marketplace))
    return _dumps(res.model_dump())


def germany_product_research(phase: str, marketplace: str = "DE", keyword: str = "", candidate_id: str = "") -> str:
    """底层数据门面：一次调用跨境市场/关键词/竞争/供应链/Amazon 费用数据。"""
    facade = GermanyProductResearchFacade(use_live=get_use_live())
    out = facade.run(
        phase=phase,  # type: ignore[arg-type]
        marketplace=marketplace or "DE",
        query="germany product research",
        candidate_id=candidate_id or None,
        keyword=keyword or None,
    )
    return _dumps(out)


def build_selection_tools() -> list[StructuredTool]:
    """构建选品 Agent 可调用工具列表。"""
    return [
        StructuredTool.from_function(
            func=research_german_market,
            name="research_german_market",
            description="调研 Amazon.de 市场需求：搜索量、趋势、季节性。新手德国选品必用。",
            args_schema=ResearchArgs,
        ),
        StructuredTool.from_function(
            func=discover_candidates,
            name="discover_candidates",
            description="发现德国站潜在好卖候选品与关键词簇，输出 candidate_id 列表。",
            args_schema=ResearchArgs,
        ),
        StructuredTool.from_function(
            func=analyze_competition,
            name="analyze_competition",
            description="分析候选商品竞争结构：CR3、评论门槛、广告强度、机会分。",
            args_schema=CompetitionArgs,
        ),
        StructuredTool.from_function(
            func=estimate_supply_and_profit,
            name="estimate_supply_and_profit",
            description="拉取 1688 成本并计算德国站佣金/FBA/广告后的净利润三情景。",
            args_schema=SupplyProfitArgs,
        ),
        StructuredTool.from_function(
            func=germany_product_research,
            name="germany_product_research",
            description="底层聚合工具：按 phase 拉取 market/keyword/competition/supply/fees 原始数据。",
            args_schema=FacadeArgs,
        ),
    ]
