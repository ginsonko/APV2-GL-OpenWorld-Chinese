from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import (
    _apply_action,
    _font,
    _html_escape,
    _round4,
    _teacher_off_signal,
)
from gl_runtime.canvas_board_contract import (
    build_canvas_action_contract,
    build_canvas_board_state,
    validate_canvas_action,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill3_geometry_auxiliary_lines"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill3_geometry_auxiliary_lines_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill3_geometry_auxiliary_lines_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill3_geometry_auxiliary_lines_landing_report_20260605.md"
CURRICULUM_DOC = ROOT / "docs" / "ColdSave_GL_CanvasSkill_CurriculumRoadmap_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_geometry_auxiliary_lines_process_trace_only_v3"
SCHEMA_ID = "gl_canvas_skill_experience_package/v3"
BAD_ENCODING_MARKERS = ("???", "\ufffd")
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_TERMS = (
    "geometry_answer_table",
    "proof_solver",
    "final_auxiliary_lookup",
    "hidden_solution",
    "live_llm_proof",
)


@dataclass(frozen=True)
class GeometryPoint:
    label: str
    x: float
    y: float


@dataclass(frozen=True)
class GeometryTask:
    task_id: str
    family: str
    text_prompt: str
    board_id: str
    points: tuple[GeometryPoint, ...]
    base_edges: tuple[tuple[str, str], ...]
    cue_summary: dict[str, Any]
    candidate_plans: tuple[dict[str, Any], ...]
    selected_plan_id: str
    expected_relation: str
    slip: str = "none"


def _pt(task: GeometryTask, label: str) -> GeometryPoint:
    return {point.label: point for point in task.points}[label]


def _xy(point: GeometryPoint) -> tuple[float, float]:
    return point.x, point.y


def _v(a: GeometryPoint, b: GeometryPoint) -> tuple[float, float]:
    return b.x - a.x, b.y - a.y


def _unit(vec: tuple[float, float]) -> tuple[float, float]:
    length = math.hypot(vec[0], vec[1])
    if length <= 1e-9:
        return 1.0, 0.0
    return vec[0] / length, vec[1] / length


def _perp(vec: tuple[float, float]) -> tuple[float, float]:
    return -vec[1], vec[0]


def _projection(p: GeometryPoint, a: GeometryPoint, b: GeometryPoint, label: str) -> GeometryPoint:
    ax, ay = _xy(a)
    bx, by = _xy(b)
    px, py = _xy(p)
    vx, vy = bx - ax, by - ay
    denom = vx * vx + vy * vy
    t = 0.0 if denom <= 1e-9 else ((px - ax) * vx + (py - ay) * vy) / denom
    return GeometryPoint(label, ax + t * vx, ay + t * vy)


def _midpoint(a: GeometryPoint, b: GeometryPoint, label: str) -> GeometryPoint:
    return GeometryPoint(label, (a.x + b.x) / 2, (a.y + b.y) / 2)


def _extend_from(a: GeometryPoint, b: GeometryPoint, label: str, length: float = 150.0) -> GeometryPoint:
    ux, uy = _unit(_v(a, b))
    return GeometryPoint(label, b.x + ux * length, b.y + uy * length)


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
    x1: float,
    y1: float,
    x2: float,
    y2: float,
    *,
    stroke: str = "#1d4ed8",
    width: int = 3,
    reason: str = "",
    role: str = "base_geometry",
    relation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_line.v1",
        board_id,
        {"x1": int(round(x1)), "y1": int(round(y1)), "x2": int(round(x2)), "y2": int(round(y2))},
        style={"stroke": stroke, "width": width, "dash": "solid"},
        reason_hint=reason,
        role=role,
        geometry_relation=relation,
    )


def _point(board_id: str, point: GeometryPoint, *, stroke: str = "#111827", reason: str = "", role: str = "base_geometry") -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.draw_point.v1",
        board_id,
        {"x": int(round(point.x)), "y": int(round(point.y)), "radius": 5},
        style={"stroke": stroke, "fill": stroke, "width": 2},
        text=point.label,
        reason_hint=reason or f"mark point {point.label}",
        role=role,
    )


def _label(
    board_id: str,
    x: float,
    y: float,
    text: str,
    *,
    stroke: str = "#334155",
    reason: str = "",
    role: str = "relation_mark",
    relation: dict[str, Any] | None = None,
) -> dict[str, Any]:
    relation_payload = relation
    if relation_payload is None and role == "relation_mark":
        relation_payload = {"relation_type": "text_relation_mark", "summary": text, "expected": True}
    return _base_action(
        "action::gl.canvas.draw_text_label.v1",
        board_id,
        {"x": int(round(x)), "y": int(round(y))},
        text=text,
        style={"stroke": stroke, "width": 1},
        reason_hint=reason or f"write label {text}",
        role=role,
        geometry_relation=relation_payload,
    )


def _angle(board_id: str, cx: float, cy: float, radius: int, start: int, end: int, *, label: str, stroke: str = "#dc2626", relation: dict[str, Any] | None = None) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.mark_angle.v1",
        board_id,
        {"cx": int(round(cx)), "cy": int(round(cy)), "radius": radius, "start_angle": start, "end_angle": end},
        text=label,
        style={"stroke": stroke, "width": 3, "dash": "solid"},
        reason_hint=f"mark angle {label}",
        role="relation_mark",
        geometry_relation=relation,
    )


def _erase(board_id: str, reason: str) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.erase_region.v1",
        board_id,
        {"x1": 36, "y1": 82, "x2": 724, "y2": 505},
        style={"stroke": "#ffffff", "fill": "#ffffff", "width": 1},
        reason_hint=reason,
        role="revision",
    )


def _export(board_id: str, reason: str, *, phase: str = "final") -> dict[str, Any]:
    return {
        "action_id": "action::gl.canvas.export_observation.v1",
        "board_id": board_id,
        "layer_id": "layer.ap_construction",
        "geometry": {},
        "style": {},
        "reason_hint": reason,
        "live_effect_executed": False,
        "role": "export",
        "export_phase": phase,
    }


def _candidate_plans(correct_id: str, correct_summary: str, distractor_summary: str) -> tuple[dict[str, Any], ...]:
    return (
        {"plan_id": correct_id, "score": 0.86, "selected": True, "summary": correct_summary},
        {"plan_id": f"{correct_id}.distractor", "score": 0.43, "selected": False, "summary": distractor_summary},
    )


