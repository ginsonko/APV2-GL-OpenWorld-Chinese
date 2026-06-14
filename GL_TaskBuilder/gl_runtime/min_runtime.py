from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from .action_registry import GLActionRegistry, build_default_action_registry
from .boundary_linter import GLBoundaryLinter, write_lint_report
from .dependency_resolver import GLDependencyResolver
from .manifest_tools import diff_manifests, save_manifest_snapshot, write_changelog
from .orchestrator import GLLocalOrchestrator, OrchestrationStep


ROOT = Path(__file__).resolve().parents[1]


class GLMinRuntime:
    """Small local runtime that turns GL from loose scripts into callable actions."""

    def __init__(self, registry: GLActionRegistry | None = None) -> None:
        self.registry = registry or build_default_action_registry()

    def run_health_check(self, output_dir: Path | None = None) -> dict[str, Any]:
        resolver = GLDependencyResolver(self.registry)
        manifest = self.registry.export_manifest()
        dependency_audit = resolver.audit().as_dict()
        payload = {
            "schema_id": "gl_minruntime_health_check/v1",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "route": "GL_TaskBuilder",
            "runtime_name": "GL-MinRuntime-1",
            "manifest": manifest,
            "dependency_audit": dependency_audit,
            "summary": {
                "action_count": manifest["action_count"],
                "package_count": manifest["package_count"],
                "dependency_audit_passed": dependency_audit["passed"],
                "missing_dependency_count": len(dependency_audit["missing_dependencies"]),
                "external_dependency_count": len(dependency_audit["external_dependencies"]),
                "cycle_count": len(dependency_audit["cycle_paths"]),
            },
            "not_claiming": [
                "not AP-Core proof",
                "not live desktop control",
                "not live LLM integration",
                "not hidden solver execution",
            ],
        }
        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            manifest_path = output_dir / "gl_action_registry_manifest_20260603.json"
            health_path = output_dir / "gl_minruntime_health_check_20260603.json"
            manifest_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
            health_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            payload["output_paths"] = {"manifest": str(manifest_path), "health_check": str(health_path)}
        return payload

    def run_demo_task(self) -> dict[str, Any]:
        dependency_audit = GLDependencyResolver(self.registry).audit().as_dict()
        calls = [
            self.registry.execute(
                "action::skill.math.vertical_add.v1",
                {"left": 248, "right": 137, "request": "metadata trace for bounded vertical addition reuse"},
                trace_mode="compressed",
            ),
            self.registry.execute(
                "action::gl.math.strict_vertical_word_problem.trace.v0",
                {"task": "reference prior strict vertical word-problem process package"},
                trace_mode="transparent",
            ),
            self.registry.execute(
                "action::gl.desktop.screenshot_dryrun.select_safe_action.v0",
                {"scene_family": "settings_dialog", "intent": "choose safe non-destructive dry-run action"},
                trace_mode="transparent",
            ),
        ]
        return {
            "schema_id": "gl_minruntime_demo_result/v0",
            "created_at": datetime.now(timezone.utc).isoformat(),
            "route": "GL_TaskBuilder",
            "runtime_name": "GL-MinRuntime-0",
            "not_ap_core_proof": True,
            "task": "Load local action registry, call one AP-Core learned math skill, one GL math package, and one GL desktop dry-run package.",
            "registry_manifest": self.registry.export_manifest(),
            "dependency_audit": dependency_audit,
            "calls": calls,
            "summary": {
                "action_count": len(self.registry.list_actions()),
                "call_count": len(calls),
                "all_calls_declared_no_external_solver": all(not call["used_external_solver"] for call in calls),
                "all_calls_declared_no_live_llm": all(not call["used_live_llm"] for call in calls),
                "all_calls_declared_no_live_desktop_control": all(not call["used_live_desktop_control"] for call in calls),
                "abstain_count": sum(1 for call in calls if call["abstained"]),
                "package_ref_count": sum(len(call["package_refs"]) for call in calls),
            },
            "allowed_claims": [
                "GL has a local action registry that can load AP-Core learned skills and GL skill packages.",
                "GL-MinRuntime-0 can produce auditable call traces with dependencies, package hashes, and boundary claims.",
                "The demo performs metadata/package invocation only, without live LLM, live desktop control, or hidden solver execution.",
            ],
            "forbidden_claims": [
                "GL-MinRuntime-0 proves pure AP-Core ability.",
                "GL-MinRuntime-0 solves real desktop control.",
                "GL-MinRuntime-0 performs fresh mathematical solving.",
            ],
        }

    def run_orchestration_demo(self) -> dict[str, Any]:
        orchestrator = GLLocalOrchestrator(self.registry)
        return orchestrator.run_plan(
            plan_id="gl_minruntime2_local_math_and_desktop_package_plan",
            steps=[
                OrchestrationStep(
                    step_id="math_foundation_ref",
                    action_id="action::skill.math.vertical_add.v1",
                    payload={"left": 248, "right": 137, "request": "foundation evidence reference"},
                    trace_mode="compressed",
                ),
                OrchestrationStep(
                    step_id="math_process_package_ref",
                    action_id="action::gl.math.strict_vertical_word_problem.trace.v0",
                    payload={"task": "reference strict vertical word-problem process package"},
                    trace_mode="transparent",
                ),
                OrchestrationStep(
                    step_id="desktop_dryrun_package_ref",
                    action_id="action::gl.desktop.screenshot_dryrun.select_safe_action.v0",
                    payload={"scene_family": "settings_dialog", "intent": "choose safe dry-run action"},
                    trace_mode="transparent",
                ),
            ],
        )

    def run_manifest_diff_demo(self, output_dir: Path | None = None) -> dict[str, Any]:
        current_manifest = self.registry.export_manifest()
        previous_manifest = {
            **current_manifest,
            "actions": [row for row in current_manifest["actions"] if row["action_id"] != "action::gl.desktop.screenshot_dryrun.select_safe_action.v0"],
            "packages": [row for row in current_manifest["packages"] if row["package_id"] != "gl.desktoptext14.long_screenshot_dryrun.v14"],
        }
        diff = diff_manifests(previous_manifest, current_manifest)
        payload = {
            "schema_id": "gl_minruntime_manifest_diff_demo/v0",
            "route": "GL_TaskBuilder",
            "runtime_name": "GL-MinRuntime-3",
            "diff": diff,
            "summary": diff["summary"],
            "not_claiming": ["manifest diff is a registry maintenance tool, not an AP capability proof"],
        }
        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            snapshot_path = output_dir / "gl_action_registry_manifest_snapshot_20260603.json"
            diff_path = output_dir / "gl_manifest_diff_demo_20260603.json"
            changelog_path = output_dir / "GL_ActionRegistry_Changelog_20260603.md"
            snapshot = save_manifest_snapshot(current_manifest, snapshot_path)
            diff_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
            changelog = write_changelog(diff, changelog_path)
            payload["output_paths"] = {"snapshot": snapshot["path"], "diff": str(diff_path), "changelog": changelog["path"]}
        return payload

    def run_boundary_lint(self, output_dir: Path | None = None) -> dict[str, Any]:
        report = GLBoundaryLinter().lint_default_scope()
        payload = {
            "schema_id": "gl_minruntime_boundary_lint_result/v0",
            "route": "GL_TaskBuilder",
            "runtime_name": "GL-MinRuntime-4",
            "lint_report": report,
            "summary": {
                "passed": report["passed"],
                "scanned_file_count": report["scanned_file_count"],
                "finding_count": report["finding_count"],
                "high_risk_count": report["high_risk_count"],
                "medium_note_count": report["medium_note_count"],
            },
            "not_claiming": ["boundary linter is a review aid, not an automatic semantic proof"],
        }
        if output_dir is not None:
            output_dir.mkdir(parents=True, exist_ok=True)
            report_path = output_dir / "gl_boundary_lint_report_20260603.json"
            write_result = write_lint_report(report, report_path)
            payload["output_paths"] = {"lint_report": write_result["path"]}
        return payload


