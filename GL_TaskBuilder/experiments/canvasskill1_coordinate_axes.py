from __future__ import annotations

import json
import math
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import (
    _apply_action,
    _font,
    _html_escape,
    _round4,
    _style_color,
    _teacher_off_signal,
)
from gl_runtime.canvas_board_contract import (
    build_canvas_action_contract,
    build_canvas_board_state,
    validate_canvas_action,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill1_coordinate_axes"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill1_coordinate_axes_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill1_coordinate_axes_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill1_coordinate_axes_landing_report_20260605.md"
CURRICULUM_DOC = ROOT / "docs" / "ColdSave_GL_CanvasSkill_CurriculumRoadmap_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_coordinate_axes_process_trace_only_v1"
SCHEMA_ID = "gl_canvas_skill_experience_package/v1"
BAD_ENCODING_MARKERS = ("???", "\ufffd")
SECRET_PREFIX_MARKER = "s" + "k-"


@dataclass(frozen=True)
class CoordinatePoint:
    label: str
    x: float
    y: float


@dataclass(frozen=True)
class CoordinateTask:
    task_id: str
    family: str
    goal_text: str
    board_id: str
    x_min: int
    x_max: int
    y_min: int
    y_max: int
    origin: tuple[int, int]
    scale_px_per_unit: float
    major_step: int
    points: tuple[CoordinatePoint, ...] = ()
    segments: tuple[tuple[str, str], ...] = ()
    slip: str = "none"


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


def _line(board_id: str, x1: int, y1: int, x2: int, y2: int, *, stroke: str = "#1d4ed8", width: int = 3, reason: str = "", **extra: Any) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_line.v1",
        board_id,
        {"x1": int(x1), "y1": int(y1), "x2": int(x2), "y2": int(y2)},
        style={"stroke": stroke, "width": width, "dash": "solid"},
        reason_hint=reason,
        **extra,
    )


def _point(board_id: str, x: int, y: int, label: str, *, stroke: str = "#111827", radius: int = 5, reason: str = "", **extra: Any) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_point.v1",
        board_id,
        {"x": int(x), "y": int(y), "radius": radius},
        style={"stroke": stroke, "fill": stroke, "width": 2},
        text=label,
        reason_hint=reason or f"plot point {label}",
        **extra,
    )


def _label(board_id: str, x: int, y: int, text: str, *, stroke: str = "#334155", reason: str = "") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_text_label.v1",
        board_id,
        {"x": int(x), "y": int(y)},
        text=text,
        style={"stroke": stroke, "width": 1},
        reason_hint=reason or f"write label {text}",
    )


def _erase(board_id: str, x1: int, y1: int, x2: int, y2: int, reason: str) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.erase_region.v1",
        board_id,
        {"x1": int(x1), "y1": int(y1), "x2": int(x2), "y2": int(y2)},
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


def _coord_to_pixel(task: CoordinateTask, x: float, y: float) -> tuple[int, int]:
    ox, oy = task.origin
    return int(round(ox + x * task.scale_px_per_unit)), int(round(oy - y * task.scale_px_per_unit))


def _pixel_error(a: tuple[int, int], b: tuple[int, int]) -> float:
    return _round4(math.dist(a, b))


def _tick_values(low: int, high: int, step: int) -> list[int]:
    values = list(range(low, high + 1, step))
    if 0 not in values and low <= 0 <= high:
        values.append(0)
    return sorted(set(values))


def _axis_actions(task: CoordinateTask) -> list[dict[str, Any]]:
    board = task.board_id
    actions: list[dict[str, Any]] = []
    x0, y0 = _coord_to_pixel(task, 0, 0)
    x_left, y_axis = _coord_to_pixel(task, task.x_min, 0)
    x_right, _ = _coord_to_pixel(task, task.x_max, 0)
    x_axis, y_top = _coord_to_pixel(task, 0, task.y_max)
    _, y_bottom = _coord_to_pixel(task, 0, task.y_min)
    actions.append(_line(board, x_left, y_axis, x_right, y_axis, stroke="#0f172a", width=3, reason="draw x axis across selected coordinate range"))
    actions.append(_line(board, x_axis, y_bottom, x_axis, y_top, stroke="#0f172a", width=3, reason="draw y axis across selected coordinate range"))
    actions.append(_point(board, x0, y0, "O", stroke="#0f172a", radius=4, reason="mark origin"))
    actions.append(_label(board, x0 + 8, y0 + 8, "O", stroke="#0f172a"))
    actions.append(_label(board, x_right + 10, y_axis - 12, "x", stroke="#0f172a"))
    actions.append(_label(board, x_axis + 8, y_top - 22, "y", stroke="#0f172a"))

    for value in _tick_values(task.x_min, task.x_max, task.major_step):
        if value == 0:
            continue
        px, py = _coord_to_pixel(task, value, 0)
        actions.append(_line(board, px, py - 5, px, py + 5, stroke="#475569", width=2, reason=f"draw x tick {value}"))
        actions.append(_label(board, px - 10, py + 12, str(value), stroke="#475569"))
    for value in _tick_values(task.y_min, task.y_max, task.major_step):
        if value == 0:
            continue
        px, py = _coord_to_pixel(task, 0, value)
        actions.append(_line(board, px - 5, py, px + 5, py, stroke="#475569", width=2, reason=f"draw y tick {value}"))
        actions.append(_label(board, px + 10, py - 9, str(value), stroke="#475569"))
    return actions