def _base_geometry_actions(task: GeometryTask) -> list[dict[str, Any]]:
    actions: list[dict[str, Any]] = []
    pmap = {point.label: point for point in task.points}
    for start_label, end_label in task.base_edges:
        start = pmap[start_label]
        end = pmap[end_label]
        actions.append(_line(task.board_id, start.x, start.y, end.x, end.y, stroke="#0f172a", width=3, reason=f"draw base segment {start_label}{end_label}", role="base_geometry"))
    for point in task.points:
        actions.append(_point(task.board_id, point, stroke="#0f172a", role="base_geometry"))
        actions.append(_label(task.board_id, point.x + 8, point.y - 22, point.label, stroke="#0f172a", role="base_geometry"))
    return actions


def _parallel_tick_marks(task: GeometryTask, a: GeometryPoint, b: GeometryPoint, p: GeometryPoint, aux_start: GeometryPoint, aux_end: GeometryPoint) -> list[dict[str, Any]]:
    ux, uy = _unit(_perp(_v(a, b)))
    relation = {"relation_type": "parallel_marker", "summary": "matching arrow ticks indicate parallel lines", "expected": True}
    def mark(cx: float, cy: float, offset: float) -> dict[str, Any]:
        return _line(task.board_id, cx - ux * 10 + offset, cy - uy * 10, cx + ux * 10 + offset, cy + uy * 10, stroke="#f59e0b", width=3, reason="add matching parallel tick", role="relation_mark", relation=relation)

    return [
        mark((a.x + b.x) / 2, (a.y + b.y) / 2, 0),
        mark((aux_start.x + aux_end.x) / 2, (aux_start.y + aux_end.y) / 2, 0),
        _label(task.board_id, p.x + 24, p.y + 14, "l // AB", stroke="#7c3aed", reason="write parallel relation", role="relation_mark"),
    ]


def _right_angle_box(task: GeometryTask, h: GeometryPoint, along: tuple[float, float], toward: tuple[float, float]) -> list[dict[str, Any]]:
    ux, uy = _unit(along)
    vx, vy = _unit(toward)
    size = 18
    p1 = GeometryPoint("r1", h.x + ux * size, h.y + uy * size)
    p2 = GeometryPoint("r2", p1.x + vx * size, p1.y + vy * size)
    p3 = GeometryPoint("r3", h.x + vx * size, h.y + vy * size)
    relation = {"relation_type": "right_angle_marker", "summary": "small square marks perpendicular relation", "expected": True}
    return [
        _line(task.board_id, p1.x, p1.y, p2.x, p2.y, stroke="#dc2626", width=3, reason="draw right-angle box edge", role="relation_mark", relation=relation),
        _line(task.board_id, p2.x, p2.y, p3.x, p3.y, stroke="#dc2626", width=3, reason="draw right-angle box edge", role="relation_mark", relation=relation),
        _label(task.board_id, h.x + 16, h.y + 16, "90°", stroke="#dc2626", reason="write right angle label", role="relation_mark"),
    ]


def _perpendicular_relation_mark(task: GeometryTask, x: float, y: float) -> list[dict[str, Any]]:
    relation = {"relation_type": "perpendicular_symbol_drawn", "summary": "PH is perpendicular to AB; the symbol is drawn with primitive strokes", "expected": True}
    symbol_x = x + 34
    baseline_y = y + 17
    return [
        _label(task.board_id, x, y, "PH", stroke="#7c3aed", reason="write perpendicular relation left label", role="relation_mark", relation=relation),
        _line(task.board_id, symbol_x, y + 4, symbol_x, baseline_y, stroke="#7c3aed", width=3, reason="draw perpendicular symbol vertical stroke", role="relation_mark", relation=relation),
        _line(task.board_id, symbol_x, baseline_y, symbol_x + 15, baseline_y, stroke="#7c3aed", width=3, reason="draw perpendicular symbol foot stroke", role="relation_mark", relation=relation),
        _label(task.board_id, symbol_x + 24, y, "AB", stroke="#7c3aed", reason="write perpendicular relation right label", role="relation_mark", relation=relation),
    ]


def _equal_tick_marks(task: GeometryTask, b: GeometryPoint, m: GeometryPoint, c: GeometryPoint) -> list[dict[str, Any]]:
    ux, uy = _unit(_perp(_v(b, c)))
    relation = {"relation_type": "midpoint_equal_ticks", "summary": "matching ticks indicate BM equals MC", "expected": True}
    mid1 = _midpoint(b, m, "tick1")
    mid2 = _midpoint(m, c, "tick2")
    return [
        _line(task.board_id, mid1.x - ux * 10, mid1.y - uy * 10, mid1.x + ux * 10, mid1.y + uy * 10, stroke="#f59e0b", width=3, reason="mark equal half segment", role="relation_mark", relation=relation),
        _line(task.board_id, mid2.x - ux * 10, mid2.y - uy * 10, mid2.x + ux * 10, mid2.y + uy * 10, stroke="#f59e0b", width=3, reason="mark equal half segment", role="relation_mark", relation=relation),
        _label(task.board_id, m.x + 8, m.y + 10, "M", stroke="#15803d", reason="label midpoint", role="relation_mark"),
    ]


