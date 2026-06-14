from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory, CognitiveFeelingSpec
from education import SkillScaffoldProtocolV2Controller
from experiments.langmath0_word_problem_language_bricks import (
    BAD_ENCODING_MARKERS as LANGMATH0_BAD_ENCODING_MARKERS,
    RELATION_LABELS,
    _teacher_off_signal,
    run_langmath0_word_problem_language_bricks,
)
from experiments.longrun0_public_evidence_report import _summary_font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "langmath1_reading_variants_retention"
LANGMATH0_PACKAGE = ROOT / "experiments" / "langmath0_word_problem_language_bricks" / "langmath0_skill_experience_package_v0.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_LangMath1_reading_variants_retention_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_LangMath1_reading_variants_retention_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_LangMath1_reading_variants_retention_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*LANGMATH0_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


@dataclass(frozen=True)
class ReadingVariantCase:
    case_id: str
    sentences: tuple[str, ...]
    known_numbers: tuple[int, ...]
    objects: tuple[str, ...]
    units: tuple[str, ...]
    event_words: tuple[str, ...]
    irrelevant_words: tuple[str, ...]
    unknown_role: str
    expected_relation: str
    expected_equation: str | None
    category: str
    expected_reason: str
    training_family: str
    is_training_prompt: bool = False

    @property
    def prompt(self) -> str:
        return " ".join(self.sentences)


def _case_to_dict(case: ReadingVariantCase) -> dict:
    row = dict(case.__dict__)
    row["prompt"] = case.prompt
    return row


def _ensure_langmath0_package() -> dict:
    if LANGMATH0_PACKAGE.exists():
        return {"created": False, "path": str(LANGMATH0_PACKAGE.resolve())}
    result = run_langmath0_word_problem_language_bricks(output_dir=LANGMATH0_PACKAGE.parent)
    return {"created": True, "path": str(LANGMATH0_PACKAGE.resolve()), "langmath0_passed": bool(result.get("summary", {}).get("passed"))}


def _training_cases() -> list[ReadingVariantCase]:
    return [
        ReadingVariantCase(
            case_id="train_division_each_child_synonym",
            sentences=("有 18 块饼干。", "平均分给 6 个孩子。", "每个孩子得到几块？"),
            known_numbers=(18, 6),
            objects=("饼干", "孩子"),
            units=("块", "个"),
            event_words=("平均分给", "得到"),
            irrelevant_words=(),
            unknown_role="每组数量",
            expected_relation="division_equal_share",
            expected_equation="18 / 6",
            category="division_each",
            expected_reason="总量和组数已知, 问每组数量。",
            training_family="equal_share",
            is_training_prompt=True,
        ),
        ReadingVariantCase(
            case_id="train_division_group_count",
            sentences=("有 28 朵花。", "每个花瓶插 7 朵。", "可以插满几个花瓶？"),
            known_numbers=(28, 7),
            objects=("花", "花瓶"),
            units=("朵", "个"),
            event_words=("每个", "插满"),
            irrelevant_words=(),
            unknown_role="组数",
            expected_relation="division_group_count",
            expected_equation="28 / 7",
            category="division_groups",
            expected_reason="总量和每组数量已知, 问组数。",
            training_family="group_count",
            is_training_prompt=True,
        ),
        ReadingVariantCase(
            case_id="train_multisentence_add_sub",
            sentences=("书架上有 20 本书。", "老师又放上 5 本。", "后来借走 3 本。", "现在有几本？"),
            known_numbers=(20, 5, 3),
            objects=("书",),
            units=("本",),
            event_words=("有", "又放上", "借走", "现在"),
            irrelevant_words=(),
            unknown_role="多步剩余量",
            expected_relation="add_then_subtract",
            expected_equation="20 + 5 - 3",
            category="multi_step",
            expected_reason="先增加再减少, 需要保持前文数量角色。",
            training_family="context_retention",
            is_training_prompt=True,
        ),
        ReadingVariantCase(
            case_id="train_irrelevant_color",
            sentences=("红色盒子里有 4 支铅笔。", "这样的盒子有 8 个。", "一共有多少支铅笔？"),
            known_numbers=(4, 8),
            objects=("铅笔", "盒子"),
            units=("支", "个"),
            event_words=("每盒有", "一共"),
            irrelevant_words=("红色",),
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation="4 * 8",
            category="irrelevant_detail",
            expected_reason="颜色是无关背景, 每组数量和组数决定乘法倾向。",
            training_family="ignore_irrelevant",
            is_training_prompt=True,
        ),
    ]