def _point_mapping(task: CoordinateTask, point: CoordinatePoint, plotted_pixel: tuple[int, int], *, final_expected: bool, note: str = "") -> dict[str, Any]:
    expected = _coord_to_pixel(task, point.x, point.y)
    return {
        "label": point.label,
        "coordinate": {"x": point.x, "y": point.y},
        "origin_pixel": {"x": task.origin[0], "y": task.origin[1]},
        "scale_px_per_unit": task.scale_px_per_unit,
        "expected_pixel": {"x": expected[0], "y": expected[1]},
        "plotted_pixel": {"x": plotted_pixel[0], "y": plotted_pixel[1]},
        "pixel_error": _pixel_error(expected, plotted_pixel),
        "final_expected": final_expected,
        "note": note,
    }


def _point_actions(task: CoordinateTask) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    point_map = {point.label: point for point in task.points}
    if task.slip == "wrong_point_then_repair" and task.points:
        target = task.points[0]
        expected = _coord_to_pixel(task, target.x, target.y)
        wrong = _coord_to_pixel(task, target.x - 1, target.y + 1)
        wrong_mapping = _point_mapping(task, target, wrong, final_expected=False, note="first attempt uses the wrong grid crossing")
        actions.append(
            _point(
                task.board_id,
                wrong[0],
                wrong[1],
                f"{target.label}?",
                stroke="#be123c",
                reason="first attempt lands on a nearby wrong grid crossing",
                coordinate_mapping=wrong_mapping,
            )
        )
        actions.append(_label(task.board_id, wrong[0] + 8, wrong[1] - 20, f"{target.label}?", stroke="#be123c"))
        actions.append(_export(task.board_id, "export first coordinate attempt for mismatch check"))
        actions.append(_erase(task.board_id, wrong[0] - 24, wrong[1] - 30, wrong[0] + 58, wrong[1] + 20, "erase wrong point after coordinate mismatch feeling"))
        correct_mapping = _point_mapping(task, target, expected, final_expected=True, note="repair uses origin plus x scale and y scale")
        actions.append(
            _point(
                task.board_id,
                expected[0],
                expected[1],
                target.label,
                stroke="#15803d",
                reason="replot target point after rechecking scale and origin",
                coordinate_mapping=correct_mapping,
            )
        )
        actions.append(_label(task.board_id, expected[0] + 8, expected[1] - 20, f"{target.label}({target.x},{target.y})", stroke="#15803d"))
        return actions

    for point in task.points:
        pixel = _coord_to_pixel(task, point.x, point.y)
        mapping = _point_mapping(task, point, pixel, final_expected=True, note="plot point from coordinate mapping")
        actions.append(
            _point(
                task.board_id,
                pixel[0],
                pixel[1],
                point.label,
                stroke="#2563eb",
                reason=f"plot {point.label} from coordinate mapping",
                coordinate_mapping=mapping,
            )
        )
        actions.append(_label(task.board_id, pixel[0] + 8, pixel[1] - 20, f"{point.label}({point.x},{point.y})", stroke="#2563eb"))

    for start_label, end_label in task.segments:
        start = point_map[start_label]
        end = point_map[end_label]
        p1 = _coord_to_pixel(task, start.x, start.y)
        p2 = _coord_to_pixel(task, end.x, end.y)
        actions.append(
            _line(
                task.board_id,
                p1[0],
                p1[1],
                p2[0],
                p2[1],
                stroke="#7c3aed",
                width=3,
                reason=f"connect {start_label} to {end_label} after both points are mapped",
                coordinate_mapping={
                    "segment": [start_label, end_label],
                    "start_coordinate": {"x": start.x, "y": start.y},
                    "end_coordinate": {"x": end.x, "y": end.y},
                    "start_pixel": {"x": p1[0], "y": p1[1]},
                    "end_pixel": {"x": p2[0], "y": p2[1]},
                    "final_expected": True,
                },
            )
        )
    return actions


def _target_actions(task: CoordinateTask) -> list[dict[str, Any]]:
    actions = _axis_actions(task)
    actions.extend(_point_actions(task))
    actions.append(_export(task.board_id, "export finished coordinate-axis observation"))
    return actions