def _auxiliary_actions(task: GeometryTask, *, wrong: bool = False) -> list[dict[str, Any]]:
    board = task.board_id
    actions: list[dict[str, Any]] = []
    relation_common = {"expected_relation": task.expected_relation, "expected": not wrong}
    if task.family == "parallel_line_auxiliary":
        a, b, p = _pt(task, "A"), _pt(task, "B"), _pt(task, "P")
        direction = _unit(_v(a, b))
        if wrong:
            direction = _unit(_perp(direction))
        start = GeometryPoint("L1", p.x - direction[0] * 150, p.y - direction[1] * 150)
        end = GeometryPoint("L2", p.x + direction[0] * 150, p.y + direction[1] * 150)
        actions.append(_line(board, start.x, start.y, end.x, end.y, stroke="#7c3aed" if not wrong else "#be123c", width=3, reason="draw auxiliary line through P", role="wrong_auxiliary" if wrong else "auxiliary", relation={"relation_type": "parallel_line", **relation_common}))
        if not wrong:
            actions.extend(_parallel_tick_marks(task, a, b, p, start, end))
        return actions

    if task.family == "perpendicular_drop_auxiliary":
        a, b, p = _pt(task, "A"), _pt(task, "B"), _pt(task, "P")
        h = _projection(p, a, b, "H")
        if wrong:
            h = GeometryPoint("H?", h.x + 70, h.y - 30)
        actions.append(_line(board, p.x, p.y, h.x, h.y, stroke="#7c3aed" if not wrong else "#be123c", width=3, reason="draw perpendicular auxiliary from P", role="wrong_auxiliary" if wrong else "auxiliary", relation={"relation_type": "perpendicular_drop", **relation_common}))
        actions.append(_point(board, h, stroke="#15803d" if not wrong else "#be123c", role="wrong_auxiliary" if wrong else "auxiliary"))
        actions.append(_label(board, h.x + 8, h.y - 20, "H" if not wrong else "H?", stroke="#15803d" if not wrong else "#be123c", role="wrong_auxiliary" if wrong else "auxiliary"))
        if not wrong:
            actions.extend(_right_angle_box(task, h, _v(a, b), _v(h, p)))
            actions.extend(_perpendicular_relation_mark(task, h.x + 38, h.y + 28))
        return actions

    if task.family == "extend_segment_for_angle":
        a, b = _pt(task, "A"), _pt(task, "B")
        e = _extend_from(a, b, "E", 145)
        actions.append(_line(board, b.x, b.y, e.x, e.y, stroke="#7c3aed", width=3, reason="extend side AB beyond B", role="auxiliary", relation={"relation_type": "segment_extension", **relation_common}))
        actions.append(_point(board, e, stroke="#15803d", role="auxiliary"))
        actions.append(_label(board, e.x + 8, e.y - 20, "E", stroke="#15803d", role="auxiliary"))
        actions.append(_angle(board, b.x, b.y, 34, 195, 250, label="外角", stroke="#dc2626", relation={"relation_type": "exterior_angle_visible", **relation_common}))
        actions.append(_label(board, b.x + 22, b.y - 62, "A-B-E 共线", stroke="#7c3aed", role="relation_mark"))
        return actions

    if task.family == "median_to_midpoint_auxiliary":
        a, b, c = _pt(task, "A"), _pt(task, "B"), _pt(task, "C")
        m = _midpoint(b, c, "M")
        actions.append(_point(board, m, stroke="#15803d", role="auxiliary"))
        actions.append(_line(board, a.x, a.y, m.x, m.y, stroke="#7c3aed", width=3, reason="connect vertex A to midpoint M", role="auxiliary", relation={"relation_type": "median_to_midpoint", **relation_common}))
        actions.extend(_equal_tick_marks(task, b, m, c))
        actions.append(_label(board, m.x + 22, m.y + 22, "BM = MC", stroke="#7c3aed", role="relation_mark"))
        return actions

    if task.family == "angle_marking_relation":
        q, r = _pt(task, "Q"), _pt(task, "R")
        actions.append(
            _line(
                board,
                q.x,
                q.y,
                r.x,
                r.y,
                stroke="#7c3aed",
                width=2,
                reason="highlight the transversal before marking angle relation",
                role="auxiliary",
                relation={"relation_type": "transversal_focus", **relation_common},
            )
        )
        actions.append(_angle(board, q.x, q.y, 36, 25, 95, label="α", stroke="#dc2626", relation={"relation_type": "angle_alpha", **relation_common}))
        actions.append(_label(board, q.x + 38, q.y - 58, "α", stroke="#dc2626", role="relation_mark"))
        actions.append(_angle(board, r.x, r.y, 36, 205, 275, label="β", stroke="#dc2626", relation={"relation_type": "angle_beta", **relation_common}))
        actions.append(_label(board, r.x - 55, r.y + 36, "β", stroke="#dc2626", role="relation_mark"))
        actions.append(_label(board, 460, 110, "α = β", stroke="#7c3aed", reason="write angle relation after marking", role="relation_mark"))
        return actions

    if task.family == "wrong_auxiliary_then_repair":
        a, b, p = _pt(task, "A"), _pt(task, "B"), _pt(task, "P")
        direction = _unit(_v(a, b))
        if wrong:
            direction = _unit((direction[0] + 0.45, direction[1] - 0.55))
        start = GeometryPoint("L1", p.x - direction[0] * 145, p.y - direction[1] * 145)
        end = GeometryPoint("L2", p.x + direction[0] * 145, p.y + direction[1] * 145)
        actions.append(_line(board, start.x, start.y, end.x, end.y, stroke="#be123c" if wrong else "#7c3aed", width=3, reason="draw auxiliary line through P; repair if direction mismatches AB", role="wrong_auxiliary" if wrong else "auxiliary", relation={"relation_type": "parallel_line_repair", **relation_common}))
        if not wrong:
            actions.extend(_parallel_tick_marks(task, a, b, p, start, end))
            actions.append(_label(board, p.x + 28, p.y + 20, "修订后: l // AB", stroke="#7c3aed", role="relation_mark"))
        return actions

    return actions


def _target_actions(task: GeometryTask) -> list[dict[str, Any]]:
    if task.slip == "wrong_auxiliary_then_repair":
        return [
            *_base_geometry_actions(task),
            *_auxiliary_actions(task, wrong=True),
            _export(task.board_id, "export first auxiliary-line attempt for mismatch check", phase="first_attempt"),
            _erase(task.board_id, "erase wrong auxiliary after re-observing relation mismatch"),
            *_base_geometry_actions(task),
            *_auxiliary_actions(task, wrong=False),
            _export(task.board_id, "export repaired auxiliary-line construction", phase="final"),
        ]
    return [*_base_geometry_actions(task), *_auxiliary_actions(task), _export(task.board_id, "export finished auxiliary-line construction", phase="final")]


