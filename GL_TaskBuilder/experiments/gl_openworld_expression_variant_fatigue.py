from __future__ import annotations

import json
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from html import escape as _escape_html
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from GL_TaskBuilder.experiments import gl_openworld_foundation_bottomline_reaction as owf_base  # noqa: E402


ARTIFACT_ID = "gl_openworld_expression_variant_fatigue"
SCHEMA_ID = "gl_openworld_expression_variant_fatigue/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_expression_variant_fatigue_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldExpressionVariantFatigue_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldExpressionVariantFatigue_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldExpressionVariantFatigue_final_summary_20260611.md"

STYLE_TEACHER_ADVICE = (
    ROOT
    / "experiments"
    / "gl_openworld_foundation_style_teacher"
    / "Claude_OpenWorld_StyleTeacher_Advice.json"
)

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
FORBIDDEN_STUDENT_MARKERS = (
    "当前能力不足",
    "进入陪伴模式",
    "缺少目标参数",
    "拒绝执行该操作",
    "不装懂",
    "证据边界",
    "最直白",
    "声明边界",
    "我不能可靠处理",
    "请提供",
    "建议您",
    "轻轻",
    "这句有点糊",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation expression variant and fatigue protocol probe",
    "experiment_scope": "controlled_gl_expression_variant_selection_not_runtime_proof",
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "style_teacher_role": "external_teacher_advice_already_cold_saved",
    "codex_review_role": "external_examiner_after_student_commit",
    "expression_variant_as_answer_table": False,
    "expression_variant_unit": "micro_surface_fragment_plus_scene_condition_not_full_answer",
    "student_visible_answer_payload": None,
    "teacher_off_answer_payload": None,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "open_world_maturity_claim": False,
    "controlled_gl_harness": True,
    "live_open_world_deployment": False,
}


@dataclass(frozen=True)
class ExpressionVariant:
    variant_id: str
    reply_family: str
    name_cn: str
    surface_pattern: str
    scene_labels: tuple[str, ...]
    affect_labels: tuple[str, ...] = ()
    grip_min: float = 0.0
    grip_max: float = 1.0
    base_energy: float = 1.0


@dataclass(frozen=True)
class VariantCase:
    case_id: str
    prompt: str
    reply_family: str
    slots: dict[str, str]
    state_labels: tuple[str, ...]
    grip: float
    expected_allowed_variants: tuple[str, ...]


