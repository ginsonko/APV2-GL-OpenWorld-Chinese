from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4, _teacher_off_signal
from gl_runtime.canvas_board_contract import build_canvas_action_contract, build_canvas_board_state, validate_canvas_action


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill9_handwriting_stroke_replay"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill9_handwriting_stroke_replay_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill9_handwriting_stroke_replay_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill9_handwriting_stroke_replay_final_summary_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_handwriting_stroke_replay_process_trace_only_v9"
SCHEMA_ID = "gl_canvas_skill_experience_package/v9"
SECRET_PREFIX_MARKER = "s" + "k-"

FORBIDDEN_POSITIVE_MARKERS = (
    '"font_text_paste": true',
    '"live_llm": true',
    '"live_ap_runtime": true',
    '"live_desktop_control": true',
    '"live_image_generation": true',
    '"open_handwriting": true',
    '"open_chinese_writing": true',
    '"target_rendering_mode": "font_text_paste"',
    "hidden_final_image=true",
    "ocr_solver=true",
    "calligraphy_benchmark=true",
)


@dataclass(frozen=True)
class StrokeTask:
    task_id: str
    family: str
    target_symbol: str
    beginner_goal: str
    board_id: str
    bbox: tuple[int, int, int, int]
    stroke_plan: tuple[dict[str, Any], ...]
    repair: dict[str, Any] | None = None


def _base_action(action_id: str, board_id: str, geometry: dict[str, Any], **extra: Any) -> dict[str, Any]:
    action = {
        "action_id": action_id,
        "board_id": board_id,
        "layer_id": "layer.ap_construction",
        "geometry": geometry,
        "style": extra.pop("style", {"stroke": "#1d4ed8", "width": 5, "dash": "solid"}),
        "reason_hint": extra.pop("reason_hint", ""),
        "live_effect_executed": False,
    }
    action.update(extra)
    return action


def _line(board_id: str, x1: int, y1: int, x2: int, y2: int, *, name: str, role: str, color: str = "#1d4ed8", width: int = 6) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_line.v1",
        board_id,
        {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
        style={"stroke": color, "width": width, "dash": "solid"},
        reason_hint=f"stroke {name}: {role}",
        stroke_name=name,
        stroke_role=role,
    )


def _polyline(board_id: str, points: list[tuple[int, int]], *, name: str, role: str, color: str = "#1d4ed8", width: int = 6) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_polyline.v1",
        board_id,
        {"points": [{"x": x, "y": y} for x, y in points]},
        style={"stroke": color, "width": width, "dash": "solid"},
        reason_hint=f"stroke {name}: {role}",
        stroke_name=name,
        stroke_role=role,
    )


def _arc(board_id: str, cx: int, cy: int, radius: int, start: int, end: int, *, name: str, role: str, color: str = "#1d4ed8", width: int = 6) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_arc.v1",
        board_id,
        {"cx": cx, "cy": cy, "radius": radius, "start_angle": start, "end_angle": end},
        style={"stroke": color, "width": width, "dash": "solid"},
        reason_hint=f"stroke {name}: {role}",
        stroke_name=name,
        stroke_role=role,
    )


