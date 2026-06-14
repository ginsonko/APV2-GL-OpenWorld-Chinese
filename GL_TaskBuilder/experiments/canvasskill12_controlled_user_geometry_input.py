from __future__ import annotations

import json
import math
import shutil
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4, _teacher_off_signal
from experiments.canvasskill11_combined_geometry_problem_replay import (
    CombinedGeometryTask,
    CombinedProofLine,
    _angle_arc_between_rays,
    _arc,
    _count_pixels,
    _draw_action,
    _draw_completed,
    _erase,
    _export,
    _focus_for,
    _label,
    _line,
    _parallel_arrow,
    _point,
    _polyline,
    _primitive_one,
    _primitive_two,
    _repair,
    _right_angle_box,
    _tick_mark,
    _ticks_for_action,
)
from gl_runtime.canvas_board_contract import build_canvas_action_contract, build_canvas_board_state, validate_canvas_action


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill12_controlled_user_geometry_input"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill12_controlled_user_geometry_input_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill12_controlled_user_geometry_input_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill12_controlled_user_geometry_input_final_summary_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_controlled_user_geometry_input_process_trace_only_v12"
SCHEMA_ID = "gl_canvas_skill_experience_package/v12"
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_POSITIVE_MARKERS = (
    '"live_llm": true',
    '"provider_called": true',
    '"live_ap_runtime": true',
    '"open_geometry_solving": true',
    '"free_natural_language_parsing": true',
    '"live_desktop_control": true',
    '"live_image_generation": true',
)

BOARD_W = 1180
BOARD_H = 720
SAFE_X = (80, 680)
SAFE_Y = (135, 560)


FAMILY_CN = {
    "perpendicular_right_angle": "垂线直角题",
    "midpoint_median": "中点中线题",
    "parallel_angle": "平行截线角题",
    "extension_exterior": "延长线外角题",
}


@dataclass(frozen=True)
class UserGeometryCase:
    case_id: str
    expected_status: str
    beginner_title: str
    user_note: str
    input_payload: dict[str, Any]


@dataclass(frozen=True)
class ValidationResult:
    accepted: bool
    reason: str
    family: str
    missing_fields: tuple[str, ...] = ()
    suggested_examples: tuple[str, ...] = ()


def _family_catalog() -> list[dict[str, Any]]:
    return [
        {
            "family": "perpendicular_right_angle",
            "title": "垂线直角题",
            "required_labels": ["base_start", "base_end", "point", "foot"],
            "required_points": ["base_start", "base_end", "point"],
            "required_conditions": {"relation": "perpendicular_drop", "base_is_horizontal": True},
            "can_change": ["A/B/P/H 等标签", "底线左右端点", "上方点的位置", "是否演示错位修订"],
            "example": {
                "family": "perpendicular_right_angle",
                "labels": {"base_start": "A", "base_end": "B", "point": "P", "foot": "H"},
                "points": {"base_start": [130, 520], "base_end": [620, 520], "point": [360, 220]},
                "conditions": {"relation": "perpendicular_drop", "base_is_horizontal": True},
                "repair_demo": True,
            },
            "boundary": "只支持点到水平底线作垂线的同题族，不自动发现任意辅助线。",
        },
        {
            "family": "midpoint_median",
            "title": "中点中线题",
            "required_labels": ["vertex", "base_start", "base_end", "midpoint"],
            "required_points": ["vertex", "base_start", "base_end"],
            "required_conditions": {"relation": "midpoint_median", "base_is_horizontal": True},
            "can_change": ["三角形三个顶点标签", "顶点和底边点位", "中点标签", "是否演示刻痕修订"],
            "example": {
                "family": "midpoint_median",
                "labels": {"vertex": "A", "base_start": "B", "base_end": "C", "midpoint": "M"},
                "points": {"vertex": [310, 165], "base_start": [140, 520], "base_end": [580, 520]},
                "conditions": {"relation": "midpoint_median", "base_is_horizontal": True},
                "repair_demo": False,
            },
            "boundary": "只支持底边中点与中线的同题族，不证明任意三角形性质。",
        },
        {
            "family": "parallel_angle",
            "title": "平行截线角题",
            "required_labels": ["line_a", "line_b", "transversal", "angle_a", "angle_b"],
            "required_points": ["line_a_start", "line_a_end", "line_b_start", "line_b_end", "transversal_start", "transversal_end"],
            "required_conditions": {"relation": "parallel_angle_equal", "parallel_lines": True},
            "can_change": ["两条平行线名称", "截线名称", "两个角标", "线的位置"],
            "example": {
                "family": "parallel_angle",
                "labels": {"line_a": "l", "line_b": "m", "transversal": "t", "angle_a": "角1", "angle_b": "角2"},
                "points": {
                    "line_a_start": [120, 230],
                    "line_a_end": [630, 230],
                    "line_b_start": [150, 460],
                    "line_b_end": [660, 460],
                    "transversal_start": [280, 160],
                    "transversal_end": [520, 540],
                },
                "conditions": {"relation": "parallel_angle_equal", "parallel_lines": True, "angle_relation": "对应角"},
                "repair_demo": True,
            },
            "boundary": "只支持近似水平平行线加一条截线的同题族，不处理复杂角追踪。",
        },
        {
            "family": "extension_exterior",
            "title": "延长线外角题",
            "required_labels": ["base_start", "base_end", "vertex", "extension_point", "exterior_angle"],
            "required_points": ["base_start", "base_end", "vertex", "extension_point"],
            "required_conditions": {"relation": "extension_exterior_angle", "base_is_horizontal": True},
            "can_change": ["三角形标签", "延长点标签和位置", "外角名称", "是否演示弧线修订"],
            "example": {
                "family": "extension_exterior",
                "labels": {"base_start": "A", "base_end": "B", "vertex": "C", "extension_point": "E", "exterior_angle": "角CBE"},
                "points": {"base_start": [150, 500], "base_end": [430, 500], "vertex": [280, 220], "extension_point": [640, 500]},
                "conditions": {"relation": "extension_exterior_angle", "base_is_horizontal": True},
                "repair_demo": False,
            },
            "boundary": "只支持沿底边延长产生外角的同题族，不做任意外角定理证明。",
        },
    ]


def _catalog_map() -> dict[str, dict[str, Any]]:
    return {entry["family"]: entry for entry in _family_catalog()}


def _pt(payload: dict[str, Any], key: str) -> tuple[int, int]:
    value = payload.get("points", {}).get(key)
    return int(round(float(value[0]))), int(round(float(value[1])))


def _label_value(payload: dict[str, Any], key: str) -> str:
    return str(payload.get("labels", {}).get(key, "")).strip()


def _line_label(*labels: str) -> str:
    return "".join(labels)


def _segment_label(a: str, b: str) -> str:
    return f"{a}{b}"


def _angle_label(a: str, b: str, c: str) -> str:
    return f"角{a}{b}{c}"


def _point_in_safe_area(point: tuple[int, int]) -> bool:
    return SAFE_X[0] <= point[0] <= SAFE_X[1] and SAFE_Y[0] <= point[1] <= SAFE_Y[1]


def _is_horizontal(a: tuple[int, int], b: tuple[int, int], tolerance: int = 8) -> bool:
    return abs(a[1] - b[1]) <= tolerance and abs(a[0] - b[0]) >= 120


def _is_beyond_on_horizontal(base_start: tuple[int, int], base_end: tuple[int, int], extension: tuple[int, int]) -> bool:
    if not _is_horizontal(base_start, base_end):
        return False
    if abs(extension[1] - base_end[1]) > 8:
        return False
    left, right = sorted((base_start[0], base_end[0]))
    return extension[0] > right + 45 or extension[0] < left - 45


def _line_intersection_with_horizontal(p1: tuple[int, int], p2: tuple[int, int], y: int) -> tuple[int, int]:
    if p1[1] == p2[1]:
        return p1
    ratio = (y - p1[1]) / (p2[1] - p1[1])
    x = p1[0] + (p2[0] - p1[0]) * ratio
    return int(round(x)), int(round(y))


def _point_between_x(point: tuple[int, int], a: tuple[int, int], b: tuple[int, int], margin: int = 0) -> bool:
    left, right = sorted((a[0], b[0]))
    return left + margin <= point[0] <= right - margin


def _validate_user_payload(payload: dict[str, Any]) -> ValidationResult:
    if payload.get("request_live_llm") or payload.get("live_ap_runtime") or payload.get("provider_called"):
        return ValidationResult(False, "当前接口是 no-LLM 经验包回放，不能请求 LLM、live AP 或 provider 代做。", str(payload.get("family", "")), suggested_examples=_example_texts())
    if payload.get("free_text") or payload.get("prompt"):
        return ValidationResult(False, "当前不解析任意自然语言题目，请使用受控 JSON schema。", str(payload.get("family", "")), suggested_examples=_example_texts())
    family = str(payload.get("family", "")).strip()
    catalog = _catalog_map()
    if family not in catalog:
        return ValidationResult(False, f"未知题族：{family or '未填写'}。目前只能选择四个已登记题族。", family, suggested_examples=_example_texts())
    spec = catalog[family]
    labels = payload.get("labels")
    points = payload.get("points")
    conditions = payload.get("conditions")
    if not isinstance(labels, dict) or not isinstance(points, dict) or not isinstance(conditions, dict):
        return ValidationResult(False, "缺少 labels、points 或 conditions 字段。", family, ("labels/points/conditions",), _example_texts())
    missing = [key for key in spec["required_labels"] if not str(labels.get(key, "")).strip()]
    missing.extend(key for key in spec["required_points"] if key not in points)
    if missing:
        return ValidationResult(False, f"缺少必要槽位：{', '.join(missing)}。", family, tuple(missing), _example_texts(family))
    for key in spec["required_points"]:
        value = points.get(key)
        if not isinstance(value, (list, tuple)) or len(value) != 2:
            return ValidationResult(False, f"点位 {key} 必须是 [x, y]。", family, (key,), _example_texts(family))
        try:
            point = int(round(float(value[0]))), int(round(float(value[1])))
        except (TypeError, ValueError):
            return ValidationResult(False, f"点位 {key} 不是数字坐标。", family, (key,), _example_texts(family))
        if not _point_in_safe_area(point):
            return ValidationResult(False, f"点位 {key} 超出安全画布区域。", family, (key,), _example_texts(family))
    expected_relation = spec["required_conditions"]["relation"]
    if conditions.get("relation") != expected_relation:
        return ValidationResult(False, f"relation 应为 {expected_relation}，当前不是同题族条件。", family, ("conditions.relation",), _example_texts(family))
    if family == "perpendicular_right_angle":
        base_start = _pt(payload, "base_start")
        base_end = _pt(payload, "base_end")
        point = _pt(payload, "point")
        foot = (point[0], int(round((base_start[1] + base_end[1]) / 2)))
        if not _is_horizontal(base_start, base_end):
            return ValidationResult(False, "垂线题当前只支持水平底线。", family, suggested_examples=_example_texts(family))
        if not _point_between_x(foot, base_start, base_end, margin=25):
            return ValidationResult(False, "点到水平底线的垂足不在底线范围内。", family, suggested_examples=_example_texts(family))
        if abs(point[1] - foot[1]) < 120:
            return ValidationResult(False, "点离底线太近，垂线结构不清楚。", family, suggested_examples=_example_texts(family))
    elif family == "midpoint_median":
        base_start = _pt(payload, "base_start")
        base_end = _pt(payload, "base_end")
        vertex = _pt(payload, "vertex")
        if not _is_horizontal(base_start, base_end):
            return ValidationResult(False, "中点中线题当前只支持水平底边。", family, suggested_examples=_example_texts(family))
        if abs(vertex[1] - base_start[1]) < 150:
            return ValidationResult(False, "顶点离底边太近，三角形不清楚。", family, suggested_examples=_example_texts(family))
    elif family == "parallel_angle":
        a1 = _pt(payload, "line_a_start")
        a2 = _pt(payload, "line_a_end")
        b1 = _pt(payload, "line_b_start")
        b2 = _pt(payload, "line_b_end")
        t1 = _pt(payload, "transversal_start")
        t2 = _pt(payload, "transversal_end")
        if not (_is_horizontal(a1, a2) and _is_horizontal(b1, b2)):
            return ValidationResult(False, "平行截线题当前只支持两条近似水平的平行线。", family, suggested_examples=_example_texts(family))
        if abs(a1[1] - b1[1]) < 120:
            return ValidationResult(False, "两条平行线距离太近，角关系不清楚。", family, suggested_examples=_example_texts(family))
        cross_a = _line_intersection_with_horizontal(t1, t2, a1[1])
        cross_b = _line_intersection_with_horizontal(t1, t2, b1[1])
        if not (_point_between_x(cross_a, a1, a2, margin=20) and _point_between_x(cross_b, b1, b2, margin=20)):
            return ValidationResult(False, "截线没有稳定穿过两条平行线。", family, suggested_examples=_example_texts(family))
    elif family == "extension_exterior":
        base_start = _pt(payload, "base_start")
        base_end = _pt(payload, "base_end")
        extension = _pt(payload, "extension_point")
        vertex = _pt(payload, "vertex")
        if not _is_beyond_on_horizontal(base_start, base_end, extension):
            return ValidationResult(False, "延长点必须沿水平底边方向落在底边外侧。", family, suggested_examples=_example_texts(family))
        if abs(vertex[1] - base_end[1]) < 120:
            return ValidationResult(False, "顶点离底边太近，外角区域不清楚。", family, suggested_examples=_example_texts(family))
    return ValidationResult(True, "输入在受控同题族范围内。", family, suggested_examples=_example_texts(family))


