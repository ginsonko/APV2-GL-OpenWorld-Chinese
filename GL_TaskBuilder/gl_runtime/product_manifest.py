from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from .action_registry import GLActionRegistry


def build_default_product_manifest(registry: GLActionRegistry) -> dict[str, Any]:
    """Build the local product manifest for the future desktop-pet project."""

    actions = registry.list_actions()
    return {
        "schema_id": "gl_product_manifest/v0",
        "created_at": datetime.now(timezone.utc).isoformat(),
        "route": "GL_TaskBuilder",
        "product_id": "strongest_nurturing_system",
        "display_name": "<最强养成系统>",
        "recommended_project_dir": "StrongestNurturingSystem",
        "status": "pre_ui_product_kernel",
        "summary": {
            "registered_action_count": len(actions),
            "ap_core_skill_count": sum(1 for action in actions if action.action_kind == "ap_core_learned_skill"),
            "gl_package_action_count": sum(1 for action in actions if action.action_kind == "gl_skill_package"),
            "live_llm_enabled": False,
            "live_desktop_control_enabled": False,
            "external_image_generation_enabled": False,
            "tts_asr_enabled": False,
        },
        "modules": [
            {
                "module_id": "product_manifest",
                "purpose": "declare product route, allowed dependencies, permissions, and boundary claims",
                "status": "implemented_local_schema",
            },
            {
                "module_id": "event_bus",
                "purpose": "append local product events so later UI/AP/Fairy activity can be replayed",
                "status": "implemented_local_jsonl",
            },
            {
                "module_id": "quest_engine",
                "purpose": "model starter tasks, rewards, and completion records",
                "status": "implemented_local_demo",
            },
            {
                "module_id": "pet_state",
                "purpose": "store egg/pet name, wish, growth, level, and imported skill ids",
                "status": "implemented_local_demo",
            },
            {
                "module_id": "skill_inventory",
                "purpose": "turn GL action registry entries into readable desktop-pet skill inventory rows",
                "status": "implemented_local_demo",
            },
            {
                "module_id": "audit_snapshot",
                "purpose": "produce a reviewer-friendly snapshot of events, quests, pet state, skills, and boundaries",
                "status": "implemented_local_demo",
            },
            {
                "module_id": "ap_runtime_contract",
                "purpose": "define observation, tick request, and AP commit packets before wiring real AP ticks",
                "status": "implemented_contract_demo",
            },
            {
                "module_id": "fairy_gate_contract",
                "purpose": "define AP commit to Fairy decision protocol before live LLM integration",
                "status": "implemented_contract_demo",
            },
            {
                "module_id": "permission_model",
                "purpose": "keep live LLM, desktop control, file observation, image generation, voice IO, and plugin hotload disabled by default",
                "status": "implemented_contract_demo",
            },
            {
                "module_id": "asset_pack_contract",
                "purpose": "define default pixel asset manifest and generated-asset replacement boundary",
                "status": "implemented_contract_demo",
            },
        ],
        "permissions": {
            "live_llm": "disabled",
            "live_desktop_control": "disabled",
            "file_observation": "disabled",
            "microphone": "disabled",
            "tts": "disabled",
            "image_generation": "disabled",
            "plugin_hotload": "disabled",
        },
        "allowed_claims": [
            "GL-ProductKernel-0 can run a local product-state loop for the future desktop-pet project.",
            "GL-ProductKernel-0 can record replayable events, starter quests, pet growth, skill inventory, and audit snapshots.",
            "GL-ProductKernel-0 can display which skills come from AP-Core learned entries and which come from GL engineering packages.",
        ],
        "forbidden_claims": [
            "not AP-Core proof",
            "not pure AP proof",
            "not live desktop pet integration",
            "not live LLM integration",
            "not live desktop control",
            "not open-world perception proof",
        ],
        "next_required_before_product_project": [
            "wire this kernel to a UI shell",
            "replace deterministic AP contract demo with a real AP runtime adapter",
            "replace deterministic Fairy gate demo with provider-backed LLM adapter after consent",
            "implement permission prompts and safe desktop whitelist",
            "add real asset files that conform to the asset pack contract",
        ],
    }
