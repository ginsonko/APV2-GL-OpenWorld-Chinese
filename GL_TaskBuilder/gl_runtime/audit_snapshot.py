from __future__ import annotations

from typing import Any

from .event_bus import GLProductEventBus
from .pet_state import GLPetState


def build_product_audit_snapshot(
    *,
    product_manifest: dict[str, Any],
    pet_state: GLPetState,
    event_bus: GLProductEventBus,
    skill_inventory: dict[str, Any],
    contract_summary: dict[str, Any] | None = None,
) -> dict[str, Any]:
    events = event_bus.events()
    event_summary = event_bus.summary()
    imported_ids = set(pet_state.imported_skill_ids)
    inventory_ids = {row["action_id"] for row in skill_inventory.get("skills", [])}
    return {
        "schema_id": "gl_product_audit_snapshot/v0",
        "route": "GL_TaskBuilder",
        "product_id": product_manifest["product_id"],
        "display_name": product_manifest["display_name"],
        "pet_state": pet_state.as_dict(),
        "event_summary": event_summary,
        "skill_inventory_summary": dict(skill_inventory.get("summary") or {}),
        "contract_summary": dict(contract_summary or {}),
        "checks": {
            "event_log_replayable": event_summary["event_count"] == len(events),
            "all_imported_skills_exist_in_inventory": imported_ids.issubset(inventory_ids),
            "completed_quest_count": len(pet_state.completed_quest_ids),
            "imported_skill_count": len(pet_state.imported_skill_ids),
            "live_llm_used": False,
            "live_desktop_control_used": False,
            "external_solver_used": False,
            "contract_demo_live_integrations_disabled": not bool((contract_summary or {}).get("used_live_llm"))
            and not bool((contract_summary or {}).get("used_live_desktop_control"))
            and not bool((contract_summary or {}).get("used_live_image_generation")),
        },
        "review_notes": [
            "This is a product-kernel audit snapshot for GL, not AP-Core proof.",
            "Quest completion changes local pet state and appends events.",
            "Starter skills are imported as registry references; they are not executed in this demo.",
        ],
    }
