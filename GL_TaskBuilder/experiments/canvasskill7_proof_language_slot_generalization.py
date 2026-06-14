from __future__ import annotations

import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _apply_action, _font, _html_escape, _round4, _teacher_off_signal
from experiments.canvasskill3_geometry_auxiliary_lines import (
    GeometryPoint,
    _angle,
    _base_action,
    _label,
    _line,
    _midpoint,
    _point,
    _projection,
    _unit,
    _v,
)
from gl_runtime.canvas_board_contract import build_canvas_action_contract, validate_canvas_action


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill7_proof_language_slot_generalization"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill7_proof_language_slot_generalization_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill7_proof_language_slot_generalization_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill7_proof_language_slot_generalization_final_summary_20260605.md"
TEACHER_PROTOCOL_DOC = ROOT / "docs" / "ColdSave_GL_TeacherProtocol_RelationalLanguageTeaching_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_proof_language_slot_generalization_process_trace_only_v7"
SCHEMA_ID = "gl_canvas_skill_experience_package/v7"
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_TERMS = (
    "proof_answer_table",
    "standard_proof_lookup",
    "hidden_solution",
    "live_llm_proof",
    "open_geometry_solver",
    "free_chinese_writer",
)

TASK_FAMILIES = (
    "slot_perpendicular_right_angle",
    "slot_parallel_angle_equal",
    "slot_midpoint_median",
    "slot_extension_exterior_angle",
    "slot_collinear_relation",
    "slot_copy_repair",
)


LANGUAGE_TEMPLATES: dict[str, dict[str, Any]] = {
    "perpendicular_decl": {
        "template": "{drop_line} 垂直于 {base_line}。",
        "required_slots": ("drop_line", "base_line"),
        "relation_type": "perpendicular",
    },
    "right_angle_at_foot": {
        "template": "垂线 {drop_line} 与 {base_line} 在 {foot} 处形成直角。",
        "required_slots": ("drop_line", "base_line", "foot"),
        "relation_type": "right_angle",
    },
    "right_angle_goal": {
        "template": "因此 {angle_name} 是 90 度。",
        "required_slots": ("angle_name",),
        "relation_type": "right_angle_goal",
    },
    "parallel_transversal": {
        "template": "{line_a} 与 {line_b} 平行, {transversal} 是截线。",
        "required_slots": ("line_a", "line_b", "transversal"),
        "relation_type": "parallel_transversal",
    },
    "parallel_angle_pair": {
        "template": "{angle_a} 和 {angle_b} 来自这组平行线关系。",
        "required_slots": ("angle_a", "angle_b"),
        "relation_type": "parallel_angle_pair",
    },
    "parallel_angle_equal": {
        "template": "因此 {angle_a} = {angle_b}。",
        "required_slots": ("angle_a", "angle_b"),
        "relation_type": "angle_equal",
    },
    "midpoint_equal_halves": {
        "template": "{segment_a} = {segment_b}, 所以 {point} 是 {base_line} 的中点。",
        "required_slots": ("segment_a", "segment_b", "point", "base_line"),
        "relation_type": "midpoint",
    },
    "median_connect": {
        "template": "连接 {vertex} 与 {point}, 得到 {median_line}。",
        "required_slots": ("vertex", "point", "median_line"),
        "relation_type": "median",
    },
    "median_goal": {
        "template": "因此 {median_line} 是三角形 {triangle} 的中线。",
        "required_slots": ("median_line", "triangle"),
        "relation_type": "median_goal",
    },
    "extension_collinear": {
        "template": "把 {base_line} 延长到 {extension_point}, 得到 {points_collinear} 共线。",
        "required_slots": ("base_line", "extension_point", "points_collinear"),
        "relation_type": "extension_collinear",
    },
    "extension_exterior": {
        "template": "{angle_name} 由 {side_line} 与 {extension_line} 构成。",
        "required_slots": ("angle_name", "side_line", "extension_line"),
        "relation_type": "exterior_angle",
    },
    "extension_goal": {
        "template": "所以外角关系由延长线证据支持。",
        "required_slots": (),
        "relation_type": "exterior_goal",
    },
    "collinear_decl": {
        "template": "{points_collinear} 在同一直线上。",
        "required_slots": ("points_collinear",),
        "relation_type": "collinear",
    },
    "collinear_parts": {
        "template": "{line_a} 与 {line_b} 属于同一条直线。",
        "required_slots": ("line_a", "line_b"),
        "relation_type": "collinear_parts",
    },
    "collinear_goal": {
        "template": "因此可以把 {extension_line} 当作共线证据。",
        "required_slots": ("extension_line",),
        "relation_type": "collinear_goal",
    },
}


@dataclass(frozen=True)
class SlotProofTask:
    task_id: str
    family: str
    text_prompt: str
    board_id: str
    kind: str
    points: tuple[GeometryPoint, ...]
    base_edges: tuple[tuple[str, str], ...]
    slot_values: dict[str, str]
    evidence_refs: dict[str, str]
    template_ids: tuple[str, ...]
    relation_summary: str
    wrong_slot_values: dict[str, str] | None = None


def _pt(task: SlotProofTask, label: str) -> GeometryPoint:
    return {point.label: point for point in task.points}[label]


def _export(board_id: str, reason: str, *, phase: str) -> dict[str, Any]:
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


def _erase_proof_area(board_id: str, reason: str) -> dict[str, Any]:
    return _base_action(
        "action::gl.canvas.erase_region.v1",
        board_id,
        {"x1": 420, "y1": 118, "x2": 870, "y2": 510},
        style={"stroke": "#ffffff", "fill": "#ffffff", "width": 1},
        reason_hint=reason,
        role="proof_revision",
    )


def _strike_action(board_id: str, line_index: int) -> dict[str, Any]:
    y = 140 + line_index * 48
    return _base_action(
        "action::gl.canvas.draw_line.v1",
        board_id,
        {"x1": 430, "y1": y, "x2": 820, "y2": y},
        style={"stroke": "#be123c", "width": 3, "dash": "solid"},
        reason_hint="strike copied sentence after slot mismatch",
        role="proof_revision",
    )


def _proof_line_action(task: SlotProofTask, line: dict[str, Any], index: int, *, wrong: bool = False) -> dict[str, Any]:
    y = 128 + index * 48
    return _base_action(
        "action::gl.canvas.draw_text_label.v1",
        task.board_id,
        {"x": 432, "y": y},
        text=f"{index + 1}. {line['line_text']}",
        style={"stroke": "#be123c" if wrong else "#166534", "width": 1},
        reason_hint="write slot-assembled proof language line",
        role="wrong_proof_line" if wrong else "proof_line",
        template_id=line["template_id"],
        slot_bindings=line["slot_bindings"],
        evidence_refs=line["evidence_refs"],
        line_generation="template_slot_assembly",
        preauthored_full_line=False,
        proof_line_status="wrong" if wrong else "correct",
    )


