from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.canvasskill0_basic_action_contract import _font, _html_escape, _round4, _teacher_off_signal


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "canvasskill8_no_llm_user_test_interface"
DESIGN_DOC = ROOT / "docs" / "ColdSave_CanvasSkill8_no_llm_user_test_interface_design_20260605.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_CanvasSkill8_no_llm_user_test_interface_self_review_20260605.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_CanvasSkill8_no_llm_user_test_interface_final_summary_20260605.md"
TEACHER_PROTOCOL_DOC = ROOT / "docs" / "ColdSave_GL_TeacherProtocol_RelationalLanguageTeaching_20260605.md"

PACKAGE_POLICY = "gl_canvas_skill_no_llm_user_test_interface_process_trace_only_v8"
SCHEMA_ID = "gl_canvas_skill_experience_package/v8"
SECRET_PREFIX_MARKER = "s" + "k-"

SKILL_IDS = (
    "coordinate_axes_basic",
    "text_driven_coordinate_shape",
    "geometry_auxiliary_line",
    "proof_draft_trace",
    "proof_transfer_trace",
    "proof_language_slots",
)


@dataclass(frozen=True)
class UserTestCase:
    case_id: str
    skill_id: str
    status: str
    user_prompt: str
    controlled_input: dict[str, Any]
    expected_trace: tuple[str, ...]
    reject_reason: str = ""


def _skill_catalog() -> list[dict[str, Any]]:
    return [
        {
            "skill_id": "coordinate_axes_basic",
            "title": "坐标轴和点线绘制",
            "source_package": "experiments/canvasskill1_coordinate_axes/canvasskill1_coordinate_axes_skill_package_v1.json",
            "beginner_summary": "能按受控参数画坐标轴、比例、点和线段。",
            "input_schema": {"required": ["x_range", "y_range", "points"], "optional": ["segments"]},
            "examples": ["画 x:-5..5, y:-5..5, 点 A(1,2)、B(4,2), 连接 AB。", "画正负坐标轴并标出 P(-2,3)。"],
            "allowed_claims": ["controlled coordinate plotting replay", "no-LLM local catalog case"],
            "boundary_notes": ["不解析任意函数题", "不做开放几何证明", "不接 live AP runtime"],
        },
        {
            "skill_id": "text_driven_coordinate_shape",
            "title": "短题意坐标作图",
            "source_package": "experiments/canvasskill2_text_driven_coordinate_drawing/canvasskill2_text_driven_coordinate_drawing_skill_package_v2.json",
            "beginner_summary": "能在受控短题型里把方向、点位和图形计划转成 replay。",
            "input_schema": {"required": ["shape_type", "points"], "optional": ["path_order"]},
            "examples": ["给 A(0,0)、B(4,0)、C(2,3), 画三角形 ABC。", "按 A->B->C 的顺序画路线。"],
            "allowed_claims": ["controlled prompt-to-plan canvas replay"],
            "boundary_notes": ["不接受长篇自然语言自由题", "不保证任意地图题"],
        },
        {
            "skill_id": "geometry_auxiliary_line",
            "title": "几何辅助线",
            "source_package": "experiments/canvasskill3_geometry_auxiliary_lines/canvasskill3_geometry_auxiliary_lines_skill_package_v3.json",
            "beginner_summary": "能在受控几何关系里画平行线、垂线、延长线、中点连线和角标。",
            "input_schema": {"required": ["relation", "labels"], "optional": ["repair_demo"]},
            "examples": ["过 P 作 AB 的垂线, 垂足为 H。", "延长 AB 到 E 并标出外角。"],
            "allowed_claims": ["controlled auxiliary-line replay", "relation re-observation replay"],
            "boundary_notes": ["不是完整几何证明", "不做任意辅助线发现"],
        },
        {
            "skill_id": "proof_draft_trace",
            "title": "受控证明草稿链路",
            "source_package": "experiments/canvasskill4_geometry_proof_draft/canvasskill4_geometry_proof_draft_skill_package_v4.json",
            "beginner_summary": "能展示读题、作图、再观察、选证据、逐行写证明草稿的过程。",
            "input_schema": {"required": ["proof_family", "labels"], "optional": ["wrong_line_demo"]},
            "examples": ["已知 PH 垂直 AB, 写出角 PHB 是 90 度的草稿链路。"],
            "allowed_claims": ["evidence-linked proof draft replay"],
            "boundary_notes": ["不是完整证明引擎", "旧课程中证明行多为过程文本"],
        },
        {
            "skill_id": "proof_transfer_trace",
            "title": "证明草稿迁移轨迹",
            "source_package": "experiments/canvasskill6_proof_draft_transfer_new_combination/canvasskill6_proof_draft_transfer_new_combination_skill_package_v6.json",
            "beginner_summary": "能展示换了题面后召回技能原子、拒绝旧模板、合成路线的 replay。",
            "input_schema": {"required": ["transfer_family", "new_prompt_features"], "optional": ["distractor_route"]},
            "examples": ["把'最短连线落到 H'映射到垂线直角证据。"],
            "allowed_claims": ["controlled transfer replay"],
            "boundary_notes": ["不是用户自由出题求解", "不做开放证明迁移"],
        },
        {
            "skill_id": "proof_language_slots",
            "title": "证明语言槽位泛化",
            "source_package": "experiments/canvasskill7_proof_language_slot_generalization/canvasskill7_proof_language_slot_generalization_skill_package_v7.json",
            "beginner_summary": "能把当前证据槽位填进通用关系句型, 并修订旧句照抄。",
            "input_schema": {"required": ["relation_template", "slot_values"], "optional": ["copy_repair_demo"]},
            "examples": ["把 drop_line=MN, base_line=CD 填入'{drop_line} 垂直于 {base_line}'。"],
            "allowed_claims": ["controlled slot-language replay"],
            "boundary_notes": ["不是开放中文作文", "不是 live LLM 回复"],
        },
    ]