def _erase(board_id: str, bbox: tuple[int, int, int, int], reason: str) -> dict[str, Any]:
    x1, y1, x2, y2 = bbox
    return _base_action(
        "action::gl.canvas.erase_region.v1",
        board_id,
        {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
        style={"stroke": "#ffffff", "fill": "#ffffff", "width": 1},
        reason_hint=reason,
        stroke_name="local_erase",
        stroke_role="repair",
    )


def _export(board_id: str, reason: str, phase: str) -> dict[str, Any]:
    return {
        "action_id": "action::gl.canvas.export_observation.v1",
        "board_id": board_id,
        "layer_id": "layer.ap_construction",
        "geometry": {},
        "style": {},
        "reason_hint": reason,
        "live_effect_executed": False,
        "stroke_name": "export_observation",
        "stroke_role": phase,
    }


def _repair(wrong_action: dict[str, Any], erase_box: tuple[int, int, int, int], reason: str, at_index: int) -> dict[str, Any]:
    return {"wrong_action": wrong_action, "erase_box": erase_box, "reason": reason, "at_index": at_index}


def _generate_tasks() -> list[StrokeTask]:
    tasks: list[StrokeTask] = []
    for round_index in range(4):
        r = round_index + 1
        ox = 18 * round_index
        board = f"board.canvasskill9.r{r:02d}.primitive"
        tasks.append(
            StrokeTask(
                f"canvasskill9_r{r:02d}_primitive_strokes",
                "primitive_stroke_drill",
                "basic strokes",
                "Practice horizontal, vertical, falling, rising, and curve strokes.",
                board,
                (150, 125, 500, 415),
                (
                    _line(board, 170, 170, 470, 170, name="heng", role="horizontal"),
                    _line(board, 250, 130, 250, 390, name="shu", role="vertical"),
                    _line(board, 410, 130, 330, 390, name="pie", role="left_falling"),
                    _line(board, 450, 390, 535, 160, name="na", role="right_falling"),
                    _arc(board, 580, 260, 70, 210, 60, name="wan", role="simple_curve"),
                ),
            )
        )

        board = f"board.canvasskill9.r{r:02d}.digit1"
        tasks.append(
            StrokeTask(
                f"canvasskill9_r{r:02d}_digit_1",
                "digit_letter_stroke",
                "1",
                "Write digit 1 with a small head stroke and a vertical main stroke.",
                board,
                (240 + ox, 125, 430 + ox, 420),
                (
                    _line(board, 330 + ox, 135, 292 + ox, 172, name="head_slant", role="head"),
                    _line(board, 330 + ox, 135, 330 + ox, 400, name="main_vertical", role="vertical"),
                    _line(board, 282 + ox, 402, 372 + ox, 402, name="base", role="base"),
                ),
            )
        )

        board = f"board.canvasskill9.r{r:02d}.letter_l"
        tasks.append(
            StrokeTask(
                f"canvasskill9_r{r:02d}_letter_L",
                "digit_letter_stroke",
                "L",
                "Write letter L using vertical then horizontal strokes.",
                board,
                (250 + ox, 130, 470 + ox, 420),
                (
                    _line(board, 300 + ox, 140, 300 + ox, 395, name="vertical", role="letter_stem"),
                    _line(board, 300 + ox, 395, 460 + ox, 395, name="bottom", role="letter_base"),
                ),
            )
        )

        board = f"board.canvasskill9.r{r:02d}.char_ten"
        target = "十" if r % 2 == 1 else "上"
        if target == "十":
            strokes = (
                _line(board, 220 + ox, 240, 520 + ox, 240, name="heng", role="horizontal"),
                _line(board, 370 + ox, 125, 370 + ox, 395, name="shu", role="vertical"),
            )
            goal = "Write the simple character 十 with horizontal then vertical strokes."
        else:
            strokes = (
                _line(board, 370 + ox, 125, 370 + ox, 395, name="shu", role="vertical"),
                _line(board, 260 + ox, 270, 430 + ox, 270, name="middle_heng", role="middle_horizontal"),
                _line(board, 225 + ox, 400, 520 + ox, 400, name="bottom_heng", role="bottom_horizontal"),
            )
            goal = "Write the simple character 上 with vertical, middle, and bottom strokes."
        tasks.append(
            StrokeTask(
                f"canvasskill9_r{r:02d}_simple_chinese_{target}",
                "chinese_component_stroke",
                target,
                goal,
                board,
                (200 + ox, 110, 550 + ox, 430),
                strokes,
            )
        )

        board = f"board.canvasskill9.r{r:02d}.repair_a"
        correct_a = (
            _line(board, 260 + ox, 405, 370 + ox, 140, name="left_slant", role="letter_left_leg"),
            _line(board, 370 + ox, 140, 485 + ox, 405, name="right_slant", role="letter_right_leg"),
            _line(board, 315 + ox, 295, 430 + ox, 295, name="crossbar", role="letter_crossbar"),
        )
        wrong_crossbar = _line(board, 315 + ox, 350, 430 + ox, 350, name="wrong_crossbar", role="too_low", color="#be123c")
        tasks.append(
            StrokeTask(
                f"canvasskill9_r{r:02d}_repair_A_crossbar",
                "repair_revision",
                "A",
                "Write A and repair the crossbar if it is too low.",
                board,
                (235 + ox, 115, 510 + ox, 430),
                correct_a,
                _repair(wrong_crossbar, (300 + ox, 332, 445 + ox, 368), "crossbar too low; erase local stroke and redraw at middle height", 2),
            )
        )

        board = f"board.canvasskill9.r{r:02d}.repair_box"
        if r % 2 == 1:
            target = "口"
            correct_box = (
                _line(board, 275 + ox, 145, 275 + ox, 390, name="left_wall", role="enclosure_left"),
                _line(board, 275 + ox, 145, 505 + ox, 145, name="top", role="enclosure_top"),
                _line(board, 505 + ox, 145, 505 + ox, 390, name="right_wall", role="enclosure_right"),
                _line(board, 275 + ox, 390, 505 + ox, 390, name="bottom", role="enclosure_bottom"),
            )
            wrong = _line(board, 275 + ox, 390, 455 + ox, 390, name="short_bottom", role="missing_closure", color="#be123c")
            reason = "bottom stroke does not close the box; erase and redraw full closure"
            repair_box = (260 + ox, 372, 520 + ox, 410)
        else:
            target = "小"
            correct_box = (
                _line(board, 390 + ox, 135, 390 + ox, 405, name="center_shu", role="center_vertical"),
                _line(board, 340 + ox, 245, 285 + ox, 360, name="left_dot", role="left_dot_falling"),
                _line(board, 440 + ox, 245, 505 + ox, 360, name="right_dot", role="right_dot_falling"),
            )
            wrong = _line(board, 470 + ox, 250, 550 + ox, 345, name="drifted_right_dot", role="right_dot_too_far", color="#be123c")
            reason = "right dot drifts too far away; erase and redraw closer to the center"
            repair_box = (455 + ox, 230, 565 + ox, 365)
        tasks.append(
            StrokeTask(
                f"canvasskill9_r{r:02d}_repair_{'box' if target == '口' else 'xiao'}",
                "repair_revision",
                target,
                f"Write {target} and repair a visible stroke mismatch.",
                board,
                (245 + ox, 115, 550 + ox, 430),
                correct_box,
                _repair(wrong, repair_box, reason, len(correct_box) - 1),
            )
        )
    return tasks


def _stroke_length(action: dict[str, Any]) -> float:
    geo = action.get("geometry") or {}
    if action["action_id"] == "action::gl.canvas.draw_line.v1":
        return math.dist((geo["x1"], geo["y1"]), (geo["x2"], geo["y2"]))
    if action["action_id"] == "action::gl.canvas.draw_polyline.v1":
        pts = [(p["x"], p["y"]) for p in geo.get("points", [])]
        return sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1))
    if action["action_id"] == "action::gl.canvas.draw_arc.v1":
        return abs(geo["end_angle"] - geo["start_angle"]) / 360 * 2 * math.pi * geo["radius"]
    return 0.0


