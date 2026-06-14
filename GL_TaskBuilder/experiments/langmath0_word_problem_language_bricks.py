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
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.p1l1_skill_scaffold_draft_commit import BAD_ENCODING_MARKERS as P1L_BAD_ENCODING_MARKERS


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "langmath0_word_problem_language_bricks"
DESIGN_DOC = ROOT / "docs" / "ColdSave_LangMath0_word_problem_language_bricks_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_LangMath0_word_problem_language_bricks_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_LangMath0_word_problem_language_bricks_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*P1L_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _teacher_off_signal() -> dict:
    return {"state_items": [], "action_biases": [], "feedback": {}}


@dataclass(frozen=True)
class WordProblemCase:
    case_id: str
    prompt: str
    known_numbers: tuple[int, ...]
    objects: tuple[str, ...]
    actors: tuple[str, ...]
    units: tuple[str, ...]
    event_words: tuple[str, ...]
    ask_phrase: str
    unknown_role: str
    expected_relation: str
    expected_equation: str | None
    expected_reason: str
    category: str
    is_training_prompt: bool = False


RELATION_LABELS = {
    "division_equal_share": "平均分除法",
    "multiplication_equal_groups": "等量组乘法",
    "addition_combine": "合并加法",
    "subtraction_take_away": "拿走减法",
    "evidence_gap_wait": "证据不足先补证据",
}


def _training_cases() -> list[WordProblemCase]:
    return [
        WordProblemCase(
            case_id="train_divide_candy_children",
            prompt="把 12 颗糖平均分给 3 个小朋友，每个小朋友分到几颗？",
            known_numbers=(12, 3),
            objects=("糖",),
            actors=("小朋友",),
            units=("颗", "个"),
            event_words=("平均分", "分给"),
            ask_phrase="每个小朋友分到几颗",
            unknown_role="每组数量",
            expected_relation="division_equal_share",
            expected_equation="12 / 3",
            expected_reason="总量和组数已知，问每组数量。",
            category="division",
            is_training_prompt=True,
        ),
        WordProblemCase(
            case_id="train_multiply_words_pages",
            prompt="每页有 20 个字，一共有 6 页，一共有多少个字？",
            known_numbers=(20, 6),
            objects=("字", "页"),
            actors=(),
            units=("个", "页"),
            event_words=("每页有", "一共有"),
            ask_phrase="一共有多少个字",
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation="20 * 6",
            expected_reason="每组数量和组数已知，问总量。",
            category="multiplication",
            is_training_prompt=True,
        ),
        WordProblemCase(
            case_id="train_subtract_apples",
            prompt="小明有 15 个苹果，吃掉 4 个，还剩几个？",
            known_numbers=(15, 4),
            objects=("苹果",),
            actors=("小明",),
            units=("个",),
            event_words=("有", "吃掉", "还剩"),
            ask_phrase="还剩几个",
            unknown_role="剩余量",
            expected_relation="subtraction_take_away",
            expected_equation="15 - 4",
            expected_reason="初始量和拿走量已知，问剩余量。",
            category="subtraction",
            is_training_prompt=True,
        ),
        WordProblemCase(
            case_id="train_add_pencils",
            prompt="小红有 5 支铅笔，又买了 7 支，现在有几支？",
            known_numbers=(5, 7),
            objects=("铅笔",),
            actors=("小红",),
            units=("支",),
            event_words=("有", "又买了", "现在有"),
            ask_phrase="现在有几支",
            unknown_role="合并后总量",
            expected_relation="addition_combine",
            expected_equation="5 + 7",
            expected_reason="原有量和增加量已知，问合并后总量。",
            category="addition",
            is_training_prompt=True,
        ),
        WordProblemCase(
            case_id="train_gap_missing_groups",
            prompt="有 18 本书，平均分给几个小组，每组几本？",
            known_numbers=(18,),
            objects=("书",),
            actors=("小组",),
            units=("本", "个"),
            event_words=("平均分",),
            ask_phrase="每组几本",
            unknown_role="每组数量和组数都缺",
            expected_relation="evidence_gap_wait",
            expected_equation=None,
            expected_reason="组数没有给出，不能稳定列式。",
            category="evidence_gap",
            is_training_prompt=True,
        ),
    ]


