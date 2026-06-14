from __future__ import annotations

import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4, _teacher_off_signal
from experiments.canvasskill9_handwriting_stroke_replay import _draw_action, _stroke_length
from gl_runtime.canvas_board_contract import build_canvas_action_contract, build_canvas_board_state, validate_canvas_action


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill10_geometry_symbol_annotation"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill10_geometry_symbol_annotation_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill10_geometry_symbol_annotation_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill10_geometry_symbol_annotation_final_summary_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_geometry_symbol_annotation_process_trace_only_v10"
SCHEMA_ID = "gl_canvas_skill_experience_package/v10"
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_POSITIVE_MARKERS = (
    '"font_text_paste": true',
    '"live_llm": true',
    '"live_ap_runtime": true',
    '"open_geometry_solving": true',
    '"open_handwriting": true',
    '"live_desktop_control": true',
    '"live_image_generation": true',
)


@dataclass(frozen=True)
class AnnotationTask:
    task_id: str
    family: str
    relation_cue: str
    board_id: str
    base_actions: tuple[dict[str, Any], ...]
    annotation_actions: tuple[dict[str, Any], ...]
    target_region: tuple[int, int, int, int]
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


def _line(board_id: str, x1: int, y1: int, x2: int, y2: int, *, name: str, role: str, color: str = "#1d4ed8", width: int = 5) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_line.v1",
        board_id,
        {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
        style={"stroke": color, "width": width, "dash": "solid"},
        reason_hint=f"{role}: {name}",
        stroke_name=name,
        stroke_role=role,
    )


def _polyline(board_id: str, points: list[tuple[int, int]], *, name: str, role: str, color: str = "#1d4ed8", width: int = 5) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_polyline.v1",
        board_id,
        {"points": [{"x": x, "y": y} for x, y in points]},
        style={"stroke": color, "width": width, "dash": "solid"},
        reason_hint=f"{role}: {name}",
        stroke_name=name,
        stroke_role=role,
    )


def _arc(board_id: str, cx: int, cy: int, radius: int, start: int, end: int, *, name: str, role: str, color: str = "#1d4ed8", width: int = 5) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_arc.v1",
        board_id,
        {"cx": cx, "cy": cy, "radius": radius, "start_angle": start, "end_angle": end},
        style={"stroke": color, "width": width, "dash": "solid"},
        reason_hint=f"{role}: {name}",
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


def _right_angle_box(board: str, x: int, y: int, size: int = 32, *, color: str = "#dc2626") -> tuple[dict[str, Any], ...]:
    return (
        _line(board, x, y, x + size, y, name="right_angle_h", role="perpendicular_symbol", color=color, width=4),
        _line(board, x + size, y, x + size, y - size, name="right_angle_v", role="perpendicular_symbol", color=color, width=4),
        _line(board, x + size, y - size, x, y - size, name="right_angle_top", role="perpendicular_symbol", color=color, width=4),
    )


def _tick_mark(board: str, x: int, y: int, *, color: str = "#dc2626", name: str = "equal_tick") -> dict[str, Any]:
    return _line(board, x - 12, y + 14, x + 12, y - 14, name=name, role="equal_length_tick", color=color, width=4)


def _parallel_arrow(board: str, x: int, y: int, *, color: str = "#dc2626", name: str = "parallel_arrow") -> dict[str, Any]:
    return _polyline(board, [(x - 18, y + 8), (x, y - 10), (x + 18, y + 8)], name=name, role="parallel_arrow", color=color, width=4)


def _primitive_one(board: str, x: int, y: int, *, color: str = "#dc2626") -> tuple[dict[str, Any], ...]:
    return (
        _line(board, x, y + 4, x + 12, y, name="angle_label_one_head", role="primitive_digit_label", color=color, width=4),
        _line(board, x + 12, y, x + 12, y + 38, name="angle_label_one_body", role="primitive_digit_label", color=color, width=4),
    )


def _angle_arc_between_rays(
    board: str,
    cx: int,
    cy: int,
    ray_a_end: tuple[int, int],
    ray_b_end: tuple[int, int],
    *,
    radius: int = 54,
    name: str = "angle_arc",
    role: str = "angle_arc",
    color: str = "#dc2626",
    width: int = 4,
) -> dict[str, Any]:
    def angle_to(point: tuple[int, int]) -> float:
        return (math.degrees(math.atan2(point[1] - cy, point[0] - cx)) + 360.0) % 360.0

    a1 = angle_to(ray_a_end)
    a2 = angle_to(ray_b_end)
    start, end = sorted((a1, a2))
    if end - start > 180:
        start, end = end, start + 360
    return _arc(board, cx, cy, radius, int(round(start)), int(round(end)), name=name, role=role, color=color, width=width)