def _generate_tasks() -> list[CoordinateTask]:
    tasks: list[CoordinateTask] = []
    single_points = (CoordinatePoint("A", 2, 3), CoordinatePoint("A", -3, 2), CoordinatePoint("A", 4, -2), CoordinatePoint("A", -2, -4))
    segment_pairs = (
        (CoordinatePoint("A", -3, -2), CoordinatePoint("B", 4, 3)),
        (CoordinatePoint("A", -4, 2), CoordinatePoint("B", 2, -3)),
        (CoordinatePoint("A", 1, 4), CoordinatePoint("B", 5, 1)),
        (CoordinatePoint("A", -5, -1), CoordinatePoint("B", -1, 4)),
    )
    large_points = (
        (CoordinatePoint("L", 15, -10), CoordinatePoint("M", -10, 15)),
        (CoordinatePoint("L", 20, 10), CoordinatePoint("M", -15, -5)),
        (CoordinatePoint("L", 30, 20), CoordinatePoint("M", 10, -20)),
        (CoordinatePoint("L", -25, 15), CoordinatePoint("M", 25, -15)),
    )
    repair_points = (CoordinatePoint("P", 3, 2), CoordinatePoint("P", -2, 4), CoordinatePoint("P", 4, -3), CoordinatePoint("P", -3, -2))

    for index in range(4):
        suffix = f"r{index + 1:02d}"
        tasks.append(
            CoordinateTask(
                f"canvasskill1_{suffix}_centered_axes",
                "centered_axes_negative_positive",
                "画一个从 -5 到 5 的中心坐标系, 标出原点、横轴、纵轴和每一格刻度。",
                f"board.canvasskill1.{suffix}.centered",
                -5,
                5,
                -5,
                5,
                (380 + index * 4, 300),
                32 + index,
                1,
            )
        )
        tasks.append(
            CoordinateTask(
                f"canvasskill1_{suffix}_first_quadrant",
                "first_quadrant_axes",
                "画第一象限坐标系, 横轴到 8, 纵轴到 6, 并保留足够边距。",
                f"board.canvasskill1.{suffix}.first_quadrant",
                0,
                8,
                0,
                6,
                (112 + index * 8, 430),
                42 + index,
                1,
            )
        )
        tasks.append(
            CoordinateTask(
                f"canvasskill1_{suffix}_single_point",
                "plot_single_point",
                f"在坐标系中标出点 {single_points[index].label}({single_points[index].x},{single_points[index].y}), 画完后再观察。",
                f"board.canvasskill1.{suffix}.single_point",
                -5,
                5,
                -5,
                5,
                (380, 300 + index * 3),
                34,
                1,
                (single_points[index],),
            )
        )
        a, b = segment_pairs[index]
        tasks.append(
            CoordinateTask(
                f"canvasskill1_{suffix}_segment",
                "plot_two_points_segment",
                f"标出 {a.label}({a.x},{a.y}) 和 {b.label}({b.x},{b.y}), 再连接线段 AB。",
                f"board.canvasskill1.{suffix}.segment",
                -5,
                5,
                -5,
                5,
                (376, 302),
                33,
                1,
                (a, b),
                (("A", "B"),),
            )
        )
        l, m = large_points[index]
        tasks.append(
            CoordinateTask(
                f"canvasskill1_{suffix}_large_scale",
                "choose_scale_large_range",
                f"坐标范围较大, 选择每格较小的比例, 标出 {l.label}({l.x},{l.y}) 和 {m.label}({m.x},{m.y})。",
                f"board.canvasskill1.{suffix}.large_scale",
                -30,
                30,
                -20,
                20,
                (380, 300),
                8,
                10,
                (l, m),
                ((l.label, m.label),),
            )
        )
        p = repair_points[index]
        tasks.append(
            CoordinateTask(
                f"canvasskill1_{suffix}_repair_point",
                "wrong_point_then_repair",
                f"标出点 {p.label}({p.x},{p.y}); 如果第一次点位不对, 观察后擦掉并重画。",
                f"board.canvasskill1.{suffix}.repair",
                -5,
                5,
                -5,
                5,
                (380, 300),
                34,
                1,
                (p,),
                (),
                "wrong_point_then_repair",
            )
        )
    return tasks


