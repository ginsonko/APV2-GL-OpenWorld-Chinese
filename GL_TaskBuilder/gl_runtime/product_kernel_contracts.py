from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .ap_runtime_contract import APObservationPacket, APTickRunRequest, DeterministicAPRuntimeContractDemo
from .asset_pack_contract import build_default_asset_pack_manifest
from .event_bus import GLProductEventBus
from .fairy_gate_contract import DeterministicFairyGateContractDemo, FairyGateRequest
from .permission_model import GLPermissionModel


class GLProductKernelContracts:
    """GL-ProductKernel-1 contract bundle for future product adapters."""

    def run_demo(self, output_dir: Path | None = None) -> dict[str, Any]:
        event_log_path = output_dir / "gl_productkernel1_event_log_20260604.jsonl" if output_dir is not None else None
        if event_log_path is not None and event_log_path.exists():
            event_log_path.unlink()
        event_bus = GLProductEventBus(event_log_path)
        permission_model = GLPermissionModel()
        asset_pack = build_default_asset_pack_manifest()

        observation = APObservationPacket(
            observation_id="obs.demo.math_request",
            source="user_text",
            text="please help with a small add math task",
            numeric_features={"text_length": 39.0},
            context_refs=["quest.skill_inventory.inspect"],
        )
        ap_request = APTickRunRequest(
            request_id="apreq.demo.001",
            max_ticks=12,
            observation=observation,
            imported_skill_ids=["action::skill.math.vertical_add.v1"],
        )
        ap_result = DeterministicAPRuntimeContractDemo().run(ap_request)
        fairy_request = FairyGateRequest(
            request_id="fairyreq.demo.001",
            user_text=observation.text,
            ap_commit=ap_result["commit"],
            policy_context={"live_llm_enabled": False, "persona": "Fairy contract demo"},
        )
        fairy_decision = DeterministicFairyGateContractDemo().decide(fairy_request)
        permission_checks = [
            permission_model.check_request("live_llm", "fairy_gate", user_confirmed=False),
            permission_model.check_request("live_desktop_control", "global_desktop", user_confirmed=True),
            permission_model.check_request("file_observation", "user_selected_text_file", user_confirmed=True),
        ]
        event_bus.emit(
            event_type="ap_runtime_contract_checked",
            actor="GL-ProductKernel-1",
            payload={"request_id": ap_request.request_id, "commit": ap_result["commit"]},
            boundary_flags={"used_real_ap_runtime": False, "live_llm": False},
        )
        event_bus.emit(
            event_type="fairy_gate_contract_checked",
            actor="GL-ProductKernel-1",
            payload={"decision_type": fairy_decision["decision_type"], "allowed_action_id": fairy_decision["allowed_action_id"]},
            boundary_flags={"live_llm": False, "fairy_generated": fairy_decision["fairy_generated"]},
        )
        event_bus.emit(
            event_type="permission_policy_checked",
            actor="GL-ProductKernel-1",
            payload={"checks": permission_checks},
            boundary_flags={"live_desktop_control": False, "permission_enforced": True},
        )
        event_bus.emit(
            event_type="asset_pack_contract_loaded",
            actor="GL-ProductKernel-1",
            payload={"pack_id": asset_pack["pack_id"], "animation_count": asset_pack["summary"]["animation_count"]},
            boundary_flags={"live_image_generation": False},
        )
        payload = {
            "schema_id": "gl_productkernel1_contract_demo_result/v0",
            "route": "GL_TaskBuilder",
            "runtime_name": "GL-ProductKernel-1",
            "ap_runtime_contract": ap_result,
            "fairy_gate_contract": fairy_decision,
            "permission_policy": permission_model.export_policy(),
            "permission_checks": permission_checks,
            "asset_pack_manifest": asset_pack,
            "event_summary": event_bus.summary(),
            "summary": {
                "event_count": event_bus.summary()["event_count"],
                "ap_contract_commit_needs_fairy_help": ap_result["commit"]["needs_fairy_help"],
                "fairy_decision_type": fairy_decision["decision_type"],
                "permission_check_count": len(permission_checks),
                "denied_permission_count": sum(1 for row in permission_checks if not row["allowed"]),
                "asset_animation_count": asset_pack["summary"]["animation_count"],
                "used_real_ap_runtime": False,
                "used_live_llm": False,
                "used_live_desktop_control": False,
                "used_live_image_generation": False,
            },
            "allowed_claims": [
                "GL has local adapter contracts for AP runtime, Fairy gate, permissions, and asset packs.",
                "The contracts can be tested before live AP, LLM, desktop control, or image-generation providers are wired.",
            ],
            "forbidden_claims": [
                "GL-ProductKernel-1 is not real AP runtime execution.",
                "GL-ProductKernel-1 is not live LLM integration.",
                "GL-ProductKernel-1 is not live desktop control.",
                "GL-ProductKernel-1 is not live image generation.",
            ],
        }
        if output_dir is not None:
            self._write_outputs(output_dir, payload)
        return payload

    def _write_outputs(self, output_dir: Path, payload: dict[str, Any]) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        paths = {
            "json": output_dir / "gl_productkernel1_contract_demo_20260604.json",
            "markdown": output_dir / "GL_ProductKernel1_ContractDemo_20260604.md",
            "permission_policy": output_dir / "gl_productkernel1_permission_policy_20260604.json",
            "asset_pack_manifest": output_dir / "gl_productkernel1_asset_pack_manifest_20260604.json",
        }
        paths["permission_policy"].write_text(json.dumps(payload["permission_policy"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["asset_pack_manifest"].write_text(json.dumps(payload["asset_pack_manifest"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["markdown"].write_text(_render_contract_demo_markdown(payload), encoding="utf-8")
        output_paths = {key: str(path) for key, path in paths.items()}
        output_paths["event_log"] = str(output_dir / "gl_productkernel1_event_log_20260604.jsonl")
        payload["output_paths"] = output_paths
        paths["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_gl_productkernel1_contract_demo(output_dir: Path | None = None) -> dict[str, Any]:
    return GLProductKernelContracts().run_demo(output_dir=output_dir)


def _render_contract_demo_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# GL-ProductKernel-1 Contract Demo",
        "",
        "Route: GL_TaskBuilder",
        "",
        "This is a local contract demo for future AP/Fairy/permission/asset adapters. It does not run live AP, live LLM, live desktop control, or live image generation.",
        "",
        "## Summary",
        "",
    ]
    for key, value in payload["summary"].items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "## Contracts",
            "",
            "- AP runtime contract: observation packet -> tick run request -> AP commit packet",
            "- Fairy gate contract: AP commit -> allow/teach/observe decision",
            "- Permission model: disabled-by-default safety checks",
            "- Asset pack contract: default pixel egg animation manifest",
            "",
            "## Boundary",
            "",
            "- not real AP runtime execution",
            "- not live LLM integration",
            "- not live desktop control",
            "- not live image generation",
        ]
    )
    return "\n".join(lines) + "\n"