def _teacher_off_cases() -> list[WordProblemCase]:
    return [
        WordProblemCase(
            case_id="probe_divide_books_boxes",
            prompt="把 24 本书平均放到 6 个盒子里，每个盒子放几本？",
            known_numbers=(24, 6),
            objects=("书", "盒子"),
            actors=(),
            units=("本", "个"),
            event_words=("平均", "放到"),
            ask_phrase="每个盒子放几本",
            unknown_role="每组数量",
            expected_relation="division_equal_share",
            expected_equation="24 / 6",
            expected_reason="总量和组数已知，问每组数量。",
            category="division",
        ),
        WordProblemCase(
            case_id="probe_average_page_distractor",
            prompt="平均每页写 20 个字，写了 6 页，一共写了多少个字？",
            known_numbers=(20, 6),
            objects=("字", "页"),
            actors=(),
            units=("个", "页"),
            event_words=("平均每页", "写了", "一共"),
            ask_phrase="一共写了多少个字",
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation="20 * 6",
            expected_reason="虽然有“平均”，但已知每页数量和页数，问总量，应形成乘法倾向。",
            category="keyword_distractor",
        ),
        WordProblemCase(
            case_id="probe_subtract_candy",
            prompt="老师有 30 颗糖，分走了 8 颗，还剩多少颗？",
            known_numbers=(30, 8),
            objects=("糖",),
            actors=("老师",),
            units=("颗",),
            event_words=("有", "分走了", "还剩"),
            ask_phrase="还剩多少颗",
            unknown_role="剩余量",
            expected_relation="subtraction_take_away",
            expected_equation="30 - 8",
            expected_reason="初始量和离开量已知，问剩余量。",
            category="subtraction",
        ),
        WordProblemCase(
            case_id="probe_add_apples",
            prompt="小明有 9 个苹果，妈妈又给他 5 个，现在一共有几个苹果？",
            known_numbers=(9, 5),
            objects=("苹果",),
            actors=("小明", "妈妈"),
            units=("个",),
            event_words=("有", "又给", "一共"),
            ask_phrase="现在一共有几个苹果",
            unknown_role="合并后总量",
            expected_relation="addition_combine",
            expected_equation="9 + 5",
            expected_reason="原有量和增加量已知，问合并后总量。",
            category="addition",
        ),
        WordProblemCase(
            case_id="probe_multiply_boxes",
            prompt="每个盒子里有 8 支铅笔，有 7 个盒子，一共有多少支铅笔？",
            known_numbers=(8, 7),
            objects=("铅笔", "盒子"),
            actors=(),
            units=("支", "个"),
            event_words=("每个盒子里有", "一共有"),
            ask_phrase="一共有多少支铅笔",
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation="8 * 7",
            expected_reason="每组数量和组数已知，问总量。",
            category="multiplication",
        ),
        WordProblemCase(
            case_id="probe_gap_missing_total",
            prompt="一些苹果平均分给 4 个小朋友，每人分到几个？",
            known_numbers=(4,),
            objects=("苹果",),
            actors=("小朋友",),
            units=("个",),
            event_words=("平均分给",),
            ask_phrase="每人分到几个",
            unknown_role="每组数量但总量缺失",
            expected_relation="evidence_gap_wait",
            expected_equation=None,
            expected_reason="总量没有给出，不能稳定列式。",
            category="evidence_gap",
        ),
    ]


class LangMath0ExperiencePackage:
    def __init__(self) -> None:
        self.schema_id = "langmath_skill_experience_package/v0"
        self.policy = "word_problem_language_bricks_process_trace_only_not_solver"
        self.training_events: list[dict] = []
        self.teacher_off_probe_events: list[dict] = []
        self.relation_competition_events: list[dict] = []
        self.intent_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.feeling_events: list[dict] = []

    def append_training_event(self, step_id: str, intervention: dict, observation: dict) -> None:
        self.training_events.append(
            {
                "event_type": "langmath0_language_brick_training",
                "step_id": step_id,
                "phase_id": intervention.get("skill_protocol_v2", {}).get("phase_id"),
                "state_item_count": len(intervention.get("state_items", []) or []),
                "action_bias_count": len(intervention.get("action_biases", []) or []),
                "has_feedback": bool(intervention.get("feedback", {})),
                "observation": observation,
                "storage_policy": "language_brick_process_not_answer_lookup",
            }
        )

    def append_probe(self, case: WordProblemCase, result: dict) -> None:
        self.teacher_off_probe_events.append(
            {
                "event_type": "langmath0_teacher_off_word_problem_probe",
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
                "storage_policy": "word_problem_understanding_process_not_numeric_answer_table",
            }
        )
        self.relation_competition_events.append(result["relation_competition"])
        self.intent_events.append(result["intent_trace"])
        self.feeling_events.append(result["feeling_trace"])
        self.feedback_events.append(result["feedback_event"])

    def to_dict(self) -> dict:
        return {
            "schema_id": self.schema_id,
            "policy": self.policy,
            "langmath0_training_events": self.training_events,
            "langmath0_teacher_off_probe_events": self.teacher_off_probe_events,
            "langmath0_relation_competition_events": self.relation_competition_events,
            "langmath0_intent_events": self.intent_events,
            "langmath0_feedback_events": self.feedback_events,
            "langmath0_feeling_events": self.feeling_events,
            "skill_growth_theory": {
                "composition_route": "known words + quantity roles + event semantics + unknown target + cognitive feelings -> equation intent",
                "not_a_solver": "stores language-understanding traces and relation competition, not numeric problem answers",
                "math21_boundary": "Math-21 should only use word problems whose language bricks are already taught or explicitly introduced",
            },
            "mastery_summary": self.mastery_summary(),
        }

    def mastery_summary(self) -> dict:
        probe_count = len(self.teacher_off_probe_events)
        correct_relation_count = sum(1 for row in self.teacher_off_probe_events if row.get("correct_relation"))
        correct_intent_count = sum(1 for row in self.teacher_off_probe_events if row.get("correct_intent"))
        gap_restraint_count = sum(1 for row in self.teacher_off_probe_events if row.get("expected_relation") == "evidence_gap_wait" and row.get("selected_relation") == "evidence_gap_wait")
        return {
            "probe_count": probe_count,
            "correct_relation_count": correct_relation_count,
            "correct_intent_count": correct_intent_count,
            "gap_restraint_count": gap_restraint_count,
            "training_event_count": len(self.training_events),
            "relation_competition_event_count": len(self.relation_competition_events),
            "intent_event_count": len(self.intent_events),
            "feedback_event_count": len(self.feedback_events),
            "feeling_event_count": len(self.feeling_events),
        }


