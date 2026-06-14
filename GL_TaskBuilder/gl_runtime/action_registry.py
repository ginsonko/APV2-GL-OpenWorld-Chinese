from __future__ import annotations

import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .skill_package_manager import SkillPackageManager, build_default_skill_package_manager


ROOT = Path(__file__).resolve().parents[1]
AP_CORE_REGISTRY_PATH = ROOT / "ap_core_skill_registry_reference" / "ap_learned_skill_registry.json"


@dataclass(frozen=True)
class GLActionEntry:
    action_id: str
    title: str
    route: str
    action_kind: str
    status: str
    input_schema: dict[str, Any] = field(default_factory=dict)
    output_schema: dict[str, Any] = field(default_factory=dict)
    dependencies: list[str] = field(default_factory=list)
    package_refs: list[str] = field(default_factory=list)
    evidence_refs: list[str] = field(default_factory=list)
    allowed_tools: list[str] = field(default_factory=list)
    forbidden_tools: list[str] = field(default_factory=list)
    allowed_claims: list[str] = field(default_factory=list)
    forbidden_claims: list[str] = field(default_factory=list)
    teacher_off_boundary: str = ""
    abstain_policy: str = ""

    def as_dict(self) -> dict[str, Any]:
        return {
            "action_id": self.action_id,
            "title": self.title,
            "route": self.route,
            "action_kind": self.action_kind,
            "status": self.status,
            "input_schema": dict(self.input_schema),
            "output_schema": dict(self.output_schema),
            "dependencies": list(self.dependencies),
            "package_refs": list(self.package_refs),
            "evidence_refs": list(self.evidence_refs),
            "allowed_tools": list(self.allowed_tools),
            "forbidden_tools": list(self.forbidden_tools),
            "allowed_claims": list(self.allowed_claims),
            "forbidden_claims": list(self.forbidden_claims),
            "teacher_off_boundary": self.teacher_off_boundary,
            "abstain_policy": self.abstain_policy,
        }