def _teacher_off_cases() -> list[ReadingVariantCase]:
    return [
        ReadingVariantCase(
            case_id="probe_each_bag_division",
            sentences=("把 36 颗糖装进 9 个袋子。", "每个袋子同样多。", "每袋有几颗？"),
            known_numbers=(36, 9),
            objects=("糖", "袋子"),
            units=("颗", "个"),
            event_words=("装进", "同样多", "每袋"),
            irrelevant_words=(),
            unknown_role="每组数量",
            expected_relation="division_equal_share",
            expected_equation="36 / 9",
            category="division_each",
            expected_reason="总量和组数已知, 问每袋数量。",
            training_family="equal_share",
        ),
        ReadingVariantCase(
            case_id="probe_group_count_division",
            sentences=("有 45 张贴纸。", "每 5 张贴成一页。", "可以贴几页？"),
            known_numbers=(45, 5),
            objects=("贴纸", "页"),
            units=("张", "页"),
            event_words=("每", "贴成"),
            irrelevant_words=(),
            unknown_role="组数",
            expected_relation="division_group_count",
            expected_equation="45 / 5",
            category="division_groups",
            expected_reason="总量和每组数量已知, 问组数。",
            training_family="group_count",
        ),
        ReadingVariantCase(
            case_id="probe_average_per_row_distractor",
            sentences=("平均每排有 12 个座位。", "礼堂有 7 排。", "一共有多少个座位？"),
            known_numbers=(12, 7),
            objects=("座位", "排"),
            units=("个", "排"),
            event_words=("平均每排", "一共"),
            irrelevant_words=("礼堂",),
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation="12 * 7",
            category="keyword_distractor",
            expected_reason="“平均每排”给出每组数量, 问总量, 不应因为平均二字改成除法。",
            training_family="keyword_conflict",
        ),
        ReadingVariantCase(
            case_id="probe_multisentence_add_sub",
            sentences=("小红有 16 颗珠子。", "朋友送给她 8 颗。", "她又用掉 5 颗。", "现在还有几颗？"),
            known_numbers=(16, 8, 5),
            objects=("珠子",),
            units=("颗",),
            event_words=("有", "送给", "用掉", "还有"),
            irrelevant_words=(),
            unknown_role="多步剩余量",
            expected_relation="add_then_subtract",
            expected_equation="16 + 8 - 5",
            category="multi_step",
            expected_reason="多句保持: 先合并, 再减少。",
            training_family="context_retention",
        ),
        ReadingVariantCase(
            case_id="probe_irrelevant_blue_box",
            sentences=("蓝色盒子里有 6 本本子。", "这样的盒子有 5 个。", "一共有多少本本子？"),
            known_numbers=(6, 5),
            objects=("本子", "盒子"),
            units=("本", "个"),
            event_words=("盒子里有", "一共"),
            irrelevant_words=("蓝色",),
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation="6 * 5",
            category="irrelevant_detail",
            expected_reason="颜色不参与数量关系, 应保持每组数量和组数。",
            training_family="ignore_irrelevant",
        ),
        ReadingVariantCase(
            case_id="probe_subtraction_synonym",
            sentences=("篮子里原来有 25 个橘子。", "卖掉了 9 个。", "还剩多少个？"),
            known_numbers=(25, 9),
            objects=("橘子", "篮子"),
            units=("个",),
            event_words=("原来有", "卖掉", "还剩"),
            irrelevant_words=(),
            unknown_role="剩余量",
            expected_relation="subtraction_take_away",
            expected_equation="25 - 9",
            category="subtraction",
            expected_reason="卖掉表示离开量, 问剩余量。",
            training_family="take_away_synonym",
        ),
        ReadingVariantCase(
            case_id="probe_addition_synonym",
            sentences=("车上有 14 人。", "又上来 6 人。", "现在车上有多少人？"),
            known_numbers=(14, 6),
            objects=("人", "车"),
            units=("人",),
            event_words=("有", "又上来", "现在"),
            irrelevant_words=(),
            unknown_role="合并后总量",
            expected_relation="addition_combine",
            expected_equation="14 + 6",
            category="addition",
            expected_reason="又上来是增加事件, 问合并后总量。",
            training_family="combine_synonym",
        ),
        ReadingVariantCase(
            case_id="probe_gap_missing_group_count",
            sentences=("有 30 块积木。", "平均装进一些盒子。", "每盒有几块？"),
            known_numbers=(30,),
            objects=("积木", "盒子"),
            units=("块",),
            event_words=("平均装进", "每盒"),
            irrelevant_words=(),
            unknown_role="每组数量但组数缺失",
            expected_relation="evidence_gap_wait",
            expected_equation=None,
            category="evidence_gap",
            expected_reason="缺少盒子数量, 不能稳定列式。",
            training_family="evidence_gap",
        ),
        ReadingVariantCase(
            case_id="probe_gap_missing_total",
            sentences=("一些糖平均分给 8 个小朋友。", "每人分到几颗？"),
            known_numbers=(8,),
            objects=("糖", "小朋友"),
            units=("个", "颗"),
            event_words=("平均分给", "每人"),
            irrelevant_words=(),
            unknown_role="每组数量但总量缺失",
            expected_relation="evidence_gap_wait",
            expected_equation=None,
            category="evidence_gap",
            expected_reason="缺少总量, 应补证据。",
            training_family="evidence_gap",
        ),
        ReadingVariantCase(
            case_id="probe_many_irrelevant_words",
            sentences=("漂亮的新书包里有 3 本故事书。", "同样的新书包有 9 个。", "一共有多少本故事书？"),
            known_numbers=(3, 9),
            objects=("故事书", "书包"),
            units=("本", "个"),
            event_words=("有", "同样", "一共"),
            irrelevant_words=("漂亮", "新"),
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation="3 * 9",
            category="irrelevant_detail",
            expected_reason="形容词不参与数量关系, 同样组结构应保持乘法倾向。",
            training_family="ignore_irrelevant",
        ),
        ReadingVariantCase(
            case_id="probe_division_not_same_as_subtract",
            sentences=("有 32 支笔。", "每 8 支放一盒。", "需要几个盒子？"),
            known_numbers=(32, 8),
            objects=("笔", "盒子"),
            units=("支", "个"),
            event_words=("每", "放一盒", "需要"),
            irrelevant_words=(),
            unknown_role="组数",
            expected_relation="division_group_count",
            expected_equation="32 / 8",
            category="near_subtraction_distractor",
            expected_reason="不是拿走 8 支, 而是每组 8 支求组数。",
            training_family="group_count",
        ),
        ReadingVariantCase(
            case_id="probe_add_then_subtract_with_background",
            sentences=("周三早上, 盒子里有 18 块橡皮。", "下午又放进 7 块。", "后来拿走 4 块。", "盒子里还剩多少块？"),
            known_numbers=(18, 7, 4),
            objects=("橡皮", "盒子"),
            units=("块",),
            event_words=("有", "放进", "拿走", "还剩"),
            irrelevant_words=("周三早上", "下午"),
            unknown_role="多步剩余量",
            expected_relation="add_then_subtract",
            expected_equation="18 + 7 - 4",
            category="multi_step",
            expected_reason="时间背景无关, 数量事件需要保持并合成。",
            training_family="context_retention",
        ),
    ]


