from __future__ import annotations

from typing import Any

from .action_registry import GLActionRegistry


class GLSkillInventory:
    """Read-only inventory view over registered GL actions."""

    def __init__(self, registry: GLActionRegistry) -> None:
        self.registry = registry

    def export_inventory(self) -> dict[str, Any]:
        rows = [self._row(action) for action in self.registry.list_actions()]
        return {
            "schema_id": "gl_skill_inventory/v0",
            "route": "GL_TaskBuilder",
            "skill_count": len(rows),
            "skills": rows,
            "summary": {
                "ap_core_skill_count": sum(1 for row in rows if row["source_kind"] == "ap_core_learned_skill"),
                "gl_package_skill_count": sum(1 for row in rows if row["source_kind"] == "gl_skill_package"),
                "live_llm_skill_count": sum(1 for row in rows if row["boundary"]["uses_live_llm"]),
                "live_desktop_control_skill_count": sum(1 for row in rows if row["boundary"]["uses_live_desktop_control"]),
            },
            "not_claiming": [
                "skill inventory is a local registry view, not proof of fresh skill execution",
                "not live LLM integration",
                "not live desktop control",
            ],
        }

    def _row(self, action: Any) -> dict[str, Any]:
        forbidden = " ".join(action.forbidden_tools + action.forbidden_claims).lower()
        allowed = " ".join(action.allowed_tools + action.allowed_claims).lower()
        return {
            "action_id": action.action_id,
            "title": action.title,
            "route": action.route,
            "source_kind": action.action_kind,
            "status": action.status,
            "dependency_count": len(action.dependencies),
            "dependencies": list(action.dependencies),
            "package_refs": list(action.package_refs),
            "evidence_refs": [ref for ref in action.evidence_refs if ref],
            "teacher_off_boundary": action.teacher_off_boundary,
            "abstain_policy": action.abstain_policy,
            "boundary": {
                "uses_live_llm": "live llm" in allowed and "live llm" not in forbidden,
                "uses_live_desktop_control": "live desktop control" in allowed and "live desktop control" not in forbidden,
                "declares_no_hidden_solver": "hidden" in forbidden or "solver" in forbidden,
            },
        }