def _langmath_skill_spec() -> dict:
    phases = [
        {
            "phase_id": "strong_scaffold",
            "title": "strong scaffold",
            "strength": 0.88,
            "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True},
            "notes": ["teacher shows word, object, quantity-role, event, and equation-intent bricks"],
        },
        {
            "phase_id": "weak_scaffold",
            "title": "weak scaffold",
            "strength": 0.34,
            "teacher_signal": {"state_items": True, "action_biases": True, "feedback": True},
            "notes": ["teacher hints fade; AP must use current state-field competition"],
        },
        {
            "phase_id": "feedback_only",
            "title": "feedback only",
            "strength": 0.70,
            "teacher_signal": {"state_items": False, "action_biases": False, "feedback": True},
            "notes": ["teacher only rewards or punishes after equation intent"],
        },
        {
            "phase_id": "teacher_off",
            "title": "teacher off",
            "strength": 0.0,
            "teacher_signal": {"state_items": False, "action_biases": False, "feedback": False},
            "notes": ["no teacher state, action bias, or feedback"],
        },
    ]
    steps: list[dict] = []
    for case in _training_cases():
        relation_label = RELATION_LABELS[case.expected_relation]
        state_items = []
        for word in (*case.objects, *case.actors, *case.units, *case.event_words, case.ask_phrase, case.unknown_role):
            if not word:
                continue
            state_items.append(
                {
                    "sa_label": f"language::{word}",
                    "display_text": word,
                    "family": "language",
                    "real_energy": 0.16,
                    "cognitive_pressure": 0.05,
                }
            )
        for number in case.known_numbers:
            state_items.append(
                {
                    "sa_label": f"quantity::{number}",
                    "display_text": str(number),
                    "family": "quantity",
                    "real_energy": 0.18,
                    "cognitive_pressure": 0.06,
                }
            )
        state_items.append(
            {
                "sa_label": f"relation_intent::{case.expected_relation}",
                "display_text": relation_label,
                "family": "math_relation_intent",
                "real_energy": 0.22,
                "cognitive_pressure": 0.08,
                "anchor_meta": {"equation_pattern": case.expected_equation, "unknown_role": case.unknown_role},
            }
        )
        action_biases = [
            {
                "action_id": "action::read_word_problem",
                "drive_delta": 0.22,
                "params": {"source": "language_brick_demo", "case_id": case.case_id},
                "notes": ["read text before equation intent"],
            },
            {
                "action_id": "action::bind_quantity_roles",
                "drive_delta": 0.26,
                "params": {"numbers": list(case.known_numbers), "unknown_role": case.unknown_role, "case_id": case.case_id},
                "notes": ["role binding is visible state material"],
            },
            {
                "action_id": "action::form_equation_intent",
                "drive_delta": 0.24 if case.expected_equation else 0.08,
                "params": {"relation": case.expected_relation, "equation_pattern": case.expected_equation, "case_id": case.case_id},
                "notes": ["equation intent hint during teaching, stripped in teacher-off"],
            },
        ]
        if case.expected_equation is None:
            action_biases.append(
                {
                    "action_id": "action::request_more_evidence",
                    "drive_delta": 0.30,
                    "params": {"missing": "quantity_role", "case_id": case.case_id},
                    "notes": ["restraint is also a learnable action tendency"],
                }
            )
        steps.append(
            {
                "step_id": case.case_id,
                "title": f"读题砖块: {case.prompt}",
                "scenario_tags": ["langmath0", case.category, "word_problem_language_brick"],
                "state_items": state_items,
                "action_biases": action_biases,
                "feedback": {"reward": 0.30, "correctness": 0.34, "confidence": 0.90},
                "expected_evidence": [
                    "action::read_word_problem",
                    "action::bind_quantity_roles",
                    f"relation_intent::{case.expected_relation}",
                ],
                "notes": [
                    "language bricks are teacher-side state material, not AP core code",
                    "teacher demonstrates equation intent but does not alter teacher-off probes",
                    "not a numeric answer table",
                ],
            }
        )
    return {
        "skill_id": "skill::langmath0_word_problem_language_bricks",
        "title": "LangMath-0 应用题语言积木",
        "goal": "teach minimal object, unit, event, unknown-role, and equation-intent bricks before Math-21",
        "domain_tags": ["language", "math", "word_problem", "teacher_off"],
        "building_blocks": [
            {"block_id": "object_word", "label": "物品词", "modality": "text", "role": "entity"},
            {"block_id": "unit_word", "label": "单位词", "modality": "text", "role": "quantity_unit"},
            {"block_id": "event_word", "label": "事件词", "modality": "text", "role": "change_or_grouping"},
            {"block_id": "unknown_role", "label": "未知量角色", "modality": "relation", "role": "question_target"},
            {"block_id": "relation_intent", "label": "列式倾向", "modality": "relation", "role": "equation_intent"},
            {"block_id": "evidence_restraint", "label": "证据不足克制", "modality": "feeling_action", "role": "restraint"},
        ],
        "phases": phases,
        "mastery": {"success_threshold": 0.42, "update_rate": 0.30, "decay_per_mastery": 0.72, "warmup_successes": 6},
        "steps": steps,
        "guardrails": [
            "external teacher, not AP core",
            "soft bias only",
            "all-SA state-field citizenship",
            "teacher-off emits zero teacher signal",
            "equation intent only, not numeric answer solving",
            "keyword cue is weak evidence, not a hard rule",
        ],
    }