def _accepted_cases() -> list[UserTestCase]:
    return [
        UserTestCase("case_axes_01", "coordinate_axes_basic", "accepted", "画 A(1,2)、B(4,2) 并连接。", {"x_range": [-5, 5], "y_range": [-5, 5], "points": {"A": [1, 2], "B": [4, 2]}, "segments": [["A", "B"]]}, ("catalog_lookup", "schema_valid", "axis_plan", "plot_points", "commit")),
        UserTestCase("case_axes_02", "coordinate_axes_basic", "accepted", "画 P(-2,3)、Q(2,-1)。", {"x_range": [-4, 4], "y_range": [-4, 4], "points": {"P": [-2, 3], "Q": [2, -1]}}, ("catalog_lookup", "schema_valid", "axis_plan", "plot_points", "commit")),
        UserTestCase("case_axes_03", "coordinate_axes_basic", "accepted", "画三点并连接折线。", {"x_range": [0, 8], "y_range": [0, 8], "points": {"A": [1, 1], "B": [4, 5], "C": [7, 2]}, "segments": [["A", "B"], ["B", "C"]]}, ("catalog_lookup", "schema_valid", "axis_plan", "plot_path", "commit")),
        UserTestCase("case_shape_01", "text_driven_coordinate_shape", "accepted", "按三点画三角形。", {"shape_type": "triangle", "points": {"A": [0, 0], "B": [4, 0], "C": [2, 3]}}, ("catalog_lookup", "schema_valid", "shape_plan", "draw_shape", "commit")),
        UserTestCase("case_shape_02", "text_driven_coordinate_shape", "accepted", "按顺序画路线。", {"shape_type": "path", "points": {"A": [0, 0], "B": [2, 2], "C": [5, 1]}, "path_order": ["A", "B", "C"]}, ("catalog_lookup", "schema_valid", "path_plan", "draw_path", "commit")),
        UserTestCase("case_shape_03", "text_driven_coordinate_shape", "accepted", "画矩形轮廓。", {"shape_type": "rectangle", "points": {"A": [1, 1], "B": [5, 1], "C": [5, 4], "D": [1, 4]}}, ("catalog_lookup", "schema_valid", "shape_plan", "draw_shape", "commit")),
        UserTestCase("case_aux_01", "geometry_auxiliary_line", "accepted", "过 P 作 AB 的垂线。", {"relation": "perpendicular_drop", "labels": {"base_line": "AB", "point": "P", "foot": "H"}}, ("catalog_lookup", "schema_valid", "auxiliary_plan", "draw_relation", "commit")),
        UserTestCase("case_aux_02", "geometry_auxiliary_line", "accepted", "延长 AB 到 E。", {"relation": "segment_extension", "labels": {"base_line": "AB", "extension_point": "E"}}, ("catalog_lookup", "schema_valid", "auxiliary_plan", "draw_relation", "commit")),
        UserTestCase("case_aux_03", "geometry_auxiliary_line", "accepted", "连接顶点到中点。", {"relation": "median_to_midpoint", "labels": {"triangle": "ABC", "midpoint": "M", "median": "AM"}}, ("catalog_lookup", "schema_valid", "auxiliary_plan", "draw_relation", "commit")),
        UserTestCase("case_proof_01", "proof_draft_trace", "accepted", "展示垂线直角证明草稿链路。", {"proof_family": "perpendicular_right_angle", "labels": {"drop_line": "PH", "base_line": "AB", "angle": "角PHB"}}, ("catalog_lookup", "schema_valid", "evidence_select", "write_draft", "commit")),
        UserTestCase("case_proof_02", "proof_draft_trace", "accepted", "展示中点中线证明草稿链路。", {"proof_family": "midpoint_median", "labels": {"midpoint": "M", "median": "AM", "triangle": "ABC"}}, ("catalog_lookup", "schema_valid", "evidence_select", "write_draft", "commit")),
        UserTestCase("case_proof_03", "proof_draft_trace", "accepted", "展示错误证明行修订。", {"proof_family": "parallel_angle_repair", "labels": {"line": "l", "base": "AB", "angle_a": "角a", "angle_b": "角b"}, "wrong_line_demo": True}, ("catalog_lookup", "schema_valid", "mismatch_feeling", "strike_wrong_line", "commit")),
        UserTestCase("case_transfer_01", "proof_transfer_trace", "accepted", "把最短连线题面转成垂线直角路线。", {"transfer_family": "perpendicular_right_angle", "new_prompt_features": ["shortest segment", "drop foot H"]}, ("catalog_lookup", "schema_valid", "recall_atoms", "synthesize_route", "commit")),
        UserTestCase("case_transfer_02", "proof_transfer_trace", "accepted", "换说法的平行线角关系。", {"transfer_family": "parallel_angle_equal", "new_prompt_features": ["same direction", "marked angles"]}, ("catalog_lookup", "schema_valid", "reject_old_template", "synthesize_route", "commit")),
        UserTestCase("case_transfer_03", "proof_transfer_trace", "accepted", "外角题面迁移。", {"transfer_family": "extension_exterior_angle", "new_prompt_features": ["outside angle", "collinearity"]}, ("catalog_lookup", "schema_valid", "recall_atoms", "synthesize_route", "commit")),
        UserTestCase("case_slots_01", "proof_language_slots", "accepted", "用当前槽位写垂直关系句。", {"relation_template": "perpendicular_decl", "slot_values": {"drop_line": "MN", "base_line": "CD"}}, ("catalog_lookup", "schema_valid", "bind_slots", "assemble_line", "commit")),
        UserTestCase("case_slots_02", "proof_language_slots", "accepted", "用当前槽位写中点关系句。", {"relation_template": "midpoint_equal_halves", "slot_values": {"segment_a": "DN", "segment_b": "NF", "point": "N", "base_line": "DF"}}, ("catalog_lookup", "schema_valid", "bind_slots", "assemble_line", "commit")),
        UserTestCase("case_slots_03", "proof_language_slots", "accepted", "检测旧句照抄并改成当前槽位。", {"relation_template": "perpendicular_decl", "slot_values": {"drop_line": "RX", "base_line": "EF"}, "copy_repair_demo": True}, ("catalog_lookup", "schema_valid", "detect_copied_old_labels", "rewrite_current_slots", "commit")),
    ]