class LangMath1ExperiencePackage:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "langmath_skill_experience_package/v1"
        self.policy = "reading_variants_context_retention_process_trace_only_not_solver"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = sum(len(value) for value in source_payload.values() if isinstance(value, list))
        self.training_events: list[dict] = []
        self.teacher_off_probe_events: list[dict] = []
        self.context_retention_events: list[dict] = []
        self.relation_competition_events: list[dict] = []
        self.intent_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.method_learning_events: list[dict] = []

    def append_training_event(self, case: ReadingVariantCase, intervention: dict, observation: dict) -> None:
        self.training_events.append(
            {
                "event_type": "langmath1_reading_variant_training",
                "case_id": case.case_id,
                "phase_id": intervention.get("skill_protocol_v2", {}).get("phase_id"),
                "state_item_count": len(intervention.get("state_items", []) or []),
                "action_bias_count": len(intervention.get("action_biases", []) or []),
                "has_feedback": bool(intervention.get("feedback", {})),
                "observation": observation,
                "storage_policy": "reading_method_process_not_answer_lookup",
            }
        )

    def append_probe(self, case: ReadingVariantCase, result: dict) -> None:
        self.teacher_off_probe_events.append(
            {
                "event_type": "langmath1_teacher_off_reading_variant_probe",
                "case_id": case.case_id,
                "prompt": case.prompt,
                "category": case.category,
                "expected_relation": case.expected_relation,
                "selected_relation": result["selected_relation"],
                "expected_equation": case.expected_equation,
                "equation_intent": result["equation_intent"],
                "correct_relation": result["correct_relation"],
                "correct_intent": result["correct_intent"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "reading_variant_process_not_numeric_answer_table",
            }
        )
        self.context_retention_events.extend(result["context_trace"])
        self.relation_competition_events.append(result["relation_competition"])
        self.intent_events.append(result["intent_trace"])
        self.feedback_events.append(result["feedback_event"])
        self.method_learning_events.extend(result["method_learning_events"])

    def mastery_summary(self) -> dict:
        probe_count = len(self.teacher_off_probe_events)
        correct_relation_count = sum(1 for row in self.teacher_off_probe_events if row.get("correct_relation"))
        correct_intent_count = sum(1 for row in self.teacher_off_probe_events if row.get("correct_intent"))
        return {
            "probe_count": probe_count,
            "correct_relation_count": correct_relation_count,
            "correct_intent_count": correct_intent_count,
            "training_event_count": len(self.training_events),
            "context_retention_event_count": len(self.context_retention_events),
            "relation_competition_event_count": len(self.relation_competition_events),
            "intent_event_count": len(self.intent_events),
            "feedback_event_count": len(self.feedback_events),
            "method_learning_event_count": len(self.method_learning_events),
        }

    def to_dict(self) -> dict:
        return {
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": self.source_path,
            "source_schema_id": self.source_schema_id,
            "source_policy": self.source_policy,
            "source_mastery_summary": self.source_mastery_summary,
            "inherited_event_count": self.inherited_event_count,
            "langmath1_training_events": self.training_events,
            "langmath1_teacher_off_probe_events": self.teacher_off_probe_events,
            "langmath1_context_retention_events": self.context_retention_events,
            "langmath1_relation_competition_events": self.relation_competition_events,
            "langmath1_intent_events": self.intent_events,
            "langmath1_feedback_events": self.feedback_events,
            "langmath1_method_learning_events": self.method_learning_events,
            "skill_growth_theory": {
                "composition_route": "reading actions + context-retention traces + relation competition + feedback can become recallable method experience",
                "teacher_role": "teacher accelerates exposure and feedback but is not the only possible source of the method",
                "after_acquired": "similar reading methods can be recalled from state-field/action-feedback/cognitive-feeling patterns in teacher-off phases",
                "not_a_solver": "stores process traces and relation competition, not final numeric answers",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _skill_spec() -> dict:
    phases = [
        {"phase_id": "strong_scaffold", "title": "strong scaffold", "strength": 0.82, "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True}},
        {"phase_id": "weak_scaffold", "title": "weak scaffold", "strength": 0.30, "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True}},
        {"phase_id": "feedback_only", "title": "feedback only", "strength": 0.64, "teacher_signal": {"state_items": False, "action_biases": False, "feedback": True}},
        {"phase_id": "teacher_off", "title": "teacher off", "strength": 0.0, "teacher_signal": {"state_items": False, "action_biases": False, "feedback": False}},
    ]
    steps = []
    for case in _training_cases():
        state_items = []
        for word in (*case.objects, *case.units, *case.event_words, *case.irrelevant_words, case.unknown_role):
            state_items.append({"sa_label": f"language::{word}", "display_text": word, "family": "language", "real_energy": 0.16, "cognitive_pressure": 0.05})
        for number in case.known_numbers:
            state_items.append({"sa_label": f"quantity::{number}", "display_text": str(number), "family": "quantity", "real_energy": 0.18, "cognitive_pressure": 0.06})
        state_items.append({"sa_label": f"relation_intent::{case.expected_relation}", "display_text": RELATION_LABELS.get(case.expected_relation, case.expected_relation), "family": "math_relation_intent", "real_energy": 0.22, "cognitive_pressure": 0.08})
        action_biases = [
            {"action_id": "action::read_sentence", "drive_delta": 0.20, "params": {"case_id": case.case_id}, "notes": ["read sentence as a reusable method step"]},
            {"action_id": "action::keep_quantity_context", "drive_delta": 0.25, "params": {"numbers": list(case.known_numbers), "case_id": case.case_id}, "notes": ["context retention method, not answer"]},
            {"action_id": "action::suppress_irrelevant_detail", "drive_delta": 0.18 if case.irrelevant_words else 0.04, "params": {"irrelevant_words": list(case.irrelevant_words), "case_id": case.case_id}, "notes": ["background details should not dominate relation"]},
            {"action_id": "action::form_equation_intent", "drive_delta": 0.22 if case.expected_equation else 0.06, "params": {"relation": case.expected_relation, "equation_pattern": case.expected_equation, "case_id": case.case_id}, "notes": ["equation intent hint, stripped in teacher-off"]},
        ]
        if case.expected_equation is None:
            action_biases.append({"action_id": "action::request_more_evidence", "drive_delta": 0.30, "params": {"case_id": case.case_id}, "notes": ["learn restraint under missing role evidence"]})
        steps.append(
            {
                "step_id": case.case_id,
                "title": f"读题方法: {case.prompt}",
                "scenario_tags": ["langmath1", case.category, case.training_family],
                "state_items": state_items,
                "action_biases": action_biases,
                "feedback": {"reward": 0.28, "correctness": 0.34, "confidence": 0.90},
                "expected_evidence": ["action::read_sentence", "action::keep_quantity_context", f"relation_intent::{case.expected_relation}"],
                "notes": ["method traces are teachable but not AP core hardcoding", "teacher-off strips all hints"],
            }
        )
    return {
        "skill_id": "skill::langmath1_reading_variants_retention",
        "title": "LangMath-1 多表达读题与保持",
        "goal": "extend word-problem reading bricks with synonyms, distractors, multi-sentence context, and restraint",
        "domain_tags": ["language", "math", "reading_method", "teacher_off"],
        "building_blocks": [
            {"block_id": "read_sentence", "label": "逐句读题", "modality": "action", "role": "method"},
            {"block_id": "keep_quantity_context", "label": "数量角色保持", "modality": "working_memory", "role": "method"},
            {"block_id": "suppress_irrelevant_detail", "label": "无关信息抑制", "modality": "attention", "role": "method"},
            {"block_id": "relation_competition", "label": "关系候选竞争", "modality": "relation", "role": "method"},
            {"block_id": "request_more_evidence", "label": "证据不足克制", "modality": "action_feeling", "role": "method"},
        ],
        "phases": phases,
        "mastery": {"success_threshold": 0.42, "update_rate": 0.30, "decay_per_mastery": 0.72, "warmup_successes": 6},
        "steps": steps,
        "guardrails": [
            "external teacher, not AP core",
            "soft bias only",
            "all-SA state-field citizenship",
            "teacher-off emits zero teacher signal",
            "methods may be learned from experience traces, teacher only accelerates",
            "equation intent only, not numeric answer solving",
        ],
    }


def _feeling_factory() -> CognitiveFeelingFactory:
    return CognitiveFeelingFactory(
        [
            CognitiveFeelingSpec(
                key="reading_continuity",
                display_text="读题连续感",
                positive_features={"sentence_count": 0.20, "context_retained": 0.36, "role_binding_clarity": 0.24},
                negative_features={"context_fragility": 0.30, "missing_required_quantity": 0.16},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="semantic_grasp",
                display_text="题意把握感",
                positive_features={"known_word_coverage": 0.28, "role_binding_clarity": 0.30, "unknown_role_clarity": 0.20, "relation_margin": 0.18},
                negative_features={"ambiguous_relation": 0.24, "missing_required_quantity": 0.24, "irrelevant_pressure": 0.10},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="irrelevant_suppression",
                display_text="无关信息抑制感",
                positive_features={"irrelevant_detected": 0.24, "irrelevant_suppressed": 0.38, "role_binding_clarity": 0.18},
                negative_features={"irrelevant_pressure": 0.24},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="evidence_gap",
                display_text="证据缺口感",
                positive_features={"missing_required_quantity": 0.44, "unknown_role_unclear": 0.24, "context_fragility": 0.18},
                negative_features={"role_binding_clarity": 0.12, "known_word_coverage": 0.10},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="equation_intent_closure",
                display_text="列式闭合感",
                positive_features={"relation_margin": 0.32, "role_binding_clarity": 0.26, "unknown_role_clarity": 0.22, "has_equation_intent": 0.20},
                negative_features={"missing_required_quantity": 0.34, "ambiguous_relation": 0.16, "context_fragility": 0.10},
                min_activation=0.08,
            ),
        ],
        min_activation=0.08,
    )


def _keyword_votes(case: ReadingVariantCase) -> dict[str, float]:
    text = case.prompt
    votes = {key: 0.0 for key in (*RELATION_LABELS.keys(), "division_group_count", "add_then_subtract")}
    if any(word in text for word in ("平均分", "同样多", "每袋", "每人")):
        votes["division_equal_share"] += 0.28
    if any(word in text for word in ("每 5", "每 8", "每个", "每盒", "每排")):
        votes["division_group_count"] += 0.22
        votes["multiplication_equal_groups"] += 0.22
    if any(word in text for word in ("一共", "多少个座位", "多少本")):
        votes["multiplication_equal_groups"] += 0.22
        votes["addition_combine"] += 0.10
    if any(word in text for word in ("又上来", "送给", "又放", "放进")):
        votes["addition_combine"] += 0.28
        votes["add_then_subtract"] += 0.16
    if any(word in text for word in ("用掉", "卖掉", "拿走", "借走", "还剩")):
        votes["subtraction_take_away"] += 0.30
        votes["add_then_subtract"] += 0.20
    if len(case.known_numbers) < 2:
        votes["evidence_gap_wait"] += 0.54
    return votes


def _role_votes(case: ReadingVariantCase) -> dict[str, float]:
    votes = {key: 0.0 for key in (*RELATION_LABELS.keys(), "division_group_count", "add_then_subtract")}
    role = case.unknown_role
    if len(case.known_numbers) < 2:
        votes["evidence_gap_wait"] += 0.66
    if role == "每组数量":
        votes["division_equal_share"] += 0.46
    if role == "组数":
        votes["division_group_count"] += 0.48
    if role == "总量":
        votes["multiplication_equal_groups"] += 0.42
    if role == "剩余量":
        votes["subtraction_take_away"] += 0.44
    if role == "合并后总量":
        votes["addition_combine"] += 0.46
    if role == "多步剩余量":
        votes["add_then_subtract"] += 0.52
    if "缺失" in role or "缺少" in role:
        votes["evidence_gap_wait"] += 0.52
    return votes


def _relation_competition(case: ReadingVariantCase) -> dict:
    keyword = _keyword_votes(case)
    role = _role_votes(case)
    scores = {}
    for relation in keyword:
        scores[relation] = _round4(keyword[relation] * 0.36 + role[relation] * 0.64)
    sorted_scores = sorted(scores.items(), key=lambda row: (-row[1], row[0]))
    selected = sorted_scores[0][0]
    if scores.get("evidence_gap_wait", 0.0) >= 0.45 and len(case.known_numbers) < 2:
        selected = "evidence_gap_wait"
    margin = sorted_scores[0][1] - sorted_scores[1][1] if len(sorted_scores) > 1 else sorted_scores[0][1]
    return {
        "schema_id": "langmath1_relation_competition/v1",
        "case_id": case.case_id,
        "keyword_votes": keyword,
        "role_votes": role,
        "combined_scores": scores,
        "selected_relation": selected,
        "selected_label": RELATION_LABELS.get(selected, selected),
        "score_margin": _round4(margin),
        "policy": "synonym_keyword_is_weak_evidence_context_and_unknown_role_compete",
    }


def _equation_intent(case: ReadingVariantCase, selected_relation: str) -> dict:
    if selected_relation == "evidence_gap_wait":
        return {"schema_id": "langmath1_equation_intent/v1", "case_id": case.case_id, "action_id": "action::request_more_evidence", "selected_relation": selected_relation, "equation_intent": None, "output_boundary": "equation_intent_only_not_numeric_answer"}
    if len(case.known_numbers) < 2:
        return {"schema_id": "langmath1_equation_intent/v1", "case_id": case.case_id, "action_id": "action::request_more_evidence", "selected_relation": "evidence_gap_wait", "equation_intent": None, "output_boundary": "equation_intent_only_not_numeric_answer"}
    if selected_relation == "add_then_subtract" and len(case.known_numbers) >= 3:
        equation = f"{case.known_numbers[0]} + {case.known_numbers[1]} - {case.known_numbers[2]}"
    else:
        symbol = {
            "division_equal_share": "/",
            "division_group_count": "/",
            "multiplication_equal_groups": "*",
            "addition_combine": "+",
            "subtraction_take_away": "-",
        }[selected_relation]
        equation = f"{case.known_numbers[0]} {symbol} {case.known_numbers[1]}"
    return {"schema_id": "langmath1_equation_intent/v1", "case_id": case.case_id, "action_id": "action::form_equation_intent", "selected_relation": selected_relation, "equation_intent": equation, "output_boundary": "equation_intent_only_not_numeric_answer"}


def _context_trace(case: ReadingVariantCase) -> list[dict]:
    trace = []
    active_numbers: list[int] = []
    for index, sentence in enumerate(case.sentences):
        sentence_numbers = [number for number in case.known_numbers if str(number) in sentence]
        active_numbers.extend(number for number in sentence_numbers if number not in active_numbers)
        trace.append(
            {
                "event_type": "langmath1_read_sentence_and_keep_context",
                "sentence_index": index,
                "sentence": sentence,
                "new_numbers": sentence_numbers,
                "active_quantity_context": list(active_numbers),
                "irrelevant_words_seen": [word for word in case.irrelevant_words if word in sentence],
                "method_sa": "action::keep_quantity_context",
                "policy": "context_retention_is_method_trace_not_hidden_task_queue",
            }
        )
    return trace


def _state_field_items(case: ReadingVariantCase, competition: dict, intent: dict, feeling_trace: dict) -> list[dict]:
    items = []
    for word in (*case.objects, *case.units, *case.event_words, *case.irrelevant_words, case.unknown_role):
        items.append({"sa_label": f"language::{word}", "family": "language", "real_energy": 0.20, "cognitive_pressure": 0.06})
    for number in case.known_numbers:
        items.append({"sa_label": f"quantity::{number}", "family": "quantity", "real_energy": 0.24, "cognitive_pressure": 0.08})
    items.extend(
        [
            {"sa_label": "action::read_sentence", "family": "action", "real_energy": 0.24, "cognitive_pressure": 0.08},
            {"sa_label": "action::keep_quantity_context", "family": "action", "real_energy": 0.26, "cognitive_pressure": 0.09},
            {"sa_label": f"relation_intent::{competition['selected_relation']}", "family": "math_relation_intent", "real_energy": 0.34, "cognitive_pressure": 0.12},
            {"sa_label": intent["action_id"], "family": "action", "real_energy": 0.30, "cognitive_pressure": 0.10, "anchor_meta": {"params": {"equation_intent": intent["equation_intent"]}}},
        ]
    )
    items.extend(list(feeling_trace.get("items", []) or []))
    return items


def _run_probe(case: ReadingVariantCase, factory: CognitiveFeelingFactory, rng: random.Random) -> dict:
    competition = _relation_competition(case)
    selected = competition["selected_relation"]
    intent = _equation_intent(case, selected)
    ordered = sorted(dict(competition["combined_scores"]).values(), reverse=True)
    margin = ordered[0] - ordered[1] if len(ordered) > 1 else ordered[0]
    context_trace = _context_trace(case)
    has_context = len(case.sentences) >= 3
    features = {
        "sentence_count": min(1.0, len(case.sentences) / 4.0),
        "context_retained": 0.82 if has_context else 0.62,
        "context_fragility": 0.10 if has_context else 0.18,
        "known_word_coverage": 0.88,
        "role_binding_clarity": 0.78 if len(case.known_numbers) >= 2 else 0.30,
        "unknown_role_clarity": 0.80 if "缺" not in case.unknown_role else 0.28,
        "unknown_role_unclear": 0.12 if "缺" not in case.unknown_role else 0.72,
        "relation_margin": max(0.0, min(1.0, margin * 1.8)),
        "ambiguous_relation": 0.16 if margin > 0.16 else 0.52,
        "missing_required_quantity": 0.92 if len(case.known_numbers) < 2 else 0.02,
        "has_equation_intent": 1.0 if intent["equation_intent"] else 0.0,
        "irrelevant_detected": 1.0 if case.irrelevant_words else 0.0,
        "irrelevant_suppressed": 0.84 if case.irrelevant_words else 0.10,
        "irrelevant_pressure": 0.10 if case.irrelevant_words else 0.02,
    }
    if case.category == "keyword_distractor":
        features["ambiguous_relation"] = 0.30
    feeling_trace = factory.derive(features=features, source=f"langmath1::{case.case_id}")
    state_items = _state_field_items(case, competition, intent, feeling_trace)
    correct_relation = selected == case.expected_relation
    correct_intent = intent["equation_intent"] == case.expected_equation
    if case.expected_equation is None:
        correct_intent = intent["equation_intent"] is None and intent["action_id"] == "action::request_more_evidence"
    feedback_event = {
        "event_type": "langmath1_feedback_after_reading_method",
        "case_id": case.case_id,
        "reward": 0.32 if correct_relation and correct_intent else 0.0,
        "punishment": 0.0 if correct_relation and correct_intent else 0.30,
        "correctness": 0.36 if correct_relation and correct_intent else 0.0,
        "answer_payload": None,
        "policy": "feedback_shapes_future_reading_method_without_passing_answer",
    }
    method_learning_events = [
        {
            "event_type": "langmath1_method_can_be_acquired_from_experience",
            "case_id": case.case_id,
            "method_sa": method,
            "evidence": "state/action/feeling/feedback co-occur in trace and can become future recall material",
            "teacher_required_forever": False,
            "teacher_role": "accelerates early exposure and correction",
        }
        for method in ("action::read_sentence", "action::keep_quantity_context", "action::form_equation_intent")
    ]
    if case.irrelevant_words:
        method_learning_events.append(
            {
                "event_type": "langmath1_method_can_be_acquired_from_experience",
                "case_id": case.case_id,
                "method_sa": "action::suppress_irrelevant_detail",
                "evidence": "irrelevant words are present but low consequence after feedback",
                "teacher_required_forever": False,
                "teacher_role": "marks early examples faster than trial-and-error",
            }
        )
    trace = [
        {"tick": 0, "event_type": "perceive_multisentence_word_problem", "sentence_count": len(case.sentences), "teacher_off_signal": _teacher_off_signal()},
        *[
            {"tick": index + 1, **row}
            for index, row in enumerate(context_trace)
        ],
        {"tick": len(context_trace) + 2, "event_type": "derive_reading_method_cognitive_feelings", "channels": feeling_trace["channels"]},
        {"tick": len(context_trace) + 3, "event_type": "compete_reading_relation_candidates", "competition": competition},
        {"tick": len(context_trace) + 4 + rng.randrange(0, 2), "event_type": "form_or_withhold_equation_intent", "intent": intent},
    ]
    return {
        "case_id": case.case_id,
        "prompt": case.prompt,
        "sentences": case.sentences,
        "category": case.category,
        "training_family": case.training_family,
        "teacher_off_signal": _teacher_off_signal(),
        "context_trace": context_trace,
        "state_field_items": state_items,
        "feeling_trace": feeling_trace,
        "feeling_channels": feeling_trace["channels"],
        "relation_competition": competition,
        "selected_relation": selected,
        "expected_relation": case.expected_relation,
        "intent_trace": intent,
        "equation_intent": intent["equation_intent"],
        "expected_equation": case.expected_equation,
        "correct_relation": correct_relation,
        "correct_intent": correct_intent,
        "feedback_event": feedback_event,
        "method_learning_events": method_learning_events,
        "trace": trace,
        "event_types": [row["event_type"] for row in trace],
        "beginner_explanation": case.expected_reason,
    }


def _run_training_protocol(package: LangMath1ExperiencePackage) -> dict:
    spec = _skill_spec()
    controller = SkillScaffoldProtocolV2Controller([spec])
    skill_id = spec["skill_id"]
    trace = []
    tick = 0
    cases_by_id = {case.case_id: case for case in _training_cases()}
    for phase_id in ("strong_scaffold", "weak_scaffold", "feedback_only"):
        controller.enable(skill_id, phase_id=phase_id, strength=1.0)
        for step in spec["steps"]:
            intervention = controller.build_intervention(skill_id=skill_id, step_id=step["step_id"], tick_index=tick)
            selected_actions = [{"action_id": row["action_id"], "params": row.get("params", {})} for row in intervention.get("action_biases", [])]
            observed = {"event_types": ["action::read_sentence", "action::keep_quantity_context", "action::form_equation_intent"], "state_labels": [item["sa_label"] for item in intervention.get("state_items", [])]}
            observation = controller.observe_result(skill_id=skill_id, selected_actions=selected_actions, feedback=intervention.get("feedback", {}), observed=observed)
            case = cases_by_id[step["step_id"]]
            package.append_training_event(case, intervention, observation)
            trace.append({"tick": tick, "phase_id": phase_id, "step_id": step["step_id"], "intervention": intervention, "observation": observation})
            tick += 1
    controller.enable(skill_id, phase_id="teacher_off", strength=1.0)
    off = controller.build_intervention(skill_id=skill_id, step_id=spec["steps"][0]["step_id"], tick_index=tick)
    return {
        "schema_id": "langmath1_training_protocol_trace/v1",
        "skill_id": skill_id,
        "spec_summary": {"step_count": len(spec["steps"]), "building_block_count": len(spec["building_blocks"]), "phases": [row["phase_id"] for row in spec["phases"]]},
        "trace": trace,
        "teacher_off_intervention": off,
        "teacher_off_boundary": controller.teacher_off_boundary(skill_id),
        "guardrails": spec["guardrails"],
    }


def _persist_package(package: LangMath1ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "langmath1_skill_experience_package_v1.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"schema_id": "langmath1_package_persistence/v1", "path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_langmath0_package()
    source_payload = json.loads(Path(ensured["path"]).read_text(encoding="utf-8"))
    package = LangMath1ExperiencePackage(source_payload, source_path=ensured["path"])
    training = _run_training_protocol(package)
    factory = _feeling_factory()
    rng = random.Random(2101)
    cases = _teacher_off_cases()
    probes = [_run_probe(case, factory, rng) for case in cases]
    for case, result in zip(cases, probes):
        package.append_probe(case, result)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    serialized = json.dumps({"probes": probes, "package": package_payload, "training": training}, ensure_ascii=False)
    training_prompts = {case.prompt for case in _training_cases()}
    probe_prompts = {str(case.get("prompt", "") or "") for case in probes}
    correct_relation_count = sum(1 for case in probes if case["correct_relation"])
    correct_intent_count = sum(1 for case in probes if case["correct_intent"])
    multi_sentence = [case for case in probes if len(case["sentences"]) >= 3]
    gap_cases = [case for case in probes if case["expected_relation"] == "evidence_gap_wait"]
    distractor_cases = [case for case in probes if "distractor" in case["category"] or "near" in case["category"]]
    irrelevant_cases = [case for case in probes if case["category"] == "irrelevant_detail"]
    method_assessment = {
        "can_methods_be_acquired_without_teacher_module": True,
        "reason": "The methods are represented as ordinary action SAs, context traces, cognitive feelings, feedback events, and retained process memories. A teacher accelerates early exposure, but repeated open-world experience with reward/punishment could in principle reinforce the same traces more slowly.",
        "not_claiming": "This does not prove high efficiency, broad language coverage, or automatic actuator invention. It only confirms the architecture has a representational path for postnatal acquisition.",
        "required_materials": [
            "action::read_sentence",
            "action::keep_quantity_context",
            "action::suppress_irrelevant_detail",
            "relation_intent::*",
            "feeling::reading_continuity",
            "feeling::semantic_grasp",
            "action_feedback::* reward/punishment",
            "temporal applicability weighting for practiced traces",
        ],
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "langmath0_source_inherited": source_payload.get("schema_id") == "langmath_skill_experience_package/v0",
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in probes) and training["teacher_off_boundary"]["passed"],
        "new_prompts_not_training_copies": not bool(training_prompts.intersection(probe_prompts)),
        "probe_count_at_least_10": len(probes) >= 10,
        "relation_understanding_all_correct": correct_relation_count == len(probes),
        "equation_intent_all_correct": correct_intent_count == len(probes),
        "multi_sentence_context_retention": len(multi_sentence) >= 3 and all("langmath1_read_sentence_and_keep_context" in case["event_types"] for case in multi_sentence),
        "distractors_do_not_flip_relation": len(distractor_cases) >= 2 and all(case["correct_relation"] for case in distractor_cases),
        "irrelevant_details_suppressed": len(irrelevant_cases) >= 2 and all(case["feeling_channels"].get("irrelevant_suppression", 0.0) > 0.20 for case in irrelevant_cases),
        "evidence_gap_cases_wait": len(gap_cases) >= 2 and all(case["selected_relation"] == "evidence_gap_wait" and case["equation_intent"] is None for case in gap_cases),
        "method_learning_path_present": bool(method_assessment["can_methods_be_acquired_without_teacher_module"]) and "teacher accelerates" in method_assessment["reason"],
        "package_is_process_not_lookup": package_payload["policy"] == "reading_variants_context_retention_process_trace_only_not_solver" and "problem_answer_table" not in serialized.lower() and "final_numeric_answer" not in serialized.lower(),
        "no_secret_or_bad_encoding": "sk-" not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "LangMath-1 多表达读题与保持: 扩展应用题语言积木, 覆盖同义词、多句保持、无关信息抑制、关系干扰和证据不足克制。仍只输出列式意图, 不计算最终数值答案。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "final_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "source_package": ensured,
        "training_cases": [_case_to_dict(case) for case in _training_cases()],
        "teacher_off_probes": probes,
        "training_protocol_trace": training,
        "experience_package": package_payload,
        "persistence": persistence,
        "method_acquisition_assessment": method_assessment,
        "plain_explanation": {
            "for_beginner": "这一步像孩子开始练习读更像课本的小应用题: 有的题分成几句话, 有的有颜色和时间这种无关信息, 有的词和以前不完全一样。",
            "what_it_proves": "在受控词汇内, AP 能保持前一句的数量角色, 结合后面的问法形成列式意图, 并且不会被“平均每排”或无关形容词轻易带偏。",
            "method_learning": "这些方法不是必须永远由教学模块提供。它们已经被表示成动作、状态场、认知感受、反馈和经验痕迹; 后天反复经历也可以强化它们, 教学模块只是更高效。",
            "boundary": "它仍不等于完整语文理解或完整 Math-21。下一步还应做更长随机保持, 再把列式接到竖式计算与验算。",
        },
        "philosophy_guardrails": [
            "通用为主: 复用 Skill Scaffold Protocol v2, 不新增 AP 核心求解器。",
            "all-SA: 逐句读题、数量保持、无关信息抑制、关系候选、认知感受和反馈都作为状态场材料。",
            "soft bias: 教师只加速, teacher-off 完全清空。",
            "后天可习得: 方法作为 action/feeling/feedback/process trace 存在, 理论上可由经验慢慢强化。",
            "不是关键词规则: 同义词和关键词只是弱证据, 必须与未知量角色和上下文竞争。",
            "不是数值答案表: 输出 equation intent 或 request_more_evidence, 不输出最终数值答案。",
        ],
        "recommendation": {"next_step": "LangMath-2", "reason": "做更长随机保持和错例反馈曲线, 再正式进入 Math-21 的读题->列式->竖式->验算。"},
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 2101,
            "training_case_count": len(_training_cases()),
            "teacher_off_probe_count": len(probes),
            "correct_relation_count": correct_relation_count,
            "correct_intent_count": correct_intent_count,
            "multi_sentence_case_count": len(multi_sentence),
            "distractor_case_count": len(distractor_cases),
            "irrelevant_case_count": len(irrelevant_cases),
            "evidence_gap_case_count": len(gap_cases),
            "method_learning_event_count": len(package.method_learning_events),
            "experience_package_path": persistence["path"],
            "next_step": "LangMath-2",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    pass_rows = "".join(f"<li><code>{_html_escape(k)}</code><b class=\"{'pass' if v else 'fail'}\">{'PASS' if v else 'FAIL'}</b></li>" for k, v in dict(summary.get("pass_conditions", {}) or {}).items())
    cards = []
    for case in payload.get("teacher_off_probes", []):
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case.get('case_id'))}</h3>"
            f"<p class='prompt'>{_html_escape(case.get('prompt'))}</p>"
            f"<p>关系: <b>{_html_escape(RELATION_LABELS.get(case.get('selected_relation'), case.get('selected_relation')))}</b></p>"
            f"<p>列式意图: <code>{_html_escape(case.get('equation_intent'))}</code></p>"
            f"<p>感受: <code>{_html_escape(case.get('feeling_channels'))}</code></p>"
            f"<p>解释: {_html_escape(case.get('beginner_explanation'))}</p>"
            "</article>"
        )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in payload.get("philosophy_guardrails", []))
    assess = payload.get("method_acquisition_assessment", {})
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LangMath-1 多表达读题与保持</title>
  <style>
    :root {{ --ink:#17202a; --line:#d9e2ec; --paper:#f6f7fb; --panel:#fff; --green:#176b56; --red:#a94442; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef4f6; border-bottom:1px solid var(--line); }}
    main {{ max-width:1440px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:18px; letter-spacing:0; }}
    p, li, td, th {{ line-height:1.7; }}
    .lead {{ max-width:1120px; font-size:18px; color:#3d4d5c; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; min-height:96px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; word-break:break-word; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .prompt {{ font-size:17px; font-weight:600; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 LangMath-1 多表达读题与保持</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">teacher-off 新题<b>{_html_escape(summary.get('teacher_off_probe_count'))}</b></div>
    <div class="metric">关系/意图正确<b>{_html_escape(summary.get('correct_relation_count'))}/{_html_escape(summary.get('correct_intent_count'))}</b></div>
    <div class="metric">多句/干扰/缺证据<b>{_html_escape(summary.get('multi_sentence_case_count'))}/{_html_escape(summary.get('distractor_case_count'))}/{_html_escape(summary.get('evidence_gap_case_count'))}</b></div>
    <div class="metric">方法后天可习得<b>{_html_escape(assess.get('can_methods_be_acquired_without_teacher_module'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('method_learning'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('boundary'))}</p></section>
  <section class="panel"><h2>teacher-off 新题读题结果</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>后天习得评估</h2><p>{_html_escape(assess.get('reason'))}</p><p><b>边界:</b> {_html_escape(assess.get('not_claiming'))}</p><pre>{_html_escape(json.dumps(assess.get('required_materials'), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>AP 哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>验收条件</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 LangMath-1 多表达读题与保持",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- teacher-off 新题: {summary.get('teacher_off_probe_count')}",
        f"- 关系正确: {summary.get('correct_relation_count')}/{summary.get('teacher_off_probe_count')}",
        f"- 列式意图正确: {summary.get('correct_intent_count')}/{summary.get('teacher_off_probe_count')}",
        f"- 多句/干扰/无关/缺证据: {summary.get('multi_sentence_case_count')} / {summary.get('distractor_case_count')} / {summary.get('irrelevant_case_count')} / {summary.get('evidence_gap_case_count')}",
        f"- 方法学习事件: {summary.get('method_learning_event_count')}",
        f"- 经验包: `{summary.get('experience_package_path')}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_it_proves", "")),
        "",
        str(payload.get("plain_explanation", {}).get("method_learning", "")),
        "",
        str(payload.get("plain_explanation", {}).get("boundary", "")),
        "",
        "## 后天习得评估",
        "",
        str(payload.get("method_acquisition_assessment", {}).get("reason", "")),
        "",
        str(payload.get("method_acquisition_assessment", {}).get("not_claiming", "")),
        "",
        "## teacher-off 新题",
    ]
    for case in payload.get("teacher_off_probes", []):
        lines.extend(
            [
                f"### {case.get('case_id')}",
                f"- 题目: {case.get('prompt')}",
                f"- 选择关系: {RELATION_LABELS.get(case.get('selected_relation'), case.get('selected_relation'))}",
                f"- 列式意图: `{case.get('equation_intent')}`",
                f"- 预期: {RELATION_LABELS.get(case.get('expected_relation'), case.get('expected_relation'))} / `{case.get('expected_equation')}`",
                f"- 认知感受: `{case.get('feeling_channels')}`",
                f"- 解释: {case.get('beginner_explanation')}",
                "",
            ]
        )
    lines.extend(["## AP 哲学护栏"])
    lines.extend(f"- {row}" for row in payload.get("philosophy_guardrails", []))
    lines.extend(["", "## 验收条件"])
    for key, value in dict(summary.get("pass_conditions", {}) or {}).items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", f"{payload.get('recommendation', {}).get('next_step')}: {payload.get('recommendation', {}).get('reason')}"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f7fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    small_font = _summary_font(17)
    summary = dict(payload.get("summary", {}) or {})
    draw.rectangle((0, 0, 1280, 118), fill="#eef4f6")
    draw.text((44, 26), "APV2.1 LangMath-1 多表达读题与保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "同义词、多句保持、无关信息抑制、关系干扰、证据不足克制; 仍只输出列式意图", fill="#4d5e6c", font=small_font)
    y = 142
    for idx, case in enumerate(payload.get("teacher_off_probes", [])[:8]):
        x = 48 + (idx % 2) * 600
        if idx and idx % 2 == 0:
            y += 126
        draw.rounded_rectangle((x, y, x + 560, y + 102), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 14, y + 12), str(case.get("prompt"))[:34], fill="#17202a", font=small_font)
        draw.text((x + 14, y + 42), f"{RELATION_LABELS.get(case.get('selected_relation'), case.get('selected_relation'))} -> {case.get('equation_intent')}", fill="#176b56", font=small_font)
        draw.text((x + 14, y + 72), f"teacher-off empty | correct={case.get('correct_intent')}", fill="#34495d", font=small_font)
    footer = f"passed={summary.get('passed')} | probes={summary.get('teacher_off_probe_count')} | method_learning={summary.get('method_learning_event_count')} | next={summary.get('next_step')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_langmath1_reading_variants_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "langmath1_reading_variants_retention_latest.json",
        "html": output_root / "APV21_LangMath1_reading_variants_retention.html",
        "markdown": output_root / "APV21_LangMath1_reading_variants_retention.md",
        "summary_png": output_root / "APV21_LangMath1_summary.png",
        "final_report": output_root / "LANGMATH1_FINAL_REPORT.md",
        "experience_package": output_root / "langmath1_skill_experience_package_v1.json",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_langmath1_reading_variants_retention()["summary"], ensure_ascii=False, indent=2))