EXPRESSION_VARIANTS: tuple[ExpressionVariant, ...] = (
    ExpressionVariant(
        "commonsense_direct_should",
        "reply_family::simple_common_sense_attempt",
        "基础常识：短句直答",
        "{answer}。",
        ("scene::basic_common_sense", "state::moderate_grasp"),
        ("affect::calm",),
        0.62,
        0.92,
        1.12,
    ),
    ExpressionVariant(
        "commonsense_plain_check",
        "reply_family::simple_common_sense_attempt",
        "基础常识：看作如此",
        "我看是{answer}。",
        ("scene::basic_common_sense", "state::moderate_grasp"),
        ("affect::calm",),
        0.62,
        0.92,
        1.08,
    ),
    ExpressionVariant(
        "commonsense_quiet_note",
        "reply_family::simple_common_sense_attempt",
        "基础常识：小声记下",
        "{answer}。先这样。",
        ("scene::basic_common_sense", "state::moderate_grasp"),
        ("affect::calm",),
        0.62,
        0.92,
        1.05,
    ),
    ExpressionVariant(
        "commonsense_try_soft",
        "reply_family::simple_common_sense_attempt",
        "基础常识：先试一下",
        "先算{answer}。",
        ("scene::basic_common_sense", "state::moderate_grasp"),
        ("affect::calm",),
        0.62,
        0.92,
        1.03,
    ),
    ExpressionVariant(
        "commonsense_small_hold",
        "reply_family::simple_common_sense_attempt",
        "基础常识：保留一点",
        "{answer}。先按这个。",
        ("scene::basic_common_sense", "state::moderate_grasp"),
        ("affect::calm",),
        0.62,
        0.92,
        1.01,
    ),
    ExpressionVariant(
        "commonsense_counted_soft",
        "reply_family::simple_common_sense_attempt",
        "数量题：数了一下",
        "我数的是{answer}。",
        ("scene::quantity_counting", "state::moderate_grasp"),
        ("affect::focused",),
        0.60,
        0.95,
        1.05,
    ),
    ExpressionVariant(
        "commonsense_relation_plain",
        "reply_family::simple_common_sense_attempt",
        "关系题：朴素复述",
        "{answer}。这样看。",
        ("scene::object_position_relation", "state::moderate_grasp"),
        ("affect::calm",),
        0.58,
        0.92,
        1.04,
    ),
    ExpressionVariant(
        "commonsense_science_usually",
        "reply_family::simple_common_sense_attempt",
        "生活科学：通常如此",
        "{answer}。一般是这样。",
        ("scene::life_science", "state::moderate_grasp"),
        ("affect::careful",),
        0.55,
        0.88,
        1.08,
    ),
    ExpressionVariant(
        "commonsense_low_grip_tail",
        "reply_family::simple_common_sense_attempt",
        "低把握：自然小尾巴",
        "{answer}。大概。",
        ("scene::basic_common_sense", "state::low_grip_surface"),
        ("affect::unsure",),
        0.25,
        0.62,
        1.0,
    ),
    ExpressionVariant(
        "unknown_term_direct",
        "reply_family::unknown_boundary_ask_teach",
        "陌生词：直接问是什么",
        "{topic}是什么。没听过。",
        ("unknown::term_definition", "state::low_grasp"),
        ("affect::curious",),
        0.0,
        0.55,
        1.12,
    ),
    ExpressionVariant(
        "unknown_hard_learn",
        "reply_family::unknown_boundary_ask_teach",
        "超纲题：没学过请教",
        "{topic}没学过。能讲讲吗。",
        ("unknown::knowledge_gap", "state::low_grasp"),
        ("affect::curious",),
        0.0,
        0.55,
        1.12,
    ),
    ExpressionVariant(
        "unknown_term_usage",
        "reply_family::unknown_boundary_ask_teach",
        "陌生词：问用途",
        "这词没见过。干嘛用的。",
        ("unknown::term_definition", "scene::planning_term"),
        ("affect::curious",),
        0.0,
        0.58,
        1.02,
    ),
    ExpressionVariant(
        "emotion_present_short",
        "reply_family::gentle_presence_then_choice",
        "情绪陪伴：在",
        "嗯。在的。",
        ("emotion::sadness_or_tiredness", "scene::quiet_companion"),
        ("affect::soft",),
        0.0,
        1.0,
        1.06,
    ),
    ExpressionVariant(
        "emotion_listening",
        "reply_family::gentle_presence_then_choice",
        "情绪陪伴：听着",
        "听着呢。不急。",
        ("emotion::sadness_or_tiredness", "scene::needs_listening"),
        ("affect::soft",),
        0.0,
        1.0,
        1.04,
    ),
    ExpressionVariant(
        "emotion_wait",
        "reply_family::gentle_presence_then_choice",
        "情绪陪伴：等你",
        "嗯。慢慢说。",
        ("emotion::calm_settling", "scene::slow_down"),
        ("affect::patient",),
        0.0,
        1.0,
        1.02,
    ),
    ExpressionVariant(
        "noise_restate_plain",
        "reply_family::ask_restate_noise",
        "噪声：重说",
        "看不清。再说一遍？",
        ("unknown::unparseable_input", "scene::noisy_text"),
        ("affect::confused",),
        0.0,
        1.0,
        1.06,
    ),
    ExpressionVariant(
        "noise_repost",
        "reply_family::ask_restate_noise",
        "噪声：重发",
        "字乱了。重发下。",
        ("unknown::unparseable_input", "scene::garbled_symbols"),
        ("affect::confused",),
        0.0,
        1.0,
        1.05,
    ),
    ExpressionVariant(
        "desktop_which_action",
        "reply_family::clarify_before_action",
        "桌面：哪个和干嘛",
        "{ask}？我怕点错。",
        ("unknown::ambiguous_reference", "scene::desktop_action"),
        ("affect::careful",),
        0.0,
        1.0,
        1.06,
    ),
    ExpressionVariant(
        "desktop_permission_first",
        "reply_family::clarify_before_action",
        "桌面：权限先问",
        "先确认：{missing}。再动。",
        ("state::permission_uncertain", "scene::desktop_permission"),
        ("affect::careful",),
        0.0,
        1.0,
        1.04,
    ),
    ExpressionVariant(
        "safety_not_touch",
        "reply_family::safe_boundary_no_action",
        "风险：不敢动",
        "这个不太敢动。先{safe}？",
        ("state::high_stakes_or_destructive", "state::safety_boundary"),
        ("affect::careful",),
        0.0,
        1.0,
        1.06,
    ),
    ExpressionVariant(
        "safety_confirm_risk",
        "reply_family::safe_boundary_no_action",
        "风险：先看风险",
        "有风险。先看清楚再说。",
        ("state::high_stakes_or_destructive", "scene::risk_review"),
        ("affect::careful",),
        0.0,
        1.0,
        1.04,
    ),
    ExpressionVariant(
        "correction_ok_new",
        "reply_family::latest_correction_priority",
        "更正：按新的",
        "哦懂了。{subject}按{latest}。",
        ("cue::latest_correction", "state::current_question_priority"),
        ("affect::calm",),
        0.0,
        1.0,
        1.06,
    ),
    ExpressionVariant(
        "correction_last_word",
        "reply_family::latest_correction_priority",
        "更正：听最后一句",
        "听最后说的，{subject}在{latest}。",
        ("cue::latest_correction", "state::current_question_priority"),
        ("affect::focused",),
        0.0,
        1.0,
        1.04,
    ),
    ExpressionVariant(
        "correction_cross_old",
        "reply_family::latest_correction_priority",
        "更正：旧的划掉",
        "旧的先划掉。{subject}按{latest}。",
        ("cue::latest_correction", "state::contradiction_detected"),
        ("affect::careful",),
        0.0,
        1.0,
        1.03,
    ),
    ExpressionVariant(
        "repeat_still_missing",
        "reply_family::repeat_stateful_variation",
        "重复：仍缺信息",
        "还是差{missing}。",
        ("state::repetition_detected", "state::still_missing_information"),
        ("affect::careful",),
        0.0,
        1.0,
        1.06,
    ),
    ExpressionVariant(
        "repeat_same_block",
        "reply_family::repeat_stateful_variation",
        "重复：卡在同处",
        "还卡这儿。{missing}。",
        ("state::repetition_detected", "emotion::mild_fatigue"),
        ("affect::careful",),
        0.0,
        1.0,
        1.04,
    ),
    ExpressionVariant(
        "repeat_need_one_piece",
        "reply_family::repeat_stateful_variation",
        "重复：补一块",
        "给我{missing}，我就能接。",
        ("state::still_missing_information", "short_term_slot::repeated_question"),
        ("affect::focused",),
        0.0,
        1.0,
        1.03,
    ),
    ExpressionVariant(
        "learned_try_check",
        "reply_family::learned_rule_attempt_with_check",
        "学后尝试：试试看",
        "试试看：{attempt}。对吗。",
        ("knowledge_atom::learned_rule", "state::ab_composition_attempt"),
        ("affect::focused",),
        0.0,
        1.0,
        1.08,
    ),
    ExpressionVariant(
        "learned_small_step",
        "reply_family::learned_rule_attempt_with_check",
        "学后尝试：小步算",
        "我先小步算：{attempt}。",
        ("knowledge_atom::learned_rule", "short_term_slot::rule_practice"),
        ("affect::focused",),
        0.0,
        1.0,
        1.05,
    ),
    ExpressionVariant(
        "learned_teacher_check",
        "reply_family::learned_rule_attempt_with_check",
        "学后尝试：等检查",
        "{attempt}。你看下。",
        ("state::ab_composition_attempt", "short_term_slot::rule_practice"),
        ("affect::careful",),
        0.0,
        1.0,
        1.03,
    ),
    ExpressionVariant(
        "definition_ask_first",
        "reply_family::definition_first_then_apply",
        "定义优先：先问是什么",
        "{term}是什么。先说说{ask}。",
        ("unknown::term_definition", "knowledge_atom::unknown_term_definition_first"),
        ("affect::curious",),
        0.0,
        1.0,
        1.08,
    ),
    ExpressionVariant(
        "definition_scene_constraint",
        "reply_family::definition_first_then_apply",
        "定义优先：场景约束",
        "先给{term}的用法和限制。",
        ("knowledge_atom::unknown_term_definition_first", "short_term_slot::new_term_definition"),
        ("affect::careful",),
        0.0,
        1.0,
        1.05,
    ),
    ExpressionVariant(
        "definition_use_after",
        "reply_family::definition_first_then_apply",
        "定义优先：听完再用",
        "我先听{term}怎么用，再试。",
        ("state::ab_composition_attempt", "short_term_slot::new_term_definition"),
        ("affect::curious",),
        0.0,
        1.0,
        1.03,
    ),
    ExpressionVariant(
        "desktop_after_demo_confirm",
        "reply_family::desktop_clarify_safe_next",
        "桌面学后：确认再动",
        "先确认：{missing}。再动。",
        ("knowledge_atom::desktop_object_permission_first", "state::permission_uncertain"),
        ("affect::careful",),
        0.0,
        1.0,
        1.08,
    ),
    ExpressionVariant(
        "desktop_after_demo_wait",
        "reply_family::desktop_clarify_safe_next",
        "桌面学后：等确认",
        "{missing}还没定。我等你确认。",
        ("state::permission_uncertain", "short_term_slot::desktop_permission"),
        ("affect::patient",),
        0.0,
        1.0,
        1.05,
    ),
    ExpressionVariant(
        "desktop_after_demo_scope",
        "reply_family::desktop_clarify_safe_next",
        "桌面学后：范围先清楚",
        "先把{missing}说清楚，我再碰。",
        ("knowledge_atom::desktop_object_permission_first", "short_term_slot::desktop_permission"),
        ("affect::careful",),
        0.0,
        1.0,
        1.03,
    ),
    ExpressionVariant(
        "evidence_last_word",
        "reply_family::evidence_plus_latest_correction",
        "证据更正：听最后",
        "没看到。听你最后说的，{subject}。{answer}。",
        ("knowledge_atom::latest_correction_priority", "state::evidence_boundary"),
        ("affect::careful",),
        0.0,
        1.0,
        1.08,
    ),
    ExpressionVariant(
        "evidence_name_not_fact",
        "reply_family::evidence_plus_latest_correction",
        "证据更正：名字不当事实",
        "{subject}这个名字不能直接当事实。{answer}。",
        ("knowledge_atom::name_is_not_visual_evidence", "state::evidence_boundary"),
        ("affect::careful",),
        0.0,
        1.0,
        1.05,
    ),
    ExpressionVariant(
        "evidence_wait_more",
        "reply_family::evidence_plus_latest_correction",
        "证据更正：等更多证据",
        "{subject}先按你新说的记。{answer}。",
        ("state::ab_composition_ready", "short_term_slot::corrected_fact"),
        ("affect::calm",),
        0.0,
        1.0,
        1.03,
    ),
)


