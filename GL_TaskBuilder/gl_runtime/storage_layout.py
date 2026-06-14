from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class StoragePathContract:
    path_id: str
    relative_path: str
    purpose: str
    mutable: bool
    contains_secret: bool = False

    def as_dict(self) -> dict[str, Any]:
        return {
            "path_id": self.path_id,
            "relative_path": self.relative_path,
            "purpose": self.purpose,
            "mutable": self.mutable,
            "contains_secret": self.contains_secret,
        }


def build_default_storage_layout() -> dict[str, Any]:
    paths = [
        StoragePathContract("config.product", "config/product_config.json", "product settings and feature toggles", True),
        StoragePathContract("config.providers", "config/providers.local.json", "local provider config; never commit real keys", True, True),
        StoragePathContract("state.pet", "state/pet_state.json", "current pet name, growth, stage, and unlocked skills", True),
        StoragePathContract("state.quests", "state/quest_state.json", "completed quests and active task progress", True),
        StoragePathContract("events.main", "events/product_events.jsonl", "append-only product event log", True),
        StoragePathContract("events.audit", "events/audit_events.jsonl", "append-only audit and permission event log", True),
        StoragePathContract("assets.default", "assets/default/", "bundled default pixel assets", False),
        StoragePathContract("assets.generated", "assets/generated/", "permission-gated generated variants", True),
        StoragePathContract("reports.audit", "reports/audit_snapshots/", "reviewable audit snapshots", True),
        StoragePathContract("logs.runtime", "logs/runtime.log", "runtime diagnostics", True),
    ]
    return {
        "schema_id": "gl_storage_layout/v0",
        "project_dir": "StrongestNurturingSystem",
        "paths": [path.as_dict() for path in paths],
        "summary": {
            "path_count": len(paths),
            "mutable_path_count": sum(1 for path in paths if path.mutable),
            "secret_path_count": sum(1 for path in paths if path.contains_secret),
            "has_event_log": True,
            "has_generated_asset_dir": True,
            "has_audit_report_dir": True,
        },
        "security_notes": [
            "provider keys stay in local config only",
            "generated assets are separate from bundled defaults",
            "append-only events should not be overwritten by UI saves",
        ],
    }