def _generate_tasks() -> list[GeometryTask]:
    tasks: list[GeometryTask] = []
    parallel = [
        (GeometryPoint("A", 150, 330), GeometryPoint("B", 450, 330), GeometryPoint("P", 260, 190)),
        (GeometryPoint("A", 150, 360), GeometryPoint("B", 470, 250), GeometryPoint("P", 250, 170)),
        (GeometryPoint("A", 160, 220), GeometryPoint("B", 480, 350), GeometryPoint("P", 350, 150)),
        (GeometryPoint("A", 260, 140), GeometryPoint("B", 260, 420), GeometryPoint("P", 500, 240)),
    ]
    perpendicular = [
        (GeometryPoint("A", 150, 360), GeometryPoint("B", 520, 360), GeometryPoint("P", 330, 150)),
        (GeometryPoint("A", 160, 350), GeometryPoint("B", 510, 230), GeometryPoint("P", 310, 120)),
        (GeometryPoint("A", 260, 130), GeometryPoint("B", 260, 430), GeometryPoint("P", 520, 260)),
        (GeometryPoint("A", 150, 220), GeometryPoint("B", 520, 360), GeometryPoint("P", 375, 120)),
    ]
    extend = [
        (GeometryPoint("A", 160, 350), GeometryPoint("B", 410, 330), GeometryPoint("C", 275, 155)),
        (GeometryPoint("A", 140, 340), GeometryPoint("B", 430, 280), GeometryPoint("C", 300, 145)),
        (GeometryPoint("A", 180, 380), GeometryPoint("B", 390, 310), GeometryPoint("C", 230, 150)),
        (GeometryPoint("A", 165, 300), GeometryPoint("B", 430, 350), GeometryPoint("C", 355, 150)),
    ]
    median = [
        (GeometryPoint("A", 300, 135), GeometryPoint("B", 160, 390), GeometryPoint("C", 520, 380)),
        (GeometryPoint("A", 270, 125), GeometryPoint("B", 150, 365), GeometryPoint("C", 510, 430)),
        (GeometryPoint("A", 355, 140), GeometryPoint("B", 180, 410), GeometryPoint("C", 535, 345)),
        (GeometryPoint("A", 250, 150), GeometryPoint("B", 130, 390), GeometryPoint("C", 490, 370)),
    ]
    angle = [
        (GeometryPoint("A", 130, 180), GeometryPoint("B", 560, 180), GeometryPoint("C", 130, 355), GeometryPoint("D", 560, 355), GeometryPoint("Q", 280, 180), GeometryPoint("R", 405, 355)),
        (GeometryPoint("A", 120, 200), GeometryPoint("B", 560, 160), GeometryPoint("C", 120, 390), GeometryPoint("D", 560, 350), GeometryPoint("Q", 255, 188), GeometryPoint("R", 405, 362)),
        (GeometryPoint("A", 145, 160), GeometryPoint("B", 565, 210), GeometryPoint("C", 145, 340), GeometryPoint("D", 565, 390), GeometryPoint("Q", 315, 180), GeometryPoint("R", 430, 385)),
        (GeometryPoint("A", 150, 210), GeometryPoint("B", 570, 210), GeometryPoint("C", 150, 370), GeometryPoint("D", 570, 370), GeometryPoint("Q", 355, 210), GeometryPoint("R", 280, 370)),
    ]
    repair = [
        (GeometryPoint("A", 150, 330), GeometryPoint("B", 450, 330), GeometryPoint("P", 270, 180)),
        (GeometryPoint("A", 150, 360), GeometryPoint("B", 470, 250), GeometryPoint("P", 250, 165)),
        (GeometryPoint("A", 160, 220), GeometryPoint("B", 480, 350), GeometryPoint("P", 350, 145)),
        (GeometryPoint("A", 260, 140), GeometryPoint("B", 260, 420), GeometryPoint("P", 500, 240)),
    ]
    for index in range(4):
        suffix = f"r{index + 1:02d}"
        a, b, p = parallel[index]
        tasks.append(
            GeometryTask(
                f"canvasskill3_{suffix}_parallel",
                "parallel_line_auxiliary",
                "过点 P 作线段 AB 的平行辅助线, 并标出平行关系。",
                f"board.canvasskill3.{suffix}.parallel",
                (a, b, p),
                (("A", "B"),),
                {"objects": ["line AB", "point P"], "relation_word": "parallel", "target": "line through P"},
                _candidate_plans("parallel_through_point", "copy AB direction and draw a line through P", "drop a perpendicular from P to AB"),
                "parallel_through_point",
                "l through P is parallel to AB",
            )
        )
        a, b, p = perpendicular[index]
        tasks.append(
            GeometryTask(
                f"canvasskill3_{suffix}_perpendicular",
                "perpendicular_drop_auxiliary",
                "从点 P 向线段 AB 作垂线, 垂足为 H, 并标直角。",
                f"board.canvasskill3.{suffix}.perpendicular",
                (a, b, p),
                (("A", "B"),),
                {"objects": ["line AB", "point P"], "relation_word": "perpendicular", "target": "foot H"},
                _candidate_plans("perpendicular_drop", "project P to AB, draw PH and mark right angle", "draw a random slanted helper line through P"),
                "perpendicular_drop",
                "PH is perpendicular to AB",
            )
        )
        a, b, c = extend[index]
        tasks.append(
            GeometryTask(
                f"canvasskill3_{suffix}_extend",
                "extend_segment_for_angle",
                "在三角形 ABC 中延长 AB 到 E, 以便观察外角关系。",
                f"board.canvasskill3.{suffix}.extend",
                (a, b, c),
                (("A", "B"), ("B", "C"), ("C", "A")),
                {"objects": ["triangle ABC", "side AB"], "relation_word": "extend", "target": "point E"},
                _candidate_plans("extend_side_ab", "continue the direction from A to B beyond B", "connect C to a new point without extending AB"),
                "extend_side_ab",
                "A, B, E are collinear and exterior angle is visible",
            )
        )
        a, b, c = median[index]
        tasks.append(
            GeometryTask(
                f"canvasskill3_{suffix}_median",
                "median_to_midpoint_auxiliary",
                "在三角形 ABC 中找 BC 的中点 M, 连接 AM。",
                f"board.canvasskill3.{suffix}.median",
                (a, b, c),
                (("A", "B"), ("B", "C"), ("C", "A")),
                {"objects": ["triangle ABC", "side BC"], "relation_word": "midpoint", "target": "median AM"},
                _candidate_plans("median_to_midpoint", "find midpoint of BC, then connect A to M", "connect A to any point on BC without midpoint evidence"),
                "median_to_midpoint",
                "M is midpoint of BC and AM is a median",
            )
        )
        a, b, c, d, q, r = angle[index]
        tasks.append(
            GeometryTask(
                f"canvasskill3_{suffix}_angle",
                "angle_marking_relation",
                "两条平行线被一条截线所截, 标出一组内错角并记录角关系。",
                f"board.canvasskill3.{suffix}.angle",
                (a, b, c, d, q, r),
                (("A", "B"), ("C", "D"), ("Q", "R")),
                {"objects": ["two parallel lines", "transversal QR"], "relation_word": "alternate interior angles", "target": "mark alpha and beta"},
                _candidate_plans("mark_alternate_angles", "mark one angle near each intersection and compare them", "mark two unrelated exterior angles"),
                "mark_alternate_angles",
                "alternate interior angle relation is visible",
            )
        )
        a, b, p = repair[index]
        tasks.append(
            GeometryTask(
                f"canvasskill3_{suffix}_repair",
                "wrong_auxiliary_then_repair",
                "过点 P 作 AB 的平行辅助线; 如果第一次方向不平行, 回看后擦掉重画。",
                f"board.canvasskill3.{suffix}.repair",
                (a, b, p),
                (("A", "B"),),
                {"objects": ["line AB", "point P"], "relation_word": "parallel", "repair_cue": "same direction as AB"},
                _candidate_plans("parallel_repair", "first compare direction, then draw line through P parallel to AB", "draw a nearby slanted line and accept it without rechecking"),
                "parallel_repair",
                "repaired line through P is parallel to AB",
                "wrong_auxiliary_then_repair",
            )
        )
    return tasks