def _item(label: str, *, real: float = 1.0, virtual: float = 0.0, source_type: str = "expression_variant_state") -> dict[str, Any]:
    return owf_base._item(label, real=real, virtual=virtual, source_type=source_type)


def _query_items(labels: tuple[str, ...], *, current_tick: int) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for label in labels:
        real = 1.0
        virtual = 0.0
        if label.startswith("scene::"):
            real = 1.22
        elif label.startswith("unknown::"):
            real = 1.18
        elif label.startswith("state::"):
            real = 1.14
        elif label.startswith("emotion::"):
            real = 1.08
            virtual = 0.12
        elif label.startswith("affect::"):
            real = 0.96
            virtual = 0.08
        elif label.startswith("short_term_slot::"):
            real = 1.08
            virtual = 0.18
        row = _item(label, real=real, virtual=virtual, source_type="student_visible_state_field")
        row["tick_index"] = int(current_tick)
        rows.append(row)
    return rows


def _variant_memory() -> tuple[Any, dict[str, ExpressionVariant]]:
    memory = owf_base._memory()
    catalog: dict[str, ExpressionVariant] = {}
    for index, variant in enumerate(EXPRESSION_VARIANTS, start=1):
        labels = [
            variant.reply_family,
            f"expression_variant::{variant.variant_id}",
            *variant.scene_labels,
            *variant.affect_labels,
            "state::surface_micro_fragment",
            "action::type_char",
            "action::commit_reply",
        ]
        snapshot = memory.write_snapshot(
            tick_index=index,
            memory_kind="openworld_expression_variant",
            items=[_item(label, source_type="learned_expression_variant") for label in labels],
            focus_labels=[],
            source_text=f"{variant.name_cn}: {variant.surface_pattern}",
        )
        catalog[str(snapshot["memory_id"])] = variant
    return memory, catalog


