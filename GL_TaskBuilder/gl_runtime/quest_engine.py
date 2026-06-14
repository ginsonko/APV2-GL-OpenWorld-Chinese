from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .event_bus import GLProductEventBus
from .pet_state import GLPetState


@dataclass(frozen=True)
class GLQuestDefinition:
    quest_id: str
    title: str
    reward_growth: int
    required_payload_fields: list[str] = field(default_factory=list)
    prerequisites: list[str] = field(default_factory=list)
    unlock_skill_ids: list[str] = field(default_factory=list)
    description: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "quest_id": self.quest_id,
            "title": self.title,
            "reward_growth": self.reward_growth,
            "required_payload_fields": list(self.required_payload_fields),
            "prerequisites": list(self.prerequisites),
            "unlock_skill_ids": list(self.unlock_skill_ids),
            "description": self.description,
        }


class GLQuestEngine:
    """Minimal starter quest engine for the future desktop-pet project."""

    def __init__(self, quests: list[GLQuestDefinition] | None = None) -> None:
        self._quests = {quest.quest_id: quest for quest in (quests or build_default_quests())}

    def list_quests(self) -> list[GLQuestDefinition]:
        return [self._quests[key] for key in sorted(self._quests)]

    def get(self, quest_id: str) -> GLQuestDefinition:
        if quest_id not in self._quests:
            raise KeyError(f"unknown quest: {quest_id}")
        return self._quests[quest_id]

    def complete(
        self,
        *,
        quest_id: str,
        pet_state: GLPetState,
        event_bus: GLProductEventBus,
        payload: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        quest = self.get(quest_id)
        payload = dict(payload or {})
        if quest_id in pet_state.completed_quest_ids:
            raise ValueError(f"quest already completed: {quest_id}")
        missing_prereqs = [item for item in quest.prerequisites if item not in pet_state.completed_quest_ids]
        if missing_prereqs:
            raise ValueError(f"quest prerequisites missing: {missing_prereqs}")
        missing_fields = [field for field in quest.required_payload_fields if not payload.get(field)]
        if missing_fields:
            raise ValueError(f"quest payload fields missing: {missing_fields}")

        if quest_id == "quest.pet.name":
            pet_state.set_name(str(payload["name"]))
        if quest_id == "quest.pet.wish_seed":
            pet_state.set_wish(str(payload["wish"]))

        for action_id in quest.unlock_skill_ids:
            pet_state.import_skill(action_id)
            event_bus.emit(
                event_type="skill_imported",
                actor="GL-ProductKernel-0",
                payload={"quest_id": quest_id, "action_id": action_id},
                boundary_flags={"live_llm": False, "live_desktop_control": False},
            )
        pet_state.add_growth(quest.reward_growth)
        pet_state.mark_quest_completed(quest_id)
        event = event_bus.emit(
            event_type="quest_completed",
            actor="GL-ProductKernel-0",
            payload={
                "quest": quest.as_dict(),
                "completion_payload": payload,
                "pet_level": pet_state.level,
                "pet_growth": pet_state.growth,
            },
            boundary_flags={"live_llm": False, "live_desktop_control": False, "external_solver": False},
        )
        return {
            "schema_id": "gl_quest_completion_result/v0",
            "quest_id": quest_id,
            "event_id": event.event_id,
            "reward_growth": quest.reward_growth,
            "pet_state": pet_state.as_dict(),
        }


def build_default_quests() -> list[GLQuestDefinition]:
    return [
        GLQuestDefinition(
            quest_id="quest.system.bind_confirm",
            title="确认系统绑定",
            reward_growth=20,
            description="Records that the local product kernel can start the system-binding flow.",
        ),
        GLQuestDefinition(
            quest_id="quest.pet.name",
            title="给蛋起名",
            reward_growth=20,
            required_payload_fields=["name"],
            prerequisites=["quest.system.bind_confirm"],
            description="Stores the pet name in local pet state.",
        ),
        GLQuestDefinition(
            quest_id="quest.pet.wish_seed",
            title="写下愿望倾向",
            reward_growth=30,
            required_payload_fields=["wish"],
            prerequisites=["quest.pet.name"],
            description="Stores a soft persona tendency, not a hard behavior lock.",
        ),
        GLQuestDefinition(
            quest_id="quest.skill_inventory.inspect",
            title="领取新手技能包",
            reward_growth=30,
            prerequisites=["quest.pet.wish_seed"],
            unlock_skill_ids=[
                "action::skill.math.ten_within_add_sub.v1",
                "action::skill.math.vertical_add.v1",
                "action::gl.desktop.screenshot_dryrun.select_safe_action.v0",
            ],
            description="Imports starter skill ids from the local GL registry without executing them.",
        ),
    ]