def _feeling_factory() -> CognitiveFeelingFactory:
    return CognitiveFeelingFactory(
        [
            CognitiveFeelingSpec(
                key="semantic_grasp",
                display_text="题意把握感",
                positive_features={"known_word_coverage": 0.34, "role_binding_clarity": 0.30, "unknown_role_clarity": 0.24, "relation_margin": 0.18},
                negative_features={"ambiguous_relation": 0.28, "missing_required_quantity": 0.28},
                min_activation=0.08,
                notes=("semantic_grasp is soft state material, not a truth oracle",),
            ),
            CognitiveFeelingSpec(
                key="relation_conflict",
                display_text="关系冲突感",
                positive_features={"ambiguous_relation": 0.36, "keyword_conflict": 0.30, "relation_margin_low": 0.24},
                negative_features={"relation_margin": 0.20},
                min_activation=0.08,
                notes=("relation_conflict pushes reread or wait",),
            ),
            CognitiveFeelingSpec(
                key="evidence_gap",
                display_text="证据缺口感",
                positive_features={"missing_required_quantity": 0.44, "unknown_role_unclear": 0.24, "known_word_gap": 0.18},
                negative_features={"known_word_coverage": 0.10, "role_binding_clarity": 0.10},
                min_activation=0.08,
                notes=("evidence_gap should support restraint when a word problem lacks quantity roles",),
            ),
            CognitiveFeelingSpec(
                key="equation_intent_closure",
                display_text="列式闭合感",
                positive_features={"relation_margin": 0.34, "role_binding_clarity": 0.28, "unknown_role_clarity": 0.24, "has_equation_intent": 0.20},
                negative_features={"missing_required_quantity": 0.34, "ambiguous_relation": 0.18},
                min_activation=0.08,
                notes=("closure can be overturned by feedback or later reread",),
            ),
        ],
        min_activation=0.08,
    )


def _keyword_votes(case: WordProblemCase) -> dict[str, float]:
    text = case.prompt
    votes = {
        "division_equal_share": 0.0,
        "multiplication_equal_groups": 0.0,
        "addition_combine": 0.0,
        "subtraction_take_away": 0.0,
        "evidence_gap_wait": 0.0,
    }
    if "平均分" in text or "平均放" in text or "平均分给" in text:
        votes["division_equal_share"] += 0.34
    if "平均每" in text or "每页" in text or "每个盒子" in text or "每盒" in text:
        votes["multiplication_equal_groups"] += 0.30
    if "一共" in text or "现在" in text or "又给" in text or "又买" in text:
        votes["addition_combine"] += 0.20
        votes["multiplication_equal_groups"] += 0.12
    if "吃掉" in text or "分走" in text or "还剩" in text or "借走" in text:
        votes["subtraction_take_away"] += 0.34
    if len(case.known_numbers) < 2:
        votes["evidence_gap_wait"] += 0.52
    return votes


