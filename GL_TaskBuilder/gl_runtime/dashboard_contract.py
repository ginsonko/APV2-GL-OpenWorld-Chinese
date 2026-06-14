from __future__ import annotations

from typing import Any


def build_dashboard_data_contract() -> dict[str, Any]:
    panels = [
        {
            "panel_id": "runtime_status",
            "title": "Runtime Status",
            "fields": ["tick_state", "active_adapter", "live_integration_flags", "last_error"],
        },
        {
            "panel_id": "pet_state",
            "title": "Pet State",
            "fields": ["name", "stage", "level", "growth", "mood", "active_archetype"],
        },
        {
            "panel_id": "quest_timeline",
            "title": "Quest Timeline",
            "fields": ["quest_id", "status", "reward", "completed_at", "event_id"],
        },
        {
            "panel_id": "skill_inventory",
            "title": "Skill Inventory",
            "fields": ["action_id", "source_kind", "dependencies", "evidence_refs", "boundary"],
        },
        {
            "panel_id": "asset_evolution",
            "title": "Asset Evolution",
            "fields": ["archetype_id", "rarity", "generation_request", "permission_state", "active_variant"],
        },
        {
            "panel_id": "event_replay",
            "title": "Event Replay",
            "fields": ["sequence", "event_type", "actor", "payload", "boundary_flags"],
        },
        {
            "panel_id": "permissions",
            "title": "Permissions",
            "fields": ["permission_id", "default_state", "last_decision", "requires_confirmation"],
        },
    ]
    return {
        "schema_id": "gl_dashboard_contract/v0",
        "route": "GL_TaskBuilder",
        "panels": panels,
        "summary": {
            "panel_count": len(panels),
            "has_runtime_status": True,
            "has_event_replay": True,
            "has_permissions": True,
            "has_asset_evolution": True,
        },
        "not_claiming": ["not dashboard UI implementation", "not live runtime telemetry"],
    }