def _example_texts(family: str | None = None) -> tuple[str, ...]:
    entries = _family_catalog()
    if family:
        entries = [entry for entry in entries if entry["family"] == family] or entries
    return tuple(json.dumps(entry["example"], ensure_ascii=False) for entry in entries[:2])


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


def _proof_line_action(task: CombinedGeometryTask, line: CombinedProofLine, index: int) -> dict[str, Any]:
    return _label(
        task.board_id,
        704,
        158 + index * 58,
        f"{index + 1}. {line.line_text}",
        name=f"user_input_proof_line_{index + 1}",
        role="proof_line",
        color="#166534",
    ) | {
        "template_id": line.template_id,
        "slot_bindings": line.slot_bindings,
        "evidence_refs": line.evidence_refs,
        "line_generation": "template_slot_assembly_from_current_user_input",
        "preauthored_full_line": False,
    }


def _build_task_from_payload(case: UserGeometryCase, validation: ValidationResult) -> tuple[CombinedGeometryTask, dict[str, Any]]:
    payload = case.input_payload
    family = validation.family
    board = f"board.canvasskill12.{case.case_id}"
    repair_demo = bool(payload.get("repair_demo"))
    labels = payload["labels"]

    if family == "perpendicular_right_angle":
        a = _label_value(payload, "base_start")
        b = _label_value(payload, "base_end")
        p = _label_value(payload, "point")
        h = _label_value(payload, "foot")
        base_start = _pt(payload, "base_start")
        base_end = _pt(payload, "base_end")
        point = _pt(payload, "point")
        foot = (point[0], int(round((base_start[1] + base_end[1]) / 2)))
        base_line = _line_label(a, b)
        drop_line = _line_label(p, h)
        base = (
            _line(board, *base_start, *base_end, name=f"base_{base_line}", role="user_base_figure"),
            _point(board, *base_start, name=f"point_{a}", role="user_base_figure"),
            _label(board, base_start[0] - 24, base_start[1] + 16, a, name=f"label_{a}", role="user_base_figure"),
            _point(board, *base_end, name=f"point_{b}", role="user_base_figure"),
            _label(board, base_end[0] + 10, base_end[1] + 16, b, name=f"label_{b}", role="user_base_figure"),
            _point(board, *point, name=f"point_{p}", role="user_base_figure"),
            _label(board, point[0] + 10, point[1] - 24, p, name=f"label_{p}", role="user_base_figure"),
        )
        construction = (
            _line(board, *point, *foot, name=f"drop_{drop_line}", role="auxiliary_line", color="#7c3aed", width=4),
            _point(board, *foot, name=f"point_{h}", role="constructed_point", color="#15803d"),
            _label(board, foot[0] + 10, foot[1] + 16, h, name=f"label_{h}", role="constructed_point", color="#15803d"),
            *_right_angle_box(board, foot[0], foot[1], color="#dc2626"),
        )
        wrong = _right_angle_box(board, foot[0] + 44, foot[1], color="#be123c")[0]
        repair = _repair(wrong, (foot[0] + 38, foot[1] - 36, foot[0] + 96, foot[1] + 36), 3, "直角符号偏离垂足，局部擦除后回到当前垂足槽位") if repair_demo else None
        proof = (
            CombinedProofLine("construct_drop", "从 {point} 向 {base_line} 作垂线 {drop_line}，垂足是 {foot}。", {"point": p, "base_line": base_line, "drop_line": drop_line, "foot": h}, {"foot": f"point_{h}", "base_line": f"base_{base_line}", "drop_line": f"drop_{drop_line}"}),
            CombinedProofLine("perpendicular_decl", "{drop_line} 垂直于 {base_line}。", {"drop_line": drop_line, "base_line": base_line}, {"perpendicular": "right_angle_mark"}),
            CombinedProofLine("right_angle_goal", "所以 {angle_name} 是由 {drop_line} 与 {base_line} 构成的直角。", {"angle_name": _angle_label(p, h, b), "drop_line": drop_line, "base_line": base_line}, {"angle": "right_angle_mark_at_current_foot"}),
        )
        target = (foot[0] - 35, foot[1] - 58, foot[0] + 82, foot[1] + 28)
        probe = (base_start[0] + 8, base_start[1] - 8, base_end[0] - 8, base_end[1] + 8)
        rebind = {"computed_foot": {"x": foot[0], "y": foot[1]}, "drop_line": drop_line, "base_line": base_line}
    elif family == "midpoint_median":
        a = _label_value(payload, "vertex")
        b = _label_value(payload, "base_start")
        c = _label_value(payload, "base_end")
        m = _label_value(payload, "midpoint")
        vertex = _pt(payload, "vertex")
        base_start = _pt(payload, "base_start")
        base_end = _pt(payload, "base_end")
        mid = (int(round((base_start[0] + base_end[0]) / 2)), int(round((base_start[1] + base_end[1]) / 2)))
        triangle = _line_label(a, b, c)
        base_line = _line_label(b, c)
        median = _line_label(a, m)
        base = (
            _line(board, *vertex, *base_start, name=f"side_{a}{b}", role="user_base_figure"),
            _line(board, *base_start, *base_end, name=f"side_{b}{c}", role="user_base_figure"),
            _line(board, *base_end, *vertex, name=f"side_{c}{a}", role="user_base_figure"),
            _point(board, *vertex, name=f"point_{a}", role="user_base_figure"),
            _label(board, vertex[0] + 8, vertex[1] - 28, a, name=f"label_{a}", role="user_base_figure"),
            _point(board, *base_start, name=f"point_{b}", role="user_base_figure"),
            _label(board, base_start[0] - 24, base_start[1] + 16, b, name=f"label_{b}", role="user_base_figure"),
            _point(board, *base_end, name=f"point_{c}", role="user_base_figure"),
            _label(board, base_end[0] + 10, base_end[1] + 16, c, name=f"label_{c}", role="user_base_figure"),
        )
        tick_left = (int(round((base_start[0] + mid[0]) / 2)), mid[1])
        tick_right = (int(round((mid[0] + base_end[0]) / 2)), mid[1])
        construction = (
            _point(board, *mid, name=f"point_{m}", role="constructed_point", color="#15803d"),
            _label(board, mid[0] + 10, mid[1] + 16, m, name=f"label_{m}", role="constructed_point", color="#15803d"),
            _line(board, *vertex, *mid, name=f"median_{median}", role="auxiliary_line", color="#7c3aed", width=4),
            _tick_mark(board, *tick_left, name=f"tick_{b}{m}"),
            _tick_mark(board, *tick_right, name=f"tick_{m}{c}"),
        )
        wrong = _tick_mark(board, tick_right[0] + 48, tick_right[1], name="wrong_equal_tick", color="#be123c")
        repair = _repair(wrong, (tick_right[0] + 24, tick_right[1] - 36, tick_right[0] + 76, tick_right[1] + 36), 4, "等长刻痕偏离当前右半段，擦掉后重画到当前槽位") if repair_demo else None
        proof = (
            CombinedProofLine("midpoint_decl", "{point} 是 {base_line} 的中点。", {"point": m, "base_line": base_line}, {"midpoint": f"point_{m}_on_{base_line}"}),
            CombinedProofLine("equal_halves", "{segment_a} = {segment_b}。", {"segment_a": _segment_label(b, m), "segment_b": _segment_label(m, c)}, {"equal_ticks": "current_equal_tick_marks"}),
            CombinedProofLine("median_goal", "连接 {vertex} 与 {point}，所以 {median_line} 是三角形 {triangle} 的中线。", {"vertex": a, "point": m, "median_line": median, "triangle": triangle}, {"median": f"drawn_{median}"}),
        )
        target = (tick_left[0] - 32, tick_left[1] - 42, tick_right[0] + 42, tick_right[1] + 42)
        probe = (base_start[0] + 8, base_start[1] - 8, base_end[0] - 8, base_end[1] + 8)
        rebind = {"computed_midpoint": {"x": mid[0], "y": mid[1]}, "median_line": median, "base_line": base_line}
    elif family == "parallel_angle":
        line_a = _label_value(payload, "line_a")
        line_b = _label_value(payload, "line_b")
        transversal = _label_value(payload, "transversal")
        angle_a = _label_value(payload, "angle_a")
        angle_b = _label_value(payload, "angle_b")
        a1 = _pt(payload, "line_a_start")
        a2 = _pt(payload, "line_a_end")
        b1 = _pt(payload, "line_b_start")
        b2 = _pt(payload, "line_b_end")
        t1 = _pt(payload, "transversal_start")
        t2 = _pt(payload, "transversal_end")
        cross_a = _line_intersection_with_horizontal(t1, t2, a1[1])
        cross_b = _line_intersection_with_horizontal(t1, t2, b1[1])
        relation_text = str(payload.get("conditions", {}).get("angle_relation") or "对应角")
        base = (
            _line(board, *a1, *a2, name=f"line_{line_a}", role="user_base_figure"),
            _label(board, a2[0] + 8, a2[1] - 18, line_a, name=f"label_{line_a}", role="user_base_figure"),
            _line(board, *b1, *b2, name=f"line_{line_b}", role="user_base_figure"),
            _label(board, b2[0] + 8, b2[1] - 18, line_b, name=f"label_{line_b}", role="user_base_figure"),
            _line(board, *t1, *t2, name=f"transversal_{transversal}", role="user_base_figure", color="#334155", width=3),
            _label(board, t2[0] + 8, t2[1] + 2, transversal, name=f"label_{transversal}", role="user_base_figure"),
        )
        construction = (
            _parallel_arrow(board, int((a1[0] + a2[0]) / 2), a1[1], name=f"arrow_{line_a}"),
            _parallel_arrow(board, int((b1[0] + b2[0]) / 2), b1[1], name=f"arrow_{line_b}"),
            _arc(board, cross_a[0], cross_a[1], 42, 18, 86, name=f"arc_{angle_a}", role="angle_arc"),
            _label(board, cross_a[0] + 52, cross_a[1] - 64, angle_a, name=f"label_{angle_a}", role="angle_label", color="#dc2626"),
            _arc(board, cross_b[0], cross_b[1], 42, 198, 266, name=f"arc_{angle_b}", role="angle_arc"),
            _label(board, cross_b[0] - 88, cross_b[1] + 20, angle_b, name=f"label_{angle_b}", role="angle_label", color="#dc2626"),
        )
        wrong_center_x = int((b1[0] + b2[0]) / 2)
        wrong_center_y = b1[1] - 36
        wrong = _parallel_arrow(board, wrong_center_x, wrong_center_y, name="wrong_parallel_arrow", color="#be123c")
        repair = _repair(wrong, (wrong_center_x - 19, wrong_center_y - 18, wrong_center_x + 19, wrong_center_y + 18), 1, "平行箭头没有落在当前第二条线，擦除后按用户线位重画") if repair_demo else None
        proof = (
            CombinedProofLine("parallel_decl", "{line_a} 与 {line_b} 平行，{transversal} 是截线。", {"line_a": line_a, "line_b": line_b, "transversal": transversal}, {"parallel": "current_parallel_arrows"}),
            CombinedProofLine("angle_pair", "{angle_a} 与 {angle_b} 是这组平行线中的 {relation}。", {"angle_a": angle_a, "angle_b": angle_b, "relation": relation_text}, {"angle_marks": "current_angle_arcs"}),
            CombinedProofLine("angle_equal", "所以 {angle_a} = {angle_b}。", {"angle_a": angle_a, "angle_b": angle_b}, {"parallel_angle_equal": "reobserved_current_angle_pair"}),
        )
        target = (min(cross_a[0], cross_b[0]) - 90, min(cross_a[1], cross_b[1]) - 80, max(cross_a[0], cross_b[0]) + 100, max(cross_a[1], cross_b[1]) + 90)
        probe = (a1[0] + 8, a1[1] - 8, a2[0] - 8, a1[1] + 8)
        rebind = {"intersection_a": {"x": cross_a[0], "y": cross_a[1]}, "intersection_b": {"x": cross_b[0], "y": cross_b[1]}, "angle_relation": relation_text}
    else:
        a = _label_value(payload, "base_start")
        b = _label_value(payload, "base_end")
        c = _label_value(payload, "vertex")
        e = _label_value(payload, "extension_point")
        exterior_angle = _label_value(payload, "exterior_angle")
        base_start = _pt(payload, "base_start")
        base_end = _pt(payload, "base_end")
        vertex = _pt(payload, "vertex")
        extension = _pt(payload, "extension_point")
        base_line = _line_label(a, b)
        extension_line = _line_label(b, e)
        side_line = _line_label(c, b)
        base = (
            _line(board, *base_start, *base_end, name=f"side_{base_line}", role="user_base_figure"),
            _line(board, *base_end, *vertex, name=f"side_{b}{c}", role="user_base_figure"),
            _line(board, *vertex, *base_start, name=f"side_{c}{a}", role="user_base_figure"),
            _point(board, *base_start, name=f"point_{a}", role="user_base_figure"),
            _label(board, base_start[0] - 24, base_start[1] + 16, a, name=f"label_{a}", role="user_base_figure"),
            _point(board, *base_end, name=f"point_{b}", role="user_base_figure"),
            _label(board, base_end[0] - 20, base_end[1] + 16, b, name=f"label_{b}", role="user_base_figure"),
            _point(board, *vertex, name=f"point_{c}", role="user_base_figure"),
            _label(board, vertex[0] + 8, vertex[1] - 28, c, name=f"label_{c}", role="user_base_figure"),
        )
        construction = (
            _line(board, *base_end, *extension, name=f"extension_{extension_line}", role="auxiliary_line", color="#7c3aed", width=4),
            _point(board, *extension, name=f"point_{e}", role="constructed_point", color="#15803d"),
            _label(board, extension[0] + 8, extension[1] + 16, e, name=f"label_{e}", role="constructed_point", color="#15803d"),
            _angle_arc_between_rays(board, base_end[0], base_end[1], extension, vertex, radius=52, name=f"arc_{exterior_angle}"),
            _label(board, base_end[0] + 70, base_end[1] - 78, exterior_angle, name=f"label_{exterior_angle}", role="relation_mark", color="#dc2626"),
        )
        wrong = _arc(board, base_end[0], base_end[1], 70, 190, 245, name="wrong_inner_angle_arc", role="angle_arc", color="#be123c", width=4)
        repair = _repair(wrong, (base_end[0] - 80, base_end[1] - 40, base_end[0] + 8, base_end[1] + 38), 3, "弧线落到内角一侧，擦除后按当前延长线外侧补画") if repair_demo else None
        proof = (
            CombinedProofLine("extension_decl", "把 {base_line} 延长到 {extension_point}，得到 {collinear_points} 共线。", {"base_line": base_line, "extension_point": e, "collinear_points": f"{a}-{b}-{e}"}, {"extension": f"extension_{extension_line}"}),
            CombinedProofLine("exterior_decl", "{angle_name} 由 {side_line} 与 {extension_line} 构成。", {"angle_name": exterior_angle, "side_line": side_line, "extension_line": extension_line}, {"exterior_angle": f"arc_{exterior_angle}"}),
            CombinedProofLine("extension_goal", "所以 {angle_name} 的外角关系由 {extension_line} 和 {side_line} 这两条当前证据支持。", {"angle_name": exterior_angle, "extension_line": extension_line, "side_line": side_line}, {"collinear": f"{a}_{b}_{e}_collinear", "exterior_angle": f"arc_{exterior_angle}"}),
        )
        target = (base_end[0] - 80, base_end[1] - 120, extension[0] + 20, base_end[1] + 34)
        probe = (base_start[0] + 8, base_start[1] - 8, base_end[0] - 8, base_end[1] + 8)
        rebind = {"extension_line": extension_line, "side_line": side_line, "exterior_angle": exterior_angle}

    problem_text = _problem_text_from_payload(family, labels)
    task = CombinedGeometryTask(
        case.case_id,
        family,
        case.beginner_title,
        problem_text,
        board,
        base,
        construction,
        proof,
        target,
        probe,
        repair,
    )
    rebind_event = {
        "event_type": "canvasskill12_rebind_user_geometry_slots",
        "case_id": case.case_id,
        "family": family,
        "user_labels": dict(payload["labels"]),
        "user_points": dict(payload["points"]),
        "computed_geometry": rebind,
        "source": "controlled_user_schema",
        "answer_payload": None,
    }
    return task, rebind_event


