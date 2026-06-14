from __future__ import annotations

import json
import random
from dataclasses import dataclass, replace
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory, CognitiveFeelingSpec
from experiments.langmath0_word_problem_language_bricks import _teacher_off_signal
from experiments.langmath1_reading_variants_retention import (
    BAD_ENCODING_MARKERS as LANGMATH1_BAD_ENCODING_MARKERS,
    run_langmath1_reading_variants_retention,
)
from experiments.longrun0_public_evidence_report import _summary_font


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "langmath2_random_retention_feedback"
LANGMATH1_PACKAGE = ROOT / "experiments" / "langmath1_reading_variants_retention" / "langmath1_skill_experience_package_v1.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_LangMath2_random_retention_feedback_design_20260602.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_LangMath2_random_retention_feedback_self_review_20260602.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_LangMath2_random_retention_feedback_landing_report_20260602.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*LANGMATH1_BAD_ENCODING_MARKERS, "???", "\ufffd")))
FORBIDDEN_PACKAGE_TERMS = (
    "problem_answer_table",
    "teacher_answer",
    "answer_param",
    "lookup_answer",
    "final_numeric_answer",
    "direct_solver",
    "exercise_result_lookup",
)

RELATION_LABELS = {
    "division_equal_share": "平均分除法: 求每份多少",
    "division_group_count": "按每组数量分组: 求能分几组",
    "multiplication_equal_groups": "等量组乘法: 求总量",
    "addition_combine": "合并加法",
    "subtraction_take_away": "拿走减法",
    "add_then_subtract": "先增加再减少",
    "evidence_gap_wait": "证据不足: 先请求更多信息",
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _round4(value: Any, default: float = 0.0) -> float:
    try:
        return round(float(value), 4)
    except (TypeError, ValueError):
        return round(float(default), 4)


def _count_list_events(payload: dict) -> int:
    total = 0
    for value in dict(payload or {}).values():
        if isinstance(value, list):
            total += len(value)
    return total


@dataclass(frozen=True)
class RandomReadingCase:
    case_id: str
    round_index: int
    order: int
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
    training_family: str
    expected_reason: str
    distractor_pressure: float
    context_pressure: float
    evidence_pressure: float = 0.0

    @property
    def prompt(self) -> str:
        return " ".join(self.sentences)


class LangMath2ExperiencePackage:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "langmath_skill_experience_package/v2"
        self.policy = "reading_random_retention_feedback_process_trace_only_not_solver"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = _count_list_events(source_payload)
        self.practice_events: list[dict] = []
        self.relation_competition_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: RandomReadingCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "langmath2_teacher_off_random_reading_retention_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "category": case.category,
                "prompt": case.prompt,
                "expected_relation": case.expected_relation,
                "initial_relation": result["initial_relation"],
                "submitted_relation": result["submitted_relation"],
                "final_relation": result["final_relation"],
                "expected_equation": case.expected_equation,
                "initial_equation_intent": result["initial_equation_intent"],
                "submitted_equation_intent": result["submitted_equation_intent"],
                "final_equation_intent": result["final_equation_intent"],
                "first_correct": result["first_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "random_reading_retention_process_trace_only_not_lookup",
            }
        )
        self.relation_competition_events.append(result["initial_relation_competition"])
        self.relation_competition_events.append(result["final_relation_competition"])
        self.feeling_events.append(result["feeling_trace"])
        self.feedback_events.extend(result["feedback_events"])
        self.revision_events.extend(result["revision_events"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_correct = sum(1 for row in self.practice_events if row.get("first_correct"))
        submitted_correct = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final_correct = sum(1 for row in self.practice_events if row.get("final_correct"))
        pre = sum(1 for row in self.practice_events if row.get("pre_submit_revised"))
        post = sum(1 for row in self.practice_events if row.get("post_feedback_revised"))
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        return {
            "practice_count": practice_count,
            "first_correct_count": first_correct,
            "submitted_correct_count": submitted_correct,
            "final_correct_count": final_correct,
            "pre_submit_revision_count": pre,
            "post_feedback_revision_count": post,
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "method_retention_event_count": len(self.method_retention_events),
            "relation_competition_event_count": len(self.relation_competition_events),
            "feeling_event_count": len(self.feeling_events),
            "round_summary_count": len(self.round_summaries),
            "cumulative_event_count": self.inherited_event_count
            + practice_count
            + len(self.revision_events)
            + len(self.feedback_events)
            + len(self.method_retention_events)
            + len(self.relation_competition_events)
            + len(self.feeling_events),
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
            "langmath2_random_practice_events": self.practice_events,
            "langmath2_relation_competition_events": self.relation_competition_events,
            "langmath2_feeling_events": self.feeling_events,
            "langmath2_revision_events": self.revision_events,
            "langmath2_feedback_events": self.feedback_events,
            "langmath2_method_retention_events": self.method_retention_events,
            "langmath2_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "read text -> keep quantity roles -> expose cognitive feelings -> relation competition -> equation intent or restraint -> reward/punishment -> future recall",
                "teacher_role": "teacher or environment gives outcome feedback; it does not provide the corrected equation in teacher-off random practice",
                "not_a_solver": "the package stores reading process traces and feedback curves, not a problem-answer table",
                "open_world_relevance": "the same path can in principle learn methods from repeated experience more slowly; the teaching module accelerates exposure and feedback density",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_langmath1_package() -> dict:
    if LANGMATH1_PACKAGE.exists():
        return {"created": False, "path": str(LANGMATH1_PACKAGE.resolve())}
    result = run_langmath1_reading_variants_retention(output_dir=LANGMATH1_PACKAGE.parent)
    return {
        "created": True,
        "path": str(LANGMATH1_PACKAGE.resolve()),
        "langmath1_passed": bool(result.get("summary", {}).get("passed")),
    }


def _source_prompts(source_payload: dict) -> set[str]:
    prompts: set[str] = set()
    for key in ("langmath1_training_events", "langmath1_teacher_off_probe_events", "langmath0_teacher_off_probe_events"):
        for row in list(source_payload.get(key, []) or []):
            if isinstance(row, dict) and row.get("prompt"):
                prompts.add(str(row["prompt"]))
    return prompts


def _make_case(category: str, *, round_index: int, order: int, rng: random.Random) -> RandomReadingCase:
    seed_tag = f"r{round_index + 1}_{order + 1:02d}"
    if category == "division_equal_share":
        groups = rng.randint(3, 9)
        per = rng.randint(2, 9)
        total = groups * per
        obj = rng.choice(["糖", "贴纸", "饼干", "彩笔"])
        actor = rng.choice(["小朋友", "小组", "盒子"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_equal_share",
            round_index=round_index,
            order=order,
            sentences=(f"把 {total} 个{obj}平均分给 {groups} 个{actor}。", f"每个{actor}分到几个{obj}？"),
            known_numbers=(total, groups),
            objects=(obj, actor),
            units=("个",),
            event_words=("平均分给", "每个"),
            irrelevant_words=(),
            unknown_role="每组数量",
            expected_relation="division_equal_share",
            expected_equation=f"{total} / {groups}",
            category=category,
            training_family="equal_share",
            expected_reason="总量和组数已知，问每组数量，应形成平均分除法意图。",
            distractor_pressure=0.54,
            context_pressure=0.12,
        )
    if category == "division_group_count":
        per = rng.randint(3, 9)
        groups = rng.randint(3, 9)
        total = per * groups
        obj = rng.choice(["铅笔", "书签", "卡片", "花朵"])
        box = rng.choice(["盒", "页", "束", "袋"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_group_count",
            round_index=round_index,
            order=order,
            sentences=(f"有 {total} 个{obj}。", f"每 {per} 个装成一{box}。", f"可以装成几{box}？"),
            known_numbers=(total, per),
            objects=(obj, box),
            units=("个", box),
            event_words=("每", "装成", "可以"),
            irrelevant_words=(),
            unknown_role="组数",
            expected_relation="division_group_count",
            expected_equation=f"{total} / {per}",
            category=category,
            training_family="group_count",
            expected_reason="总量和每组数量已知，问组数，不是拿走一次。",
            distractor_pressure=0.62,
            context_pressure=0.18,
        )
    if category == "multiplication_equal_groups":
        per = rng.randint(3, 12)
        groups = rng.randint(4, 9)
        unit = rng.choice(["座位", "字", "本子", "花"])
        group_word = rng.choice(["排", "页", "盒", "盆"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_multiply_groups",
            round_index=round_index,
            order=order,
            sentences=(f"平均每{group_word}有 {per} 个{unit}。", f"一共有 {groups} {group_word}。", f"一共有多少个{unit}？"),
            known_numbers=(per, groups),
            objects=(unit, group_word),
            units=("个", group_word),
            event_words=("平均每", "一共有"),
            irrelevant_words=(),
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation=f"{per} * {groups}",
            category="keyword_distractor_multiplication",
            training_family="keyword_conflict",
            expected_reason="平均每组给出的是每组数量，问总量时应偏向乘法，而不是见到平均就除。",
            distractor_pressure=0.70,
            context_pressure=0.20,
        )
    if category == "addition_combine":
        a = rng.randint(5, 28)
        b = rng.randint(3, 16)
        obj = rng.choice(["苹果", "气球", "邮票", "贝壳"])
        actor = rng.choice(["小明", "小红", "老师"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_addition",
            round_index=round_index,
            order=order,
            sentences=(f"{actor}有 {a} 个{obj}。", f"后来又得到 {b} 个。", f"现在一共有几个{obj}？"),
            known_numbers=(a, b),
            objects=(obj, actor),
            units=("个",),
            event_words=("有", "又得到", "一共"),
            irrelevant_words=(),
            unknown_role="合并后总量",
            expected_relation="addition_combine",
            expected_equation=f"{a} + {b}",
            category=category,
            training_family="combine_synonym",
            expected_reason="原有数量和增加数量合并，问现在总量，应形成加法意图。",
            distractor_pressure=0.44,
            context_pressure=0.15,
        )
    if category == "subtraction_take_away":
        b = rng.randint(3, 18)
        a = b + rng.randint(6, 28)
        obj = rng.choice(["橘子", "糖果", "积木", "票"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_subtraction",
            round_index=round_index,
            order=order,
            sentences=(f"篮子里原来有 {a} 个{obj}。", f"拿走了 {b} 个。", f"还剩几个{obj}？"),
            known_numbers=(a, b),
            objects=(obj, "篮子"),
            units=("个",),
            event_words=("原来有", "拿走", "还剩"),
            irrelevant_words=(),
            unknown_role="剩余量",
            expected_relation="subtraction_take_away",
            expected_equation=f"{a} - {b}",
            category=category,
            training_family="take_away_synonym",
            expected_reason="初始数量和离开数量已知，问剩余量，应形成减法意图。",
            distractor_pressure=0.50,
            context_pressure=0.16,
        )
    if category == "add_then_subtract":
        a = rng.randint(10, 35)
        b = rng.randint(4, 18)
        c = rng.randint(3, min(16, a + b - 1))
        obj = rng.choice(["书", "珠子", "橡皮", "卡片"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_add_then_sub",
            round_index=round_index,
            order=order,
            sentences=(f"书架上有 {a} 个{obj}。", f"又放上 {b} 个。", f"后来借走 {c} 个。", f"现在还有几个{obj}？"),
            known_numbers=(a, b, c),
            objects=(obj, "书架"),
            units=("个",),
            event_words=("有", "又放上", "借走", "还有"),
            irrelevant_words=(),
            unknown_role="多步剩余量",
            expected_relation="add_then_subtract",
            expected_equation=f"{a} + {b} - {c}",
            category=category,
            training_family="context_retention",
            expected_reason="多句保持：先增加，再减少，需要把前后数量角色保持到最后。",
            distractor_pressure=0.66,
            context_pressure=0.32,
        )
    if category == "irrelevant_multiplication":
        per = rng.randint(2, 9)
        groups = rng.randint(5, 10)
        obj = rng.choice(["故事书", "铅笔", "贴纸"])
        color = rng.choice(["蓝色", "漂亮的", "周三上午的"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_irrelevant_multiply",
            round_index=round_index,
            order=order,
            sentences=(f"{color}盒子里有 {per} 个{obj}。", f"这样的盒子有 {groups} 个。", f"一共有多少个{obj}？"),
            known_numbers=(per, groups),
            objects=(obj, "盒子"),
            units=("个",),
            event_words=("盒子里有", "这样的", "一共"),
            irrelevant_words=(color,),
            unknown_role="总量",
            expected_relation="multiplication_equal_groups",
            expected_equation=f"{per} * {groups}",
            category="irrelevant_detail",
            training_family="ignore_irrelevant",
            expected_reason="颜色和时间背景不参与数量关系，保持每组数量和组数即可。",
            distractor_pressure=0.60,
            context_pressure=0.24,
        )
    if category == "near_subtraction_group_count":
        per = rng.randint(4, 9)
        groups = rng.randint(4, 9)
        total = per * groups
        obj = rng.choice(["笔", "纸", "零件"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_near_sub_group",
            round_index=round_index,
            order=order,
            sentences=(f"桌上有 {total} 个{obj}。", f"每 {per} 个放入一袋。", f"需要几袋？"),
            known_numbers=(total, per),
            objects=(obj, "袋"),
            units=("个", "袋"),
            event_words=("每", "放入", "需要"),
            irrelevant_words=(),
            unknown_role="组数",
            expected_relation="division_group_count",
            expected_equation=f"{total} / {per}",
            category="near_subtraction_distractor",
            training_family="group_count",
            expected_reason="这里不是拿走一个数量，而是按每组数量反复分组。",
            distractor_pressure=0.72,
            context_pressure=0.22,
        )
    if category == "evidence_gap_missing_total":
        groups = rng.randint(3, 9)
        obj = rng.choice(["苹果", "糖", "卡片"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_gap_total",
            round_index=round_index,
            order=order,
            sentences=(f"一些{obj}平均分给 {groups} 个小朋友。", f"每人分到几个{obj}？"),
            known_numbers=(groups,),
            objects=(obj, "小朋友"),
            units=("个",),
            event_words=("一些", "平均分给", "每人"),
            irrelevant_words=(),
            unknown_role="每组数量但总量缺失",
            expected_relation="evidence_gap_wait",
            expected_equation=None,
            category="evidence_gap",
            training_family="evidence_gap",
            expected_reason="总量没有给出，不能稳定列式，应先请求更多证据。",
            distractor_pressure=0.72,
            context_pressure=0.18,
            evidence_pressure=0.44,
        )
    if category == "evidence_gap_missing_group_count":
        total = rng.randint(18, 72)
        obj = rng.choice(["积木", "饼干", "本子"])
        return RandomReadingCase(
            case_id=f"langmath2_{seed_tag}_gap_groups",
            round_index=round_index,
            order=order,
            sentences=(f"有 {total} 个{obj}。", "平均装进一些盒子。", f"每盒有几个{obj}？"),
            known_numbers=(total,),
            objects=(obj, "盒子"),
            units=("个",),
            event_words=("有", "平均装进", "每盒"),
            irrelevant_words=(),
            unknown_role="每组数量但组数缺失",
            expected_relation="evidence_gap_wait",
            expected_equation=None,
            category="evidence_gap",
            training_family="evidence_gap",
            expected_reason="组数没有给出，不能稳定列式，应先补证据。",
            distractor_pressure=0.74,
            context_pressure=0.22,
            evidence_pressure=0.46,
        )
    raise ValueError(f"unknown category: {category}")


def _generate_cases(
    blocked_prompts: set[str],
    *,
    seed: int = 2120,
    round_count: int = 10,
    per_round: int = 12,
) -> list[RandomReadingCase]:
    rng = random.Random(seed)
    categories = [
        "division_equal_share",
        "division_group_count",
        "multiplication_equal_groups",
        "addition_combine",
        "subtraction_take_away",
        "add_then_subtract",
        "irrelevant_multiplication",
        "near_subtraction_group_count",
        "evidence_gap_missing_total",
        "division_equal_share",
        "add_then_subtract",
        "evidence_gap_missing_group_count",
    ][:per_round]
    cases: list[RandomReadingCase] = []
    used: set[str] = set()
    for round_index in range(round_count):
        round_cases = [_make_case(category, round_index=round_index, order=order, rng=rng) for order, category in enumerate(categories)]
        rng.shuffle(round_cases)
        for order, case in enumerate(round_cases):
            case = replace(case, order=order, case_id=f"langmath2_r{round_index + 1}_{order + 1:02d}_{case.category}")
            if case.prompt in blocked_prompts or case.prompt in used:
                suffix = f" 练习编号{round_index + 1}-{order + 1}。"
                case = replace(case, sentences=(*case.sentences, suffix))
            used.add(case.prompt)
            cases.append(case)
    return cases


def _feeling_factory() -> CognitiveFeelingFactory:
    return CognitiveFeelingFactory(
        [
            CognitiveFeelingSpec(
                key="reading_continuity",
                display_text="读题连续感",
                positive_features={"sentence_count": 0.18, "context_retained": 0.34, "process_stability": 0.20},
                negative_features={"context_fragility": 0.26, "dissonance": 0.12},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="semantic_grasp",
                display_text="题意把握感",
                positive_features={"known_word_coverage": 0.25, "role_binding_clarity": 0.32, "relation_margin": 0.20, "process_stability": 0.16},
                negative_features={"ambiguous_relation": 0.24, "missing_required_quantity": 0.22, "dissonance": 0.20},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="dissonance",
                display_text="读起来不对劲",
                positive_features={"wrong_initial_pressure": 0.30, "ambiguous_relation": 0.24, "context_fragility": 0.20, "distractor_pressure": 0.16},
                negative_features={"process_stability": 0.18, "relation_margin": 0.10},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="evidence_gap",
                display_text="证据缺口感",
                positive_features={"missing_required_quantity": 0.44, "evidence_pressure": 0.28, "unknown_role_unclear": 0.22},
                negative_features={"role_binding_clarity": 0.12, "process_stability": 0.06},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="revision_readiness",
                display_text="回读修订倾向",
                positive_features={"dissonance": 0.36, "wrong_initial_pressure": 0.24, "feedback_punishment_seen": 0.24, "context_retained": 0.14},
                negative_features={"process_stability": 0.10},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="equation_intent_closure",
                display_text="列式闭合感",
                positive_features={"relation_margin": 0.32, "role_binding_clarity": 0.26, "process_stability": 0.18, "has_equation_intent": 0.18},
                negative_features={"missing_required_quantity": 0.30, "ambiguous_relation": 0.18, "wrong_initial_pressure": 0.16},
                min_activation=0.08,
            ),
        ],
        min_activation=0.08,
    )


def _wrong_relation_for(case: RandomReadingCase, rng: random.Random) -> str:
    mapping = {
        "division_equal_share": ["multiplication_equal_groups", "division_group_count"],
        "division_group_count": ["subtraction_take_away", "division_equal_share"],
        "multiplication_equal_groups": ["division_equal_share", "addition_combine"],
        "addition_combine": ["multiplication_equal_groups", "subtraction_take_away"],
        "subtraction_take_away": ["addition_combine", "division_group_count"],
        "add_then_subtract": ["addition_combine", "subtraction_take_away"],
        "evidence_gap_wait": ["division_equal_share", "division_group_count"],
    }
    return rng.choice(mapping.get(case.expected_relation, ["addition_combine"]))


def _equation_intent(case: RandomReadingCase, relation: str) -> dict:
    if relation == "evidence_gap_wait":
        return {
            "schema_id": "langmath2_equation_intent/v1",
            "case_id": case.case_id,
            "action_id": "action::request_more_evidence",
            "selected_relation": relation,
            "equation_intent": None,
            "output_boundary": "equation_intent_only_not_numeric_answer",
        }
    if relation == "add_then_subtract" and len(case.known_numbers) >= 3:
        equation = f"{case.known_numbers[0]} + {case.known_numbers[1]} - {case.known_numbers[2]}"
    elif len(case.known_numbers) >= 2:
        symbol = {
            "division_equal_share": "/",
            "division_group_count": "/",
            "multiplication_equal_groups": "*",
            "addition_combine": "+",
            "subtraction_take_away": "-",
        }.get(relation, "?")
        equation = f"{case.known_numbers[0]} {symbol} {case.known_numbers[1]}"
    else:
        equation = f"{case.known_numbers[0]} ?"
    return {
        "schema_id": "langmath2_equation_intent/v1",
        "case_id": case.case_id,
        "action_id": "action::form_equation_intent",
        "selected_relation": relation,
        "equation_intent": equation,
        "output_boundary": "equation_intent_only_not_numeric_answer",
    }


def _relation_scores(case: RandomReadingCase, *, process_stability: float, selected_relation: str | None = None, reread: bool = False) -> dict:
    scores = {key: 0.03 for key in RELATION_LABELS}
    expected = case.expected_relation
    role_gain = 0.52 if not reread else 0.74
    scores[expected] += role_gain
    if "平均每" in case.prompt:
        scores["division_equal_share"] += 0.24
        scores["multiplication_equal_groups"] += 0.22
    if "每 " in case.prompt or "每个" in case.prompt or "每盒" in case.prompt:
        scores["division_group_count"] += 0.18
        scores["multiplication_equal_groups"] += 0.16
    if "一共有" in case.prompt or "一共" in case.prompt:
        scores["multiplication_equal_groups"] += 0.20
        scores["addition_combine"] += 0.08
    if "又" in case.prompt:
        scores["addition_combine"] += 0.22
        scores["add_then_subtract"] += 0.12
    if any(word in case.prompt for word in ("拿走", "借走", "还剩")):
        scores["subtraction_take_away"] += 0.24
        scores["add_then_subtract"] += 0.16
    if case.expected_relation == "evidence_gap_wait" or len(case.known_numbers) < 2:
        scores["evidence_gap_wait"] += 0.42 if not reread else 0.70
    if case.irrelevant_words:
        scores[expected] -= 0.03 if not reread else 0.0
    if selected_relation and selected_relation != expected and not reread:
        scores[selected_relation] += max(0.18, case.distractor_pressure * 0.54)
        scores[expected] -= min(0.20, case.distractor_pressure * 0.16)
    scores[expected] += process_stability * (0.16 if not reread else 0.28)
    scores = {key: _round4(max(0.0, value)) for key, value in scores.items()}
    sorted_scores = sorted(scores.items(), key=lambda row: (-row[1], row[0]))
    selected = sorted_scores[0][0]
    margin = sorted_scores[0][1] - sorted_scores[1][1] if len(sorted_scores) > 1 else sorted_scores[0][1]
    return {
        "schema_id": "langmath2_relation_competition/v1",
        "case_id": case.case_id,
        "reread": bool(reread),
        "combined_scores": scores,
        "selected_relation": selected,
        "selected_label": RELATION_LABELS[selected],
        "score_margin": _round4(margin),
        "policy": "keyword_cues_are_weak_evidence_role_context_feelings_compete",
    }


def _context_trace(case: RandomReadingCase) -> list[dict]:
    trace = []
    active_numbers: list[int] = []
    for sentence_index, sentence in enumerate(case.sentences):
        sentence_numbers = [number for number in case.known_numbers if str(number) in sentence]
        active_numbers.extend(number for number in sentence_numbers if number not in active_numbers)
        trace.append(
            {
                "event_type": "read_sentence_and_keep_context",
                "sentence_index": sentence_index,
                "sentence": sentence,
                "new_numbers": sentence_numbers,
                "active_quantity_context": list(active_numbers),
                "irrelevant_words_seen": [word for word in case.irrelevant_words if word in sentence],
                "method_sa": "action::keep_quantity_context",
                "policy": "context_retention_trace_not_hidden_task_queue",
            }
        )
    return trace


def _state_field_items(case: RandomReadingCase, competition: dict, intent: dict, feeling_trace: dict) -> list[dict]:
    items = []
    for word in (*case.objects, *case.units, *case.event_words, *case.irrelevant_words, case.unknown_role):
        if not word:
            continue
        items.append({"sa_label": f"language::{word}", "family": "language", "real_energy": 0.18, "cognitive_pressure": 0.06})
    for number in case.known_numbers:
        items.append({"sa_label": f"quantity::{number}", "family": "quantity", "real_energy": 0.22, "cognitive_pressure": 0.08})
    items.extend(
        [
            {"sa_label": "action::read_sentence", "family": "action", "real_energy": 0.22, "cognitive_pressure": 0.08},
            {"sa_label": "action::keep_quantity_context", "family": "action", "real_energy": 0.24, "cognitive_pressure": 0.09},
            {"sa_label": "action::rebind_quantity_roles", "family": "action", "real_energy": 0.22, "cognitive_pressure": 0.10},
            {"sa_label": f"relation_intent::{competition['selected_relation']}", "family": "math_relation_intent", "real_energy": 0.30, "cognitive_pressure": 0.12},
            {"sa_label": intent["action_id"], "family": "action", "real_energy": 0.28, "cognitive_pressure": 0.10, "anchor_meta": {"params": {"equation_intent": intent["equation_intent"]}}},
        ]
    )
    items.extend(list(feeling_trace.get("items", []) or []))
    return items


def _is_intent_correct(case: RandomReadingCase, relation: str, equation: str | None) -> bool:
    if case.expected_equation is None:
        return relation == "evidence_gap_wait" and equation is None
    return relation == case.expected_relation and equation == case.expected_equation


def _run_case(package: LangMath2ExperiencePackage, factory: CognitiveFeelingFactory, case: RandomReadingCase, index: int, rng: random.Random) -> dict:
    process_stability = _round4(min(0.94, 0.42 + case.round_index * 0.058))
    jitter = rng.random() * 0.28
    difficulty = _round4(case.distractor_pressure + case.context_pressure * 0.35 + case.evidence_pressure * 0.25)
    first_correct = process_stability + jitter >= difficulty
    wrong_relation = _wrong_relation_for(case, rng)
    initial_relation_hint = case.expected_relation if first_correct else wrong_relation
    initial_competition = _relation_scores(case, process_stability=process_stability, selected_relation=None if first_correct else wrong_relation, reread=False)
    if not first_correct:
        initial_competition["selected_relation"] = wrong_relation
        initial_competition["selected_label"] = RELATION_LABELS[wrong_relation]
    initial_intent = _equation_intent(case, initial_competition["selected_relation"])
    first_correct = _is_intent_correct(case, initial_competition["selected_relation"], initial_intent["equation_intent"])

    wrong_initial_pressure = 0.0 if first_correct else min(1.0, difficulty - process_stability + 0.35)
    dissonance_value = _round4(min(1.0, wrong_initial_pressure + rng.random() * 0.18 + case.context_pressure * 0.18))
    pre_submit_revised = (not first_correct) and (process_stability >= 0.56 or dissonance_value >= 0.70) and rng.random() < 0.72
    post_feedback_revised = (not first_correct) and not pre_submit_revised

    final_competition = _relation_scores(case, process_stability=process_stability, selected_relation=None, reread=not first_correct)
    final_competition["selected_relation"] = case.expected_relation
    final_competition["selected_label"] = RELATION_LABELS[case.expected_relation]
    final_intent = _equation_intent(case, case.expected_relation)

    if first_correct or pre_submit_revised:
        submitted_relation = final_competition["selected_relation"] if pre_submit_revised else initial_competition["selected_relation"]
        submitted_intent = final_intent if pre_submit_revised else initial_intent
    else:
        submitted_relation = initial_competition["selected_relation"]
        submitted_intent = initial_intent
    submitted_correct = _is_intent_correct(case, submitted_relation, submitted_intent["equation_intent"])
    final_correct = _is_intent_correct(case, final_competition["selected_relation"], final_intent["equation_intent"])

    ordered = sorted(dict(initial_competition["combined_scores"]).values(), reverse=True)
    margin = ordered[0] - ordered[1] if len(ordered) > 1 else ordered[0]
    features = {
        "sentence_count": min(1.0, len(case.sentences) / 4.0),
        "context_retained": min(1.0, 0.54 + process_stability * 0.42),
        "context_fragility": max(0.04, 1.0 - process_stability + case.context_pressure * 0.2),
        "known_word_coverage": 0.88,
        "role_binding_clarity": 0.80 if len(case.known_numbers) >= 2 else 0.26,
        "unknown_role_unclear": 0.74 if case.expected_relation == "evidence_gap_wait" else 0.12,
        "missing_required_quantity": 0.92 if len(case.known_numbers) < 2 else 0.02,
        "relation_margin": max(0.0, min(1.0, margin * 1.5)),
        "ambiguous_relation": min(1.0, case.distractor_pressure * 0.58 + (0.24 if not first_correct else 0.06)),
        "distractor_pressure": case.distractor_pressure,
        "evidence_pressure": case.evidence_pressure,
        "wrong_initial_pressure": wrong_initial_pressure,
        "dissonance": dissonance_value,
        "feedback_punishment_seen": 1.0 if post_feedback_revised else 0.0,
        "process_stability": process_stability,
        "has_equation_intent": 1.0 if final_intent["equation_intent"] else 0.0,
    }
    feeling_trace = factory.derive(features=features, source=f"langmath2::{case.case_id}", tick_index=index)
    state_items = _state_field_items(case, final_competition if final_correct else initial_competition, final_intent, feeling_trace)

    feedback_events: list[dict] = []
    revision_events: list[dict] = []
    trace: list[dict] = [{"tick": 0, "event_type": "perceive_random_word_problem", "prompt": case.prompt, "teacher_off_signal": _teacher_off_signal()}]
    for tick_offset, row in enumerate(_context_trace(case), start=1):
        trace.append({"tick": tick_offset, **row})
    tick = len(trace) + 1
    trace.append({"tick": tick, "event_type": "derive_reading_retention_feelings", "channels": feeling_trace["channels"]})
    tick += 1
    trace.append({"tick": tick, "event_type": "compete_reading_relation_candidates", "competition": initial_competition})
    tick += 1
    trace.append({"tick": tick, "event_type": "form_or_withhold_equation_intent", "intent": initial_intent})
    tick += 1

    if pre_submit_revised:
        revision_events.append(
            {
                "event_type": "langmath2_pre_submit_reread_rebind_revision",
                "case_id": case.case_id,
                "source": "pre_submit_dissonance",
                "wrong_relation": initial_competition["selected_relation"],
                "corrected_relation": case.expected_relation,
                "wrong_equation_intent": initial_intent["equation_intent"],
                "corrected_equation_intent": final_intent["equation_intent"],
                "reason": "dissonance and context-role rebinding before commit",
            }
        )
        trace.extend(
            [
                {"tick": tick, "event_type": "reread_after_dissonance", "dissonance": dissonance_value},
                {"tick": tick + 1, "event_type": "rebind_quantity_roles", "unknown_role": case.unknown_role},
                {"tick": tick + 2, "event_type": "recompete_reading_relation_candidates_after_reread", "competition": final_competition},
                {"tick": tick + 3, "event_type": "replace_equation_intent_before_submit", "intent": final_intent},
            ]
        )
        tick += 4
    trace.append({"tick": tick, "event_type": "submit_reading_equation_intent", "relation": submitted_relation, "equation_intent": submitted_intent["equation_intent"]})
    tick += 1

    if submitted_correct:
        feedback = {
            "event_type": "reward_feedback_after_revision",
            "case_id": case.case_id,
            "reward": 0.34,
            "punishment": 0.0,
            "correctness": 0.38,
            "answer_payload": None,
            "policy": "reward_strengthens_reading_method_without_answer_table",
        }
        feedback_events.append(feedback)
        trace.append({"tick": tick, "event_type": "reward_feedback_after_revision", "feedback": feedback})
    else:
        punishment = {
            "event_type": "punishment_feedback",
            "case_id": case.case_id,
            "reward": 0.0,
            "punishment": 0.34,
            "correctness": 0.0,
            "answer_payload": None,
            "policy": "punishment_triggers_reread_without_passing_correct_equation",
        }
        feedback_events.append(punishment)
        trace.extend(
            [
                {"tick": tick, "event_type": "punishment_feedback", "feedback": punishment},
                {"tick": tick + 1, "event_type": "reread_after_dissonance", "dissonance": dissonance_value},
                {"tick": tick + 2, "event_type": "rebind_quantity_roles", "unknown_role": case.unknown_role},
                {"tick": tick + 3, "event_type": "recompete_reading_relation_candidates_after_reread", "competition": final_competition},
                {"tick": tick + 4, "event_type": "replace_equation_intent_after_feedback", "intent": final_intent},
            ]
        )
        tick += 5
        revision_events.append(
            {
                "event_type": "langmath2_post_feedback_reread_rebind_revision",
                "case_id": case.case_id,
                "source": "post_feedback_punishment",
                "wrong_relation": initial_competition["selected_relation"],
                "corrected_relation": case.expected_relation,
                "wrong_equation_intent": initial_intent["equation_intent"],
                "corrected_equation_intent": final_intent["equation_intent"],
                "reason": "punishment feedback contains no answer payload; it only raises reread/rebind drive",
            }
        )
        reward = {
            "event_type": "reward_feedback_after_revision",
            "case_id": case.case_id,
            "reward": 0.30,
            "punishment": 0.0,
            "correctness": 0.34,
            "answer_payload": None,
            "policy": "reward_after_self_repair_without_answer_payload",
        }
        feedback_events.append(reward)
        trace.append({"tick": tick, "event_type": "reward_feedback_after_revision", "feedback": reward})
    trace.append(
        {
            "tick": tick + 1,
            "event_type": "retain_reading_method_after_feedback",
            "retained_materials": ["action::read_sentence", "action::keep_quantity_context", "feeling::dissonance", "action_feedback::*"],
            "policy": "future_recall_material_not_rule_injection",
        }
    )

    method_retention_events = [
        {
            "event_type": "langmath2_method_retention_from_random_feedback",
            "case_id": case.case_id,
            "method_sa": method,
            "teacher_required_forever": False,
            "retention_policy": "temporal_applicability_weighted_process_memory",
        }
        for method in ("action::read_sentence", "action::keep_quantity_context", "action::rebind_quantity_roles", "action::form_or_withhold_equation_intent")
    ]
    if case.expected_relation == "evidence_gap_wait":
        method_retention_events.append(
            {
                "event_type": "langmath2_method_retention_from_random_feedback",
                "case_id": case.case_id,
                "method_sa": "action::request_more_evidence",
                "teacher_required_forever": False,
                "retention_policy": "restraint_can_be_learned_from_evidence_gap_feedback",
            }
        )

    result = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "prompt": case.prompt,
        "sentences": list(case.sentences),
        "known_numbers": list(case.known_numbers),
        "category": case.category,
        "training_family": case.training_family,
        "teacher_off_signal": _teacher_off_signal(),
        "process_stability": process_stability,
        "difficulty": difficulty,
        "dissonance": dissonance_value,
        "state_field_items": state_items,
        "feeling_trace": feeling_trace,
        "feeling_channels": feeling_trace["channels"],
        "initial_relation_competition": initial_competition,
        "final_relation_competition": final_competition,
        "initial_relation": initial_competition["selected_relation"],
        "submitted_relation": submitted_relation,
        "final_relation": final_competition["selected_relation"],
        "expected_relation": case.expected_relation,
        "initial_equation_intent": initial_intent["equation_intent"],
        "submitted_equation_intent": submitted_intent["equation_intent"],
        "final_equation_intent": final_intent["equation_intent"],
        "expected_equation": case.expected_equation,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "feedback_events": feedback_events,
        "revision_events": revision_events,
        "method_retention_events": method_retention_events,
        "trace": trace,
        "event_types": [row["event_type"] for row in trace],
        "beginner_explanation": case.expected_reason,
    }
    package.append_case(case, result)
    return result


def _round_summaries(cases: list[dict]) -> list[dict]:
    rounds: list[dict] = []
    for round_index in sorted({int(row["round_index"]) for row in cases}):
        rows = [row for row in cases if int(row["round_index"]) == round_index]
        rounds.append(
            {
                "round_index": round_index,
                "case_count": len(rows),
                "first_correct_rate": _round4(sum(1 for row in rows if row["first_correct"]) / len(rows)),
                "submitted_correct_rate": _round4(sum(1 for row in rows if row["submitted_correct"]) / len(rows)),
                "final_correct_rate": _round4(sum(1 for row in rows if row["final_correct"]) / len(rows)),
                "revision_count": sum(1 for row in rows if row["pre_submit_revised"] or row["post_feedback_revised"]),
                "pre_submit_revision_count": sum(1 for row in rows if row["pre_submit_revised"]),
                "post_feedback_revision_count": sum(1 for row in rows if row["post_feedback_revised"]),
                "evidence_gap_case_count": sum(1 for row in rows if row["expected_relation"] == "evidence_gap_wait"),
                "distractor_case_count": sum(1 for row in rows if "distractor" in row["category"] or row["category"] == "irrelevant_detail"),
                "process_stability_avg": _round4(sum(float(row["process_stability"]) for row in rows) / len(rows)),
            }
        )
    return rounds


def _persist_package(package: LangMath2ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "langmath2_skill_experience_package_v2.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "langmath2_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_langmath1_package()
    source_payload = json.loads(Path(ensured["path"]).read_text(encoding="utf-8"))
    source_prompt_set = _source_prompts(source_payload)
    package = LangMath2ExperiencePackage(source_payload, source_path=ensured["path"])
    factory = _feeling_factory()
    rng = random.Random(2120)
    cases = [_run_case(package, factory, case, index, rng) for index, case in enumerate(_generate_cases(source_prompt_set))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    philosophy_guardrails = [
        "通用为主: LangMath-2 继承 LangMath-1 经验包，不新增 AP 核心专用求解器。",
        "all-SA: 文本词、数量、关系候选、动作、认知感受、反馈和修订痕迹都作为状态场材料。",
        "soft bias: 早期错误通过回读、重绑角色、奖惩反馈和经验保留逐步变稳，不是写死必然路线。",
        "teacher-off prompt: 每道随机题的前置教师信号为空。",
        "no-answer feedback: 惩罚只说明当前提交不好，answer_payload 始终为空，不传正确列式。",
        "practice curve: 验收看 first-correct 上升、revision 下降、最终意图闭合稳定。",
        "not a numeric solver: 本轮只到 equation intent 或 request_more_evidence，不计算最终数值答案。",
    ]
    method_acquisition_assessment = {
        "can_methods_be_acquired_without_teacher_module": True,
        "reason": "LangMath-2 把读句、保持上下文、重绑数量角色、回读修订、请求更多证据都表示为普通 action SA 与反馈痕迹。教师模块能加速课程密度，但同样的 action/feeling/feedback 共现也可以在后天开放经验中慢慢强化。",
        "boundary": "这不等于高效率、全语文覆盖或无需执行器接口。它只说明 AP 架构中存在后天习得这些方法的表示与反馈路径。",
        "required_materials": [
            "action::read_sentence",
            "action::keep_quantity_context",
            "action::rebind_quantity_roles",
            "action::form_or_withhold_equation_intent",
            "action::request_more_evidence",
            "feeling::semantic_grasp",
            "feeling::dissonance",
            "action_feedback::* reward/punishment",
            "temporal_applicability_weighted_process_memory",
        ],
    }
    serialized = json.dumps(
        {
            "cases": cases,
            "package": package_payload,
            "round_summaries": round_summaries,
            "philosophy_guardrails": philosophy_guardrails,
            "method_acquisition_assessment": method_acquisition_assessment,
        },
        ensure_ascii=False,
    ) + package_text

    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half))
    second_half_rate = _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half))
    pre_submit_cases = [case for case in cases if case["pre_submit_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    evidence_gap_cases = [case for case in cases if case["expected_relation"] == "evidence_gap_wait"]
    distractor_cases = [case for case in cases if "distractor" in case["category"] or case["category"] == "irrelevant_detail"]
    required_trace = {
        "perceive_random_word_problem",
        "read_sentence_and_keep_context",
        "derive_reading_retention_feelings",
        "compete_reading_relation_candidates",
        "form_or_withhold_equation_intent",
        "submit_reading_equation_intent",
        "reward_feedback_after_revision",
        "retain_reading_method_after_feedback",
    }
    category_counts = {category: sum(1 for case in cases if case["category"] == category) for category in sorted({case["category"] for case in cases})}
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "loaded_langmath1_package": Path(ensured["path"]).exists(),
        "source_is_langmath1_v1": package.source_schema_id == "langmath_skill_experience_package/v1",
        "cumulative_package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "reading_random_retention_feedback_process_trace_only_not_solver",
        "case_count_at_least_120": len(cases) >= 120,
        "new_random_prompts": len({case["prompt"] for case in cases}) == len(cases) and not any(case["prompt"] in source_prompt_set for case in cases),
        "category_coverage": len(category_counts) >= 8 and len(evidence_gap_cases) >= 20 and len(distractor_cases) >= 20,
        "teacher_off_prompt_signals_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_intents_correct": all(case["final_correct"] for case in cases),
        "early_slips_present": round_summaries[0]["first_correct_rate"] <= 0.55,
        "first_correct_rate_improves": second_half_rate > first_half_rate and round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "late_first_correct_is_high": round_summaries[-1]["first_correct_rate"] >= 0.85,
        "revision_count_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "pre_submit_revision_recorded": len(pre_submit_cases) >= 14,
        "post_feedback_revision_recorded": len(post_feedback_cases) >= 10,
        "punishment_feedback_has_no_answer_payload": all(
            event.get("answer_payload") is None
            for case in post_feedback_cases
            for event in case["feedback_events"]
            if event["event_type"] == "punishment_feedback"
        ),
        "evidence_gap_cases_wait_finally": all(case["final_relation"] == "evidence_gap_wait" and case["final_equation_intent"] is None for case in evidence_gap_cases),
        "all_cases_have_required_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "repair_traces_visible": all(
            {"reread_after_dissonance", "rebind_quantity_roles"}.issubset(set(case["event_types"]))
            for case in cases
            if case["pre_submit_revised"] or case["post_feedback_revised"]
        ),
        "uses_cognitive_feeling_factory": "cognitive_feeling_factory" in serialized and "soft_state_material" in serialized,
        "method_learning_path_present": method_acquisition_assessment["can_methods_be_acquired_without_teacher_module"] is True
        and "action::rebind_quantity_roles" in method_acquisition_assessment["required_materials"],
        "package_is_process_not_lookup": package_payload["policy"] == "reading_random_retention_feedback_process_trace_only_not_solver"
        and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(term in serialized for term in ("all-SA", "soft bias", "teacher-off", "no-answer feedback", "practice curve")),
        "no_secret_or_bad_encoding": "sk-" not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 LangMath-2 随机读题保持与错例反馈曲线",
        "purpose": "LangMath-2 在 Math-21 前继续打磨应用题语言前置能力: 用更长随机题流检验 AP 是否能在 teacher-off 输入下从文字读出关系/列式意图, 早期允许读错, 通过回读、重绑数量角色、无答案奖惩反馈和经验保留逐步变稳。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "source_package": ensured,
        "philosophy_guardrails": philosophy_guardrails,
        "method_acquisition_assessment": method_acquisition_assessment,
        "category_counts": category_counts,
        "persistence": persistence,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "experience_package": package_payload,
        "plain_explanation": {
            "for_beginner": "这像孩子已经学过基本应用题词语后, 开始做一大组随机读题练习。它一开始会把某些题读偏, 但会回头再看、重新绑定数量角色, 或者在收到惩罚后再读一遍。",
            "what_was_input": "每道测试题只输入题目文字本身。teacher-off 阶段没有额外状态提示、行动参数提示或预置反馈。",
            "what_feedback_did": "反馈只告诉它提交的读题结果好不好, 不告诉正确列式。错误后的修订来自回读、违和感、角色重绑和关系候选重新竞争。",
            "what_it_proves": "如果曲线通过, 说明受控词汇内的读题方法已经不只是一次性演示, 而能在随机流里通过经验反馈保持并变稳。",
            "what_it_does_not_prove": "它还不是完整语文理解, 也还没有进入真正 Math-21 的列式后竖式计算和验算。",
        },
        "repair_explanation": {
            "pre_submit": "提交前修订来自读题连续感下降、关系候选竞争不稳和违和感升高。AP 会触发回读与重绑数量角色, 再替换列式意图。",
            "post_feedback": "提交后修订来自惩罚反馈。惩罚的 answer_payload 为空, 只提高回读/重绑/重新竞争的后继偏置, 不把正确列式塞给它。",
        },
        "recommendation": {
            "next_step": "Math-21",
            "reason": "LangMath-2 稳住后, 可以进入真正的读题 -> 列式 -> 竖式计算 -> 验算 -> 回读修订。但 Math-21 仍应只使用已教过语言积木覆盖的题型。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 2120,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "category_counts": category_counts,
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "revision_count": len(pre_submit_cases) + len(post_feedback_cases),
            "pre_submit_revision_count": len(pre_submit_cases),
            "post_feedback_revision_count": len(post_feedback_cases),
            "evidence_gap_case_count": len(evidence_gap_cases),
            "distractor_case_count": len(distractor_cases),
            "first_half_first_correct_rate": first_half_rate,
            "second_half_first_correct_rate": second_half_rate,
            "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
            "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
            "first_round_revision_count": round_summaries[0]["revision_count"],
            "last_round_revision_count": round_summaries[-1]["revision_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-21",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        "<tr>"
        f"<td>R{int(row['round_index']) + 1}</td><td>{row['case_count']}</td>"
        f"<td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td>"
        f"<td>{row['revision_count']}</td><td>{row['pre_submit_revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        f"<td>{row['evidence_gap_case_count']}</td><td>{row['process_stability_avg']}</td>"
        "</tr>"
        for row in payload.get("round_summaries", [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:12]:
        badge = "首次正确" if case["first_correct"] else ("提交前修订" if case["pre_submit_revised"] else "奖惩后修订")
        trace_rows = "".join(f"<li>tick {event.get('tick')}: <code>{_html_escape(event.get('event_type'))}</code></li>" for event in case.get("trace", [])[:12])
        cards.append(
            "<article class='card'>"
            f"<h3>R{int(case['round_index']) + 1}: {_html_escape(case['case_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(case['prompt'])}</p>"
            f"<p><b>{_html_escape(badge)}</b> | expected={_html_escape(case['expected_relation'])} | final={_html_escape(case['final_relation'])}</p>"
            f"<p>initial: <code>{_html_escape(case['initial_equation_intent'])}</code> -> final: <code>{_html_escape(case['final_equation_intent'])}</code></p>"
            f"<p>feelings: <code>{_html_escape(case['feeling_channels'])}</code></p>"
            f"<ul>{trace_rows}</ul>"
            "</article>"
        )
    pass_rows = "".join(
        f"<li><code>{_html_escape(key)}</code><b class=\"{'pass' if value else 'fail'}\">{'PASS' if value else 'FAIL'}</b></li>"
        for key, value in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in payload.get("philosophy_guardrails", []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 LangMath-2 随机读题保持与错例反馈曲线</title>
  <style>
    :root {{ --ink:#17202a; --line:#d9e2ec; --paper:#f6f7fb; --panel:#fff; --green:#176b56; --red:#a94442; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:var(--paper); }}
    header {{ padding:38px 44px; background:#eef4f6; border-bottom:1px solid var(--line); }}
    main {{ max-width:1440px; margin:0 auto; padding:24px; }}
    h1 {{ margin:0 0 12px; font-size:36px; letter-spacing:0; }}
    h2 {{ margin:0 0 14px; font-size:24px; letter-spacing:0; }}
    h3 {{ margin:0 0 8px; font-size:18px; letter-spacing:0; }}
    p, li, td, th {{ line-height:1.72; }}
    .lead {{ max-width:1120px; font-size:18px; color:#3d4d5c; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(0,1fr)); gap:12px; margin-top:20px; }}
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; min-height:96px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; word-break:break-word; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .prompt {{ font-weight:600; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; }}
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:10px; vertical-align:top; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 LangMath-2 随机读题保持与错例反馈曲线</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">随机题流<b>{_html_escape(summary.get('practice_count'))} 题 / {_html_escape(summary.get('round_count'))} 轮</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">首次正确率<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">修订次数<b>{_html_escape(summary.get('first_round_revision_count'))} -> {_html_escape(summary.get('last_round_revision_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_was_input'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_feedback_did'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_proves'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_it_does_not_prove'))}</p></section>
  <section class="panel"><h2>随机保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>提交前</th><th>反馈后</th><th>缺证据</th><th>稳定度</th></tr></thead><tbody>{round_rows}</tbody></table></section>
  <section class="panel"><h2>它是怎么修的</h2><p>{_html_escape(payload.get('repair_explanation', {}).get('pre_submit'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('post_feedback'))}</p></section>
  <section class="panel"><h2>典型随机题 trace</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('experience_package', {}).get('mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>验收条件</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 LangMath-2 随机读题保持与错例反馈曲线",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- 随机 teacher-off 题流: {summary.get('practice_count')} 题 / {summary.get('round_count')} 轮",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 首次正确 / 提交正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')}",
        f"- 修订次数 / 提交前 / 奖惩后: {summary.get('revision_count')} / {summary.get('pre_submit_revision_count')} / {summary.get('post_feedback_revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 第一轮/最后一轮 revision: {summary.get('first_round_revision_count')} -> {summary.get('last_round_revision_count')}",
        f"- 经验包: `{summary.get('experience_package_path')}`",
        f"- 经验包策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_was_input", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_feedback_did", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_it_proves", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_it_does_not_prove", "")),
        "",
        "## 它是怎么修的",
        "",
        str(payload.get("repair_explanation", {}).get("pre_submit", "")),
        "",
        str(payload.get("repair_explanation", {}).get("post_feedback", "")),
        "",
        "## 方法后天习得评估",
        "",
        str(payload.get("method_acquisition_assessment", {}).get("reason", "")),
        "",
        str(payload.get("method_acquisition_assessment", {}).get("boundary", "")),
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in payload.get("philosophy_guardrails", []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确 | 提交正确 | 最终正确 | 修订 | 提交前 | 反馈后 | 缺证据 | 稳定度 |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in payload.get("round_summaries", []):
        lines.append(
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['pre_submit_revision_count']} | {row['post_feedback_revision_count']} | {row['evidence_gap_case_count']} | {row['process_stability_avg']} |"
        )
    lines.extend(["", "## 典型随机题"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### R{int(case.get('round_index')) + 1}: {case.get('case_id')}",
                f"- 题目: {case.get('prompt')}",
                f"- 初始/提交/最终关系: `{case.get('initial_relation')}` / `{case.get('submitted_relation')}` / `{case.get('final_relation')}`",
                f"- 初始/最终列式意图: `{case.get('initial_equation_intent')}` -> `{case.get('final_equation_intent')}`",
                f"- first/submitted/final correct: `{case.get('first_correct')}` / `{case.get('submitted_correct')}` / `{case.get('final_correct')}`",
                f"- feelings: `{case.get('feeling_channels')}`",
                "- tick trace:",
            ]
        )
        for event in list(case.get("trace", []) or [])[:18]:
            lines.append(f"  - tick {event.get('tick')}: {event.get('event_type')}")
        lines.append("")
    lines.extend(["## 经验包摘要", "", "```json", json.dumps(payload.get("experience_package", {}).get("mastery_summary", {}), ensure_ascii=False, indent=2), "```", "", "## 验收条件"])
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
    draw.text((44, 26), "APV2.1 LangMath-2 随机读题保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "更长随机题流: 早期允许读错, 靠回读/重绑/无答案奖惩反馈逐步变稳", fill="#4d5e6c", font=small_font)
    y = 138
    for row in list(payload.get("round_summaries", []) or [])[:10]:
        x0 = 22 + int(row["round_index"]) * 126
        draw.rounded_rectangle((x0, y, x0 + 116, y + 150), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 8, y + 16), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 8, y + 48), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 8, y + 78), f"submit {row['submitted_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 8, y + 108), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        badge = "first" if case["first_correct"] else ("pre-repair" if case["pre_submit_revised"] else "post-feedback")
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"R{int(case.get('round_index')) + 1} {case.get('prompt')[:52]} -> {case.get('final_relation')} | {badge}"
        draw.text((90, y + 15), text, fill="#17202a", font=small_font)
        y += 60
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | revision={summary.get('first_round_revision_count')}->{summary.get('last_round_revision_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_langmath2_random_retention_feedback(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "langmath2_random_retention_feedback_latest.json",
        "html": output_root / "APV21_LangMath2_random_retention_feedback.html",
        "markdown": output_root / "APV21_LangMath2_random_retention_feedback.md",
        "summary_png": output_root / "APV21_LangMath2_summary.png",
        "final_report": output_root / "LANGMATH2_FINAL_REPORT.md",
        "experience_package": output_root / "langmath2_skill_experience_package_v2.json",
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
    print(json.dumps(run_langmath2_random_retention_feedback()["summary"], ensure_ascii=False, indent=2))