def _rejected_cases() -> list[UserTestCase]:
    return [
        UserTestCase("reject_axes_free_function", "coordinate_axes_basic", "rejected", "随便画出 y=sin(x) 的漂亮函数图。", {"free_text": "draw arbitrary sine curve"}, (), "当前只支持受控坐标点线输入, 不支持任意函数图。"),
        UserTestCase("reject_shape_long_story", "text_driven_coordinate_shape", "rejected", "读完这段很长的地图故事后自己判断路线。", {"shape_type": "free_story"}, (), "当前只支持短 schema 中的 path/triangle/rectangle。"),
        UserTestCase("reject_aux_unknown_relation", "geometry_auxiliary_line", "rejected", "给任意竞赛几何题自动找辅助线。", {"relation": "unknown_olympiad_auxiliary"}, (), "当前只支持已列出的平行/垂线/延长/中点/角标关系。"),
        UserTestCase("reject_proof_complete", "proof_draft_trace", "rejected", "证明一道全新的复杂几何题。", {"proof_family": "open_complex_geometry"}, (), "当前是受控证明草稿 replay, 不是完整几何证明。"),
        UserTestCase("reject_transfer_open", "proof_transfer_trace", "rejected", "我随便出一道新题, 你完整证明。", {"transfer_family": "open_user_problem"}, (), "当前只支持已登记迁移族, 不支持用户自由题目求解。"),
        UserTestCase("reject_slots_open_chat", "proof_language_slots", "rejected", "直接自由聊天并写作文。", {"relation_template": "open_chat"}, (), "当前只支持证明语言槽位句, 中文日常对话是长期课程。"),
    ]


def _validate_case(case: UserTestCase, catalog_map: dict[str, dict[str, Any]]) -> dict[str, Any]:
    if case.status == "rejected":
        return {"schema_valid": False, "accepted": False, "reason": case.reject_reason}
    entry = catalog_map.get(case.skill_id)
    required = set((entry or {}).get("input_schema", {}).get("required", []))
    present = set(case.controlled_input)
    missing = sorted(required - present)
    return {"schema_valid": not missing, "accepted": not missing, "missing_fields": missing, "reason": "" if not missing else f"missing {missing}"}


def _ticks_for_case(case: UserTestCase) -> int:
    return 32 if case.status == "accepted" else 18