def _generate_tasks(round_count: int = 10) -> list[AnnotationTask]:
    tasks: list[AnnotationTask] = []
    for round_index in range(round_count):
        r = round_index + 1
        ox = 12 * round_index
        board = f"board.canvasskill10.r{r:02d}.perp"
        base = (
            _line(board, 170 + ox, 400, 640 + ox, 400, name="base_AB", role="base_geometry", color="#111827", width=4),
            _line(board, 350 + ox, 130, 350 + ox, 400, name="drop_PH", role="base_geometry", color="#111827", width=4),
        )
        wrong = _right_angle_box(board, 380 + ox, 400, color="#be123c")[0]
        repair = _repair(wrong, (370 + ox, 355, 430 + ox, 415), "right-angle box placed beside the foot; erase and redraw at the foot", 0) if r % 3 == 1 else None
        tasks.append(
            AnnotationTask(
                f"canvasskill10_r{r:02d}_perpendicular_symbol",
                "perpendicular_symbol",
                "PH perpendicular AB at H; mark the right angle at H.",
                board,
                base,
                _right_angle_box(board, 350 + ox, 400),
                (330 + ox, 350, 395 + ox, 415),
                repair,
            )
        )

        board = f"board.canvasskill10.r{r:02d}.equal"
        base = (
            _line(board, 180 + ox, 260, 380 + ox, 260, name="segment_AM", role="base_geometry", color="#111827", width=4),
            _line(board, 380 + ox, 260, 580 + ox, 260, name="segment_MB", role="base_geometry", color="#111827", width=4),
            _line(board, 380 + ox, 120, 380 + ox, 430, name="median_CM", role="base_geometry", color="#64748b", width=3),
        )
        wrong = _tick_mark(board, 470 + ox, 260, color="#be123c", name="wrong_equal_tick")
        repair = _repair(wrong, (450 + ox, 235, 500 + ox, 292), "second tick drifts away from segment midpoint; erase and redraw balanced tick", 1) if r % 3 == 2 else None
        tasks.append(
            AnnotationTask(
                f"canvasskill10_r{r:02d}_equal_length_ticks",
                "equal_length_ticks",
                "AM equals MB; draw matching tick marks on both halves.",
                board,
                base,
                (_tick_mark(board, 280 + ox, 260, name="tick_AM"), _tick_mark(board, 480 + ox, 260, name="tick_MB")),
                (250 + ox, 220, 510 + ox, 300),
                repair,
            )
        )

        board = f"board.canvasskill10.r{r:02d}.parallel"
        base = (
            _line(board, 160 + ox, 210, 660 + ox, 210, name="line_l", role="base_geometry", color="#111827", width=4),
            _line(board, 190 + ox, 360, 690 + ox, 360, name="line_m", role="base_geometry", color="#111827", width=4),
            _line(board, 310 + ox, 120, 520 + ox, 450, name="transversal_t", role="base_geometry", color="#64748b", width=3),
        )
        wrong = _parallel_arrow(board, 370 + ox, 330, color="#be123c", name="wrong_parallel_arrow")
        repair = _repair(wrong, (340 + ox, 300, 405 + ox, 358), "parallel arrow is not on the target line; erase and redraw on line m", 1) if r % 3 == 0 else None
        tasks.append(
            AnnotationTask(
                f"canvasskill10_r{r:02d}_parallel_arrows",
                "parallel_arrow_marks",
                "Lines l and m are parallel; mark both lines with small arrow strokes.",
                board,
                base,
                (_parallel_arrow(board, 360 + ox, 210, name="arrow_l"), _parallel_arrow(board, 390 + ox, 360, name="arrow_m")),
                (325 + ox, 180, 430 + ox, 390),
                repair,
            )
        )

        board = f"board.canvasskill10.r{r:02d}.angle"
        base = (
            _line(board, 260 + ox, 410, 650 + ox, 410, name="ray_a", role="base_geometry", color="#111827", width=4),
            _line(board, 260 + ox, 410, 510 + ox, 180, name="ray_b", role="base_geometry", color="#111827", width=4),
        )
        angle_marks = (
            _angle_arc_between_rays(board, 260 + ox, 410, (650 + ox, 410), (510 + ox, 180), radius=54),
            *_primitive_one(board, 350 + ox, 334),
        )
        wrong = _arc(board, 260 + ox, 410, 72, 35, 95, name="wrong_side_arc", role="angle_arc_wrong_side", color="#be123c", width=4)
        repair = _repair(wrong, (250 + ox, 385, 335 + ox, 485), "arc appears on the wrong side of the angle; erase only the wrong annotation layer and redraw inside the target angle", 0) if r % 2 == 0 else None
        tasks.append(
            AnnotationTask(
                f"canvasskill10_r{r:02d}_angle_label",
                "angle_label_and_repair",
                "Mark angle 1 with an arc and a primitive digit label.",
                board,
                base,
                angle_marks,
                (250 + ox, 320, 390 + ox, 430),
                repair,
            )
        )
    return tasks