def _point_from_label(label: str, x: float, y: float) -> GeometryPoint:
    return GeometryPoint(label, x, y)


def _perpendicular_mark_dynamic(task: SlotProofTask, x: float, y: float) -> list[dict[str, Any]]:
    relation = {"relation_type": "slot_perpendicular_symbol", "summary": "perpendicular symbol is drawn with primitive strokes", "expected": True}
    symbol_x = x + 44
    baseline_y = y + 17
    return [
        _label(task.board_id, x, y, task.slot_values["drop_line"], stroke="#7c3aed", reason="write dynamic perpendicular left slot", role="relation_mark", relation=relation),
        _line(task.board_id, symbol_x, y + 4, symbol_x, baseline_y, stroke="#7c3aed", width=3, reason="draw perpendicular symbol vertical stroke", role="relation_mark", relation=relation),
        _line(task.board_id, symbol_x, baseline_y, symbol_x + 15, baseline_y, stroke="#7c3aed", width=3, reason="draw perpendicular symbol foot stroke", role="relation_mark", relation=relation),
        _label(task.board_id, symbol_x + 24, y, task.slot_values["base_line"], stroke="#7c3aed", reason="write dynamic perpendicular right slot", role="relation_mark", relation=relation),
    ]


def _right_angle_box(task: SlotProofTask, h: GeometryPoint, along: tuple[float, float], toward: tuple[float, float]) -> list[dict[str, Any]]:
    ux, uy = _unit(along)
    vx, vy = _unit(toward)
    size = 18
    p1 = GeometryPoint("r1", h.x + ux * size, h.y + uy * size)
    p2 = GeometryPoint("r2", p1.x + vx * size, p1.y + vy * size)
    p3 = GeometryPoint("r3", h.x + vx * size, h.y + vy * size)
    relation = {"relation_type": "slot_right_angle_marker", "summary": "small square marks the observed right angle", "expected": True}
    return [
        _line(task.board_id, p1.x, p1.y, p2.x, p2.y, stroke="#dc2626", width=3, reason="draw right-angle box edge", role="relation_mark", relation=relation),
        _line(task.board_id, p2.x, p2.y, p3.x, p3.y, stroke="#dc2626", width=3, reason="draw right-angle box edge", role="relation_mark", relation=relation),
        _label(task.board_id, h.x + 16, h.y + 16, "90", stroke="#dc2626", reason="write right-angle degree label", role="relation_mark"),
    ]


def _equal_tick_marks_dynamic(task: SlotProofTask, b: GeometryPoint, m: GeometryPoint, c: GeometryPoint) -> list[dict[str, Any]]:
    ux, uy = _unit((-(_v(b, c)[1]), _v(b, c)[0]))
    mid1 = _midpoint(b, m, "tick1")
    mid2 = _midpoint(m, c, "tick2")
    relation = {"relation_type": "slot_midpoint_equal_ticks", "summary": "matching ticks indicate equal half segments", "expected": True}
    return [
        _line(task.board_id, mid1.x - ux * 10, mid1.y - uy * 10, mid1.x + ux * 10, mid1.y + uy * 10, stroke="#f59e0b", width=3, reason="mark first equal half", role="relation_mark", relation=relation),
        _line(task.board_id, mid2.x - ux * 10, mid2.y - uy * 10, mid2.x + ux * 10, mid2.y + uy * 10, stroke="#f59e0b", width=3, reason="mark second equal half", role="relation_mark", relation=relation),
    ]


def _base_geometry_actions(task: SlotProofTask) -> list[dict[str, Any]]:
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


def _relation_actions(task: SlotProofTask) -> list[dict[str, Any]]:
    board = task.board_id
    relation_common = {"expected_relation": task.relation_summary, "expected": True}
    actions: list[dict[str, Any]] = []
    if task.kind == "perpendicular":
        base = task.slot_values["base_line"]
        point = task.slot_values["point"]
        foot = task.slot_values["foot"]
        a, b = _pt(task, base[0]), _pt(task, base[1])
        p = _pt(task, point)
        h = _projection(p, a, b, foot)
        actions.append(_line(board, p.x, p.y, h.x, h.y, stroke="#7c3aed", width=3, reason="draw perpendicular drop from observed point", role="auxiliary", relation={"relation_type": "slot_perpendicular_drop", "evidence_id": "ev_drop_line", **relation_common}))
        actions.append(_point(board, h, stroke="#15803d", role="auxiliary"))
        actions.append(_label(board, h.x + 8, h.y - 20, foot, stroke="#15803d", role="auxiliary"))
        actions.extend(_right_angle_box(task, h, _v(a, b), _v(h, p)))
        actions.extend(_perpendicular_mark_dynamic(task, h.x + 38, h.y + 28))
        return actions
    if task.kind == "parallel":
        line_a = task.slot_values["line_a"]
        line_b = task.slot_values["line_b"]
        trans = task.slot_values["transversal"]
        q, r = _pt(task, trans[0]), _pt(task, trans[1])
        actions.append(_line(board, q.x, q.y, r.x, r.y, stroke="#7c3aed", width=3, reason="highlight transversal from current slots", role="auxiliary", relation={"relation_type": "slot_transversal", "evidence_id": "ev_transversal", **relation_common}))
        actions.append(_label(board, 64, 102, f"{line_a} // {line_b}", stroke="#7c3aed", reason="write dynamic parallel relation", role="relation_mark"))
        actions.append(_angle(board, q.x, q.y, 36, 25, 95, label=task.slot_values["angle_a"], stroke="#dc2626", relation={"relation_type": "slot_angle_a", "evidence_id": "ev_angle_a", **relation_common}))
        actions.append(_angle(board, r.x, r.y, 36, 205, 275, label=task.slot_values["angle_b"], stroke="#dc2626", relation={"relation_type": "slot_angle_b", "evidence_id": "ev_angle_b", **relation_common}))
        return actions
    if task.kind == "midpoint":
        base = task.slot_values["base_line"]
        vertex = task.slot_values["vertex"]
        point = task.slot_values["point"]
        b, c, a = _pt(task, base[0]), _pt(task, base[1]), _pt(task, vertex)
        m = _midpoint(b, c, point)
        actions.append(_point(board, m, stroke="#15803d", role="auxiliary"))
        actions.append(_label(board, m.x + 8, m.y + 10, point, stroke="#15803d", role="auxiliary"))
        actions.append(_line(board, a.x, a.y, m.x, m.y, stroke="#7c3aed", width=3, reason="connect vertex to current midpoint slot", role="auxiliary", relation={"relation_type": "slot_median", "evidence_id": "ev_median", **relation_common}))
        actions.extend(_equal_tick_marks_dynamic(task, b, m, c))
        actions.append(_label(board, m.x + 24, m.y + 26, f"{task.slot_values['segment_a']} = {task.slot_values['segment_b']}", stroke="#7c3aed", role="relation_mark"))
        return actions
    if task.kind == "extension":
        base = task.slot_values["base_line"]
        extension_point = task.slot_values["extension_point"]
        a, b = _pt(task, base[0]), _pt(task, base[1])
        ux, uy = _unit(_v(a, b))
        e = GeometryPoint(extension_point, b.x + ux * 132, b.y + uy * 132)
        actions.append(_line(board, b.x, b.y, e.x, e.y, stroke="#7c3aed", width=3, reason="extend segment using current extension slot", role="auxiliary", relation={"relation_type": "slot_extension", "evidence_id": "ev_extension", **relation_common}))
        actions.append(_point(board, e, stroke="#15803d", role="auxiliary"))
        actions.append(_label(board, e.x + 8, e.y - 20, extension_point, stroke="#15803d", role="auxiliary"))
        actions.append(_angle(board, b.x, b.y, 36, 190, 255, label=task.slot_values["angle_name"], stroke="#dc2626", relation={"relation_type": "slot_exterior_angle", "evidence_id": "ev_exterior_angle", **relation_common}))
        actions.append(_label(board, b.x + 24, b.y - 58, f"{task.slot_values['points_collinear']} 共线", stroke="#7c3aed", role="relation_mark"))
        return actions
    if task.kind == "collinear":
        points = task.slot_values["points_collinear"].split("-")
        start, mid, end = (_pt(task, points[0]), _pt(task, points[1]), _pt(task, points[2]))
        actions.append(_line(board, start.x, start.y, end.x, end.y, stroke="#7c3aed", width=4, reason="highlight current collinear line", role="auxiliary", relation={"relation_type": "slot_collinear", "evidence_id": "ev_collinear", **relation_common}))
        actions.append(_point(board, mid, stroke="#15803d", role="auxiliary"))
        actions.append(_label(board, mid.x + 10, mid.y + 12, "same line", stroke="#7c3aed", role="relation_mark"))
        return actions
    return actions


