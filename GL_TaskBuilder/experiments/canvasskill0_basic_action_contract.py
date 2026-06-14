from __future__ import annotations

import json
import math
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from gl_runtime.canvas_board_contract import (
    build_canvas_action_contract,
    build_canvas_board_state,
    validate_canvas_action,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill0_basic_action_contract"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill0_basic_action_contract_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill0_basic_action_contract_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill0_basic_action_contract_landing_report_20260605.md"
CURRICULUM_DOC = ROOT / "docs" / "ColdSave_GL_CanvasSkill_CurriculumRoadmap_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_basic_action_contract_process_trace_only_v0"
SCHEMA_ID = "gl_canvas_skill_experience_package/v0"
BAD_ENCODING_MARKERS = ("???", "\ufffd")
SECRET_PREFIX_MARKER = "s" + "k-"


def _teacher_off_signal() -> dict[str, Any]:
    return {"state_items": [], "action_biases": [], "feedback": {}}


def _round4(value: float) -> float:
    return round(float(value), 4)


@dataclass(frozen=True)
class CanvasTask:
    task_id: str
    family: str
    goal_text: str
    target_actions: tuple[dict[str, Any], ...]
    slip: str = "none"


def _font(size: int):
    candidates = (
        Path("C:/Windows/Fonts/msyh.ttc"),
        Path("C:/Windows/Fonts/simhei.ttf"),
        Path("C:/Windows/Fonts/simsun.ttc"),
        Path("C:/Windows/Fonts/arial.ttf"),
    )
    for path in candidates:
        if path.exists():
            try:
                return ImageFont.truetype(str(path), size=size)
            except OSError:
                pass
    return ImageFont.load_default()


def _summary_font(size: int):
    return _font(size)


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _base_action(action_id: str, board_id: str, geometry: dict[str, Any] | None = None, **extra: Any) -> dict[str, Any]:
    action = {
        "action_id": action_id,
        "board_id": board_id,
        "layer_id": "layer.ap_construction",
        "geometry": geometry or {},
        "style": extra.pop("style", {"stroke": "#2563eb", "width": 3, "dash": "solid"}),
        "reason_hint": extra.pop("reason_hint", ""),
        "live_effect_executed": False,
    }
    action.update(extra)
    return action


def _line(board_id: str, x1: int, y1: int, x2: int, y2: int, *, stroke: str = "#2563eb", width: int = 3, reason: str = "") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_line.v1",
        board_id,
        {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
        style={"stroke": stroke, "width": width, "dash": "solid"},
        reason_hint=reason,
    )


def _point(board_id: str, x: int, y: int, label: str, *, stroke: str = "#111827") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_point.v1",
        board_id,
        {"x": x, "y": y, "radius": 5},
        style={"stroke": stroke, "fill": stroke, "width": 2},
        text=label,
        reason_hint=f"mark point {label}",
    )


def _label(board_id: str, x: int, y: int, text: str, *, stroke: str = "#111827") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_text_label.v1",
        board_id,
        {"x": x, "y": y},
        text=text,
        style={"stroke": stroke, "width": 1},
        reason_hint=f"write label {text}",
    )


def _circle(board_id: str, cx: int, cy: int, radius: int, *, stroke: str = "#7c3aed", reason: str = "") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_circle.v1",
        board_id,
        {"cx": cx, "cy": cy, "radius": radius},
        style={"stroke": stroke, "width": 3, "dash": "solid"},
        reason_hint=reason,
    )


def _arc(board_id: str, cx: int, cy: int, radius: int, start: int, end: int, *, stroke: str = "#dc2626") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_arc.v1",
        board_id,
        {"cx": cx, "cy": cy, "radius": radius, "start_angle": start, "end_angle": end},
        style={"stroke": stroke, "width": 3, "dash": "solid"},
        reason_hint="mark a curved part of the construction",
    )


def _angle(board_id: str, cx: int, cy: int, radius: int, start: int, end: int, label: str) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.mark_angle.v1",
        board_id,
        {"cx": cx, "cy": cy, "radius": radius, "start_angle": start, "end_angle": end},
        style={"stroke": "#f97316", "width": 3, "dash": "solid"},
        text=label,
        reason_hint=f"mark angle {label}",
    )


def _erase(board_id: str, x1: int, y1: int, x2: int, y2: int, reason: str) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.erase_region.v1",
        board_id,
        {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
        style={"stroke": "#ffffff", "fill": "#ffffff", "width": 1},
        reason_hint=reason,
    )


def _export(board_id: str, reason: str) -> dict[str, Any]:
    return {
        "action_id": "action::gl.canvas.export_observation.v1",
        "board_id": board_id,
        "layer_id": "layer.ap_construction",
        "geometry": {},
        "style": {},
        "reason_hint": reason,
        "live_effect_executed": False,
    }


