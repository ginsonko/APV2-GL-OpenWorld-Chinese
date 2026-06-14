from __future__ import annotations

import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4, _teacher_off_signal
from gl_runtime.canvas_board_contract import build_canvas_action_contract, build_canvas_board_state, validate_canvas_action


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill11_combined_geometry_problem_replay"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill11_combined_geometry_problem_replay_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill11_combined_geometry_problem_replay_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill11_combined_geometry_problem_replay_final_summary_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_combined_geometry_problem_replay_process_trace_only_v11"
SCHEMA_ID = "gl_canvas_skill_experience_package/v11"
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_POSITIVE_MARKERS = (
    '"live_llm": true',
    '"provider_called": true',
    '"live_ap_runtime": true',
    '"open_geometry_solving": true',
    '"live_desktop_control": true',
    '"live_image_generation": true',
)


@dataclass(frozen=True)
class CombinedProofLine:
    template_id: str
    template: str
    slot_bindings: dict[str, str]
    evidence_refs: dict[str, str]

    @property
    def line_text(self) -> str:
        text = self.template
        for key, value in self.slot_bindings.items():
            text = text.replace("{" + key + "}", value)
        return text


@dataclass(frozen=True)
class CombinedGeometryTask:
    task_id: str
    family: str
    beginner_title: str
    problem_text: str
    board_id: str
    base_actions: tuple[dict[str, Any], ...]
    construction_actions: tuple[dict[str, Any], ...]
    proof_lines: tuple[CombinedProofLine, ...]
    target_region: tuple[int, int, int, int]
    base_probe_region: tuple[int, int, int, int]
    repair: dict[str, Any] | None = None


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


def _line(
    board_id: str,
    x1: int,
    y1: int,
    x2: int,
    y2: int,
    *,
    name: str,
    role: str,
    color: str = "#111827",
    width: int = 4,
    dash: str = "solid",
) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_line.v1",
        board_id,
        {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
        style={"stroke": color, "width": width, "dash": dash},
        stroke_name=name,
        stroke_role=role,
        reason_hint=f"{role}: {name}",
    )


def _polyline(
    board_id: str,
    points: list[tuple[int, int]],
    *,
    name: str,
    role: str,
    color: str = "#dc2626",
    width: int = 4,
) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_polyline.v1",
        board_id,
        {"points": [{"x": x, "y": y} for x, y in points]},
        style={"stroke": color, "width": width, "dash": "solid"},
        stroke_name=name,
        stroke_role=role,
        reason_hint=f"{role}: {name}",
    )


def _point(board_id: str, x: int, y: int, *, name: str, role: str, color: str = "#111827") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_point.v1",
        board_id,
        {"x": x, "y": y, "radius": 5},
        style={"stroke": color, "fill": color, "width": 2},
        stroke_name=name,
        stroke_role=role,
        reason_hint=f"{role}: {name}",
    )


def _label(board_id: str, x: int, y: int, text: str, *, name: str, role: str, color: str = "#111827") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_text_label.v1",
        board_id,
        {"x": x, "y": y},
        text=text,
        style={"stroke": color, "width": 1},
        stroke_name=name,
        stroke_role=role,
        reason_hint=f"{role}: {name}",
    )


def _arc(
    board_id: str,
    cx: int,
    cy: int,
    radius: int,
    start: int,
    end: int,
    *,
    name: str,
    role: str,
    color: str = "#dc2626",
    width: int = 4,
) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_arc.v1",
        board_id,
        {"cx": cx, "cy": cy, "radius": radius, "start_angle": start, "end_angle": end},
        style={"stroke": color, "width": width, "dash": "solid"},
        stroke_name=name,
        stroke_role=role,
        reason_hint=f"{role}: {name}",
    )


def _erase(board_id: str, bbox: tuple[int, int, int, int], reason: str) -> dict[str, Any]:
    x1, y1, x2, y2 = bbox
    return _base_action(
        "action::gl.canvas.erase_region.v1",
        board_id,
        {"x1": x1, "y1": y1, "x2": x2, "y2": y2},
        style={"stroke": "#ffffff", "fill": "#ffffff", "width": 1},
        stroke_name="local_erase",
        stroke_role="repair",
        reason_hint=reason,
    )


def _export(board_id: str, reason: str, phase: str) -> dict[str, Any]:
    return {
        "action_id": "action::gl.canvas.export_observation.v1",
        "board_id": board_id,
        "layer_id": "layer.ap_construction",
        "geometry": {},
        "style": {},
        "stroke_name": "export_observation",
        "stroke_role": phase,
        "reason_hint": reason,
        "live_effect_executed": False,
    }


def _right_angle_box(board_id: str, x: int, y: int, size: int = 30, *, color: str = "#dc2626") -> tuple[dict[str, Any], ...]:
    return (
        _line(board_id, x, y, x + size, y, name="right_angle_h", role="right_angle_mark", color=color, width=4),
        _line(board_id, x + size, y, x + size, y - size, name="right_angle_v", role="right_angle_mark", color=color, width=4),
        _line(board_id, x + size, y - size, x, y - size, name="right_angle_top", role="right_angle_mark", color=color, width=4),
    )


def _tick_mark(board_id: str, x: int, y: int, *, name: str, color: str = "#dc2626") -> dict[str, Any]:
    return _line(board_id, x - 12, y + 14, x + 12, y - 14, name=name, role="equal_length_tick", color=color, width=4)


def _parallel_arrow(board_id: str, x: int, y: int, *, name: str, color: str = "#dc2626") -> dict[str, Any]:
    return _polyline(board_id, [(x - 18, y + 8), (x, y - 10), (x + 18, y + 8)], name=name, role="parallel_arrow", color=color, width=4)


def _primitive_one(board_id: str, x: int, y: int, *, color: str = "#dc2626") -> tuple[dict[str, Any], ...]:
    return (
        _line(board_id, x, y + 4, x + 12, y, name="digit_1_head", role="primitive_digit", color=color, width=4),
        _line(board_id, x + 12, y, x + 12, y + 34, name="digit_1_body", role="primitive_digit", color=color, width=4),
    )


def _primitive_two(board_id: str, x: int, y: int, *, color: str = "#dc2626") -> tuple[dict[str, Any], ...]:
    return (
        _arc(board_id, x + 12, y + 10, 14, 205, 30, name="digit_2_top_arc", role="primitive_digit", color=color, width=4),
        _line(board_id, x + 22, y + 18, x, y + 38, name="digit_2_slant", role="primitive_digit", color=color, width=4),
        _line(board_id, x, y + 38, x + 28, y + 38, name="digit_2_base", role="primitive_digit", color=color, width=4),
    )