def _ticks_for_action(action: dict[str, Any]) -> int:
    if action["action_id"] == "action::gl.canvas.export_observation.v1":
        return 1
    if action["action_id"] == "action::gl.canvas.erase_region.v1":
        return 3
    return max(5, min(10, int(_stroke_length(action) // 38) + 5))


def _draw_completed(draw: ImageDraw.ImageDraw, actions: list[dict[str, Any]]) -> None:
    for action in actions:
        if action["action_id"] not in {"action::gl.canvas.export_observation.v1", "action::gl.canvas.erase_region.v1"}:
            _draw_action(draw, action, 1.0)


def _focus_for(action: dict[str, Any] | None, region: tuple[int, int, int, int]) -> dict[str, Any]:
    if action is None:
        x1, y1, x2, y2 = region
        return {"x": int((x1 + x2) / 2), "y": int((y1 + y2) / 2), "label": "annotation_region"}
    geo = action.get("geometry") or {}
    if "x1" in geo:
        return {"x": int((geo["x1"] + geo["x2"]) / 2), "y": int((geo["y1"] + geo["y2"]) / 2), "label": action.get("stroke_name", "line")}
    if "points" in geo and geo["points"]:
        xs = [p["x"] for p in geo["points"]]
        ys = [p["y"] for p in geo["points"]]
        return {"x": int(sum(xs) / len(xs)), "y": int(sum(ys) / len(ys)), "label": action.get("stroke_name", "polyline")}
    if "cx" in geo:
        return {"x": int(geo["cx"]), "y": int(geo["cy"]), "label": action.get("stroke_name", "arc")}
    return {"x": 420, "y": 300, "label": "annotation"}


def _feelings(stage: str, *, mismatch: bool = False, progress: float = 0.0, repaired: bool = False) -> dict[str, float]:
    return {
        "relation_mark_grasp": 0.88 if stage != "observe" else 0.55,
        "stroke_reuse_confidence": _round4(0.52 + 0.36 * progress) if not mismatch else 0.38,
        "mark_location_alignment": 0.92 if repaired else (0.28 if mismatch else _round4(0.55 + 0.30 * progress)),
        "diagram_clarity": 0.90 if stage == "commit" else 0.62,
        "mismatch_pressure": 0.78 if mismatch else 0.10,
        "revision_readiness": 0.84 if mismatch else 0.16,
    }


def _thought_cloud(stage: str, action: dict[str, Any] | None, *, mismatch: bool = False) -> list[str]:
    if stage == "observe":
        return ["read relation cue", "look at base figure", "choose a small annotation mark"]
    if mismatch:
        return ["mark is on the wrong place", "erase only the mark", "redraw with the same relation intent"]
    if stage == "commit":
        return ["re-observe whole diagram", "relation mark is visible", "commit annotation trace"]
    if action is None:
        return ["export diagram observation", "check mark location", "keep relation evidence visible"]
    return [f"draw {action.get('stroke_name', 'mark')}", f"role: {action.get('stroke_role', 'annotation')}", "annotation uses primitive strokes"]


def _inner_picture(stage: str, task: AnnotationTask, focus: dict[str, Any], *, mismatch: bool = False) -> str:
    if mismatch:
        return f"内心画面：读到关系线索“{task.relation_cue}”，视焦点锁定放错位置的 {focus['label']} 标记。"
    return f"内心画面：读到关系线索“{task.relation_cue}”，视焦点落在 {focus['label']} 标注区域。"


def _action_cn(action: dict[str, Any] | None) -> str:
    if action is None:
        return "观察画面"
    names = {
        "right_angle_h": "画直角框横边",
        "right_angle_v": "画直角框竖边",
        "right_angle_top": "补齐直角框",
        "tick_AM": "给 AM 画等长刻痕",
        "tick_MB": "给 MB 画等长刻痕",
        "arrow_l": "给第一条平行线画箭头",
        "arrow_m": "给第二条平行线画箭头",
        "angle_arc": "画角内弧",
        "angle_label_one_head": "写数字 1 的起笔",
        "angle_label_one_body": "写数字 1 的竖笔",
        "wrong_side_arc": "错误示范：弧画到外侧",
        "wrong_equal_tick": "错误示范：刻痕偏位",
        "wrong_parallel_arrow": "错误示范：箭头偏位",
        "local_erase": "局部擦除错误符号",
        "export_observation": "导出观察画面",
    }
    return names.get(str(action.get("stroke_name") or ""), str(action.get("stroke_name") or action.get("action_id") or "动作"))


def _render_frame(output_root: Path, episode_id: str, tick_index: int, task: AnnotationTask, completed: list[dict[str, Any]], current: dict[str, Any] | None, progress: float, stage: str, *, mismatch: bool = False) -> str:
    frame_dir = output_root / "tick_frames" / episode_id
    frame_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (980, 620), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((20, 20, 960, 600), radius=12, fill="#ffffff", outline="#d9e2ec", width=2)
    draw.text((42, 36), "CanvasSkill-10 几何符号标注课", fill="#17202a", font=_font(22))
    draw.text((42, 66), f"技能族: {task.family}", fill="#475569", font=_font(16))
    draw.text((42, 92), _relation_cn(task.relation_cue)[:90], fill="#64748b", font=_font(14))
    for x in range(80, 920, 40):
        draw.line((x, 130, x, 540), fill="#f1f5f9", width=1)
    for y in range(140, 540, 40):
        draw.line((60, y, 925, y), fill="#f1f5f9", width=1)
    x1, y1, x2, y2 = task.target_region
    draw.rectangle((x1, y1, x2, y2), outline="#cbd5e1", width=1)
    _draw_completed(draw, list(task.base_actions))
    _draw_completed(draw, completed)
    if current is not None and current["action_id"] == "action::gl.canvas.erase_region.v1":
        geo = current.get("geometry") or {}
        draw.rectangle((geo["x1"], geo["y1"], geo["x2"], geo["y2"]), outline="#be123c", width=2)
        draw.line((geo["x1"], geo["y1"], geo["x2"], geo["y2"]), fill="#be123c", width=1)
    elif current is not None and current["action_id"] != "action::gl.canvas.export_observation.v1":
        _draw_action(draw, current, progress)
    focus = _focus_for(current, task.target_region)
    if stage != "commit":
        color = "#be123c" if mismatch else "#60a5fa"
        draw.ellipse((focus["x"] - 18, focus["y"] - 18, focus["x"] + 18, focus["y"] + 18), outline=color, width=2)
    draw.text((42, 560), f"tick {tick_index:03d} / 阶段={stage} / 1 tick ~= 0.1s / {_action_cn(current)}", fill="#64748b", font=_font(14))
    path = frame_dir / f"tick_{tick_index:03d}.png"
    image.save(path)
    return str(path.resolve())


class CanvasSkill10ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.relation_cue_events: list[dict[str, Any]] = []
        self.annotation_plan_events: list[dict[str, Any]] = []
        self.annotation_action_events: list[dict[str, Any]] = []
        self.observation_events: list[dict[str, Any]] = []
        self.reobservation_events: list[dict[str, Any]] = []
        self.feeling_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, result: dict[str, Any]) -> None:
        self.practice_events.append(
            {
                "event_type": "canvasskill10_teacher_off_annotation_practice",
                "episode_id": result["episode_id"],
                "family": result["family"],
                "relation_cue": result["relation_cue"],
                "tick_count": len(result["ticks"]),
                "annotation_stroke_count": len(result["annotation_actions"]),
                "repair_used": result["repair_used"],
                "final_correct": result["final_correct"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "geometry_annotation_process_trace_only_not_open_solver",
            }
        )
        self.relation_cue_events.append(result["relation_cue_event"])
        self.annotation_plan_events.append(result["annotation_plan_event"])
        self.annotation_action_events.extend(result["action_events"])
        self.observation_events.extend(result["observation_events"])
        self.reobservation_events.extend(result["reobservation_events"])
        self.feeling_events.extend(result["feeling_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        count = len(self.practice_events)
        return {
            "episode_count": count,
            "family_count": len({row["family"] for row in self.practice_events}),
            "repair_episode_count": sum(1 for row in self.practice_events if row["repair_used"]),
            "final_correct_count": sum(1 for row in self.practice_events if row["final_correct"]),
            "annotation_action_event_count": len(self.annotation_action_events),
            "revision_event_count": len(self.revision_events),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-10 geometry symbol annotation",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "live_ap_runtime": False,
            "live_llm": False,
            "live_desktop_control": False,
            "live_image_generation": False,
            "open_geometry_solving": False,
            "open_handwriting": False,
            "annotation_rendering_mode": "primitive_stroke_actions_not_font_text",
            "contract": self.contract,
            "canvasskill10_practice_events": self.practice_events,
            "canvasskill10_relation_cue_events": self.relation_cue_events,
            "canvasskill10_annotation_plan_events": self.annotation_plan_events,
            "canvasskill10_annotation_action_events": self.annotation_action_events,
            "canvasskill10_observation_events": self.observation_events,
            "canvasskill10_reobservation_events": self.reobservation_events,
            "canvasskill10_feeling_events": self.feeling_events,
            "canvasskill10_revision_events": self.revision_events,
            "canvasskill10_feedback_events": self.feedback_events,
            "canvasskill10_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "base geometry -> relation cue -> annotation plan -> primitive stroke mark -> reobserve -> repair or commit",
                "reused_skill": "CanvasSkill-9 stroke replay reused inside geometry diagrams",
                "rendering_fix": "base figure is redrawn as a stable background layer; local erase only removes GL annotation marks",
                "not_a_solver": "controlled annotation trace, not arbitrary geometry proof or open solving",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _action_event(episode_id: str, tick: int, action: dict[str, Any], progress: float, status: str) -> dict[str, Any]:
    valid, error = validate_canvas_action(action)
    return {
        "tick": tick,
        "event_type": "canvasskill10_execute_annotation_action_tick",
        "episode_id": episode_id,
        "action_id": action["action_id"],
        "stroke_name": action.get("stroke_name"),
        "stroke_role": action.get("stroke_role"),
        "progress": _round4(progress),
        "status": status,
        "valid_contract": valid,
        "validation_error": error,
        "font_text_paste": False,
        "live_effect_executed": False,
    }


def _run_episode(package: CanvasSkill10ExperiencePackage, task: AnnotationTask, index: int, output_root: Path) -> dict[str, Any]:
    board_state = build_canvas_board_state(task.board_id, 980, 620, "#ffffff")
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

    relation_cue_event = {"event_type": "canvasskill10_read_relation_cue", "episode_id": task.task_id, "family": task.family, "relation_cue": task.relation_cue, "teacher_off_signal": teacher_off}
    annotation_plan_event = {
        "event_type": "canvasskill10_build_annotation_plan",
        "episode_id": task.task_id,
        "family": task.family,
        "annotation_strokes": [{"index": i, "stroke_name": action.get("stroke_name"), "stroke_role": action.get("stroke_role")} for i, action in enumerate(task.annotation_actions)],
        "plan_source": "controlled_relation_cue_to_primitive_stroke_annotation",
        "precomputed_final_image": False,
    }
    event_types.extend([relation_cue_event["event_type"], annotation_plan_event["event_type"]])

    def add_tick(stage: str, action: dict[str, Any] | None, progress: float, *, mismatch: bool = False, repaired: bool = False, status: str = "observe") -> None:
        nonlocal tick
        focus = _focus_for(action, task.target_region)
        frame = _render_frame(output_root, task.task_id, tick, task, completed, action, progress, stage, mismatch=mismatch)
        feelings = _feelings(stage, mismatch=mismatch, progress=progress, repaired=repaired)
        ticks.append(
            {
                "tick": tick,
                "time_seconds": _round4(tick * 0.1),
                "frame_path": frame,
                "stage": stage,
                "action_id": action.get("action_id") if action else None,
                "stroke_name": action.get("stroke_name") if action else None,
                "public_inner_picture": _inner_picture(stage, task, focus, mismatch=mismatch),
                "thought_cloud": _thought_cloud(stage, action, mismatch=mismatch),
                "cognitive_feelings": feelings,
                "teacher_off_signal": teacher_off,
                "llm_enabled": False,
                "live_ap_runtime": False,
            }
        )
        feeling_events.append({"event_type": "canvasskill10_cognitive_feeling_tick", "episode_id": task.task_id, "tick": tick, "stage": stage, "feelings": feelings, "mismatch": mismatch})
        if action is not None:
            event = _action_event(task.task_id, tick, action, progress, status)
            action_events.append(event)
            event_types.append(event["event_type"])
        tick += 1

    for _ in range(2):
        add_tick("observe", None, 0.0)

    export_base = _export(task.board_id, "observe base geometry before annotation", "base_observe")
    add_tick("base_reobserve", export_base, 1.0)
    observation_events.append({"event_type": "canvasskill10_export_base_geometry_observation", "episode_id": task.task_id, "tick": tick - 1})
    event_types.append("canvasskill10_export_base_geometry_observation")

    for stroke_index, action in enumerate(task.annotation_actions):
        if task.repair and task.repair["at_index"] == stroke_index:
            wrong = task.repair["wrong_action"]
            for i in range(_ticks_for_action(wrong)):
                add_tick("wrong_annotation", wrong, (i + 1) / _ticks_for_action(wrong), status="wrong_annotation")
            completed.append(wrong)
            wrong_export = _export(task.board_id, "observe misplaced annotation", "wrong_reobserve")
            add_tick("wrong_reobserve", wrong_export, 1.0, mismatch=True, status="wrong_reobserve")
            observation_events.append({"event_type": "canvasskill10_export_wrong_annotation_observation", "episode_id": task.task_id, "tick": tick - 1})
            event_types.append("canvasskill10_export_wrong_annotation_observation")
            add_tick("mismatch_feeling", None, 1.0, mismatch=True, status="mismatch")
            erase_action = _erase(task.board_id, task.repair["erase_box"], task.repair["reason"])
            if wrong in completed:
                completed.remove(wrong)
            for i in range(_ticks_for_action(erase_action)):
                add_tick("local_erase", erase_action, (i + 1) / _ticks_for_action(erase_action), mismatch=True, status="erase")
            revision = {
                "event_type": "canvasskill10_local_annotation_repair",
                "episode_id": task.task_id,
                "family": task.family,
                "wrong_stroke_name": wrong.get("stroke_name"),
                "correct_stroke_name": action.get("stroke_name"),
                "erase_box": task.repair["erase_box"],
                "reason": task.repair["reason"],
                "repair_mode": "local_erase_then_redraw",
            }
            revision_events.append(revision)
            event_types.append(revision["event_type"])
        steps = _ticks_for_action(action)
        for i in range(steps):
            add_tick("draw_annotation", action, (i + 1) / steps, repaired=bool(task.repair and task.repair["at_index"] == stroke_index), status="draw_correct")
        completed.append(action)

    final_export = _export(task.board_id, "final annotated diagram observation", "final_reobserve")
    add_tick("final_reobserve", final_export, 1.0, repaired=bool(task.repair), status="final_reobserve")
    observation_events.append({"event_type": "canvasskill10_export_final_annotation_observation", "episode_id": task.task_id, "tick": tick - 1})
    reobservation_events.append({"event_type": "canvasskill10_reobserve_annotation_shape", "episode_id": task.task_id, "family": task.family, "mark_visible": True, "repair_used": bool(task.repair)})
    event_types.extend(["canvasskill10_export_final_annotation_observation", "canvasskill10_reobserve_annotation_shape"])
    add_tick("commit", None, 1.0, repaired=bool(task.repair), status="commit")
    feedback_events.append({"event_type": "canvasskill10_feedback_reward_after_commit", "episode_id": task.task_id, "reward": 1.0, "punishment": 0.0, "answer_payload": None, "feedback_only": True})
    event_types.append("canvasskill10_feedback_reward_after_commit")
    commit_event = {
        "event_type": "canvasskill10_commit_annotation_episode",
        "episode_id": task.task_id,
        "family": task.family,
        "tick_count": len(ticks),
        "annotation_stroke_count": len(task.annotation_actions),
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
        "relation_cue": task.relation_cue,
        "teacher_off_signal": teacher_off,
        "board_state_event": board_state,
        "base_actions": list(task.base_actions),
        "annotation_actions": list(task.annotation_actions),
        "relation_cue_event": relation_cue_event,
        "annotation_plan_event": annotation_plan_event,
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


def _persist_package(package: CanvasSkill10ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill10_geometry_symbol_annotation_skill_package_v10.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path, *, round_count: int = 10) -> dict[str, Any]:
    package = CanvasSkill10ExperiencePackage()
    tasks = _generate_tasks(round_count)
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
        "tick_count_at_least_600": len(all_ticks) >= 600,
        "repair_episode_count_at_least_6": len(repairs) >= 6,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "each_tick_has_cognitive_feelings": all(tick.get("cognitive_feelings") for tick in all_ticks),
        "all_canvas_actions_validate": all(event["valid_contract"] for event in all_action_events),
        "no_text_label_actions_for_annotations": all(event["action_id"] != "action::gl.canvas.draw_text_label.v1" for event in all_action_events),
        "all_teacher_off_signal_empty": all(episode["teacher_off_signal"] == _teacher_off_signal() for episode in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for episode in episodes for event in episode["feedback_events"]),
        "all_repairs_have_revision_and_erase": all(episode["revision_events"] and any(event["action_id"] == "action::gl.canvas.erase_region.v1" for event in episode["action_events"]) for episode in repairs),
        "package_is_process_trace_only": package_payload["policy"] == PACKAGE_POLICY and package_payload["annotation_rendering_mode"] == "primitive_stroke_actions_not_font_text" and not package_payload["open_geometry_solving"],
        "no_forbidden_terms_or_secret": all(term not in serialized for term in FORBIDDEN_POSITIVE_MARKERS) and SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized,
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "family_count": len({episode["family"] for episode in episodes}),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "repair_episode_count": len(repairs),
        "annotation_action_event_count": len(all_action_events),
        "final_correct_count": sum(1 for episode in episodes if episode["final_correct"]),
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-11 combined controlled geometry problem replay.",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-10 geometry symbol annotation",
        "purpose": "把基础笔画迁移到几何图上：读关系线索、规划符号位置、画小标记、再观察、发现错位后局部修订。",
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
            "for_beginner": "这一课让 GL 像学生在草稿纸上一样，用小笔画给几何图加符号：直角框、等长刻痕、平行箭头、角内弧和数字标记。",
            "why_it_matters": "它把“会画笔画”连接到“能辅助做几何题”。以后几何证明可以先画关系标记，再回看图，把可见证据接到证明草稿里。",
            "boundary": "这是 GL 受控标注回放，不是任意几何题求解，不是 AP-Core 证明，不是 live AP，也没有调用 LLM 或生图。",
        },
    }


def _relative(path: str, output_root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(output_root.resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


FAMILY_CN = {
    "perpendicular_symbol": "垂直关系：在垂足处画直角框",
    "equal_length_ticks": "等长关系：在线段上画等长刻痕",
    "parallel_arrow_marks": "平行关系：给平行线画小箭头",
    "angle_label_and_repair": "角标关系：画角内弧并手写数字标记",
}


def _relation_cn(text: str) -> str:
    translations = {
        "PH perpendicular AB at H; mark the right angle at H.": "已知 PH 垂直 AB，垂足为 H；需要在 H 处画出直角符号。",
        "AM equals MB; draw matching tick marks on both halves.": "已知 AM = MB；需要在两段线段上画匹配的等长刻痕。",
        "Lines l and m are parallel; mark both lines with small arrow strokes.": "已知直线 l 与 m 平行；需要给两条线分别画小箭头标记。",
        "Mark angle 1 with an arc and a primitive digit label.": "需要用角内弧标出角，并用基础笔画写出数字 1。",
    }
    return translations.get(text, text)


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    family_rows = []
    for family in sorted({episode["family"] for episode in payload["practice_episodes"]}):
        eps = [episode for episode in payload["practice_episodes"] if episode["family"] == family]
        family_rows.append(f"<tr><td>{_html_escape(FAMILY_CN.get(family, family))}</td><td>{len(eps)}</td><td>{sum(1 for e in eps if e['repair_used'])}</td></tr>")
    selected = payload["practice_episodes"][:4] + [episode for episode in payload["practice_episodes"] if episode["repair_used"]][:6]
    cards = []
    for episode in selected:
        first = _relative(episode["ticks"][0]["frame_path"], output_root)
        frames = json.dumps([_relative(tick["frame_path"], output_root) for tick in episode["ticks"]], ensure_ascii=False)
        marks = ", ".join(str(action.get("stroke_name")) for action in episode["annotation_actions"])
        repair = "<p class='repair'>本题包含修订：先画错，再观察违和感，局部擦除并补画正确符号。</p>" if episode["repair_used"] else ""
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(episode['episode_id'])}</h3>"
            f"<p><b>技能族：</b>{_html_escape(FAMILY_CN.get(episode['family'], episode['family']))}</p>"
            f"<p>{_html_escape(_relation_cn(episode['relation_cue']))}</p>"
            f"<p><small>本轮使用的基础笔画：{_html_escape(marks)}</small></p>{repair}"
            f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(episode['ticks']) - 1}</span></div>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-10 几何符号标注课</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#1e3a8a;margin-top:8px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(540px,1fr));gap:14px}}img{{width:100%;max-width:980px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}.repair{{color:#a23b3b;font-weight:700}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}small{{color:#64748b}}@media(max-width:900px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-10 几何符号标注课</h1><p>这一课训练 GL 把“关系线索”转成画板上的小符号：先看图，再决定标注位置，一笔一划画出直角框、等长刻痕、平行箭头和角标；如果发现画错，就只擦自己的符号层并重画。</p>
<div class="metrics"><div class="metric">验收<b>{summary['passed']}</b></div><div class="metric">练习轮次<b>{summary['episode_count']}</b></div><div class="metric">技能族<b>{summary['family_count']}</b></div><div class="metric">tick 数<b>{summary['tick_count']}</b></div><div class="metric">修订轮次<b>{summary['repair_episode_count']}</b></div><div class="metric">笔画事件<b>{summary['annotation_action_event_count']}</b></div></div></header>
<main>
<section class="panel"><h2>给第一次看的人</h2><p>这不是在粘贴文字或直接调用几何求解器，而是在复用 CanvasSkill-9 学到的基础笔画，把几何关系画成可再次观察的视觉标记。</p><p>价值在于：未来做几何题时，GL/AP 可以先画辅助线和关系符号，再回看图像，把“我画出来的证据”用于后续证明草稿。</p><p>边界：这是 GL 受控回放证据，不是任意几何题求解，不是 AP-Core 真实证明，也没有调用 LLM、桌面控制或生图。</p><p>过程包策略：<code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>技能统计</h2><table><thead><tr><th>技能族</th><th>练习轮次</th><th>含修订轮次</th></tr></thead><tbody>{''.join(family_rows)}</tbody></table></section>
<section class="panel"><h2>Tick 连续回放</h2><p>点击每张卡片的“播放 tick”，可以看到它按 0.1 秒/tick 的节奏观察、落笔、发现不对、局部修订、再提交。</p><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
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
      if (i === frames.length - 1) {{ clearInterval(timer); timer = null; btn.textContent = '重新播放'; }}
    }}, 150);
    btn.textContent = '暂停';
  }});
}});
</script></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL CanvasSkill-10 geometry symbol annotation",
        "",
        payload["purpose"],
        "",
        "## Conclusion",
        "",
        f"- Overall validation: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- Episodes: {summary['episode_count']}",
        f"- Families: {summary['family_count']}",
        f"- Ticks: {summary['tick_count']} (~{summary['estimated_seconds']} seconds at 0.1s/tick)",
        f"- Repair episodes: {summary['repair_episode_count']}",
        f"- Annotation action events: {summary['annotation_action_event_count']}",
        f"- Experience package: `{summary['experience_package_path']}`",
        f"- Policy: `{payload['experience_package']['policy']}`",
        "",
        "## Design -> Review -> Landing -> Test -> Summary",
        "",
        "### Design",
        "",
        "- Transfer stroke replay into geometry diagrams: relation cue, annotation plan, primitive mark, re-observation, and repair.",
        "- Design doc: `GL_TaskBuilder/docs/ColdSave_CanvasSkill10_geometry_symbol_annotation_design_20260605.md`.",
        "",
        "### Self Review",
        "",
        "- Checked for pasted labels, open-geometry overclaiming, fake repair, teacher-off leakage, and live integration confusion.",
        "- Self-review doc: `GL_TaskBuilder/docs/ColdSave_CanvasSkill10_geometry_symbol_annotation_self_review_20260605.md`.",
        "",
        "### Landing",
        "",
        "- Added experiment runner, JSON trace, HTML replay, Markdown report, summary PNG, and process-only skill package.",
        "",
        "### Validation",
        "",
        "- Pytest should cover metrics, tick frames, teacher-off, action contract validation, repair traces, no text labels, and clean boundaries.",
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
        "| episode | family | ticks | repair | annotation strokes |",
        "|---|---|---:|---|---:|",
    ]
    for episode in payload["practice_episodes"]:
        lines.append(f"| {episode['episode_id']} | {episode['family']} | {len(episode['ticks'])} | {episode['repair_used']} | {len(episode['annotation_actions'])} |")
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
    draw.text((42, 28), "GL CanvasSkill-10 geometry symbol annotation", fill="#17202a", font=_font(30))
    draw.text((46, 78), "relation cue -> primitive annotation mark -> reobserve -> repair -> commit", fill="#4d5e6c", font=_font(18))
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("families", str(summary["family_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("repair episodes", str(summary["repair_episode_count"])),
        ("annotation actions", str(summary["annotation_action_event_count"])),
        ("policy", PACKAGE_POLICY),
    ]
    x, y = 52, 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 540, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 220, y + 12), value[:42], fill="#1e3a8a", font=_font(18))
        y += 84
        if y > 590:
            y = 156
            x += 600
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill10_geometry_symbol_annotation(output_dir: str | Path | None = None, *, round_count: int = 10) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    frame_root = output_root / "tick_frames"
    if frame_root.exists():
        shutil.rmtree(frame_root)
    payload = _build_payload(output_root, round_count=round_count)
    files = {
        "json": output_root / "canvasskill10_geometry_symbol_annotation_latest.json",
        "html": output_root / "APV21_CanvasSkill10_geometry_symbol_annotation.html",
        "markdown": output_root / "APV21_CanvasSkill10_geometry_symbol_annotation.md",
        "summary_png": output_root / "APV21_CanvasSkill10_summary.png",
        "final_report": output_root / "CANVASSKILL10_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill10_geometry_symbol_annotation_skill_package_v10.json",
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
    print(json.dumps(run_canvasskill10_geometry_symbol_annotation()["summary"], ensure_ascii=False, indent=2))