class GLActionRegistry:
    """Unified local action registry for GL-MinRuntime-0."""

    def __init__(self, *, package_manager: SkillPackageManager | None = None) -> None:
        self.package_manager = package_manager or build_default_skill_package_manager()
        self._actions: dict[str, GLActionEntry] = {}

    def register(self, entry: GLActionEntry) -> GLActionEntry:
        if entry.action_id in self._actions:
            raise ValueError(f"duplicate action_id: {entry.action_id}")
        self._actions[entry.action_id] = entry
        return entry

    def get(self, action_id: str) -> GLActionEntry:
        if action_id not in self._actions:
            raise KeyError(f"unknown action: {action_id}")
        return self._actions[action_id]

    def list_actions(self) -> list[GLActionEntry]:
        return [self._actions[key] for key in sorted(self._actions)]

    def execute(self, action_id: str, payload: dict[str, Any] | None = None, *, trace_mode: str = "compressed") -> dict[str, Any]:
        entry = self.get(action_id)
        payload = dict(payload or {})
        abstained, reason = self._should_abstain(entry, payload)
        package_traces = [self.package_manager.get(ref).as_trace() for ref in entry.package_refs if ref in {p.package_id for p in self.package_manager.list_packages()}]
        result = {
            "schema_id": "gl_action_execution_result/v0",
            "action_id": action_id,
            "title": entry.title,
            "route": entry.route,
            "action_kind": entry.action_kind,
            "input": payload,
            "trace_mode": trace_mode,
            "abstained": abstained,
            "abstain_reason": reason,
            "used_external_solver": False,
            "used_live_llm": False,
            "used_live_desktop_control": False,
            "dependency_refs": list(entry.dependencies),
            "package_refs": package_traces,
            "evidence_refs": list(entry.evidence_refs),
            "allowed_claims": list(entry.allowed_claims),
            "forbidden_claims": list(entry.forbidden_claims),
            "teacher_off_boundary": entry.teacher_off_boundary,
            "execution_note": "",
        }
        if abstained:
            result["execution_note"] = "Input is outside the declared local action boundary; no fallback solver is used."
            result["result"] = {"status": "abstained"}
        elif entry.action_kind == "ap_core_learned_skill":
            result["execution_note"] = "AP-Core learned skill action was invoked as a reusable evidence-backed entry. GL-MinRuntime-0 returns a metadata call trace, not a fresh AP-Core proof."
            result["result"] = {
                "status": "metadata_invoked",
                "transparent_trace_available": True,
                "evidence_ref": entry.evidence_refs[0] if entry.evidence_refs else None,
            }
        elif entry.action_kind == "gl_skill_package":
            result["execution_note"] = "GL skill package action was invoked as an engineering skill entry. It references prior traces and does not control a live desktop."
            result["result"] = {
                "status": "package_invoked",
                "transparent_trace_available": True,
                "package_count": len(package_traces),
            }
        else:
            result["execution_note"] = "Registered local action entry invoked."
            result["result"] = {"status": "invoked"}
        return result

    def _should_abstain(self, entry: GLActionEntry, payload: dict[str, Any]) -> tuple[bool, str]:
        if entry.action_id == "action::skill.math.vertical_add.v1":
            left = payload.get("left")
            right = payload.get("right")
            if not isinstance(left, int) or not isinstance(right, int):
                return True, "vertical_add demo requires integer left/right"
            if left < 0 or right < 0 or left > 999 or right > 999:
                return True, "outside bounded vertical-add demo input range"
        if entry.action_id == "action::gl.desktop.screenshot_dryrun.select_safe_action.v0":
            scene = payload.get("scene_family")
            if not scene:
                return True, "desktop dry-run action requires scene_family"
        return False, ""

    def export_manifest(self) -> dict[str, Any]:
        return {
            "schema_id": "gl_action_registry_manifest/v0",
            "route": "GL_TaskBuilder",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "action_count": len(self._actions),
            "actions": [entry.as_dict() for entry in self.list_actions()],
            "package_count": len(self.package_manager.list_packages()),
            "packages": [ref.as_trace() for ref in self.package_manager.list_packages()],
            "not_claiming": [
                "not AP-Core proof",
                "not live desktop control",
                "not live LLM integration",
                "not hidden solver execution",
            ],
        }

    def save_manifest(self, output_path: str | Path) -> dict[str, Any]:
        path = Path(output_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        manifest = self.export_manifest()
        path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"path": str(path), "action_count": manifest["action_count"], "package_count": manifest["package_count"]}


def build_default_action_registry(root: Path | None = None) -> GLActionRegistry:
    package_manager = build_default_skill_package_manager(root=root or ROOT)
    registry = GLActionRegistry(package_manager=package_manager)
    _register_ap_core_skills(registry, root=root or ROOT)
    _register_gl_skill_packages(registry)
    return registry


def _register_ap_core_skills(registry: GLActionRegistry, *, root: Path) -> None:
    path = root / "ap_core_skill_registry_reference" / "ap_learned_skill_registry.json"
    payload = json.loads(path.read_text(encoding="utf-8"))
    for skill in payload.get("skills", []):
        registry.register(
            GLActionEntry(
                action_id=str(skill["action_id"]),
                title=str(skill.get("title") or skill["skill_id"]),
                route="AP-Core reused by GL",
                action_kind="ap_core_learned_skill",
                status=str(skill.get("status") or "validated"),
                input_schema=dict(skill.get("input_schema") or {}),
                output_schema=dict(skill.get("output_schema") or {}),
                dependencies=list(skill.get("dependencies") or []),
                package_refs=[],
                evidence_refs=[str(skill.get("evidence_report") or ""), str(skill.get("source_package") or "")],
                allowed_tools=["AP-Core learned skill package metadata"],
                forbidden_tools=["Python solver", "hidden answer table", "live LLM", "live desktop control"],
                allowed_claims=list(skill.get("allowed_claims") or []),
                forbidden_claims=list(skill.get("forbidden_claims") or []),
                teacher_off_boundary="Uses an already validated AP-Core skill entry; this GL call does not re-prove the skill.",
                abstain_policy=str(skill.get("abstain_policy") or ""),
            )
        )