def run_gl_minruntime0_demo(output_dir: Path | None = None) -> dict[str, Any]:
    runtime = GLMinRuntime()
    payload = runtime.run_demo_task()
    if output_dir is not None:
        output_dir.mkdir(parents=True, exist_ok=True)
        health = runtime.run_health_check(output_dir=output_dir)
        orchestration = runtime.run_orchestration_demo()
        manifest_diff = runtime.run_manifest_diff_demo(output_dir=output_dir)
        boundary_lint = runtime.run_boundary_lint(output_dir=output_dir)
        json_path = output_dir / "gl_minruntime0_demo_20260603.json"
        md_path = output_dir / "GL_MinRuntime0_Demo_20260603.md"
        orchestration_path = output_dir / "gl_minruntime2_orchestration_demo_20260603.json"
        json_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        orchestration_path.write_text(json.dumps(orchestration, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(_render_markdown(payload), encoding="utf-8")
        payload["health_check"] = health
        payload["orchestration_demo"] = orchestration
        payload["manifest_diff_demo"] = manifest_diff
        payload["boundary_lint"] = boundary_lint
        payload["output_paths"] = {"json": str(json_path), "markdown": str(md_path), "orchestration": str(orchestration_path)}
    return payload


def _render_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# GL-MinRuntime-0 Demo",
        "",
        "路线: GL_TaskBuilder",
        "",
        "这是本地 GL 基础设施演示, 不是 AP-Core 纯能力证明, 不调用 live LLM, 不控制真实桌面。",
        "",
        "## Summary",
        "",
    ]
    for key, value in payload["summary"].items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## Calls", ""])
    for call in payload["calls"]:
        lines.extend(
            [
                f"### {call['action_id']}",
                "",
                f"- kind: {call['action_kind']}",
                f"- abstained: {call['abstained']}",
                f"- used_external_solver: {call['used_external_solver']}",
                f"- used_live_llm: {call['used_live_llm']}",
                f"- used_live_desktop_control: {call['used_live_desktop_control']}",
                f"- dependencies: {', '.join(call['dependency_refs']) if call['dependency_refs'] else 'none'}",
                f"- evidence_refs: {', '.join(call['evidence_refs']) if call['evidence_refs'] else 'none'}",
                f"- execution_note: {call['execution_note']}",
                "",
            ]
        )
    return "\n".join(lines) + "\n"