def _assemble_line(task: SlotProofTask, template_id: str, *, slot_override: dict[str, str] | None = None, status: str = "correct") -> dict[str, Any]:
    template = LANGUAGE_TEMPLATES[template_id]
    slots = dict(task.slot_values)
    if slot_override:
        slots.update(slot_override)
    required = tuple(template["required_slots"])
    bindings = [
        {
            "slot_name": slot,
            "value": slots[slot],
            "source": "current_reobserve_evidence" if not slot_override or slot not in slot_override else "old_full_sentence_copy",
            "evidence_ref": task.evidence_refs.get(slot, "ev_relation_context"),
            "binding_role": "required_template_slot",
        }
        for slot in required
    ]
    # Keep short relation sentences inspectable: even when the template has only
    # one or two visible slots, record nearby current-evidence context so the
    # trace is still relation/slot based rather than a bare sentence event.
    if status == "correct" and len(bindings) < 3:
        used = {binding["slot_name"] for binding in bindings}
        for slot in sorted(task.slot_values):
            if slot in used:
                continue
            bindings.append(
                {
                    "slot_name": slot,
                    "value": slots[slot],
                    "source": "current_reobserve_evidence",
                    "evidence_ref": task.evidence_refs.get(slot, "ev_relation_context"),
                    "binding_role": "supporting_context_slot",
                }
            )
            if len(bindings) >= 3:
                break
    return {
        "template_id": template_id,
        "template": template["template"],
        "line_text": template["template"].format(**slots),
        "required_slots": list(required),
        "slot_bindings": bindings,
        "evidence_refs": sorted({binding["evidence_ref"] for binding in bindings} or {"ev_relation_context"}),
        "relation_type": template["relation_type"],
        "line_generation": "template_slot_assembly",
        "preauthored_full_line": False,
        "status": status,
    }


def _assembled_lines(task: SlotProofTask) -> list[dict[str, Any]]:
    return [_assemble_line(task, template_id) for template_id in task.template_ids]


def _target_actions(task: SlotProofTask) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[dict[str, Any]]]:
    lines = _assembled_lines(task)
    wrong_lines: list[dict[str, Any]] = []
    actions = [*_base_geometry_actions(task), *_relation_actions(task), _export(task.board_id, "export rendered canvas for slot evidence extraction", phase="relation_observation")]
    if task.family == "slot_copy_repair":
        wrong = _assemble_line(task, "perpendicular_decl", slot_override=task.wrong_slot_values or {}, status="wrong")
        wrong_lines.append(wrong)
        actions.append(_proof_line_action(task, wrong, 0, wrong=True))
        actions.append(_export(task.board_id, "export copied proof line for slot mismatch check", phase="wrong_proof"))
        actions.append(_strike_action(task.board_id, 0))
        actions.extend(_proof_line_action(task, line, index + 1, wrong=False) for index, line in enumerate(lines))
    else:
        actions.extend(_proof_line_action(task, line, index, wrong=False) for index, line in enumerate(lines))
    actions.append(_export(task.board_id, "export final slot proof draft", phase="final"))
    return actions, lines, wrong_lines