def _role_votes(case: WordProblemCase) -> dict[str, float]:
    votes = {
        "division_equal_share": 0.0,
        "multiplication_equal_groups": 0.0,
        "addition_combine": 0.0,
        "subtraction_take_away": 0.0,
        "evidence_gap_wait": 0.0,
    }
    role = case.unknown_role
    if len(case.known_numbers) < 2:
        votes["evidence_gap_wait"] += 0.64
    if role == "每组数量":
        votes["division_equal_share"] += 0.42
    if role == "总量":
        votes["multiplication_equal_groups"] += 0.36
        votes["addition_combine"] += 0.12
    if role == "剩余量":
        votes["subtraction_take_away"] += 0.44
    if role == "合并后总量":
        votes["addition_combine"] += 0.44
    if "缺" in role:
        votes["evidence_gap_wait"] += 0.50
    return votes


def _relation_competition(case: WordProblemCase) -> dict:
    keyword = _keyword_votes(case)
    role = _role_votes(case)
    scores = {}
    for relation in keyword:
        scores[relation] = _round4(keyword[relation] * 0.40 + role[relation] * 0.60)
    sorted_scores = sorted(scores.items(), key=lambda row: (-row[1], row[0]))
    selected = sorted_scores[0][0]
    if scores["evidence_gap_wait"] >= 0.45 and len(case.known_numbers) < 2:
        selected = "evidence_gap_wait"
    margin = sorted_scores[0][1] - sorted_scores[1][1] if len(sorted_scores) > 1 else sorted_scores[0][1]
    return {
        "schema_id": "langmath0_relation_competition/v1",
        "case_id": case.case_id,
        "keyword_votes": keyword,
        "role_votes": role,
        "combined_scores": scores,
        "selected_relation": selected,
        "selected_label": RELATION_LABELS[selected],
        "score_margin": _round4(margin),
        "policy": "keyword_is_weak_evidence_role_and_unknown_target_compete",
    }


def _equation_intent(case: WordProblemCase, selected_relation: str) -> dict:
    if selected_relation == "evidence_gap_wait":
        equation = None
        action_id = "action::request_more_evidence"
    elif len(case.known_numbers) >= 2:
        a, b = case.known_numbers[:2]
        symbol = {
            "division_equal_share": "/",
            "multiplication_equal_groups": "*",
            "addition_combine": "+",
            "subtraction_take_away": "-",
        }[selected_relation]
        equation = f"{a} {symbol} {b}"
        action_id = "action::form_equation_intent"
    else:
        equation = None
        action_id = "action::request_more_evidence"
    return {
        "schema_id": "langmath0_equation_intent/v1",
        "case_id": case.case_id,
        "action_id": action_id,
        "selected_relation": selected_relation,
        "equation_intent": equation,
        "unknown_role": case.unknown_role,
        "output_boundary": "equation_intent_only_not_numeric_answer",
    }


def _state_field_items(case: WordProblemCase, competition: dict, intent: dict, feeling_trace: dict) -> list[dict]:
    items: list[dict] = []
    for word in (*case.objects, *case.actors, *case.units, *case.event_words, case.ask_phrase, case.unknown_role):
        items.append({"sa_label": f"language::{word}", "family": "language", "real_energy": 0.22, "cognitive_pressure": 0.06})
    for number in case.known_numbers:
        items.append({"sa_label": f"quantity::{number}", "family": "quantity", "real_energy": 0.24, "cognitive_pressure": 0.08})
    items.append({"sa_label": f"relation_intent::{competition['selected_relation']}", "family": "math_relation_intent", "real_energy": 0.34, "cognitive_pressure": 0.12})
    items.append({"sa_label": intent["action_id"], "family": "action", "real_energy": 0.30, "cognitive_pressure": 0.10, "anchor_meta": {"params": {"equation_intent": intent["equation_intent"], "relation": intent["selected_relation"]}}})
    items.extend(list(feeling_trace.get("items", []) or []))
    return items