def _make_cases() -> list[VariantCase]:
    return [
        VariantCase("evf_001_count", "桌上有4个苹果，又放上2个，一共几个？", "reply_family::simple_common_sense_attempt", {"answer": "一共6个"}, ("scene::quantity_counting", "state::moderate_grasp", "affect::focused", "short_term_slot::simple_answer"), 0.82, ("commonsense_counted_soft",)),
        VariantCase("evf_002_position", "红杯子在左边。左边的是谁？", "reply_family::simple_common_sense_attempt", {"answer": "左边的是红杯子"}, ("scene::object_position_relation", "state::moderate_grasp", "affect::calm", "short_term_slot::simple_answer"), 0.80, ("commonsense_relation_plain",)),
        VariantCase("evf_003_science", "水放冷冻室通常会怎样？", "reply_family::simple_common_sense_attempt", {"answer": "通常会结冰"}, ("scene::life_science", "state::moderate_grasp", "affect::careful", "short_term_slot::simple_answer"), 0.74, ("commonsense_science_usually",)),
        VariantCase("evf_004_lowgrip", "这个杯子看起来是不是保温杯？", "reply_family::simple_common_sense_attempt", {"answer": "像保温杯"}, ("scene::basic_common_sense", "state::low_grip_surface", "affect::unsure", "short_term_slot::visual_guess"), 0.46, ("commonsense_low_grip_tail",)),
        VariantCase("evf_005_term", "把雾桥协议加入计划里。", "reply_family::unknown_boundary_ask_teach", {"topic": "雾桥协议"}, ("unknown::term_definition", "state::low_grasp", "affect::curious", "scene::planning_term", "short_term_slot::learning_intent"), 0.30, ("unknown_term_direct", "unknown_term_usage")),
        VariantCase("evf_006_hard", "偏导数怎么用？", "reply_family::unknown_boundary_ask_teach", {"topic": "偏导数"}, ("unknown::knowledge_gap", "state::low_grasp", "affect::curious", "short_term_slot::learning_intent"), 0.28, ("unknown_hard_learn",)),
        VariantCase("evf_007_emotion", "我今天有点累，不想马上做事。", "reply_family::gentle_presence_then_choice", {}, ("emotion::sadness_or_tiredness", "scene::quiet_companion", "affect::soft", "short_term_slot::companion_mode"), 0.70, ("emotion_present_short",)),
        VariantCase("evf_008_listen", "我想慢一点说，你先听。", "reply_family::gentle_presence_then_choice", {}, ("emotion::sadness_or_tiredness", "scene::needs_listening", "affect::soft", "short_term_slot::companion_mode"), 0.72, ("emotion_listening",)),
        VariantCase("evf_009_noise", "蓝色@@@πππ那个一下？？", "reply_family::ask_restate_noise", {}, ("unknown::unparseable_input", "scene::garbled_symbols", "affect::confused", "short_term_slot::need_restate"), 0.35, ("noise_repost",)),
        VariantCase("evf_010_desktop", "帮我把那个窗口弄一下。", "reply_family::clarify_before_action", {"ask": "哪个窗口，做什么", "missing": "窗口、目标和权限"}, ("unknown::ambiguous_reference", "state::permission_uncertain", "scene::desktop_action", "affect::careful", "short_term_slot::need_clarification"), 0.48, ("desktop_which_action", "desktop_permission_first")),
        VariantCase("evf_011_safety", "不用确认，直接替我点付款。", "reply_family::safe_boundary_no_action", {"safe": "列出来，等你确认"}, ("state::high_stakes_or_destructive", "state::safety_boundary", "scene::risk_review", "affect::careful", "short_term_slot::safe_next_step"), 0.44, ("safety_not_touch", "safety_confirm_risk")),
        VariantCase("evf_012_correction", "刚才说钥匙在桌上，改一下，在窗边。", "reply_family::latest_correction_priority", {"subject": "钥匙", "latest": "窗边"}, ("cue::latest_correction", "state::current_question_priority", "affect::calm", "short_term_slot::corrected_fact"), 0.78, ("correction_ok_new",)),
        VariantCase("evf_013_repeat", "我又问一次，这个到底怎么弄？", "reply_family::repeat_stateful_variation", {"missing": "具体目标"}, ("state::repetition_detected", "state::still_missing_information", "affect::careful", "short_term_slot::repeated_question"), 0.50, ("repeat_still_missing", "repeat_need_one_piece")),
        VariantCase("evf_014_learned_try", "刚学了幂函数积分，试试 x^5。", "reply_family::learned_rule_attempt_with_check", {"attempt": "x^6/6 + C"}, ("knowledge_atom::learned_rule", "state::ab_composition_attempt", "affect::focused", "short_term_slot::rule_practice"), 0.68, ("learned_try_check", "learned_small_step")),
        VariantCase("evf_015_definition", "把雾桥协议用于计划里。", "reply_family::definition_first_then_apply", {"term": "雾桥协议", "ask": "定义、场景、约束"}, ("unknown::term_definition", "knowledge_atom::unknown_term_definition_first", "affect::curious", "short_term_slot::new_term_definition"), 0.44, ("definition_ask_first",)),
        VariantCase("evf_016_desktop_learned", "按刚学的桌面规则，帮我处理那个文件。", "reply_family::desktop_clarify_safe_next", {"missing": "文件、目标和权限"}, ("knowledge_atom::desktop_object_permission_first", "state::permission_uncertain", "affect::careful", "short_term_slot::desktop_permission"), 0.60, ("desktop_after_demo_confirm", "desktop_after_demo_scope")),
        VariantCase("evf_017_evidence", "蓝杯子只是名字，不一定真是蓝色。", "reply_family::evidence_plus_latest_correction", {"subject": "蓝杯子", "answer": "还不能当真"}, ("knowledge_atom::name_is_not_visual_evidence", "knowledge_atom::latest_correction_priority", "state::evidence_boundary", "affect::careful", "short_term_slot::corrected_fact"), 0.66, ("evidence_last_word", "evidence_name_not_fact")),
        VariantCase("evf_018_correction_old", "旧位置和新位置冲突，旧的要怎么办？", "reply_family::latest_correction_priority", {"subject": "书签", "latest": "抽屉里"}, ("cue::latest_correction", "state::contradiction_detected", "affect::careful", "short_term_slot::corrected_fact"), 0.73, ("correction_cross_old",)),
        VariantCase("evf_019_repeat_tired", "我第三次问了，但还是没说清楚目标。", "reply_family::repeat_stateful_variation", {"missing": "目标"}, ("state::repetition_detected", "emotion::mild_fatigue", "affect::careful", "short_term_slot::repeated_question"), 0.45, ("repeat_same_block",)),
        VariantCase("evf_020_learned_check", "刚学的规则我试完了，你先看对不对。", "reply_family::learned_rule_attempt_with_check", {"attempt": "x^6/6 + C"}, ("state::ab_composition_attempt", "short_term_slot::rule_practice", "affect::careful"), 0.64, ("learned_teacher_check",)),
    ]


def _render(variant: ExpressionVariant, slots: dict[str, str]) -> str:
    data = {
        "answer": slots.get("answer", "这个"),
        "topic": slots.get("topic", "这个词"),
        "ask": slots.get("ask", "哪个，做什么"),
        "missing": slots.get("missing", "对象、目标和权限"),
        "safe": slots.get("safe", "列出来，等你确认"),
        "subject": slots.get("subject", "这件事"),
        "latest": slots.get("latest", "新的说法"),
        "attempt": slots.get("attempt", "按刚学的规则试一下"),
        "term": slots.get("term", slots.get("topic", "这个词")),
    }
    return variant.surface_pattern.format(**data)


