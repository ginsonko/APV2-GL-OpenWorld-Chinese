from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class ProgressionMilestone:
    milestone_id: str
    level_required: int
    title: str
    unlocks: list[str] = field(default_factory=list)
    celebration_event: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "milestone_id": self.milestone_id,
            "level_required": self.level_required,
            "title": self.title,
            "unlocks": list(self.unlocks),
            "celebration_event": self.celebration_event,
        }


def build_default_progression_config() -> dict[str, Any]:
    milestones = [
        ProgressionMilestone(
            milestone_id="milestone.bound",
            level_required=1,
            title="System bound",
            unlocks=["name_task", "wish_task"],
            celebration_event="system_bound_modal",
        ),
        ProgressionMilestone(
            milestone_id="milestone.hatching",
            level_required=2,
            title="Hatching begins",
            unlocks=["starter_skill_pack", "default_asset_hatch"],
            celebration_event="hatching_modal",
        ),
        ProgressionMilestone(
            milestone_id="milestone.first_skill",
            level_required=3,
            title="First learned skill visible",
            unlocks=["skill_panel", "audit_skill_view"],
            celebration_event="skill_unlock_toast",
        ),
        ProgressionMilestone(
            milestone_id="milestone.first_memory",
            level_required=4,
            title="First memory memento",
            unlocks=["diary_panel", "bond_track"],
            celebration_event="memory_memento_toast",
        ),
        ProgressionMilestone(
            milestone_id="milestone.first_cosmetic_request",
            level_required=5,
            title="First cosmetic request",
            unlocks=["asset_generation_request_contract", "cosmetic_preview_slot"],
            celebration_event="cosmetic_request_modal",
        ),
    ]
    return {
        "schema_id": "gl_progression_config/v0",
        "level_curve": {
            "base_growth": 100,
            "growth_step": 40,
            "max_demo_level": 5,
        },
        "reward_values": {
            "onboarding_step": 20,
            "wish_seed": 30,
            "starter_skill_pack": 30,
            "daily_checkin": 15,
            "skill_unlock": 40,
            "memory_memento": 25,
            "cosmetic_request": 10,
        },
        "milestones": [milestone.as_dict() for milestone in milestones],
        "summary": {
            "milestone_count": len(milestones),
            "reward_type_count": 7,
        },
    }


def preview_progression(total_growth: int, *, base_growth: int = 100, growth_step: int = 40) -> dict[str, Any]:
    if total_growth < 0:
        raise ValueError("total_growth cannot be negative")
    level = 1
    remaining = total_growth
    required = base_growth
    while remaining >= required:
        remaining -= required
        level += 1
        required += growth_step
    return {
        "schema_id": "gl_progression_preview/v0",
        "total_growth": total_growth,
        "level": level,
        "growth_into_level": remaining,
        "next_level_growth": required,
        "progress_ratio": round(remaining / required, 4) if required else 1.0,
    }