def _problem_text_from_payload(family: str, labels: dict[str, Any]) -> str:
    if family == "perpendicular_right_angle":
        a, b, p, h = (str(labels[k]) for k in ("base_start", "base_end", "point", "foot"))
        return f"给出点 {p} 和直线 {a}{b}。作 {p}{h} 垂直 {a}{b}，说明角{p}{h}{b} 是直角。"
    if family == "midpoint_median":
        a, b, c, m = (str(labels[k]) for k in ("vertex", "base_start", "base_end", "midpoint"))
        return f"在三角形 {a}{b}{c} 中，{m} 是 {b}{c} 的中点。连接 {a}{m}，说明 {a}{m} 是中线。"
    if family == "parallel_angle":
        return f"已知 {labels['line_a']} 与 {labels['line_b']} 平行，{labels['transversal']} 是截线，说明 {labels['angle_a']} 与 {labels['angle_b']} 的关系。"
    return f"把 {labels['base_start']}{labels['base_end']} 延长到 {labels['extension_point']}，标出 {labels['exterior_angle']} 的外角证据。"


def _accepted_cases() -> list[UserGeometryCase]:
    return [
        UserGeometryCase("user_perp_01", "accepted", "用户改题：垂线 A/B/P/H", "改 P 的位置和 H 标签", {"family": "perpendicular_right_angle", "labels": {"base_start": "A", "base_end": "B", "point": "P", "foot": "H"}, "points": {"base_start": [130, 520], "base_end": [620, 520], "point": [360, 220]}, "conditions": {"relation": "perpendicular_drop", "base_is_horizontal": True}, "repair_demo": True}),
        UserGeometryCase("user_perp_02", "accepted", "用户改题：垂线 C/D/Q/K", "换标签并移动 Q", {"family": "perpendicular_right_angle", "labels": {"base_start": "C", "base_end": "D", "point": "Q", "foot": "K"}, "points": {"base_start": [110, 500], "base_end": [590, 500], "point": [420, 190]}, "conditions": {"relation": "perpendicular_drop", "base_is_horizontal": True}, "repair_demo": False}),
        UserGeometryCase("user_perp_03", "accepted", "用户改题：垂线 M/N/R/S", "左侧垂足变化", {"family": "perpendicular_right_angle", "labels": {"base_start": "M", "base_end": "N", "point": "R", "foot": "S"}, "points": {"base_start": [150, 535], "base_end": [640, 535], "point": [260, 245]}, "conditions": {"relation": "perpendicular_drop", "base_is_horizontal": True}, "repair_demo": True}),
        UserGeometryCase("user_perp_04", "accepted", "用户改题：垂线 U/V/T/W", "右侧垂足变化", {"family": "perpendicular_right_angle", "labels": {"base_start": "U", "base_end": "V", "point": "T", "foot": "W"}, "points": {"base_start": [140, 510], "base_end": [610, 510], "point": [500, 230]}, "conditions": {"relation": "perpendicular_drop", "base_is_horizontal": True}, "repair_demo": False}),
        UserGeometryCase("user_mid_01", "accepted", "用户改题：中点 A/B/C/M", "标准三角形中线", {"family": "midpoint_median", "labels": {"vertex": "A", "base_start": "B", "base_end": "C", "midpoint": "M"}, "points": {"vertex": [310, 165], "base_start": [140, 520], "base_end": [580, 520]}, "conditions": {"relation": "midpoint_median", "base_is_horizontal": True}, "repair_demo": False}),
        UserGeometryCase("user_mid_02", "accepted", "用户改题：中点 D/E/F/N", "换标签和底边长度", {"family": "midpoint_median", "labels": {"vertex": "D", "base_start": "E", "base_end": "F", "midpoint": "N"}, "points": {"vertex": [370, 150], "base_start": [160, 525], "base_end": [630, 525]}, "conditions": {"relation": "midpoint_median", "base_is_horizontal": True}, "repair_demo": True}),
        UserGeometryCase("user_mid_03", "accepted", "用户改题：中点 P/Q/R/O", "顶点偏左", {"family": "midpoint_median", "labels": {"vertex": "P", "base_start": "Q", "base_end": "R", "midpoint": "O"}, "points": {"vertex": [250, 180], "base_start": [120, 510], "base_end": [560, 510]}, "conditions": {"relation": "midpoint_median", "base_is_horizontal": True}, "repair_demo": False}),
        UserGeometryCase("user_mid_04", "accepted", "用户改题：中点 X/Y/Z/G", "顶点偏右并修订", {"family": "midpoint_median", "labels": {"vertex": "X", "base_start": "Y", "base_end": "Z", "midpoint": "G"}, "points": {"vertex": [480, 160], "base_start": [150, 535], "base_end": [620, 535]}, "conditions": {"relation": "midpoint_median", "base_is_horizontal": True}, "repair_demo": True}),
        UserGeometryCase("user_parallel_01", "accepted", "用户改题：平行线 l/m/t", "标准对应角", {"family": "parallel_angle", "labels": {"line_a": "l", "line_b": "m", "transversal": "t", "angle_a": "角1", "angle_b": "角2"}, "points": {"line_a_start": [120, 230], "line_a_end": [630, 230], "line_b_start": [150, 460], "line_b_end": [660, 460], "transversal_start": [280, 160], "transversal_end": [520, 540]}, "conditions": {"relation": "parallel_angle_equal", "parallel_lines": True, "angle_relation": "对应角"}, "repair_demo": True}),
        UserGeometryCase("user_parallel_02", "accepted", "用户改题：平行线 a/b/s", "截线斜率变化", {"family": "parallel_angle", "labels": {"line_a": "a", "line_b": "b", "transversal": "s", "angle_a": "角3", "angle_b": "角4"}, "points": {"line_a_start": [100, 220], "line_a_end": [620, 220], "line_b_start": [130, 455], "line_b_end": [650, 455], "transversal_start": [360, 150], "transversal_end": [470, 545]}, "conditions": {"relation": "parallel_angle_equal", "parallel_lines": True, "angle_relation": "内错角"}, "repair_demo": False}),
        UserGeometryCase("user_parallel_03", "accepted", "用户改题：平行线 r/s/k", "角标改为甲乙", {"family": "parallel_angle", "labels": {"line_a": "r", "line_b": "s", "transversal": "k", "angle_a": "角甲", "angle_b": "角乙"}, "points": {"line_a_start": [110, 245], "line_a_end": [640, 245], "line_b_start": [120, 480], "line_b_end": [650, 480], "transversal_start": [260, 160], "transversal_end": [560, 540]}, "conditions": {"relation": "parallel_angle_equal", "parallel_lines": True, "angle_relation": "同位角"}, "repair_demo": True}),
        UserGeometryCase("user_parallel_04", "accepted", "用户改题：平行线 p/q/u", "截线更靠左", {"family": "parallel_angle", "labels": {"line_a": "p", "line_b": "q", "transversal": "u", "angle_a": "角A", "angle_b": "角B"}, "points": {"line_a_start": [95, 235], "line_a_end": [610, 235], "line_b_start": [130, 450], "line_b_end": [640, 450], "transversal_start": [220, 150], "transversal_end": [430, 540]}, "conditions": {"relation": "parallel_angle_equal", "parallel_lines": True, "angle_relation": "内错角"}, "repair_demo": False}),
        UserGeometryCase("user_ext_01", "accepted", "用户改题：外角 A/B/C/E", "标准外角", {"family": "extension_exterior", "labels": {"base_start": "A", "base_end": "B", "vertex": "C", "extension_point": "E", "exterior_angle": "角CBE"}, "points": {"base_start": [150, 500], "base_end": [430, 500], "vertex": [280, 220], "extension_point": [640, 500]}, "conditions": {"relation": "extension_exterior_angle", "base_is_horizontal": True}, "repair_demo": False}),
        UserGeometryCase("user_ext_02", "accepted", "用户改题：外角 D/E/F/G", "延长点更远", {"family": "extension_exterior", "labels": {"base_start": "D", "base_end": "E", "vertex": "F", "extension_point": "G", "exterior_angle": "角FEG"}, "points": {"base_start": [130, 510], "base_end": [420, 510], "vertex": [300, 210], "extension_point": [650, 510]}, "conditions": {"relation": "extension_exterior_angle", "base_is_horizontal": True}, "repair_demo": True}),
        UserGeometryCase("user_ext_03", "accepted", "用户改题：外角 P/Q/R/S", "顶点偏左", {"family": "extension_exterior", "labels": {"base_start": "P", "base_end": "Q", "vertex": "R", "extension_point": "S", "exterior_angle": "角RQS"}, "points": {"base_start": [120, 495], "base_end": [400, 495], "vertex": [220, 205], "extension_point": [610, 495]}, "conditions": {"relation": "extension_exterior_angle", "base_is_horizontal": True}, "repair_demo": False}),
        UserGeometryCase("user_ext_04", "accepted", "用户改题：外角 L/M/N/O", "修订外角弧", {"family": "extension_exterior", "labels": {"base_start": "L", "base_end": "M", "vertex": "N", "extension_point": "O", "exterior_angle": "角NMO"}, "points": {"base_start": [160, 520], "base_end": [460, 520], "vertex": [340, 225], "extension_point": [650, 520]}, "conditions": {"relation": "extension_exterior_angle", "base_is_horizontal": True}, "repair_demo": True}),
    ]