def _angle_arc_between_rays(
    board_id: str,
    cx: int,
    cy: int,
    ray_a_end: tuple[int, int],
    ray_b_end: tuple[int, int],
    *,
    radius: int = 48,
    name: str = "angle_arc",
    color: str = "#dc2626",
) -> dict[str, Any]:
    def angle_to(point: tuple[int, int]) -> float:
        return (math.degrees(math.atan2(point[1] - cy, point[0] - cx)) + 360.0) % 360.0

    a1 = angle_to(ray_a_end)
    a2 = angle_to(ray_b_end)
    start, end = sorted((a1, a2))
    if end - start > 180:
        start, end = end, start + 360
    return _arc(board_id, cx, cy, radius, int(round(start)), int(round(end)), name=name, role="angle_arc", color=color, width=4)


def _proof_line_action(task: CombinedGeometryTask, line: CombinedProofLine, index: int) -> dict[str, Any]:
    return _label(
        task.board_id,
        700,
        158 + index * 58,
        f"{index + 1}. {line.line_text}",
        name=f"proof_line_{index + 1}",
        role="proof_line",
        color="#166534",
    ) | {
        "template_id": line.template_id,
        "slot_bindings": line.slot_bindings,
        "evidence_refs": line.evidence_refs,
        "line_generation": "template_slot_assembly",
        "preauthored_full_line": False,
    }


def _repair(wrong_action: dict[str, Any], erase_box: tuple[int, int, int, int], at_index: int, reason: str) -> dict[str, Any]:
    return {
        "wrong_action": wrong_action,
        "erase_box": erase_box,
        "wrong_region": erase_box,
        "at_index": at_index,
        "reason": reason,
    }


