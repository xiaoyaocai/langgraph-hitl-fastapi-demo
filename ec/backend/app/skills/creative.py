"""图片视频 Skill：主图/场景图/短视频拍摄清单。"""

from __future__ import annotations

from app.models.schemas import CandidateProduct, SkillResponse


class CreativeSkill:
    """产出视觉创意简报，服务上架与广告素材。"""

    name = "creative"

    def brief(self, candidate: CandidateProduct) -> SkillResponse:
        """生成拍摄与短视频脚本清单。"""
        data = {
            "candidate_id": candidate.candidate_id,
            "main_image": "白底主图 + 尺寸对照",
            "scene_images": ["使用场景 1", "收纳/安装步骤", "包装清单", "前后对比"],
            "video_script_15s": [
                "0-3s：痛点（杂乱/难清洁）",
                "3-8s：产品演示",
                "8-12s：细节特写",
                "12-15s：下单利益点",
            ],
            "shooting_checklist": ["主图灯箱", "手模", "德语角标预留", "合规标签特写"],
        }
        return SkillResponse(ok=True, data=data, confidence=0.6)
