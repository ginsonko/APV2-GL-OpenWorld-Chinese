from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class PermissionRule:
    permission_id: str
    default_state: str
    requires_user_confirmation: bool
    allowed_scopes: list[str] = field(default_factory=list)
    denied_scopes: list[str] = field(default_factory=list)
    reason: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "permission_id": self.permission_id,
            "default_state": self.default_state,
            "requires_user_confirmation": self.requires_user_confirmation,
            "allowed_scopes": list(self.allowed_scopes),
            "denied_scopes": list(self.denied_scopes),
            "reason": self.reason,
        }


class GLPermissionModel:
    """Safety permission model for future product adapters."""

    def __init__(self, rules: list[PermissionRule] | None = None) -> None:
        self._rules = {rule.permission_id: rule for rule in (rules or build_default_permission_rules())}

    def export_policy(self) -> dict[str, Any]:
        rows = [self._rules[key].as_dict() for key in sorted(self._rules)]
        return {
            "schema_id": "gl_permission_policy/v0",
            "route": "GL_TaskBuilder",
            "rules": rows,
            "summary": {
                "permission_count": len(rows),
                "disabled_by_default_count": sum(1 for row in rows if row["default_state"] == "disabled"),
                "requires_confirmation_count": sum(1 for row in rows if row["requires_user_confirmation"]),
            },
        }

    def check_request(self, permission_id: str, scope: str, *, user_confirmed: bool = False) -> dict[str, Any]:
        if permission_id not in self._rules:
            return {
                "schema_id": "gl_permission_decision/v0",
                "permission_id": permission_id,
                "scope": scope,
                "allowed": False,
                "reason": "unknown permission",
            }
        rule = self._rules[permission_id]
        allowed = True
        reason = "allowed by policy"
        if rule.default_state == "disabled":
            allowed = False
            reason = "permission disabled by default"
        if scope in rule.denied_scopes:
            allowed = False
            reason = "scope denied"
        if rule.allowed_scopes and scope not in rule.allowed_scopes:
            allowed = False
            reason = "scope outside allowlist"
        if rule.requires_user_confirmation and not user_confirmed:
            allowed = False
            reason = "user confirmation required"
        return {
            "schema_id": "gl_permission_decision/v0",
            "permission_id": permission_id,
            "scope": scope,
            "allowed": allowed,
            "reason": reason,
            "requires_user_confirmation": rule.requires_user_confirmation,
            "default_state": rule.default_state,
        }


def build_default_permission_rules() -> list[PermissionRule]:
    return [
        PermissionRule(
            permission_id="live_llm",
            default_state="disabled",
            requires_user_confirmation=True,
            allowed_scopes=["fairy_gate", "education_intervention"],
            reason="LLM calls require provider config and explicit user consent.",
        ),
        PermissionRule(
            permission_id="live_desktop_control",
            default_state="disabled",
            requires_user_confirmation=True,
            allowed_scopes=["whitelisted_window_dryrun"],
            denied_scopes=["global_desktop", "file_delete", "payment", "credential_entry"],
            reason="Desktop control must stay disabled until whitelist and safety gate audits land.",
        ),
        PermissionRule(
            permission_id="file_observation",
            default_state="disabled",
            requires_user_confirmation=True,
            allowed_scopes=["user_selected_text_file"],
            reason="File observation must be limited to user-selected files.",
        ),
        PermissionRule(
            permission_id="image_generation",
            default_state="disabled",
            requires_user_confirmation=True,
            allowed_scopes=["pet_asset_generation"],
            reason="Image generation is optional and provider-dependent.",
        ),
        PermissionRule(
            permission_id="tts_asr",
            default_state="disabled",
            requires_user_confirmation=True,
            allowed_scopes=["local_voice_io"],
            reason="Voice IO requires explicit privacy controls.",
        ),
        PermissionRule(
            permission_id="plugin_hotload",
            default_state="disabled",
            requires_user_confirmation=True,
            allowed_scopes=["signed_local_plugin"],
            reason="Hotloaded plugins must be reviewed before execution.",
        ),
    ]