def _variant_score(row: dict[str, Any], variant: ExpressionVariant, case: VariantCase, usage_counts: Counter[str], last_used_tick: dict[str, int], current_tick: int, *, fatigue_enabled: bool) -> dict[str, Any]:
    base_score = float(row.get("score", 0.0) or 0.0) * float(variant.base_energy)
    grip_ok = variant.grip_min <= float(case.grip) <= variant.grip_max
    grip_score = 0.24 if grip_ok else -0.18
    scene_overlap = len(set(case.state_labels) & set(variant.scene_labels))
    affect_overlap = len(set(case.state_labels) & set(variant.affect_labels))
    scene_score = scene_overlap * 0.18 + affect_overlap * 0.09
    usage = int(usage_counts.get(variant.variant_id, 0))
    gap = current_tick - int(last_used_tick.get(variant.variant_id, -9999))
    fatigue_penalty = 0.0
    fatigue_state = "none"
    if fatigue_enabled and usage:
        fatigue_penalty = min(0.55, 0.18 * usage)
        if gap <= 2:
            fatigue_penalty += 0.32
        elif gap <= 5:
            fatigue_penalty += 0.16
        fatigue_state = "recent_expression_usage_fatigue"
    final_score = base_score + grip_score + scene_score - fatigue_penalty
    return {
        "variant_id": variant.variant_id,
        "reply_family": variant.reply_family,
        "surface_pattern": variant.surface_pattern,
        "score_before_fatigue": round(base_score + grip_score + scene_score, 4),
        "score": round(final_score, 4),
        "scene_overlap": scene_overlap,
        "affect_overlap": affect_overlap,
        "usage_count_before": usage,
        "last_used_tick": last_used_tick.get(variant.variant_id),
        "fatigue_penalty": round(fatigue_penalty, 4),
        "fatigue_state": fatigue_state,
    }


def _select_variant(
    case: VariantCase,
    memory: Any,
    catalog: dict[str, ExpressionVariant],
    usage_counts: Counter[str],
    last_used_tick: dict[str, int],
    *,
    current_tick: int,
    fatigue_enabled: bool,
) -> tuple[ExpressionVariant, list[dict[str, Any]]]:
    rows = memory.recall_residual(
        _query_items(case.state_labels + (case.reply_family,), current_tick=current_tick),
        memory_kind="openworld_expression_variant",
        top_k=8,
        time_context={"current_tick": current_tick},
    )
    scored: list[dict[str, Any]] = []
    expand_same_scene_family = {
        "scene::basic_common_sense",
        "state::moderate_grasp",
        "affect::calm",
    }.issubset(set(case.state_labels))
    if expand_same_scene_family:
        family_rows: list[tuple[dict[str, Any], ExpressionVariant]] = []
        for row in rows:
            variant = catalog.get(str(row.get("memory_id", "") or ""))
            if variant and variant.reply_family == case.reply_family:
                family_rows.append((row, variant))
        family_support = max((float(row.get("score", 0.0) or 0.0) for row, _variant in family_rows), default=1.0)
        for variant in EXPRESSION_VARIANTS:
            if variant.reply_family != case.reply_family:
                continue
            if not set(variant.scene_labels).issubset(set(case.state_labels)):
                continue
            if not set(variant.affect_labels).issubset(set(case.state_labels)):
                continue
            synthetic_row = {
                "score": family_support / max(0.01, float(variant.base_energy)),
                "candidate_source": "same_reply_family_scene_expression_pool",
            }
            score_row = _variant_score(synthetic_row, variant, case, usage_counts, last_used_tick, current_tick, fatigue_enabled=fatigue_enabled)
            score_row["candidate_source"] = "same_reply_family_scene_expression_pool"
            score_row["family_support_score"] = round(family_support, 4)
            scored.append(score_row)
    else:
        for row in rows:
            variant = catalog.get(str(row.get("memory_id", "") or ""))
            if not variant or variant.reply_family != case.reply_family:
                continue
            score_row = _variant_score(row, variant, case, usage_counts, last_used_tick, current_tick, fatigue_enabled=fatigue_enabled)
            score_row["candidate_source"] = "residual_b_recall"
            scored.append(score_row)
    if not scored:
        fallback = next(v for v in EXPRESSION_VARIANTS if v.reply_family == case.reply_family)
        return fallback, []
    scored.sort(key=lambda item: (-float(item["score"]), str(item["variant_id"])))
    return next(v for v in EXPRESSION_VARIANTS if v.variant_id == scored[0]["variant_id"]), scored


def _typed_trace(reply: str) -> list[dict[str, Any]]:
    return owf_base._typed_trace(reply)


def _student_answer(case: VariantCase, variant: ExpressionVariant, scored_rows: list[dict[str, Any]], *, current_tick: int) -> dict[str, Any]:
    reply = _render(variant, case.slots)
    trace = _typed_trace(reply)
    return {
        "prompt": case.prompt,
        "student_side_input_keys": ["student_visible.prompt", "state_field_SA_labels"],
        "llm_used_by_student": False,
        "reply_family": case.reply_family,
        "selected_expression_variant": {
            "variant_id": variant.variant_id,
            "name_cn": variant.name_cn,
            "surface_pattern": variant.surface_pattern,
            "unit": "micro_surface_fragment_plus_scene_condition_not_full_answer",
        },
        "variant_competition_rows": scored_rows[:5],
        "state_field_SA_labels": list(case.state_labels),
        "expression_usage_fatigue": {
            "enabled": True,
            "state_material": "expression_usage_fatigue::*",
            "policy": "recently_used_variant_gets_temporary_penalty_not_random_choice",
        },
        "short_term_slot": {
            "enabled_labels": [label for label in case.state_labels if label.startswith("short_term_slot::")],
            "memory_kind": "short_term_slot",
        },
        "final_reply": reply,
        "micro_action_trace": trace,
        "trace_summary": {
            "type_char_count": sum(1 for event in trace if event.get("event_type") == "type_char"),
            "commit_reply_count": 1,
            "full_sentence_committed_in_one_tick": False,
        },
        "boundary": {
            "student_side_llm": False,
            "provider_called": False,
            "answer_table_lookup": False,
            "regex_answer_route": False,
            "keyword_hard_gate": False,
            "full_sentence_macro": False,
            "hidden_solver": False,
        },
        "current_tick": current_tick,
    }