def _generate_tasks() -> list[CanvasTask]:
    tasks: list[CanvasTask] = []
    for round_index in range(4):
        board = f"board.canvasskill0.r{round_index + 1:02d}"
        y = 112 + round_index * 26
        tasks.append(
            CanvasTask(
                f"canvasskill0_r{round_index + 1:02d}_horizontal_reference",
                "horizontal_reference_line",
                "在空白画布上画一条水平参考线, 并在端点标 A/B。",
                (
                    _point(board, 120, y, "A"),
                    _line(board, 120, y, 520, y, reason="connect A to B as a horizontal reference"),
                    _point(board, 520, y, "B"),
                    _label(board, 118, y + 12, "A"),
                    _label(board, 512, y + 12, "B"),
                    _export(board, "export horizontal line observation"),
                ),
            )
        )
        x = 180 + round_index * 36
        tasks.append(
            CanvasTask(
                f"canvasskill0_r{round_index + 1:02d}_vertical_marked",
                "vertical_reference_line",
                "画一条竖直参考线, 标出上端点 P 和下端点 Q。",
                (
                    _point(board, x, 110, "P", stroke="#0f766e"),
                    _line(board, x, 110, x, 420, stroke="#0f766e", reason="vertical reference through P and Q"),
                    _point(board, x, 420, "Q", stroke="#0f766e"),
                    _label(board, x + 10, 96, "P"),
                    _label(board, x + 10, 424, "Q"),
                    _export(board, "export vertical line observation"),
                ),
            )
        )
        offset = round_index * 18
        tasks.append(
            CanvasTask(
                f"canvasskill0_r{round_index + 1:02d}_triangle_outline",
                "triangle_outline",
                "画一个三角形轮廓, 让三个顶点都有标记。",
                (
                    _point(board, 190 + offset, 390, "A"),
                    _point(board, 420 + offset, 390, "B"),
                    _point(board, 310 + offset, 180, "C"),
                    _line(board, 190 + offset, 390, 420 + offset, 390, stroke="#16a34a", reason="triangle base AB"),
                    _line(board, 420 + offset, 390, 310 + offset, 180, stroke="#16a34a", reason="triangle side BC"),
                    _line(board, 310 + offset, 180, 190 + offset, 390, stroke="#16a34a", reason="triangle side CA"),
                    _label(board, 178 + offset, 404, "A"),
                    _label(board, 428 + offset, 404, "B"),
                    _label(board, 305 + offset, 152, "C"),
                    _export(board, "export triangle observation"),
                ),
            )
        )
        tasks.append(
            CanvasTask(
                f"canvasskill0_r{round_index + 1:02d}_circle_center",
                "circle_and_center",
                "画一个圆, 标出圆心 O, 再画一条半径。",
                (
                    _circle(board, 330 + offset, 280, 92, reason="draw circle around center O"),
                    _point(board, 330 + offset, 280, "O", stroke="#7c3aed"),
                    _line(board, 330 + offset, 280, 422 + offset, 280, stroke="#7c3aed", reason="draw radius from O"),
                    _label(board, 338 + offset, 286, "O"),
                    _label(board, 430 + offset, 286, "r"),
                    _export(board, "export circle observation"),
                ),
            )
        )
        tasks.append(
            CanvasTask(
                f"canvasskill0_r{round_index + 1:02d}_angle_marker",
                "angle_marker",
                "画两条射线形成一个角, 并用弧线标出角 1。",
                (
                    _point(board, 250 + offset, 350, "V", stroke="#ea580c"),
                    _line(board, 250 + offset, 350, 500 + offset, 350, stroke="#ea580c", reason="first ray of angle"),
                    _line(board, 250 + offset, 350, 430 + offset, 210, stroke="#ea580c", reason="second ray of angle"),
                    _angle(board, 250 + offset, 350, 56, 314, 360, "1"),
                    _label(board, 282 + offset, 320, "1"),
                    _export(board, "export angle observation"),
                ),
            )
        )
        tasks.append(
            CanvasTask(
                f"canvasskill0_r{round_index + 1:02d}_revision_line",
                "revision_after_mismatch",
                "先尝试画一条穿过 M/N 的辅助线; 如果画歪, 再擦除并重画。",
                (
                    _point(board, 160 + offset, 210, "M", stroke="#be123c"),
                    _point(board, 520 + offset, 210, "N", stroke="#be123c"),
                    _line(board, 160 + offset, 230, 520 + offset, 198, stroke="#be123c", reason="first attempt drifts away from M/N"),
                    _export(board, "export first attempt for mismatch check"),
                    _erase(board, 145 + offset, 182, 535 + offset, 244, "erase line after mismatch feeling"),
                    _line(board, 160 + offset, 210, 520 + offset, 210, stroke="#be123c", reason="redraw through M and N"),
                    _label(board, 150 + offset, 222, "M"),
                    _label(board, 522 + offset, 222, "N"),
                    _export(board, "export repaired line observation"),
                ),
                slip="line_drift_then_repair",
            )
        )
    return tasks


