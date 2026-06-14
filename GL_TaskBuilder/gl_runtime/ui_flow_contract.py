from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class UIStepContract:
    step_id: str
    view_id: str
    title: str
    trigger: str
    primary_action: str
    expected_event_type: str
    next_step_ids: list[str] = field(default_factory=list)
    design_notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "step_id": self.step_id,
            "view_id": self.view_id,
            "title": self.title,
            "trigger": self.trigger,
            "primary_action": self.primary_action,
            "expected_event_type": self.expected_event_type,
            "next_step_ids": list(self.next_step_ids),
            "design_notes": list(self.design_notes),
        }


def build_default_ui_flow_contract() -> dict[str, Any]:
    steps = [
        UIStepContract(
            step_id="ui.awakening.typing_intro",
            view_id="awakening_modal",
            title="Awakening intro",
            trigger="first_launch",
            primary_action="typewriter_intro_then_download_sequence",
            expected_event_type="ui_awakening_intro_shown",
            next_step_ids=["ui.binding.confirm"],
            design_notes=["cinematic but skippable", "no long blocking animation after first run"],
        ),
        UIStepContract(
            step_id="ui.binding.confirm",
            view_id="binding_modal",
            title="Confirm system binding",
            trigger="intro_complete",
            primary_action="confirm_binding",
            expected_event_type="quest_completed",
            next_step_ids=["ui.pet.name"],
            design_notes=["clear CTA", "show system name and host confirmation"],
        ),
        UIStepContract(
            step_id="ui.pet.name",
            view_id="name_form",
            title="Name the egg",
            trigger="binding_confirmed",
            primary_action="submit_pet_name",
            expected_event_type="quest_completed",
            next_step_ids=["ui.pet.wish"],
            design_notes=["short input", "preview name in system text"],
        ),
        UIStepContract(
            step_id="ui.pet.wish",
            view_id="wish_form",
            title="Write a wish",
            trigger="pet_named",
            primary_action="submit_wish_seed",
            expected_event_type="quest_completed",
            next_step_ids=["ui.hatching.result"],
            design_notes=["tell user this is a soft tendency, not a hard lock"],
        ),
        UIStepContract(
            step_id="ui.hatching.result",
            view_id="hatch_reveal",
            title="Hatch reveal",
            trigger="growth_level_reached",
            primary_action="reveal_default_archetype",
            expected_event_type="asset_hatch_selected",
            next_step_ids=["ui.home.pet"],
            design_notes=["show rarity subtly", "make the result feel like a surprise"],
        ),
        UIStepContract(
            step_id="ui.home.pet",
            view_id="pet_home",
            title="Pet home",
            trigger="hatch_revealed",
            primary_action="open_daily_loop",
            expected_event_type="home_opened",
            next_step_ids=["ui.panel.skills", "ui.panel.quests", "ui.panel.audit"],
            design_notes=["first screen after onboarding", "show pet, growth, mood, and next task"],
        ),
        UIStepContract(
            step_id="ui.panel.skills",
            view_id="skill_panel",
            title="Skill panel",
            trigger="user_opens_skills",
            primary_action="inspect_skill_inventory",
            expected_event_type="skill_inventory_viewed",
            next_step_ids=["ui.home.pet"],
            design_notes=["show source, boundary, evidence refs, and whether skill is AP-Core or GL"],
        ),
        UIStepContract(
            step_id="ui.panel.audit",
            view_id="audit_dashboard",
            title="Audit dashboard",
            trigger="user_opens_audit",
            primary_action="inspect_event_log",
            expected_event_type="audit_dashboard_viewed",
            next_step_ids=["ui.home.pet"],
            design_notes=["developer-friendly", "show event timeline and live integration flags"],
        ),
    ]
    return {
        "schema_id": "gl_ui_flow_contract/v0",
        "route": "GL_TaskBuilder",
        "steps": [step.as_dict() for step in steps],
        "summary": {
            "step_count": len(steps),
            "has_onboarding": True,
            "has_home": True,
            "has_skill_panel": True,
            "has_audit_dashboard": True,
        },
        "not_claiming": ["not UI implementation", "not frontend assets"],
    }

