"""德国站选品 Mock 数据：无 API Key 或 live 失败时保证流水线可演示跑通。"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any


def _now() -> str:
    """生成 Mock 数据的采集时间戳，便于前端展示数据新鲜度。"""
    return datetime.now(timezone.utc).isoformat()


MOCK_KEYWORDS: list[dict[str, Any]] = [
    {
        "keywords": "silicone spatula set",
        "searches": 18500,
        "purchases": 920,
        "purchaseRate": 0.05,
        "growth": 18.4,
        "products": 420,
        "avgPrice": 14.9,
        "avgRatings": 860,
        "avgRating": 4.4,
        "department": "Kitchen",
    },
    {
        "keywords": "cable organizer box",
        "searches": 22100,
        "purchases": 1100,
        "purchaseRate": 0.05,
        "growth": 27.1,
        "products": 510,
        "avgPrice": 12.5,
        "avgRatings": 640,
        "avgRating": 4.3,
        "department": "Office Products",
    },
    {
        "keywords": "shower squeegee",
        "searches": 16200,
        "purchases": 780,
        "purchaseRate": 0.048,
        "growth": 12.0,
        "products": 380,
        "avgPrice": 11.8,
        "avgRatings": 720,
        "avgRating": 4.5,
        "department": "Home & Kitchen",
    },
    {
        "keywords": "pet hair remover roller",
        "searches": 19800,
        "purchases": 1050,
        "purchaseRate": 0.053,
        "growth": 21.6,
        "products": 450,
        "avgPrice": 13.2,
        "avgRatings": 980,
        "avgRating": 4.2,
        "department": "Pet Supplies",
    },
    {
        "keywords": "magnetic spice jars",
        "searches": 9800,
        "purchases": 410,
        "purchaseRate": 0.042,
        "growth": 8.5,
        "products": 290,
        "avgPrice": 19.9,
        "avgRatings": 540,
        "avgRating": 4.3,
        "department": "Kitchen",
    },
]

MOCK_CANDIDATES: list[dict[str, Any]] = [
    {
        "candidate_id": "c_spatula",
        "title_proto": "食品级硅胶锅铲套装（耐高温）",
        "category": "Kitchen",
        "seed_keywords": ["silicone spatula set", "küchenhelfer silikon"],
        "price_band_eur": (11.0, 18.0),
        "sample_asins": ["B0MOCKSP01", "B0MOCKSP02"],
        "why_candidate": ["搜索增长稳定", "轻小件", "认证门槛相对可控"],
        "approx_weight_g": 280,
        "unit_cost_cny": 12.5,
        "moq": 50,
        "packaging_cost_cny": 1.2,
        "lead_days": 7,
        "cr3": 0.38,
        "median_reviews": 420,
        "ad_intensity": 0.42,
        "new_entrants_90d": 26,
        "risk_level": "low",
        "cert_needed": ["LFGB/接触食品材料声明"],
        "seasonality_index": 0.35,
    },
    {
        "candidate_id": "c_cable_box",
        "title_proto": "桌面电线收纳盒（阻燃材质）",
        "category": "Office Products",
        "seed_keywords": ["cable organizer box", "kabelbox"],
        "price_band_eur": (9.0, 16.0),
        "sample_asins": ["B0MOCKCB01"],
        "why_candidate": ["需求增长快", "评论门槛中等", "采购成本低"],
        "approx_weight_g": 450,
        "unit_cost_cny": 15.0,
        "moq": 100,
        "packaging_cost_cny": 1.5,
        "lead_days": 10,
        "cr3": 0.45,
        "median_reviews": 610,
        "ad_intensity": 0.55,
        "new_entrants_90d": 18,
        "risk_level": "low",
        "cert_needed": ["GPSR 责任人标签"],
        "seasonality_index": 0.25,
    },
    {
        "candidate_id": "c_squeegee",
        "title_proto": "浴室刮水器套装（壁挂）",
        "category": "Home & Kitchen",
        "seed_keywords": ["shower squeegee", "duschabzieher"],
        "price_band_eur": (8.0, 14.0),
        "sample_asins": ["B0MOCKSQ01"],
        "why_candidate": ["复购/礼品属性弱但刚需稳定", "轻小件", "退货相对可控"],
        "approx_weight_g": 220,
        "unit_cost_cny": 9.8,
        "moq": 100,
        "packaging_cost_cny": 1.0,
        "lead_days": 8,
        "cr3": 0.41,
        "median_reviews": 530,
        "ad_intensity": 0.48,
        "new_entrants_90d": 22,
        "risk_level": "low",
        "cert_needed": ["GPSR 责任人标签"],
        "seasonality_index": 0.3,
    },
    {
        "candidate_id": "c_pet_roller",
        "title_proto": "宠物去毛滚筒/粘毛器可替换装",
        "category": "Pet Supplies",
        "seed_keywords": ["pet hair remover roller", "tierhaarentferner"],
        "price_band_eur": (10.0, 17.0),
        "sample_asins": ["B0MOCKPR01"],
        "why_candidate": ["宠物类目需求旺", "耗材复购潜力", "新手可测款"],
        "approx_weight_g": 260,
        "unit_cost_cny": 11.0,
        "moq": 80,
        "packaging_cost_cny": 1.1,
        "lead_days": 9,
        "cr3": 0.52,
        "median_reviews": 890,
        "ad_intensity": 0.62,
        "new_entrants_90d": 14,
        "risk_level": "mid",
        "cert_needed": ["GPSR 责任人标签"],
        "seasonality_index": 0.4,
        "warnings": ["头部评论门槛偏高，需更强差异化"],
    },
    {
        "candidate_id": "c_spice_jars",
        "title_proto": "磁吸不锈钢调料罐套装",
        "category": "Kitchen",
        "seed_keywords": ["magnetic spice jars", "gewürzgläser magnetisch"],
        "price_band_eur": (16.0, 28.0),
        "sample_asins": ["B0MOCKSJ01"],
        "why_candidate": ["客单价更高", "搜索量中等"],
        "approx_weight_g": 780,
        "unit_cost_cny": 28.0,
        "moq": 50,
        "packaging_cost_cny": 2.5,
        "lead_days": 12,
        "cr3": 0.58,
        "median_reviews": 1100,
        "ad_intensity": 0.7,
        "new_entrants_90d": 9,
        "risk_level": "mid",
        "cert_needed": ["接触食品材料声明", "GPSR"],
        "seasonality_index": 0.55,
        "warnings": ["重量偏大拉高 FBA", "竞争集中度偏高"],
    },
]


def mock_keyword_research(marketplace: str = "DE") -> dict[str, Any]:
    """模拟卖家精灵 keyword-research 响应壳。"""
    return {
        "code": "OK",
        "message": "mock",
        "requestId": "mock-keyword",
        "supplier": "mock",
        "apiCode": "keyword_research",
        "data": {
            "marketplace": marketplace,
            "items": [{**item, "marketplace": marketplace, "month": "2026.02"} for item in MOCK_KEYWORDS],
            "fetched_at": _now(),
        },
    }


def mock_market_research(marketplace: str = "DE") -> dict[str, Any]:
    """模拟类目市场研究响应壳。"""
    return {
        "code": "OK",
        "message": "mock",
        "requestId": "mock-market",
        "data": {
            "items": [
                {
                    "department": "Kitchen",
                    "totalProducts": 12500,
                    "totalUnits": 890000,
                    "avgPrice": 16.2,
                    "avgRating": 4.3,
                    "brands": 860,
                    "sellers": 1200,
                }
            ],
            "fetched_at": _now(),
        },
    }


def mock_product_search(keyword: str) -> dict[str, Any]:
    """按关键词从 Mock 候选中返回近似商品池。"""
    matched = [c for c in MOCK_CANDIDATES if keyword.lower() in " ".join(c["seed_keywords"]).lower() or keyword.lower() in c["title_proto"].lower()]
    items = matched or MOCK_CANDIDATES[:3]
    return {"code": "OK", "data": {"items": items, "keyword": keyword, "fetched_at": _now()}}


def mock_competition(candidate_id: str) -> dict[str, Any]:
    """返回指定候选的竞争指标。"""
    item = next((c for c in MOCK_CANDIDATES if c["candidate_id"] == candidate_id), MOCK_CANDIDATES[0])
    return {
        "code": "OK",
        "data": {
            "candidate_id": candidate_id,
            "cr3": item["cr3"],
            "median_reviews": item["median_reviews"],
            "ad_intensity": item["ad_intensity"],
            "new_entrants_90d": item["new_entrants_90d"],
            "fetched_at": _now(),
        },
    }


def mock_supply(candidate_id: str) -> dict[str, Any]:
    """返回 1688 风格供应链报价。"""
    item = next((c for c in MOCK_CANDIDATES if c["candidate_id"] == candidate_id), MOCK_CANDIDATES[0])
    return {
        "code": "OK",
        "data": {
            "candidate_id": candidate_id,
            "title": item["title_proto"],
            "price": item["unit_cost_cny"],
            "moq": item["moq"],
            "weight_g": item["approx_weight_g"],
            "packaging_cost_cny": item["packaging_cost_cny"],
            "lead_days": item["lead_days"],
            "store_name": "Mock 实力商家",
            "url": f"https://example.1688.com/offer/{candidate_id}",
            "fetched_at": _now(),
        },
    }


def amazon_de_fee_table() -> dict[str, Any]:
    """Amazon.de 简化费用假设（版本化，供利润引擎使用）。"""
    return {
        "version": "2026-03-mock",
        "currency": "EUR",
        "referral_rate_default": 0.15,
        "referral_rate_by_category": {
            "Kitchen": 0.15,
            "Home & Kitchen": 0.15,
            "Office Products": 0.15,
            "Pet Supplies": 0.15,
        },
        "fba_fee_by_weight": [
            {"max_g": 250, "fee": 2.70},
            {"max_g": 500, "fee": 3.10},
            {"max_g": 1000, "fee": 3.70},
            {"max_g": 2000, "fee": 4.50},
        ],
        "inbound_per_kg_eur": 3.2,
        "return_reserve_rate": 0.04,
        "default_acos": 0.25,
    }