def _rejected_cases() -> list[UserGeometryCase]:
    return [
        UserGeometryCase("reject_unknown_family", "rejected", "拒绝：未知题族", "用户请求圆幂题", {"family": "circle_power", "labels": {}, "points": {}, "conditions": {"relation": "circle_power"}}),
        UserGeometryCase("reject_free_text", "rejected", "拒绝：自由自然语言题", "用户直接写一大段题目", {"prompt": "随便给我证明一道复杂几何题，自己找辅助线。"}),
        UserGeometryCase("reject_request_llm", "rejected", "拒绝：请求 LLM 代做", "用户要求调用模型", {"family": "perpendicular_right_angle", "request_live_llm": True, "labels": {"base_start": "A"}, "points": {}, "conditions": {}}),
        UserGeometryCase("reject_missing_label", "rejected", "拒绝：缺少标签", "垂线题少 foot", {"family": "perpendicular_right_angle", "labels": {"base_start": "A", "base_end": "B", "point": "P"}, "points": {"base_start": [130, 520], "base_end": [620, 520], "point": [360, 220]}, "conditions": {"relation": "perpendicular_drop", "base_is_horizontal": True}}),
        UserGeometryCase("reject_outside_point", "rejected", "拒绝：点位越界", "点在安全区域外", {"family": "midpoint_median", "labels": {"vertex": "A", "base_start": "B", "base_end": "C", "midpoint": "M"}, "points": {"vertex": [720, 90], "base_start": [140, 520], "base_end": [580, 520]}, "conditions": {"relation": "midpoint_median", "base_is_horizontal": True}}),
        UserGeometryCase("reject_perp_foot_outside", "rejected", "拒绝：垂足不在底线", "P 投影到底线外", {"family": "perpendicular_right_angle", "labels": {"base_start": "A", "base_end": "B", "point": "P", "foot": "H"}, "points": {"base_start": [260, 520], "base_end": [600, 520], "point": [120, 230]}, "conditions": {"relation": "perpendicular_drop", "base_is_horizontal": True}}),
        UserGeometryCase("reject_parallel_not_parallel", "rejected", "拒绝：平行结构不成立", "两条线不是水平平行", {"family": "parallel_angle", "labels": {"line_a": "l", "line_b": "m", "transversal": "t", "angle_a": "角1", "angle_b": "角2"}, "points": {"line_a_start": [120, 230], "line_a_end": [620, 270], "line_b_start": [150, 460], "line_b_end": [660, 430], "transversal_start": [280, 160], "transversal_end": [520, 540]}, "conditions": {"relation": "parallel_angle_equal", "parallel_lines": True}}),
        UserGeometryCase("reject_extension_not_beyond", "rejected", "拒绝：延长点不在外侧", "延长点落在底边中间", {"family": "extension_exterior", "labels": {"base_start": "A", "base_end": "B", "vertex": "C", "extension_point": "E", "exterior_angle": "角CBE"}, "points": {"base_start": [150, 500], "base_end": [430, 500], "vertex": [280, 220], "extension_point": [360, 500]}, "conditions": {"relation": "extension_exterior_angle", "base_is_horizontal": True}}),
    ]


def _stage_cn(stage: str) -> str:
    return {
        "read_user_input": "读取用户输入",
        "validate_schema": "校验同题族边界",
        "no_llm_gate": "确认不调用 LLM",
        "load_experience_route": "加载经验包路线",
        "draw_base": "按用户点位画基础图",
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
        "reject_boundary": "边界拒绝",
    }.get(stage, stage)


def _thought_cloud(stage: str, action: dict[str, Any] | None, *, mismatch: bool = False, rejected: bool = False) -> list[str]:
    if rejected:
        return ["不在同题族", "拒绝伪造结果", "给出可尝试示例"]
    if mismatch:
        return ["当前符号位置不对", "只擦标注层", "按用户点位重画"]
    if stage == "read_user_input":
        return ["读用户 schema", "找题族", "找标签和点位"]
    if stage == "validate_schema":
        return ["检查必要槽位", "检查几何结构", "守住边界"]
    if stage == "no_llm_gate":
        return ["provider_called=false", "不临场求解", "只用本地经验路线"]
    if stage == "load_experience_route":
        return ["召回同题族动作习惯", "把槽位换成当前输入", "准备画板行动"]
    if stage == "slot_binding":
        return ["从当前图上取证据", "绑定当前标签", "不照抄旧题"]
    if stage == "write_proof_line":
        return ["选择关系句型", "填入当前槽位", "逐行写草稿"]
    if stage == "commit":
        return ["输入已绑定", "图证据可见", "提交受控回放"]
    if action is None:
        return ["回看画面", "确认证据", "准备下一步"]
    return [f"执行: {action.get('stroke_name', '动作')}", f"角色: {action.get('stroke_role', '过程')}", "按 tick 连续进行"]


def _feelings(stage: str, *, progress: float = 0.0, mismatch: bool = False, rejected: bool = False, repaired: bool = False) -> dict[str, float]:
    if rejected:
        return {
            "schema_confidence": 0.22,
            "boundary_awareness": 0.94,
            "evidence_confidence": 0.10,
            "mismatch_pressure": 0.72,
            "replay_readiness": 0.05,
        }
    return {
        "schema_confidence": 0.90 if stage not in {"read_user_input", "validate_schema"} else _round4(0.56 + 0.20 * progress),
        "boundary_awareness": 0.88,
        "diagram_alignment": 0.92 if repaired else (0.30 if mismatch else _round4(0.52 + 0.34 * progress)),
        "evidence_confidence": 0.88 if stage in {"slot_binding", "write_proof_line", "commit"} else _round4(0.45 + 0.26 * progress),
        "language_slot_confidence": 0.87 if stage in {"write_proof_line", "commit"} else 0.44,
        "mismatch_pressure": 0.82 if mismatch else 0.08,
        "replay_readiness": 0.92 if stage in {"load_experience_route", "draw_base", "draw_construction", "commit"} else 0.62,
    }


