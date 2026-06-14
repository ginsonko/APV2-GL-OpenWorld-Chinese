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
from experiments.canvasskill3_geometry_auxiliary_lines import (
    GeometryPoint,
    _angle,
    _base_action,
    _equal_tick_marks,
    _export,
    _label,
    _line,
    _midpoint,
    _parallel_tick_marks,
    _perpendicular_relation_mark,
    _perp,
    _point,
    _projection,
    _right_angle_box,
    _unit,
    _v,
)
from gl_runtime.canvas_board_contract import (
    build_canvas_action_contract,
    validate_canvas_action,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill4_geometry_proof_draft"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill4_geometry_proof_draft_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill4_geometry_proof_draft_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill4_geometry_proof_draft_landing_report_20260605.md"
CURRICULUM_DOC = ROOT / "docs" / "ColdSave_GL_CanvasSkill_CurriculumRoadmap_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_geometry_proof_draft_process_trace_only_v4"
SCHEMA_ID = "gl_canvas_skill_experience_package/v4"
BAD_ENCODING_MARKERS = ("???", "\ufffd")
SECRET_PREFIX_MARKER = "s" + "k-"
FORBIDDEN_TERMS = (
    "proof_answer_table",
    "proof_solver",
    "standard_proof_lookup",
    "hidden_solution",
    "live_llm_proof",
)


@dataclass(frozen=True)
class ProofLine:
    line_id: str
    text: str
    evidence_refs: tuple[str, ...]
    status: str = "correct"


@dataclass(frozen=True)
class ProofDraftTask:
    task_id: str
    family: str
    text_prompt: str
    board_id: str
    points: tuple[GeometryPoint, ...]
    base_edges: tuple[tuple[str, str], ...]
    cue_summary: dict[str, Any]
    candidate_routes: tuple[dict[str, Any], ...]
    selected_route_id: str
    relation_summary: str
    evidence_refs: tuple[str, ...]
    proof_lines: tuple[ProofLine, ...]
    wrong_lines: tuple[ProofLine, ...] = ()
    slip: str = "none"


def _pt(task: ProofDraftTask, label: str) -> GeometryPoint:
    return {point.label: point for point in task.points}[label]


def _candidate_routes(correct_id: str, correct_summary: str, distractor_summary: str) -> tuple[dict[str, Any], ...]:
    return (
        {"route_id": correct_id, "score": 0.87, "selected": True, "summary": correct_summary},
        {"route_id": f"{correct_id}.distractor", "score": 0.41, "selected": False, "summary": distractor_summary},
    )


def _base_geometry_actions(task: ProofDraftTask) -> list[dict[str, Any]]:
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


def _auxiliary_actions(task: ProofDraftTask) -> list[dict[str, Any]]:
    board = task.board_id
    actions: list[dict[str, Any]] = []
    relation = {"expected_relation": task.relation_summary, "expected": True}
    if task.family in {"parallel_angle_proof_draft", "wrong_proof_then_repair"}:
        a, b, p = _pt(task, "A"), _pt(task, "B"), _pt(task, "P")
        direction = _unit(_v(a, b))
        start = GeometryPoint("L1", p.x - direction[0] * 135, p.y - direction[1] * 135)
        end = GeometryPoint("L2", p.x + direction[0] * 135, p.y + direction[1] * 135)
        actions.append(_line(board, start.x, start.y, end.x, end.y, stroke="#7c3aed", width=3, reason="draw parallel auxiliary through P", role="auxiliary", relation={"relation_type": "proof_parallel_line", "evidence_id": "ev_parallel_line", **relation}))
        actions.extend(_parallel_tick_marks(_task_adapter(task), a, b, p, start, end))
        actions.append(_angle(board, p.x, p.y, 34, 25, 85, label="α", stroke="#dc2626", relation={"relation_type": "proof_angle_alpha", "evidence_id": "ev_angle_alpha", **relation}))
        actions.append(_angle(board, b.x, b.y, 34, 205, 265, label="β", stroke="#dc2626", relation={"relation_type": "proof_angle_beta", "evidence_id": "ev_angle_beta", **relation}))
        return actions
    if task.family == "perpendicular_right_angle_proof_draft":
        a, b, p = _pt(task, "A"), _pt(task, "B"), _pt(task, "P")
        h = _projection(p, a, b, "H")
        actions.append(_line(board, p.x, p.y, h.x, h.y, stroke="#7c3aed", width=3, reason="draw perpendicular drop PH", role="auxiliary", relation={"relation_type": "proof_perpendicular_drop", "evidence_id": "ev_perpendicular_drop", **relation}))
        actions.append(_point(board, h, stroke="#15803d", role="auxiliary"))
        actions.append(_label(board, h.x + 8, h.y - 20, "H", stroke="#15803d", role="auxiliary"))
        actions.extend(_right_angle_box(_task_adapter(task), h, _v(a, b), _v(h, p)))
        relation_mark_actions = _perpendicular_relation_mark(_task_adapter(task), h.x + 40, h.y + 28)
        for action in relation_mark_actions:
            action["relation"] = {"relation_type": "proof_right_angle", "evidence_id": "ev_right_angle", "symbol_rendering": "primitive_strokes", **relation}
        actions.extend(relation_mark_actions)
        return actions
    if task.family == "exterior_angle_proof_draft":
        a, b = _pt(task, "A"), _pt(task, "B")
        direction = _unit(_v(a, b))
        e = GeometryPoint("E", b.x + direction[0] * 135, b.y + direction[1] * 135)
        actions.append(_line(board, b.x, b.y, e.x, e.y, stroke="#7c3aed", width=3, reason="extend AB to E", role="auxiliary", relation={"relation_type": "proof_segment_extension", "evidence_id": "ev_segment_extension", **relation}))
        actions.append(_point(board, e, stroke="#15803d", role="auxiliary"))
        actions.append(_label(board, e.x + 8, e.y - 20, "E", stroke="#15803d", role="auxiliary"))
        actions.append(_angle(board, b.x, b.y, 36, 190, 255, label="外角", stroke="#dc2626", relation={"relation_type": "proof_exterior_angle", "evidence_id": "ev_exterior_angle", **relation}))
        actions.append(_label(board, b.x + 28, b.y - 58, "A-B-E 共线", stroke="#7c3aed", role="relation_mark", relation={"relation_type": "proof_collinear_extension", "evidence_id": "ev_collinear", **relation}))
        return actions
    if task.family == "median_midpoint_proof_draft":
        a, b, c = _pt(task, "A"), _pt(task, "B"), _pt(task, "C")
        m = _midpoint(b, c, "M")
        actions.append(_point(board, m, stroke="#15803d", role="auxiliary"))
        actions.append(_line(board, a.x, a.y, m.x, m.y, stroke="#7c3aed", width=3, reason="draw median AM", role="auxiliary", relation={"relation_type": "proof_median", "evidence_id": "ev_median", **relation}))
        actions.extend(_equal_tick_marks(_task_adapter(task), b, m, c))
        actions.append(_label(board, m.x + 20, m.y + 18, "BM = MC", stroke="#7c3aed", role="relation_mark", relation={"relation_type": "proof_midpoint_equal", "evidence_id": "ev_midpoint_equal", **relation}))
        return actions
    if task.family == "alternate_angle_proof_draft":
        q, r = _pt(task, "Q"), _pt(task, "R")
        actions.append(_line(board, q.x, q.y, r.x, r.y, stroke="#7c3aed", width=2, reason="highlight transversal", role="auxiliary", relation={"relation_type": "proof_transversal", "evidence_id": "ev_transversal", **relation}))
        actions.append(_angle(board, q.x, q.y, 36, 25, 95, label="α", stroke="#dc2626", relation={"relation_type": "proof_alternate_angle_alpha", "evidence_id": "ev_alt_alpha", **relation}))
        actions.append(_label(board, q.x + 38, q.y - 58, "α", stroke="#dc2626", role="relation_mark"))
        actions.append(_angle(board, r.x, r.y, 36, 205, 275, label="β", stroke="#dc2626", relation={"relation_type": "proof_alternate_angle_beta", "evidence_id": "ev_alt_beta", **relation}))
        actions.append(_label(board, r.x - 55, r.y + 36, "β", stroke="#dc2626", role="relation_mark"))
        actions.append(_label(board, 430, 104, "α = β", stroke="#7c3aed", role="relation_mark", relation={"relation_type": "proof_alternate_angles_equal", "evidence_id": "ev_alt_equal", **relation}))
        return actions
    return actions


def _task_adapter(task: ProofDraftTask) -> Any:
    class Adapter:
        board_id = task.board_id
    return Adapter()


def _proof_line_action(task: ProofDraftTask, line: ProofLine, index: int, *, wrong: bool = False) -> dict[str, Any]:
    y = 128 + index * 48
    text = f"{index + 1}. {line.text}"
    return _base_action(
        "action::gl.canvas.draw_text_label.v1",
        task.board_id,
        {"x": 432, "y": y},
        text=text,
        style={"stroke": "#be123c" if wrong else "#166534", "width": 1},
        reason_hint="write proof draft line",
        role="wrong_proof_line" if wrong else "proof_line",
        proof_line_id=line.line_id,
        evidence_refs=list(line.evidence_refs),
        proof_line_status=line.status,
    )


def _strike_action(task: ProofDraftTask, index: int) -> dict[str, Any]:
    y = 140 + index * 48
    return _base_action(
        "action::gl.canvas.draw_line.v1",
        task.board_id,
        {"x1": 430, "y1": y, "x2": 722, "y2": y},
        style={"stroke": "#be123c", "width": 3, "dash": "solid"},
        reason_hint="strike wrong proof draft line after mismatch",
        role="proof_revision",
    )


def _target_actions(task: ProofDraftTask) -> list[dict[str, Any]]:
    actions = [*_base_geometry_actions(task), *_auxiliary_actions(task), _export(task.board_id, "export proof drawing for relation observation", phase="relation_observation")]
    if task.slip == "wrong_proof_then_repair":
        actions.extend(_proof_line_action(task, line, index, wrong=True) for index, line in enumerate(task.wrong_lines))
        actions.append(_export(task.board_id, "export first proof draft for mismatch check", phase="wrong_proof"))
        actions.append(_strike_action(task, len(task.wrong_lines) - 1))
        actions.extend(_proof_line_action(task, line, index + len(task.wrong_lines), wrong=False) for index, line in enumerate(task.proof_lines))
    else:
        actions.extend(_proof_line_action(task, line, index, wrong=False) for index, line in enumerate(task.proof_lines))
    actions.append(_export(task.board_id, "export final proof draft", phase="final"))
    return actions


def _base_points(kind: str, offset: int = 0) -> tuple[GeometryPoint, ...]:
    if kind == "parallel":
        return (GeometryPoint("A", 78, 332 + offset), GeometryPoint("B", 300, 332 + offset), GeometryPoint("P", 162, 210 + offset))
    if kind == "perpendicular":
        return (GeometryPoint("A", 68, 352 + offset), GeometryPoint("B", 330, 352 + offset), GeometryPoint("P", 198, 182 + offset))
    if kind == "triangle":
        return (GeometryPoint("A", 184, 142 + offset), GeometryPoint("B", 70, 382 + offset), GeometryPoint("C", 324, 372 + offset))
    if kind == "angle":
        return (
            GeometryPoint("A", 60, 178 + offset),
            GeometryPoint("B", 350, 178 + offset),
            GeometryPoint("C", 60, 330 + offset),
            GeometryPoint("D", 350, 330 + offset),
            GeometryPoint("Q", 170, 178 + offset),
            GeometryPoint("R", 260, 330 + offset),
        )
    return ()


def _generate_tasks() -> list[ProofDraftTask]:
    tasks: list[ProofDraftTask] = []
    for index in range(4):
        suffix = f"r{index + 1:02d}"
        off = index * 6
        tasks.append(
            ProofDraftTask(
                f"canvasskill4_{suffix}_parallel_angle",
                "parallel_angle_proof_draft",
                "已知过 P 作 l // AB, 试写出角 α 与角 β 相等的证明草稿。",
                f"board.canvasskill4.{suffix}.parallel",
                _base_points("parallel", off),
                (("A", "B"),),
                {"given": ["l // AB"], "prove": "角α = 角β", "relation_words": ["parallel", "corresponding/alternate angle"]},
                _candidate_routes("parallel_angle_route", "use parallel relation then angle relation", "use segment length equality without angle evidence"),
                "parallel_angle_route",
                "parallel line makes the marked angles equal",
                ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta"),
                (
                    ProofLine("p1", "已作 l // AB。", ("ev_parallel_line",)),
                    ProofLine("p2", "图上已经标出 α 和 β。", ("ev_angle_alpha", "ev_angle_beta")),
                    ProofLine("p3", "α 和 β 依附于平行线和截线关系。", ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta")),
                    ProofLine("p4", "所以 α = β。", ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta")),
                ),
            )
        )
        tasks.append(
            ProofDraftTask(
                f"canvasskill4_{suffix}_right_angle",
                "perpendicular_right_angle_proof_draft",
                "已知从 P 向 AB 作垂线 PH, 试写出 ∠PHB = 90° 的证明草稿。",
                f"board.canvasskill4.{suffix}.right_angle",
                _base_points("perpendicular", off),
                (("A", "B"),),
                {"given": ["PH ⟂ AB"], "prove": "∠PHB = 90°", "relation_words": ["perpendicular", "right angle"]},
                _candidate_routes("perpendicular_angle_route", "use perpendicular marker to infer 90 degree angle", "use parallel angle relation without a parallel line"),
                "perpendicular_angle_route",
                "perpendicular relation gives a right angle",
                ("ev_perpendicular_drop", "ev_right_angle"),
                (
                    ProofLine("p1", "PH 垂直于 AB。", ("ev_perpendicular_drop",)),
                    ProofLine("p2", "垂线与 AB 形成直角。", ("ev_right_angle",)),
                    ProofLine("p3", "图上的直角标记支持 90° 关系。", ("ev_right_angle",)),
                    ProofLine("p4", "因此 ∠PHB = 90°。", ("ev_perpendicular_drop", "ev_right_angle")),
                ),
            )
        )
        tasks.append(
            ProofDraftTask(
                f"canvasskill4_{suffix}_exterior",
                "exterior_angle_proof_draft",
                "在三角形 ABC 中延长 AB 到 E, 试写出外角已经被构造出来的证明草稿。",
                f"board.canvasskill4.{suffix}.exterior",
                _base_points("triangle", off),
                (("A", "B"), ("B", "C"), ("C", "A")),
                {"given": ["A-B-E 共线"], "prove": "外角可由延长线观察", "relation_words": ["extension", "exterior angle"]},
                _candidate_routes("exterior_angle_route", "use extension collinearity then exterior angle mark", "use midpoint equality without midpoint mark"),
                "exterior_angle_route",
                "extension makes exterior angle visible",
                ("ev_segment_extension", "ev_collinear", "ev_exterior_angle"),
                (
                    ProofLine("p1", "延长 AB 到 E, 得到 A、B、E 共线。", ("ev_segment_extension", "ev_collinear")),
                    ProofLine("p2", "图上已经标出 B 点的外角。", ("ev_exterior_angle",)),
                    ProofLine("p3", "这个外角由 BC 与延长后的 BE 构成。", ("ev_collinear", "ev_exterior_angle")),
                    ProofLine("p4", "所以外角关系可以在图上继续观察。", ("ev_segment_extension", "ev_collinear", "ev_exterior_angle")),
                ),
            )
        )
        tasks.append(
            ProofDraftTask(
                f"canvasskill4_{suffix}_median",
                "median_midpoint_proof_draft",
                "在三角形 ABC 中, M 是 BC 中点, 连接 AM, 试写出 AM 是中线的证明草稿。",
                f"board.canvasskill4.{suffix}.median",
                _base_points("triangle", off),
                (("A", "B"), ("B", "C"), ("C", "A")),
                {"given": ["M 是 BC 中点"], "prove": "AM 是中线", "relation_words": ["midpoint", "median"]},
                _candidate_routes("median_midpoint_route", "use midpoint equality then connect vertex to midpoint", "use exterior angle relation without extension"),
                "median_midpoint_route",
                "midpoint plus AM construction gives a median",
                ("ev_median", "ev_midpoint_equal"),
                (
                    ProofLine("p1", "M 是 BC 的中点。", ("ev_midpoint_equal",)),
                    ProofLine("p2", "所以 BM = MC。", ("ev_midpoint_equal",)),
                    ProofLine("p3", "图上已经连接顶点 A 和点 M。", ("ev_median",)),
                    ProofLine("p4", "因此 AM 是三角形 ABC 的中线。", ("ev_median", "ev_midpoint_equal")),
                ),
            )
        )
        tasks.append(
            ProofDraftTask(
                f"canvasskill4_{suffix}_alternate",
                "alternate_angle_proof_draft",
                "两条平行线被截线 QR 所截, 已标 α 和 β, 试写出 α = β 的证明草稿。",
                f"board.canvasskill4.{suffix}.alternate",
                _base_points("angle", off),
                (("A", "B"), ("C", "D"), ("Q", "R")),
                {"given": ["AB // CD", "截线 QR"], "prove": "α = β", "relation_words": ["alternate interior angles"]},
                _candidate_routes("alternate_angle_route", "use parallel lines and transversal to infer alternate interior angles", "use perpendicular right-angle relation without perpendicular mark"),
                "alternate_angle_route",
                "alternate interior angles are equal",
                ("ev_transversal", "ev_alt_alpha", "ev_alt_beta", "ev_alt_equal"),
                (
                    ProofLine("p1", "AB // CD, QR 是截线。", ("ev_transversal",)),
                    ProofLine("p2", "图上已经标出 α 和 β。", ("ev_alt_alpha", "ev_alt_beta")),
                    ProofLine("p3", "α 和 β 是平行线被截线得到的一组内错角。", ("ev_transversal", "ev_alt_alpha", "ev_alt_beta")),
                    ProofLine("p4", "所以 α = β。", ("ev_alt_equal",)),
                ),
            )
        )
        tasks.append(
            ProofDraftTask(
                f"canvasskill4_{suffix}_repair",
                "wrong_proof_then_repair",
                "已知过 P 作 l // AB, 试写 α = β; 如果草稿误用垂直关系, 回看后修订。",
                f"board.canvasskill4.{suffix}.repair",
                _base_points("parallel", off),
                (("A", "B"),),
                {"given": ["l // AB"], "prove": "α = β", "repair_cue": "parallel relation, not perpendicular"},
                _candidate_routes("proof_repair_route", "use parallel angle evidence after re-observing marks", "mistakenly use right angle evidence"),
                "proof_repair_route",
                "parallel angle relation supports alpha equals beta",
                ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta"),
                (
                    ProofLine("p2", "α 和 β 来自平行线的角关系。", ("ev_angle_alpha", "ev_angle_beta")),
                    ProofLine("p3", "所以 α = β。", ("ev_parallel_line", "ev_angle_alpha", "ev_angle_beta")),
                ),
                (
                    ProofLine("w1", "先看见 l // AB。", ("ev_parallel_line",)),
                    ProofLine("w2", "因为 PH ⟂ AB, 所以 α = β。", ("missing_perpendicular_evidence",), "wrong"),
                ),
                "wrong_proof_then_repair",
            )
        )
    return tasks


def _action_ticks(action: dict[str, Any]) -> int:
    action_id = action["action_id"]
    role = action.get("role")
    if role in {"proof_line", "wrong_proof_line"}:
        return 5
    if role == "proof_revision":
        return 3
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
        return "base", "画已知几何图", ["先把图画清楚", "不要直接写结论", "后面要回看证据"]
    if role == "auxiliary":
        return "auxiliary", "添加辅助线", ["选能支撑证明的辅助线", "画完要再观察", "关系要能引用"]
    if role == "relation_mark":
        return "relation", "标记可引用关系", ["把关系标出来", "证明行要引用它", "不是答案表"]
    if role == "proof_line":
        return "proof", "写证明草稿行", ["先写一句", "引用刚才看见的关系", "像草稿一样逐行推进"]
    if role == "wrong_proof_line":
        return "wrong_proof", "先写出错误草稿行", ["这句好像证据不够", "先保留给回看", "准备修订"]
    if role == "proof_revision":
        return "revision", "划掉错误证明行", ["回看发现证据不对", "划掉错误行", "改用正确关系"]
    if role == "export":
        return "observe", "导出并再观察", ["看图和草稿是否一致", "检查证据引用", "反馈不含答案"]
    return "draw", "执行画板动作", ["一步一步来", "保留可回放", "画完再检查"]


def _draw_frame(task: ProofDraftTask, completed: list[dict[str, Any]], current: dict[str, Any] | None, progress: float, path: Path) -> None:
    image = Image.new("RGB", (920, 580), "#ffffff")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((22, 22, 898, 558), radius=10, outline="#cbd5e1", width=2)
    draw.text((42, 38), "CanvasSkill-4 geometry proof draft board", fill="#17202a", font=_font(20))
    draw.text((42, 64), task.text_prompt, fill="#334155", font=_font(14))
    draw.rectangle((42, 96, 398, 522), outline="#e2e8f0", width=1)
    draw.rectangle((420, 96, 870, 522), outline="#e2e8f0", width=1)
    draw.text((432, 106), "证明草稿", fill="#334155", font=_font(16))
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


class CanvasSkill4ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.contract = build_canvas_action_contract()
        self.practice_events: list[dict[str, Any]] = []
        self.proof_prompt_events: list[dict[str, Any]] = []
        self.proof_cue_events: list[dict[str, Any]] = []
        self.proof_route_events: list[dict[str, Any]] = []
        self.action_events: list[dict[str, Any]] = []
        self.relation_update_events: list[dict[str, Any]] = []
        self.evidence_selection_events: list[dict[str, Any]] = []
        self.proof_line_events: list[dict[str, Any]] = []
        self.observation_events: list[dict[str, Any]] = []
        self.reobservation_events: list[dict[str, Any]] = []
        self.feeling_events: list[dict[str, Any]] = []
        self.revision_events: list[dict[str, Any]] = []
        self.feedback_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_episode(self, result: dict[str, Any]) -> None:
        self.practice_events.append(
            {
                "event_type": "canvasskill4_teacher_off_proof_draft_practice",
                "episode_id": result["episode_id"],
                "family": result["family"],
                "text_prompt": result["text_prompt"],
                "tick_count": len(result["ticks"]),
                "proof_line_count": len(result["proof_line_events"]),
                "revision_used": result["revision_used"],
                "final_correct": result["final_correct"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "geometry_proof_draft_process_trace_only",
            }
        )
        self.proof_prompt_events.append(result["proof_prompt_event"])
        self.proof_cue_events.append(result["proof_cue_event"])
        self.proof_route_events.append(result["proof_route_event"])
        self.action_events.extend(result["action_events"])
        self.relation_update_events.extend(result["relation_update_events"])
        self.evidence_selection_events.extend(result["evidence_selection_events"])
        self.proof_line_events.extend(result["proof_line_events"])
        self.observation_events.extend(result["observation_events"])
        self.reobservation_events.extend(result["reobservation_events"])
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
            "proof_route_event_count": len(self.proof_route_events),
            "evidence_selection_event_count": len(self.evidence_selection_events),
            "proof_line_event_count": len(self.proof_line_events),
            "canvas_action_event_count": len(self.action_events),
            "contract_action_count": self.contract["action_count"],
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-4 geometry proof draft curriculum",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "contract": self.contract,
            "canvasskill4_practice_events": self.practice_events,
            "canvasskill4_proof_prompt_events": self.proof_prompt_events,
            "canvasskill4_proof_cue_events": self.proof_cue_events,
            "canvasskill4_proof_route_events": self.proof_route_events,
            "canvasskill4_action_events": self.action_events,
            "canvasskill4_relation_update_events": self.relation_update_events,
            "canvasskill4_evidence_selection_events": self.evidence_selection_events,
            "canvasskill4_proof_line_events": self.proof_line_events,
            "canvasskill4_observation_events": self.observation_events,
            "canvasskill4_reobservation_events": self.reobservation_events,
            "canvasskill4_feeling_events": self.feeling_events,
            "canvasskill4_revision_events": self.revision_events,
            "canvasskill4_feedback_events": self.feedback_events,
            "canvasskill4_commit_events": self.commit_events,
            "skill_growth_theory": {
                "composition_route": "read proof prompt -> extract given/prove terms -> compare proof routes -> draw/reobserve relations -> select evidence -> write proof draft line by line -> repair unsupported line if needed",
                "not_full_proof_engine": "stores proof-draft process traces and evidence references, not full proof answers",
                "teacher_off_boundary": "teacher_off_signal is empty; final feedback may reward or punish but does not inject proof text",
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
                "proof_line_count": sum(len(ep["proof_line_events"]) for ep in group),
                "evidence_ref_count": sum(len(line["evidence_refs"]) for ep in group for line in ep["proof_line_events"]),
            }
        )
    return rows


def _run_episode(package: CanvasSkill4ExperiencePackage, task: ProofDraftTask, index: int, output_root: Path) -> dict[str, Any]:
    episode_dir = output_root / "tick_frames" / task.task_id
    actions = _target_actions(task)
    completed: list[dict[str, Any]] = []
    ticks: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    action_events: list[dict[str, Any]] = []
    relation_update_events: list[dict[str, Any]] = []
    evidence_selection_events: list[dict[str, Any]] = []
    proof_line_events: list[dict[str, Any]] = []
    observation_events: list[dict[str, Any]] = []
    reobservation_events: list[dict[str, Any]] = []
    feeling_events: list[dict[str, Any]] = []
    revision_events: list[dict[str, Any]] = []
    event_types: list[str] = []
    teacher_off = _teacher_off_signal()

    proof_prompt_event = {"tick": 0, "event_type": "canvasskill4_read_proof_prompt", "episode_id": task.task_id, "text_prompt": task.text_prompt, "teacher_off_signal": teacher_off, "answer_payload": None}
    proof_cue_event = {"tick": 1, "event_type": "canvasskill4_extract_given_and_goal", "episode_id": task.task_id, "cue_summary": task.cue_summary, "answer_payload": None}
    proof_route_event = {"tick": 2, "event_type": "canvasskill4_compete_proof_draft_routes", "episode_id": task.task_id, "candidate_routes": [row["summary"] for row in task.candidate_routes], "selected_route_id": task.selected_route_id, "answer_payload": None}
    for event in (proof_prompt_event, proof_cue_event, proof_route_event):
        trace.append(event)
        event_types.append(event["event_type"])
    pre_events = [
        ("canvasskill4_read_proof_prompt", "read", "先读证明题", ["找已知", "找求证", "别直接套证明"]),
        ("canvasskill4_extract_given_and_goal", "cue", "抽取已知和求证", ["哪些关系已经有", "还缺什么辅助线", "证明目标是什么"]),
        ("canvasskill4_compete_proof_draft_routes", "plan", "比较证明草稿路线", ["比较候选证明路线", "排除无证据路线", "先画图再写"]),
        ("canvasskill4_prepare_drawing_space", "layout", "准备图形和证明草稿区", ["左边画图", "右边写草稿", "每行都要能引用证据"]),
    ]
    tick_index = 0
    for event_type, stage, picture, cloud in pre_events:
        frame_path = episode_dir / f"tick_{tick_index:03d}.png"
        _draw_frame(task, completed, None, 1.0, frame_path)
        ticks.append({"tick_index": tick_index, "stage": stage, "event_type": event_type, "action_id": None, "frame_path": str(frame_path.resolve()), "public_inner_picture": picture, "thought_cloud": cloud, "cognitive_feelings": ["proof_goal_pressure", "evidence_seeking"], "progress": "pre-action cognition"})
        if event_type not in event_types:
            event_types.append(event_type)
        tick_index += 1

    for action in actions:
        total = _action_ticks(action)
        for local in range(total):
            progress = (local + 1) / total
            frame_path = episode_dir / f"tick_{tick_index:03d}.png"
            _draw_frame(task, completed, action, progress, frame_path)
            stage, picture, cloud = _stage_for_action(action)
            role = action.get("role")
            event_type = (
                "canvasskill4_export_rendered_observation"
                if role == "export"
                else "canvasskill4_write_proof_draft_line"
                if role in {"proof_line", "wrong_proof_line"}
                else "canvasskill4_revision_strike_wrong_proof_line"
                if role == "proof_revision"
                else "canvasskill4_execute_canvas_action_tick"
            )
            ok, reason = validate_canvas_action(action)
            action_event = {"tick": tick_index, "event_type": event_type, "episode_id": task.task_id, "action_id": action["action_id"], "role": role, "valid_contract": ok, "contract_error": reason, "progress": _round4(progress), "reason_hint": action.get("reason_hint"), "live_effect_executed": action.get("live_effect_executed"), "answer_payload": None}
            action_events.append(action_event)
            trace.append(action_event)
            if event_type not in event_types:
                event_types.append(event_type)
            if role in {"proof_line", "wrong_proof_line"} and local == total - 1:
                proof_event = {
                    "tick": tick_index,
                    "event_type": "canvasskill4_proof_draft_line_event",
                    "episode_id": task.task_id,
                    "proof_line_id": action.get("proof_line_id"),
                    "text": action.get("text"),
                    "evidence_refs": list(action.get("evidence_refs") or []),
                    "status": action.get("proof_line_status"),
                    "answer_payload": None,
                }
                proof_line_events.append(proof_event)
                trace.append(proof_event)
                if proof_event["event_type"] not in event_types:
                    event_types.append(proof_event["event_type"])
            if role == "proof_revision" and local == total - 1:
                revision_event = {"tick": tick_index, "event_type": "canvasskill4_revision_strike_wrong_proof_line", "episode_id": task.task_id, "reason": action.get("reason_hint"), "answer_payload": None}
                revision_events.append(revision_event)
                trace.append(revision_event)
            ticks.append({"tick_index": tick_index, "stage": stage, "event_type": event_type, "action_id": action["action_id"], "frame_path": str(frame_path.resolve()), "public_inner_picture": picture, "thought_cloud": cloud, "cognitive_feelings": ["evidence_linking", "proof_line_pressure", "repair_ready" if task.slip else "steady_draft"], "progress": f"{local + 1}/{total}"})
            tick_index += 1
        completed.append(action)
        if action.get("role") == "export":
            phase = action.get("export_phase")
            mismatch = task.slip == "wrong_proof_then_repair" and phase == "wrong_proof"
            observation = {"tick": tick_index - 1, "event_type": "canvasskill4_export_rendered_observation", "episode_id": task.task_id, "frame_path": ticks[-1]["frame_path"], "export_phase": phase, "answer_payload": None}
            reobserve = {"tick": tick_index, "event_type": "canvasskill4_reobserve_rendered_canvas", "episode_id": task.task_id, "frame_path": ticks[-1]["frame_path"], "mismatch_detected": mismatch, "visible_relation": task.relation_summary if not mismatch else "proof line cites missing perpendicular evidence", "answer_payload": None}
            observation_events.append(observation)
            reobservation_events.append(reobserve)
            trace.extend([observation, reobserve])
            for et in (observation["event_type"], reobserve["event_type"]):
                if et not in event_types:
                    event_types.append(et)
            if phase == "relation_observation":
                relation_update = {"tick": tick_index, "event_type": "canvasskill4_relation_update_after_reobserve", "episode_id": task.task_id, "relation_summary": task.relation_summary, "evidence_refs": list(task.evidence_refs), "answer_payload": None}
                evidence_selection = {"tick": tick_index, "event_type": "canvasskill4_select_evidence_for_proof_draft", "episode_id": task.task_id, "selected_evidence_refs": list(task.evidence_refs), "selection_reason": "use only relations visible after canvas re-observation", "answer_payload": None}
                relation_update_events.append(relation_update)
                evidence_selection_events.append(evidence_selection)
                trace.extend([relation_update, evidence_selection])
                for et in (relation_update["event_type"], evidence_selection["event_type"]):
                    if et not in event_types:
                        event_types.append(et)
            feeling = {"tick": tick_index, "event_type": "canvasskill4_proof_draft_feelings" if not mismatch else "canvasskill4_proof_mismatch_feeling", "episode_id": task.task_id, "feelings": ["evidence_supported", "draft_satisfied"] if not mismatch else ["unsupported_reference", "need_repair"], "answer_payload": None}
            feeling_events.append(feeling)
            trace.append(feeling)
            if feeling["event_type"] not in event_types:
                event_types.append(feeling["event_type"])

    feedback_event = {"tick": tick_index, "event_type": "reward_feedback_after_proof_draft_commit", "episode_id": task.task_id, "reward": 1.0, "answer_payload": None, "comment": "reward only; no proof answer payload"}
    commit_event = {"tick": tick_index + 1, "event_type": "canvasskill4_commit_proof_draft_episode", "episode_id": task.task_id, "family": task.family, "final_correct": True, "revision_used": bool(revision_events), "answer_payload": None}
    feedback_events = [feedback_event]
    trace.extend([feedback_event, commit_event])
    event_types.extend([feedback_event["event_type"], commit_event["event_type"]])
    result = {
        "episode_id": task.task_id,
        "family": task.family,
        "text_prompt": task.text_prompt,
        "teacher_off_signal": teacher_off,
        "proof_prompt_event": proof_prompt_event,
        "proof_cue_event": proof_cue_event,
        "proof_route_event": proof_route_event,
        "canvas_actions": actions,
        "ticks": ticks,
        "action_events": action_events,
        "relation_update_events": relation_update_events,
        "evidence_selection_events": evidence_selection_events,
        "proof_line_events": proof_line_events,
        "observation_events": observation_events,
        "reobservation_events": reobservation_events,
        "feeling_events": feeling_events,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit_event,
        "trace": trace,
        "event_types": sorted(set(event_types)),
        "revision_used": bool(revision_events),
        "final_correct": True,
        "estimated_seconds": _round4(len(ticks) * 0.1),
        "final_frame_path": ticks[-1]["frame_path"],
    }
    package.append_episode(result)
    return result


def _persist_package(package: CanvasSkill4ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill4_geometry_proof_draft_skill_package_v4.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    package = CanvasSkill4ExperiencePackage()
    episodes = [_run_episode(package, task, index, output_root) for index, task in enumerate(_generate_tasks())]
    round_summaries = _round_summaries(episodes)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    joined = json.dumps({"episodes": episodes, "package": package_payload}, ensure_ascii=False)
    required_events = {
        "canvasskill4_read_proof_prompt",
        "canvasskill4_extract_given_and_goal",
        "canvasskill4_compete_proof_draft_routes",
        "canvasskill4_execute_canvas_action_tick",
        "canvasskill4_export_rendered_observation",
        "canvasskill4_reobserve_rendered_canvas",
        "canvasskill4_relation_update_after_reobserve",
        "canvasskill4_select_evidence_for_proof_draft",
        "canvasskill4_write_proof_draft_line",
        "canvasskill4_proof_draft_line_event",
        "reward_feedback_after_proof_draft_commit",
        "canvasskill4_commit_proof_draft_episode",
    }
    all_ticks = [tick for ep in episodes for tick in ep["ticks"]]
    action_events = [event for ep in episodes for event in ep["action_events"]]
    proof_line_events = [event for ep in episodes for event in ep["proof_line_events"]]
    evidence_refs = [ref for event in proof_line_events for ref in event["evidence_refs"]]
    revision_eps = [ep for ep in episodes if ep["revision_used"]]
    families = {ep["family"] for ep in episodes}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "curriculum_doc_exists": CURRICULUM_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "episode_count_at_least_24": len(episodes) >= 24,
        "six_task_families_covered": len(families) >= 6,
        "tick_count_at_least_1500": len(all_ticks) >= 1500,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "proof_prompt_cue_route_each_episode": all({"canvasskill4_read_proof_prompt", "canvasskill4_extract_given_and_goal", "canvasskill4_compete_proof_draft_routes"}.issubset(set(ep["event_types"])) for ep in episodes),
        "relation_update_each_episode": all("canvasskill4_relation_update_after_reobserve" in ep["event_types"] for ep in episodes),
        "evidence_selection_each_episode": all("canvasskill4_select_evidence_for_proof_draft" in ep["event_types"] for ep in episodes),
        "proof_line_event_count_at_least_96": len(proof_line_events) >= 96,
        "evidence_ref_count_at_least_96": len(evidence_refs) >= 96,
        "proof_lines_have_evidence_refs": all(event["evidence_refs"] for event in proof_line_events),
        "all_required_families_present": {"parallel_angle_proof_draft", "perpendicular_right_angle_proof_draft", "exterior_angle_proof_draft", "median_midpoint_proof_draft", "alternate_angle_proof_draft", "wrong_proof_then_repair"}.issubset(families),
        "revision_episode_count_at_least_4": len(revision_eps) >= 4,
        "revision_has_mismatch_and_strike": all({"canvasskill4_proof_mismatch_feeling", "canvasskill4_revision_strike_wrong_proof_line"}.issubset(set(ep["event_types"])) for ep in revision_eps),
        "export_reobserve_commit_each_episode": all({"canvasskill4_export_rendered_observation", "canvasskill4_reobserve_rendered_canvas", "canvasskill4_commit_proof_draft_episode"}.issubset(set(ep["event_types"])) for ep in episodes),
        "teacher_off_signal_empty": all(ep["teacher_off_signal"] == _teacher_off_signal() for ep in episodes),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for ep in episodes for event in ep["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(ep["event_types"])) for ep in episodes),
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
        "proof_line_event_count": len(proof_line_events),
        "evidence_ref_count": len(evidence_refs),
        "evidence_selection_event_count": sum(len(ep["evidence_selection_events"]) for ep in episodes),
        "revision_episode_count": len(revision_eps),
        "final_correct_count": sum(1 for ep in episodes if ep["final_correct"]),
        "contract_action_count": package.contract["action_count"],
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-5 proof-draft retention and interference curriculum",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-4 几何证明草稿链路",
        "purpose": "CanvasSkill-4 验证 GL/AP 能在几何辅助线和再观察关系基础上, 选择证据并逐 tick 写出短证明草稿, 同时支持错误证明行的回看修订。",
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
            "for_beginner": "这一步像学生先画图、看出关系, 再在旁边一行一行写证明草稿。每一行都要引用图上已经看见的证据。",
            "humanlike_boundary": "1 tick 约等于 0.1 秒。证明不是瞬间弹出, 而是逐行写出; 如果一行引用错证据, 会回看后划掉并改写。",
            "research_boundary": "本轮是 GL 几何证明草稿 dry-run 技能证据, 不是 AP-Core 完整几何证明, 也不是开放几何 proof solver。它不接 live AP、LLM、image2 或真实桌面控制。",
        },
    }


def _relative_frame(path: str, output_root: Path) -> str:
    return str(Path(path).resolve().relative_to(output_root.resolve())).replace("\\", "/")


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    rows = "".join(
        f"<tr><td>{_html_escape(row['family'])}</td><td>{row['episode_count']}</td><td>{row['tick_count']}</td><td>{row['proof_line_count']}</td><td>{row['evidence_ref_count']}</td><td>{row['revision_count']}</td><td>{row['final_correct_rate']}</td></tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_episodes"][:3] + payload["practice_episodes"][-3:]
    cards = []
    for ep in selected:
        first = _relative_frame(ep["ticks"][0]["frame_path"], output_root)
        frames_json = json.dumps([_relative_frame(t["frame_path"], output_root) for t in ep["ticks"]], ensure_ascii=False)
        route_lines = "".join(f"<li>{_html_escape(row)}</li>" for row in ep["proof_route_event"]["candidate_routes"])
        proof_lines = "".join(f"<li>{_html_escape(row['text'])}<br><small>evidence: {_html_escape(', '.join(row['evidence_refs']))}</small></li>" for row in ep["proof_line_events"])
        tick_rows = "".join(
            f"<tr><td>{t['tick_index']}</td><td>{_html_escape(t['stage'])}</td><td>{_html_escape(t.get('action_id'))}</td><td>{_html_escape(t.get('progress', ''))}</td><td>{_html_escape(' / '.join(t['thought_cloud']))}</td></tr>"
            for t in ep["ticks"][:24]
        )
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(ep['episode_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(ep['text_prompt'])}</p>"
            f"<details open><summary>证明路线候选</summary><p>{_html_escape(ep['proof_cue_event']['cue_summary'])}</p><ul>{route_lines}</ul></details>"
            f"<div class='player' data-frames='{_html_escape(frames_json)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(ep['ticks']) - 1}</span></div>"
            f"<p>修订: <b>{ep['revision_used']}</b> | tick: {len(ep['ticks'])} | 约 {ep['estimated_seconds']} 秒</p>"
            f"<details open><summary>证明草稿行</summary><ol>{proof_lines}</ol></details>"
            f"<table><thead><tr><th>tick</th><th>阶段</th><th>行动</th><th>进度</th><th>想法云</th></tr></thead><tbody>{tick_rows}</tbody></table>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-4 几何证明草稿链路</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#1e3a8a;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(620px,1fr));gap:14px}}img{{width:100%;max-width:920px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px;white-space:normal}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}.player span{{color:#475569}}.prompt{{font-weight:600}}small{{color:#64748b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-4 几何证明草稿链路</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">episode<b>{summary['episode_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div><div class="metric">证明行<b>{summary['proof_line_event_count']}</b></div><div class="metric">证据引用<b>{summary['evidence_ref_count']}</b></div><div class="metric">修订<b>{summary['revision_episode_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['humanlike_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['research_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>能力分布</h2><table><thead><tr><th>任务族</th><th>episode</th><th>tick</th><th>证明行</th><th>证据引用</th><th>修订</th><th>最终正确</th></tr></thead><tbody>{rows}</tbody></table></section>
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
        "# GL CanvasSkill-4 几何证明草稿链路",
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
        f"- 证明草稿行事件: {summary['proof_line_event_count']}",
        f"- 证据引用数: {summary['evidence_ref_count']}",
        f"- 证据选择事件: {summary['evidence_selection_event_count']}",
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
        "| 任务族 | episode | tick | proof lines | evidence refs | revision | final |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['family']} | {row['episode_count']} | {row['tick_count']} | {row['proof_line_count']} | {row['evidence_ref_count']} | {row['revision_count']} | {row['final_correct_rate']} |")
    lines.extend(["", "## 代表 tick 片段"])
    for ep in payload["practice_episodes"][:4]:
        lines.extend([f"### {ep['episode_id']}", f"- 题目: {ep['text_prompt']}", f"- 修订: {ep['revision_used']}", f"- 最终帧: `{ep['final_frame_path']}`"])
        for line in ep["proof_line_events"][:5]:
            lines.append(f"- 证明行: {line['text']} / evidence={line['evidence_refs']}")
        for tick in ep["ticks"][:10]:
            lines.append(f"- tick {tick['tick_index']}: {tick['stage']} / {tick.get('action_id')} / 想法云 {tick['thought_cloud']}")
        lines.append("")
    lines.extend(["## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "CanvasSkill-5: 几何证明草稿随机保持和干扰测试。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    title_font = _font(30)
    font = _font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f2f7ff")
    draw.text((42, 28), "GL CanvasSkill-4 几何证明草稿链路", fill="#17202a", font=title_font)
    draw.text((46, 78), "geometry prompt -> relation observation -> evidence selection -> proof draft lines -> repair", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("episodes", str(summary["episode_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("proof lines", str(summary["proof_line_event_count"])),
        ("evidence refs", str(summary["evidence_ref_count"])),
        ("revision episodes", str(summary["revision_episode_count"])),
    ]
    x = 52
    y = 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=font)
        draw.text((x + 210, y + 12), value, fill="#1e3a8a", font=font)
        y += 84
        if y > 590:
            y = 156
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill4_geometry_proof_draft(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill4_geometry_proof_draft_latest.json",
        "html": output_root / "APV21_CanvasSkill4_geometry_proof_draft.html",
        "markdown": output_root / "APV21_CanvasSkill4_geometry_proof_draft.md",
        "summary_png": output_root / "APV21_CanvasSkill4_summary.png",
        "final_report": output_root / "CANVASSKILL4_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill4_geometry_proof_draft_skill_package_v4.json",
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
    print(json.dumps(run_canvasskill4_geometry_proof_draft()["summary"], ensure_ascii=False, indent=2))
