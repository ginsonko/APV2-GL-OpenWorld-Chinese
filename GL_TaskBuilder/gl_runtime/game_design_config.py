from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class GameLoopDefinition:
    loop_id: str
    title: str
    cadence: str
    player_goal: str
    reward_types: list[str] = field(default_factory=list)
    retention_reason: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "loop_id": self.loop_id,
            "title": self.title,
            "cadence": self.cadence,
            "player_goal": self.player_goal,
            "reward_types": list(self.reward_types),
            "retention_reason": self.retention_reason,
        }


@dataclass(frozen=True)
class RewardTrackDefinition:
    track_id: str
    title: str
    description: str
    unlocks: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "track_id": self.track_id,
            "title": self.title,
            "description": self.description,
            "unlocks": list(self.unlocks),
        }


def build_default_game_design_config() -> dict[str, Any]:
    loops = [
        GameLoopDefinition(
            loop_id="loop.onboarding",
            title="System binding and first hatch",
            cadence="first_session",
            player_goal="confirm binding, name the egg, write a wish, and see growth feedback",
            reward_types=["growth", "first_skill_pack", "hatch_progress"],
            retention_reason="gives immediate identity and a reason to care about the pet",
        ),
        GameLoopDefinition(
            loop_id="loop.daily_care",
            title="Daily care and tiny task loop",
            cadence="daily",
            player_goal="check in, talk, complete one small task, and receive growth",
            reward_types=["growth", "mood", "memory_seed"],
            retention_reason="small predictable ritual without heavy grind",
        ),
        GameLoopDefinition(
            loop_id="loop.skill_growth",
            title="Skill learning and visible capability growth",
            cadence="as_needed",
            player_goal="teach or unlock a skill and see it appear in the skill panel",
            reward_types=["skill_unlock", "audit_record", "new_interaction"],
            retention_reason="turns AP/GL progress into visible collection and utility",
        ),
        GameLoopDefinition(
            loop_id="loop.surprise_evolution",
            title="Surprise outfit and growth moments",
            cadence="event_driven",
            player_goal="see occasional visual changes caused by user choices or milestones",
            reward_types=["asset_generation_request", "cosmetic_variant", "memory_memento"],
            retention_reason="creates delight and the feeling that choices matter",
        ),
    ]
    tracks = [
        RewardTrackDefinition(
            track_id="track.growth",
            title="Growth",
            description="Main level and hatch progress track.",
            unlocks=["hatching_stage", "new_actions", "asset_variant_slots"],
        ),
        RewardTrackDefinition(
            track_id="track.bond",
            title="Bond",
            description="Interaction quality and remembered preference track.",
            unlocks=["warmer_dialogue", "diary_entries", "gift_reactions"],
        ),
        RewardTrackDefinition(
            track_id="track.skill",
            title="Skills",
            description="Visible AP/GL capabilities unlocked or taught over time.",
            unlocks=["math_panel", "daily_dialogue_panel", "desktop_dryrun_panel"],
        ),
        RewardTrackDefinition(
            track_id="track.cosmetic",
            title="Cosmetics",
            description="Default or generated appearance variants.",
            unlocks=["default_skin_collection", "gift_accessory_request", "milestone_outfit_request"],
        ),
    ]
    return {
        "schema_id": "gl_game_design_config/v0",
        "route": "GL_TaskBuilder",
        "product_id": "strongest_nurturing_system",
        "design_goals": [
            "make the first session feel like a system-awakening story",
            "keep daily actions lightweight",
            "make learning and skills visible",
            "turn user choices into occasional surprises",
            "keep all live integrations permission-gated and auditable",
        ],
        "loops": [loop.as_dict() for loop in loops],
        "reward_tracks": [track.as_dict() for track in tracks],
        "maturity_features": [
            "onboarding",
            "daily tasks",
            "growth and level feedback",
            "skill collection",
            "cosmetic collection",
            "surprise evolution requests",
            "settings",
            "audit dashboard",
            "safe permission prompts",
            "offline fallback",
        ],
        "not_claiming": [
            "not final game balance",
            "not UI implementation",
            "not live LLM integration",
            "not live image generation",
        ],
    }