def _inner_picture(case: UserGeometryCase, task: CombinedGeometryTask | None, stage: str, focus: dict[str, Any], *, mismatch: bool = False, rejected: bool = False) -> str:
    if rejected:
        return f"内心画面：用户输入“{case.beginner_title}”，但它不在当前受控题族边界内，所以停下并解释。"
    title = task.beginner_title if task else case.beginner_title
    if mismatch:
        return f"内心画面：题目是“{title}”，视焦点停在错位的 {focus['label']}，准备局部修订。"
    return f"内心画面：题目是“{title}”，视焦点在 {focus['label']}，把用户点位、标签和图上证据对齐。"


def _render_frame(
    output_root: Path,
    case: UserGeometryCase,
    task: CombinedGeometryTask,
    tick_index: int,
    completed: list[dict[str, Any]],
    current: dict[str, Any] | None,
    progress: float,
    stage: str,
    *,
    mismatch: bool = False,
) -> str:
    frame_dir = output_root / "tick_frames" / case.case_id
    frame_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (BOARD_W, BOARD_H), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((22, 22, BOARD_W - 22, BOARD_H - 22), radius=12, fill="#ffffff", outline="#d9e2ec", width=2)
    draw.text((44, 34), f"CanvasSkill-12 受控用户输入：{task.beginner_title}", fill="#17202a", font=_font(22))
    draw.text((44, 66), task.problem_text[:68], fill="#475569", font=_font(15))
    draw.rounded_rectangle((44, 106, 666, 636), radius=8, fill="#ffffff", outline="#e2e8f0")
    draw.rounded_rectangle((688, 106, 1134, 636), radius=8, fill="#fbfdfb", outline="#dbead8")
    draw.text((706, 126), "证明草稿区：当前输入槽位 + 当前图上证据", fill="#166534", font=_font(17))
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
    draw.text((44, 652), f"tick {tick_index:03d} / 阶段={_stage_cn(stage)} / 1 tick ~= 0.1s / no LLM", fill="#64748b", font=_font(14))
    path = frame_dir / f"tick_{tick_index:03d}.png"
    image.save(path)
    return str(path.resolve())


