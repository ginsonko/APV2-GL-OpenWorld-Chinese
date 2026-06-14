from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass
class GLPetState:
    pet_id: str = "pet.egg.demo"
    display_name: str = ""
    stage: str = "egg"
    level: int = 1
    growth: int = 0
    next_level_growth: int = 100
    wish: str = ""
    persona_tendency: dict[str, Any] = field(default_factory=dict)
    imported_skill_ids: list[str] = field(default_factory=list)
    completed_quest_ids: list[str] = field(default_factory=list)

    def set_name(self, name: str) -> None:
        cleaned = name.strip()
        if not cleaned:
            raise ValueError("pet name cannot be empty")
        self.display_name = cleaned

    def set_wish(self, wish: str) -> None:
        cleaned = wish.strip()
        if not cleaned:
            raise ValueError("wish cannot be empty")
        self.wish = cleaned
        self.persona_tendency = {
            "source": "user_wish",
            "text": cleaned,
            "is_hard_persona_lock": False,
        }

    def add_growth(self, amount: int) -> None:
        if amount < 0:
            raise ValueError("growth reward cannot be negative")
        self.growth += amount
        while self.growth >= self.next_level_growth:
            self.growth -= self.next_level_growth
            self.level += 1
            self.stage = "hatching" if self.level >= 2 else self.stage

    def import_skill(self, action_id: str) -> None:
        if action_id not in self.imported_skill_ids:
            self.imported_skill_ids.append(action_id)
            self.imported_skill_ids.sort()

    def mark_quest_completed(self, quest_id: str) -> None:
        if quest_id not in self.completed_quest_ids:
            self.completed_quest_ids.append(quest_id)
            self.completed_quest_ids.sort()

    def as_dict(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_pet_state/v0",
            "pet_id": self.pet_id,
            "display_name": self.display_name,
            "stage": self.stage,
            "level": self.level,
            "growth": self.growth,
            "next_level_growth": self.next_level_growth,
            "wish": self.wish,
            "persona_tendency": dict(self.persona_tendency),
            "imported_skill_ids": list(self.imported_skill_ids),
            "completed_quest_ids": list(self.completed_quest_ids),
        }

