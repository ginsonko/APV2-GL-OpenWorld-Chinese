from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


CANVAS_BOUNDARY_FLAGS = {
    "route": "GL_TaskBuilder",
    "live_ap_runtime": False,
    "live_llm": False,
    "live_desktop_control": False,
    "live_image_generation": False,
    "dry_run_only": True,
    "not_ap_core_proof": True,
}


@dataclass(frozen=True)
class CanvasActionSpec:
    action_id: str
    title: str
    input_schema: dict[str, Any]
    output_schema: dict[str, Any]
    reversible: bool
    risk_level: str = "low"
    live_effect: bool = False
    allowed_claims: list[str] = field(default_factory=list)
    forbidden_claims: list[str] = field(default_factory=list)

    def as_dict(self) -> dict[str, Any]:
        return {
            "action_id": self.action_id,
            "title": self.title,
            "input_schema": dict(self.input_schema),
            "output_schema": dict(self.output_schema),
            "reversible": self.reversible,
            "risk_level": self.risk_level,
            "live_effect": self.live_effect,
            "allowed_claims": list(self.allowed_claims),
            "forbidden_claims": list(self.forbidden_claims),
        }


def _schema(*fields: str) -> dict[str, Any]:
    return {"type": "object", "required": list(fields), "properties": {field: "number|string|object|array" for field in fields}}


CANVAS_ACTION_SPECS: tuple[CanvasActionSpec, ...] = (
    CanvasActionSpec("action::gl.canvas.create_board.v1", "create board", _schema("board_id", "width", "height"), _schema("board_state"), True),
    CanvasActionSpec("action::gl.canvas.set_background_solid.v1", "set solid background", _schema("board_id", "color"), _schema("board_state"), True),
    CanvasActionSpec("action::gl.canvas.import_background_image.v1", "import local background image", _schema("board_id", "source_ref"), _schema("board_state"), True, risk_level="medium"),
    CanvasActionSpec("action::gl.canvas.import_screenshot_draft.v1", "import user confirmed screenshot draft", _schema("board_id", "source_ref", "user_confirmed"), _schema("board_state"), True, risk_level="medium"),
    CanvasActionSpec("action::gl.canvas.draw_point.v1", "draw point", _schema("board_id", "layer_id", "geometry", "style"), _schema("stroke_ref"), True),
    CanvasActionSpec("action::gl.canvas.draw_line.v1", "draw line", _schema("board_id", "layer_id", "geometry", "style"), _schema("stroke_ref"), True),
    CanvasActionSpec("action::gl.canvas.draw_polyline.v1", "draw polyline", _schema("board_id", "layer_id", "geometry", "style"), _schema("stroke_ref"), True),
    CanvasActionSpec("action::gl.canvas.draw_circle.v1", "draw circle", _schema("board_id", "layer_id", "geometry", "style"), _schema("stroke_ref"), True),
    CanvasActionSpec("action::gl.canvas.draw_arc.v1", "draw arc", _schema("board_id", "layer_id", "geometry", "style"), _schema("stroke_ref"), True),
    CanvasActionSpec("action::gl.canvas.mark_angle.v1", "mark angle", _schema("board_id", "layer_id", "geometry", "style"), _schema("stroke_ref"), True),
    CanvasActionSpec("action::gl.canvas.draw_text_label.v1", "draw text label", _schema("board_id", "layer_id", "geometry", "text", "style"), _schema("stroke_ref"), True),
    CanvasActionSpec("action::gl.canvas.erase_region.v1", "erase region", _schema("board_id", "layer_id", "geometry"), _schema("erased_refs"), True),
    CanvasActionSpec("action::gl.canvas.undo.v1", "undo", _schema("board_id"), _schema("board_state"), True),
    CanvasActionSpec("action::gl.canvas.redo.v1", "redo", _schema("board_id"), _schema("board_state"), True),
    CanvasActionSpec("action::gl.canvas.export_observation.v1", "export rendered observation", _schema("board_id"), _schema("observation_packet"), False),
)

forbidden = [
    "CanvasSkill-0 proves AP-Core geometry.",
    "CanvasSkill-0 is live desktop control.",
    "CanvasSkill-0 uses live LLM or image generation.",
]
allowed = [
    "GL has a local structured canvas action contract.",
    "Canvas actions are reversible dry-run primitives suitable for future AP/GL integration.",
]
CANVAS_ACTION_SPECS = tuple(
    CanvasActionSpec(
        spec.action_id,
        spec.title,
        spec.input_schema,
        spec.output_schema,
        spec.reversible,
        spec.risk_level,
        spec.live_effect,
        allowed,
        forbidden,
    )
    for spec in CANVAS_ACTION_SPECS
)


def build_canvas_action_contract() -> dict[str, Any]:
    return {
        "schema_id": "gl_canvas_action_contract/v1",
        "route": "GL_TaskBuilder",
        "boundary_flags": dict(CANVAS_BOUNDARY_FLAGS),
        "action_count": len(CANVAS_ACTION_SPECS),
        "actions": [spec.as_dict() for spec in CANVAS_ACTION_SPECS],
        "required_runtime_properties": [
            "each action is structured",
            "drawing actions are reversible",
            "line drawing may be split across multiple ticks",
            "export_observation returns a rendered observation, not a hidden answer",
        ],
    }


def action_spec_map() -> dict[str, CanvasActionSpec]:
    return {spec.action_id: spec for spec in CANVAS_ACTION_SPECS}


def validate_canvas_action(action: dict[str, Any]) -> tuple[bool, str]:
    action_id = str(action.get("action_id") or "")
    specs = action_spec_map()
    if action_id not in specs:
        return False, f"unknown canvas action: {action_id}"
    if action.get("live_effect_executed") is True:
        return False, "CanvasSkill-0 dry-run action cannot mark live_effect_executed=true"
    if action_id.startswith("action::gl.canvas.draw") or action_id in {"action::gl.canvas.mark_angle.v1", "action::gl.canvas.erase_region.v1"}:
        if not action.get("board_id"):
            return False, "missing board_id"
        if not action.get("layer_id"):
            return False, "missing layer_id"
        if not isinstance(action.get("geometry"), dict):
            return False, "missing geometry object"
    return True, ""


def build_canvas_board_state(board_id: str, width: int, height: int, background_color: str = "#ffffff") -> dict[str, Any]:
    return {
        "schema_id": "gl_canvas_board_state/v1",
        "board_id": board_id,
        "width": int(width),
        "height": int(height),
        "background": {
            "kind": "solid",
            "color": background_color,
            "privacy_scope": "local_only",
        },
        "layers": [
            {"layer_id": "layer.background", "kind": "background", "locked": True, "visible": True},
            {"layer_id": "layer.ap_construction", "kind": "ap_drawing", "locked": False, "visible": True},
        ],
        "actions": [],
        "boundary_flags": dict(CANVAS_BOUNDARY_FLAGS),
    }

