from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .asset_catalog import GLAssetCatalog
from .event_bus import GLProductEventBus
from .permission_model import GLPermissionModel


class GLProductKernelAssets:
    """GL-ProductKernel-2 local asset catalog and evolution-request demo."""

    def run_demo(self, output_dir: Path | None = None) -> dict[str, Any]:
        event_log_path = output_dir / "gl_productkernel2_asset_event_log_20260604.jsonl" if output_dir is not None else None
        if event_log_path is not None and event_log_path.exists():
            event_log_path.unlink()
        event_bus = GLProductEventBus(event_log_path)
        catalog = GLAssetCatalog()
        catalog_payload = catalog.export_catalog()
        hatch_result = catalog.hatch("demo-user:pet-egg:20260604")
        selected_id = hatch_result["selected_archetype"]["archetype_id"]
        generation_request = catalog.build_generation_request(
            request_id="assetgen.demo.flower_hat.001",
            selected_archetype_id=selected_id,
            change_intent="add a tiny flower hairpin or flower accessory",
            user_hint="the user gave the pet a small flower",
        )
        permission_decision = GLPermissionModel().check_request(
            generation_request["requires_permission_id"],
            "pet_asset_generation",
            user_confirmed=False,
        )
        event_bus.emit(
            event_type="asset_catalog_loaded",
            actor="GL-ProductKernel-2",
            payload={"catalog_id": catalog_payload["catalog_id"], "archetype_count": catalog_payload["summary"]["archetype_count"]},
            boundary_flags={"live_image_generation": False},
        )
        event_bus.emit(
            event_type="asset_hatch_selected",
            actor="GL-ProductKernel-2",
            payload=hatch_result,
            boundary_flags={"live_image_generation": False, "random_source": "deterministic_seed"},
        )
        event_bus.emit(
            event_type="asset_generation_request_built",
            actor="GL-ProductKernel-2",
            payload={"request_id": generation_request["request_id"], "selected_archetype_id": selected_id, "provider_enabled": False},
            boundary_flags={"live_image_generation": False, "requires_permission": True},
        )
        event_bus.emit(
            event_type="asset_generation_permission_checked",
            actor="GL-ProductKernel-2",
            payload=permission_decision,
            boundary_flags={"live_image_generation": False, "permission_enforced": True},
        )
        payload = {
            "schema_id": "gl_productkernel2_asset_demo_result/v0",
            "route": "GL_TaskBuilder",
            "runtime_name": "GL-ProductKernel-2",
            "asset_catalog": catalog_payload,
            "hatch_result": hatch_result,
            "generation_request": generation_request,
            "permission_decision": permission_decision,
            "event_summary": event_bus.summary(),
            "summary": {
                "archetype_count": catalog_payload["summary"]["archetype_count"],
                "category_count": catalog_payload["summary"]["category_count"],
                "total_weight": catalog_payload["summary"]["total_weight"],
                "selected_archetype_id": selected_id,
                "selected_category": hatch_result["selected_archetype"]["category"],
                "selected_rarity": hatch_result["selected_archetype"]["rarity"],
                "shared_action_animation_count": len(catalog_payload["shared_action_module"]["animations"]),
                "generation_request_built": True,
                "image_generation_permission_allowed": permission_decision["allowed"],
                "used_live_image_generation": False,
                "event_count": event_bus.summary()["event_count"],
            },
            "allowed_claims": [
                "GL has a local default asset catalog with rarity-weighted archetypes.",
                "All archetypes share one action module contract.",
                "GL can build an image2-compatible generation request without calling live image generation.",
            ],
            "forbidden_claims": [
                "GL-ProductKernel-2 is not live image generation.",
                "GL-ProductKernel-2 is not final asset art.",
                "GL-ProductKernel-2 is not visual perception proof.",
            ],
        }
        if output_dir is not None:
            self._write_outputs(output_dir, payload)
        return payload

    def _write_outputs(self, output_dir: Path, payload: dict[str, Any]) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        paths = {
            "json": output_dir / "gl_productkernel2_asset_demo_20260604.json",
            "markdown": output_dir / "GL_ProductKernel2_AssetDemo_20260604.md",
            "asset_catalog": output_dir / "gl_productkernel2_asset_catalog_20260604.json",
            "generation_request": output_dir / "gl_productkernel2_generation_request_20260604.json",
        }
        paths["asset_catalog"].write_text(json.dumps(payload["asset_catalog"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["generation_request"].write_text(json.dumps(payload["generation_request"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["markdown"].write_text(_render_asset_demo_markdown(payload), encoding="utf-8")
        output_paths = {key: str(path) for key, path in paths.items()}
        output_paths["event_log"] = str(output_dir / "gl_productkernel2_asset_event_log_20260604.jsonl")
        payload["output_paths"] = output_paths
        paths["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_gl_productkernel2_asset_demo(output_dir: Path | None = None) -> dict[str, Any]:
    return GLProductKernelAssets().run_demo(output_dir=output_dir)


def _render_asset_demo_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    selected = payload["hatch_result"]["selected_archetype"]
    lines = [
        "# GL-ProductKernel-2 Asset Demo",
        "",
        "Route: GL_TaskBuilder",
        "",
        "This is a local default asset catalog and image-generation request contract demo. It does not call live image generation.",
        "",
        "## Summary",
        "",
    ]
    for key, value in summary.items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "## Selected Hatch Archetype",
            "",
            f"- id: {selected['archetype_id']}",
            f"- category: {selected['category']}",
            f"- rarity: {selected['rarity']}",
            f"- action_module_id: {selected['action_module_id']}",
            "",
            "## Boundary",
            "",
            "- not live image generation",
            "- not final asset art",
            "- generation request requires image_generation permission",
        ]
    )
    return "\n".join(lines) + "\n"