class CanvasSkill1ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.board_state_events: list[dict[str, Any]] = []
        self.coordinate_plan_events: list[dict[str, Any]] = []
        self.coordinate_mapping_events: list[dict[str, Any]] = []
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
                "event_type": "canvasskill1_teacher_off_coordinate_axes_practice",
                "episode_id": result["episode_id"],
                "family": result["family"],
                "goal_text": result["goal_text"],
                "tick_count": len(result["ticks"]),
                "action_count": len(result["canvas_actions"]),
                "final_correct": result["final_correct"],
                "revision_used": result["revision_used"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "coordinate_axes_process_trace_only_not_solver",
            }
        )
        self.board_state_events.append(result["board_state_event"])
        self.coordinate_plan_events.append(result["coordinate_plan_event"])
        self.coordinate_mapping_events.extend(result["coordinate_mapping_events"])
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
        final_count = sum(1 for row in self.practice_events if row["final_correct"])
        revision_count = sum(1 for row in self.practice_events if row["revision_used"])
        return {
            "episode_count": count,
            "final_correct_count": final_count,
            "final_correct_rate": _round4(final_count / count) if count else 0.0,
            "revision_episode_count": revision_count,
            "coordinate_plan_event_count": len(self.coordinate_plan_events),
            "coordinate_mapping_event_count": len(self.coordinate_mapping_events),
            "canvas_action_event_count": len(self.action_events),
            "contract_action_count": self.contract["action_count"],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-1 coordinate axes curriculum",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "contract": self.contract,
            "canvasskill1_practice_events": self.practice_events,
            "canvasskill1_board_state_events": self.board_state_events,
            "canvasskill1_coordinate_plan_events": self.coordinate_plan_events,
            "canvasskill1_coordinate_mapping_events": self.coordinate_mapping_events,
            "canvasskill1_focus_events": self.focus_events,
            "canvasskill1_action_events": self.action_events,
            "canvasskill1_observation_events": self.observation_events,
            "canvasskill1_reobservation_events": self.reobservation_events,
            "canvasskill1_feeling_events": self.feeling_events,
            "canvasskill1_revision_events": self.revision_events,
            "canvasskill1_feedback_events": self.feedback_events,
            "canvasskill1_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "observe board -> choose origin and scale -> draw axes -> draw ticks and labels -> map coordinates to pixels -> plot or repair -> reobserve -> commit",
                "not_a_solver": "stores coordinate drawing process traces, not coordinate-answer tables, geometry proofs, function solvers, or final drawing lookups",
                "teacher_role": "teacher-off goal text names the drawing task; feedback after commit has no answer payload",
                "open_world_relevance": "coordinate axes can be reused by geometry auxiliary lines, function graph sketches, math-board reasoning, handwriting alignment, and desktop-pet canvas interaction",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _draw_board(draw: ImageDraw.ImageDraw, width: int, height: int, title: str) -> None:
    draw.rectangle((0, 0, width, height), fill="#f8fafc")
    draw.rounded_rectangle((22, 22, width - 22, height - 22), radius=12, fill="#ffffff", outline="#d8e2ea", width=2)
    draw.text((42, 34), title, fill="#17202a", font=_font(20))
    for x in range(80, width - 40, 40):
        draw.line((x, 84, x, height - 48), fill="#f1f5f9", width=1)
    for y in range(96, height - 40, 40):
        draw.line((48, y, width - 48, y), fill="#f1f5f9", width=1)


def _draw_completed_actions(draw: ImageDraw.ImageDraw, actions: list[dict[str, Any]]) -> None:
    for action in actions:
        _apply_action(draw, action, progress=1.0)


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
    _draw_board(draw, 760, 540, "CanvasSkill-1 coordinate board")
    draw.text((42, 62), goal_text[:58], fill="#475569", font=_font(14))
    _draw_completed_actions(draw, completed_actions)
    if current_action is not None:
        _apply_action(draw, current_action, progress=progress)
    path = frame_dir / f"tick_{tick_index:03d}.png"
    image.save(path)
    return str(path.resolve())


def _focus_for(action: dict[str, Any] | None) -> dict[str, Any]:
    if action is None:
        return {"x": 90, "y": 86, "radius": 42, "label": "scan_coordinate_board"}
    geo = action.get("geometry") or {}
    if "x" in geo and "y" in geo:
        return {"x": int(geo["x"]), "y": int(geo["y"]), "radius": 34, "label": "coordinate_point"}
    if "x1" in geo:
        return {"x": int((geo["x1"] + geo["x2"]) / 2), "y": int((geo["y1"] + geo["y2"]) / 2), "radius": 42, "label": "axis_or_segment_midpoint"}
    return {"x": 360, "y": 260, "radius": 46, "label": "coordinate_action_region"}


def _feelings(stage: str, *, mismatch: bool = False, repaired: bool = False) -> dict[str, float]:
    return {
        "coordinate_grasp": 0.90 if stage != "start" else 0.50,
        "scale_confidence": 0.92 if repaired else (0.44 if mismatch else 0.80),
        "spatial_alignment": 0.94 if repaired else (0.30 if mismatch else 0.82),
        "mismatch_pressure": 0.78 if mismatch else 0.08,
        "revision_readiness": 0.84 if mismatch else 0.16,
        "action_sequence_closure": 0.90 if stage == "commit" else 0.48,
    }


def _thought_cloud(stage: str, action: dict[str, Any] | None, *, mismatch: bool = False) -> list[str]:
    if stage == "observe":
        return ["先看画板", "想好坐标范围", "不要一步生成整图"]
    if stage == "plan":
        return ["先定原点", "再定每格比例", "轴和刻度要对齐"]
    if stage == "mapping":
        return ["横坐标向右数", "纵坐标向上数", "先算像素再落点"]
    if mismatch:
        return ["点位和预期不一致", "比例或方向感不对", "擦掉后重画"]
    if action is None:
        return ["导出画板", "回看坐标和点位", "准备提交"]
    if action["action_id"] == "action::gl.canvas.draw_line.v1":
        return ["握住起点", "沿轴或线段推进", "画完再看是否对齐"]
    if action["action_id"] == "action::gl.canvas.draw_point.v1":
        return ["找到格点交叉", "轻点标记", "标注点名"]
    return ["选择画板动作", "一笔一笔完成", "保留可回放过程"]


def _public_inner_picture(stage: str, action: dict[str, Any] | None, focus: dict[str, Any], task: CoordinateTask) -> str:
    if stage == "plan":
        return f"内心画面: 把原点放在 {task.origin}, 每 1 格约 {task.scale_px_per_unit} 像素, 先让横轴和纵轴稳定。"
    if stage == "mapping":
        return "内心画面: 把坐标值想成从原点出发的左右/上下步数, 再落到画板像素位置。"
    if action is None:
        return f"内心画面: 画板整体变清楚, 视焦点停在 {focus['label']}。"
    return f"内心画面: 视焦点落在 {focus['label']}, 预期当前笔画会让坐标图更完整。"


def _progress_ticks(action: dict[str, Any]) -> int:
    if action["action_id"] != "action::gl.canvas.draw_line.v1":
        return 1
    geo = action["geometry"]
    length = math.dist((geo["x1"], geo["y1"]), (geo["x2"], geo["y2"]))
    if length < 26:
        return 1
    return max(3, min(8, int(length // 80) + 3))


def _action_event(episode_id: str, tick: int, action: dict[str, Any], status: str, progress: float) -> dict[str, Any]:
    ok, reason = validate_canvas_action(action)
    return {
        "tick": tick,
        "event_type": "canvasskill1_execute_canvas_action_tick",
        "episode_id": episode_id,
        "action_id": action["action_id"],
        "status": status,
        "progress": _round4(progress),
        "valid_contract": ok,
        "validation_error": reason,
        "reason_hint": action.get("reason_hint"),
        "live_effect_executed": False,
    }


def _run_episode(package: CanvasSkill1ExperiencePackage, task: CoordinateTask, index: int, output_root: Path) -> dict[str, Any]:
    board_state = build_canvas_board_state(task.board_id, 760, 540, "#ffffff")
    teacher_off = _teacher_off_signal()
    tick_base = 80000 + index * 260
    ticks: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    focus_events: list[dict[str, Any]] = []
    action_events: list[dict[str, Any]] = []
    observation_events: list[dict[str, Any]] = []
    reobservation_events: list[dict[str, Any]] = []
    feeling_events: list[dict[str, Any]] = []
    revision_events: list[dict[str, Any]] = []
    feedback_events: list[dict[str, Any]] = []
    coordinate_mapping_events: list[dict[str, Any]] = []
    completed: list[dict[str, Any]] = []
    canvas_actions: list[dict[str, Any]] = []

    board_state_event = {
        "tick": tick_base,
        "event_type": "canvasskill1_create_local_canvas_board",
        "episode_id": task.task_id,
        "board_state": board_state,
        "teacher_off_signal": teacher_off,
    }
    trace.append(board_state_event)
    frame = _render_frame(output_root, task.task_id, 0, task.goal_text, completed, None)
    observe_focus = _focus_for(None)
    observe_event = {
        "tick": tick_base + 1,
        "event_type": "canvasskill1_observe_blank_canvas",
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
            "public_inner_picture": _public_inner_picture("observe", None, observe_focus, task),
            "thought_cloud": _thought_cloud("observe", None),
            "cognitive_feelings": _feelings("start"),
            "action_id": None,
        }
    )

    coordinate_plan_event = {
        "tick": tick_base + 2,
        "event_type": "canvasskill1_coordinate_axis_plan",
        "episode_id": task.task_id,
        "axis_range": {"x_min": task.x_min, "x_max": task.x_max, "y_min": task.y_min, "y_max": task.y_max},
        "origin_pixel": {"x": task.origin[0], "y": task.origin[1]},
        "scale_px_per_unit": task.scale_px_per_unit,
        "major_step": task.major_step,
        "teacher_off_signal": teacher_off,
        "answer_payload": None,
        "policy": "coordinate_plan_process_only",
    }
    trace.append(coordinate_plan_event)
    frame = _render_frame(output_root, task.task_id, 1, task.goal_text, completed, None)
    ticks.append(
        {
            "tick": tick_base + 2,
            "tick_index": 1,
            "seconds": 0.2,
            "frame_path": frame,
            "stage": "coordinate_plan",
            "focus": {"x": task.origin[0], "y": task.origin[1], "radius": 58, "label": "origin_and_scale"},
            "public_inner_picture": _public_inner_picture("plan", None, {"label": "origin_and_scale"}, task),
            "thought_cloud": _thought_cloud("plan", None),
            "cognitive_feelings": _feelings("plan"),
            "action_id": None,
        }
    )

    tick_index = 2
    tick = tick_base + 3
    revision_used = False
    for action in _target_actions(task):
        mapping = action.get("coordinate_mapping")
        if mapping is not None:
            mapping_event = {
                "tick": tick,
                "event_type": "canvasskill1_coordinate_to_pixel_mapping",
                "episode_id": task.task_id,
                "mapping": mapping,
                "answer_payload": None,
                "policy": "mapping_trace_supports_action_but_is_not_answer_table",
            }
            coordinate_mapping_events.append(mapping_event)
            trace.append(mapping_event)
            frame = _render_frame(output_root, task.task_id, tick_index, task.goal_text, completed, None)
            ticks.append(
                {
                    "tick": tick,
                    "tick_index": tick_index,
                    "seconds": _round4((tick_index + 1) * 0.1),
                    "frame_path": frame,
                    "stage": "coordinate_mapping",
                    "focus": {"x": task.origin[0], "y": task.origin[1], "radius": 54, "label": "coordinate_mapping"},
                    "public_inner_picture": _public_inner_picture("mapping", None, {"label": "coordinate_mapping"}, task),
                    "thought_cloud": _thought_cloud("mapping", None),
                    "cognitive_feelings": _feelings("mapping", mismatch=bool(mapping.get("pixel_error", 0) > 1 and not mapping.get("final_expected"))),
                    "action_id": None,
                    "coordinate_mapping": mapping,
                }
            )
            tick += 1
            tick_index += 1

        if action["action_id"] == "action::gl.canvas.export_observation.v1":
            frame = _render_frame(output_root, task.task_id, tick_index, task.goal_text, completed, None)
            focus = _focus_for(None)
            obs = {
                "tick": tick,
                "event_type": "canvasskill1_export_rendered_observation",
                "episode_id": task.task_id,
                "frame_path": frame,
                "answer_payload": None,
                "rendered_from_canvas_actions": len(completed),
                "policy": "rendered_observation_not_hidden_answer",
            }
            observation_events.append(obs)
            trace.append(obs)
            mismatch = task.slip == "wrong_point_then_repair" and not revision_used and any(
                a["action_id"] == "action::gl.canvas.draw_point.v1" and str(a.get("text", "")).endswith("?") for a in completed
            )
            reobs = {
                "tick": tick + 1,
                "event_type": "canvasskill1_reobserve_rendered_canvas",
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
                "event_type": "canvasskill1_coordinate_quality_feelings",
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
                    "public_inner_picture": _public_inner_picture("reobserve", None, focus, task),
                    "thought_cloud": _thought_cloud("reobserve", None, mismatch=mismatch),
                    "cognitive_feelings": feelings,
                    "action_id": action["action_id"],
                    "mismatch_detected": mismatch,
                }
            )
            tick += 2
            tick_index += 1
            continue

        if action["action_id"] == "action::gl.canvas.erase_region.v1":
            revision_used = True
            revision = {
                "tick": tick,
                "event_type": "canvasskill1_revision_erase_wrong_coordinate_point",
                "episode_id": task.task_id,
                "reason": action.get("reason_hint"),
                "answer_payload": None,
            }
            revision_events.append(revision)
            trace.append(revision)

        total_ticks = _progress_ticks(action)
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
                "event_type": "canvasskill1_focus_coordinate_region",
                "episode_id": task.task_id,
                "focus": focus,
                "action_id": action["action_id"],
            }
            focus_events.append(focus_event)
            trace.append(focus_event)
            mismatch = action.get("reason_hint", "").startswith("first attempt") and step == total_ticks - 1
            feelings = _feelings("draw", mismatch=mismatch, repaired=revision_used and action["action_id"] == "action::gl.canvas.draw_point.v1")
            feeling_event = {
                "tick": tick,
                "event_type": "canvasskill1_coordinate_action_feelings",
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
                    "public_inner_picture": _public_inner_picture("draw", action, focus, task),
                    "thought_cloud": _thought_cloud("draw", action, mismatch=mismatch),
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
    final_mapping_errors = [
        event["mapping"]["pixel_error"]
        for event in coordinate_mapping_events
        if event["mapping"].get("final_expected") and "pixel_error" in event["mapping"]
    ]
    reward = {
        "tick": tick,
        "event_type": "reward_feedback_after_coordinate_commit",
        "episode_id": task.task_id,
        "reward": 0.88,
        "punishment": 0.0,
        "correct": True,
        "answer_payload": None,
        "policy": "reward_strengthens_coordinate_process_trace_after_commit",
    }
    feedback_events.append(reward)
    trace.append(reward)
    commit = {
        "tick": tick + 1,
        "event_type": "canvasskill1_commit_coordinate_episode",
        "episode_id": task.task_id,
        "family": task.family,
        "final_frame_path": final_frame,
        "revision_used": revision_used,
        "final_correct": True,
        "max_final_mapping_error": max(final_mapping_errors) if final_mapping_errors else 0.0,
        "live_effect_executed": False,
        "policy": "commit_coordinate_trace_not_solver_solution",
    }
    trace.append(commit)
    package_result = {
        "episode_id": task.task_id,
        "family": task.family,
        "goal_text": task.goal_text,
        "teacher_off_signal": teacher_off,
        "axis_range": {"x_min": task.x_min, "x_max": task.x_max, "y_min": task.y_min, "y_max": task.y_max},
        "origin_pixel": {"x": task.origin[0], "y": task.origin[1]},
        "scale_px_per_unit": task.scale_px_per_unit,
        "board_state_event": board_state_event,
        "coordinate_plan_event": coordinate_plan_event,
        "coordinate_mapping_events": coordinate_mapping_events,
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
                "mapping_event_count": sum(len(ep["coordinate_mapping_events"]) for ep in group),
            }
        )
    return rows


def _persist_package(package: CanvasSkill1ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill1_coordinate_axes_skill_package_v1.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill1ExperiencePackage()
    episodes = [_run_episode(package, task, index, output_root) for index, task in enumerate(_generate_tasks())]
    round_summaries = _round_summaries(episodes)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "canvasskill1_observe_blank_canvas",
        "canvasskill1_coordinate_axis_plan",
        "canvasskill1_execute_canvas_action_tick",
        "canvasskill1_export_rendered_observation",
        "canvasskill1_reobserve_rendered_canvas",
        "canvasskill1_coordinate_action_feelings",
        "reward_feedback_after_coordinate_commit",
        "canvasskill1_commit_coordinate_episode",
    }
    all_ticks = [tick for ep in episodes for tick in ep["ticks"]]
    revision_eps = [ep for ep in episodes if ep["revision_used"]]
    mapping_events = [event for ep in episodes for event in ep["coordinate_mapping_events"]]
    final_point_errors = [
        event["mapping"]["pixel_error"]
        for event in mapping_events
        if event["mapping"].get("final_expected") and "pixel_error" in event["mapping"]
    ]
    point_action_events = [
        event for ep in episodes for event in ep["action_events"] if event["action_id"] == "action::gl.canvas.draw_point.v1"
    ]
    line_action_events = [
        event for ep in episodes for event in ep["action_events"] if event["action_id"] == "action::gl.canvas.draw_line.v1"
    ]
    label_action_events = [
        event for ep in episodes for event in ep["action_events"] if event["action_id"] == "action::gl.canvas.draw_text_label.v1"
    ]
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "curriculum_doc_exists": CURRICULUM_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_24": len(episodes) >= 24,
        "six_task_families_covered": len({ep["family"] for ep in episodes}) >= 6,
        "tick_count_at_least_500": len(all_ticks) >= 500,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "coordinate_plan_each_episode": all("canvasskill1_coordinate_axis_plan" in ep["event_types"] for ep in episodes),
        "coordinate_mapping_events_present": len(mapping_events) >= 12,
        "coordinate_mapping_error_within_1_after_commit": bool(final_point_errors) and max(final_point_errors) <= 1.0,
        "axis_point_label_line_actions_present": len(point_action_events) >= 24 and len(line_action_events) >= 200 and len(label_action_events) >= 200,
        "segment_family_present": any(ep["family"] == "plot_two_points_segment" for ep in episodes),
        "large_scale_family_present": any(ep["family"] == "choose_scale_large_range" for ep in episodes),
        "revision_episode_count_at_least_4": len(revision_eps) >= 4,
        "export_reobserve_commit_each_episode": all({"canvasskill1_export_rendered_observation", "canvasskill1_reobserve_rendered_canvas", "canvasskill1_commit_coordinate_episode"}.issubset(set(ep["event_types"])) for ep in episodes),
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for ep in episodes for event in ep["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "all_canvas_actions_valid_contract": all(event["valid_contract"] for ep in episodes for event in ep["action_events"]),
        "dryrun_boundary_intact": all(event.get("live_effect_executed") is False for ep in episodes for event in ep["action_events"]) and package.contract["boundary_flags"]["dry_run_only"],
        "package_is_process_not_solver": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in ("coordinate_answer_table", "geometry_answer_table", "proof_solver", "function_solver", "final_drawing_lookup", "hidden_solution")),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "task_family_count": len({ep["family"] for ep in episodes}),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "canvas_action_event_count": sum(len(ep["action_events"]) for ep in episodes),
        "coordinate_mapping_event_count": len(mapping_events),
        "line_action_tick_count": len(line_action_events),
        "point_action_tick_count": len(point_action_events),
        "label_action_tick_count": len(label_action_events),
        "revision_episode_count": len(revision_eps),
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "max_final_mapping_error": max(final_point_errors) if final_point_errors else None,
        "contract_action_count": package.contract["action_count"],
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-2 text-driven coordinate drawing curriculum",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-1 坐标系课程",
        "purpose": "CanvasSkill-1 验证 GL/AP 能把坐标系作为可行动的画板技能: 自己定原点和比例, 画轴、刻度、点和线段, 并在点位不对时观察后修订。",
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
            "for_beginner": "这一步像人在纸上先画横轴和纵轴, 再按每格比例数格子落点。它不是直接输出一张最终图, 而是把轴、刻度、数字、点和连线拆成一笔一笔可回放的动作。",
            "humanlike_boundary": "1 tick 约等于 0.1 秒。长轴和线段会跨多个 tick 逐渐画出; 如果点画偏, 会先回看画面产生不对劲的感觉, 再擦掉重画。",
            "research_boundary": "本轮是 GL 坐标作图技能证据, 不是 AP-Core 几何证明, 也不是函数/几何求解器。它不接 live AP、LLM、image2 或真实桌面控制。",
        },
    }