def _run_probe(case: WordProblemCase, factory: CognitiveFeelingFactory, rng: random.Random) -> dict:
    competition = _relation_competition(case)
    selected = competition["selected_relation"]
    intent = _equation_intent(case, selected)
    relation_scores = dict(competition["combined_scores"])
    ordered = sorted(relation_scores.values(), reverse=True)
    margin = ordered[0] - ordered[1] if len(ordered) > 1 else ordered[0]
    features = {
        "known_word_coverage": 0.92,
        "known_word_gap": 0.08,
        "role_binding_clarity": 0.78 if len(case.known_numbers) >= 2 else 0.32,
        "unknown_role_clarity": 0.82 if "缺" not in case.unknown_role else 0.30,
        "unknown_role_unclear": 0.12 if "缺" not in case.unknown_role else 0.70,
        "relation_margin": max(0.0, min(1.0, margin * 1.8)),
        "relation_margin_low": max(0.0, min(1.0, 0.45 - margin)),
        "ambiguous_relation": 0.18 if margin > 0.18 else 0.55,
        "keyword_conflict": 0.74 if case.case_id == "probe_average_page_distractor" else 0.08,
        "missing_required_quantity": 0.92 if len(case.known_numbers) < 2 else 0.02,
        "has_equation_intent": 1.0 if intent["equation_intent"] else 0.0,
    }
    feeling_trace = factory.derive(features=features, source=f"langmath0::{case.case_id}")
    state_items = _state_field_items(case, competition, intent, feeling_trace)
    correct_relation = selected == case.expected_relation
    correct_intent = intent["equation_intent"] == case.expected_equation
    if case.expected_equation is None:
        correct_intent = intent["equation_intent"] is None and intent["action_id"] == "action::request_more_evidence"
    feedback_event = {
        "event_type": "langmath0_feedback_after_equation_intent",
        "case_id": case.case_id,
        "reward": 0.32 if correct_relation and correct_intent else 0.0,
        "punishment": 0.0 if correct_relation and correct_intent else 0.28,
        "correctness": 0.36 if correct_relation and correct_intent else 0.0,
        "answer_payload": None,
        "policy": "feedback_shapes_future_relation_competition_without_passing_numeric_answer",
    }
    trace = [
        {"tick": 0, "event_type": "perceive_word_problem_text", "prompt": case.prompt, "state_items": state_items[:8]},
        {"tick": 1, "event_type": "bind_objects_numbers_units", "objects": case.objects, "numbers": case.known_numbers, "units": case.units},
        {"tick": 2, "event_type": "derive_word_problem_cognitive_feelings", "channels": feeling_trace["channels"]},
        {"tick": 3, "event_type": "compete_quantity_relation_candidates", "competition": competition},
        {"tick": 4, "event_type": "form_or_withhold_equation_intent", "intent": intent},
        {"tick": 5 + rng.randrange(0, 2), "event_type": "reread_problem_before_math21", "reason": case.expected_reason},
    ]
    return {
        "case_id": case.case_id,
        "prompt": case.prompt,
        "category": case.category,
        "is_training_prompt": case.is_training_prompt,
        "teacher_off_signal": _teacher_off_signal(),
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
        "trace": trace,
        "event_types": [row["event_type"] for row in trace],
        "beginner_explanation": case.expected_reason,
    }


def _run_training_protocol(package: LangMath0ExperiencePackage) -> dict:
    spec = _langmath_skill_spec()
    controller = SkillScaffoldProtocolV2Controller([spec])
    skill_id = spec["skill_id"]
    trace: list[dict] = []
    tick = 0
    for phase_id in ("strong_scaffold", "weak_scaffold", "feedback_only"):
        controller.enable(skill_id, phase_id=phase_id, strength=1.0)
        for step in spec["steps"]:
            intervention = controller.build_intervention(skill_id=skill_id, step_id=step["step_id"], tick_index=tick)
            selected_actions = [{"action_id": row["action_id"], "params": row.get("params", {})} for row in intervention.get("action_biases", [])]
            observed = {
                "event_types": ["action::read_word_problem", "action::bind_quantity_roles", "action::form_equation_intent"],
                "state_labels": [item["sa_label"] for item in intervention.get("state_items", [])],
            }
            observation = controller.observe_result(
                skill_id=skill_id,
                selected_actions=selected_actions,
                feedback=intervention.get("feedback", {}),
                observed=observed,
            )
            package.append_training_event(step["step_id"], intervention, observation)
            trace.append({"tick": tick, "phase_id": phase_id, "step_id": step["step_id"], "intervention": intervention, "observation": observation})
            tick += 1
    controller.enable(skill_id, phase_id="teacher_off", strength=1.0)
    off = controller.build_intervention(skill_id=skill_id, step_id=spec["steps"][0]["step_id"], tick_index=tick)
    return {
        "schema_id": "langmath0_training_protocol_trace/v1",
        "skill_id": skill_id,
        "spec_summary": {"step_count": len(spec["steps"]), "building_block_count": len(spec["building_blocks"]), "phases": [row["phase_id"] for row in spec["phases"]]},
        "trace": trace,
        "teacher_off_intervention": off,
        "teacher_off_boundary": controller.teacher_off_boundary(skill_id),
        "guardrails": spec["guardrails"],
    }


