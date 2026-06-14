from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from .dashboard_contract import build_dashboard_data_contract
from .event_bus import GLProductEventBus
from .game_design_config import build_default_game_design_config
from .progression_system import build_default_progression_config, preview_progression
from .storage_layout import build_default_storage_layout
from .ui_flow_contract import build_default_ui_flow_contract


class GLProductKernelGame:
    """GL-ProductKernel-3 local game/product skeleton demo."""

    def run_demo(self, output_dir: Path | None = None) -> dict[str, Any]:
        event_log_path = output_dir / "gl_productkernel3_game_event_log_20260604.jsonl" if output_dir is not None else None
        if event_log_path is not None and event_log_path.exists():
            event_log_path.unlink()
        event_bus = GLProductEventBus(event_log_path)
        game_config = build_default_game_design_config()
        progression = build_default_progression_config()
        ui_flow = build_default_ui_flow_contract()
        storage = build_default_storage_layout()
        dashboard = build_dashboard_data_contract()
        demo_progress = preview_progression(150)

        for event_type, payload in [
            ("game_design_config_loaded", {"loop_count": len(game_config["loops"]), "track_count": len(game_config["reward_tracks"])}),
            ("progression_config_loaded", progression["summary"]),
            ("ui_flow_contract_loaded", ui_flow["summary"]),
            ("storage_layout_loaded", storage["summary"]),
            ("dashboard_contract_loaded", dashboard["summary"]),
        ]:
            event_bus.emit(
                event_type=event_type,
                actor="GL-ProductKernel-3",
                payload=payload,
                boundary_flags={"live_llm": False, "live_desktop_control": False, "ui_implemented": False},
            )

        payload = {
            "schema_id": "gl_productkernel3_game_demo_result/v0",
            "route": "GL_TaskBuilder",
            "runtime_name": "GL-ProductKernel-3",
            "game_design_config": game_config,
            "progression_config": progression,
            "demo_progression_preview": demo_progress,
            "ui_flow_contract": ui_flow,
            "storage_layout": storage,
            "dashboard_contract": dashboard,
            "event_summary": event_bus.summary(),
            "summary": {
                "loop_count": len(game_config["loops"]),
                "reward_track_count": len(game_config["reward_tracks"]),
                "milestone_count": progression["summary"]["milestone_count"],
                "ui_step_count": ui_flow["summary"]["step_count"],
                "storage_path_count": storage["summary"]["path_count"],
                "dashboard_panel_count": dashboard["summary"]["panel_count"],
                "demo_progress_level": demo_progress["level"],
                "event_count": event_bus.summary()["event_count"],
                "used_live_llm": False,
                "used_live_desktop_control": False,
                "implemented_ui": False,
            },
            "allowed_claims": [
                "GL has a local product skeleton for game loops, progression, UI flow, storage, and dashboard data.",
                "The skeleton can guide the future StrongestNurturingSystem project implementation.",
            ],
            "forbidden_claims": [
                "GL-ProductKernel-3 is not a finished game UI.",
                "GL-ProductKernel-3 is not live LLM integration.",
                "GL-ProductKernel-3 is not live desktop control.",
            ],
        }
        if output_dir is not None:
            self._write_outputs(output_dir, payload)
        return payload

    def _write_outputs(self, output_dir: Path, payload: dict[str, Any]) -> None:
        output_dir.mkdir(parents=True, exist_ok=True)
        paths = {
            "json": output_dir / "gl_productkernel3_game_demo_20260604.json",
            "markdown": output_dir / "GL_ProductKernel3_GameDemo_20260604.md",
            "game_design_config": output_dir / "gl_productkernel3_game_design_config_20260604.json",
            "ui_flow_contract": output_dir / "gl_productkernel3_ui_flow_contract_20260604.json",
            "storage_layout": output_dir / "gl_productkernel3_storage_layout_20260604.json",
            "dashboard_contract": output_dir / "gl_productkernel3_dashboard_contract_20260604.json",
        }
        paths["game_design_config"].write_text(json.dumps(payload["game_design_config"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["ui_flow_contract"].write_text(json.dumps(payload["ui_flow_contract"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["storage_layout"].write_text(json.dumps(payload["storage_layout"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["dashboard_contract"].write_text(json.dumps(payload["dashboard_contract"], ensure_ascii=False, indent=2), encoding="utf-8")
        paths["markdown"].write_text(_render_game_demo_markdown(payload), encoding="utf-8")
        output_paths = {key: str(path) for key, path in paths.items()}
        output_paths["event_log"] = str(output_dir / "gl_productkernel3_game_event_log_20260604.jsonl")
        payload["output_paths"] = output_paths
        paths["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def run_gl_productkernel3_game_demo(output_dir: Path | None = None) -> dict[str, Any]:
    return GLProductKernelGame().run_demo(output_dir=output_dir)


def _render_game_demo_markdown(payload: dict[str, Any]) -> str:
    lines = [
        "# GL-ProductKernel-3 Game/Product Skeleton Demo",
        "",
        "Route: GL_TaskBuilder",
        "",
        "This is a local product/game skeleton contract for the future StrongestNurturingSystem project. It does not implement UI or call live integrations.",
        "",
        "## Summary",
        "",
    ]
    for key, value in payload["summary"].items():
        lines.append(f"- {key}: {value}")
    lines.extend(
        [
            "",
            "## What This Gives The Future Project",
            "",
            "- game loops and reward tracks",
            "- progression milestones",
            "- onboarding and panel flow contract",
            "- local storage layout",
            "- audit dashboard data panels",
            "",
            "## Boundary",
            "",
            "- not final UI",
            "- not live LLM integration",
            "- not live desktop control",
        ]
    )
    return "\n".join(lines) + "\n"