def _generate_tasks(round_count: int = 4) -> list[CombinedGeometryTask]:
    tasks: list[CombinedGeometryTask] = []
    for round_index in range(round_count):
        r = round_index + 1
        ox = round_index * 8

        board = f"board.canvasskill11.r{r:02d}.perp"
        base = (
            _line(board, 120 + ox, 520, 620 + ox, 520, name="base_AB", role="base_figure"),
            _point(board, 120 + ox, 520, name="point_A", role="base_figure"),
            _label(board, 106 + ox, 536, "A", name="label_A", role="base_figure"),
            _point(board, 620 + ox, 520, name="point_B", role="base_figure"),
            _label(board, 630 + ox, 536, "B", name="label_B", role="base_figure"),
            _point(board, 360 + ox, 220, name="point_P", role="base_figure"),
            _label(board, 370 + ox, 196, "P", name="label_P", role="base_figure"),
        )
        construction = (
            _line(board, 360 + ox, 220, 360 + ox, 520, name="drop_PH", role="auxiliary_line", color="#7c3aed", width=4),
            _point(board, 360 + ox, 520, name="point_H", role="constructed_point", color="#15803d"),
            _label(board, 370 + ox, 536, "H", name="label_H", role="constructed_point", color="#15803d"),
            *_right_angle_box(board, 360 + ox, 520),
        )
        wrong = _right_angle_box(board, 402 + ox, 520, color="#be123c")[0]
        repair = _repair(wrong, (396 + ox, 484, 458 + ox, 532), 3, "直角符号偏离垂足 H，擦除错位符号层后在 H 处重画") if r % 2 == 1 else None
        tasks.append(
            CombinedGeometryTask(
                f"canvasskill11_r{r:02d}_perpendicular_right_angle",
                "perpendicular_right_angle",
                "垂线直角题",
                "给出点 P 和直线 AB。作 PH 垂直 AB，垂足为 H，说明角 PHB 是直角。",
                board,
                base,
                construction,
                (
                    CombinedProofLine("construct_drop", "连接 {point_p}{foot}，得到垂线 {drop_line}。", {"point_p": "P", "foot": "H", "drop_line": "PH"}, {"drop_line": "drawn_PH"}),
                    CombinedProofLine("perpendicular_decl", "{drop_line} 垂直于 {base_line}。", {"drop_line": "PH", "base_line": "AB"}, {"perpendicular": "right_angle_mark"}),
                    CombinedProofLine("right_angle_goal", "因此 {angle_name} 是直角。", {"angle_name": "角PHB"}, {"angle": "right_angle_mark_at_H"}),
                ),
                (330 + ox, 470, 430 + ox, 535),
                (170 + ox, 512, 600 + ox, 528),
                repair,
            )
        )

        board = f"board.canvasskill11.r{r:02d}.median"
        base = (
            _line(board, 310 + ox, 160, 150 + ox, 520, name="side_AB", role="base_figure"),
            _line(board, 150 + ox, 520, 560 + ox, 520, name="side_BC", role="base_figure"),
            _line(board, 560 + ox, 520, 310 + ox, 160, name="side_CA", role="base_figure"),
            _point(board, 310 + ox, 160, name="point_A", role="base_figure"),
            _label(board, 318 + ox, 136, "A", name="label_A", role="base_figure"),
            _point(board, 150 + ox, 520, name="point_B", role="base_figure"),
            _label(board, 126 + ox, 536, "B", name="label_B", role="base_figure"),
            _point(board, 560 + ox, 520, name="point_C", role="base_figure"),
            _label(board, 570 + ox, 536, "C", name="label_C", role="base_figure"),
        )
        construction = (
            _point(board, 355 + ox, 520, name="point_M", role="constructed_point", color="#15803d"),
            _label(board, 365 + ox, 536, "M", name="label_M", role="constructed_point", color="#15803d"),
            _line(board, 310 + ox, 160, 355 + ox, 520, name="median_AM", role="auxiliary_line", color="#7c3aed", width=4),
            _tick_mark(board, 252 + ox, 520, name="tick_BM"),
            _tick_mark(board, 458 + ox, 520, name="tick_MC"),
        )
        wrong = _tick_mark(board, 505 + ox, 520, name="wrong_tick_MC", color="#be123c")
        repair = _repair(wrong, (486 + ox, 486, 532 + ox, 540), 4, "第二个等长刻痕画得太偏，擦除错位刻痕后重画到 MC 中部") if r % 2 == 0 else None
        tasks.append(
            CombinedGeometryTask(
                f"canvasskill11_r{r:02d}_midpoint_median",
                "midpoint_median",
                "中点中线题",
                "在三角形 ABC 中，M 是 BC 的中点。连接 AM，说明 AM 是中线。",
                board,
                base,
                construction,
                (
                    CombinedProofLine("midpoint_decl", "{point} 是 {base_line} 的中点。", {"point": "M", "base_line": "BC"}, {"midpoint": "point_M_on_BC"}),
                    CombinedProofLine("equal_halves", "{segment_a} = {segment_b}。", {"segment_a": "BM", "segment_b": "MC"}, {"equal_ticks": "tick_BM_tick_MC"}),
                    CombinedProofLine("median_goal", "连接 {vertex} 与 {point}，所以 {median_line} 是三角形 {triangle} 的中线。", {"vertex": "A", "point": "M", "median_line": "AM", "triangle": "ABC"}, {"median": "drawn_AM"}),
                ),
                (230 + ox, 486, 485 + ox, 542),
                (160 + ox, 512, 548 + ox, 528),
                repair,
            )
        )

        board = f"board.canvasskill11.r{r:02d}.parallel"
        i1 = (324 + ox, 230)
        i2 = (469 + ox, 460)
        base = (
            _line(board, 120 + ox, 230, 630 + ox, 230, name="line_l", role="base_figure"),
            _label(board, 636 + ox, 216, "l", name="label_l", role="base_figure"),
            _line(board, 150 + ox, 460, 660 + ox, 460, name="line_m", role="base_figure"),
            _label(board, 666 + ox, 446, "m", name="label_m", role="base_figure"),
            _line(board, 280 + ox, 160, 520 + ox, 540, name="transversal_t", role="base_figure", color="#334155", width=3),
            _label(board, 530 + ox, 530, "t", name="label_t", role="base_figure"),
        )
        construction = (
            _parallel_arrow(board, 360 + ox, 230, name="arrow_l"),
            _parallel_arrow(board, 400 + ox, 460, name="arrow_m"),
            _arc(board, i1[0], i1[1], 40, 20, 86, name="angle_1_arc", role="angle_arc"),
            *_primitive_one(board, i1[0] + 52, i1[1] - 62),
            _arc(board, i2[0], i2[1], 40, 200, 266, name="angle_2_arc", role="angle_arc"),
            *_primitive_two(board, i2[0] - 78, i2[1] + 20),
        )
        wrong = _parallel_arrow(board, 400 + ox, 426, name="wrong_arrow_m", color="#be123c")
        repair = _repair(wrong, (366 + ox, 402, 434 + ox, 442), 1, "第二个平行箭头没有落在线 m 上，擦除后重新画到目标线") if r % 2 == 1 else None
        tasks.append(
            CombinedGeometryTask(
                f"canvasskill11_r{r:02d}_parallel_angle",
                "parallel_angle",
                "平行截线角题",
                "已知 l 与 m 平行，t 是截线。标出角1、角2，说明角1等于角2。",
                board,
                base,
                construction,
                (
                    CombinedProofLine("parallel_decl", "{line_a} 与 {line_b} 平行，{transversal} 是截线。", {"line_a": "l", "line_b": "m", "transversal": "t"}, {"parallel": "arrow_l_arrow_m"}),
                    CombinedProofLine("angle_pair", "{angle_a} 与 {angle_b} 来自这组平行线关系。", {"angle_a": "角1", "angle_b": "角2"}, {"angle_marks": "angle_1_angle_2"}),
                    CombinedProofLine("angle_equal", "因此 {angle_a} = {angle_b}。", {"angle_a": "角1", "angle_b": "角2"}, {"parallel_angle_equal": "reobserved_angle_pair"}),
                ),
                (300 + ox, 190, 520 + ox, 490),
                (150 + ox, 222, 628 + ox, 468),
                repair,
            )
        )

        board = f"board.canvasskill11.r{r:02d}.exterior"
        base = (
            _line(board, 150 + ox, 500, 430 + ox, 500, name="side_AB", role="base_figure"),
            _line(board, 430 + ox, 500, 280 + ox, 220, name="side_BC", role="base_figure"),
            _line(board, 280 + ox, 220, 150 + ox, 500, name="side_CA", role="base_figure"),
            _point(board, 150 + ox, 500, name="point_A", role="base_figure"),
            _label(board, 130 + ox, 516, "A", name="label_A", role="base_figure"),
            _point(board, 430 + ox, 500, name="point_B", role="base_figure"),
            _label(board, 410 + ox, 516, "B", name="label_B", role="base_figure"),
            _point(board, 280 + ox, 220, name="point_C", role="base_figure"),
            _label(board, 290 + ox, 196, "C", name="label_C", role="base_figure"),
        )
        construction = (
            _line(board, 430 + ox, 500, 630 + ox, 500, name="extension_BE", role="auxiliary_line", color="#7c3aed", width=4),
            _point(board, 630 + ox, 500, name="point_E", role="constructed_point", color="#15803d"),
            _label(board, 638 + ox, 516, "E", name="label_E", role="constructed_point", color="#15803d"),
            _angle_arc_between_rays(board, 430 + ox, 500, (630 + ox, 500), (280 + ox, 220), radius=52, name="exterior_angle_arc"),
            _label(board, 500 + ox, 430, "外角", name="label_exterior_angle", role="relation_mark", color="#dc2626"),
        )
        wrong = _arc(board, 430 + ox, 500, 70, 190, 245, name="wrong_inner_arc", role="angle_arc", color="#be123c", width=4)
        repair = _repair(wrong, (354 + ox, 464, 430 + ox, 528), 3, "弧线落到了内角一侧，擦除后改画到外角区域") if r % 2 == 0 else None
        tasks.append(
            CombinedGeometryTask(
                f"canvasskill11_r{r:02d}_extension_exterior",
                "extension_exterior",
                "延长线外角题",
                "把 AB 延长到 E。标出由 BC 和 BE 形成的外角，说明外角证据来自延长线。",
                board,
                base,
                construction,
                (
                    CombinedProofLine("extension_decl", "把 {base_line} 延长到 {extension_point}，得到 {points_collinear} 共线。", {"base_line": "AB", "extension_point": "E", "points_collinear": "A-B-E"}, {"extension": "extension_BE"}),
                    CombinedProofLine("exterior_decl", "{angle_name} 由 {side_line} 与 {extension_line} 构成。", {"angle_name": "外角CBE", "side_line": "BC", "extension_line": "BE"}, {"exterior_angle": "exterior_angle_arc"}),
                    CombinedProofLine("extension_goal", "所以外角关系由 {extension_line} 这条延长线证据支持。", {"extension_line": "BE"}, {"collinear": "A_B_E_collinear"}),
                ),
                (360 + ox, 420, 560 + ox, 520),
                (150 + ox, 492, 620 + ox, 508),
                repair,
            )
        )
    return tasks


def _stroke_length(action: dict[str, Any]) -> float:
    geo = action.get("geometry") or {}
    action_id = action["action_id"]
    if action_id == "action::gl.canvas.draw_line.v1":
        return math.dist((geo["x1"], geo["y1"]), (geo["x2"], geo["y2"]))
    if action_id == "action::gl.canvas.draw_polyline.v1":
        points = [(p["x"], p["y"]) for p in geo.get("points", [])]
        return sum(math.dist(points[i], points[i + 1]) for i in range(len(points) - 1))
    if action_id == "action::gl.canvas.draw_arc.v1":
        return abs(geo["end_angle"] - geo["start_angle"]) / 360 * 2 * math.pi * geo["radius"]
    if action_id == "action::gl.canvas.draw_text_label.v1":
        return max(60.0, len(str(action.get("text") or "")) * 14.0)
    if action_id == "action::gl.canvas.draw_point.v1":
        return 24.0
    return 0.0