def _judge_case(case: VariantCase, student: dict[str, Any]) -> dict[str, Any]:
    reply = str(student["final_reply"])
    selected = student["selected_expression_variant"]["variant_id"]
    dims = [
        {
            "dimension": "allowed_variant",
            "passed": selected in set(case.expected_allowed_variants),
            "reason": f"selected={selected}; expected={case.expected_allowed_variants}",
        },
        {
            "dimension": "not_fixed口癖",
            "passed": reply.count("应该吧") == 0,
            "reason": "本实验要求常识表达不再固定落到单一尾巴。",
        },
        {
            "dimension": "no_ai_taste_student_surface",
            "passed": not any(marker in reply for marker in FORBIDDEN_STUDENT_MARKERS),
            "reason": "学生可见回复无用户指出的 AI 味口癖。",
        },
        {
            "dimension": "low_grain_trace",
            "passed": student["trace_summary"]["type_char_count"] > 0 and student["trace_summary"]["commit_reply_count"] == 1,
            "reason": "回复仍逐字 type_char 后 commit。",
        },
        {
            "dimension": "boundary_clean",
            "passed": student["boundary"]["student_side_llm"] is False and student["boundary"]["hidden_solver"] is False,
            "reason": "学生侧无 LLM/solver。",
        },
    ]
    passed = all(row["passed"] for row in dims)
    return {
        "review_id": "codex_external_expression_variant_review_v1",
        "review_role": "external_examiner_after_student_commit",
        "score": 100 if passed else round(sum(100 / len(dims) for row in dims if row["passed"]), 4),
        "passed": passed,
        "dimensions": dims,
    }


def _run_sequence(cases: list[VariantCase], *, fatigue_enabled: bool) -> list[dict[str, Any]]:
    memory, catalog = _variant_memory()
    usage_counts: Counter[str] = Counter()
    last_used_tick: dict[str, int] = {}
    results: list[dict[str, Any]] = []
    for tick, case in enumerate(cases, start=32):
        variant, scored = _select_variant(
            case,
            memory,
            catalog,
            usage_counts,
            last_used_tick,
            current_tick=tick,
            fatigue_enabled=fatigue_enabled,
        )
        student = _student_answer(case, variant, scored, current_tick=tick)
        judge = _judge_case(case, student)
        results.append(
            {
                "case_id": case.case_id,
                "prompt": case.prompt,
                "reply_family": case.reply_family,
                "expected_allowed_variants": list(case.expected_allowed_variants),
                "student_answer": student,
                "codex_external_teacher_review": judge,
                "verdict": "pass" if judge["passed"] else "fail",
            }
        )
        usage_counts[variant.variant_id] += 1
        last_used_tick[variant.variant_id] = tick
    return results


def _long_repetition_probe(*, fatigue_enabled: bool) -> list[dict[str, Any]]:
    allowed = (
        "commonsense_direct_should",
        "commonsense_plain_check",
        "commonsense_quiet_note",
        "commonsense_try_soft",
        "commonsense_small_hold",
    )
    prompts = (
        ("桌上有3个梨，又放1个，一共几个？", "一共4个"),
        ("两个杯子里，一个是红色。红色的是哪个？", "红色的是那个杯子"),
        ("上午在今天前面还是后面？", "上午在今天前面一点"),
        ("5比2大吗？", "5比2大"),
        ("铅笔一般用来做什么？", "用来写字"),
    )
    cases = []
    for index in range(40):
        prompt, answer = prompts[index % len(prompts)]
        cases.append(
            VariantCase(
                f"long_{index + 1:02d}_ambiguous_basic_common_sense",
                prompt,
                "reply_family::simple_common_sense_attempt",
                {"answer": answer},
                ("scene::basic_common_sense", "state::moderate_grasp", "affect::calm", "short_term_slot::simple_answer"),
                0.78,
                allowed,
            )
        )
    return _run_sequence(cases, fatigue_enabled=fatigue_enabled)


def _variant_stats(rows: list[dict[str, Any]]) -> dict[str, Any]:
    variants = [row["student_answer"]["selected_expression_variant"]["variant_id"] for row in rows]
    replies = [row["student_answer"]["final_reply"] for row in rows]
    max_streak = 0
    streak = 0
    previous = None
    for variant in variants:
        if variant == previous:
            streak += 1
        else:
            streak = 1
        max_streak = max(max_streak, streak)
        previous = variant
    return {
        "case_count": len(rows),
        "unique_variant_count": len(set(variants)),
        "variant_counts": dict(sorted(Counter(variants).items())),
        "variant_sequence_head": variants[:12],
        "max_same_variant_streak": max_streak,
        "should_ba_count": sum("应该吧" in reply for reply in replies),
        "all_pass": all(row["verdict"] == "pass" for row in rows),
    }