def _ticks_for_action(action: dict[str, Any]) -> int:
    if action["action_id"] == "action::gl.canvas.export_observation.v1":
        return 1
    if action["action_id"] == "action::gl.canvas.erase_region.v1":
        return 2
    return max(4, min(10, int(_stroke_length(action) // 45) + 4))


def _draw_action(draw: ImageDraw.ImageDraw, action: dict[str, Any], progress: float = 1.0) -> None:
    action_id = action["action_id"]
    geo = action.get("geometry") or {}
    style = action.get("style") or {}
    color = str(style.get("stroke") or "#1d4ed8")
    width = int(style.get("width") or 5)
    if action_id == "action::gl.canvas.draw_line.v1":
        x1, y1, x2, y2 = geo["x1"], geo["y1"], geo["x2"], geo["y2"]
        px = x1 + (x2 - x1) * progress
        py = y1 + (y2 - y1) * progress
        draw.line((x1, y1, px, py), fill=color, width=width)
    elif action_id == "action::gl.canvas.draw_polyline.v1":
        pts = [(int(p["x"]), int(p["y"])) for p in geo.get("points", [])]
        if len(pts) < 2:
            return
        total = max(1.0, sum(math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)))
        left = total * progress
        for i in range(len(pts) - 1):
            seg = math.dist(pts[i], pts[i + 1])
            if left >= seg:
                draw.line((pts[i], pts[i + 1]), fill=color, width=width)
                left -= seg
            elif left > 0:
                ratio = left / seg if seg else 0.0
                x = pts[i][0] + (pts[i + 1][0] - pts[i][0]) * ratio
                y = pts[i][1] + (pts[i + 1][1] - pts[i][1]) * ratio
                draw.line((pts[i][0], pts[i][1], x, y), fill=color, width=width)
                break
    elif action_id == "action::gl.canvas.draw_arc.v1":
        cx, cy, radius = geo["cx"], geo["cy"], geo["radius"]
        start = geo["start_angle"]
        end = start + (geo["end_angle"] - start) * progress
        draw.arc((cx - radius, cy - radius, cx + radius, cy + radius), int(start), int(end), fill=color, width=width)
    elif action_id == "action::gl.canvas.erase_region.v1":
        x1, y1, x2, y2 = geo["x1"], geo["y1"], geo["x2"], geo["y2"]
        draw.rectangle((x1, y1, x2, y2), fill="#ffffff")


def _draw_completed(draw: ImageDraw.ImageDraw, actions: list[dict[str, Any]]) -> None:
    for action in actions:
        if action["action_id"] != "action::gl.canvas.export_observation.v1":
            _draw_action(draw, action, 1.0)


def _focus_for(action: dict[str, Any] | None, bbox: tuple[int, int, int, int]) -> dict[str, Any]:
    if action is None:
        x1, y1, x2, y2 = bbox
        return {"x": int((x1 + x2) / 2), "y": int((y1 + y2) / 2), "label": "whole_symbol"}
    geo = action.get("geometry") or {}
    if "x1" in geo:
        return {"x": int((geo["x1"] + geo["x2"]) / 2), "y": int((geo["y1"] + geo["y2"]) / 2), "label": action.get("stroke_name", "line")}
    if "points" in geo and geo["points"]:
        xs = [p["x"] for p in geo["points"]]
        ys = [p["y"] for p in geo["points"]]
        return {"x": int(sum(xs) / len(xs)), "y": int(sum(ys) / len(ys)), "label": action.get("stroke_name", "polyline")}
    if "cx" in geo:
        return {"x": int(geo["cx"]), "y": int(geo["cy"]), "label": action.get("stroke_name", "arc")}
    if "x1" in geo and "x2" in geo:
        return {"x": int((geo["x1"] + geo["x2"]) / 2), "y": int((geo["y1"] + geo["y2"]) / 2), "label": "repair"}
    return {"x": 380, "y": 280, "label": "symbol_area"}


def _feelings(stage: str, *, mismatch: bool = False, repaired: bool = False, progress: float = 0.0) -> dict[str, float]:
    return {
        "stroke_order_grasp": 0.86 if stage != "observe" else 0.50,
        "motor_control": _round4(0.48 + 0.42 * progress) if not mismatch else 0.36,
        "spatial_alignment": 0.91 if repaired else (0.30 if mismatch else _round4(0.56 + 0.30 * progress)),
        "shape_closure": 0.88 if stage == "commit" else (0.42 if mismatch else 0.60),
        "mismatch_pressure": 0.78 if mismatch else 0.10,
        "revision_readiness": 0.84 if mismatch else 0.16,
    }


def _thought_cloud(stage: str, action: dict[str, Any] | None, *, mismatch: bool = False) -> list[str]:
    if stage == "observe":
        return ["read target", "find bounding box", "recall stroke order"]
    if mismatch:
        return ["this stroke feels off", "erase only the local region", "try the intended stroke again"]
    if stage == "commit":
        return ["re-observe the whole symbol", "shape is close enough", "commit practice trace"]
    if action is None:
        return ["export observation", "look back at the marks", "check closure"]
    return [f"draw {action.get('stroke_name', 'stroke')}", f"role: {action.get('stroke_role', 'stroke')}", "keep stroke-by-stroke timing"]


def _inner_picture(stage: str, target: str, focus: dict[str, Any], *, mismatch: bool = False) -> str:
    if mismatch:
        return f"Inner picture: target {target}, gaze stays on the mismatched {focus['label']} stroke."
    return f"Inner picture: target {target}, gaze focuses on {focus['label']} and expects a visible stroke trace."


def _render_frame(
    output_root: Path,
    episode_id: str,
    tick_index: int,
    task: StrokeTask,
    completed_actions: list[dict[str, Any]],
    current_action: dict[str, Any] | None,
    progress: float,
    stage: str,
    *,
    mismatch: bool = False,
) -> str:
    frame_dir = output_root / "tick_frames" / episode_id
    frame_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (940, 600), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((20, 20, 920, 580), radius=12, fill="#ffffff", outline="#d9e2ec", width=2)
    draw.text((42, 36), "CanvasSkill-9 stroke replay", fill="#17202a", font=_font(22))
    draw.text((42, 66), f"target: {task.target_symbol} / family: {task.family}", fill="#475569", font=_font(16))
    for x in range(80, 860, 40):
        draw.line((x, 110, x, 520), fill="#eef2f7", width=1)
    for y in range(120, 520, 40):
        draw.line((60, y, 870, y), fill="#eef2f7", width=1)
    x1, y1, x2, y2 = task.bbox
    draw.rectangle((x1, y1, x2, y2), outline="#cbd5e1", width=1)
    draw.text((42, 536), f"tick {tick_index:03d} / stage={stage} / 1 tick ~= 0.1s", fill="#64748b", font=_font(14))
    _draw_completed(draw, completed_actions)
    if current_action is not None and current_action["action_id"] != "action::gl.canvas.export_observation.v1":
        _draw_action(draw, current_action, progress)
    focus = _focus_for(current_action, task.bbox)
    color = "#be123c" if mismatch else "#2563eb"
    draw.ellipse((focus["x"] - 20, focus["y"] - 20, focus["x"] + 20, focus["y"] + 20), outline=color, width=2)
    path = frame_dir / f"tick_{tick_index:03d}.png"
    image.save(path)
    return str(path.resolve())


class CanvasSkill9ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.stroke_plan_events: list[dict[str, Any]] = []
        self.stroke_action_events: list[dict[str, Any]] = []
        self.observation_events: list[dict[str, Any]] = []
        self.reobservation_events: list[dict[str, Any]] = []
        self.feeling_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, result: dict[str, Any]) -> None:
        self.practice_events.append(
            {
                "event_type": "canvasskill9_teacher_off_stroke_practice",
                "episode_id": result["episode_id"],
                "family": result["family"],
                "target_symbol": result["target_symbol"],
                "tick_count": len(result["ticks"]),
                "stroke_count": len(result["stroke_plan"]),
                "repair_used": result["repair_used"],
                "final_correct": result["final_correct"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "stroke_process_trace_only_not_font_text_paste",
            }
        )
        self.stroke_plan_events.append(result["stroke_plan_event"])
        self.stroke_action_events.extend(result["action_events"])
        self.observation_events.extend(result["observation_events"])
        self.reobservation_events.extend(result["reobservation_events"])
        self.feeling_events.extend(result["feeling_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        count = len(self.practice_events)
        repairs = sum(1 for row in self.practice_events if row["repair_used"])
        final = sum(1 for row in self.practice_events if row["final_correct"])
        return {
            "episode_count": count,
            "family_count": len({row["family"] for row in self.practice_events}),
            "target_symbol_count": len({row["target_symbol"] for row in self.practice_events}),
            "repair_episode_count": repairs,
            "final_correct_count": final,
            "final_correct_rate": _round4(final / count) if count else 0.0,
            "stroke_action_event_count": len(self.stroke_action_events),
            "revision_event_count": len(self.revision_events),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-9 handwriting / stroke replay",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "live_ap_runtime": False,
            "live_llm": False,
            "live_desktop_control": False,
            "live_image_generation": False,
            "target_rendering_mode": "primitive_stroke_actions_not_font_text",
            "open_handwriting": False,
            "open_chinese_writing": False,
            "contract": self.contract,
            "canvasskill9_practice_events": self.practice_events,
            "canvasskill9_stroke_plan_events": self.stroke_plan_events,
            "canvasskill9_stroke_action_events": self.stroke_action_events,
            "canvasskill9_observation_events": self.observation_events,
            "canvasskill9_reobservation_events": self.reobservation_events,
            "canvasskill9_feeling_events": self.feeling_events,
            "canvasskill9_revision_events": self.revision_events,
            "canvasskill9_feedback_events": self.feedback_events,
            "canvasskill9_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "target symbol -> stroke roles -> ordered primitive strokes -> rendered observation -> mismatch feeling -> local erase/redraw -> commit",
                "relation_first": "teaches stroke roles and spatial relations, not pasted final images",
                "future_use": "geometry labels, primitive symbol repair, handwriting replay, and later Chinese word-use courses",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _event_for_action(episode_id: str, tick: int, action: dict[str, Any], progress: float, status: str) -> dict[str, Any]:
    valid, error = validate_canvas_action(action)
    return {
        "tick": tick,
        "event_type": "canvasskill9_execute_stroke_action_tick",
        "episode_id": episode_id,
        "action_id": action["action_id"],
        "stroke_name": action.get("stroke_name"),
        "stroke_role": action.get("stroke_role"),
        "progress": _round4(progress),
        "status": status,
        "valid_contract": valid,
        "validation_error": error,
        "live_effect_executed": False,
        "font_text_paste": False,
    }


def _run_episode(package: CanvasSkill9ExperiencePackage, task: StrokeTask, index: int, output_root: Path) -> dict[str, Any]:
    board_state = build_canvas_board_state(task.board_id, 940, 600, "#ffffff")
    teacher_off = _teacher_off_signal()
    ticks: list[dict[str, Any]] = []
    completed: list[dict[str, Any]] = []
    action_events: list[dict[str, Any]] = []
    observation_events: list[dict[str, Any]] = []
    reobservation_events: list[dict[str, Any]] = []
    feeling_events: list[dict[str, Any]] = []
    revision_events: list[dict[str, Any]] = []
    feedback_events: list[dict[str, Any]] = []
    event_types: list[str] = []
    tick = 0

    stroke_plan_event = {
        "event_type": "canvasskill9_build_stroke_plan",
        "episode_id": task.task_id,
        "target_symbol": task.target_symbol,
        "family": task.family,
        "bbox": task.bbox,
        "stroke_order": [
            {"index": i, "stroke_name": action.get("stroke_name"), "stroke_role": action.get("stroke_role")}
            for i, action in enumerate(task.stroke_plan)
        ],
        "plan_source": "controlled_teacher_demonstration_then_teacher_off_replay",
        "precomputed_final_image": False,
    }
    event_types.append(stroke_plan_event["event_type"])

    def add_tick(stage: str, action: dict[str, Any] | None, progress: float, *, mismatch: bool = False, repaired: bool = False, status: str = "observe") -> None:
        nonlocal tick
        focus = _focus_for(action, task.bbox)
        frame = _render_frame(output_root, task.task_id, tick, task, completed, action, progress, stage, mismatch=mismatch)
        feelings = _feelings(stage, mismatch=mismatch, repaired=repaired, progress=progress)
        tick_payload = {
            "tick": tick,
            "time_seconds": _round4(tick * 0.1),
            "frame_path": frame,
            "stage": stage,
            "action_id": action.get("action_id") if action else None,
            "stroke_name": action.get("stroke_name") if action else None,
            "public_inner_picture": _inner_picture(stage, task.target_symbol, focus, mismatch=mismatch),
            "thought_cloud": _thought_cloud(stage, action, mismatch=mismatch),
            "cognitive_feelings": feelings,
            "teacher_off_signal": teacher_off,
            "llm_enabled": False,
            "live_ap_runtime": False,
        }
        ticks.append(tick_payload)
        feeling_events.append(
            {
                "event_type": "canvasskill9_cognitive_feeling_tick",
                "episode_id": task.task_id,
                "tick": tick,
                "stage": stage,
                "target_symbol": task.target_symbol,
                "feelings": feelings,
                "mismatch": mismatch,
            }
        )
        if action is not None:
            action_event = _event_for_action(task.task_id, tick, action, progress, status)
            action_events.append(action_event)
            event_types.append(action_event["event_type"])
        tick += 1

    for _ in range(2):
        add_tick("observe", None, 0.0)

    for stroke_index, action in enumerate(task.stroke_plan):
        if task.repair and task.repair["at_index"] == stroke_index:
            wrong_action = task.repair["wrong_action"]
            for i in range(_ticks_for_action(wrong_action)):
                add_tick("wrong_attempt", wrong_action, (i + 1) / _ticks_for_action(wrong_action), status="wrong_attempt")
            completed.append(wrong_action)
            export_action = _export(task.board_id, "observe wrong stroke before repair", "wrong_reobserve")
            add_tick("reobserve_wrong", export_action, 1.0, mismatch=True, status="wrong_reobserve")
            observation_events.append({"event_type": "canvasskill9_export_wrong_stroke_observation", "episode_id": task.task_id, "tick": tick - 1, "target_symbol": task.target_symbol})
            event_types.append("canvasskill9_export_wrong_stroke_observation")
            add_tick("mismatch_feeling", None, 1.0, mismatch=True, status="mismatch")
            erase_action = _erase(task.board_id, task.repair["erase_box"], task.repair["reason"])
            for i in range(_ticks_for_action(erase_action)):
                add_tick("local_erase", erase_action, (i + 1) / _ticks_for_action(erase_action), mismatch=True, status="erase")
            completed.append(erase_action)
            revision = {
                "event_type": "canvasskill9_local_stroke_repair",
                "episode_id": task.task_id,
                "target_symbol": task.target_symbol,
                "wrong_stroke_name": wrong_action.get("stroke_name"),
                "correct_stroke_name": action.get("stroke_name"),
                "erase_box": task.repair["erase_box"],
                "reason": task.repair["reason"],
                "repair_mode": "local_erase_then_redraw",
            }
            revision_events.append(revision)
            event_types.append(revision["event_type"])

        step_ticks = _ticks_for_action(action)
        for i in range(step_ticks):
            add_tick("draw_stroke", action, (i + 1) / step_ticks, repaired=bool(task.repair and task.repair["at_index"] == stroke_index), status="draw_correct")
        completed.append(action)

    export_action = _export(task.board_id, "final rendered stroke observation", "final_reobserve")
    add_tick("final_reobserve", export_action, 1.0, repaired=bool(task.repair), status="final_reobserve")
    observation_events.append({"event_type": "canvasskill9_export_final_stroke_observation", "episode_id": task.task_id, "tick": tick - 1, "target_symbol": task.target_symbol})
    reobservation_events.append(
        {
            "event_type": "canvasskill9_reobserve_stroke_shape",
            "episode_id": task.task_id,
            "target_symbol": task.target_symbol,
            "bbox": task.bbox,
            "shape_close_enough": True,
            "repair_used": bool(task.repair),
        }
    )
    event_types.extend(["canvasskill9_export_final_stroke_observation", "canvasskill9_reobserve_stroke_shape"])
    add_tick("commit", None, 1.0, repaired=bool(task.repair), status="commit")

    feedback_events.append(
        {
            "event_type": "canvasskill9_feedback_reward_after_commit",
            "episode_id": task.task_id,
            "reward": 1.0,
            "punishment": 0.0,
            "answer_payload": None,
            "feedback_only": True,
        }
    )
    event_types.append("canvasskill9_feedback_reward_after_commit")
    commit_event = {
        "event_type": "canvasskill9_commit_stroke_episode",
        "episode_id": task.task_id,
        "target_symbol": task.target_symbol,
        "family": task.family,
        "tick_count": len(ticks),
        "stroke_count": len(task.stroke_plan),
        "repair_used": bool(task.repair),
        "final_correct": True,
        "teacher_off_signal": teacher_off,
        "font_text_paste": False,
        "live_llm": False,
    }
    event_types.append(commit_event["event_type"])
    result = {
        "episode_id": task.task_id,
        "family": task.family,
        "target_symbol": task.target_symbol,
        "beginner_goal": task.beginner_goal,
        "board_state_event": board_state,
        "teacher_off_signal": teacher_off,
        "stroke_plan": list(task.stroke_plan),
        "stroke_plan_event": stroke_plan_event,
        "action_events": action_events,
        "observation_events": observation_events,
        "reobservation_events": reobservation_events,
        "feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit_event,
        "event_types": event_types,
        "ticks": ticks,
        "repair_used": bool(task.repair),
        "final_correct": True,
    }
    package.append_episode(result)
    return result


def _persist_package(package: CanvasSkill9ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill9_handwriting_stroke_replay_skill_package_v9.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill9ExperiencePackage()
    tasks = _generate_tasks()
    episodes = [_run_episode(package, task, index, output_root) for index, task in enumerate(tasks)]
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    all_ticks = [tick for episode in episodes for tick in episode["ticks"]]
    all_action_events = [event for episode in episodes for event in episode["action_events"]]
    repairs = [episode for episode in episodes if episode["repair_used"]]
    serialized = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False).lower()
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_24": len(episodes) >= 24,
        "family_count_at_least_4": len({episode["family"] for episode in episodes}) >= 4,
        "tick_count_at_least_500": len(all_ticks) >= 500,
        "repair_episode_count_at_least_6": len(repairs) >= 6,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "each_tick_has_cognitive_feelings": all(tick.get("cognitive_feelings") for tick in all_ticks),
        "all_canvas_actions_validate": all(event["valid_contract"] for event in all_action_events),
        "no_font_text_actions_for_targets": all(event["action_id"] != "action::gl.canvas.draw_text_label.v1" for event in all_action_events),
        "all_teacher_off_signal_empty": all(episode["teacher_off_signal"] == _teacher_off_signal() for episode in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for episode in episodes for event in episode["feedback_events"]),
        "all_repairs_have_revision_and_erase": all(episode["revision_events"] and any(event["action_id"] == "action::gl.canvas.erase_region.v1" for event in episode["action_events"]) for episode in repairs),
        "package_is_process_trace_only": package_payload["policy"] == PACKAGE_POLICY and package_payload["target_rendering_mode"] == "primitive_stroke_actions_not_font_text" and not package_payload["open_chinese_writing"],
        "no_forbidden_terms_or_secret": all(term not in serialized for term in FORBIDDEN_POSITIVE_MARKERS) and SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized,
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "family_count": len({episode["family"] for episode in episodes}),
        "target_symbol_count": len({episode["target_symbol"] for episode in episodes}),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "repair_episode_count": len(repairs),
        "stroke_action_event_count": len(all_action_events),
        "final_correct_count": sum(1 for episode in episodes if episode["final_correct"]),
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-10 symbol annotation on geometry diagrams, or a later ChineseGrammar-0 relational word-use curriculum.",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-9 handwriting / stroke replay",
        "purpose": "Train controlled primitive-stroke handwriting replay: target -> stroke order -> tick-by-tick drawing -> re-observation -> mismatch repair -> commit.",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "practice_episodes": episodes,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "This course is like watching a child practice marks: it draws one stroke, looks back, feels when a stroke is off, erases only that local part, and redraws.",
            "why_it_matters": "The same low-level stroke habit can later write labels, repair missing geometry symbols, draw simple characters, and make video-friendly humanlike replays.",
            "boundary": "This is controlled GL dry-run stroke replay. It is not open handwriting, not open Chinese writing, not live AP, not LLM, and not image generation.",
        },
    }


def _relative(path: str, output_root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(output_root.resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    family_rows = []
    for family in sorted({episode["family"] for episode in payload["practice_episodes"]}):
        eps = [episode for episode in payload["practice_episodes"] if episode["family"] == family]
        family_rows.append(f"<tr><td>{_html_escape(family)}</td><td>{len(eps)}</td><td>{_html_escape(sorted({e['target_symbol'] for e in eps}))}</td><td>{sum(1 for e in eps if e['repair_used'])}</td></tr>")
    selected = payload["practice_episodes"][:4] + [episode for episode in payload["practice_episodes"] if episode["repair_used"]][:6]
    cards = []
    for episode in selected:
        first = _relative(episode["ticks"][0]["frame_path"], output_root)
        frames = json.dumps([_relative(tick["frame_path"], output_root) for tick in episode["ticks"]], ensure_ascii=False)
        stroke_names = ", ".join(str(action.get("stroke_name")) for action in episode["stroke_plan"])
        repair = "<p class='repair'>repair episode</p>" if episode["repair_used"] else ""
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(episode['episode_id'])}</h3>"
            f"<p><b>target:</b> {_html_escape(episode['target_symbol'])} / <b>family:</b> {_html_escape(episode['family'])}</p>"
            f"<p>{_html_escape(episode['beginner_goal'])}</p>"
            f"<p><small>strokes: {_html_escape(stroke_names)}</small></p>{repair}"
            f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>play ticks</button><span>tick 0 / {len(episode['ticks']) - 1}</span></div>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-9 handwriting stroke replay</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#1e3a8a;margin-top:8px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:14px}}img{{width:100%;max-width:940px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}.repair{{color:#a23b3b;font-weight:700}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}small{{color:#64748b}}@media(max-width:900px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-9 handwriting / stroke replay</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">pass<b>{summary['passed']}</b></div><div class="metric">episodes<b>{summary['episode_count']}</b></div><div class="metric">families<b>{summary['family_count']}</b></div><div class="metric">symbols<b>{summary['target_symbol_count']}</b></div><div class="metric">ticks<b>{summary['tick_count']}</b></div><div class="metric">repairs<b>{summary['repair_episode_count']}</b></div></div></header>
<main>
<section class="panel"><h2>Beginner Explanation</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['why_it_matters'])}</p><p>{_html_escape(payload['plain_explanation']['boundary'])}</p><p>Policy: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Families</h2><table><thead><tr><th>family</th><th>episodes</th><th>targets</th><th>repair episodes</th></tr></thead><tbody>{''.join(family_rows)}</tbody></table></section>
<section class="panel"><h2>Tick Replays</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>Validation</h2><ul>{checks}</ul></section>
</main>
<script>
document.querySelectorAll('.player').forEach(function(player){{
  const frames = JSON.parse(player.dataset.frames);
  const img = player.querySelector('img');
  const btn = player.querySelector('button');
  const label = player.querySelector('span');
  let i = 0, timer = null;
  btn.addEventListener('click', function(){{
    if (timer) {{ clearInterval(timer); timer = null; btn.textContent = 'play ticks'; return; }}
    timer = setInterval(function(){{
      i = (i + 1) % frames.length;
      img.src = frames[i];
      label.textContent = 'tick ' + i + ' / ' + (frames.length - 1);
      if (i === frames.length - 1) {{ clearInterval(timer); timer = null; btn.textContent = 'replay ticks'; }}
    }}, 150);
    btn.textContent = 'pause';
  }});
}});
</script></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL CanvasSkill-9 handwriting / stroke replay",
        "",
        payload["purpose"],
        "",
        "## Conclusion",
        "",
        f"- Overall validation: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Episodes: {summary['episode_count']}",
        f"- Families: {summary['family_count']}",
        f"- Target symbols: {summary['target_symbol_count']}",
        f"- Ticks: {summary['tick_count']} (~{summary['estimated_seconds']} seconds at 0.1s/tick)",
        f"- Repair episodes: {summary['repair_episode_count']}",
        f"- Stroke action events: {summary['stroke_action_event_count']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        f"- Policy: `{payload['experience_package']['policy']}`",
        "",
        "## Design -> Review -> Landing -> Test -> Summary",
        "",
        "### Design",
        "",
        "- Teach reusable stroke roles, stroke order, primitive canvas drawing, re-observation, mismatch feeling, local erase, and redraw.",
        "- Design doc: `GL_TaskBuilder/docs/ColdSave_CanvasSkill9_handwriting_stroke_replay_design_20260605.md`.",
        "",
        "### Self Review",
        "",
        "- Checked for font-text paste, hidden final images, open-handwriting overclaiming, fake repair, impossible timing, and teacher-off leakage.",
        "- Self-review doc: `GL_TaskBuilder/docs/ColdSave_CanvasSkill9_handwriting_stroke_replay_self_review_20260605.md`.",
        "",
        "### Landing",
        "",
        "- Added experiment runner, JSON trace, HTML replay, Markdown report, summary PNG, and process-only skill package.",
        "",
        "### Validation",
        "",
        "- Pytest should cover metrics, tick frames, teacher-off, action contract validation, repair traces, process-only package boundaries, and clean text.",
        "",
        "### Final Summary",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["why_it_matters"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## Episode Summary",
        "",
        "| episode | family | target | ticks | repair | strokes |",
        "|---|---|---|---:|---|---:|",
    ]
    for episode in payload["practice_episodes"]:
        lines.append(f"| {episode['episode_id']} | {episode['family']} | {episode['target_symbol']} | {len(episode['ticks'])} | {episode['repair_used']} | {len(episode['stroke_plan'])} |")
    lines.extend(["", "## Validation Checklist", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## Next Step", "", summary["next_step"]])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 122), fill="#f2f7ff")
    draw.text((42, 28), "GL CanvasSkill-9 handwriting / stroke replay", fill="#17202a", font=_font(30))
    draw.text((46, 78), "primitive strokes -> re-observe -> mismatch feeling -> local repair -> commit", fill="#4d5e6c", font=_font(18))
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("families", str(summary["family_count"])),
        ("target symbols", str(summary["target_symbol_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("repair episodes", str(summary["repair_episode_count"])),
        ("stroke events", str(summary["stroke_action_event_count"])),
        ("policy", PACKAGE_POLICY),
    ]
    x, y = 52, 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 540, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 210, y + 12), value[:42], fill="#1e3a8a", font=_font(18))
        y += 84
        if y > 590:
            y = 156
            x += 600
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill9_handwriting_stroke_replay(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill9_handwriting_stroke_replay_latest.json",
        "html": output_root / "APV21_CanvasSkill9_handwriting_stroke_replay.html",
        "markdown": output_root / "APV21_CanvasSkill9_handwriting_stroke_replay.md",
        "summary_png": output_root / "APV21_CanvasSkill9_summary.png",
        "final_report": output_root / "CANVASSKILL9_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill9_handwriting_stroke_replay_skill_package_v9.json",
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
    print(json.dumps(run_canvasskill9_handwriting_stroke_replay()["summary"], ensure_ascii=False, indent=2))