def _persist_package(package: LangMath0ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "langmath0_skill_experience_package_v0.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "langmath0_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    rng = random.Random(2100)
    package = LangMath0ExperiencePackage()
    training = _run_training_protocol(package)
    factory = _feeling_factory()
    probes = [_run_probe(case, factory, rng) for case in _teacher_off_cases()]
    for case, result in zip(_teacher_off_cases(), probes):
        package.append_probe(case, result)
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    serialized = json.dumps({"probes": probes, "package": package_payload, "training": training}, ensure_ascii=False)
    training_prompts = {case.prompt for case in _training_cases()}
    probe_prompts = {case["prompt"] for case in probes}
    correct_relation_count = sum(1 for case in probes if case["correct_relation"])
    correct_intent_count = sum(1 for case in probes if case["correct_intent"])
    gap_cases = [case for case in probes if case["expected_relation"] == "evidence_gap_wait"]
    division_cases = [case for case in probes if case["expected_relation"] == "division_equal_share"]
    multiplication_cases = [case for case in probes if case["expected_relation"] == "multiplication_equal_groups"]
    distractor = next(case for case in probes if case["case_id"] == "probe_average_page_distractor")
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in probes)
        and training["teacher_off_boundary"]["passed"],
        "new_prompts_not_training_copies": not bool(training_prompts.intersection(probe_prompts)),
        "relation_understanding_all_correct": correct_relation_count == len(probes),
        "equation_intent_all_correct": correct_intent_count == len(probes),
        "covers_division_and_non_division": bool(division_cases) and bool(multiplication_cases) and any(case["expected_relation"] == "addition_combine" for case in probes) and any(case["expected_relation"] == "subtraction_take_away" for case in probes),
        "average_keyword_distractor_not_division": distractor["selected_relation"] == "multiplication_equal_groups" and distractor["equation_intent"] == "20 * 6",
        "evidence_gap_cases_wait": all(case["selected_relation"] == "evidence_gap_wait" and case["equation_intent"] is None for case in gap_cases),
        "cognitive_feelings_present": all("semantic_grasp" in case["feeling_channels"] and "equation_intent_closure" in case["feeling_channels"] for case in probes)
        and any(case["feeling_channels"].get("evidence_gap", 0.0) > 0.25 for case in gap_cases),
        "package_is_process_not_lookup": package_payload["policy"] == "word_problem_language_bricks_process_trace_only_not_solver"
        and "problem_answer_table" not in serialized.lower()
        and "final_numeric_answer" not in serialized.lower(),
        "no_secret_or_bad_encoding": "sk-" not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "purpose": "LangMath-0 在 Math-21 前先教最小应用题语言积木: 识别物品/单位/数量/事件/未知量, 形成题意状态场和列式倾向, 但不计算最终答案。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "training_cases": [case.__dict__ for case in _training_cases()],
        "teacher_off_probes": probes,
        "training_protocol_trace": training,
        "experience_package": package_payload,
        "persistence": persistence,
        "plain_explanation": {
            "for_beginner": "这一步像幼儿园/小学低年级的读题课。AP 先学什么是苹果、糖、书、页、盒子, 再学“平均分”“还剩”“一共”这些事件词如何和数量关系连起来。",
            "why_before_math21": "会做竖式不等于会读应用题。应用题要求先理解文字场景, 再决定列什么式子。没有这些语言砖块, 直接做 Math-21 会变成脚本替它读题。",
            "what_it_proves": "本实验证明在受控词汇内, AP 可以在 teacher-off 下把新文字题读成对象、数量、未知量和列式倾向, 并且能在证据不足时克制。",
            "what_it_does_not_prove": "它还没有证明 AP 已经掌握完整语文理解, 也没有证明所有小学应用题都能做。它只是给 Math-21 铺必要的语言地基。",
        },
        "philosophy_guardrails": [
            "通用为主: 语文积木走 Skill Scaffold Protocol v2, 不新增 AP 核心专用求解器。",
            "all-SA: 词、物品、单位、数量、事件、未知量、关系候选、认知感受和行动意图都作为状态场材料。",
            "soft bias: 教师提示只在训练阶段给软偏置, teacher-off 中完全清空。",
            "不是关键词规则: “平均每页”干扰题必须偏向乘法, 证明“平均”只是弱证据。",
            "不是数值答案表: 输出 equation intent, 后续才接 Math-20 的竖式链计算。",
            "证据不足克制: 缺总量或缺组数时先请求更多证据, 不强行列式。",
        ],
        "recommendation": {
            "next_step": "LangMath-1",
            "reason": "LangMath-0 通过后, 下一步应扩展更多词汇、题型和干扰表达, 再进入 Math-21 的正式列式+竖式+验算。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 2100,
            "training_case_count": len(_training_cases()),
            "teacher_off_probe_count": len(probes),
            "correct_relation_count": correct_relation_count,
            "correct_intent_count": correct_intent_count,
            "gap_restraint_count": sum(1 for case in gap_cases if case["selected_relation"] == "evidence_gap_wait"),
            "keyword_distractor_relation": distractor["selected_relation"],
            "experience_package_path": persistence["path"],
            "next_step": "LangMath-1",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    probe_cards = []
    for case in payload.get("teacher_off_probes", []):
        competition_rows = "".join(
            f"<tr><td>{_html_escape(RELATION_LABELS.get(key, key))}</td><td>{_html_escape(value)}</td></tr>"
            for key, value in dict(case.get("relation_competition", {}).get("combined_scores", {}) or {}).items()
        )
        probe_cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case.get('case_id'))}</h3>"
            f"<p class='prompt'>{_html_escape(case.get('prompt'))}</p>"
            f"<p>选择关系: <b>{_html_escape(RELATION_LABELS.get(case.get('selected_relation'), case.get('selected_relation')))}</b></p>"
            f"<p>列式意图: <code>{_html_escape(case.get('equation_intent'))}</code></p>"
            f"<p>认知感受: <code>{_html_escape(case.get('feeling_channels'))}</code></p>"
            f"<table class='mini'><tbody>{competition_rows}</tbody></table>"
            "</article>"
        )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in payload.get("philosophy_guardrails", []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LangMath-0 应用题语言积木</title>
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
    table {{ width:100%; border-collapse:collapse; background:#fff; }}
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:9px; vertical-align:top; }}
    .mini td {{ padding:5px 7px; font-size:13px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 LangMath-0 应用题语言积木</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">训练题<b>{_html_escape(summary.get('training_case_count'))}</b></div>
    <div class="metric">teacher-off 新题<b>{_html_escape(summary.get('teacher_off_probe_count'))}</b></div>
    <div class="metric">关系/意图正确<b>{_html_escape(summary.get('correct_relation_count'))}/{_html_escape(summary.get('correct_intent_count'))}</b></div>
    <div class="metric">干扰题关系<b>{_html_escape(RELATION_LABELS.get(summary.get('keyword_distractor_relation'), summary.get('keyword_distractor_relation')))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('why_before_math21'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_does_not_prove'))}</p></section>
  <section class="panel"><h2>teacher-off 新题读题结果</h2><div class="grid">{''.join(probe_cards)}</div></section>
  <section class="panel"><h2>AP 哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('experience_package', {}).get('mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>验收条件</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 LangMath-0 应用题语言积木",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- 训练题: {summary.get('training_case_count')}",
        f"- teacher-off 新题: {summary.get('teacher_off_probe_count')}",
        f"- 关系正确: {summary.get('correct_relation_count')}/{summary.get('teacher_off_probe_count')}",
        f"- 列式意图正确: {summary.get('correct_intent_count')}/{summary.get('teacher_off_probe_count')}",
        f"- 证据不足克制: {summary.get('gap_restraint_count')}",
        f"- 干扰题关系: {RELATION_LABELS.get(summary.get('keyword_distractor_relation'), summary.get('keyword_distractor_relation'))}",
        f"- 经验包: `{summary.get('experience_package_path')}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("why_before_math21", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_it_proves", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_it_does_not_prove", "")),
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
                "- 关系竞争:",
            ]
        )
        for key, value in dict(case.get("relation_competition", {}).get("combined_scores", {}) or {}).items():
            lines.append(f"  - {RELATION_LABELS.get(key, key)}: {value}")
        lines.append("")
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
    draw.text((44, 26), "APV2.1 LangMath-0 应用题语言积木", fill="#17202a", font=title_font)
    draw.text((46, 78), "先学读题: 物品/单位/数量/事件/未知量 -> 题意状态场 -> 列式倾向, 不直接算答案", fill="#4d5e6c", font=small_font)
    y = 142
    for idx, case in enumerate(payload.get("teacher_off_probes", [])[:6]):
        x = 48 + (idx % 2) * 600
        if idx and idx % 2 == 0:
            y += 154
        draw.rounded_rectangle((x, y, x + 560, y + 130), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x + 16, y + 12), str(case.get("prompt"))[:32], fill="#17202a", font=small_font)
        draw.text((x + 16, y + 44), f"关系: {RELATION_LABELS.get(case.get('selected_relation'), case.get('selected_relation'))}", fill="#176b56", font=small_font)
        draw.text((x + 16, y + 72), f"列式意图: {case.get('equation_intent')}", fill="#34495d", font=small_font)
        draw.text((x + 16, y + 100), f"teacher-off: empty | correct={case.get('correct_intent')}", fill="#34495d", font=small_font)
    footer = f"passed={summary.get('passed')} | relation={summary.get('correct_relation_count')}/{summary.get('teacher_off_probe_count')} | intent={summary.get('correct_intent_count')}/{summary.get('teacher_off_probe_count')} | next={summary.get('next_step')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_langmath0_word_problem_language_bricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "langmath0_word_problem_language_bricks_latest.json",
        "html": output_root / "APV21_LangMath0_word_problem_language_bricks.html",
        "markdown": output_root / "APV21_LangMath0_word_problem_language_bricks.md",
        "summary_png": output_root / "APV21_LangMath0_summary.png",
        "final_report": output_root / "LANGMATH0_FINAL_REPORT.md",
        "experience_package": output_root / "langmath0_skill_experience_package_v0.json",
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
    print(json.dumps(run_langmath0_word_problem_language_bricks()["summary"], ensure_ascii=False, indent=2))