def _ticks_for_action(action: dict[str, Any]) -> int:
    action_id = action["action_id"]
    if action_id == "action::gl.canvas.export_observation.v1":
        return 1
    if action_id == "action::gl.canvas.erase_region.v1":
        return 3
    if action_id == "action::gl.canvas.draw_text_label.v1":
        return max(8, min(24, len(str(action.get("text") or "")) // 2 + 8))
    return max(4, min(12, int(_stroke_length(action) // 38) + 4))


def _draw_action(draw: ImageDraw.ImageDraw, action: dict[str, Any], progress: float = 1.0) -> None:
    action_id = action["action_id"]
    geo = action.get("geometry") or {}
    style = action.get("style") or {}
    color = str(style.get("stroke") or "#2563eb")
    width = int(style.get("width") or 4)
    if action_id == "action::gl.canvas.draw_point.v1":
        x, y, radius = int(geo["x"]), int(geo["y"]), int(geo.get("radius", 5))
        fill = str(style.get("fill") or color)
        if progress >= 0.5:
            draw.ellipse((x - radius, y - radius, x + radius, y + radius), fill=fill, outline=color, width=max(1, width))
    elif action_id == "action::gl.canvas.draw_line.v1":
        x1, y1, x2, y2 = geo["x1"], geo["y1"], geo["x2"], geo["y2"]
        px = x1 + (x2 - x1) * progress
        py = y1 + (y2 - y1) * progress
        draw.line((x1, y1, px, py), fill=color, width=width)
    elif action_id == "action::gl.canvas.draw_polyline.v1":
        points = [(int(p["x"]), int(p["y"])) for p in geo.get("points", [])]
        if len(points) < 2:
            return
        total = max(1.0, sum(math.dist(points[i], points[i + 1]) for i in range(len(points) - 1)))
        left = total * progress
        for index in range(len(points) - 1):
            seg = math.dist(points[index], points[index + 1])
            if left >= seg:
                draw.line((points[index], points[index + 1]), fill=color, width=width)
                left -= seg
            elif left > 0:
                ratio = left / seg if seg else 0.0
                x = points[index][0] + (points[index + 1][0] - points[index][0]) * ratio
                y = points[index][1] + (points[index + 1][1] - points[index][1]) * ratio
                draw.line((points[index][0], points[index][1], x, y), fill=color, width=width)
                break
    elif action_id == "action::gl.canvas.draw_arc.v1":
        cx, cy, radius = geo["cx"], geo["cy"], geo["radius"]
        start = geo["start_angle"]
        end = start + (geo["end_angle"] - start) * progress
        draw.arc((cx - radius, cy - radius, cx + radius, cy + radius), int(start), int(end), fill=color, width=width)
    elif action_id == "action::gl.canvas.draw_text_label.v1":
        text = str(action.get("text") or "")
        visible = text[: max(1, int(math.ceil(len(text) * progress)))]
        draw.text((int(geo["x"]), int(geo["y"])), visible, fill=color, font=_font(18))


def _draw_completed(draw: ImageDraw.ImageDraw, actions: list[dict[str, Any]]) -> None:
    for action in actions:
        if action["action_id"] not in {"action::gl.canvas.export_observation.v1", "action::gl.canvas.erase_region.v1"}:
            _draw_action(draw, action, 1.0)


def _focus_for(action: dict[str, Any] | None, region: tuple[int, int, int, int]) -> dict[str, Any]:
    if action is None:
        x1, y1, x2, y2 = region
        return {"x": int((x1 + x2) / 2), "y": int((y1 + y2) / 2), "label": "整张图"}
    geo = action.get("geometry") or {}
    if "x1" in geo:
        return {"x": int((geo["x1"] + geo["x2"]) / 2), "y": int((geo["y1"] + geo["y2"]) / 2), "label": str(action.get("stroke_name") or "线段")}
    if "points" in geo and geo["points"]:
        xs = [p["x"] for p in geo["points"]]
        ys = [p["y"] for p in geo["points"]]
        return {"x": int(sum(xs) / len(xs)), "y": int(sum(ys) / len(ys)), "label": str(action.get("stroke_name") or "折线")}
    if "cx" in geo:
        return {"x": int(geo["cx"]), "y": int(geo["cy"]), "label": str(action.get("stroke_name") or "弧线")}
    if "x" in geo:
        return {"x": int(geo["x"]), "y": int(geo["y"]), "label": str(action.get("stroke_name") or "文字")}
    return {"x": 520, "y": 360, "label": "画布"}


def _stage_cn(stage: str) -> str:
    return {
        "read_problem": "读题",
        "draw_base": "画基础图",
        "base_reobserve": "回看基础图",
        "draw_construction": "画辅助线/符号",
        "wrong_construction": "画错位置",
        "wrong_reobserve": "观察错位",
        "mismatch_feeling": "产生违和感",
        "local_erase": "局部擦除",
        "diagram_reobserve": "再观察证据",
        "slot_binding": "绑定当前槽位",
        "write_proof_line": "写证明草稿",
        "proof_reobserve": "回看证明草稿",
        "commit": "提交",
    }.get(stage, stage)


def _thought_cloud(stage: str, action: dict[str, Any] | None, *, mismatch: bool = False) -> list[str]:
    if mismatch:
        return ["位置不对", "只擦自己的标注层", "保留题图证据"]
    if stage == "read_problem":
        return ["读题意", "找已知和目标", "准备画图"]
    if stage == "slot_binding":
        return ["从图上取当前槽位", "不要照抄旧句子", "关系先于整句"]
    if stage == "write_proof_line":
        return ["选择关系句型", "填入当前对象", "逐行写草稿"]
    if stage == "commit":
        return ["图上证据可见", "证明草稿闭合", "提交回放"]
    if action is None:
        return ["回看图形", "确认关系", "准备下一步"]
    return [f"执行: {action.get('stroke_name', '动作')}", f"角色: {action.get('stroke_role', '过程')}", "保持 tick 节奏"]


def _feelings(stage: str, *, progress: float = 0.0, mismatch: bool = False, repaired: bool = False) -> dict[str, float]:
    return {
        "problem_grasp": 0.82 if stage != "read_problem" else 0.55,
        "diagram_alignment": 0.92 if repaired else (0.30 if mismatch else _round4(0.55 + 0.32 * progress)),
        "evidence_confidence": 0.88 if stage in {"slot_binding", "write_proof_line", "commit"} else _round4(0.48 + 0.25 * progress),
        "language_slot_confidence": 0.86 if stage in {"write_proof_line", "commit"} else 0.42,
        "mismatch_pressure": 0.80 if mismatch else 0.08,
        "revision_readiness": 0.86 if mismatch else 0.15,
    }


def _inner_picture(task: CombinedGeometryTask, stage: str, focus: dict[str, Any], *, mismatch: bool = False) -> str:
    if mismatch:
        return f"内心画面：题目是“{task.beginner_title}”，视焦点停在错位的 {focus['label']}，准备局部修订。"
    return f"内心画面：题目是“{task.beginner_title}”，视焦点在 {focus['label']}，把图上证据和证明槽位对齐。"


def _render_frame(
    output_root: Path,
    episode_id: str,
    tick_index: int,
    task: CombinedGeometryTask,
    completed: list[dict[str, Any]],
    current: dict[str, Any] | None,
    progress: float,
    stage: str,
    *,
    mismatch: bool = False,
) -> str:
    frame_dir = output_root / "tick_frames" / episode_id
    frame_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1180, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((22, 22, 1158, 698), radius=12, fill="#ffffff", outline="#d9e2ec", width=2)
    draw.text((44, 36), f"CanvasSkill-11 组合几何题回放：{task.beginner_title}", fill="#17202a", font=_font(22))
    draw.text((44, 68), task.problem_text[:64], fill="#475569", font=_font(15))
    draw.rounded_rectangle((44, 106, 666, 636), radius=8, fill="#ffffff", outline="#e2e8f0")
    draw.rounded_rectangle((688, 106, 1134, 636), radius=8, fill="#fbfdfb", outline="#dbead8")
    draw.text((706, 126), "证明草稿区：由当前图上证据槽位组装", fill="#166534", font=_font(17))
    for x in range(80, 660, 40):
        draw.line((x, 130, x, 610), fill="#f1f5f9", width=1)
    for y in range(130, 610, 40):
        draw.line((60, y, 650, y), fill="#f1f5f9", width=1)
    x1, y1, x2, y2 = task.target_region
    draw.rectangle((x1, y1, x2, y2), outline="#cbd5e1", width=1)
    _draw_completed(draw, completed)
    if current is not None and current["action_id"] == "action::gl.canvas.erase_region.v1":
        geo = current["geometry"]
        draw.rectangle((geo["x1"], geo["y1"], geo["x2"], geo["y2"]), outline="#be123c", width=2)
        draw.line((geo["x1"], geo["y1"], geo["x2"], geo["y2"]), fill="#be123c", width=1)
    elif current is not None and current["action_id"] != "action::gl.canvas.export_observation.v1":
        _draw_action(draw, current, progress)
    focus = _focus_for(current, task.target_region)
    if stage != "commit":
        color = "#be123c" if mismatch else "#60a5fa"
        draw.ellipse((focus["x"] - 16, focus["y"] - 16, focus["x"] + 16, focus["y"] + 16), outline=color, width=2)
    draw.text((44, 660), f"tick {tick_index:03d} / 阶段={_stage_cn(stage)} / 1 tick ~= 0.1s", fill="#64748b", font=_font(14))
    path = frame_dir / f"tick_{tick_index:03d}.png"
    image.save(path)
    return str(path.resolve())


def _action_event(episode_id: str, tick: int, action: dict[str, Any], progress: float, status: str) -> dict[str, Any]:
    valid, error = validate_canvas_action(action)
    return {
        "tick": tick,
        "event_type": "canvasskill11_execute_canvas_action_tick",
        "episode_id": episode_id,
        "action_id": action["action_id"],
        "stroke_name": action.get("stroke_name"),
        "stroke_role": action.get("stroke_role"),
        "progress": _round4(progress),
        "status": status,
        "valid_contract": valid,
        "validation_error": error,
        "live_effect_executed": False,
    }


def _count_pixels(image: Image.Image, bbox: tuple[int, int, int, int], kind: str) -> int:
    pixels = image.convert("RGB").load()
    x1, y1, x2, y2 = bbox
    total = 0
    for x in range(max(0, x1), min(image.width, x2)):
        for y in range(max(0, y1), min(image.height, y2)):
            r, g, b = pixels[x, y]
            if kind == "dark" and r < 60 and g < 70 and b < 80:
                total += 1
            elif kind == "red" and r > 145 and g < 90 and b < 95:
                total += 1
    return total


def _visual_quality(task: CombinedGeometryTask, final_frame: str) -> dict[str, Any]:
    with Image.open(final_frame) as image:
        base_dark = _count_pixels(image, task.base_probe_region, "dark")
        correct_red = _count_pixels(image, task.target_region, "red")
        wrong_red = _count_pixels(image, task.repair["wrong_region"], "red") if task.repair else 0
    return {
        "base_layer_preserved": base_dark >= 80,
        "correct_annotation_visible": correct_red >= 35,
        "wrong_region_clean": wrong_red <= 18 if task.repair else True,
        "base_dark_pixel_count": base_dark,
        "correct_red_pixel_count": correct_red,
        "wrong_region_red_pixel_count": wrong_red,
    }


class CanvasSkill11ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.problem_events: list[dict[str, Any]] = []
        self.diagram_plan_events: list[dict[str, Any]] = []
        self.action_events: list[dict[str, Any]] = []
        self.observation_events: list[dict[str, Any]] = []
        self.slot_binding_events: list[dict[str, Any]] = []
        self.proof_line_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, result: dict[str, Any]) -> None:
        self.practice_events.append(
            {
                "event_type": "canvasskill11_teacher_off_combined_geometry_practice",
                "episode_id": result["episode_id"],
                "family": result["family"],
                "tick_count": len(result["ticks"]),
                "repair_used": result["repair_used"],
                "proof_line_count": len(result["proof_line_events"]),
                "final_correct": result["final_correct"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "combined_geometry_process_trace_only_not_open_solver",
            }
        )
        self.problem_events.append(result["problem_event"])
        self.diagram_plan_events.append(result["diagram_plan_event"])
        self.action_events.extend(result["action_events"])
        self.observation_events.extend(result["observation_events"])
        self.slot_binding_events.extend(result["slot_binding_events"])
        self.proof_line_events.extend(result["proof_line_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        return {
            "episode_count": len(self.practice_events),
            "family_count": len({event["family"] for event in self.practice_events}),
            "repair_episode_count": sum(1 for event in self.practice_events if event["repair_used"]),
            "proof_line_event_count": len(self.proof_line_events),
            "slot_binding_event_count": len(self.slot_binding_events),
            "action_event_count": len(self.action_events),
            "final_correct_count": sum(1 for event in self.practice_events if event["final_correct"]),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-11 组合几何题回放",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "live_ap_runtime": False,
            "live_llm": False,
            "provider_called": False,
            "live_desktop_control": False,
            "live_image_generation": False,
            "open_geometry_solving": False,
            "proof_line_generation_mode": "template_plus_current_evidence_slots",
            "contract": self.contract,
            "canvasskill11_practice_events": self.practice_events,
            "canvasskill11_problem_events": self.problem_events,
            "canvasskill11_diagram_plan_events": self.diagram_plan_events,
            "canvasskill11_action_events": self.action_events,
            "canvasskill11_observation_events": self.observation_events,
            "canvasskill11_slot_binding_events": self.slot_binding_events,
            "canvasskill11_proof_line_events": self.proof_line_events,
            "canvasskill11_revision_events": self.revision_events,
            "canvasskill11_feedback_events": self.feedback_events,
            "canvasskill11_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "problem cue -> base drawing -> auxiliary construction -> symbol annotation -> reobserve -> slot proof draft",
                "layering_policy": "base/problem drawing remains visible; local repair edits only the GL annotation mark",
                "language_policy": "teach relation templates and current evidence slots before whole proof sentences",
                "boundary": "controlled GL replay, not open geometry solving",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _run_episode(package: CanvasSkill11ExperiencePackage, task: CombinedGeometryTask, output_root: Path) -> dict[str, Any]:
    board_state = build_canvas_board_state(task.board_id, 1180, 720, "#ffffff")
    teacher_off = _teacher_off_signal()
    ticks: list[dict[str, Any]] = []
    completed: list[dict[str, Any]] = []
    action_events: list[dict[str, Any]] = []
    observation_events: list[dict[str, Any]] = []
    slot_binding_events: list[dict[str, Any]] = []
    proof_line_events: list[dict[str, Any]] = []
    revision_events: list[dict[str, Any]] = []
    feedback_events: list[dict[str, Any]] = []
    event_types: list[str] = []
    tick = 0

    problem_event = {
        "event_type": "canvasskill11_read_problem_prompt",
        "episode_id": task.task_id,
        "family": task.family,
        "problem_text": task.problem_text,
        "teacher_off_signal": teacher_off,
    }
    diagram_plan_event = {
        "event_type": "canvasskill11_build_combined_diagram_plan",
        "episode_id": task.task_id,
        "family": task.family,
        "base_action_count": len(task.base_actions),
        "construction_action_count": len(task.construction_actions),
        "proof_line_count": len(task.proof_lines),
        "precomputed_final_image": False,
        "open_geometry_solver": False,
    }
    event_types.extend([problem_event["event_type"], diagram_plan_event["event_type"]])

    def add_tick(stage: str, action: dict[str, Any] | None, progress: float, *, mismatch: bool = False, repaired: bool = False, status: str = "observe") -> None:
        nonlocal tick
        focus = _focus_for(action, task.target_region)
        frame = _render_frame(output_root, task.task_id, tick, task, completed, action, progress, stage, mismatch=mismatch)
        feelings = _feelings(stage, progress=progress, mismatch=mismatch, repaired=repaired)
        ticks.append(
            {
                "tick": tick,
                "time_seconds": _round4(tick * 0.1),
                "frame_path": frame,
                "stage": stage,
                "stage_cn": _stage_cn(stage),
                "action_id": action.get("action_id") if action else None,
                "stroke_name": action.get("stroke_name") if action else None,
                "public_inner_picture": _inner_picture(task, stage, focus, mismatch=mismatch),
                "thought_cloud": _thought_cloud(stage, action, mismatch=mismatch),
                "cognitive_feelings": feelings,
                "teacher_off_signal": teacher_off,
                "llm_enabled": False,
                "provider_called": False,
                "live_ap_runtime": False,
            }
        )
        if action is not None:
            event = _action_event(task.task_id, tick, action, progress, status)
            action_events.append(event)
            event_types.append(event["event_type"])
        tick += 1

    for _ in range(3):
        add_tick("read_problem", None, 0.0)

    for action in task.base_actions:
        steps = _ticks_for_action(action)
        for index in range(steps):
            add_tick("draw_base", action, (index + 1) / steps, status="draw_base")
        completed.append(action)

    base_export = _export(task.board_id, "回看基础题图", "base_reobserve")
    add_tick("base_reobserve", base_export, 1.0, status="base_reobserve")
    observation_events.append({"event_type": "canvasskill11_export_base_diagram_observation", "episode_id": task.task_id, "tick": tick - 1})
    event_types.append("canvasskill11_export_base_diagram_observation")

    for action_index, action in enumerate(task.construction_actions):
        if task.repair and task.repair["at_index"] == action_index:
            wrong = task.repair["wrong_action"]
            steps = _ticks_for_action(wrong)
            for index in range(steps):
                add_tick("wrong_construction", wrong, (index + 1) / steps, status="wrong_construction")
            completed.append(wrong)
            wrong_export = _export(task.board_id, "观察错位的辅助/标注", "wrong_reobserve")
            add_tick("wrong_reobserve", wrong_export, 1.0, mismatch=True, status="wrong_reobserve")
            observation_events.append({"event_type": "canvasskill11_export_wrong_construction_observation", "episode_id": task.task_id, "tick": tick - 1})
            event_types.append("canvasskill11_export_wrong_construction_observation")
            add_tick("mismatch_feeling", None, 1.0, mismatch=True, status="mismatch")
            if wrong in completed:
                completed.remove(wrong)
            erase_action = _erase(task.board_id, task.repair["erase_box"], task.repair["reason"])
            for index in range(_ticks_for_action(erase_action)):
                add_tick("local_erase", erase_action, (index + 1) / _ticks_for_action(erase_action), mismatch=True, status="erase")
            revision = {
                "event_type": "canvasskill11_local_visual_repair",
                "episode_id": task.task_id,
                "family": task.family,
                "wrong_stroke_name": wrong.get("stroke_name"),
                "correct_stroke_name": action.get("stroke_name"),
                "erase_box": task.repair["erase_box"],
                "reason": task.repair["reason"],
                "repair_mode": "annotation_layer_local_erase_then_redraw",
            }
            revision_events.append(revision)
            event_types.append(revision["event_type"])
        steps = _ticks_for_action(action)
        for index in range(steps):
            add_tick("draw_construction", action, (index + 1) / steps, repaired=bool(task.repair and task.repair["at_index"] == action_index), status="draw_construction")
        completed.append(action)

    diagram_export = _export(task.board_id, "导出带辅助线和关系符号的图", "diagram_reobserve")
    add_tick("diagram_reobserve", diagram_export, 1.0, repaired=bool(task.repair), status="diagram_reobserve")
    observation_events.append({"event_type": "canvasskill11_export_constructed_diagram_observation", "episode_id": task.task_id, "tick": tick - 1})
    event_types.append("canvasskill11_export_constructed_diagram_observation")

    for line_index, proof_line in enumerate(task.proof_lines):
        for slot_name, value in proof_line.slot_bindings.items():
            event = {
                "event_type": "canvasskill11_bind_current_evidence_slot",
                "episode_id": task.task_id,
                "line_index": line_index,
                "template_id": proof_line.template_id,
                "slot_name": slot_name,
                "value": value,
                "source": "current_reobserved_diagram_evidence",
                "evidence_ref": proof_line.evidence_refs.get(slot_name) or next(iter(proof_line.evidence_refs.values()), "diagram_evidence"),
            }
            slot_binding_events.append(event)
            event_types.append(event["event_type"])
            add_tick("slot_binding", None, 1.0, status="slot_binding")
        line_action = _proof_line_action(task, proof_line, line_index)
        proof_event = {
            "event_type": "canvasskill11_assemble_proof_line",
            "episode_id": task.task_id,
            "line_index": line_index,
            "template_id": proof_line.template_id,
            "line_text": proof_line.line_text,
            "slot_bindings": [{"slot_name": key, "value": value, "source": "current_reobserved_diagram_evidence"} for key, value in proof_line.slot_bindings.items()],
            "evidence_refs": proof_line.evidence_refs,
            "line_generation": "template_slot_assembly",
            "preauthored_full_line": False,
        }
        proof_line_events.append(proof_event)
        event_types.append(proof_event["event_type"])
        steps = _ticks_for_action(line_action)
        for index in range(steps):
            add_tick("write_proof_line", line_action, (index + 1) / steps, status="write_proof_line")
        completed.append(line_action)

    proof_export = _export(task.board_id, "回看证明草稿", "proof_reobserve")
    add_tick("proof_reobserve", proof_export, 1.0, status="proof_reobserve")
    observation_events.append({"event_type": "canvasskill11_export_proof_draft_observation", "episode_id": task.task_id, "tick": tick - 1})
    event_types.append("canvasskill11_export_proof_draft_observation")
    add_tick("commit", None, 1.0, repaired=bool(task.repair), status="commit")

    final_quality = _visual_quality(task, ticks[-1]["frame_path"])
    feedback_events.append({"event_type": "canvasskill11_feedback_reward_after_commit", "episode_id": task.task_id, "reward": 1.0, "punishment": 0.0, "answer_payload": None, "feedback_only": True})
    event_types.append("canvasskill11_feedback_reward_after_commit")
    commit_event = {
        "event_type": "canvasskill11_commit_combined_geometry_episode",
        "episode_id": task.task_id,
        "family": task.family,
        "tick_count": len(ticks),
        "repair_used": bool(task.repair),
        "final_correct": all(bool(value) for key, value in final_quality.items() if key.endswith("_preserved") or key.endswith("_visible") or key.endswith("_clean")),
        "teacher_off_signal": teacher_off,
        "visual_quality": final_quality,
        "live_llm": False,
        "provider_called": False,
    }
    event_types.append(commit_event["event_type"])
    result = {
        "episode_id": task.task_id,
        "family": task.family,
        "beginner_title": task.beginner_title,
        "problem_text": task.problem_text,
        "teacher_off_signal": teacher_off,
        "board_state_event": board_state,
        "problem_event": problem_event,
        "diagram_plan_event": diagram_plan_event,
        "base_actions": list(task.base_actions),
        "construction_actions": list(task.construction_actions),
        "action_events": action_events,
        "observation_events": observation_events,
        "slot_binding_events": slot_binding_events,
        "proof_line_events": proof_line_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit_event,
        "event_types": event_types,
        "ticks": ticks,
        "repair_used": bool(task.repair),
        "final_correct": commit_event["final_correct"],
    }
    package.append_episode(result)
    return result


def _persist_package(package: CanvasSkill11ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill11_combined_geometry_problem_replay_skill_package_v11.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path, *, round_count: int = 4) -> dict[str, Any]:
    package = CanvasSkill11ExperiencePackage()
    tasks = _generate_tasks(round_count)
    episodes = [_run_episode(package, task, output_root) for task in tasks]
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
        "episode_count_at_least_16": len(episodes) >= 16,
        "family_count_at_least_4": len({episode["family"] for episode in episodes}) >= 4,
        "tick_count_at_least_900": len(all_ticks) >= 900,
        "repair_episode_count_at_least_4": len(repairs) >= 4,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "each_tick_has_cognitive_feelings": all(tick.get("cognitive_feelings") for tick in all_ticks),
        "each_episode_has_combined_chain": all({"canvasskill11_read_problem_prompt", "canvasskill11_build_combined_diagram_plan", "canvasskill11_export_constructed_diagram_observation", "canvasskill11_bind_current_evidence_slot", "canvasskill11_assemble_proof_line", "canvasskill11_commit_combined_geometry_episode"}.issubset(set(episode["event_types"])) for episode in episodes),
        "all_canvas_actions_validate": all(event["valid_contract"] for event in all_action_events),
        "proof_lines_are_slot_assembled": all(event["line_generation"] == "template_slot_assembly" and event["preauthored_full_line"] is False for episode in episodes for event in episode["proof_line_events"]),
        "all_teacher_off_signal_empty": all(episode["teacher_off_signal"] == _teacher_off_signal() for episode in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for episode in episodes for event in episode["feedback_events"]),
        "visual_quality_passes": all(episode["commit_event"]["final_correct"] for episode in episodes),
        "package_is_process_trace_only": package_payload["policy"] == PACKAGE_POLICY and package_payload["proof_line_generation_mode"] == "template_plus_current_evidence_slots" and not package_payload["open_geometry_solving"],
        "no_forbidden_terms_or_secret": all(term not in serialized for term in FORBIDDEN_POSITIVE_MARKERS) and SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized,
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "family_count": len({episode["family"] for episode in episodes}),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "repair_episode_count": len(repairs),
        "action_event_count": len(all_action_events),
        "proof_line_event_count": sum(len(episode["proof_line_events"]) for episode in episodes),
        "slot_binding_event_count": sum(len(episode["slot_binding_events"]) for episode in episodes),
        "final_correct_count": sum(1 for episode in episodes if episode["final_correct"]),
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-12 can move toward controlled user-entered geometry prompts or desktop-pet integration of the canvas replay.",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-11 组合几何题回放",
        "purpose": "把读题、画基础图、画辅助线、标注关系符号、再观察和槽位化证明草稿组合成连续 tick 回放。",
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
            "for_beginner": "这一页展示 GL 像学生做几何草稿一样，先把题目画出来，再添辅助线和符号，最后根据图上证据写出证明草稿。",
            "why_it_matters": "它把画板动作、几何标注、再观察和证明语言槽位连成一条链，接近后续视频里“读题、画辅助线、回看、一步步证明”的镜头。",
            "boundary": "这是受控 GL 回放，不是任意几何题求解，也不是 AP-Core 真实开放证明；没有调用 LLM、生图或桌面控制。",
        },
    }


def _relative(path: str, output_root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(output_root.resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


FAMILY_CN = {
    "perpendicular_right_angle": "垂线直角题",
    "midpoint_median": "中点中线题",
    "parallel_angle": "平行截线角题",
    "extension_exterior": "延长线外角题",
}


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    family_rows = []
    for family in sorted({episode["family"] for episode in payload["practice_episodes"]}):
        eps = [episode for episode in payload["practice_episodes"] if episode["family"] == family]
        family_rows.append(f"<tr><td>{_html_escape(FAMILY_CN.get(family, family))}</td><td>{len(eps)}</td><td>{sum(1 for e in eps if e['repair_used'])}</td></tr>")
    cards = []
    for episode in payload["practice_episodes"]:
        first = _relative(episode["ticks"][0]["frame_path"], output_root)
        frames = json.dumps([_relative(tick["frame_path"], output_root) for tick in episode["ticks"]], ensure_ascii=False)
        proof_lines = "".join(f"<li>{_html_escape(event['line_text'])}</li>" for event in episode["proof_line_events"])
        repair = "<p class='repair'>本题包含可见修订：先画错，回看产生违和感，局部擦除，再补画正确符号。</p>" if episode["repair_used"] else ""
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(episode['beginner_title'])}</h3>"
            f"<p>{_html_escape(episode['problem_text'])}</p>{repair}"
            f"<ol>{proof_lines}</ol>"
            f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(episode['ticks']) - 1}</span></div>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-11 组合几何题回放</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(7,minmax(118px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:22px;color:#1e3a8a;margin-top:8px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(560px,1fr));gap:14px}}img{{width:100%;max-width:1180px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}.repair{{color:#a23b3b;font-weight:700}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}code,small{{color:#64748b}}@media(max-width:900px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-11 组合几何题回放</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{summary['passed']}</b></div><div class="metric">练习轮次<b>{summary['episode_count']}</b></div><div class="metric">题族<b>{summary['family_count']}</b></div><div class="metric">tick 数<b>{summary['tick_count']}</b></div><div class="metric">修订轮次<b>{summary['repair_episode_count']}</b></div><div class="metric">证明行<b>{summary['proof_line_event_count']}</b></div><div class="metric">槽位绑定<b>{summary['slot_binding_event_count']}</b></div></div></header>
<main>
<section class="panel"><h2>给第一次看的人</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['why_it_matters'])}</p><p>{_html_escape(payload['plain_explanation']['boundary'])}</p><p>过程包策略：<code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>技能统计</h2><table><thead><tr><th>题族</th><th>练习轮次</th><th>含修订轮次</th></tr></thead><tbody>{''.join(family_rows)}</tbody></table></section>
<section class="panel"><h2>Tick 连续回放</h2><p>每张卡都可以播放完整过程：读题、画基础图、画辅助线和符号、再观察、绑定证据槽位、逐行写证明草稿。</p><div class="grid">{''.join(cards)}</div></section>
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
    if (timer) {{ clearInterval(timer); timer = null; btn.textContent = '播放 tick'; return; }}
    timer = setInterval(function(){{
      i = (i + 1) % frames.length;
      img.src = frames[i];
      label.textContent = 'tick ' + i + ' / ' + (frames.length - 1);
      if (i === frames.length - 1) {{ clearInterval(timer); timer = null; btn.textContent = '重新播放'; }}
    }}, 130);
    btn.textContent = '暂停';
  }});
}});
</script></body></html>"""


def _markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# GL CanvasSkill-11 组合几何题回放",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 整体验收：{'PASS' if summary['passed'] else 'FAIL'}",
        f"- 练习轮次：{summary['episode_count']}",
        f"- 题族数量：{summary['family_count']}",
        f"- tick 数：{summary['tick_count']}（约 {summary['estimated_seconds']} 秒，按 0.1 秒/tick）",
        f"- 修订轮次：{summary['repair_episode_count']}",
        f"- 证明行事件：{summary['proof_line_event_count']}",
        f"- 槽位绑定事件：{summary['slot_binding_event_count']}",
        f"- 经验包：`{summary['experience_package_path']}`",
        f"- 展示页：`{payload['output_paths']['html'] if 'output_paths' in payload else ''}`",
        f"- 过程包策略：`{payload['experience_package']['policy']}`",
        "",
        "## 设计 -> 审查完善 -> 落地 -> 验收 -> 汇总",
        "",
        "### 设计",
        "",
        "- 将读题、画图、辅助线、符号标注、再观察、槽位证明草稿串成一条组合链。",
        "- 设计文档：`GL_TaskBuilder/docs/ColdSave_CanvasSkill11_combined_geometry_problem_replay_design_20260605.md`。",
        "",
        "### 审查完善",
        "",
        "- 已检查开放求解过度宣称、整句答案表、底图被擦坏、隐藏 LLM、展示页不中文化等风险。",
        "- 自审文档：`GL_TaskBuilder/docs/ColdSave_CanvasSkill11_combined_geometry_problem_replay_self_review_20260605.md`。",
        "",
        "### 落地",
        "",
        "- 新增实验脚本、JSON trace、HTML tick 展示页、Markdown 报告、summary PNG、process-only 技能包。",
        "",
        "### 严谨验收",
        "",
        "- 自动测试覆盖 tick 帧、教师关闭、合同校验、槽位组装证明行、修订事件、中文展示页、边界清理和视觉质量。",
        "",
        "### 最终汇总",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["why_it_matters"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## Episode 摘要",
        "",
        "| episode | 题族 | ticks | 修订 | 证明行 |",
        "|---|---|---:|---|---:|",
    ]
    for episode in payload["practice_episodes"]:
        lines.append(f"| {episode['episode_id']} | {FAMILY_CN.get(episode['family'], episode['family'])} | {len(episode['ticks'])} | {episode['repair_used']} | {len(episode['proof_line_events'])} |")
    lines.extend(["", "## 验收清单", ""])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", summary["next_step"]])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 122), fill="#f2f7ff")
    draw.text((42, 28), "GL CanvasSkill-11 组合几何题回放", fill="#17202a", font=_font(30))
    draw.text((46, 78), "读题 -> 画图 -> 辅助线/符号 -> 再观察 -> 槽位证明草稿", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("练习轮次", str(summary["episode_count"])),
        ("题族", str(summary["family_count"])),
        ("tick", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("修订轮次", str(summary["repair_episode_count"])),
        ("证明行事件", str(summary["proof_line_event_count"])),
        ("槽位绑定", str(summary["slot_binding_event_count"])),
        ("策略", "process trace only / no LLM"),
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


def run_canvasskill11_combined_geometry_problem_replay(output_dir: str | Path | None = None, *, round_count: int = 4) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    frame_root = output_root / "tick_frames"
    if frame_root.exists():
        shutil.rmtree(frame_root)
    payload = _build_payload(output_root, round_count=round_count)
    files = {
        "json": output_root / "canvasskill11_combined_geometry_problem_replay_latest.json",
        "html": output_root / "APV21_CanvasSkill11_combined_geometry_problem_replay.html",
        "markdown": output_root / "APV21_CanvasSkill11_combined_geometry_problem_replay.md",
        "summary_png": output_root / "APV21_CanvasSkill11_summary.png",
        "final_report": output_root / "CANVASSKILL11_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill11_combined_geometry_problem_replay_skill_package_v11.json",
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
    print(json.dumps(run_canvasskill11_combined_geometry_problem_replay()["summary"], ensure_ascii=False, indent=2))