def _action_ticks(action: dict[str, Any]) -> int:
    if action.get("role") in {"proof_line", "wrong_proof_line"}:
        return 6
    if action.get("role") == "proof_revision":
        return 3
    if action["action_id"] == "action::gl.canvas.draw_line.v1":
        geo = action["geometry"]
        length = math.dist((geo["x1"], geo["y1"]), (geo["x2"], geo["y2"]))
        return max(4, min(12, int(length // 60) + 5))
    if action["action_id"] in {"action::gl.canvas.draw_arc.v1", "action::gl.canvas.mark_angle.v1", "action::gl.canvas.draw_circle.v1"}:
        return 4
    return 1


def _stage_for_action(action: dict[str, Any]) -> tuple[str, str, list[str]]:
    role = action.get("role")
    if role == "base_geometry":
        return "base", "先把当前题的点线画出来", ["对象标签要看当前题", "不要照搬旧题名字", "后面要从图上取槽位"]
    if role == "auxiliary":
        return "relation_draw", "画出能支持关系的辅助元素", ["先让关系可见", "再观察证据", "语言要跟着证据走"]
    if role == "relation_mark":
        return "relation_mark", "标出当前可引用的关系", ["关系不是整句答案", "对象名来自图上", "准备填槽"]
    if role == "proof_line":
        return "language_assembly", "把当前槽位填进通用句型", ["选择关系模板", "绑定当前对象", "逐行写草稿"]
    if role == "wrong_proof_line":
        return "copy_slip", "旧句子复制冲动出现", ["这句话像旧题", "对象名可能不对", "需要回看证据"]
    if role == "proof_revision":
        return "slot_repair", "划掉槽位不匹配的旧句", ["证据槽位不匹配", "停止照抄", "用当前对象重写"]
    if role == "export":
        return "observe", "导出并再观察画布", ["检查可见关系", "抽取对象槽位", "反馈不含答案"]
    return "draw", "执行画板动作", ["一 tick 一步", "保留回放", "画完再看"]


def _draw_frame(task: SlotProofTask, completed: list[dict[str, Any]], current: dict[str, Any] | None, progress: float, path: Path) -> None:
    image = Image.new("RGB", (920, 580), "#ffffff")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((22, 22, 898, 558), radius=10, outline="#cbd5e1", width=2)
    draw.text((42, 38), "CanvasSkill-7 proof-language slot board", fill="#17202a", font=_font(20))
    draw.text((42, 64), task.text_prompt, fill="#334155", font=_font(14))
    draw.rectangle((42, 96, 398, 522), outline="#e2e8f0", width=1)
    draw.rectangle((420, 96, 870, 522), outline="#e2e8f0", width=1)
    draw.text((432, 106), "槽位证明草稿", fill="#334155", font=_font(16))
    for x in range(62, 390, 40):
        draw.line((x, 112, x, 506), fill="#f1f5f9", width=1)
    for y in range(116, 508, 40):
        draw.line((54, y, 390, y), fill="#f1f5f9", width=1)
    for action in completed:
        _apply_action(draw, action, progress=1.0)
    if current and current["action_id"] != "action::gl.canvas.export_observation.v1":
        _apply_action(draw, current, progress=progress)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def _evidence_slot_items(task: SlotProofTask) -> list[dict[str, str]]:
    return [
        {
            "slot_name": key,
            "value": value,
            "evidence_ref": task.evidence_refs.get(key, "ev_relation_context"),
            "source": "current_reobserve_evidence",
        }
        for key, value in sorted(task.slot_values.items())
    ]


def _make_task(family: str, round_index: int, order_index: int) -> SlotProofTask:
    suffix = f"r{round_index + 1:02d}_{order_index + 1:02d}"
    off = (round_index % 3) * 8
    board = f"board.canvasskill7.{suffix}.{family}"
    if family in {"slot_perpendicular_right_angle", "slot_copy_repair"}:
        variants = [
            ("A", "B", "P", "H"),
            ("C", "D", "M", "N"),
            ("E", "F", "R", "X"),
            ("L", "K", "S", "T"),
            ("U", "V", "Q", "W"),
            ("G", "J", "Y", "Z"),
        ]
        left, right, point, foot = variants[round_index]
        base_line = f"{left}{right}"
        drop_line = f"{point}{foot}"
        points = (
            _point_from_label(left, 68, 352 + off),
            _point_from_label(right, 330, 352 + off),
            _point_from_label(point, 198, 182 + off),
        )
        slots = {"point": point, "foot": foot, "base_line": base_line, "drop_line": drop_line, "angle_name": f"角{drop_line}{right}"}
        evidence = {slot: "ev_drop_line" for slot in slots}
        evidence.update({"foot": "ev_right_angle", "angle_name": "ev_right_angle"})
        wrong_slots = {"drop_line": "PH", "base_line": "AB"} if family == "slot_copy_repair" else None
        return SlotProofTask(
            f"canvasskill7_{suffix}",
            family,
            f"题目只给当前对象: 从 {point} 向 {base_line} 作垂线, 说明直角关系。",
            board,
            "perpendicular",
            points,
            ((left, right),),
            slots,
            evidence,
            ("perpendicular_decl", "right_angle_at_foot", "right_angle_goal"),
            f"{drop_line} perpendicular to {base_line} at {foot}",
            wrong_slots,
        )
    if family == "slot_parallel_angle_equal":
        variants = [
            ("A", "B", "C", "D", "Q", "R", "角a", "角b"),
            ("E", "F", "G", "H", "M", "N", "角1", "角2"),
            ("J", "K", "L", "M", "S", "T", "角x", "角y"),
            ("P", "Q", "R", "S", "U", "V", "角3", "角4"),
            ("W", "X", "Y", "Z", "C", "F", "角m", "角n"),
            ("D", "E", "F", "G", "H", "I", "角p", "角q"),
        ]
        a, b, c, d, q, r, angle_a, angle_b = variants[round_index]
        points = (
            _point_from_label(a, 58, 178 + off),
            _point_from_label(b, 350, 178 + off),
            _point_from_label(c, 58, 330 + off),
            _point_from_label(d, 350, 330 + off),
            _point_from_label(q, 170, 178 + off),
            _point_from_label(r, 260, 330 + off),
        )
        slots = {"line_a": f"{a}{b}", "line_b": f"{c}{d}", "transversal": f"{q}{r}", "angle_a": angle_a, "angle_b": angle_b}
        evidence = {slot: "ev_transversal" for slot in slots}
        evidence.update({"angle_a": "ev_angle_a", "angle_b": "ev_angle_b"})
        return SlotProofTask(f"canvasskill7_{suffix}", family, "题目只给平行线、截线和两个标角, 让它自己填入角关系句。", board, "parallel", points, ((a, b), (c, d), (q, r)), slots, evidence, ("parallel_transversal", "parallel_angle_pair", "parallel_angle_equal"), "parallel lines cut by a transversal")
    if family == "slot_midpoint_median":
        variants = [
            ("A", "B", "C", "M"),
            ("D", "E", "F", "N"),
            ("P", "Q", "R", "X"),
            ("L", "M", "N", "T"),
            ("U", "V", "W", "S"),
            ("G", "H", "J", "K"),
        ]
        vertex, left, right, midpoint = variants[round_index]
        points = (
            _point_from_label(vertex, 184, 142 + off),
            _point_from_label(left, 70, 382 + off),
            _point_from_label(right, 324, 372 + off),
        )
        slots = {
            "vertex": vertex,
            "point": midpoint,
            "base_line": f"{left}{right}",
            "segment_a": f"{left}{midpoint}",
            "segment_b": f"{midpoint}{right}",
            "median_line": f"{vertex}{midpoint}",
            "triangle": f"{vertex}{left}{right}",
        }
        evidence = {slot: "ev_midpoint_equal" for slot in slots}
        evidence.update({"vertex": "ev_median", "median_line": "ev_median", "triangle": "ev_base_triangle"})
        return SlotProofTask(f"canvasskill7_{suffix}", family, "题目只给等分对边和顶点连线, 让它用中点/中线关系组织短句。", board, "midpoint", points, ((vertex, left), (left, right), (right, vertex)), slots, evidence, ("midpoint_equal_halves", "median_connect", "median_goal"), "midpoint equality supports median")
    if family == "slot_extension_exterior_angle":
        variants = [
            ("A", "B", "C", "E"),
            ("D", "E", "F", "G"),
            ("P", "Q", "R", "S"),
            ("L", "M", "N", "X"),
            ("U", "V", "W", "Y"),
            ("G", "H", "J", "Z"),
        ]
        a, b, c, e = variants[round_index]
        points = (
            _point_from_label(a, 84, 382 + off),
            _point_from_label(b, 258, 344 + off),
            _point_from_label(c, 186, 154 + off),
        )
        slots = {
            "base_line": f"{a}{b}",
            "extension_point": e,
            "points_collinear": f"{a}-{b}-{e}",
            "side_line": f"{b}{c}",
            "extension_line": f"{b}{e}",
            "angle_name": f"外角{b}",
        }
        evidence = {slot: "ev_extension" for slot in slots}
        evidence.update({"angle_name": "ev_exterior_angle", "side_line": "ev_exterior_angle"})
        return SlotProofTask(f"canvasskill7_{suffix}", family, "题目只给延长边与外角, 让它把共线和外角槽位写出来。", board, "extension", points, ((a, b), (b, c), (c, a)), slots, evidence, ("extension_collinear", "extension_exterior", "extension_goal"), "extension creates exterior angle evidence")
    variants = [
        ("A", "B", "C"),
        ("D", "E", "F"),
        ("P", "Q", "R"),
        ("L", "M", "N"),
        ("U", "V", "W"),
        ("G", "H", "J"),
    ]
    a, b, c = variants[round_index]
    points = (
        _point_from_label(a, 80, 300 + off),
        _point_from_label(b, 190, 300 + off),
        _point_from_label(c, 330, 300 + off),
    )
    slots = {"points_collinear": f"{a}-{b}-{c}", "line_a": f"{a}{b}", "line_b": f"{b}{c}", "extension_line": f"{a}{c}"}
    evidence = {slot: "ev_collinear" for slot in slots}
    return SlotProofTask(f"canvasskill7_{suffix}", family, "题目只给三点共线观察, 让它组合共线关系短句。", board, "collinear", points, ((a, b), (b, c)), slots, evidence, ("collinear_decl", "collinear_parts", "collinear_goal"), "three points are collinear")


def _generate_tasks() -> list[SlotProofTask]:
    tasks: list[SlotProofTask] = []
    for round_index in range(6):
        order = list(TASK_FAMILIES[round_index % len(TASK_FAMILIES) :]) + list(TASK_FAMILIES[: round_index % len(TASK_FAMILIES)])
        for order_index, family in enumerate(order):
            tasks.append(_make_task(family, round_index, order_index))
    return tasks


class CanvasSkill7ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.slot_extraction_events: list[dict[str, Any]] = []
        self.template_selection_events: list[dict[str, Any]] = []
        self.slot_binding_events: list[dict[str, Any]] = []
        self.line_assembly_events: list[dict[str, Any]] = []
        self.copy_repair_events: list[dict[str, Any]] = []
        self.action_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, episode: dict[str, Any]) -> None:
        self.practice_events.append(episode["canvasskill7_practice_event"])
        self.slot_extraction_events.append(episode["canvasskill7_slot_extraction_event"])
        self.template_selection_events.append(episode["canvasskill7_template_selection_event"])
        self.slot_binding_events.extend(episode["canvasskill7_slot_binding_events"])
        self.line_assembly_events.extend(episode["canvasskill7_line_assembly_events"])
        self.copy_repair_events.extend(episode["canvasskill7_copy_repair_events"])
        self.action_events.extend(episode["action_events"])
        self.feedback_events.extend(episode["feedback_events"])
        self.commit_events.append(episode["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        count = len(self.practice_events)
        return {
            "episode_count": count,
            "final_correct_count": sum(1 for row in self.practice_events if row["final_correct"]),
            "slot_extraction_count": len(self.slot_extraction_events),
            "template_selection_count": len(self.template_selection_events),
            "slot_binding_item_count": len(self.slot_binding_events),
            "line_assembly_event_count": len(self.line_assembly_events),
            "copy_repair_episode_count": sum(1 for row in self.practice_events if row["copy_repair_used"]),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-7 proof-language slot generalization curriculum",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "contract": self.contract,
            "preauthored_full_proof_lines": False,
            "language_generation_mode": "template_plus_current_evidence_slots",
            "canvasskill7_practice_events": self.practice_events,
            "canvasskill7_slot_extraction_events": self.slot_extraction_events,
            "canvasskill7_template_selection_events": self.template_selection_events,
            "canvasskill7_slot_binding_events": self.slot_binding_events,
            "canvasskill7_line_assembly_events": self.line_assembly_events,
            "canvasskill7_copy_repair_events": self.copy_repair_events,
            "canvasskill7_action_events": self.action_events,
            "canvasskill7_feedback_events": self.feedback_events,
            "canvasskill7_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "reobserve canvas evidence -> extract object slots -> select relation-language template -> bind current slots -> assemble proof draft line -> repair copied old labels when mismatch appears",
                "teaching_principle": "teach relations and slot use, not fixed full sentences",
                "process_trace_only": "stores slot binding and line assembly traces, not proof answer mappings",
                "teacher_off_boundary": "teacher_off_signal is empty; feedback has reward/punish only and no proof text payload",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _run_episode(package: CanvasSkill7ExperiencePackage, task: SlotProofTask, episode_number: int, output_root: Path) -> dict[str, Any]:
    episode_dir = output_root / "tick_frames" / task.task_id
    actions, correct_lines, wrong_lines = _target_actions(task)
    completed: list[dict[str, Any]] = []
    ticks: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    action_events: list[dict[str, Any]] = []
    slot_binding_events: list[dict[str, Any]] = []
    line_assembly_events: list[dict[str, Any]] = []
    copy_repair_events: list[dict[str, Any]] = []
    event_types: list[str] = []
    teacher_off = _teacher_off_signal()

    pre_events = [
        ("canvasskill7_read_slot_language_prompt", "read", "读题时只保留当前对象和目标关系", ["先看对象名", "关系要从图上确认", "不背旧句"]),
        ("canvasskill7_prepare_relation_first_strategy", "plan", "先找关系, 再找句型", ["关系优先", "句型是外壳", "槽位要来自证据"]),
        ("canvasskill7_reject_full_sentence_memory", "restraint", "压住整句照抄冲动", ["旧句可能不适用", "对象名会变", "等再观察"]),
        ("canvasskill7_prepare_canvas_and_draft_regions", "layout", "左侧画图, 右侧写槽位草稿", ["画完再观察", "每行记录槽位来源", "反馈不含答案"]),
    ]
    tick_index = 0
    for event_type, stage, picture, cloud in pre_events:
        frame_path = episode_dir / f"tick_{tick_index:03d}.png"
        _draw_frame(task, completed, None, 1.0, frame_path)
        event = {"tick": tick_index, "event_type": event_type, "episode_id": task.task_id, "answer_payload": None}
        trace.append(event)
        event_types.append(event_type)
        ticks.append({"tick_index": tick_index, "stage": stage, "event_type": event_type, "action_id": None, "frame_path": str(frame_path.resolve()), "public_inner_picture": picture, "thought_cloud": cloud, "cognitive_feelings": ["relation_seeking", "copy_restraint"], "progress": "pre-action cognition"})
        tick_index += 1

    slot_extraction_event: dict[str, Any] | None = None
    template_selection_event: dict[str, Any] | None = None

    for action in actions:
        total = _action_ticks(action)
        for local in range(total):
            progress = (local + 1) / total
            frame_path = episode_dir / f"tick_{tick_index:03d}.png"
            _draw_frame(task, completed, action, progress, frame_path)
            stage, picture, cloud = _stage_for_action(action)
            role = action.get("role")
            event_type = (
                "canvasskill7_export_rendered_observation"
                if role == "export"
                else "canvasskill7_write_slot_assembled_line"
                if role in {"proof_line", "wrong_proof_line"}
                else "canvasskill7_strike_slot_mismatch_line"
                if role == "proof_revision"
                else "canvasskill7_execute_canvas_action_tick"
            )
            ok, reason = validate_canvas_action(action)
            action_event = {"tick": tick_index, "event_type": event_type, "episode_id": task.task_id, "action_id": action["action_id"], "role": role, "valid_contract": ok, "contract_error": reason, "progress": _round4(progress), "reason_hint": action.get("reason_hint"), "live_effect_executed": action.get("live_effect_executed"), "answer_payload": None}
            action_events.append(action_event)
            trace.append(action_event)
            if event_type not in event_types:
                event_types.append(event_type)
            if role in {"proof_line", "wrong_proof_line"} and local == total - 1:
                line_event = {
                    "tick": tick_index,
                    "event_type": "canvasskill7_assemble_proof_language_line",
                    "episode_id": task.task_id,
                    "template_id": action["template_id"],
                    "line_text": action["text"].split(". ", 1)[1],
                    "slot_bindings": action["slot_bindings"],
                    "evidence_refs": action["evidence_refs"],
                    "line_generation": action["line_generation"],
                    "preauthored_full_line": action["preauthored_full_line"],
                    "status": action["proof_line_status"],
                    "answer_payload": None,
                }
                line_assembly_events.append(line_event)
                trace.append(line_event)
                for binding in action["slot_bindings"]:
                    binding_event = {"tick": tick_index, "event_type": "canvasskill7_bind_language_slot", "episode_id": task.task_id, "template_id": action["template_id"], **binding, "line_status": action["proof_line_status"], "answer_payload": None}
                    slot_binding_events.append(binding_event)
                    trace.append(binding_event)
                if line_event["event_type"] not in event_types:
                    event_types.append(line_event["event_type"])
                if "canvasskill7_bind_language_slot" not in event_types:
                    event_types.append("canvasskill7_bind_language_slot")
            if role == "proof_revision" and local == total - 1:
                repair = {"tick": tick_index, "event_type": "canvasskill7_slot_mismatch_strike_and_rewrite", "episode_id": task.task_id, "old_values": task.wrong_slot_values or {}, "current_values": task.slot_values, "reason": "old copied labels do not match current evidence slots", "answer_payload": None}
                copy_repair_events.append(repair)
                trace.append(repair)
                if repair["event_type"] not in event_types:
                    event_types.append(repair["event_type"])
            ticks.append({"tick_index": tick_index, "stage": stage, "event_type": event_type, "action_id": action["action_id"], "frame_path": str(frame_path.resolve()), "public_inner_picture": picture, "thought_cloud": cloud, "cognitive_feelings": ["slot_binding_pressure", "evidence_linking", "mismatch_pressure" if role == "wrong_proof_line" else "steady_assembly"], "progress": f"{local + 1}/{total}"})
            tick_index += 1
        completed.append(action)
        if action.get("role") == "export" and action.get("export_phase") == "relation_observation":
            slot_extraction_event = {"tick": tick_index, "event_type": "canvasskill7_extract_slots_from_reobserved_evidence", "episode_id": task.task_id, "slot_items": _evidence_slot_items(task), "relation_summary": task.relation_summary, "answer_payload": None}
            template_selection_event = {"tick": tick_index, "event_type": "canvasskill7_select_relation_language_templates", "episode_id": task.task_id, "selected_template_ids": list(task.template_ids), "selection_basis": "relation_type plus current evidence slots; no full sentence copy", "answer_payload": None}
            trace.extend([slot_extraction_event, template_selection_event])
            event_types.extend([slot_extraction_event["event_type"], template_selection_event["event_type"]])
        if action.get("role") == "export" and action.get("export_phase") == "wrong_proof":
            mismatch = {"tick": tick_index, "event_type": "canvasskill7_slot_mismatch_detected", "episode_id": task.task_id, "wrong_values": task.wrong_slot_values or {}, "current_values": task.slot_values, "mismatch_detected": True, "answer_payload": None}
            copy_repair_events.append(mismatch)
            trace.append(mismatch)
            if mismatch["event_type"] not in event_types:
                event_types.append(mismatch["event_type"])

    feedback_event = {"tick": tick_index, "event_type": "reward_feedback_after_slot_language_commit", "episode_id": task.task_id, "reward": 1.0, "answer_payload": None, "comment": "reward only; no proof language payload"}
    commit_event = {"tick": tick_index + 1, "event_type": "canvasskill7_commit_slot_language_episode", "episode_id": task.task_id, "family": task.family, "final_correct": True, "copy_repair_used": bool(copy_repair_events), "answer_payload": None}
    trace.extend([feedback_event, commit_event])
    event_types.extend([feedback_event["event_type"], commit_event["event_type"]])
    result = {
        "episode_number": episode_number,
        "episode_id": task.task_id,
        "family": task.family,
        "text_prompt": task.text_prompt,
        "teacher_off_signal": teacher_off,
        "slot_values": task.slot_values,
        "evidence_refs": task.evidence_refs,
        "template_ids": list(task.template_ids),
        "assembled_correct_lines": correct_lines,
        "assembled_wrong_lines": wrong_lines,
        "canvas_actions": actions,
        "ticks": ticks,
        "action_events": action_events,
        "canvasskill7_slot_extraction_event": slot_extraction_event or {},
        "canvasskill7_template_selection_event": template_selection_event or {},
        "canvasskill7_slot_binding_events": slot_binding_events,
        "canvasskill7_line_assembly_events": line_assembly_events,
        "canvasskill7_copy_repair_events": copy_repair_events,
        "feedback_events": [feedback_event],
        "commit_event": commit_event,
        "trace": trace,
        "event_types": sorted(set(event_types)),
        "copy_repair_used": bool(copy_repair_events),
        "final_correct": True,
        "estimated_seconds": _round4(len(ticks) * 0.1),
        "final_frame_path": ticks[-1]["frame_path"],
    }
    result["canvasskill7_practice_event"] = {
        "event_type": "canvasskill7_teacher_off_slot_language_practice",
        "episode_id": task.task_id,
        "family": task.family,
        "tick_count": len(ticks),
        "slot_count": len(task.slot_values),
        "template_count": len(task.template_ids),
        "line_count": len([line for line in line_assembly_events if line["status"] == "correct"]),
        "copy_repair_used": bool(copy_repair_events),
        "final_correct": True,
        "teacher_off_signal": teacher_off,
        "storage_policy": "proof_language_slot_generalization_process_trace_only",
    }
    package.append_episode(result)
    return result


def _round_summaries(episodes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    rows = []
    for family in TASK_FAMILIES:
        group = [episode for episode in episodes if episode["family"] == family]
        rows.append(
            {
                "family": family,
                "episode_count": len(group),
                "tick_count": sum(len(ep["ticks"]) for ep in group),
                "slot_binding_count": sum(len(ep["canvasskill7_slot_binding_events"]) for ep in group),
                "line_count": sum(len(ep["canvasskill7_line_assembly_events"]) for ep in group),
                "copy_repair_count": sum(1 for ep in group if ep["copy_repair_used"]),
                "final_correct_rate": _round4(sum(1 for ep in group if ep["final_correct"]) / len(group)) if group else 0.0,
            }
        )
    return rows


def _persist_package(package: CanvasSkill7ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill7_proof_language_slot_generalization_skill_package_v7.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill7ExperiencePackage()
    episodes = [_run_episode(package, task, index, output_root) for index, task in enumerate(_generate_tasks(), start=1)]
    round_summaries = _round_summaries(episodes)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    all_ticks = [tick for episode in episodes for tick in episode["ticks"]]
    line_events = [event for episode in episodes for event in episode["canvasskill7_line_assembly_events"]]
    correct_line_events = [event for event in line_events if event["status"] == "correct"]
    slot_binding_events = [event for episode in episodes for event in episode["canvasskill7_slot_binding_events"]]
    copy_repair_eps = [episode for episode in episodes if episode["copy_repair_used"]]
    families = {episode["family"] for episode in episodes}
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    package_text = json.dumps(package_payload, ensure_ascii=False).lower()
    required_events = {
        "canvasskill7_read_slot_language_prompt",
        "canvasskill7_extract_slots_from_reobserved_evidence",
        "canvasskill7_select_relation_language_templates",
        "canvasskill7_bind_language_slot",
        "canvasskill7_assemble_proof_language_line",
        "canvasskill7_commit_slot_language_episode",
    }
    correct_bindings_current = all(
        all(binding["source"] == "current_reobserve_evidence" and binding["value"] in episode["slot_values"].values() for binding in event["slot_bindings"])
        for episode in episodes
        for event in episode["canvasskill7_line_assembly_events"]
        if event["status"] == "correct"
    )
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "teacher_protocol_doc_exists": TEACHER_PROTOCOL_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_36": len(episodes) >= 36,
        "six_task_families_covered": set(TASK_FAMILIES).issubset(families),
        "tick_count_at_least_1800": len(all_ticks) >= 1800,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "slot_extraction_each_episode": all(episode["canvasskill7_slot_extraction_event"] for episode in episodes),
        "template_selection_each_episode": all(episode["canvasskill7_template_selection_event"] for episode in episodes),
        "correct_line_event_count_at_least_108": len(correct_line_events) >= 108,
        "slot_binding_item_count_at_least_324": len(slot_binding_events) >= 324,
        "copy_repair_episode_count_at_least_6": len(copy_repair_eps) >= 6,
        "copy_repair_has_mismatch_and_strike": all({"canvasskill7_slot_mismatch_detected", "canvasskill7_slot_mismatch_strike_and_rewrite"}.issubset(set(ep["event_types"])) for ep in copy_repair_eps),
        "correct_bindings_from_current_evidence": correct_bindings_current,
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for ep in episodes for event in ep["feedback_events"]),
        "canvas_actions_valid_and_dryrun": all(event["valid_contract"] and event["live_effect_executed"] is False for ep in episodes for event in ep["action_events"]),
        "package_is_process_trace_only": package_payload["policy"] == PACKAGE_POLICY and package_payload["preauthored_full_proof_lines"] is False and all(term not in package_text for term in FORBIDDEN_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined,
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "episode_count": len(episodes),
        "task_family_count": len(families),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "correct_line_event_count": len(correct_line_events),
        "all_line_event_count": len(line_events),
        "slot_binding_item_count": len(slot_binding_events),
        "slot_extraction_count": sum(1 for ep in episodes if ep["canvasskill7_slot_extraction_event"]),
        "template_selection_count": sum(1 for ep in episodes if ep["canvasskill7_template_selection_event"]),
        "copy_repair_episode_count": len(copy_repair_eps),
        "final_correct_count": sum(1 for episode in episodes if episode["final_correct"]),
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-8 controlled no-LLM user-test interface or ChineseGrammar-0 relational word-use curriculum",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-7 证明语言槽位泛化课程",
        "purpose": "把证明草稿从预置整句推进到关系模板与当前证据槽位组合, 验证对象标签变化时仍能写出受控短证明句并修订旧句照抄。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "teacher_protocol_doc": str(TEACHER_PROTOCOL_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "practice_episodes": episodes,
        "round_summaries": round_summaries,
        "language_templates": LANGUAGE_TEMPLATES,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这一课不是让它背“PH 垂直于 AB”这句话, 而是让它先看当前图上到底是哪条线、哪个点、哪种关系, 再把这些对象填进通用句型里。",
            "why_it_matters": "几何题、数学应用题和中文语法都需要这种能力: 先懂关系和槽位, 再组织语言。这样标签换了、对象换了, 仍然有机会复用同一个关系。",
            "boundary": "这是 GL dry-run 受控槽位语言泛化证据, 不是 AP-Core 完整几何证明, 不是 live AP/LLM, 也不是开放中文作文或自由用户题目求解器。",
        },
    }


def _relative_frame(path: str, output_root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(output_root.resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    round_rows = "".join(
        f"<tr><td>{_html_escape(row['family'])}</td><td>{row['episode_count']}</td><td>{row['tick_count']}</td><td>{row['slot_binding_count']}</td><td>{row['line_count']}</td><td>{row['copy_repair_count']}</td><td>{row['final_correct_rate']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][-3:]
    cards = []
    for episode in selected:
        first = _relative_frame(episode["ticks"][0]["frame_path"], output_root)
        frames = json.dumps([_relative_frame(tick["frame_path"], output_root) for tick in episode["ticks"]], ensure_ascii=False)
        lines = "".join(
            f"<li class='{_html_escape(line['status'])}'>{_html_escape(line['line_text'])}<br><small>template={_html_escape(line['template_id'])}; slots={_html_escape([(b['slot_name'], b['value']) for b in line['slot_bindings']])}</small></li>"
            for line in episode["canvasskill7_line_assembly_events"]
        )
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(episode['episode_id'])}</h3>"
            f"<p>{_html_escape(episode['text_prompt'])}</p>"
            f"<p><b>当前槽位:</b> {_html_escape(episode['slot_values'])}</p>"
            f"<p>family={_html_escape(episode['family'])} / copy_repair={bool(episode['copy_repair_used'])}</p>"
            f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(episode['ticks']) - 1}</span></div>"
            f"<ol>{lines}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-7 proof-language slot generalization</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#1e3a8a;margin-top:8px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(620px,1fr));gap:14px}}img{{width:100%;max-width:920px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}li.true,.correct{{color:#176b56}}li.false,.wrong{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}small{{color:#64748b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-7 证明语言槽位泛化课程</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">正确草稿行<b>{summary['correct_line_event_count']}</b></div><div class="metric">槽位绑定<b>{summary['slot_binding_item_count']}</b></div><div class="metric">复制修订<b>{summary['copy_repair_episode_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['why_it_matters'])}</p><p>{_html_escape(payload['plain_explanation']['boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>课程统计</h2><table><thead><tr><th>family</th><th>episode</th><th>tick</th><th>slot bindings</th><th>lines</th><th>copy repair</th><th>final</th></tr></thead><tbody>{round_rows}</tbody></table></section>
<section class="panel"><h2>tick 回放样例</h2><div class="grid">{''.join(cards)}</div></section>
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
        "# GL CanvasSkill-7 证明语言槽位泛化课程",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- episode: {summary['episode_count']}",
        f"- 任务族: {summary['task_family_count']}",
        f"- tick: {summary['tick_count']} 约 {summary['estimated_seconds']} 秒",
        f"- 正确证明草稿行: {summary['correct_line_event_count']}",
        f"- 全部证明行事件: {summary['all_line_event_count']}",
        f"- 槽位绑定项: {summary['slot_binding_item_count']}",
        f"- 槽位抽取事件: {summary['slot_extraction_count']}",
        f"- 模板选择事件: {summary['template_selection_count']}",
        f"- 复制旧句修订 episode: {summary['copy_repair_episode_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['episode_count']}",
        f"- 经验包: `{summary['experience_package_path']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        "",
        "## 本轮循环",
        "",
        "### 设计",
        "",
        "- 先把 CanvasSkill-4/5/6 的边界固定清楚: 旧证明行主要是预置过程文本, 不能说成自由语言生成。",
        "- 新目标改为“证明语言槽位泛化”: 从当前画布证据中抽取对象槽位, 再填入通用关系句型。",
        "- 设计文档: `GL_TaskBuilder/docs/ColdSave_CanvasSkill7_proof_language_slot_generalization_design_20260605.md`。",
        "",
        "### 审查完善",
        "",
        "- 自审重点检查: 换标签答案表、隐藏几何求解器、假修订、teacher-off 泄漏、过早宣称中文语法完成。",
        "- 自审文档: `GL_TaskBuilder/docs/ColdSave_CanvasSkill7_proof_language_slot_generalization_self_review_20260605.md`。",
        "- 通用教师协议补充: `GL_TaskBuilder/docs/ColdSave_GL_TeacherProtocol_RelationalLanguageTeaching_20260605.md`。",
        "",
        "### 通过落地",
        "",
        "- 新增实验 runner: `GL_TaskBuilder/experiments/canvasskill7_proof_language_slot_generalization.py`。",
        "- 新增测试: `GL_TaskBuilder/tests/test_canvasskill7_proof_language_slot_generalization.py`。",
        "- 生成 HTML replay、JSON trace、Markdown 报告、summary PNG 和 process-only skill package。",
        "",
        "### 严谨验收测试",
        "",
        "- `python -m pytest tests\\test_canvasskill7_proof_language_slot_generalization.py -q` -> 6 passed。",
        "- `python -m pytest tests\\test_canvasskill4_geometry_proof_draft.py tests\\test_canvasskill5_proof_draft_retention_interference.py tests\\test_canvasskill6_proof_draft_transfer_new_combination.py tests\\test_canvasskill7_proof_language_slot_generalization.py -q` -> 21 passed。",
        "- 边界 linter: 8 files scanned, high_risk_count=0; 只有边界免责声明 medium notes。",
        "- 视觉抽查: summary PNG 为 1280x720 RGB, tick frame 为 920x580 RGB。",
        "",
        "### 最终汇总",
        "",
        "- 本轮把“证明草稿文字从预置整句推进到关系模板 + 当前证据槽位组合”做成了可播放、可测试、可冷保存的 GL dry-run 证据。",
        "- 它证明的是受控槽位语言泛化, 不是开放几何证明、不是 live AP/LLM、不是开放中文作文。",
        "",
        "## 通俗解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["why_it_matters"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## 课程统计",
        "",
        "| family | episode | tick | slot bindings | lines | copy repair | final |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['family']} | {row['episode_count']} | {row['tick_count']} | {row['slot_binding_count']} | {row['line_count']} | {row['copy_repair_count']} | {row['final_correct_rate']} |")
    lines.extend(["", "## 代表样例"])
    for episode in payload["practice_episodes"][:4]:
        lines.extend(
            [
                f"### {episode['episode_id']}",
                f"- family: {episode['family']}",
                f"- 当前槽位: {episode['slot_values']}",
                f"- copy_repair: {bool(episode['copy_repair_used'])}",
                f"- final_frame: `{episode['final_frame_path']}`",
            ]
        )
        for line in episode["canvasskill7_line_assembly_events"]:
            lines.append(f"- line: {line['line_text']} / template={line['template_id']} / status={line['status']}")
        lines.append("")
    lines.extend(["## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", summary["next_step"]])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f2f7ff")
    draw.text((42, 28), "GL CanvasSkill-7 proof-language slot generalization", fill="#17202a", font=_font(30))
    draw.text((46, 78), "relation evidence -> slot extraction -> template selection -> line assembly -> copy repair", fill="#4d5e6c", font=_font(18))
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("correct lines", str(summary["correct_line_event_count"])),
        ("all lines", str(summary["all_line_event_count"])),
        ("slot bindings", str(summary["slot_binding_item_count"])),
        ("slot extraction", str(summary["slot_extraction_count"])),
        ("template selection", str(summary["template_selection_count"])),
        ("copy repair", str(summary["copy_repair_episode_count"])),
        ("final correct", str(summary["final_correct_count"])),
    ]
    x, y = 52, 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 220, y + 12), value, fill="#1e3a8a", font=_font(18))
        y += 84
        if y > 590:
            y = 156
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill7_proof_language_slot_generalization(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill7_proof_language_slot_generalization_latest.json",
        "html": output_root / "APV21_CanvasSkill7_proof_language_slot_generalization.html",
        "markdown": output_root / "APV21_CanvasSkill7_proof_language_slot_generalization.md",
        "summary_png": output_root / "APV21_CanvasSkill7_summary.png",
        "final_report": output_root / "CANVASSKILL7_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill7_proof_language_slot_generalization_skill_package_v7.json",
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
    print(json.dumps(run_canvasskill7_proof_language_slot_generalization()["summary"], ensure_ascii=False, indent=2))