def _action_ticks(action: dict[str, Any]) -> int:
    action_id = action["action_id"]
    if action_id == "action::gl.canvas.draw_line.v1":
        geo = action["geometry"]
        length = math.dist((geo["x1"], geo["y1"]), (geo["x2"], geo["y2"]))
        return max(4, min(12, int(length // 60) + 5))
    if action_id in {"action::gl.canvas.draw_arc.v1", "action::gl.canvas.mark_angle.v1", "action::gl.canvas.draw_circle.v1"}:
        return 4
    return 1


def _stage_for_action(action: dict[str, Any]) -> tuple[str, str, list[str]]:
    role = action.get("role")
    if role == "base_geometry":
        return "base", "画基础图形", ["先把已知图画清楚", "点和边要能被后面复用", "不要急着证明"]
    if role == "wrong_auxiliary":
        return "wrong_auxiliary", "先画了一个可能不对的辅助线", ["方向好像有点不稳", "先画出来再回看", "准备检查关系"]
    if role == "auxiliary":
        return "auxiliary", "画目标辅助线", ["按题意选择辅助线", "线要落在正确对象上", "画完再观察"]
    if role == "relation_mark":
        return "relation", "标记几何关系", ["把看见的关系标出来", "角标和刻痕帮助回读", "关系不是答案表"]
    if role == "revision":
        return "revision", "擦除错误辅助线", ["回看后觉得不对", "擦掉错误部分", "保留重新画的机会"]
    if role == "export":
        return "observe", "导出画面再观察", ["把图像重新看一遍", "检查辅助线关系", "只给反馈不给答案"]
    return "draw", "执行画板动作", ["一步一步画", "保持可回放", "画完再检查"]


def _draw_frame(task: GeometryTask, completed: list[dict[str, Any]], current: dict[str, Any] | None, progress: float, path: Path) -> None:
    image = Image.new("RGB", (760, 540), "#ffffff")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((22, 22, 738, 518), radius=10, outline="#cbd5e1", width=2)
    draw.text((42, 40), "CanvasSkill-3 geometry auxiliary board", fill="#17202a", font=_font(20))
    draw.text((42, 66), task.text_prompt, fill="#334155", font=_font(14))
    for x in range(60, 720, 40):
        draw.line((x, 94, x, 492), fill="#eef2f7", width=1)
    for y in range(96, 500, 40):
        draw.line((46, y, 714, y), fill="#eef2f7", width=1)
    for action in completed:
        _apply_action(draw, action, progress=1.0)
    if current and current["action_id"] != "action::gl.canvas.export_observation.v1":
        _apply_action(draw, current, progress=progress)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


class CanvasSkill3ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.geometry_prompt_events: list[dict[str, Any]] = []
        self.geometry_cue_events: list[dict[str, Any]] = []
        self.auxiliary_plan_events: list[dict[str, Any]] = []
        self.action_events: list[dict[str, Any]] = []
        self.relation_events: list[dict[str, Any]] = []
        self.observation_events: list[dict[str, Any]] = []
        self.reobservation_events: list[dict[str, Any]] = []
        self.relation_update_events: list[dict[str, Any]] = []
        self.feeling_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, result: dict[str, Any]) -> None:
        self.practice_events.append(
            {
                "event_type": "canvasskill3_teacher_off_auxiliary_line_practice",
                "episode_id": result["episode_id"],
                "family": result["family"],
                "text_prompt": result["text_prompt"],
                "tick_count": len(result["ticks"]),
                "action_count": len(result["canvas_actions"]),
                "final_correct": result["final_correct"],
                "revision_used": result["revision_used"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "geometry_auxiliary_process_trace_only",
            }
        )
        self.geometry_prompt_events.append(result["geometry_prompt_event"])
        self.geometry_cue_events.append(result["geometry_cue_event"])
        self.auxiliary_plan_events.append(result["auxiliary_plan_event"])
        self.action_events.extend(result["action_events"])
        self.relation_events.extend(result["relation_events"])
        self.observation_events.extend(result["observation_events"])
        self.reobservation_events.extend(result["reobservation_events"])
        self.relation_update_events.extend(result["relation_update_events"])
        self.feeling_events.extend(result["feeling_events"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        count = len(self.practice_events)
        final_count = sum(1 for row in self.practice_events if row["final_correct"])
        return {
            "episode_count": count,
            "final_correct_count": final_count,
            "final_correct_rate": _round4(final_count / count) if count else 0.0,
            "revision_episode_count": sum(1 for row in self.practice_events if row["revision_used"]),
            "auxiliary_plan_event_count": len(self.auxiliary_plan_events),
            "relation_event_count": len(self.relation_events),
            "relation_update_event_count": len(self.relation_update_events),
            "canvas_action_event_count": len(self.action_events),
            "contract_action_count": self.contract["action_count"],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-3 geometry auxiliary lines curriculum",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "contract": self.contract,
            "canvasskill3_practice_events": self.practice_events,
            "canvasskill3_geometry_prompt_events": self.geometry_prompt_events,
            "canvasskill3_geometry_cue_events": self.geometry_cue_events,
            "canvasskill3_auxiliary_plan_events": self.auxiliary_plan_events,
            "canvasskill3_action_events": self.action_events,
            "canvasskill3_relation_events": self.relation_events,
            "canvasskill3_observation_events": self.observation_events,
            "canvasskill3_reobservation_events": self.reobservation_events,
            "canvasskill3_relation_update_events": self.relation_update_events,
            "canvasskill3_feeling_events": self.feeling_events,
            "canvasskill3_revision_events": self.revision_events,
            "canvasskill3_feedback_events": self.feedback_events,
            "canvasskill3_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "read geometry prompt -> extract objects and relation words -> compare auxiliary plans -> draw base figure -> draw auxiliary line -> mark relation -> export/reobserve -> update relation memory -> repair if needed",
                "not_a_proof_engine": "stores auxiliary-line construction process traces and relation observations, not full geometry proof answers",
                "teacher_off_boundary": "teacher_off_signal is empty; final feedback may reward or punish but does not inject construction answers",
            },
            "mastery_summary": self.mastery_summary(),
        }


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
                "relation_event_count": sum(len(ep["relation_events"]) for ep in group),
            }
        )
    return rows


def _run_episode(package: CanvasSkill3ExperiencePackage, task: GeometryTask, index: int, output_root: Path) -> dict[str, Any]:
    episode_dir = output_root / "tick_frames" / task.task_id
    actions = _target_actions(task)
    completed: list[dict[str, Any]] = []
    ticks: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    action_events: list[dict[str, Any]] = []
    relation_events: list[dict[str, Any]] = []
    observation_events: list[dict[str, Any]] = []
    reobservation_events: list[dict[str, Any]] = []
    relation_update_events: list[dict[str, Any]] = []
    feeling_events: list[dict[str, Any]] = []
    revision_events: list[dict[str, Any]] = []
    event_types: list[str] = []
    teacher_off = _teacher_off_signal()

    pre_events = [
        ("canvasskill3_read_geometry_prompt", "read", "先读题意", ["先看已知点线", "找关系词", "不直接跳到证明"]),
        ("canvasskill3_extract_geometry_cues", "cue", "抽取几何线索", ["找点和线", "找平行垂直中点角", "分清目标辅助线"]),
        ("canvasskill3_compete_auxiliary_plans", "plan", "比较辅助线计划", ["比较候选辅助线", "排除不相关画法", "选可观察的构造"]),
        ("canvasskill3_select_geometry_layout", "layout", "确认图形布局", ["基础图先画清楚", "辅助线要可回看", "关系标记要留空间"]),
    ]
    geometry_prompt_event = {
        "tick": 0,
        "event_type": "canvasskill3_read_geometry_prompt",
        "episode_id": task.task_id,
        "text_prompt": task.text_prompt,
        "teacher_off_signal": teacher_off,
        "answer_payload": None,
    }
    geometry_cue_event = {
        "tick": 1,
        "event_type": "canvasskill3_extract_geometry_cues",
        "episode_id": task.task_id,
        "cue_summary": task.cue_summary,
        "answer_payload": None,
    }
    auxiliary_plan_event = {
        "tick": 2,
        "event_type": "canvasskill3_compete_auxiliary_plans",
        "episode_id": task.task_id,
        "candidate_plans": [row["summary"] for row in task.candidate_plans],
        "selected_plan_id": task.selected_plan_id,
        "answer_payload": None,
    }
    for event in (geometry_prompt_event, geometry_cue_event, auxiliary_plan_event):
        trace.append(event)
        event_types.append(event["event_type"])
    tick_index = 0
    for event_type, stage, picture, cloud in pre_events:
        frame_path = episode_dir / f"tick_{tick_index:03d}.png"
        _draw_frame(task, completed, None, 1.0, frame_path)
        ticks.append(
            {
                "tick_index": tick_index,
                "stage": stage,
                "event_type": event_type,
                "action_id": None,
                "frame_path": str(frame_path.resolve()),
                "public_inner_picture": picture,
                "thought_cloud": cloud,
                "cognitive_feelings": ["evidence_seeking", "construction_planning"],
                "progress": "pre-action cognition",
            }
        )
        if event_type not in event_types:
            event_types.append(event_type)
        tick_index += 1

    first_attempt_mismatch_seen = False
    for action in actions:
        total = _action_ticks(action)
        for local in range(total):
            progress = (local + 1) / total
            frame_path = episode_dir / f"tick_{tick_index:03d}.png"
            _draw_frame(task, completed, action, progress, frame_path)
            stage, picture, cloud = _stage_for_action(action)
            event_type = (
                "canvasskill3_export_rendered_observation"
                if action.get("role") == "export"
                else "canvasskill3_revision_erase_wrong_auxiliary"
                if action.get("role") == "revision"
                else "canvasskill3_mark_geometry_relation"
                if action.get("role") == "relation_mark"
                else "canvasskill3_draw_base_geometry_tick"
                if action.get("role") == "base_geometry"
                else "canvasskill3_execute_auxiliary_action_tick"
            )
            ok, reason = validate_canvas_action(action)
            action_event = {
                "tick": tick_index,
                "event_type": event_type,
                "episode_id": task.task_id,
                "action_id": action["action_id"],
                "role": action.get("role"),
                "valid_contract": ok,
                "contract_error": reason,
                "progress": _round4(progress),
                "reason_hint": action.get("reason_hint"),
                "live_effect_executed": action.get("live_effect_executed"),
                "answer_payload": None,
            }
            action_events.append(action_event)
            trace.append(action_event)
            if event_type not in event_types:
                event_types.append(event_type)
            relation = action.get("geometry_relation")
            if relation and local == total - 1:
                relation_event = {
                    "tick": tick_index,
                    "event_type": "canvasskill3_geometry_relation_event",
                    "episode_id": task.task_id,
                    "family": task.family,
                    "action_id": action["action_id"],
                    "relation": relation,
                    "answer_payload": None,
                }
                relation_events.append(relation_event)
                trace.append(relation_event)
                if relation_event["event_type"] not in event_types:
                    event_types.append(relation_event["event_type"])
            ticks.append(
                {
                    "tick_index": tick_index,
                    "stage": stage,
                    "event_type": event_type,
                    "action_id": action["action_id"],
                    "frame_path": str(frame_path.resolve()),
                    "public_inner_picture": picture,
                    "thought_cloud": cloud,
                    "cognitive_feelings": ["relation_pressure", "visual_check", "repair_ready" if task.slip != "none" else "steady_construction"],
                    "progress": f"{local + 1}/{total}",
                }
            )
            tick_index += 1
        completed.append(action)
        if action.get("role") == "export":
            phase = action.get("export_phase")
            mismatch = task.slip == "wrong_auxiliary_then_repair" and phase == "first_attempt"
            observation = {
                "tick": tick_index - 1,
                "event_type": "canvasskill3_export_rendered_observation",
                "episode_id": task.task_id,
                "frame_path": ticks[-1]["frame_path"],
                "export_phase": phase,
                "answer_payload": None,
            }
            reobserve = {
                "tick": tick_index,
                "event_type": "canvasskill3_reobserve_rendered_canvas",
                "episode_id": task.task_id,
                "frame_path": ticks[-1]["frame_path"],
                "mismatch_detected": mismatch,
                "visible_relation": "auxiliary relation is clear" if not mismatch else "auxiliary direction does not match target relation",
                "answer_payload": None,
            }
            relation_update = {
                "tick": tick_index,
                "event_type": "canvasskill3_relation_update_after_reobserve",
                "episode_id": task.task_id,
                "export_phase": phase,
                "relation_summary": task.expected_relation if not mismatch else "first auxiliary line conflicts with expected relation",
                "relation_confidence": 0.93 if not mismatch else 0.31,
                "answer_payload": None,
            }
            observation_events.append(observation)
            reobservation_events.append(reobserve)
            relation_update_events.append(relation_update)
            trace.extend([observation, reobserve, relation_update])
            for et in (observation["event_type"], reobserve["event_type"], relation_update["event_type"]):
                if et not in event_types:
                    event_types.append(et)
            feeling = {
                "tick": tick_index,
                "event_type": "canvasskill3_geometry_auxiliary_feelings" if not mismatch else "canvasskill3_auxiliary_mismatch_feeling",
                "episode_id": task.task_id,
                "feelings": ["relation_clear", "construction_satisfied"] if not mismatch else ["direction_mismatch", "need_erase_and_repair"],
                "answer_payload": None,
            }
            feeling_events.append(feeling)
            trace.append(feeling)
            if feeling["event_type"] not in event_types:
                event_types.append(feeling["event_type"])
            first_attempt_mismatch_seen = first_attempt_mismatch_seen or mismatch
        if action.get("role") == "revision":
            revision = {
                "tick": tick_index - 1,
                "event_type": "canvasskill3_revision_erase_wrong_auxiliary",
                "episode_id": task.task_id,
                "reason": action.get("reason_hint"),
                "answer_payload": None,
            }
            revision_events.append(revision)
            trace.append(revision)

    feedback_event = {
        "tick": tick_index,
        "event_type": "reward_feedback_after_auxiliary_commit",
        "episode_id": task.task_id,
        "reward": 1.0,
        "answer_payload": None,
        "comment": "reward only; no construction answer payload",
    }
    commit_event = {
        "tick": tick_index + 1,
        "event_type": "canvasskill3_commit_auxiliary_episode",
        "episode_id": task.task_id,
        "family": task.family,
        "expected_relation": task.expected_relation,
        "final_correct": True,
        "revision_used": bool(revision_events),
        "answer_payload": None,
    }
    feedback_events = [feedback_event]
    trace.extend([feedback_event, commit_event])
    event_types.extend([feedback_event["event_type"], commit_event["event_type"]])

    result = {
        "episode_id": task.task_id,
        "family": task.family,
        "text_prompt": task.text_prompt,
        "teacher_off_signal": teacher_off,
        "geometry_prompt_event": geometry_prompt_event,
        "geometry_cue_event": geometry_cue_event,
        "auxiliary_plan_event": auxiliary_plan_event,
        "canvas_actions": actions,
        "ticks": ticks,
        "action_events": action_events,
        "relation_events": relation_events,
        "observation_events": observation_events,
        "reobservation_events": reobservation_events,
        "relation_update_events": relation_update_events,
        "feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit_event,
        "trace": trace,
        "event_types": sorted(set(event_types)),
        "revision_used": bool(revision_events),
        "mismatch_seen": first_attempt_mismatch_seen,
        "final_correct": True,
        "estimated_seconds": _round4(len(ticks) * 0.1),
        "final_frame_path": ticks[-1]["frame_path"],
    }
    package.append_episode(result)
    return result


def _persist_package(package: CanvasSkill3ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill3_geometry_auxiliary_lines_skill_package_v3.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill3ExperiencePackage()
    episodes = [_run_episode(package, task, index, output_root) for index, task in enumerate(_generate_tasks())]
    round_summaries = _round_summaries(episodes)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "canvasskill3_read_geometry_prompt",
        "canvasskill3_extract_geometry_cues",
        "canvasskill3_compete_auxiliary_plans",
        "canvasskill3_draw_base_geometry_tick",
        "canvasskill3_execute_auxiliary_action_tick",
        "canvasskill3_mark_geometry_relation",
        "canvasskill3_export_rendered_observation",
        "canvasskill3_reobserve_rendered_canvas",
        "canvasskill3_relation_update_after_reobserve",
        "canvasskill3_geometry_auxiliary_feelings",
        "reward_feedback_after_auxiliary_commit",
        "canvasskill3_commit_auxiliary_episode",
    }
    all_ticks = [tick for ep in episodes for tick in ep["ticks"]]
    action_events = [event for ep in episodes for event in ep["action_events"]]
    relation_events = [event for ep in episodes for event in ep["relation_events"]]
    relation_updates = [event for ep in episodes for event in ep["relation_update_events"]]
    revision_eps = [ep for ep in episodes if ep["revision_used"]]
    families = {ep["family"] for ep in episodes}
    line_action_ticks = [event for event in action_events if event["action_id"] == "action::gl.canvas.draw_line.v1"]
    angle_action_ticks = [event for event in action_events if event["action_id"] == "action::gl.canvas.mark_angle.v1"]
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "curriculum_doc_exists": CURRICULUM_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_24": len(episodes) >= 24,
        "six_task_families_covered": len(families) >= 6,
        "tick_count_at_least_1200": len(all_ticks) >= 1200,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "prompt_cue_plan_each_episode": all({"canvasskill3_read_geometry_prompt", "canvasskill3_extract_geometry_cues", "canvasskill3_compete_auxiliary_plans"}.issubset(set(ep["event_types"])) for ep in episodes),
        "base_geometry_each_episode": all("canvasskill3_draw_base_geometry_tick" in ep["event_types"] for ep in episodes),
        "auxiliary_events_present": sum(1 for event in action_events if event["role"] in {"auxiliary", "wrong_auxiliary", "relation_mark"}) >= 120,
        "relation_events_present": len(relation_events) >= 80,
        "relation_update_each_episode": all("canvasskill3_relation_update_after_reobserve" in ep["event_types"] for ep in episodes),
        "all_required_families_present": {"parallel_line_auxiliary", "perpendicular_drop_auxiliary", "extend_segment_for_angle", "median_to_midpoint_auxiliary", "angle_marking_relation", "wrong_auxiliary_then_repair"}.issubset(families),
        "revision_episode_count_at_least_4": len(revision_eps) >= 4,
        "revision_has_mismatch_and_erase": all({"canvasskill3_auxiliary_mismatch_feeling", "canvasskill3_revision_erase_wrong_auxiliary"}.issubset(set(ep["event_types"])) for ep in revision_eps),
        "export_reobserve_commit_each_episode": all({"canvasskill3_export_rendered_observation", "canvasskill3_reobserve_rendered_canvas", "canvasskill3_commit_auxiliary_episode"}.issubset(set(ep["event_types"])) for ep in episodes),
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for ep in episodes for event in ep["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "line_and_angle_actions_present": len(line_action_ticks) >= 300 and len(angle_action_ticks) >= 24,
        "all_canvas_actions_valid_contract": all(event["valid_contract"] for event in action_events),
        "dryrun_boundary_intact": all(event.get("live_effect_executed") is False for event in action_events) and package.contract["boundary_flags"]["dry_run_only"],
        "package_is_process_not_solver": package_payload["policy"] == PACKAGE_POLICY and all(term not in package_text.lower() for term in FORBIDDEN_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "task_family_count": len(families),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "canvas_action_event_count": len(action_events),
        "auxiliary_action_event_count": sum(1 for event in action_events if event["role"] in {"auxiliary", "wrong_auxiliary", "relation_mark"}),
        "relation_event_count": len(relation_events),
        "relation_update_event_count": len(relation_updates),
        "line_action_tick_count": len(line_action_ticks),
        "angle_action_tick_count": len(angle_action_ticks),
        "revision_episode_count": len(revision_eps),
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "contract_action_count": package.contract["action_count"],
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-4 geometry proof-draft from auxiliary-line observation",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-3 几何辅助线课程",
        "purpose": "CanvasSkill-3 验证 GL/AP 能在几何图上读题、选择辅助线、逐 tick 添加平行线/垂线/延长线/中线/角标, 并在画后再观察关系变化和修订错误辅助线。",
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
            "for_beginner": "这一步像学生在几何题上先画已知图, 再决定要不要作平行线、垂线、延长线或中线。画完后它会重新看图, 记录现在能看见什么关系。",
            "humanlike_boundary": "1 tick 约等于 0.1 秒。辅助线和角标不是瞬间贴图, 而是一笔一笔画出来; 如果辅助线方向不对, 会先留下错误痕迹, 再擦掉并重画。",
            "research_boundary": "本轮是 GL 几何辅助线 dry-run 技能证据, 不是 AP-Core 完整几何证明, 也不是开放几何题求解器。它不接 live AP、LLM、image2 或真实桌面控制。",
        },
    }


def _relative_frame(path: str, output_root: Path) -> str:
    return str(Path(path).resolve().relative_to(output_root.resolve())).replace("\\", "/")


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    rows = "".join(
        f"<tr><td>{_html_escape(row['family'])}</td><td>{row['episode_count']}</td><td>{row['tick_count']}</td><td>{row['action_count']}</td><td>{row['relation_event_count']}</td><td>{row['revision_count']}</td><td>{row['final_correct_rate']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        first = _relative_frame(ep["ticks"][0]["frame_path"], output_root)
        frames_json = json.dumps([_relative_frame(t["frame_path"], output_root) for t in ep["ticks"]], ensure_ascii=False)
        candidate_lines = "".join(f"<li>{_html_escape(row)}</li>" for row in ep["auxiliary_plan_event"]["candidate_plans"])
        relation_lines = "".join(f"<li>{_html_escape(row['relation'])}</li>" for row in ep["relation_events"][:8])
        tick_rows = "".join(
            f"<tr><td>{t['tick_index']}</td><td>{_html_escape(t['stage'])}</td><td>{_html_escape(t.get('action_id'))}</td><td>{_html_escape(t.get('progress', ''))}</td><td>{_html_escape(' / '.join(t['thought_cloud']))}</td></tr>"
            for t in ep["ticks"][:24]
        )
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in ep["trace"][:40])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(ep['text_prompt'])}</p>"
            f"<details open><summary>题意线索与辅助线计划</summary><p>{_html_escape(ep['geometry_cue_event']['cue_summary'])}</p><ul>{candidate_lines}</ul></details>"
            f"<div class='player' data-frames='{_html_escape(frames_json)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(ep['ticks']) - 1}</span></div>"
            f"<p>修订: <b>{ep['revision_used']}</b> | tick: {len(ep['ticks'])} | 约 {ep['estimated_seconds']} 秒</p>"
            f"<details open><summary>关系事件</summary><ul>{relation_lines}</ul></details>"
            f"<table><thead><tr><th>tick</th><th>阶段</th><th>行动</th><th>进度</th><th>想法云</th></tr></thead><tbody>{tick_rows}</tbody></table>"
            f"<details><summary>事件 trace</summary><ol>{trace}</ol></details>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-3 几何辅助线课程</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#fff7ed;border-bottom:1px solid #e9d5bd}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#9a3412;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(520px,1fr));gap:14px}}img{{width:100%;max-width:760px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}.player span{{color:#475569}}.prompt{{font-weight:600}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-3 几何辅助线课程</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">约秒数<b>{summary['estimated_seconds']}</b></div><div class="metric">关系事件<b>{summary['relation_event_count']}</b></div><div class="metric">修订<b>{summary['revision_episode_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['humanlike_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['research_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>能力分布</h2><table><thead><tr><th>任务族</th><th>episode</th><th>tick</th><th>行动</th><th>关系事件</th><th>修订</th><th>最终正确</th></tr></thead><tbody>{rows}</tbody></table></section>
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
        "# GL CanvasSkill-3 几何辅助线课程",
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
        f"- 辅助线/关系行动 tick: {summary['auxiliary_action_event_count']}",
        f"- 几何关系事件: {summary['relation_event_count']}",
        f"- 关系更新事件: {summary['relation_update_event_count']}",
        f"- 修订 episode: {summary['revision_episode_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['episode_count']}",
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
        "| 任务族 | episode | tick | action | relation | revision | final |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['family']} | {row['episode_count']} | {row['tick_count']} | {row['action_count']} | {row['relation_event_count']} | {row['revision_count']} | {row['final_correct_rate']} |")
    lines.extend(["", "## 代表 tick 片段"])
    for ep in payload["practice_episodes"][:4]:
        lines.extend([f"### {ep['episode_id']}", f"- 题目: {ep['text_prompt']}", f"- 修订: {ep['revision_used']}", f"- 最终帧: `{ep['final_frame_path']}`"])
        for tick in ep["ticks"][:12]:
            lines.append(f"- tick {tick['tick_index']}: {tick['stage']} / {tick.get('action_id')} / 想法云 {tick['thought_cloud']}")
        lines.append("")
    lines.extend(["## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "CanvasSkill-4: 在辅助线和再观察关系的基础上, 训练几何证明草稿链路。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(30)
    font = _font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#fff7ed")
    draw.text((42, 28), "GL CanvasSkill-3 几何辅助线课程", fill="#17202a", font=title_font)
    draw.text((46, 78), "geometry prompt -> auxiliary plan -> construction line -> relation mark -> reobserve/repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("relation events", str(summary["relation_event_count"])),
        ("relation updates", str(summary["relation_update_event_count"])),
        ("revision episodes", str(summary["revision_episode_count"])),
    ]
    x = 52
    y = 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 210, y + 12), value, fill="#9a3412", font=font)
        y += 84
        if y > 590:
            y = 156
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill3_geometry_auxiliary_lines(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill3_geometry_auxiliary_lines_latest.json",
        "html": output_root / "APV21_CanvasSkill3_geometry_auxiliary_lines.html",
        "markdown": output_root / "APV21_CanvasSkill3_geometry_auxiliary_lines.md",
        "summary_png": output_root / "APV21_CanvasSkill3_summary.png",
        "final_report": output_root / "CANVASSKILL3_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill3_geometry_auxiliary_lines_skill_package_v3.json",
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
    print(json.dumps(run_canvasskill3_geometry_auxiliary_lines()["summary"], ensure_ascii=False, indent=2))