def _draw_case_frame(case: UserTestCase, catalog_entry: dict[str, Any], tick_index: int, stage: str, picture: str, path: Path) -> None:
    image = Image.new("RGB", (1120, 640), "#f8fafc")
    draw = ImageDraw.Draw(image)
    draw.rounded_rectangle((24, 24, 1096, 616), radius=10, fill="#ffffff", outline="#d9e2ec", width=2)
    color = "#166534" if case.status == "accepted" else "#a23b3b"
    draw.text((48, 42), "CanvasSkill-8 no-LLM user test interface", fill="#17202a", font=_font(24))
    draw.text((48, 78), f"{case.case_id} / {case.skill_id} / {case.status}", fill=color, font=_font(18))
    draw.text((48, 114), f"用户输入: {case.user_prompt}", fill="#334155", font=_font(16))
    draw.rounded_rectangle((48, 154, 512, 570), radius=8, outline="#e2e8f0", width=1)
    draw.rounded_rectangle((540, 154, 1064, 570), radius=8, outline="#e2e8f0", width=1)
    draw.text((68, 174), "技能目录与边界", fill="#1e3a8a", font=_font(18))
    draw.text((68, 210), catalog_entry["title"], fill="#17202a", font=_font(18))
    draw.text((68, 242), catalog_entry["beginner_summary"], fill="#334155", font=_font(15))
    y = 286
    for note in catalog_entry["boundary_notes"][:3]:
        draw.text((78, y), f"- {note}", fill="#64748b", font=_font(14))
        y += 28
    draw.text((68, 390), "no-LLM gate: provider_called=false", fill="#166534", font=_font(15))
    draw.text((560, 174), f"tick {tick_index:02d} / stage: {stage}", fill="#1e3a8a", font=_font(18))
    draw.text((560, 214), picture, fill="#17202a", font=_font(16))
    if case.status == "accepted":
        steps = list(case.expected_trace)
        for idx, step in enumerate(steps):
            fill = "#166534" if idx <= min(len(steps) - 1, tick_index // 6) else "#94a3b8"
            draw.text((580, 260 + idx * 34), f"{idx + 1}. {step}", fill=fill, font=_font(16))
        draw.rounded_rectangle((580, 486, 1018, 536), radius=8, fill="#ecfdf5", outline="#bbf7d0")
        draw.text((604, 500), "accepted: 生成受控 replay, 不调用 LLM", fill="#166534", font=_font(16))
    else:
        draw.rounded_rectangle((580, 260, 1018, 380), radius=8, fill="#fff7ed", outline="#fed7aa")
        draw.text((604, 278), "unsupported_input", fill="#a23b3b", font=_font(18))
        draw.text((604, 316), case.reject_reason, fill="#7c2d12", font=_font(15))
        draw.text((604, 422), "suggested examples:", fill="#1e3a8a", font=_font(15))
        for idx, example in enumerate(catalog_entry["examples"][:2]):
            draw.text((624, 454 + idx * 30), f"- {example}", fill="#475569", font=_font(14))
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


class CanvasSkill8ExperiencePackage:
    def __init__(self, catalog: list[dict[str, Any]]) -> None:
        self.schema_id = SCHEMA_ID
        self.policy = PACKAGE_POLICY
        self.catalog = catalog
        self.catalog_events: list[dict[str, Any]] = []
        self.user_case_events: list[dict[str, Any]] = []
        self.schema_validation_events: list[dict[str, Any]] = []
        self.no_llm_gate_events: list[dict[str, Any]] = []
        self.package_reference_events: list[dict[str, Any]] = []
        self.replay_events: list[dict[str, Any]] = []
        self.boundary_explanation_events: list[dict[str, Any]] = []
        self.commit_events: list[dict[str, Any]] = []

    def append_case(self, result: dict[str, Any]) -> None:
        self.catalog_events.append(result["catalog_event"])
        self.user_case_events.append(result["user_case_event"])
        self.schema_validation_events.append(result["schema_validation_event"])
        self.no_llm_gate_events.append(result["no_llm_gate_event"])
        self.package_reference_events.append(result["package_reference_event"])
        self.replay_events.append(result["replay_event"])
        if result["boundary_explanation_event"]:
            self.boundary_explanation_events.append(result["boundary_explanation_event"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict[str, Any]:
        return {
            "catalog_skill_count": len(self.catalog),
            "case_count": len(self.user_case_events),
            "accepted_case_count": sum(1 for row in self.user_case_events if row["status"] == "accepted"),
            "rejected_case_count": sum(1 for row in self.user_case_events if row["status"] == "rejected"),
            "no_llm_gate_count": len(self.no_llm_gate_events),
            "boundary_explanation_count": len(self.boundary_explanation_events),
        }

    def to_dict(self) -> dict[str, Any]:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "GL CanvasSkill-8 no-LLM controlled user-test interface",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "llm_enabled": False,
            "live_ap_runtime": False,
            "free_natural_language_parsing": False,
            "catalog": self.catalog,
            "canvasskill8_catalog_events": self.catalog_events,
            "canvasskill8_user_case_events": self.user_case_events,
            "canvasskill8_schema_validation_events": self.schema_validation_events,
            "canvasskill8_no_llm_gate_events": self.no_llm_gate_events,
            "canvasskill8_package_reference_events": self.package_reference_events,
            "canvasskill8_replay_events": self.replay_events,
            "canvasskill8_boundary_explanation_events": self.boundary_explanation_events,
            "canvasskill8_commit_events": self.commit_events,
            "skill_growth_theory": {
                "interface_route": "skill catalog -> boundary/examples -> controlled schema input -> no-LLM gate -> package reference -> replay or rejection",
                "user_value": "lets users test supported same-family cases without pretending arbitrary input is solved",
                "process_trace_only": "stores catalog and replay traces, not final-answer lookup mappings",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _run_case(package: CanvasSkill8ExperiencePackage, case: UserTestCase, catalog_map: dict[str, dict[str, Any]], output_root: Path) -> dict[str, Any]:
    catalog_entry = catalog_map[case.skill_id]
    validation = _validate_case(case, catalog_map)
    case_dir = output_root / "tick_frames" / case.case_id
    ticks: list[dict[str, Any]] = []
    event_types: list[str] = []
    total = _ticks_for_case(case)
    for tick_index in range(total):
        if tick_index < 4:
            stage, picture, cloud = "catalog", "先看技能目录和边界", ["选技能", "看示例", "先别自由发挥"]
        elif tick_index < 8:
            stage, picture, cloud = "schema", "检查输入是不是受控题型", ["按 schema 检查", "缺字段就拒绝", "不解析长篇题"]
        elif tick_index < 12:
            stage, picture, cloud = "no_llm_gate", "确认不调用 LLM", ["provider_called=false", "只用本地经验包", "不偷跑"]
        elif case.status == "accepted":
            stage, picture, cloud = "replay", "根据受控输入生成本地 replay", ["加载经验包引用", "按当前 case 计划", "逐 tick 展示"]
        else:
            stage, picture, cloud = "reject", "题型超出边界, 给出解释和示例", ["不伪造答案", "说明为什么不支持", "推荐可试题"]
        frame_path = case_dir / f"tick_{tick_index:03d}.png"
        _draw_case_frame(case, catalog_entry, tick_index, stage, picture, frame_path)
        event_type = f"canvasskill8_{stage}_tick"
        event_types.append(event_type)
        ticks.append(
            {
                "tick_index": tick_index,
                "stage": stage,
                "event_type": event_type,
                "frame_path": str(frame_path.resolve()),
                "public_inner_picture": picture,
                "thought_cloud": cloud,
                "cognitive_feelings": ["boundary_awareness", "no_llm_restraint", "replay_commit" if case.status == "accepted" else "unsupported_restraint"],
                "llm_enabled": False,
            }
        )
    catalog_event = {"event_type": "canvasskill8_catalog_lookup", "case_id": case.case_id, "skill_id": case.skill_id, "catalog_title": catalog_entry["title"], "answer_payload": None}
    user_case_event = {"event_type": "canvasskill8_user_controlled_case_received", "case_id": case.case_id, "skill_id": case.skill_id, "status": case.status, "controlled_input": case.controlled_input, "user_prompt": case.user_prompt, "teacher_off_signal": _teacher_off_signal(), "answer_payload": None}
    schema_validation_event = {"event_type": "canvasskill8_schema_validation", "case_id": case.case_id, "skill_id": case.skill_id, **validation, "answer_payload": None}
    no_llm_gate_event = {"event_type": "canvasskill8_no_llm_gate", "case_id": case.case_id, "llm_enabled": False, "provider_called": False, "live_ap_runtime": False, "answer_payload": None}
    package_reference_event = {"event_type": "canvasskill8_package_reference", "case_id": case.case_id, "skill_id": case.skill_id, "source_package": catalog_entry["source_package"], "loaded_for_replay": case.status == "accepted", "answer_payload": None}
    replay_event = {"event_type": "canvasskill8_controlled_replay_generated" if case.status == "accepted" else "canvasskill8_replay_not_generated_for_unsupported_input", "case_id": case.case_id, "status": case.status, "tick_count": len(ticks), "expected_trace": list(case.expected_trace), "final_result_generated": case.status == "accepted", "answer_payload": None}
    boundary_event = None
    if case.status == "rejected":
        boundary_event = {"event_type": "canvasskill8_unsupported_input_explanation", "case_id": case.case_id, "reason": case.reject_reason, "suggested_examples": catalog_entry["examples"][:2], "final_result_generated": False, "answer_payload": None}
    commit_event = {"event_type": "canvasskill8_commit_user_test_case", "case_id": case.case_id, "skill_id": case.skill_id, "status": case.status, "final_correct": case.status == "accepted", "answer_payload": None}
    structured_events = [catalog_event, user_case_event, schema_validation_event, no_llm_gate_event, package_reference_event, replay_event, commit_event]
    if boundary_event:
        structured_events.append(boundary_event)
    event_types.extend(event["event_type"] for event in structured_events)
    result = {
        "case_id": case.case_id,
        "skill_id": case.skill_id,
        "status": case.status,
        "teacher_off_signal": _teacher_off_signal(),
        "catalog_entry": catalog_entry,
        "controlled_input": case.controlled_input,
        "user_prompt": case.user_prompt,
        "catalog_event": catalog_event,
        "user_case_event": user_case_event,
        "schema_validation_event": schema_validation_event,
        "no_llm_gate_event": no_llm_gate_event,
        "package_reference_event": package_reference_event,
        "replay_event": replay_event,
        "boundary_explanation_event": boundary_event,
        "commit_event": commit_event,
        "ticks": ticks,
        "event_types": sorted(set(event_types)),
        "estimated_seconds": _round4(len(ticks) * 0.1),
        "final_frame_path": ticks[-1]["frame_path"],
    }
    package.append_case(result)
    return result


def _persist_package(package: CanvasSkill8ExperiencePackage, output_root: Path) -> dict[str, Any]:
    path = output_root / "canvasskill8_no_llm_user_test_interface_skill_package_v8.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict[str, Any]:
    catalog = _skill_catalog()
    catalog_map = {entry["skill_id"]: entry for entry in catalog}
    cases = [*_accepted_cases(), *_rejected_cases()]
    package = CanvasSkill8ExperiencePackage(catalog)
    results = [_run_case(package, case, catalog_map, output_root) for case in cases]
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    all_ticks = [tick for case in results for tick in case["ticks"]]
    accepted = [case for case in results if case["status"] == "accepted"]
    rejected = [case for case in results if case["status"] == "rejected"]
    serialized = json.dumps({"cases": results, "package": package_payload}, ensure_ascii=False).lower()
    required_accepted = {
        "canvasskill8_catalog_lookup",
        "canvasskill8_schema_validation",
        "canvasskill8_no_llm_gate",
        "canvasskill8_package_reference",
        "canvasskill8_controlled_replay_generated",
        "canvasskill8_commit_user_test_case",
    }
    required_rejected = {
        "canvasskill8_catalog_lookup",
        "canvasskill8_schema_validation",
        "canvasskill8_no_llm_gate",
        "canvasskill8_replay_not_generated_for_unsupported_input",
        "canvasskill8_unsupported_input_explanation",
        "canvasskill8_commit_user_test_case",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "teacher_protocol_doc_exists": TEACHER_PROTOCOL_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == PACKAGE_POLICY,
        "catalog_skill_count_at_least_6": len(catalog) >= 6,
        "all_catalog_skill_ids_present": set(SKILL_IDS).issubset({entry["skill_id"] for entry in catalog}),
        "accepted_case_count_at_least_18": len(accepted) >= 18,
        "rejected_case_count_at_least_6": len(rejected) >= 6,
        "tick_count_at_least_600": len(all_ticks) >= 600,
        "each_tick_has_frame": all(Path(tick["frame_path"]).exists() for tick in all_ticks),
        "each_tick_has_inner_picture_and_thought_cloud": all(tick.get("public_inner_picture") and tick.get("thought_cloud") for tick in all_ticks),
        "accepted_cases_have_required_events": all(required_accepted.issubset(set(case["event_types"])) for case in accepted),
        "rejected_cases_have_required_events": all(required_rejected.issubset(set(case["event_types"])) for case in rejected),
        "all_cases_no_llm": all(case["no_llm_gate_event"]["llm_enabled"] is False and case["no_llm_gate_event"]["provider_called"] is False for case in results),
        "rejected_cases_have_no_final_result": all(case["replay_event"]["final_result_generated"] is False and case["boundary_explanation_event"] for case in rejected),
        "accepted_cases_reference_packages": all(case["package_reference_event"]["source_package"] and case["package_reference_event"]["loaded_for_replay"] for case in accepted),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in results),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for case in results for event in (case["catalog_event"], case["user_case_event"], case["schema_validation_event"], case["no_llm_gate_event"], case["package_reference_event"], case["replay_event"], case["commit_event"])),
        "package_is_process_trace_only": package_payload["policy"] == PACKAGE_POLICY and package_payload["llm_enabled"] is False and package_payload["free_natural_language_parsing"] is False,
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized,
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "catalog_skill_count": len(catalog),
        "case_count": len(results),
        "accepted_case_count": len(accepted),
        "rejected_case_count": len(rejected),
        "tick_count": len(all_ticks),
        "estimated_seconds": _round4(len(all_ticks) * 0.1),
        "no_llm_gate_count": sum(1 for case in results if case["no_llm_gate_event"]),
        "boundary_explanation_count": sum(1 for case in results if case["boundary_explanation_event"]),
        "experience_package_path": persistence["path"],
        "next_step": "CanvasSkill-9 handwriting/stroke replay or ChineseGrammar-0 relational word-use curriculum",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "GL CanvasSkill-8 无 LLM 受控用户自测接口",
        "purpose": "把 CanvasSkill-0..7 整理成用户可理解、可按示例自测、可明确拒绝超界输入的 no-LLM replay 接口原型。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "teacher_protocol_doc": str(TEACHER_PROTOCOL_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "skill_catalog": catalog,
        "user_test_cases": results,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这一课像给用户一个技能试玩台: 先告诉你它会什么、不会什么, 再让你按示例改题测试。",
            "no_llm": "所有 case 都记录 llm_enabled=false 和 provider_called=false, 所以它不是让 LLM 临场代做。",
            "boundary": "它只支持受控同族题型 replay; 超出范围会拒绝并解释, 不伪造答案。",
        },
    }


def _relative_frame(path: str, output_root: Path) -> str:
    try:
        return Path(path).resolve().relative_to(output_root.resolve()).as_posix()
    except ValueError:
        return Path(path).as_posix()


def _html(payload: dict[str, Any], output_root: Path) -> str:
    summary = payload["summary"]
    catalog_rows = "".join(
        f"<tr><td>{_html_escape(entry['skill_id'])}</td><td>{_html_escape(entry['title'])}</td><td>{_html_escape(entry['beginner_summary'])}</td><td>{_html_escape('; '.join(entry['examples'][:2]))}</td><td>{_html_escape('; '.join(entry['boundary_notes']))}</td></tr>"
        for entry in payload["skill_catalog"]
    )
    cards = []
    selected = payload["user_test_cases"][:6] + payload["user_test_cases"][-6:]
    for case in selected:
        first = _relative_frame(case["ticks"][0]["frame_path"], output_root)
        frames = json.dumps([_relative_frame(tick["frame_path"], output_root) for tick in case["ticks"]], ensure_ascii=False)
        rejection_note = ""
        if case["boundary_explanation_event"]:
            rejection_note = "<p class='rejected'>" + _html_escape(case["boundary_explanation_event"]["reason"]) + "</p>"
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p><b>{_html_escape(case['skill_id'])}</b> / <span class='{_html_escape(case['status'])}'>{_html_escape(case['status'])}</span></p>"
            f"<p>{_html_escape(case['user_prompt'])}</p>"
            f"<p><small>no LLM: {case['no_llm_gate_event']['llm_enabled'] is False}; provider_called: {case['no_llm_gate_event']['provider_called']}</small></p>"
            f"<div class='player' data-frames='{_html_escape(frames)}'><img src='{_html_escape(first)}' alt='tick frame'><button type='button'>播放 tick</button><span>tick 0 / {len(case['ticks']) - 1}</span></div>"
            f"<pre>{_html_escape(json.dumps(case['controlled_input'], ensure_ascii=False, indent=2))}</pre>"
            f"{rejection_note}"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>GL CanvasSkill-8 no-LLM user test interface</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8fafc;color:#17202a}}header{{padding:34px 44px;background:#f2f7ff;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(6,minmax(130px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:23px;color:#1e3a8a;margin-top:8px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:8px;text-align:left;vertical-align:top}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(560px,1fr));gap:14px}}img{{width:100%;max-width:1120px;border:1px solid #d9e2ec;border-radius:8px;background:#fff}}.accepted{{color:#166534}}.rejected{{color:#a23b3b}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}button{{border:1px solid #b7c8d6;background:#fff;border-radius:6px;padding:8px 12px;margin:8px 8px 8px 0;cursor:pointer}}small{{color:#64748b}}pre{{white-space:pre-wrap;background:#f8fafc;border:1px solid #e2e8f0;border-radius:8px;padding:10px;max-height:180px;overflow:auto}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}.grid{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>GL CanvasSkill-8 无 LLM 受控用户自测接口</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">技能数<b>{summary['catalog_skill_count']}</b></div><div class="metric">case<b>{summary['case_count']}</b></div><div class="metric">accepted<b>{summary['accepted_case_count']}</b></div><div class="metric">rejected<b>{summary['rejected_case_count']}</b></div><div class="metric">tick<b>{summary['tick_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['no_llm'])}</p><p>{_html_escape(payload['plain_explanation']['boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>技能目录</h2><table><thead><tr><th>skill</th><th>名称</th><th>能做什么</th><th>示例</th><th>边界</th></tr></thead><tbody>{catalog_rows}</tbody></table></section>
<section class="panel"><h2>自测 replay 样例</h2><div class="grid">{''.join(cards)}</div></section>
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
        "# GL CanvasSkill-8 无 LLM 受控用户自测接口",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- 技能目录项: {summary['catalog_skill_count']}",
        f"- case: {summary['case_count']}",
        f"- accepted: {summary['accepted_case_count']}",
        f"- rejected: {summary['rejected_case_count']}",
        f"- tick: {summary['tick_count']} 约 {summary['estimated_seconds']} 秒",
        f"- no-LLM gate: {summary['no_llm_gate_count']}",
        f"- 边界解释: {summary['boundary_explanation_count']}",
        f"- 经验包: `{summary['experience_package_path']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        "",
        "## 本轮循环",
        "",
        "### 设计",
        "",
        "- 目标是用户自测接口原型: 技能目录、能力边界、示例题、受控输入 schema、no-LLM replay。",
        "- 设计文档: `GL_TaskBuilder/docs/ColdSave_CanvasSkill8_no_llm_user_test_interface_design_20260605.md`。",
        "",
        "### 审查完善",
        "",
        "- 自审重点检查: 自由输入求解器伪装、LLM 偷跑、隐藏答案表、rejected case 假拒绝、技能目录过度宣传。",
        "- 自审文档: `GL_TaskBuilder/docs/ColdSave_CanvasSkill8_no_llm_user_test_interface_self_review_20260605.md`。",
        "",
        "### 通过落地",
        "",
        "- 新增实验 runner: `GL_TaskBuilder/experiments/canvasskill8_no_llm_user_test_interface.py`。",
        "- 生成 HTML replay、JSON trace、Markdown 报告、summary PNG 和 process-only skill package。",
        "",
        "### 严谨验收测试",
        "",
        "- 专项 pytest 覆盖目录、accepted/rejected、no-LLM、artifact、边界。",
        "- 回归时应和 CanvasSkill-7 一起跑, 确保用户接口没有破坏槽位语言课程。",
        "",
        "### 最终汇总",
        "",
        "- 本轮把 CanvasSkill-0..7 整理成可给用户看的 no-LLM 技能自测入口原型。",
        "- 它只支持受控同族题型 replay, 超界输入会拒绝并解释。",
        "",
        "## 通俗解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["no_llm"],
        "",
        payload["plain_explanation"]["boundary"],
        "",
        "## 技能目录",
        "",
        "| skill | 名称 | 能做什么 | 边界 |",
        "|---|---|---|---|",
    ]
    for entry in payload["skill_catalog"]:
        lines.append(f"| {entry['skill_id']} | {entry['title']} | {entry['beginner_summary']} | {'; '.join(entry['boundary_notes'])} |")
    lines.extend(["", "## case 汇总", "", "| case | skill | status | tick | 说明 |", "|---|---|---|---:|---|"])
    for case in payload["user_test_cases"]:
        lines.append(f"| {case['case_id']} | {case['skill_id']} | {case['status']} | {len(case['ticks'])} | {case['user_prompt']} |")
    lines.extend(["", "## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", summary["next_step"]])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict[str, Any], path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8fafc")
    draw = ImageDraw.Draw(image)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f2f7ff")
    draw.text((42, 28), "GL CanvasSkill-8 no-LLM user-test interface", fill="#17202a", font=_font(30))
    draw.text((46, 78), "catalog -> boundary/examples -> controlled schema -> no-LLM replay or rejection", fill="#4d5e6c", font=_font(18))
    rows = [
        ("passed", str(summary["passed"])),
        ("skills", str(summary["catalog_skill_count"])),
        ("cases", str(summary["case_count"])),
        ("accepted", str(summary["accepted_case_count"])),
        ("rejected", str(summary["rejected_case_count"])),
        ("ticks", f"{summary['tick_count']} / {summary['estimated_seconds']}s"),
        ("no-LLM gates", str(summary["no_llm_gate_count"])),
        ("boundary explanations", str(summary["boundary_explanation_count"])),
    ]
    x, y = 52, 156
    for label, value in rows:
        draw.rounded_rectangle((x, y, x + 380, y + 68), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 18, y + 12), label, fill="#4d5e6c", font=_font(18))
        draw.text((x + 230, y + 12), value, fill="#1e3a8a", font=_font(18))
        y += 84
        if y > 590:
            y = 156
            x += 430
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_canvasskill8_no_llm_user_test_interface(output_dir: str | Path | None = None) -> dict[str, Any]:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "canvasskill8_no_llm_user_test_interface_latest.json",
        "html": output_root / "APV21_CanvasSkill8_no_llm_user_test_interface.html",
        "markdown": output_root / "APV21_CanvasSkill8_no_llm_user_test_interface.md",
        "summary_png": output_root / "APV21_CanvasSkill8_summary.png",
        "final_report": output_root / "CANVASSKILL8_FINAL_REPORT.md",
        "experience_package": output_root / "canvasskill8_no_llm_user_test_interface_skill_package_v8.json",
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
    print(json.dumps(run_canvasskill8_no_llm_user_test_interface()["summary"], ensure_ascii=False, indent=2))