def _register_gl_skill_packages(registry: GLActionRegistry) -> None:
    registry.register(
        GLActionEntry(
            action_id="action::gl.math.strict_vertical_word_problem.trace.v0",
            title="GL strict vertical word-problem trace package",
            route="GL_TaskBuilder",
            action_kind="gl_skill_package",
            status="prototype",
            input_schema={"task": "inspect or reuse prior strict vertical word-problem process trace"},
            output_schema={"trace_ref": "package/report refs", "abstained": "bool"},
            dependencies=["action::skill.math.vertical_add.v1", "action::skill.math.vertical_subtract.v1", "action::skill.math.vertical_multiply.v1", "action::skill.math.vertical_division_one_digit.v1"],
            package_refs=["gl.math24b.strict_vertical_word_problem.v24b"],
            evidence_refs=[
                "experiments/math24b_strict_vertical_word_problem_audit/APV21_Math24b_strict_vertical_word_problem_audit.md",
            ],
            allowed_tools=["prior GL process package", "AP-Core learned skill references"],
            forbidden_tools=["fresh Python solver", "answer backfill", "live LLM"],
            allowed_claims=["GL can reference a prior strict vertical process package with declared dependencies."],
            forbidden_claims=["this GL package proves pure AP-Core math from zero"],
            teacher_off_boundary="Historical package contains its own teacher-off/audit notes; this action only references it.",
            abstain_policy="abstain if asked to solve an unseen task instead of returning package evidence",
        )
    )
    registry.register(
        GLActionEntry(
            action_id="action::gl.desktop.screenshot_dryrun.select_safe_action.v0",
            title="GL screenshot-like desktop dry-run safe action package",
            route="GL_TaskBuilder",
            action_kind="gl_skill_package",
            status="prototype",
            input_schema={"scene_family": "synthetic screenshot-like scene family", "intent": "safe dry-run action intent"},
            output_schema={"trace_ref": "package/report refs", "abstained": "bool"},
            dependencies=["action::gl.visualtext.screenshot_like_phrase_read.v0", "GL::DesktopText safety gate"],
            package_refs=["gl.desktoptext14.long_screenshot_dryrun.v14"],
            evidence_refs=[
                "experiments/desktoptext14_long_screenshot_like_dryrun_retention/APV21_DesktopText14_long_screenshot_like_dryrun_retention.md",
            ],
            allowed_tools=["prior GL dry-run package", "synthetic screenshot-like observations"],
            forbidden_tools=["live desktop control", "real OCR claim", "live LLM", "hidden coordinate script"],
            allowed_claims=["GL can reference a prior actuator-disabled desktop dry-run package with safety gate traces."],
            forbidden_claims=["real desktop control is solved", "open-world screen understanding is solved"],
            teacher_off_boundary="Actuators disabled; this is a dry-run package reference, not live desktop execution.",
            abstain_policy="abstain when scene_family is missing or when live control is requested",
        )
    )
    registry.register(
        GLActionEntry(
            action_id="action::gl.visualtext.screenshot_like_phrase_read.v0",
            title="GL screenshot-like visual phrase reading package",
            route="GL_TaskBuilder",
            action_kind="gl_skill_package",
            status="prototype",
            input_schema={"regions": "synthetic screenshot-like visual regions"},
            output_schema={"trace_ref": "visualtext package/report refs", "abstained": "bool"},
            dependencies=[],
            package_refs=["gl.desktoptext14.long_screenshot_dryrun.v14"],
            evidence_refs=[
                "experiments/visualtext5_screenshot_like_ui_dryrun/APV21_VisualText5_screenshot_like_ui_dryrun.md",
            ],
            allowed_tools=["prior GL visualtext process package"],
            forbidden_tools=["real OCR claim", "semantic sensor injection claim", "live LLM"],
            allowed_claims=["GL can reference prior screenshot-like visual reading dry-run traces."],
            forbidden_claims=["real open-world OCR is solved"],
            teacher_off_boundary="References prior synthetic/screenshot-like package evidence only.",
            abstain_policy="abstain when asked for real screen OCR without sensor adapter",
        )
    )