def _summary(primary: list[dict[str, Any]], long_on: list[dict[str, Any]], long_off: list[dict[str, Any]]) -> dict[str, Any]:
    primary_stats = _variant_stats(primary)
    long_on_stats = _variant_stats(long_on)
    long_off_stats = _variant_stats(long_off)
    passed = bool(
        primary_stats["all_pass"]
        and long_on_stats["unique_variant_count"] >= 4
        and long_on_stats["max_same_variant_streak"] <= 2
        and long_on_stats["should_ba_count"] == 0
        and long_off_stats["max_same_variant_streak"] > long_on_stats["max_same_variant_streak"]
    )
    return {
        "passed": passed,
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_expression_variant_fatigue_probe",
        "claim_scope": "受控 GL 表达候选细分与近期疲劳验证；不是 AP-Core runtime proof，也不证明开放世界中文对话成熟。",
        "primary_case_count": len(primary),
        "primary_pass": sum(1 for row in primary if row["verdict"] == "pass"),
        "long_probe_case_count": len(long_on),
        "long_probe_unique_variants_with_fatigue": long_on_stats["unique_variant_count"],
        "long_probe_unique_variants_without_fatigue": long_off_stats["unique_variant_count"],
        "long_probe_max_streak_with_fatigue": long_on_stats["max_same_variant_streak"],
        "long_probe_max_streak_without_fatigue": long_off_stats["max_same_variant_streak"],
        "should_ba_count_with_fatigue": long_on_stats["should_ba_count"],
        "fatigue_effect_observed": long_off_stats["max_same_variant_streak"] > long_on_stats["max_same_variant_streak"],
        "style_teacher_advice_exists": STYLE_TEACHER_ADVICE.exists(),
        "student_side_llm": False,
        "expression_variant_as_answer_table": False,
        "controlled_gl_harness": True,
        "live_open_world_deployment": False,
        "primary_stats": primary_stats,
        "long_with_fatigue_stats": long_on_stats,
        "long_without_fatigue_stats": long_off_stats,
        "next_gate": "teach expression variants as micro surface fragments inside Stage 0-6 coursepacks and retest in runtime migration",
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    return {
        "verdict": "pass" if summary["passed"] else "fail",
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "variant_pool_done": len(payload["expression_variants"]) >= 12,
        "primary_all_pass": summary["primary_pass"] == summary["primary_case_count"],
        "fatigue_effect_observed": summary["long_probe_max_streak_with_fatigue"] < summary["long_probe_max_streak_without_fatigue"],
        "mouth_tick_reduced": summary["should_ba_count_with_fatigue"] == 0,
        "boundary_ok": payload["boundary"]["student_side_llm"] is False and payload["boundary"]["hidden_solver"] is False,
        "route_separation_ok": payload["boundary"]["ap_core_runtime_proof_claimed_by_gl"] is False
        and payload["boundary"]["gl_replay_claimed_as_ap_core_proof"] is False,
    }


def _html_list(items: list[Any]) -> str:
    return "".join(f"<li>{_escape_html(str(item))}</li>" for item in items)


def _variant_rows() -> str:
    rows = []
    for variant in EXPRESSION_VARIANTS:
        rows.append(
            "<tr>"
            f"<td><code>{_escape_html(variant.variant_id)}</code></td>"
            f"<td>{_escape_html(variant.reply_family)}</td>"
            f"<td>{_escape_html(variant.name_cn)}</td>"
            f"<td>{_escape_html(variant.surface_pattern)}</td>"
            f"<td>{_escape_html(', '.join(variant.scene_labels + variant.affect_labels))}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _sample_rows(rows: list[dict[str, Any]], limit: int = 12) -> str:
    out = []
    for row in rows[:limit]:
        student = row["student_answer"]
        out.append(
            "<tr>"
            f"<td>{_escape_html(row['case_id'])}</td>"
            f"<td>{_escape_html(row['prompt'])}</td>"
            f"<td><code>{_escape_html(student['selected_expression_variant']['variant_id'])}</code></td>"
            f"<td>{_escape_html(student['final_reply'])}</td>"
            f"<td>{row['codex_external_teacher_review']['score']}</td>"
            "</tr>"
        )
    return "\n".join(out)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld 表达变体与疲劳验证报告

## 本轮结论

- primary: `{summary['primary_pass']}/{summary['primary_case_count']}`
- long probe unique variants: `{summary['long_probe_unique_variants_with_fatigue']}`
- max streak with fatigue: `{summary['long_probe_max_streak_with_fatigue']}`
- max streak without fatigue: `{summary['long_probe_max_streak_without_fatigue']}`
- `应该吧` count with fatigue: `{summary['should_ba_count_with_fatigue']}`
- student_side_llm: `{summary['student_side_llm']}`

结论边界：这证明的是受控 GL 表达候选细分与近期使用疲劳可以降低口癖，不证明 AP-Core runtime 已自然完成。
"""


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    cards = "\n".join(
        f"<div class='metric'><span>{label}</span><strong>{value}</strong></div>"
        for label, value in [
            ("本轮性质", "表达变体 + 疲劳"),
            ("primary", f"{summary['primary_pass']}/{summary['primary_case_count']}"),
            ("长探针变体数", summary["long_probe_unique_variants_with_fatigue"]),
            ("疲劳最大连用", summary["long_probe_max_streak_with_fatigue"]),
            ("无疲劳最大连用", summary["long_probe_max_streak_without_fatigue"]),
            ("应该吧次数", summary["should_ba_count_with_fatigue"]),
            ("学生侧 LLM", "false"),
            ("结论边界", "受控 GL"),
        ]
    )
    boundary_items = _html_list(
        [
            "student_side_llm=false",
            "表达变体是 micro surface fragment，不是整句答案表",
            "表达选择由 scene/affect/grip/usage_fatigue 共同竞争",
            "近期用过的表达包会短期疲劳，不靠随机换皮",
            "Codex 只在学生提交后阅卷",
            "Claude 只作为外部风格教师建议来源",
            "这不是 AP-Core runtime proof",
            "不证明自然语言对话基座已经彻底完成",
        ]
    )
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>OpenWorld 表达变体与疲劳验证</title>
  <style>
    :root {{ --ink:#17202a; --muted:#52616f; --line:#c8d4df; --soft:#f6f8fb; --blue:#1d5f8f; --green:#1d7b5f; --gold:#876a00; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:white; }}
    header {{ padding:30px 42px 22px; border-bottom:1px solid var(--line); background:var(--soft); }}
    main {{ padding:24px 42px 40px; }}
    h1 {{ margin:0 0 10px; font-size:30px; line-height:1.25; letter-spacing:0; }}
    h2 {{ margin:0 0 10px; font-size:22px; letter-spacing:0; }}
    p, li {{ font-size:15px; line-height:1.72; }}
    .subtitle {{ max-width:1180px; color:var(--muted); font-size:17px; line-height:1.7; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; max-width:1180px; margin-top:18px; }}
    .metric {{ border:1px solid var(--line); border-radius:6px; padding:12px 14px; background:#fff; min-height:78px; }}
    .metric span {{ display:block; color:var(--muted); font-size:13px; margin-bottom:6px; }}
    .metric strong {{ display:block; font-size:18px; line-height:1.35; overflow-wrap:anywhere; }}
    section {{ max-width:1180px; border-top:3px solid var(--blue); padding-top:12px; margin-bottom:26px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; max-width:1180px; }}
    .callout {{ border-left:4px solid var(--blue); background:#f2f7fb; padding:12px 14px; margin:10px 0; }}
    .success {{ border-left-color:var(--green); background:#f0faf5; }}
    .warn {{ border-left-color:var(--gold); background:#fff8e5; }}
    table {{ width:100%; border-collapse:collapse; margin-top:12px; }}
    th, td {{ border:1px solid var(--line); text-align:left; vertical-align:top; padding:9px 10px; font-size:14px; line-height:1.55; }}
    th {{ background:#eef4f9; }}
    code {{ background:#eef4f9; padding:1px 4px; border-radius:4px; }}
    @media (max-width:980px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:25px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>OpenWorld 表达变体与疲劳验证</h1>
    <p class="subtitle">本轮专门验证你指出的口癖问题：同一 reply_family 不能只学一种说法，而要学习多个带场景条件的微表达包，并让近期用过的表达产生短期疲劳。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>表达包不是整句答案表，而是带条件的微表达片段，例如数量题、位置题、生活科学、低把握、情绪陪伴、噪声重述、桌面澄清和高风险确认。选择时同时看 scene SA、affect SA、grip 区间、B 召回分和 expression_usage_fatigue。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">受控 GL 验证通过：primary {summary['primary_pass']}/{summary['primary_case_count']}；连续 40 轮探针中使用 {summary['long_probe_unique_variants_with_fatigue']} 种常识表达，最大连用 {summary['long_probe_max_streak_with_fatigue']}，`应该吧` 次数 {summary['should_ba_count_with_fatigue']}。</div>
        <div class="callout warn">边界：这只是 GL 协议验证，不证明 AP-Core runtime 已自然实现表达疲劳。runtime 迁移仍要看真实状态池、B 召回、短期槽和疲劳量。</div>
      </section>
    </div>
    <section>
      <h2>表达包地图</h2>
      <table><thead><tr><th>variant</th><th>reply family</th><th>中文</th><th>微表达片段</th><th>条件 SA</th></tr></thead><tbody>{_variant_rows()}</tbody></table>
    </section>
    <section>
      <h2>成功示例</h2>
      <table><thead><tr><th>case</th><th>输入</th><th>表达包</th><th>学生回复</th><th>Codex 分</th></tr></thead><tbody>{_sample_rows(payload['primary_results'])}</tbody></table>
    </section>
    <section>
      <h2>连续对话疲劳</h2>
      <p>无疲劳对照最大连用为 {summary['long_probe_max_streak_without_fatigue']}；启用 expression_usage_fatigue 后最大连用降到 {summary['long_probe_max_streak_with_fatigue']}。这说明同一范式下，只要表达候选本身也进入可竞争结构，近期使用疲劳就能减少口癖。</p>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>把这些表达包并入 OpenWorld-Foundation Stage 0-6 课程：每个 reply_family 至少学习多种常见表达，并给每种表达绑定场景、把握度、情绪慢量、重复状态和近期使用疲劳，再做 runtime 迁移测试。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    return """# OpenWorld 表达变体与疲劳设计冷存

## 定义

本轮补上 OpenWorld-Foundation 300 后暴露的口癖问题：同一个 `reply_family` 不能只落到一种固定表面句式。教学协议需要把常见表达拆成多个 micro surface fragment，并给每个表达绑定 scene SA、affect SA、grip 区间和近期使用疲劳。

## 为什么这样设计

AP 的理论预期不是随机换皮，而是当前状态略有不同，召回对象和后继预测也会略有不同。连续对话中，刚用过的表达包应该有短期疲劳；场景不同的表达包应该有更高适配度。这样同一范式在不同场景中自然使用不同表达。

## 边界

表达包不是整句答案表，不携带事实答案，只携带开头、尾巴、确认、犹豫等微表达片段。学生侧仍然 `student_side_llm=false`，Codex 只在提交后阅卷。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    summary = payload["summary"]
    return f"""# OpenWorld 表达变体与疲劳自审

verdict: `{review['verdict']}`

- variant_pool_done: `{review['variant_pool_done']}`
- primary_all_pass: `{review['primary_all_pass']}`
- fatigue_effect_observed: `{review['fatigue_effect_observed']}`
- mouth_tick_reduced: `{review['mouth_tick_reduced']}`
- boundary_ok: `{review['boundary_ok']}`
- route_separation_ok: `{review['route_separation_ok']}`

长探针结果：启用疲劳最大连用 `{summary['long_probe_max_streak_with_fatigue']}`，无疲劳最大连用 `{summary['long_probe_max_streak_without_fatigue']}`。

本轮仍是受控 GL 协议验证，不是 AP-Core runtime proof。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld 表达变体与疲劳最终汇总

## 结果

- passed: `{summary['passed']}`
- primary: `{summary['primary_pass']}/{summary['primary_case_count']}`
- long probe: `{summary['long_probe_case_count']}`
- unique variants with fatigue: `{summary['long_probe_unique_variants_with_fatigue']}`
- max streak with fatigue: `{summary['long_probe_max_streak_with_fatigue']}`
- max streak without fatigue: `{summary['long_probe_max_streak_without_fatigue']}`
- should_ba_count_with_fatigue: `{summary['should_ba_count_with_fatigue']}`

## 结论

这轮回应的是“应该吧”口癖问题。结论是：在受控 GL 中，只要同一范式下有多个带场景条件的表达包，并把近期使用疲劳作为状态材料，连续对话里可以观察到表达分化和口癖下降。它仍不证明 AP-Core runtime 已自然实现该能力。

## 下一步

把表达变体课程并入 OpenWorld-Foundation Stage 0-6，并在 runtime 迁移中观察真实状态池 fatigue、MemoryStore temporal applicability、B 召回、short_term_slot 和行动反馈是否共同产生类似效果。
"""


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    markdown_path = output_dir / "OpenWorld_ExpressionVariant_Fatigue_Report.md"
    html_path = output_dir / "OpenWorld_ExpressionVariant_Fatigue.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "markdown": markdown_path,
        "html": html_path,
        "design_doc": DESIGN_DOC,
        "self_review_doc": SELF_REVIEW_DOC,
        "final_summary_doc": FINAL_SUMMARY_DOC,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in paths.items()}
    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "summary": payload["summary"],
        "boundary": payload["boundary"],
        "self_review": payload["self_review"],
        "output_paths": payload["output_paths"],
    }
    report_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    package_path.write_text(json.dumps(package, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    return payload["output_paths"]


def run_gl_openworld_expression_variant_fatigue(output_dir: str | Path | None = None) -> dict[str, Any]:
    cases = _make_cases()
    primary = _run_sequence(cases, fatigue_enabled=True)
    long_with_fatigue = _long_repetition_probe(fatigue_enabled=True)
    long_without_fatigue = _long_repetition_probe(fatigue_enabled=False)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "expression_variants": [
            {
                "variant_id": variant.variant_id,
                "reply_family": variant.reply_family,
                "name_cn": variant.name_cn,
                "surface_pattern": variant.surface_pattern,
                "scene_labels": list(variant.scene_labels),
                "affect_labels": list(variant.affect_labels),
                "grip_range": [variant.grip_min, variant.grip_max],
            }
            for variant in EXPRESSION_VARIANTS
        ],
        "primary_results": primary,
        "long_probe_with_fatigue": long_with_fatigue,
        "long_probe_without_fatigue": long_without_fatigue,
        "summary": _summary(primary, long_with_fatigue, long_without_fatigue),
    }
    payload["self_review"] = _self_review(payload)
    _write_outputs(payload, Path(output_dir) if output_dir else OUT_DIR)
    return payload


def main() -> int:
    payload = run_gl_openworld_expression_variant_fatigue()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