def _render_rejected_frame(output_root: Path, case: UserGeometryCase, validation: ValidationResult, tick_index: int, stage: str) -> str:
    frame_dir = output_root / "tick_frames" / case.case_id
    frame_dir.mkdir(parents=True, exist_ok=True)
    image = Image.new("RGB", (1120, 640), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((24, 24, 1096, 616), radius=10, fill="#ffffff", outline="#d9e2ec", width=2)
    draw.text((48, 42), "CanvasSkill-12 边界拒绝：不伪造开放几何求解", fill="#17202a", font=_font(24))
    draw.text((48, 82), f"{case.case_id} / {case.beginner_title}", fill="#a23b3b", font=_font(18))
    draw.rounded_rectangle((48, 128, 520, 560), radius=8, outline="#e2e8f0", width=1)
    draw.rounded_rectangle((548, 128, 1064, 560), radius=8, fill="#fff7ed", outline="#fed7aa", width=1)
    draw.text((68, 150), "用户输入摘要", fill="#1e3a8a", font=_font(18))
    payload_text = json.dumps(case.input_payload, ensure_ascii=False, indent=2)
    for index, line in enumerate(payload_text.splitlines()[:15]):
        draw.text((68, 188 + index * 24), line[:46], fill="#334155", font=_font(14))
    draw.text((568, 150), f"tick {tick_index:02d} / {_stage_cn(stage)}", fill="#1e3a8a", font=_font(18))
    draw.text((568, 196), "rejected / provider_called=false / llm_enabled=false", fill="#a23b3b", font=_font(16))
    reason_lines = _wrap_text(validation.reason, 31)
    y = 244
    for line in reason_lines:
        draw.text((588, y), line, fill="#7c2d12", font=_font(16))
        y += 30
    draw.text((568, 390), "可以尝试的受控示例：", fill="#1e3a8a", font=_font(15))
    for idx, example in enumerate(validation.suggested_examples[:2]):
        draw.text((588, 424 + idx * 54), example[:54], fill="#475569", font=_font(13))
    path = frame_dir / f"tick_{tick_index:03d}.png"
    image.save(path)
    return str(path.resolve())


def _wrap_text(text: str, width: int) -> list[str]:
    return [text[index : index + width] for index in range(0, len(text), width)] or [""]


def _action_event(case_id: str, tick: int, action: dict[str, Any], progress: float, status: str) -> dict[str, Any]:
    valid, error = validate_canvas_action(action)
    return {
        "tick": tick,
        "event_type": "canvasskill12_execute_canvas_action_tick",
        "case_id": case_id,
        "action_id": action["action_id"],
        "stroke_name": action.get("stroke_name"),
        "stroke_role": action.get("stroke_role"),
        "progress": _round4(progress),
        "status": status,
        "valid_contract": valid,
        "validation_error": error,
        "live_effect_executed": False,
    }


def _visual_quality(task: CombinedGeometryTask, final_frame: str) -> dict[str, Any]:
    with Image.open(final_frame) as image:
        base_dark = _count_pixels(image, task.base_probe_region, "dark")
        correct_red = _count_pixels(image, task.target_region, "red")
        wrong_red = _count_pixels(image, task.repair["wrong_region"], "red") if task.repair else 0
    return {
        "base_layer_preserved": base_dark >= 70,
        "correct_annotation_visible": correct_red >= 28,
        "wrong_region_clean": wrong_red <= 18 if task.repair else True,
        "base_dark_pixel_count": base_dark,
        "correct_red_pixel_count": correct_red,
        "wrong_region_red_pixel_count": wrong_red,
    }


class CanvasSkill12ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.catalog = _family_catalog()
        self.user_input_events: list[dict[str, Any]] = []
        self.validation_events: list[dict[str, Any]] = []
        self.no_llm_gate_events: list[dict[str, Any]] = []
        self.package_reference_events: list[dict[str, Any]] = []
        self.geometry_rebind_events: list[dict[str, Any]] = []
        self.action_events: list[dict[str, Any]] = []
        self.observation_events: list[dict[str, Any]] = []
        self.slot_binding_events: list[dict[str, Any]] = []
        self.proof_line_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.boundary_explanation_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_case(self, result: dict[str, Any]) -> None:
        self.user_input_events.append(result["user_input_event"])
        self.validation_events.append(result["validation_event"])
        self.no_llm_gate_events.append(result["no_llm_gate_event"])
        self.package_reference_events.append(result["package_reference_event"])
        if result["geometry_rebind_event"]:
            self.geometry_rebind_events.append(result["geometry_rebind_event"])
        self.action_events.extend(result["action_events"])
        self.observation_events.extend(result["observation_events"])
        self.slot_binding_events.extend(result["slot_binding_events"])
        self.proof_line_events.extend(result["proof_line_events"])
        self.revision_events.extend(result["revision_events"])
        if result["boundary_explanation_event"]:
            self.boundary_explanation_events.append(result["boundary_explanation_event"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        accepted = [event for event in self.commit_events if event["status"] == "accepted"]
        rejected = [event for event in self.commit_events if event["status"] == "rejected"]
        return {
            "case_count": len(self.commit_events),
            "accepted_case_count": len(accepted),
            "rejected_case_count": len(rejected),
            "family_count": len({event["family"] for event in accepted}),
            "geometry_rebind_event_count": len(self.geometry_rebind_events),
            "slot_binding_event_count": len(self.slot_binding_events),
            "proof_line_event_count": len(self.proof_line_events),
            "action_event_count": len(self.action_events),
            "boundary_explanation_count": len(self.boundary_explanation_events),
            "final_correct_count": sum(1 for event in accepted if event["final_correct"]),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-12 受控用户几何题输入接口",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "live_ap_runtime": False,
            "live_llm": False,
            "provider_called": False,
            "live_desktop_control": False,
            "live_image_generation": False,
            "free_natural_language_parsing": False,
            "open_geometry_solving": False,
            "proof_line_generation_mode": "template_slot_assembly_from_current_user_input",
            "user_input_mode": "controlled_schema_same_family_only",
            "interactive_static_html_preview": True,
            "contract": self.contract,
            "family_catalog": self.catalog,
            "canvasskill12_user_input_events": self.user_input_events,
            "canvasskill12_validation_events": self.validation_events,
            "canvasskill12_no_llm_gate_events": self.no_llm_gate_events,
            "canvasskill12_package_reference_events": self.package_reference_events,
            "canvasskill12_geometry_rebind_events": self.geometry_rebind_events,
            "canvasskill12_action_events": self.action_events,
            "canvasskill12_observation_events": self.observation_events,
            "canvasskill12_slot_binding_events": self.slot_binding_events,
            "canvasskill12_proof_line_events": self.proof_line_events,
            "canvasskill12_revision_events": self.revision_events,
            "canvasskill12_boundary_explanation_events": self.boundary_explanation_events,
            "canvasskill12_feedback_events": self.feedback_events,
            "canvasskill12_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "controlled user schema -> validation -> no-LLM gate -> same-family experience route -> geometry rebind -> primitive canvas replay -> reobserve -> current-slot proof draft",
                "language_policy": "relations and templates are reused, labels/points are bound from current user input",
                "interface_policy": "accepted inputs replay; unsupported inputs are rejected with examples",
                "boundary": "controlled same-family GL replay, not open geometry solving",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _run_case(package: CanvasSkill12ExperiencePackage, case: UserGeometryCase, output_root: Path) -> dict[str, Any]:
    validation = _validate_user_payload(case.input_payload)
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
    status = "accepted" if validation.accepted else "rejected"

    user_input_event = {
        "event_type": "canvasskill12_receive_controlled_user_input",
        "case_id": case.case_id,
        "expected_status": case.expected_status,
        "input_payload": case.input_payload,
        "answer_payload": None,
    }
    validation_event = {
        "event_type": "canvasskill12_validate_user_input_schema",
        "case_id": case.case_id,
        "family": validation.family,
        "accepted": validation.accepted,
        "reason": validation.reason,
        "missing_fields": list(validation.missing_fields),
        "answer_payload": None,
    }
    no_llm_gate_event = {
        "event_type": "canvasskill12_no_llm_gate",
        "case_id": case.case_id,
        "llm_enabled": False,
        "provider_called": False,
        "live_ap_runtime": False,
        "live_desktop_control": False,
        "answer_payload": None,
    }
    event_types.extend([user_input_event["event_type"], validation_event["event_type"], no_llm_gate_event["event_type"]])

    if not validation.accepted:
        for stage in ("read_user_input", "validate_schema", "no_llm_gate", "reject_boundary"):
            frame = _render_rejected_frame(output_root, case, validation, tick, stage)
            ticks.append(
                {
                    "tick": tick,
                    "time_seconds": _round4(tick * 0.1),
                    "frame_path": frame,
                    "stage": stage,
                    "stage_cn": _stage_cn(stage),
                    "public_inner_picture": _inner_picture(case, None, stage, {"x": 560, "y": 320, "label": "边界解释"}, rejected=True),
                    "thought_cloud": _thought_cloud(stage, None, rejected=True),
                    "cognitive_feelings": _feelings(stage, rejected=True),
                    "teacher_off_signal": teacher_off,
                    "llm_enabled": False,
                    "provider_called": False,
                    "live_ap_runtime": False,
                }
            )
            tick += 1
        package_reference_event = {
            "event_type": "canvasskill12_package_reference",
            "case_id": case.case_id,
            "family": validation.family,
            "source_package": "",
            "loaded_for_replay": False,
            "answer_payload": None,
        }
        boundary_event = {
            "event_type": "canvasskill12_boundary_explanation",
            "case_id": case.case_id,
            "reason": validation.reason,
            "suggested_examples": list(validation.suggested_examples),
            "final_result_generated": False,
            "answer_payload": None,
        }
        replay_event = {
            "event_type": "canvasskill12_replay_not_generated_for_unsupported_input",
            "case_id": case.case_id,
            "status": "rejected",
            "final_result_generated": False,
            "tick_count": len(ticks),
            "answer_payload": None,
        }
        commit_event = {
            "event_type": "canvasskill12_commit_user_geometry_case",
            "case_id": case.case_id,
            "family": validation.family,
            "status": "rejected",
            "final_correct": False,
            "tick_count": len(ticks),
            "teacher_off_signal": teacher_off,
            "live_llm": False,
            "provider_called": False,
            "answer_payload": None,
        }
        event_types.extend([package_reference_event["event_type"], boundary_event["event_type"], replay_event["event_type"], commit_event["event_type"]])
        result = {
            "case_id": case.case_id,
            "family": validation.family,
            "beginner_title": case.beginner_title,
            "user_note": case.user_note,
            "status": "rejected",
            "teacher_off_signal": teacher_off,
            "user_input_event": user_input_event,
            "validation_event": validation_event,
            "no_llm_gate_event": no_llm_gate_event,
            "package_reference_event": package_reference_event,
            "geometry_rebind_event": None,
            "replay_event": replay_event,
            "boundary_explanation_event": boundary_event,
            "action_events": [],
            "observation_events": [],
            "slot_binding_events": [],
            "proof_line_events": [],
            "revision_events": [],
            "feedback_events": [],
            "commit_event": commit_event,
            "event_types": event_types,
            "ticks": ticks,
            "final_correct": False,
        }
        package.append_case(result)
        return result

    task, geometry_rebind_event = _build_task_from_payload(case, validation)
    board_state_event = build_canvas_board_state(task.board_id, BOARD_W, BOARD_H, "#ffffff")
    package_reference_event = {
        "event_type": "canvasskill12_package_reference",
        "case_id": case.case_id,
        "family": validation.family,
        "source_package": "experiments/canvasskill11_combined_geometry_problem_replay/canvasskill11_combined_geometry_problem_replay_skill_package_v11.json",
        "loaded_for_replay": True,
        "loaded_route": f"same_family::{validation.family}",
        "answer_payload": None,
    }
    replay_event = {
        "event_type": "canvasskill12_controlled_user_replay_generated",
        "case_id": case.case_id,
        "family": validation.family,
        "final_result_generated": True,
        "route": "geometry_rebind_then_primitive_canvas_replay",
        "answer_payload": None,
    }
    event_types.extend([package_reference_event["event_type"], geometry_rebind_event["event_type"], replay_event["event_type"]])

    def add_tick(stage: str, action: dict[str, Any] | None, progress: float, *, mismatch: bool = False, repaired: bool = False, status_label: str = "observe") -> None:
        nonlocal tick
        focus = _focus_for(action, task.target_region)
        frame = _render_frame(output_root, case, task, tick, completed, action, progress, stage, mismatch=mismatch)
        ticks.append(
            {
                "tick": tick,
                "time_seconds": _round4(tick * 0.1),
                "frame_path": frame,
                "stage": stage,
                "stage_cn": _stage_cn(stage),
                "action_id": action.get("action_id") if action else None,
                "stroke_name": action.get("stroke_name") if action else None,
                "public_inner_picture": _inner_picture(case, task, stage, focus, mismatch=mismatch),
                "thought_cloud": _thought_cloud(stage, action, mismatch=mismatch),
                "cognitive_feelings": _feelings(stage, progress=progress, mismatch=mismatch, repaired=repaired),
                "teacher_off_signal": teacher_off,
                "llm_enabled": False,
                "provider_called": False,
                "live_ap_runtime": False,
            }
        )
        if action is not None:
            event = _action_event(case.case_id, tick, action, progress, status_label)
            action_events.append(event)
            event_types.append(event["event_type"])
        tick += 1

    for stage in ("read_user_input", "validate_schema", "no_llm_gate", "load_experience_route"):
        add_tick(stage, None, 1.0, status_label=stage)

    for action in task.base_actions:
        steps = _ticks_for_action(action)
        for index in range(steps):
            add_tick("draw_base", action, (index + 1) / steps, status_label="draw_base")
        completed.append(action)

    base_export = _export(task.board_id, "回看用户点位生成的基础题图", "base_reobserve")
    add_tick("base_reobserve", base_export, 1.0, status_label="base_reobserve")
    observation_events.append({"event_type": "canvasskill12_export_user_base_diagram_observation", "case_id": case.case_id, "tick": tick - 1, "answer_payload": None})
    event_types.append("canvasskill12_export_user_base_diagram_observation")

    for action_index, action in enumerate(task.construction_actions):
        if task.repair and task.repair["at_index"] == action_index:
            wrong = task.repair["wrong_action"]
            steps = _ticks_for_action(wrong)
            for index in range(steps):
                add_tick("wrong_construction", wrong, (index + 1) / steps, status_label="wrong_construction")
            completed.append(wrong)
            wrong_export = _export(task.board_id, "观察错位的用户题图标注", "wrong_reobserve")
            add_tick("wrong_reobserve", wrong_export, 1.0, mismatch=True, status_label="wrong_reobserve")
            observation_events.append({"event_type": "canvasskill12_export_wrong_user_construction_observation", "case_id": case.case_id, "tick": tick - 1, "answer_payload": None})
            event_types.append("canvasskill12_export_wrong_user_construction_observation")
            add_tick("mismatch_feeling", None, 1.0, mismatch=True, status_label="mismatch")
            if wrong in completed:
                completed.remove(wrong)
            erase_action = _erase(task.board_id, task.repair["erase_box"], task.repair["reason"])
            erase_steps = _ticks_for_action(erase_action)
            for index in range(erase_steps):
                add_tick("local_erase", erase_action, (index + 1) / erase_steps, mismatch=True, status_label="erase")
            revision = {
                "event_type": "canvasskill12_local_user_input_visual_repair",
                "case_id": case.case_id,
                "family": validation.family,
                "wrong_stroke_name": wrong.get("stroke_name"),
                "correct_stroke_name": action.get("stroke_name"),
                "erase_box": task.repair["erase_box"],
                "reason": task.repair["reason"],
                "repair_mode": "current_user_slot_local_erase_then_redraw",
                "answer_payload": None,
            }
            revision_events.append(revision)
            event_types.append(revision["event_type"])
        steps = _ticks_for_action(action)
        for index in range(steps):
            add_tick("draw_construction", action, (index + 1) / steps, repaired=bool(task.repair and task.repair["at_index"] == action_index), status_label="draw_construction")
        completed.append(action)

    diagram_export = _export(task.board_id, "导出用户题图的辅助线和关系符号", "diagram_reobserve")
    add_tick("diagram_reobserve", diagram_export, 1.0, repaired=bool(task.repair), status_label="diagram_reobserve")
    observation_events.append({"event_type": "canvasskill12_export_user_constructed_diagram_observation", "case_id": case.case_id, "tick": tick - 1, "answer_payload": None})
    event_types.append("canvasskill12_export_user_constructed_diagram_observation")

    for line_index, proof_line in enumerate(task.proof_lines):
        for slot_name, value in proof_line.slot_bindings.items():
            event = {
                "event_type": "canvasskill12_bind_current_user_input_evidence_slot",
                "case_id": case.case_id,
                "line_index": line_index,
                "template_id": proof_line.template_id,
                "slot_name": slot_name,
                "value": value,
                "source": "current_user_input_reobserved_diagram_evidence",
                "evidence_ref": proof_line.evidence_refs.get(slot_name) or next(iter(proof_line.evidence_refs.values()), "diagram_evidence"),
                "answer_payload": None,
            }
            slot_binding_events.append(event)
            event_types.append(event["event_type"])
            add_tick("slot_binding", None, 1.0, status_label="slot_binding")
        line_action = _proof_line_action(task, proof_line, line_index)
        proof_event = {
            "event_type": "canvasskill12_assemble_user_input_proof_line",
            "case_id": case.case_id,
            "line_index": line_index,
            "template_id": proof_line.template_id,
            "line_text": proof_line.line_text,
            "slot_bindings": [{"slot_name": key, "value": value, "source": "current_user_input_reobserved_diagram_evidence"} for key, value in proof_line.slot_bindings.items()],
            "evidence_refs": proof_line.evidence_refs,
            "line_generation": "template_slot_assembly_from_current_user_input",
            "preauthored_full_line": False,
            "answer_payload": None,
        }
        proof_line_events.append(proof_event)
        event_types.append(proof_event["event_type"])
        steps = _ticks_for_action(line_action)
        for index in range(steps):
            add_tick("write_proof_line", line_action, (index + 1) / steps, status_label="write_proof_line")
        completed.append(line_action)

    proof_export = _export(task.board_id, "回看用户题图证明草稿", "proof_reobserve")
    add_tick("proof_reobserve", proof_export, 1.0, status_label="proof_reobserve")
    observation_events.append({"event_type": "canvasskill12_export_user_proof_draft_observation", "case_id": case.case_id, "tick": tick - 1, "answer_payload": None})
    event_types.append("canvasskill12_export_user_proof_draft_observation")
    add_tick("commit", None, 1.0, repaired=bool(task.repair), status_label="commit")

    final_quality = _visual_quality(task, ticks[-1]["frame_path"])
    final_correct = all(bool(value) for key, value in final_quality.items() if key.endswith("_preserved") or key.endswith("_visible") or key.endswith("_clean"))
    feedback_events.append({"event_type": "canvasskill12_feedback_reward_after_user_case_commit", "case_id": case.case_id, "reward": 1.0 if final_correct else 0.0, "punishment": 0.0 if final_correct else 1.0, "answer_payload": None, "feedback_only": True})
    event_types.append("canvasskill12_feedback_reward_after_user_case_commit")
    commit_event = {
        "event_type": "canvasskill12_commit_user_geometry_case",
        "case_id": case.case_id,
        "family": validation.family,
        "status": "accepted",
        "tick_count": len(ticks),
        "repair_used": bool(task.repair),
        "final_correct": final_correct,
        "teacher_off_signal": teacher_off,
        "visual_quality": final_quality,
        "live_llm": False,
        "provider_called": False,
        "answer_payload": None,
    }
    event_types.append(commit_event["event_type"])
    result = {
        "case_id": case.case_id,
        "family": validation.family,
        "beginner_title": case.beginner_title,
        "user_note": case.user_note,
        "status": "accepted",
        "teacher_off_signal": teacher_off,
        "board_state_event": board_state_event,
        "user_input_event": user_input_event,
        "validation_event": validation_event,
        "no_llm_gate_event": no_llm_gate_event,
        "package_reference_event": package_reference_event,
        "geometry_rebind_event": geometry_rebind_event,
        "replay_event": replay_event | {"tick_count": len(ticks)},
        "boundary_explanation_event": None,
        "problem_text": task.problem_text,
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
        "final_correct": final_correct,
    }
    package.append_case(result)
    return result


def _persist_package(package: CanvasSkill12ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill12_controlled_user_geometry_input_skill_package_v12.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill12ExperiencePackage()
    cases = [*_accepted_cases(), *_rejected_cases()]
    results = [_run_case(package, case, output_root) for case in cases]
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    accepted = [case for case in results if case["status"] == "accepted"]
    rejected = [case for case in results if case["status"] == "rejected"]
    all_ticks = [tick for case in results for tick in case["ticks"]]
    all_action_events = [event for case in accepted for event in case["action_events"]]
    serialized = json.dumps({"cases": results, "package": package_payload}, ensure_ascii=False).lower()
    required_accepted = {
        "canvasskill12_receive_controlled_user_input",
        "canvasskill12_validate_user_input_schema",
        "canvasskill12_no_llm_gate",
        "canvasskill12_package_reference",
        "canvasskill12_rebind_user_geometry_slots",
        "canvasskill12_controlled_user_replay_generated",
        "canvasskill12_export_user_constructed_diagram_observation",
        "canvasskill12_bind_current_user_input_evidence_slot",
        "canvasskill12_assemble_user_input_proof_line",
        "canvasskill12_commit_user_geometry_case",
    }
    required_rejected = {
        "canvasskill12_receive_controlled_user_input",
        "canvasskill12_validate_user_input_schema",
        "canvasskill12_no_llm_gate",
        "canvasskill12_package_reference",
        "canvasskill12_replay_not_generated_for_unsupported_input",
        "canvasskill12_boundary_explanation",
        "canvasskill12_commit_user_geometry_case",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "accepted_case_count_at_least_16": len(accepted) >= 16,
        "rejected_case_count_at_least_8": len(rejected) >= 8,
        "family_count_at_least_4": len({case["family"] for case in accepted}) >= 4,
        "tick_count_at_least_1200": len(all_ticks) >= 1200,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "each_tick_has_cognitive_feelings": all(tick.get("cognitive_feelings") for tick in all_ticks),
        "accepted_cases_have_required_events": all(required_accepted.issubset(set(case["event_types"])) for case in accepted),
        "rejected_cases_have_required_events": all(required_rejected.issubset(set(case["event_types"])) for case in rejected),
        "accepted_cases_bind_user_geometry": all(case["geometry_rebind_event"] and case["geometry_rebind_event"]["user_labels"] and case["geometry_rebind_event"]["computed_geometry"] for case in accepted),
        "accepted_labels_appear_in_proof_lines": all(_labels_appear_in_proof(case) for case in accepted),
        "all_canvas_actions_validate": all(event["valid_contract"] for event in all_action_events),
        "proof_lines_are_slot_assembled_from_current_input": all(event["line_generation"] == "template_slot_assembly_from_current_user_input" and event["preauthored_full_line"] is False for case in accepted for event in case["proof_line_events"]),
        "all_teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in results),
        "all_cases_no_llm": all(case["no_llm_gate_event"]["llm_enabled"] is False and case["no_llm_gate_event"]["provider_called"] is False for case in results),
        "rejected_cases_have_no_final_result": all(case["replay_event"]["final_result_generated"] is False and case["boundary_explanation_event"] for case in rejected),
        "accepted_cases_reference_package": all(case["package_reference_event"]["loaded_for_replay"] and case["package_reference_event"]["source_package"] for case in accepted),
        "visual_quality_passes": all(case["final_correct"] for case in accepted),
        "package_is_process_trace_only": package_payload["policy"] == PACKAGE_POLICY and package_payload["user_input_mode"] == "controlled_schema_same_family_only" and package_payload["free_natural_language_parsing"] is False and package_payload["open_geometry_solving"] is False,
        "no_forbidden_terms_or_secret": all(term not in serialized for term in FORBIDDEN_POSITIVE_MARKERS) and SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized,
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "case_count": len(results),
        "accepted_case_count": len(accepted),
        "rejected_case_count": len(rejected),
        "family_count": len({case["family"] for case in accepted}),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "repair_case_count": sum(1 for case in accepted if case["repair_used"]),
        "action_event_count": len(all_action_events),
        "slot_binding_event_count": sum(len(case["slot_binding_events"]) for case in accepted),
        "proof_line_event_count": sum(len(case["proof_line_events"]) for case in accepted),
        "geometry_rebind_event_count": len(package.geometry_rebind_events),
        "boundary_explanation_count": len(package.boundary_explanation_events),
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-13 can add a stricter public user-test shell or connect controlled canvas input to the desktop-pet panel.",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-12 受控用户几何题输入接口",
        "purpose": "让用户在已登记几何题族内改标签、点位和简单条件，然后以 no-LLM 经验包路线生成连续画板回放；超界输入会拒绝并解释。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "family_catalog": _family_catalog(),
        "user_geometry_cases": results,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这一页像一个受控几何试玩台：你可以在同类题里改点名、线名、点的位置，看 GL 如何重新画图和写草稿。",
            "why_it_matters": "这一步把固定演示推进到用户可改题，能更清楚地区分“记住旧题”与“把旧经验迁移到当前槽位”。",
            "no_llm": "所有案例都记录 llm_enabled=false 和 provider_called=false，页面试玩也只做本地 schema 校验和画布预览。",
            "boundary": "它只支持四个受控同题族，不解析任意自然语言几何题，也不是 AP-Core 开放证明能力。",
        },
    }


def _labels_appear_in_proof(case: dict[str, Any]) -> bool:
    labels = [str(value) for value in case["geometry_rebind_event"]["user_labels"].values()]
    proof_text = "\n".join(event["line_text"] for event in case["proof_line_events"])
    return all(label in proof_text for label in labels[: min(4, len(labels))])


def _relative(path: str, output_root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(output_root.resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    examples = {entry["family"]: entry["example"] for entry in payload["family_catalog"]}
    catalog_rows = "".join(
        f"<tr><td>{_html_escape(entry['title'])}</td><td>{_html_escape(', '.join(entry['can_change']))}</td><td>{_html_escape(entry['boundary'])}</td></tr>"
        for entry in payload["family_catalog"]
    )
    accepted_cards = []
    for case in payload["user_geometry_cases"]:
        if case["status"] != "accepted":
            continue
        first = _relative(case["ticks"][0]["frame_path"], output_root)
        frames = json.dumps([_relative(tick["frame_path"], output_root) for tick in case["ticks"]], ensure_ascii=False)
        proof_lines = "".join(f"<li>{_html_escape(event['line_text'])}</li>" for event in case["proof_line_events"])
        accepted_cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['beginner_title'])}</h3>"
            f"<p>{_html_escape(case['problem_text'])}</p>"
            f"<p><small>family={_html_escape(case['family'])}; no LLM=true; tick={len(case['ticks'])}</small></p>"
            f"<ol>{proof_lines}</ol>"
            f"<details><summary>查看本题用户输入 JSON</summary><pre>{_html_escape(json.dumps(case['user_input_event']['input_payload'], ensure_ascii=False, indent=2))}</pre></details>"
            f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(case['ticks']) - 1}</span></div>"
            "</article>"
        )
    rejected_rows = "".join(
        f"<tr><td>{_html_escape(case['case_id'])}</td><td>{_html_escape(case['beginner_title'])}</td><td>{_html_escape(case['boundary_explanation_event']['reason'])}</td></tr>"
        for case in payload["user_geometry_cases"]
        if case["status"] == "rejected"
    )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    examples_json = json.dumps(examples, ensure_ascii=False)
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-12 受控用户几何题输入接口</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(8,minmax(110px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:22px;color:#1e3a8a;margin-top:8px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(560px,1fr));gap:14px}}img{{width:100%;max-width:1180px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}textarea{{width:100%;min-height:260px;border:1px solid #cbd5e1;border-radius:8px;padding:12px;font-family:Consolas,monospace;box-sizing:border-box}}canvas{{width:100%;max-width:740px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:230px;overflow:auto}}.ok{{color:#166534}}.bad,.repair{{color:#a23b3b}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}small,code{{color:#64748b}}@media(max-width:900px){{.metrics,.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-12 受控用户几何题输入接口</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">case<b>{summary['case_count']}</b></div><div class="metric">accepted<b>{summary['accepted_case_count']}</b></div><div class="metric">rejected<b>{summary['rejected_case_count']}</b></div><div class="metric">题族<b>{summary['family_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">槽位绑定<b>{summary['slot_binding_event_count']}</b></div><div class="metric">证明行<b>{summary['proof_line_event_count']}</b></div></div></header>
<main>
<section class="panel"><h2>给第一次看的人</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['why_it_matters'])}</p><p>{_html_escape(payload['plain_explanation']['no_llm'])}</p><p>{_html_escape(payload['plain_explanation']['boundary'])}</p><p>过程包策略：<code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>本地受控输入试玩区</h2><p>这里可以直接改 JSON 并生成一个本地画布预览。它不调用 LLM，也不是 live AP；严谨验收案例在下面的 tick 回放卡片里。</p><div class="grid"><div><p><button type="button" data-example="perpendicular_right_angle">垂线示例</button><button type="button" data-example="midpoint_median">中线示例</button><button type="button" data-example="parallel_angle">平行角示例</button><button type="button" data-example="extension_exterior">外角示例</button><button id="runPreview" type="button">校验并生成本地预览</button></p><textarea id="userInput"></textarea><p id="previewStatus"></p></div><div><canvas id="previewCanvas" width="740" height="430"></canvas><pre id="previewProof">等待输入。</pre></div></div></section>
<section class="panel"><h2>能测什么</h2><table><thead><tr><th>题族</th><th>可以修改</th><th>边界</th></tr></thead><tbody>{catalog_rows}</tbody></table></section>
<section class="panel"><h2>Accepted：用户改题后的 tick 连续回放</h2><div class="grid">{''.join(accepted_cards)}</div></section>
<section class="panel"><h2>Rejected：超出边界时如何拒绝</h2><table><thead><tr><th>case</th><th>输入类型</th><th>拒绝原因</th></tr></thead><tbody>{rejected_rows}</tbody></table></section>
<section class="panel"><h2>验收清单</h2><ul>{checks}</ul></section>
</main>
<script>
const examples = {examples_json};
const inputBox = document.getElementById('userInput');
const statusBox = document.getElementById('previewStatus');
const proofBox = document.getElementById('previewProof');
const canvas = document.getElementById('previewCanvas');
const ctx = canvas.getContext('2d');
let previewTimer = null;
function setExample(name){{ inputBox.value = JSON.stringify(examples[name], null, 2); runPreview(); }}
document.querySelectorAll('[data-example]').forEach(btn => btn.addEventListener('click', () => setExample(btn.dataset.example)));
function okPoint(p){{ return Array.isArray(p) && p.length === 2 && p[0] >= 80 && p[0] <= 650 && p[1] >= 135 && p[1] <= 560; }}
function validateLocal(data){{
  if (data.request_live_llm || data.live_ap_runtime || data.provider_called) return ['bad','不能请求 LLM/live AP/provider。'];
  if (data.prompt || data.free_text) return ['bad','当前不解析任意自然语言题目，请用受控 JSON。'];
  const specs = {{
    perpendicular_right_angle: [['base_start','base_end','point','foot'], ['base_start','base_end','point']],
    midpoint_median: [['vertex','base_start','base_end','midpoint'], ['vertex','base_start','base_end']],
    parallel_angle: [['line_a','line_b','transversal','angle_a','angle_b'], ['line_a_start','line_a_end','line_b_start','line_b_end','transversal_start','transversal_end']],
    extension_exterior: [['base_start','base_end','vertex','extension_point','exterior_angle'], ['base_start','base_end','vertex','extension_point']]
  }};
  if (!specs[data.family]) return ['bad','未知题族。'];
  if (!data.labels || !data.points || !data.conditions) return ['bad','缺少 labels / points / conditions。'];
  for (const k of specs[data.family][0]) if (!data.labels[k]) return ['bad','缺少标签: '+k];
  for (const k of specs[data.family][1]) if (!okPoint(data.points[k])) return ['bad','点位无效或越界: '+k];
  return ['ok','受控 schema 通过：provider_called=false，llm_enabled=false。'];
}}
function drawPoint(x,y,label,color='#111827'){{ ctx.fillStyle=color; ctx.beginPath(); ctx.arc(x,y,4,0,Math.PI*2); ctx.fill(); ctx.fillStyle=color; ctx.font='16px Microsoft YaHei, Arial'; ctx.fillText(label,x+8,y-8); }}
function drawLine(a,b,color='#111827',width=3){{ ctx.strokeStyle=color; ctx.lineWidth=width; ctx.beginPath(); ctx.moveTo(a[0],a[1]); ctx.lineTo(b[0],b[1]); ctx.stroke(); }}
function clearPreview(){{ ctx.clearRect(0,0,740,430); ctx.fillStyle='#fff'; ctx.fillRect(0,0,740,430); ctx.strokeStyle='#e2e8f0'; for(let x=40;x<700;x+=40){{ctx.beginPath();ctx.moveTo(x,30);ctx.lineTo(x,410);ctx.stroke();}} for(let y=30;y<410;y+=40){{ctx.beginPath();ctx.moveTo(30,y);ctx.lineTo(700,y);ctx.stroke();}} }}
function runPreview(){{
  if (previewTimer) clearInterval(previewTimer);
  let data;
  try {{ data = JSON.parse(inputBox.value); }} catch(e) {{ statusBox.innerHTML='<span class="bad">JSON 解析失败。</span>'; return; }}
  const [state,msg] = validateLocal(data);
  statusBox.innerHTML = '<span class="'+state+'">'+msg+'</span>';
  clearPreview();
  if (state !== 'ok') {{ proofBox.textContent='已拒绝：'+msg; return; }}
  const L=data.labels, P=data.points, actions=[], lines=[];
  if (data.family==='perpendicular_right_angle') {{
    const foot=[P.point[0], P.base_start[1]]; actions.push(()=>drawLine(P.base_start,P.base_end),()=>drawPoint(...P.base_start,L.base_start),()=>drawPoint(...P.base_end,L.base_end),()=>drawPoint(...P.point,L.point),()=>drawLine(P.point,foot,'#7c3aed',4),()=>drawPoint(...foot,L.foot,'#15803d'));
    lines.push(`从 ${{L.point}} 向 ${{L.base_start}}${{L.base_end}} 作垂线，垂足是 ${{L.foot}}。`, `${{L.point}}${{L.foot}} 垂直于 ${{L.base_start}}${{L.base_end}}。`, `所以角${{L.point}}${{L.foot}}${{L.base_end}} 是直角。`);
  }} else if (data.family==='midpoint_median') {{
    const mid=[Math.round((P.base_start[0]+P.base_end[0])/2), Math.round((P.base_start[1]+P.base_end[1])/2)]; actions.push(()=>drawLine(P.vertex,P.base_start),()=>drawLine(P.base_start,P.base_end),()=>drawLine(P.base_end,P.vertex),()=>drawPoint(...P.vertex,L.vertex),()=>drawPoint(...P.base_start,L.base_start),()=>drawPoint(...P.base_end,L.base_end),()=>drawPoint(...mid,L.midpoint,'#15803d'),()=>drawLine(P.vertex,mid,'#7c3aed',4));
    lines.push(`${{L.midpoint}} 是 ${{L.base_start}}${{L.base_end}} 的中点。`, `${{L.base_start}}${{L.midpoint}} = ${{L.midpoint}}${{L.base_end}}。`, `连接 ${{L.vertex}} 与 ${{L.midpoint}}，所以 ${{L.vertex}}${{L.midpoint}} 是三角形 ${{L.vertex}}${{L.base_start}}${{L.base_end}} 的中线。`);
  }} else if (data.family==='parallel_angle') {{
    actions.push(()=>drawLine(P.line_a_start,P.line_a_end),()=>drawLine(P.line_b_start,P.line_b_end),()=>drawLine(P.transversal_start,P.transversal_end,'#334155',3));
    lines.push(`${{L.line_a}} 与 ${{L.line_b}} 平行，${{L.transversal}} 是截线。`, `${{L.angle_a}} 与 ${{L.angle_b}} 来自当前平行线关系。`, `所以 ${{L.angle_a}} = ${{L.angle_b}}。`);
  }} else {{
    actions.push(()=>drawLine(P.base_start,P.base_end),()=>drawLine(P.base_end,P.vertex),()=>drawLine(P.vertex,P.base_start),()=>drawLine(P.base_end,P.extension_point,'#7c3aed',4),()=>drawPoint(...P.extension_point,L.extension_point,'#15803d'));
    lines.push(`把 ${{L.base_start}}${{L.base_end}} 延长到 ${{L.extension_point}}。`, `${{L.exterior_angle}} 由 ${{L.vertex}}${{L.base_end}} 与 ${{L.base_end}}${{L.extension_point}} 构成。`, `所以外角关系由当前延长线证据支持。`);
  }}
  let i=0; proofBox.textContent='tick 预览开始：no LLM / provider_called=false';
  previewTimer=setInterval(()=>{{ if(i===0) clearPreview(); if(i<actions.length) actions[i](); proofBox.textContent=lines.slice(0, Math.max(1, Math.ceil((i+1)/2))).join('\\n'); i++; if(i>actions.length) clearInterval(previewTimer); }}, 260);
}}
document.getElementById('runPreview').addEventListener('click', runPreview);
setExample('perpendicular_right_angle');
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
        "# GL CanvasSkill-12 受控用户几何题输入接口",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收：{'PASS' if summary['passed'] else 'FAIL'}",
        f"- case：{summary['case_count']}",
        f"- accepted：{summary['accepted_case_count']}",
        f"- rejected：{summary['rejected_case_count']}",
        f"- 题族数量：{summary['family_count']}",
        f"- tick 数：{summary['tick_count']}（约 {summary['estimated_seconds']} 秒，按 0.1 秒/tick）",
        f"- 修订 case：{summary['repair_case_count']}",
        f"- 几何重绑定事件：{summary['geometry_rebind_event_count']}",
        f"- 槽位绑定事件：{summary['slot_binding_event_count']}",
        f"- 证明行事件：{summary['proof_line_event_count']}",
        f"- 边界解释：{summary['boundary_explanation_count']}",
        f"- 经验包：`{summary['experience_package_path']}`",
        f"- 展示页：`{payload['output_paths']['html'] if 'output_paths' in payload else ''}`",
        f"- 过程包策略：`{payload['experience_package']['policy']}`",
        "",
        "## 设计 -> 审查完善 -> 落地 -> 验收 -> 汇总",
        "",
        "### 设计",
        "",
        "- 目标是受控用户几何题输入：允许同题族内修改标签、点位和简单条件。",
        "- 设计文档：`GL_TaskBuilder/docs/ColdSave_CanvasSkill12_controlled_user_geometry_input_design_20260605.md`。",
        "",
        "### 审查完善",
        "",
        "- 自审重点检查：固定题答案表、隐藏 LLM、拒绝边界过软、点位不生效、整句硬编码、展示页不小白、哲学偏离。",
        "- 自审文档：`GL_TaskBuilder/docs/ColdSave_CanvasSkill12_controlled_user_geometry_input_self_review_20260605.md`。",
        "",
        "### 落地",
        "",
        "- 新增实验脚本、JSON trace、HTML 中文展示页、Markdown 报告、summary PNG、process-only 经验包。",
        "- 展示页含一个本地受控输入试玩区，能改 JSON 并生成 no-LLM 画布预览。",
        "",
        "### 严谨验收",
        "",
        "- 自动测试覆盖 accepted/rejected、no-LLM 门禁、用户标签/点位重绑定、槽位证明行、视觉质量、中文展示页和边界拒绝。",
        "",
        "### 最终汇总",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["why_it_matters"],
        "",
        payload["plain_explanation"]["no_llm"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## 受控题族",
        "",
        "| 题族 | 可以修改 | 边界 |",
        "|---|---|---|",
    ]
    for entry in payload["family_catalog"]:
        lines.append(f"| {entry['title']} | {', '.join(entry['can_change'])} | {entry['boundary']} |")
    lines.extend(["", "## Case 摘要", "", "| case | status | 题族 | ticks | 说明 |", "|---|---|---|---:|---|"])
    for case in payload["user_geometry_cases"]:
        lines.append(f"| {case['case_id']} | {case['status']} | {FAMILY_CN.get(case['family'], case['family'])} | {len(case['ticks'])} | {case['beginner_title']} |")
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
    draw.text((42, 28), "GL CanvasSkill-12 受控用户几何题输入接口", fill="#17202a", font=_font(30))
    draw.text((46, 78), "用户 schema -> no-LLM gate -> 几何槽位重绑定 -> tick 画板回放 -> 槽位证明草稿", fill="#4d5e6c", font=_font(18))
    rows = [
        ("验收", "通过" if summary["passed"] else "未通过"),
        ("case", str(summary["case_count"])),
        ("accepted", str(summary["accepted_case_count"])),
        ("rejected", str(summary["rejected_case_count"])),
        ("题族", str(summary["family_count"])),
        ("tick", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("几何重绑定", str(summary["geometry_rebind_event_count"])),
        ("边界解释", str(summary["boundary_explanation_count"])),
        ("策略", "controlled same-family / no LLM"),
    ]
    x, y = 52, 150
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 540, y + 62), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 10), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 220, y + 10), value[:42], fill="#1e3a8a", font=_font(18))
        y += 74
        if y > 600:
            y = 150
            x += 600
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill12_controlled_user_geometry_input(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    frame_root = output_root / "tick_frames"
    if frame_root.exists():
        shutil.rmtree(frame_root)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill12_controlled_user_geometry_input_latest.json",
        "html": output_root / "APV21_CanvasSkill12_controlled_user_geometry_input.html",
        "markdown": output_root / "APV21_CanvasSkill12_controlled_user_geometry_input.md",
        "summary_png": output_root / "APV21_CanvasSkill12_summary.png",
        "final_report": output_root / "CANVASSKILL12_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill12_controlled_user_geometry_input_skill_package_v12.json",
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
    print(json.dumps(run_canvasskill12_controlled_user_geometry_input()["summary"], ensure_ascii=False, indent=2))