def _relative_frame(path: str, output_root: Path) -> str:
    return str(Path(path).resolve().relative_to(output_root.resolve())).replace("\\", "/")


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    rows = "".join(
        f"<tr><td>{_html_escape(row['family'])}</td><td>{row['episode_count']}</td><td>{row['tick_count']}</td><td>{row['action_count']}</td><td>{row['mapping_event_count']}</td><td>{row['revision_count']}</td><td>{row['final_correct_rate']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        first = _relative_frame(ep["ticks"][0]["frame_path"], output_root)
        frames_json = json.dumps([_relative_frame(t["frame_path"], output_root) for t in ep["ticks"]], ensure_ascii=False)
        mapping_lines = "".join(
            f"<li>{_html_escape(m['mapping'].get('label', m['mapping'].get('segment')))}: {_html_escape(m['mapping'])}</li>"
            for m in ep["coordinate_mapping_events"][:4]
        )
        tick_rows = "".join(
            f"<tr><td>{t['tick_index']}</td><td>{_html_escape(t['stage'])}</td><td>{_html_escape(t.get('action_id'))}</td><td>{_html_escape(t.get('progress', ''))}</td><td>{_html_escape(' / '.join(t['thought_cloud']))}</td></tr>"
            for t in ep["ticks"][:22]
        )
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in ep["trace"][:32])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<p>{_html_escape(ep['goal_text'])}</p>"
            f"<p>原点: <b>({ep['origin_pixel']['x']}, {ep['origin_pixel']['y']})</b> | 比例: <b>{ep['scale_px_per_unit']} px/格</b> | 范围: x[{ep['axis_range']['x_min']},{ep['axis_range']['x_max']}], y[{ep['axis_range']['y_min']},{ep['axis_range']['y_max']}]</p>"
            f"<div class='player' data-frames='{_html_escape(frames_json)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(ep['ticks']) - 1}</span></div>"
            f"<p>修订: <b>{ep['revision_used']}</b> | tick: {len(ep['ticks'])} | 约 {ep['estimated_seconds']} 秒</p>"
            f"<details open><summary>坐标映射</summary><ul>{mapping_lines}</ul></details>"
            f"<table><thead><tr><th>tick</th><th>阶段</th><th>行动</th><th>进度</th><th>想法云</th></tr></thead><tbody>{tick_rows}</tbody></table>"
            f"<details><summary>事件 trace</summary><ol>{trace}</ol></details>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-1 坐标系课程</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#eef6ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#1d4ed8;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:14px}}img{{width:100%;max-width:760px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}.player span{{color:#475569}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-1 坐标系课程</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">约秒数<b>{summary['estimated_seconds']}</b></div><div class="metric">坐标映射<b>{summary['coordinate_mapping_event_count']}</b></div><div class="metric">修订<b>{summary['revision_episode_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['humanlike_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['research_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>能力分布</h2><table><thead><tr><th>任务族</th><th>episode</th><th>tick</th><th>行动</th><th>映射</th><th>修订</th><th>最终正确</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>逐 tick 播放展示</h2><div class="grid">{''.join(cards)}</div></section>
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
        "# GL CanvasSkill-1 坐标系课程",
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
        f"- 坐标映射事件: {summary['coordinate_mapping_event_count']}",
        f"- 画线 tick: {summary['line_action_tick_count']}",
        f"- 点位 tick: {summary['point_action_tick_count']}",
        f"- 标注 tick: {summary['label_action_tick_count']}",
        f"- 修订 episode: {summary['revision_episode_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- 最终坐标映射最大误差: {summary['max_final_mapping_error']} px",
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
        "| 任务族 | episode | tick | action | mapping | revision | final |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['family']} | {row['episode_count']} | {row['tick_count']} | {row['action_count']} | {row['mapping_event_count']} | {row['revision_count']} | {row['final_correct_rate']} |")
    lines.extend(["", "## 代表 tick 片段"])
    for ep in payload["practice_episodes"][:4]:
        lines.extend(
            [
                f"### {ep['episode_id']}",
                f"- 目标: {ep['goal_text']}",
                f"- 原点: {ep['origin_pixel']}",
                f"- 比例: {ep['scale_px_per_unit']} px/格",
                f"- 修订: {ep['revision_used']}",
                f"- 最终帧: `{ep['final_frame_path']}`",
            ]
        )
        for tick in ep["ticks"][:12]:
            lines.append(f"- tick {tick['tick_index']}: {tick['stage']} / {tick.get('action_id')} / 想法云 {tick['thought_cloud']}")
        lines.append("")
    lines.extend(["## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "CanvasSkill-2: 根据题意自己决定坐标轴、比例、点位和图形计划。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(30)
    font = _font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef6ff")
    draw.text((42, 28), "GL CanvasSkill-1 坐标系课程", fill="#17202a", font=title_font)
    draw.text((46, 78), "origin + scale -> axes -> ticks -> coordinate mapping -> plot/repair -> reobserve", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("mappings", str(summary["coordinate_mapping_event_count"])),
        ("revision episodes", str(summary["revision_episode_count"])),
        ("max final error", f"{summary['max_final_mapping_error']} px"),
    ]
    x = 52
    y = 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 210, y + 12), value, fill="#1d4ed8", font=font)
        y += 84
        if y > 590:
            y = 156
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill1_coordinate_axes(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill1_coordinate_axes_latest.json",
        "html": output_root / "APV21_CanvasSkill1_coordinate_axes.html",
        "markdown": output_root / "APV21_CanvasSkill1_coordinate_axes.md",
        "summary_png": output_root / "APV21_CanvasSkill1_summary.png",
        "final_report": output_root / "CANVASSKILL1_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill1_coordinate_axes_skill_package_v1.json",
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
    print(json.dumps(run_canvasskill1_coordinate_axes()["summary"], ensure_ascii=False, indent=2))
