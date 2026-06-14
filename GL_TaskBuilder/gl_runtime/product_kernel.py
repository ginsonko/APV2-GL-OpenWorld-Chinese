from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .action_registry import GLActionRegistry, build_default_action_registry
from .audit_snapshot import build_product_audit_snapshot
from .event_bus import GLProductEventBus
from .pet_state import GLPetState
from .product_manifest import build_default_product_manifest
from .quest_engine import GLQuestEngine
from .skill_inventory import GLSkillInventory


class GLProductKernel:
    """Local product-state kernel for the future desktop-pet project."""

    def __init__(self, registry: GLActionRegistry | None = None) -> None:
        self.registry = registry or build_default_action_registry()

    def run_demo(self, output_dir: Path | None = None) -> dict[str, Any]:
        event_log_path = output_dir / "gl_productkernel0_event_log_20260603.jsonl" if output_dir is not None else None
        if event_log_path is not None and event_log_path.exists():
            event_log_path.unlink()
        event_bus = GLProductEventBus(event_log_path)
        pet_state = GLPetState()
        quest_engine = GLQuestEngine()
        product_manifest = build_default_product_manifest(self.registry)
        skill_inventory = GLSkillInventory(self.registry).export_inventory()

        event_bus.emit(
            event_type="product_manifest_loaded",
            actor="GL-ProductKernel-0",
            payload={"product_id": product_manifest["product_id"], "display_name": product_manifest["display_name"]},
            boundary_flags={"live_llm": False, "live_desktop_control": False},
        )
        event_bus.emit(
            event_type="pet_state_created",
            actor="GL-ProductKernel-0",
            payload={"pet_id": pet_state.pet_id, "stage": pet_state.stage},
            boundary_flags={"live_llm": False, "live_desktop_control": False},
        )
        event_bus.emit(
            event_type="skill_inventory_loaded",
            actor="GL-ProductKernel-0",
            payload={"skill_count": skill_inventory["skill_count"], "summary": skill_inventory["summary"]},
            boundary_flags={"live_llm": False, "live_desktop_control": False},
        )

        completions = [
            quest_engine.complete(quest_id="quest.system.bind_confirm", pet_state=pet_state, event_bus=event_bus),
            quest_engine.complete(quest_id="quest.pet.name", pet_state=pet_state, event_bus=event_bus, payload={"name": "阿愿"}),
            quest_engine.complete(
                quest_id="quest.pet.wish_seed",
                pet_state=pet_state,
                event_bus=event_bus,
                payload={"wish": "成为温柔、可靠、会主动学习的小伙伴"},
            ),
            quest_engine.complete(quest_id="quest.skill_inventory.inspect", pet_state=pet_state, event_bus=event_bus),
        ]
        audit_snapshot = build_product_audit_snapshot(
            product_manifest=product_manifest,
            pet_state=pet_state,
            event_bus=event_bus,
            skill_inventory=skill_inventory,
        )
        payload = {
            "schema_id": "gl_productkernel0_demo_result/v0",
            "route": "GL_TaskBuilder",
            "runtime_name": "GL-ProductKernel-0",
            "product_manifest": product_manifest,
            "pet_state": pet_state.as_dict(),
            "quest_completions": completions,
            "skill_inventory": skill_inventory,
            "event_summary": event_bus.summary(),
            "audit_snapshot": audit_snapshot,
            "summary": {
                "completed_quest_count": len(pet_state.completed_quest_ids),
                "event_count": event_bus.summary()["event_count"],
                "imported_skill_count": len(pet_state.imported_skill_ids),
                "skill_inventory_count": skill_inventory["skill_count"],
                "pet_level": pet_state.level,
                "pet_stage": pet_state.stage,
                "live_llm_used": False,
                "live_desktop_control_used": False,
                "external_solver_used": False,
            },
            "allowed_claims": [
                "GL has a local product kernel for starter quests, pet state, skill inventory, events, and audit snapshots.",
                "The product kernel can be used as the local foundation before creating the desktop-pet project folder.",
            ],
            "forbidden_claims": [
                "GL-ProductKernel-0 is not AP-Core proof.",
                "GL-ProductKernel-0 is not live LLM integration.",
                "GL-ProductKernel-0 is not live desktop control.",
            ],
        }
        if output_dir is not None:
            self._write_outputs(output_dir, payload)
        return payload

    def _write_outputs(self, output_dir: Path, payload: dict[str, Any]) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        paths = {
            "json": output_dir / "gl_productkernel0_demo_20260603.json",
            "markdown": output_dir / "GL_ProductKernel0_Demo_20260603.md",
            "product_manifest": output_dir / "gl_productkernel0_product_manifest_20260603.json",
            "skill_inventory": output_dir / "gl_productkernel0_skill_inventory_20260603.json",
            "audit_snapshot": output_dir / "gl_productkernel0_audit_snapshot_20260603.json",
        }
        paths["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
        paths["product_manifest"].write_text(json.dumps(payload["product_manifest"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["skill_inventory"].write_text(json.dumps(payload["skill_inventory"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["audit_snapshot"].write_text(json.dumps(payload["audit_snapshot"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["markdown"].write_text(_render_product_kernel_markdown(payload), encoding="utf-8")
        output_paths = {key: str(path) for key, path in paths.items()}
        output_paths["event_log"] = str(output_dir / "gl_productkernel0_event_log_20260603.jsonl")
        payload["output_paths"] = output_paths
        paths["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_gl_productkernel0_demo(output_dir: Path | None = None) -> dict[str, Any]:
    return GLProductKernel().run_demo(output_dir=output_dir)


def _render_product_kernel_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    pet = payload["pet_state"]
    lines = [
        "# GL-ProductKernel-0 Demo",
        "",
        "路线: GL_TaskBuilder",
        "",
        "这是未来 `<最强养成系统>` 桌宠项目的本地产品内核演示，不是 AP-Core 纯能力证明，不调用 live LLM，不控制真实桌面。",
        "",
        "## Summary",
        "",
    ]
    for key, value in summary.items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "## Pet State",
            "",
            f"- name: {pet['display_name']}",
            f"- stage: {pet['stage']}",
            f"- level: {pet['level']}",
            f"- growth: {pet['growth']}/{pet['next_level_growth']}",
            f"- imported_skill_count: {len(pet['imported_skill_ids'])}",
            "",
            "## Completed Quests",
            "",
        ]
    )
    for completion in payload["quest_completions"]:
        lines.append(f"- {completion['quest_id']}: +{completion['reward_growth']} growth")
    lines.extend(["", "## Imported Starter Skills", ""])
    for action_id in pet["imported_skill_ids"]:
        lines.append(f"- {action_id}")
    lines.extend(
        [
            "",
            "## Boundary",
            "",
            "- not AP-Core proof",
            "- not live LLM integration",
            "- not live desktop control",
            "- starter skills are imported as registry references, not executed in this demo",
        ]
    )
    return "\n".join(lines) + "\n"