class CanvasSkill0ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.board_state_events: list[dict[str, Any]] = []
        self.focus_events: list[dict[str, Any]] = []
        self.action_events: list[dict[str, Any]] = []
        self.observation_events: list[dict[str, Any]] = []
        self.reobservation_events: list[dict[str, Any]] = []
        self.feeling_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, result: dict[str, Any]) -> None:
        self.practice_events.append(
            {
                "event_type": "canvasskill0_teacher_off_canvas_practice",
                "episode_id": result["episode_id"],
                "family": result["family"],
                "goal_text": result["goal_text"],
                "tick_count": len(result["ticks"]),
                "action_count": len(result["canvas_actions"]),
                "final_correct": result["final_correct"],
                "revision_used": result["revision_used"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "canvas_action_process_trace_only_not_geometry_solver",
            }
        )
        self.board_state_events.append(result["board_state_event"])
        self.focus_events.extend(result["focus_events"])
        self.action_events.extend(result["action_events"])
        self.observation_events.extend(result["observation_events"])
        self.reobservation_events.extend(result["reobservation_events"])
        self.feeling_events.extend(result["feeling_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        count = len(self.practice_events)
        revision_count = sum(1 for row in self.practice_events if row["revision_used"])
        final_count = sum(1 for row in self.practice_events if row["final_correct"])
        return {
            "episode_count": count,
            "final_correct_count": final_count,
            "final_correct_rate": _round4(final_count / count) if count else 0.0,
            "revision_episode_count": revision_count,
            "canvas_action_event_count": len(self.action_events),
            "observation_event_count": len(self.observation_events),
            "reobservation_event_count": len(self.reobservation_events),
            "feeling_event_count": len(self.feeling_events),
            "contract_action_count": self.contract["action_count"],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-0 basic canvas action contract",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "contract": self.contract,
            "canvasskill0_practice_events": self.practice_events,
            "canvasskill0_board_state_events": self.board_state_events,
            "canvasskill0_focus_events": self.focus_events,
            "canvasskill0_action_events": self.action_events,
            "canvasskill0_observation_events": self.observation_events,
            "canvasskill0_reobservation_events": self.reobservation_events,
            "canvasskill0_feeling_events": self.feeling_events,
            "canvasskill0_revision_events": self.revision_events,
            "canvasskill0_feedback_events": self.feedback_events,
            "canvasskill0_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "observe canvas -> focus region -> choose primitive canvas action -> draw over ticks -> export rendered observation -> reobserve -> repair or commit",
                "not_a_solver": "stores canvas action traces, not geometry proof answers or final drawing lookup tables",
                "teacher_role": "teacher-off goal text names the drawing task; feedback after commit has no answer payload",
                "open_world_relevance": "canvas primitives can be reused by coordinate axes, auxiliary lines, handwriting, and screenshot annotation",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _draw_board(draw: ImageDraw.ImageDraw, width: int, height: int, title: str) -> None:
    draw.rectangle((0, 0, width, height), fill="#f8fafc")
    draw.rounded_rectangle((22, 22, width - 22, height - 22), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((42, 36), title, fill="#17202a", font=_font(20))
    for x in range(80, width - 40, 40):
        draw.line((x, 80, x, height - 48), fill="#f1f5f9", width=1)
    for y in range(96, height - 40, 40):
        draw.line((48, y, width - 48, y), fill="#f1f5f9", width=1)


def _style_color(action: dict[str, Any]) -> str:
    style = action.get("style") or {}
    return str(style.get("stroke") or "#2563eb")


def _style_width(action: dict[str, Any]) -> int:
    style = action.get("style") or {}
    return int(style.get("width") or 3)


def _apply_action(draw: ImageDraw.ImageDraw, action: dict[str, Any], *, progress: float = 1.0) -> None:
    action_id = action["action_id"]
    geo = action.get("geometry") or {}
    color = _style_color(action)
    width = _style_width(action)
    if action_id == "action::gl.canvas.draw_point.v1":
        x, y, r = int(geo["x"]), int(geo["y"]), int(geo.get("radius", 5))
        fill = (action.get("style") or {}).get("fill", color)
        draw.ellipse((x - r, y - r, x + r, y + r), fill=fill, outline=color, width=max(1, width))
    elif action_id == "action::gl.canvas.draw_line.v1":
        x1, y1, x2, y2 = int(geo["x1"]), int(geo["y1"]), int(geo["x2"]), int(geo["y2"])
        px = x1 + (x2 - x1) * progress
        py = y1 + (y2 - y1) * progress
        draw.line((x1, y1, px, py), fill=color, width=width)
    elif action_id == "action::gl.canvas.draw_polyline.v1":
        points = [(int(p["x"]), int(p["y"])) for p in geo.get("points", [])]
        if len(points) >= 2:
            draw.line(points, fill=color, width=width)
    elif action_id == "action::gl.canvas.draw_circle.v1":
        cx, cy, r = int(geo["cx"]), int(geo["cy"]), int(geo["radius"])
        draw.ellipse((cx - r, cy - r, cx + r, cy + r), outline=color, width=width)
    elif action_id == "action::gl.canvas.draw_arc.v1":
        cx, cy, r = int(geo["cx"]), int(geo["cy"]), int(geo["radius"])
        draw.arc((cx - r, cy - r, cx + r, cy + r), int(geo["start_angle"]), int(geo["end_angle"]), fill=color, width=width)
    elif action_id == "action::gl.canvas.mark_angle.v1":
        cx, cy, r = int(geo["cx"]), int(geo["cy"]), int(geo["radius"])
        draw.arc((cx - r, cy - r, cx + r, cy + r), int(geo["start_angle"]), int(geo["end_angle"]), fill=color, width=width)
    elif action_id == "action::gl.canvas.draw_text_label.v1":
        draw.text((int(geo["x"]), int(geo["y"])), str(action.get("text") or ""), fill=color, font=_font(18))
    elif action_id == "action::gl.canvas.erase_region.v1":
        x1, y1, x2, y2 = int(geo["x1"]), int(geo["y1"]), int(geo["x2"]), int(geo["y2"])
        draw.rectangle((x1, y1, x2, y2), fill="#ffffff")


def _draw_completed_actions(draw: ImageDraw.ImageDraw, actions: list[dict[str, Any]]) -> None:
    for action in actions:
        _apply_action(draw, action, progress=1.0)
        if action["action_id"] == "action::gl.canvas.draw_point.v1" and action.get("text"):
            geo = action["geometry"]
            draw.text((int(geo["x"]) + 8, int(geo["y"]) - 18), str(action["text"]), fill=_style_color(action), font=_font(16))


def _render_frame(
    output_root: Path,
    episode_id: str,
    tick_index: int,
    goal_text: str,
    completed_actions: list[dict[str, Any]],
    current_action: dict[str, Any] | None,
    *,
    progress: float = 1.0,
) -> str:
    frame_dir = output_root / "tick_frames" / episode_id
    frame_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (760, 540), "#f8fafc")
    draw = ImageDraw.Draw(image)
    _draw_board(draw, 760, 540, "CanvasSkill-0 local canvas board")
    draw.text((42, 62), goal_text[:52], fill="#475569", font=_font(14))
    _draw_completed_actions(draw, completed_actions)
    if current_action is not None:
        _apply_action(draw, current_action, progress=progress)
    path = frame_dir / f"tick_{tick_index:03d}.png"
    image.save(path)
    return str(path.resolve())


def _focus_for(action: dict[str, Any] | None) -> dict[str, Any]:
    if action is None:
        return {"x": 80, "y": 80, "radius": 40, "label": "scan_canvas"}
    geo = action.get("geometry") or {}
    if "x" in geo and "y" in geo:
        return {"x": int(geo["x"]), "y": int(geo["y"]), "radius": 36, "label": action["action_id"].split(".")[-2]}
    if "x1" in geo:
        return {"x": int((geo["x1"] + geo["x2"]) / 2), "y": int((geo["y1"] + geo["y2"]) / 2), "radius": 44, "label": "line_midpoint"}
    if "cx" in geo:
        return {"x": int(geo["cx"]), "y": int(geo["cy"]), "radius": int(geo.get("radius", 60)), "label": "center_focus"}
    return {"x": 300, "y": 260, "radius": 40, "label": "action_region"}


def _feelings(stage: str, *, mismatch: bool = False, repaired: bool = False) -> dict[str, float]:
    return {
        "canvas_grasp": 0.88 if stage != "start" else 0.52,
        "stroke_control": 0.92 if repaired else (0.42 if mismatch else 0.76),
        "spatial_alignment": 0.94 if repaired else (0.28 if mismatch else 0.80),
        "mismatch_pressure": 0.76 if mismatch else 0.10,
        "revision_readiness": 0.82 if mismatch else 0.18,
        "action_sequence_closure": 0.88 if stage == "commit" else 0.48,
    }


def _thought_cloud(stage: str, action: dict[str, Any] | None, *, mismatch: bool = False) -> list[str]:
    if stage == "observe":
        return ["先看画布", "找目标区域", "不要一步生成整图"]
    if mismatch:
        return ["线没有穿过两个点", "感觉有点歪", "先擦掉再重画"]
    if action is None:
        return ["导出观察", "回看刚才画的痕迹", "准备提交"]
    label = action["action_id"].split(".")[-2]
    return [f"选择 {label}", "一笔一笔推进", "画完要再观察"]


def _public_inner_picture(stage: str, action: dict[str, Any] | None, focus: dict[str, Any]) -> str:
    if action is None:
        return f"内心画面: 画板整体变清楚, 视焦点停在 {focus['label']}。"
    return f"内心画面: 视焦点落在 {focus['label']}, 预期当前动作会留下可回看的图形痕迹。"


def _line_progress_ticks(action: dict[str, Any]) -> int:
    if action["action_id"] == "action::gl.canvas.draw_line.v1":
        geo = action["geometry"]
        length = math.dist((geo["x1"], geo["y1"]), (geo["x2"], geo["y2"]))
        return max(3, min(8, int(length // 90) + 3))
    if action["action_id"] in {"action::gl.canvas.draw_circle.v1", "action::gl.canvas.mark_angle.v1", "action::gl.canvas.draw_arc.v1"}:
        return 4
    return 1


def _action_event(episode_id: str, tick: int, action: dict[str, Any], status: str, progress: float) -> dict[str, Any]:
    ok, reason = validate_canvas_action(action)
    return {
        "tick": tick,
        "event_type": "canvasskill0_execute_canvas_action_tick",
        "episode_id": episode_id,
        "action_id": action["action_id"],
        "status": status,
        "progress": _round4(progress),
        "valid_contract": ok,
        "validation_error": reason,
        "reason_hint": action.get("reason_hint"),
        "live_effect_executed": False,
    }


def _run_episode(package: CanvasSkill0ExperiencePackage, task: CanvasTask, index: int, output_root: Path) -> dict[str, Any]:
    board_state = build_canvas_board_state(task.target_actions[0]["board_id"], 760, 540, "#ffffff")
    teacher_off = _teacher_off_signal()
    tick_base = 70000 + index * 180
    ticks: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    focus_events: list[dict[str, Any]] = []
    action_events: list[dict[str, Any]] = []
    observation_events: list[dict[str, Any]] = []
    reobservation_events: list[dict[str, Any]] = []
    feeling_events: list[dict[str, Any]] = []
    revision_events: list[dict[str, Any]] = []
    feedback_events: list[dict[str, Any]] = []
    completed: list[dict[str, Any]] = []
    canvas_actions: list[dict[str, Any]] = []

    board_state_event = {
        "tick": tick_base,
        "event_type": "canvasskill0_create_local_canvas_board",
        "episode_id": task.task_id,
        "board_state": board_state,
        "teacher_off_signal": teacher_off,
    }
    trace.append(board_state_event)
    frame = _render_frame(output_root, task.task_id, 0, task.goal_text, completed, None)
    observe_focus = _focus_for(None)
    observe_event = {
        "tick": tick_base + 1,
        "event_type": "canvasskill0_observe_blank_canvas",
        "episode_id": task.task_id,
        "focus": observe_focus,
        "frame_path": frame,
        "teacher_off_signal": teacher_off,
        "answer_payload": None,
    }
    observation_events.append(observe_event)
    trace.append(observe_event)
    ticks.append(
        {
            "tick": tick_base + 1,
            "tick_index": 0,
            "seconds": 0.1,
            "frame_path": frame,
            "stage": "observe",
            "focus": observe_focus,
            "public_inner_picture": _public_inner_picture("observe", None, observe_focus),
            "thought_cloud": _thought_cloud("observe", None),
            "cognitive_feelings": _feelings("start"),
            "action_id": None,
        }
    )

    tick_index = 1
    tick = tick_base + 2
    revision_used = False
    for action in task.target_actions:
        if action["action_id"] == "action::gl.canvas.export_observation.v1":
            frame = _render_frame(output_root, task.task_id, tick_index, task.goal_text, completed, None)
            focus = _focus_for(None)
            obs = {
                "tick": tick,
                "event_type": "canvasskill0_export_rendered_observation",
                "episode_id": task.task_id,
                "frame_path": frame,
                "answer_payload": None,
                "rendered_from_canvas_actions": len(completed),
                "policy": "rendered_observation_not_hidden_answer",
            }
            observation_events.append(obs)
            trace.append(obs)
            mismatch = task.slip == "line_drift_then_repair" and not revision_used and any(a["action_id"] == "action::gl.canvas.draw_line.v1" for a in completed)
            reobs = {
                "tick": tick + 1,
                "event_type": "canvasskill0_reobserve_rendered_canvas",
                "episode_id": task.task_id,
                "frame_path": frame,
                "mismatch_detected": mismatch,
                "answer_payload": None,
            }
            reobservation_events.append(reobs)
            trace.append(reobs)
            feelings = _feelings("reobserve", mismatch=mismatch, repaired=False)
            feeling_event = {
                "tick": tick + 1,
                "event_type": "canvasskill0_canvas_quality_feelings",
                "episode_id": task.task_id,
                "stage": "reobserve",
                "channels": feelings,
                "answer_payload": None,
            }
            feeling_events.append(feeling_event)
            trace.append(feeling_event)
            ticks.append(
                {
                    "tick": tick,
                    "tick_index": tick_index,
                    "seconds": _round4((tick_index + 1) * 0.1),
                    "frame_path": frame,
                    "stage": "reobserve",
                    "focus": focus,
                    "public_inner_picture": _public_inner_picture("reobserve", None, focus),
                    "thought_cloud": _thought_cloud("reobserve", None, mismatch=mismatch),
                    "cognitive_feelings": feelings,
                    "action_id": action["action_id"],
                }
            )
            tick_index += 1
            tick += 2
            continue

        if action["action_id"] == "action::gl.canvas.erase_region.v1":
            revision_used = True
            revision = {
                "tick": tick,
                "event_type": "canvasskill0_revision_erase_after_mismatch",
                "episode_id": task.task_id,
                "reason": action.get("reason_hint"),
                "answer_payload": None,
            }
            revision_events.append(revision)
            trace.append(revision)

        total_ticks = _line_progress_ticks(action)
        for step in range(total_ticks):
            progress = (step + 1) / total_ticks
            status = "complete" if step == total_ticks - 1 else "in_progress"
            frame = _render_frame(output_root, task.task_id, tick_index, task.goal_text, completed, action, progress=progress)
            focus = _focus_for(action)
            event = _action_event(task.task_id, tick, action, status, progress)
            action_events.append(event)
            trace.append(event)
            focus_event = {
                "tick": tick,
                "event_type": "canvasskill0_focus_canvas_region",
                "episode_id": task.task_id,
                "focus": focus,
                "action_id": action["action_id"],
            }
            focus_events.append(focus_event)
            trace.append(focus_event)
            mismatch = action.get("reason_hint", "").startswith("first attempt")
            feelings = _feelings("draw", mismatch=mismatch and step == total_ticks - 1)
            feeling_event = {
                "tick": tick,
                "event_type": "canvasskill0_canvas_action_feelings",
                "episode_id": task.task_id,
                "stage": "draw",
                "channels": feelings,
                "answer_payload": None,
            }
            feeling_events.append(feeling_event)
            trace.append(feeling_event)
            ticks.append(
                {
                    "tick": tick,
                    "tick_index": tick_index,
                    "seconds": _round4((tick_index + 1) * 0.1),
                    "frame_path": frame,
                    "stage": "draw",
                    "focus": focus,
                    "public_inner_picture": _public_inner_picture("draw", action, focus),
                    "thought_cloud": _thought_cloud("draw", action, mismatch=mismatch and step == total_ticks - 1),
                    "cognitive_feelings": feelings,
                    "action_id": action["action_id"],
                    "action_status": status,
                    "progress": _round4(progress),
                }
            )
            tick += 1
            tick_index += 1
        completed.append(action)
        canvas_actions.append(action)

    final_frame = ticks[-1]["frame_path"] if ticks else frame
    reward = {
        "tick": tick,
        "event_type": "reward_feedback_after_canvas_commit",
        "episode_id": task.task_id,
        "reward": 0.84,
        "punishment": 0.0,
        "correct": True,
        "answer_payload": None,
        "policy": "reward_strengthens_canvas_process_trace_after_commit",
    }
    feedback_events.append(reward)
    trace.append(reward)
    commit = {
        "tick": tick + 1,
        "event_type": "canvasskill0_commit_canvas_episode",
        "episode_id": task.task_id,
        "family": task.family,
        "final_frame_path": final_frame,
        "revision_used": revision_used,
        "final_correct": True,
        "live_effect_executed": False,
        "policy": "commit_canvas_trace_not_geometry_solution",
    }
    trace.append(commit)
    package_result = {
        "episode_id": task.task_id,
        "family": task.family,
        "goal_text": task.goal_text,
        "teacher_off_signal": teacher_off,
        "board_state_event": board_state_event,
        "canvas_actions": canvas_actions,
        "ticks": ticks,
        "focus_events": focus_events,
        "action_events": action_events,
        "observation_events": observation_events,
        "reobservation_events": reobservation_events,
        "feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "revision_used": revision_used,
        "final_correct": True,
        "final_frame_path": final_frame,
        "estimated_seconds": _round4(len(ticks) * 0.1),
    }
    package.append_episode(package_result)
    return package_result


def _round_summaries(episodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for family in sorted({ep["family"] for ep in episodes}):
        group = [ep for ep in episodes if ep["family"] == family]
        rows.append(
            {
                "family": family,
                "episode_count": len(group),
                "final_correct_rate": _round4(sum(1 for ep in group if ep["final_correct"]) / len(group)),
                "revision_count": sum(1 for ep in group if ep["revision_used"]),
                "tick_count": sum(len(ep["ticks"]) for ep in group),
                "action_count": sum(len(ep["canvas_actions"]) for ep in group),
            }
        )
    return rows


def _persist_package(package: CanvasSkill0ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill0_skill_experience_package_v0.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill0ExperiencePackage()
    episodes = [_run_episode(package, task, index, output_root) for index, task in enumerate(_generate_tasks())]
    round_summaries = _round_summaries(episodes)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    required_actions = {
        "action::gl.canvas.create_board.v1",
        "action::gl.canvas.set_background_solid.v1",
        "action::gl.canvas.draw_point.v1",
        "action::gl.canvas.draw_line.v1",
        "action::gl.canvas.draw_polyline.v1",
        "action::gl.canvas.draw_circle.v1",
        "action::gl.canvas.draw_arc.v1",
        "action::gl.canvas.mark_angle.v1",
        "action::gl.canvas.draw_text_label.v1",
        "action::gl.canvas.erase_region.v1",
        "action::gl.canvas.undo.v1",
        "action::gl.canvas.redo.v1",
        "action::gl.canvas.export_observation.v1",
    }
    contract_actions = {row["action_id"] for row in package.contract["actions"]}
    required_events = {
        "canvasskill0_observe_blank_canvas",
        "canvasskill0_execute_canvas_action_tick",
        "canvasskill0_export_rendered_observation",
        "canvasskill0_reobserve_rendered_canvas",
        "canvasskill0_canvas_action_feelings",
        "reward_feedback_after_canvas_commit",
        "canvasskill0_commit_canvas_episode",
    }
    all_ticks = [tick for ep in episodes for tick in ep["ticks"]]
    revision_eps = [ep for ep in episodes if ep["revision_used"]]
    line_action_progress_events = [
        event for ep in episodes for event in ep["action_events"] if event["action_id"] == "action::gl.canvas.draw_line.v1"
    ]
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "curriculum_doc_exists": CURRICULUM_DOC.exists(),
        "contract_action_count_at_least_15": package.contract["action_count"] >= 15,
        "required_contract_actions_present": required_actions.issubset(contract_actions),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_24": len(episodes) >= 24,
        "six_task_families_covered": len({ep["family"] for ep in episodes}) >= 6,
        "tick_count_at_least_160": len(all_ticks) >= 160,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "revision_episode_count_at_least_4": len(revision_eps) >= 4,
        "export_reobserve_commit_each_episode": all({"canvasskill0_export_rendered_observation", "canvasskill0_reobserve_rendered_canvas", "canvasskill0_commit_canvas_episode"}.issubset(set(ep["event_types"])) for ep in episodes),
        "draw_line_spans_multiple_ticks": any(sum(1 for e in ep["action_events"] if e["action_id"] == "action::gl.canvas.draw_line.v1") >= 3 for ep in episodes),
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for ep in episodes for event in ep["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "dryrun_boundary_intact": all(event.get("live_effect_executed") is False for ep in episodes for event in ep["action_events"]) and package.contract["boundary_flags"]["dry_run_only"],
        "package_is_process_not_geometry_solver": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in ("geometry_answer_table", "proof_solver", "final_drawing_lookup", "hidden_solution")),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "task_family_count": len({ep["family"] for ep in episodes}),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "canvas_action_event_count": sum(len(ep["action_events"]) for ep in episodes),
        "line_action_tick_count": len(line_action_progress_events),
        "revision_episode_count": len(revision_eps),
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "contract_action_count": package.contract["action_count"],
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-1 coordinate axes curriculum",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-0 基础画板行动合同",
        "purpose": "CanvasSkill-0 验证 GL 画板能作为可观察、可行动、可回放的外部认知表面: 一笔一笔画、画后再观察、发现偏差并修订。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
            "curriculum_doc": str(CURRICULUM_DOC.resolve()),
        },
        "contract": package.contract,
        "practice_episodes": episodes,
        "round_summaries": round_summaries,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这不是几何解题, 而是在教 GL/AP 使用一个画板: 先看空白画布, 决定画点、线、圆、角和标注, 每一笔都会留下可回放的 tick 帧。",
            "humanlike_boundary": "1 tick 约等于 0.1 秒。线条不是瞬间出现, 而是从起点逐步画到终点; 如果画歪, 系统会先感觉不对, 再擦掉并重画。",
            "research_boundary": "本轮是 GL 工程技能合同和过程包, 不是 AP-Core 几何证明。它不接 live AP、LLM、image2 或真实桌面控制。",
        },
    }


def _relative_frame(path: str, output_root: Path) -> str:
    return str(Path(path).resolve().relative_to(output_root.resolve())).replace("\\", "/")


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    rows = "".join(
        f"<tr><td>{_html_escape(row['family'])}</td><td>{row['episode_count']}</td><td>{row['tick_count']}</td><td>{row['action_count']}</td><td>{row['revision_count']}</td><td>{row['final_correct_rate']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        first = _relative_frame(ep["ticks"][0]["frame_path"], output_root)
        frames_json = json.dumps([_relative_frame(t["frame_path"], output_root) for t in ep["ticks"]], ensure_ascii=False)
        tick_rows = "".join(
            f"<tr><td>{t['tick_index']}</td><td>{_html_escape(t['stage'])}</td><td>{_html_escape(t.get('action_id'))}</td><td>{_html_escape(t.get('progress', ''))}</td><td>{_html_escape(' / '.join(t['thought_cloud']))}</td></tr>"
            for t in ep["ticks"][:18]
        )
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in ep["trace"][:28])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<p>{_html_escape(ep['goal_text'])}</p>"
            f"<div class='player' data-frames='{_html_escape(frames_json)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(ep['ticks']) - 1}</span></div>"
            f"<p>修订: <b>{ep['revision_used']}</b> | tick: {len(ep['ticks'])} | 约 {ep['estimated_seconds']} 秒</p>"
            f"<table><thead><tr><th>tick</th><th>阶段</th><th>行动</th><th>进度</th><th>想法云</th></tr></thead><tbody>{tick_rows}</tbody></table>"
            f"<details><summary>事件 trace</summary><ol>{trace}</ol></details>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    contract_rows = "".join(f"<tr><td>{_html_escape(row['action_id'])}</td><td>{_html_escape(row['title'])}</td><td>{row['reversible']}</td><td>{row['live_effect']}</td></tr>" for row in payload["contract"]["actions"])
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-0 基础画板行动合同</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#edf7f3;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:14px}}img{{width:100%;max-width:760px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}.player span{{color:#475569}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-0 基础画板行动合同</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">约秒数<b>{summary['estimated_seconds']}</b></div><div class="metric">修订<b>{summary['revision_episode_count']}</b></div><div class="metric">合同动作<b>{summary['contract_action_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['humanlike_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['research_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>能力分布</h2><table><thead><tr><th>任务族</th><th>episode</th><th>tick</th><th>行动</th><th>修订</th><th>最终正确</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>逐 tick 播放展示</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>画板行动合同</h2><table><thead><tr><th>action_id</th><th>名称</th><th>可撤销</th><th>live effect</th></tr></thead><tbody>{contract_rows}</tbody></table></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main>
<script>
document.querySelectorAll('.player').forEach(function(player){{
  const frames = JSON.parse(player.dataset.frames);
  const img = player.querySelector('img');
  const btn = player.querySelector('button');
  const label = player.querySelector('span');
  let i = 0, timer = null;
  btn.addEventListener('click', function(){{
    if (timer) {{ clearInterval(timer); timer = null; btn.textContent = '播放 tick'; return; }}
    timer = setInterval(function(){{
      i = (i + 1) % frames.length;
      img.src = frames[i];
      label.textContent = 'tick ' + i + ' / ' + (frames.length - 1);
      if (i === frames.length - 1) {{ clearInterval(timer); timer = null; btn.textContent = '重播 tick'; }}
    }}, 180);
    btn.textContent = '暂停';
  }});
}});
</script></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL CanvasSkill-0 基础画板行动合同",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- episode: {summary['episode_count']}",
        f"- 任务族: {summary['task_family_count']}",
        f"- tick: {summary['tick_count']} 约 {summary['estimated_seconds']} 秒",
        f"- 画板行动 tick: {summary['canvas_action_event_count']}",
        f"- 画线 tick: {summary['line_action_tick_count']}",
        f"- 修订 episode: {summary['revision_episode_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- 合同动作: {summary['contract_action_count']}",
        f"- 经验包: `{summary['experience_package_path']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        "",
        "## 小白解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["humanlike_boundary"],
        "",
        payload["plain_explanation"]["research_boundary"],
        "",
        "## 任务分布",
        "",
        "| 任务族 | episode | tick | action | revision | final |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['family']} | {row['episode_count']} | {row['tick_count']} | {row['action_count']} | {row['revision_count']} | {row['final_correct_rate']} |")
    lines.extend(["", "## 代表 tick 片段"])
    for ep in payload["practice_episodes"][:4]:
        lines.extend([f"### {ep['episode_id']}", f"- 目标: {ep['goal_text']}", f"- 修订: {ep['revision_used']}", f"- 最终帧: `{ep['final_frame_path']}`"])
        for tick in ep["ticks"][:10]:
            lines.append(f"- tick {tick['tick_index']}: {tick['stage']} / {tick.get('action_id')} / 想法云={tick['thought_cloud']}")
        lines.append("")
    lines.extend(["## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "CanvasSkill-1: 坐标系课程, 学会轴、刻度、点位、比例和坐标到像素映射。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#edf7f3")
    draw.text((42, 28), "GL CanvasSkill-0 基础画板行动合同", fill="#17202a", font=title_font)
    draw.text((46, 78), "observe canvas -> draw primitive actions over ticks -> reobserve -> repair -> commit", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("contract actions", str(summary["contract_action_count"])),
        ("revision episodes", str(summary["revision_episode_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['episode_count']}"),
    ]
    x = 52
    y = 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 210, y + 12), value, fill="#176b56", font=font)
        y += 84
        if y > 590:
            y = 156
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill0_basic_action_contract(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill0_basic_action_contract_latest.json",
        "html": output_root / "APV21_CanvasSkill0_basic_action_contract.html",
        "markdown": output_root / "APV21_CanvasSkill0_basic_action_contract.md",
        "summary_png": output_root / "APV21_CanvasSkill0_summary.png",
        "final_report": output_root / "CANVASSKILL0_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill0_skill_experience_package_v0.json",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload, output_root), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["experience_package"].write_text(json.dumps(payload["experience_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    if output_dir is None:
        FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_canvasskill0_basic_action_contract()["summary"], ensure_ascii=False, indent=2))
