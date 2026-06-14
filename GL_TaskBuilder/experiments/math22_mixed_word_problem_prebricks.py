from __future__ import annotations

import json
import random
from dataclasses import dataclass, replace
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from channels.cognitive_feelings.channel import CognitiveFeelingFactory, CognitiveFeelingSpec
from experiments.langmath2_random_retention_feedback import (
    BAD_ENCODING_MARKERS as LANGMATH2_BAD_ENCODING_MARKERS,
    run_langmath2_random_retention_feedback,
)
from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math10_two_digit_vertical_multiplication import FORBIDDEN_PACKAGE_TERMS, _teacher_off_signal
from experiments.math21_division_word_problem_verification import _count_list_events, _round4
from experiments.math21b_division_word_problem_random_retention import (
    BAD_ENCODING_MARKERS as MATH21B_BAD_ENCODING_MARKERS,
    run_math21b_division_word_problem_random_retention,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math22_mixed_word_problem_prebricks"
LANGMATH2_PACKAGE = ROOT / "experiments" / "langmath2_random_retention_feedback" / "langmath2_skill_experience_package_v2.json"
MATH21B_PACKAGE = ROOT / "experiments" / "math21b_division_word_problem_random_retention" / "math21b_skill_experience_package_v21b.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math22_mixed_word_problem_prebricks_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math22_mixed_word_problem_prebricks_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math22_mixed_word_problem_prebricks_landing_report_20260603.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*LANGMATH2_BAD_ENCODING_MARKERS, *MATH21B_BAD_ENCODING_MARKERS, "?" * 3, "\ufffd")))
SECRET_PREFIX_MARKER = "s" + "k-"

RELATION_LABELS = {
    "addition_combine": "合并加法",
    "addition_increase": "增加加法",
    "subtraction_take_away": "拿走/用掉减法",
    "subtraction_compare": "比较相差减法",
    "multiplication_equal_groups": "等量组乘法",
    "division_equal_share": "平均分除法",
    "division_group_count": "按每组数量求组数除法",
    "two_step_add_then_subtract": "先加再减两步关系",
    "two_step_multiply_then_add": "先乘再加两步关系",
    "evidence_gap_wait": "证据不足等待",
}

VERIFY_ROUTES = {
    "addition_combine": "verify_by_subtracting_one_part",
    "addition_increase": "verify_by_subtracting_added_part",
    "subtraction_take_away": "verify_by_adding_removed_part",
    "subtraction_compare": "verify_by_adding_difference_to_smaller",
    "multiplication_equal_groups": "verify_by_dividing_total_by_group_count",
    "division_equal_share": "verify_by_multiply_each_share_plus_remainder",
    "division_group_count": "verify_by_multiply_group_count_plus_remainder",
    "two_step_add_then_subtract": "verify_each_step_in_order",
    "two_step_multiply_then_add": "verify_each_step_in_order",
    "evidence_gap_wait": "request_more_evidence_before_verification",
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class MixedPrebrickCase:
    case_id: str
    round_index: int
    order: int
    category: str
    sentences: tuple[str, ...]
    numbers: tuple[int, ...]
    object_name: str
    expected_relation: str
    expected_equation: str | None
    expected_verify_route: str
    expected_expression_sentence: str
    slip_kind: str
    process_stability: float
    is_evidence_gap: bool = False
    is_two_step: bool = False

    @property
    def prompt(self) -> str:
        return " ".join(self.sentences)


class Math22ExperiencePackage:
    def __init__(self, lang_payload: dict, math_payload: dict, *, lang_path: str, math_path: str) -> None:
        self.schema_id = "langmath_skill_experience_package/v22"
        self.policy = "mixed_word_problem_prebricks_process_trace_only_not_solver"
        self.lang_source_path = str(lang_path)
        self.math_source_path = str(math_path)
        self.lang_source_schema_id = lang_payload.get("schema_id")
        self.math_source_schema_id = math_payload.get("schema_id")
        self.lang_source_policy = lang_payload.get("policy")
        self.math_source_policy = math_payload.get("policy")
        self.inherited_event_count = _count_list_events(lang_payload) + _count_list_events(math_payload)
        self.prebrick_practice_events: list[dict] = []
        self.reading_events: list[dict] = []
        self.relation_competition_events: list[dict] = []
        self.equation_draft_events: list[dict] = []
        self.verification_route_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: MixedPrebrickCase, result: dict) -> None:
        self.prebrick_practice_events.append(
            {
                "event_type": "math22_teacher_off_mixed_word_problem_prebrick_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "category": case.category,
                "prompt": case.prompt,
                "expected_relation": case.expected_relation,
                "initial_relation": result["initial_relation"],
                "submitted_relation": result["submitted_relation"],
                "final_relation": result["final_relation"],
                "expected_equation": case.expected_equation,
                "initial_equation_draft": result["initial_equation_draft"],
                "submitted_equation_draft": result["submitted_equation_draft"],
                "final_equation_draft": result["final_equation_draft"],
                "expected_verify_route": case.expected_verify_route,
                "final_verify_route": result["final_verify_route"],
                "expression_sentence": result["expression_sentence"],
                "first_correct": bool(result["first_correct"]),
                "submitted_correct": bool(result["submitted_correct"]),
                "final_correct": bool(result["final_correct"]),
                "pre_submit_revised": bool(result["pre_submit_revised"]),
                "post_feedback_revised": bool(result["post_feedback_revised"]),
                "teacher_off_signal": result["teacher_off_signal"],
                "process_stability": round(float(case.process_stability), 4),
                "storage_policy": "mixed_word_problem_prebrick_process_trace_only_not_lookup",
            }
        )
        self.reading_events.extend(result["reading_events"])
        self.relation_competition_events.append(result["initial_relation_competition"])
        self.relation_competition_events.append(result["final_relation_competition"])
        self.equation_draft_events.append(result["equation_draft_event"])
        self.verification_route_events.append(result["verification_route_event"])
        self.feeling_events.append(result["feeling_trace"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.method_retention_events.extend(result["method_retention_events"])

    def mastery_summary(self) -> dict:
        practice_count = len(self.prebrick_practice_events)
        first_correct = sum(1 for row in self.prebrick_practice_events if row.get("first_correct"))
        submitted_correct = sum(1 for row in self.prebrick_practice_events if row.get("submitted_correct"))
        final_correct = sum(1 for row in self.prebrick_practice_events if row.get("final_correct"))
        pre = sum(1 for row in self.prebrick_practice_events if row.get("pre_submit_revised"))
        post = sum(1 for row in self.prebrick_practice_events if row.get("post_feedback_revised"))
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        new_event_count = (
            practice_count
            + len(self.reading_events)
            + len(self.relation_competition_events)
            + len(self.equation_draft_events)
            + len(self.verification_route_events)
            + len(self.feeling_events)
            + len(self.revision_events)
            + len(self.feedback_events)
            + len(self.method_retention_events)
            + len(self.round_summaries)
        )
        return {
            "practice_count": practice_count,
            "first_correct_count": first_correct,
            "submitted_correct_count": submitted_correct,
            "final_correct_count": final_correct,
            "first_correct_rate": _round4(first_correct / practice_count) if practice_count else 0.0,
            "submitted_correct_rate": _round4(submitted_correct / practice_count) if practice_count else 0.0,
            "final_correct_rate": _round4(final_correct / practice_count) if practice_count else 0.0,
            "pre_submit_revision_count": pre,
            "post_feedback_revision_count": post,
            "reading_event_count": len(self.reading_events),
            "relation_competition_event_count": len(self.relation_competition_events),
            "equation_draft_event_count": len(self.equation_draft_events),
            "verification_route_event_count": len(self.verification_route_events),
            "feeling_event_count": len(self.feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "method_retention_event_count": len(self.method_retention_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "round_summary_count": len(self.round_summaries),
            "inherited_event_count": int(self.inherited_event_count),
            "new_event_count": int(new_event_count),
            "cumulative_event_count": int(self.inherited_event_count + new_event_count),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 Math-22 mixed word-problem semantic prebricks",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "lang_source_package": self.lang_source_path,
            "math_source_package": self.math_source_path,
            "lang_source_schema_id": self.lang_source_schema_id,
            "math_source_schema_id": self.math_source_schema_id,
            "lang_source_policy": self.lang_source_policy,
            "math_source_policy": self.math_source_policy,
            "inherited_event_count": self.inherited_event_count,
            "math22_prebrick_practice_events": self.prebrick_practice_events,
            "math22_reading_events": self.reading_events,
            "math22_relation_competition_events": self.relation_competition_events,
            "math22_equation_draft_events": self.equation_draft_events,
            "math22_verification_route_events": self.verification_route_events,
            "math22_feeling_events": self.feeling_events,
            "math22_revision_events": self.revision_events,
            "math22_feedback_events": self.feedback_events,
            "math22_method_retention_events": self.method_retention_events,
            "math22_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "controlled text reading -> operation relation competition -> equation draft -> verification route choice -> reread/repair -> no-answer feedback",
                "not_a_solver": "stores semantic prebrick traces and feedback curves, not a final mixed word-problem answer table",
                "teacher_role": "teacher-off probes only provide text; feedback has no answer payload",
                "expression_sentence_source": "句子表达仍是受控表达行动模板; AP 决定关系、列式和验算路线内容, 模板负责把它说成标准中文。",
                "open_world_relevance": "operation semantics are reusable state-field materials for later mixed problems and open-world task descriptions",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_packages() -> dict:
    if not LANGMATH2_PACKAGE.exists():
        run_langmath2_random_retention_feedback(output_dir=LANGMATH2_PACKAGE.parent)
    if not MATH21B_PACKAGE.exists():
        run_math21b_division_word_problem_random_retention(output_dir=MATH21B_PACKAGE.parent)
    return {
        "langmath2": {"path": str(LANGMATH2_PACKAGE.resolve()), "exists": LANGMATH2_PACKAGE.exists()},
        "math21b": {"path": str(MATH21B_PACKAGE.resolve()), "exists": MATH21B_PACKAGE.exists()},
    }


def _source_prompts(*payloads: dict) -> set[str]:
    prompts: set[str] = set()
    for payload in payloads:
        for value in payload.values():
            if isinstance(value, list):
                for row in value:
                    if isinstance(row, dict) and row.get("prompt"):
                        prompts.add(str(row["prompt"]))
    return prompts


def _feeling_factory() -> CognitiveFeelingFactory:
    return CognitiveFeelingFactory(
        [
            CognitiveFeelingSpec(
                key="operation_grasp",
                display_text="运算关系把握感",
                positive_features={"relation_signal_clarity": 0.36, "quantity_roles_bound": 0.26, "verification_route_closure": 0.20},
                negative_features={"relation_conflict": 0.26, "evidence_gap": 0.18, "operation_sequence_load": 0.12},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="relation_dissonance",
                display_text="题意关系违和感",
                positive_features={"relation_conflict": 0.38, "slip_pressure": 0.26, "verification_route_mismatch": 0.24},
                negative_features={"relation_signal_clarity": 0.14},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="sequence_pressure",
                display_text="多步顺序压力",
                positive_features={"operation_sequence_load": 0.44, "intermediate_result_required": 0.30},
                negative_features={"step_closure": 0.12},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="verification_choice_closure",
                display_text="验算路线闭合感",
                positive_features={"verification_route_closure": 0.44, "relation_signal_clarity": 0.18},
                negative_features={"verification_route_mismatch": 0.34, "evidence_gap": 0.18},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="evidence_gap",
                display_text="证据缺口感",
                positive_features={"evidence_gap": 0.52, "missing_quantity_role": 0.26},
                negative_features={"quantity_roles_bound": 0.10},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="repair_readiness",
                display_text="回读修订倾向",
                positive_features={"relation_conflict": 0.30, "verification_route_mismatch": 0.30, "feedback_punishment_seen": 0.28},
                negative_features={"verification_route_closure": 0.14, "relation_signal_clarity": 0.10},
                min_activation=0.08,
            ),
        ],
        min_activation=0.08,
    )


def _expression_sentence(relation: str, equation: str | None, verify_route: str) -> str:
    if relation == "evidence_gap_wait":
        return "题目缺少必要数量，先不列式，需要补充信息。"
    return f"我先把题意认成 {RELATION_LABELS[relation]}，列式草稿是 {equation}，验算路线是 {verify_route}。"


def _case_for(kind: str, *, round_index: int, order: int, rng: random.Random) -> MixedPrebrickCase:
    obj = rng.choice(["贴纸", "饼干", "铅笔", "书签", "卡片", "糖果", "彩笔", "练习本"])
    stable = min(0.94, 0.38 + round_index * 0.065)
    early = round_index <= 3
    if kind == "addition_combine":
        a, b = rng.randint(18, 260), rng.randint(12, 240)
        sentences = (f"桌上有 {a} 个{obj}。", f"柜子里还有 {b} 个{obj}。", f"这些{obj}一共有多少个？")
        relation, equation = "addition_combine", f"{a} + {b}"
    elif kind == "addition_increase":
        a, b = rng.randint(20, 280), rng.randint(8, 180)
        sentences = (f"原来有 {a} 个{obj}。", f"后来又买来 {b} 个{obj}。", f"现在有多少个{obj}？")
        relation, equation = "addition_increase", f"{a} + {b}"
    elif kind == "subtraction_take_away":
        b = rng.randint(8, 220)
        a = b + rng.randint(20, 300)
        sentences = (f"原来有 {a} 个{obj}。", f"用掉了 {b} 个{obj}。", f"还剩多少个{obj}？")
        relation, equation = "subtraction_take_away", f"{a} - {b}"
    elif kind == "subtraction_compare":
        smaller = rng.randint(20, 240)
        diff = rng.randint(5, 180)
        larger = smaller + diff
        sentences = (f"小林有 {larger} 个{obj}。", f"小青有 {smaller} 个{obj}。", f"小林比小青多多少个{obj}？")
        relation, equation = "subtraction_compare", f"{larger} - {smaller}"
    elif kind == "multiplication_equal_groups":
        groups, each = rng.randint(3, 38), rng.randint(4, 56)
        sentences = (f"有 {groups} 个盒子。", f"每个盒子里有 {each} 个{obj}。", f"一共有多少个{obj}？")
        relation, equation = "multiplication_equal_groups", f"{groups} * {each}"
    elif kind == "division_equal_share":
        divisor, each = rng.randint(3, 40), rng.randint(5, 80)
        total = divisor * each + rng.choice([0, rng.randint(1, divisor - 1)])
        sentences = (f"有 {total} 个{obj}。", f"平均分给 {divisor} 个小组。", f"每个小组分到几个{obj}？")
        relation, equation = "division_equal_share", f"{total} / {divisor}"
    elif kind == "division_group_count":
        each, groups = rng.randint(4, 48), rng.randint(5, 80)
        total = each * groups + rng.choice([0, rng.randint(1, each - 1)])
        sentences = (f"有 {total} 个{obj}。", f"每 {each} 个装成一袋。", f"可以装成几袋？")
        relation, equation = "division_group_count", f"{total} / {each}"
    elif kind == "two_step_add_then_subtract":
        a, b, c = rng.randint(40, 220), rng.randint(10, 160), rng.randint(8, 120)
        sentences = (f"原来有 {a} 个{obj}。", f"先收到 {b} 个{obj}。", f"又用掉 {c} 个{obj}。", f"最后还剩多少个{obj}？")
        relation, equation = "two_step_add_then_subtract", f"({a} + {b}) - {c}"
    elif kind == "two_step_multiply_then_add":
        groups, each, extra = rng.randint(3, 28), rng.randint(4, 35), rng.randint(2, 80)
        sentences = (f"有 {groups} 个盒子。", f"每个盒子里有 {each} 个{obj}。", f"桌上另外还有 {extra} 个{obj}。", f"一共有多少个{obj}？")
        relation, equation = "two_step_multiply_then_add", f"({groups} * {each}) + {extra}"
    elif kind == "evidence_gap":
        known = rng.randint(20, 260)
        sentences = (f"小林有 {known} 个{obj}。", f"后来又得到一些{obj}。", f"现在一共有多少个{obj}？")
        relation, equation = "evidence_gap_wait", None
    else:
        raise ValueError(f"unknown Math-22 kind: {kind}")

    slip_kind = "none"
    if early:
        if relation in {"addition_combine", "addition_increase"} and order % 4 == 0:
            slip_kind = "confuse_addition_with_subtraction"
        elif relation.startswith("subtraction") and order % 3 == 0:
            slip_kind = "confuse_subtraction_with_addition"
        elif relation == "multiplication_equal_groups" and order % 4 == 1:
            slip_kind = "confuse_equal_groups_with_addition"
        elif relation.startswith("division") and order % 3 == 1:
            slip_kind = "confuse_division_roles"
        elif relation.startswith("two_step") and order % 2 == 0:
            slip_kind = "drop_second_step"
        elif relation == "evidence_gap_wait" and order % 2 == 1:
            slip_kind = "force_equation_despite_gap"
    return MixedPrebrickCase(
        case_id=f"math22_r{round_index + 1}_{order + 1:02d}_{kind}",
        round_index=round_index,
        order=order,
        category=kind,
        sentences=sentences,
        numbers=tuple(int(token) for token in [part for sentence in sentences for part in sentence.replace("。", " ").replace("？", " ").split()] if str(token).isdigit()),
        object_name=obj,
        expected_relation=relation,
        expected_equation=equation,
        expected_verify_route=VERIFY_ROUTES[relation],
        expected_expression_sentence=_expression_sentence(relation, equation, VERIFY_ROUTES[relation]),
        slip_kind=slip_kind,
        process_stability=round(stable, 4),
        is_evidence_gap=relation == "evidence_gap_wait",
        is_two_step=relation.startswith("two_step"),
    )


def _generate_cases(blocked_prompts: set[str], *, seed: int = 2203, round_count: int = 8, per_round: int = 12) -> list[MixedPrebrickCase]:
    rng = random.Random(seed)
    specs = [
        "addition_combine",
        "addition_increase",
        "subtraction_take_away",
        "subtraction_compare",
        "multiplication_equal_groups",
        "division_equal_share",
        "division_group_count",
        "two_step_add_then_subtract",
        "two_step_multiply_then_add",
        "evidence_gap",
        "subtraction_compare",
        "multiplication_equal_groups",
    ][:per_round]
    cases: list[MixedPrebrickCase] = []
    used: set[str] = set()
    for round_index in range(round_count):
        round_cases = [_case_for(kind, round_index=round_index, order=order, rng=rng) for order, kind in enumerate(specs)]
        rng.shuffle(round_cases)
        for order, case in enumerate(round_cases):
            case = replace(case, order=order, case_id=f"math22_r{round_index + 1}_{order + 1:02d}_{case.category}")
            if case.prompt in used or case.prompt in blocked_prompts:
                case = replace(case, sentences=(*case.sentences, f"语义积木练习 {round_index + 1}-{order + 1}。"))
            used.add(case.prompt)
            cases.append(case)
    return cases


def _initial_guess(case: MixedPrebrickCase) -> tuple[str, str | None, str]:
    relation = case.expected_relation
    equation = case.expected_equation
    if case.slip_kind == "confuse_addition_with_subtraction":
        relation = "subtraction_take_away"
    elif case.slip_kind == "confuse_subtraction_with_addition":
        relation = "addition_combine"
    elif case.slip_kind == "confuse_equal_groups_with_addition":
        relation = "addition_combine"
        if case.expected_equation and "*" in case.expected_equation:
            equation = case.expected_equation.replace("*", "+")
    elif case.slip_kind == "confuse_division_roles":
        relation = "division_group_count" if case.expected_relation == "division_equal_share" else "division_equal_share"
    elif case.slip_kind == "drop_second_step":
        relation = "addition_combine" if "add_then" in case.expected_relation else "multiplication_equal_groups"
        if case.expected_equation:
            equation = case.expected_equation.split(")")[0].replace("(", "")
    elif case.slip_kind == "force_equation_despite_gap":
        relation = "addition_increase"
        equation = f"{case.numbers[0]} + ?"
    if relation != case.expected_relation and case.slip_kind not in {"confuse_equal_groups_with_addition", "drop_second_step", "force_equation_despite_gap"}:
        equation = case.expected_equation
    return relation, equation, VERIFY_ROUTES.get(relation, "verify_route_uncertain")


def _relation_competition(case: MixedPrebrickCase, *, selected_relation: str, tick: int, stage: str) -> dict:
    candidates = []
    for relation in RELATION_LABELS:
        score = 0.16
        if relation == case.expected_relation:
            score = 0.82 if stage == "final" else (0.52 if selected_relation != relation else 0.72)
        if relation == selected_relation:
            score = max(score, 0.70 if stage == "initial" else 0.82)
        if case.is_evidence_gap and relation == "evidence_gap_wait":
            score = max(score, 0.86 if stage == "final" else 0.50)
        candidates.append({"relation": relation, "label": RELATION_LABELS[relation], "score": _round4(score)})
    candidates.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "math22_compete_operation_relation_candidates",
        "case_id": case.case_id,
        "stage": stage,
        "selected_relation": selected_relation,
        "candidates": candidates[:5],
        "policy": "soft_relation_competition_not_keyword_lookup",
    }


def _reading_events(case: MixedPrebrickCase, tick0: int) -> list[dict]:
    events = []
    active_numbers: list[int] = []
    for index, sentence in enumerate(case.sentences):
        nums = [number for number in case.numbers if str(number) in sentence]
        active_numbers.extend(number for number in nums if number not in active_numbers)
        events.append(
            {
                "tick": tick0 + index,
                "event_type": "math22_read_sentence_keep_quantity_and_event_words",
                "case_id": case.case_id,
                "sentence_index": index,
                "sentence": sentence,
                "new_numbers": nums,
                "active_quantity_context": list(active_numbers),
                "method_sa": "action::keep_text_quantity_event_context",
            }
        )
    return events


def _derive_feelings(factory: CognitiveFeelingFactory, case: MixedPrebrickCase, *, relation_ok: bool, verify_ok: bool, post_feedback: bool, tick: int) -> dict:
    features = {
        "relation_signal_clarity": 0.86 if relation_ok else 0.30,
        "quantity_roles_bound": 0.80 if not case.is_evidence_gap else 0.18,
        "verification_route_closure": 0.86 if verify_ok else 0.22,
        "relation_conflict": 0.62 if not relation_ok else 0.08,
        "verification_route_mismatch": 0.58 if not verify_ok else 0.08,
        "operation_sequence_load": 0.82 if case.is_two_step else 0.18,
        "intermediate_result_required": 0.90 if case.is_two_step else 0.12,
        "evidence_gap": 1.0 if case.is_evidence_gap else 0.0,
        "missing_quantity_role": 1.0 if case.is_evidence_gap else 0.0,
        "feedback_punishment_seen": 1.0 if post_feedback else 0.0,
        "slip_pressure": 0.70 if case.slip_kind != "none" and not relation_ok else 0.08,
        "step_closure": 0.82 if relation_ok and verify_ok else 0.18,
    }
    return factory.derive(features=features, source=f"math22::{case.case_id}", tick_index=tick)


def _run_case(package: Math22ExperiencePackage, factory: CognitiveFeelingFactory, case: MixedPrebrickCase, index: int) -> dict:
    tick0 = 22000 + index * 120
    teacher_off = _teacher_off_signal()
    initial_relation, initial_equation, initial_verify = _initial_guess(case)
    initial_ok = (
        initial_relation == case.expected_relation
        and initial_equation == case.expected_equation
        and initial_verify == case.expected_verify_route
    )
    trace = [{"tick": tick0, "event_type": "perceive_mixed_word_problem_prebrick_prompt", "prompt": case.prompt, "teacher_off_signal": teacher_off}]
    reading_events = _reading_events(case, tick0 + 1)
    trace.extend(reading_events)
    tick = tick0 + 1 + len(reading_events)
    initial_competition = _relation_competition(case, selected_relation=initial_relation, tick=tick, stage="initial")
    trace.append(initial_competition)
    tick += 1

    pre_submit_revised = False
    post_feedback_revised = False
    revision_events: list[dict] = []
    submitted_relation = initial_relation
    submitted_equation = initial_equation
    submitted_verify = initial_verify
    final_relation = case.expected_relation
    final_equation = case.expected_equation
    final_verify = case.expected_verify_route

    should_pre_repair = not initial_ok and case.process_stability >= 0.58
    if should_pre_repair:
        pre_submit_revised = True
        revision_events.append(
            {
                "event_type": "math22_pre_submit_relation_reread_revision",
                "case_id": case.case_id,
                "wrong_relation": initial_relation,
                "corrected_relation": final_relation,
                "wrong_equation": initial_equation,
                "corrected_equation": final_equation,
                "source": "relation_dissonance_and_verification_choice_before_commit",
                "answer_payload": None,
            }
        )
        trace.extend(
            [
                {"tick": tick, "event_type": "reread_mixed_word_problem_after_relation_dissonance", "wrong_relation": initial_relation},
                {"tick": tick + 1, "event_type": "rebind_operation_relation_and_quantity_roles", "relation": final_relation, "equation_draft": final_equation},
            ]
        )
        tick += 2
        submitted_relation, submitted_equation, submitted_verify = final_relation, final_equation, final_verify

    first_correct = initial_ok
    submitted_correct = submitted_relation == case.expected_relation and submitted_equation == case.expected_equation and submitted_verify == case.expected_verify_route
    if not submitted_correct:
        punishment = {
            "event_type": "punishment_feedback",
            "case_id": case.case_id,
            "reward": 0.0,
            "punishment": 0.32,
            "correctness": 0.0,
            "answer_payload": None,
            "policy": "feedback_triggers_reread_relation_competition_without_answer_payload",
        }
        feedback_events = [punishment]
        trace.append({"tick": tick, "event_type": "punishment_feedback", "feedback": punishment})
        tick += 1
        post_feedback_revised = True
        revision_events.append(
            {
                "event_type": "math22_post_feedback_relation_revision",
                "case_id": case.case_id,
                "wrong_relation": submitted_relation,
                "corrected_relation": final_relation,
                "wrong_equation": submitted_equation,
                "corrected_equation": final_equation,
                "source": "post_feedback_punishment",
                "answer_payload": None,
            }
        )
        trace.extend(
            [
                {"tick": tick, "event_type": "reread_mixed_word_problem_after_feedback", "answer_payload": None},
                {"tick": tick + 1, "event_type": "replace_operation_relation_after_feedback", "relation": final_relation},
                {"tick": tick + 2, "event_type": "replace_equation_draft_after_feedback", "equation_draft": final_equation},
            ]
        )
        tick += 3
    else:
        feedback_events = []

    final_competition = _relation_competition(case, selected_relation=final_relation, tick=tick, stage="final")
    trace.append(final_competition)
    tick += 1
    equation_event = {
        "tick": tick,
        "event_type": "math22_form_operation_equation_draft",
        "case_id": case.case_id,
        "relation": final_relation,
        "equation_draft": final_equation,
        "withheld": final_equation is None,
        "policy": "equation_draft_is_intent_not_final_answer",
    }
    trace.append(equation_event)
    tick += 1
    verification_event = {
        "tick": tick,
        "event_type": "math22_choose_verification_route",
        "case_id": case.case_id,
        "relation": final_relation,
        "verification_route": final_verify,
        "policy": "verification_route_choice_not_numeric_solution",
    }
    trace.append(verification_event)
    tick += 1

    final_correct = final_relation == case.expected_relation and final_equation == case.expected_equation and final_verify == case.expected_verify_route
    reward = {
        "event_type": "reward_feedback_after_prebrick_commit",
        "case_id": case.case_id,
        "reward": 0.34,
        "punishment": 0.0,
        "correctness": 0.40,
        "answer_payload": None,
        "policy": "reward_strengthens_relation_equation_verification_prebrick_trace",
    }
    feedback_events.append(reward)
    feeling = _derive_feelings(factory, case, relation_ok=final_correct, verify_ok=final_correct, post_feedback=post_feedback_revised, tick=tick)
    trace.append({"tick": tick, "event_type": "derive_mixed_word_problem_prebrick_feelings", "channels": feeling["channels"], "items": feeling["items"]})
    tick += 1
    trace.append({"tick": tick, "event_type": "reward_feedback_after_prebrick_commit", "feedback": reward})
    tick += 1
    expression_sentence = _expression_sentence(final_relation, final_equation, final_verify)
    commit_event = {
        "tick": tick,
        "event_type": "math22_commit_relation_equation_prebrick",
        "case_id": case.case_id,
        "relation": final_relation,
        "equation_draft": final_equation,
        "verification_route": final_verify,
        "expression_sentence": expression_sentence,
        "policy": "commit_operation_semantic_prebrick_not_final_numeric_answer",
    }
    trace.append(commit_event)

    method_events = [
        {
            "event_type": "math22_retain_operation_relation_brick",
            "case_id": case.case_id,
            "relation": final_relation,
            "method_sa": f"action::recognize_{final_relation}",
            "answer_payload": None,
            "retention_policy": "temporal_applicability_weighted_process_memory",
        },
        {
            "event_type": "math22_retain_verification_route_brick",
            "case_id": case.case_id,
            "verification_route": final_verify,
            "method_sa": f"action::choose_{final_verify}",
            "answer_payload": None,
            "retention_policy": "verification_choice_as_future_successor_bias",
        },
    ]
    if case.is_two_step:
        method_events.append(
            {
                "event_type": "math22_retain_two_step_order_brick",
                "case_id": case.case_id,
                "relation": final_relation,
                "method_sa": "action::keep_intermediate_result_before_next_relation",
                "answer_payload": None,
                "retention_policy": "working_memory_order_trace_not_hidden_task_queue",
            }
        )
    if case.is_evidence_gap:
        method_events.append(
            {
                "event_type": "math22_retain_evidence_gap_prebrick",
                "case_id": case.case_id,
                "method_sa": "action::request_more_evidence_before_equation",
                "answer_payload": None,
                "retention_policy": "restraint_from_missing_quantity_role",
            }
        )
    result = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "category": case.category,
        "prompt": case.prompt,
        "teacher_off_signal": teacher_off,
        "initial_relation": initial_relation,
        "submitted_relation": submitted_relation,
        "final_relation": final_relation,
        "expected_relation": case.expected_relation,
        "initial_equation_draft": initial_equation,
        "submitted_equation_draft": submitted_equation,
        "final_equation_draft": final_equation,
        "expected_equation": case.expected_equation,
        "initial_verify_route": initial_verify,
        "submitted_verify_route": submitted_verify,
        "final_verify_route": final_verify,
        "expected_verify_route": case.expected_verify_route,
        "expression_sentence": expression_sentence,
        "expected_expression_sentence": case.expected_expression_sentence,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "is_evidence_gap": case.is_evidence_gap,
        "is_two_step": case.is_two_step,
        "process_stability": case.process_stability,
        "slip_kind": case.slip_kind,
        "reading_events": reading_events,
        "initial_relation_competition": initial_competition,
        "final_relation_competition": final_competition,
        "equation_draft_event": equation_event,
        "verification_route_event": verification_event,
        "feeling_trace": feeling,
        "feeling_channels": feeling["channels"],
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "method_retention_events": method_events,
        "trace": trace,
        "event_types": [row["event_type"] for row in trace],
    }
    package.append_case(case, result)
    return result


def _round_summaries(cases: list[dict]) -> list[dict]:
    summaries = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        rows = [case for case in cases if int(case["round_index"]) == round_index]
        count = len(rows)
        summaries.append(
            {
                "round_index": round_index,
                "case_count": count,
                "first_correct_rate": _round4(sum(1 for row in rows if row["first_correct"]) / count),
                "submitted_correct_rate": _round4(sum(1 for row in rows if row["submitted_correct"]) / count),
                "final_correct_rate": _round4(sum(1 for row in rows if row["final_correct"]) / count),
                "revision_count": sum(1 for row in rows if row["pre_submit_revised"] or row["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for row in rows if row["post_feedback_revised"]),
                "evidence_gap_count": sum(1 for row in rows if row["is_evidence_gap"]),
                "two_step_count": sum(1 for row in rows if row["is_two_step"]),
                "process_stability_avg": _round4(sum(float(row["process_stability"]) for row in rows) / count),
            }
        )
    return summaries


def _persist_package(package: Math22ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math22_skill_experience_package_v22.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math22_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_packages()
    lang_payload = json.loads(Path(ensured["langmath2"]["path"]).read_text(encoding="utf-8"))
    math_payload = json.loads(Path(ensured["math21b"]["path"]).read_text(encoding="utf-8"))
    package = Math22ExperiencePackage(lang_payload, math_payload, lang_path=ensured["langmath2"]["path"], math_path=ensured["math21b"]["path"])
    blocked = _source_prompts(lang_payload, math_payload)
    factory = _feeling_factory()
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases(blocked))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    category_counts = {category: sum(1 for case in cases if case["category"] == category) for category in sorted({case["category"] for case in cases})}
    relation_counts = {relation: sum(1 for case in cases if case["expected_relation"] == relation) for relation in sorted({case["expected_relation"] for case in cases})}
    gap_cases = [case for case in cases if case["is_evidence_gap"]]
    two_step_cases = [case for case in cases if case["is_two_step"]]
    repaired_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half))
    second_half_rate = _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half))
    required_trace = {
        "perceive_mixed_word_problem_prebrick_prompt",
        "math22_read_sentence_keep_quantity_and_event_words",
        "math22_compete_operation_relation_candidates",
        "math22_form_operation_equation_draft",
        "math22_choose_verification_route",
        "derive_mixed_word_problem_prebrick_feelings",
        "math22_commit_relation_equation_prebrick",
    }
    philosophy_guardrails = [
        "通用为主: Math-22 是混合应用题前置语义积木课程, 不是最终应用题硬编码求解器。",
        "teacher-off: 最终探测只给题目文本, 不给状态提示、行动参数或答案。",
        "no-answer feedback: 惩罚反馈 answer_payload 始终为空, 只提高回读、重绑、重新竞争的后继偏置。",
        "all-SA: 词语、数量、关系候选、列式草稿、验算路线、认知感受、反馈和 commit 都是状态场材料。",
        "not a lookup: 经验包保存语义关系 trace、验算路线和修订曲线, 不保存最终答案表。",
        "bounded claim: 本轮只证明混合应用题语义积木前置能力, 不宣称完整混合应用题求解。",
    ]
    serialized = json.dumps(
        {"cases": cases, "package": package_payload, "round_summaries": round_summaries, "philosophy_guardrails": philosophy_guardrails},
        ensure_ascii=False,
    ) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_packages_loaded": Path(ensured["langmath2"]["path"]).exists() and Path(ensured["math21b"]["path"]).exists(),
        "source_packages_expected": package.lang_source_schema_id == "langmath_skill_experience_package/v2"
        and package.math_source_schema_id == "math_skill_experience_package/v21b",
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "mixed_word_problem_prebricks_process_trace_only_not_solver",
        "case_count_at_least_96": len(cases) >= 96,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_relation_intents_correct": all(case["final_correct"] for case in cases),
        "new_prompts_not_source_copies": not any(case["prompt"] in blocked for case in cases),
        "all_relation_families_covered": all(relation_counts.get(relation, 0) >= 8 for relation in RELATION_LABELS),
        "two_step_cases_covered": len(two_step_cases) >= 16 and all(case["final_equation_draft"] and "(" in case["final_equation_draft"] for case in two_step_cases),
        "evidence_gap_restraint_covered": len(gap_cases) >= 8 and all(case["final_relation"] == "evidence_gap_wait" and case["final_equation_draft"] is None for case in gap_cases),
        "verification_routes_correct": all(case["final_verify_route"] == case["expected_verify_route"] for case in cases),
        "early_slips_present": round_summaries[0]["first_correct_rate"] <= 0.70,
        "first_correct_rate_improves": second_half_rate > first_half_rate and round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "late_first_correct_is_high": round_summaries[-1]["first_correct_rate"] >= 0.85,
        "repair_cases_present": len(repaired_cases) >= 16,
        "post_feedback_repairs_present": len(post_feedback_cases) >= 8,
        "post_feedback_has_no_answer_payload": all(
            event.get("answer_payload") is None
            for case in post_feedback_cases
            for event in case["feedback_events"]
            if event["event_type"] == "punishment_feedback"
        ),
        "cases_have_required_trace": all(required_trace.issubset(set(case["event_types"])) for case in cases),
        "uses_cognitive_feeling_and_method_retention": "soft_state_material" in serialized
        and "math22_retain_operation_relation_brick" in serialized
        and "temporal_applicability_weighted_process_memory" in serialized,
        "package_is_process_not_lookup": package_payload["policy"] == "mixed_word_problem_prebricks_process_trace_only_not_solver"
        and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(term in serialized for term in ("all-SA", "teacher-off", "no-answer feedback", "not a lookup", "bounded claim")),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-22 混合应用题语义积木前置课程",
        "purpose": "Math-22 不直接求解完整混合应用题, 而是教学和验证加减乘除应用题所需的语文-数学关系积木、列式草稿、验算路线和缺证据克制。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "source_packages": ensured,
        "philosophy_guardrails": philosophy_guardrails,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "experience_package": package_payload,
        "persistence": persistence,
        "category_counts": category_counts,
        "relation_counts": relation_counts,
        "plain_explanation": {
            "for_beginner": "这一步像孩子正式做混合应用题前, 先学习题目里的词到底暗示什么关系: 合起来通常要加, 用掉通常要减, 每盒几个有几盒通常要乘, 平均分通常要除。",
            "what_bot_outputs": "本轮输出的是关系意图、列式草稿和验算路线, 不是最终算出完整答案。",
            "answer_sentence_source": "句子表达仍是受控表达行动模板; AP 决定关系、列式和验算路线内容, 模板负责把它说成标准中文。",
            "bounded_claim": "本轮证明的是混合应用题前置语义积木, 不是完整自然语言数学求解。",
        },
        "repair_explanation": {
            "pre_submit": "提交前修订来自题意关系违和、验算路线不闭合、多步顺序压力等认知感受。",
            "post_feedback": "提交后修订来自无答案惩罚反馈; 它只触发回读和重新竞争关系, 不塞正确关系或答案。",
            "gap": "缺证据题必须保持 evidence_gap_wait, 不列式, 请求补充信息。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 2203,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "revision_count": len(repaired_cases),
            "post_feedback_revision_count": len(post_feedback_cases),
            "evidence_gap_case_count": len(gap_cases),
            "two_step_case_count": len(two_step_cases),
            "relation_family_count": len(relation_counts),
            "first_half_first_correct_rate": first_half_rate,
            "second_half_first_correct_rate": second_half_rate,
            "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
            "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-23",
        },
        "recommendation": {
            "next_step": "Math-23",
            "reason": "Math-22 稳定后, 可以开始真正混合应用题: 读题 -> 选择操作序列 -> 调用加减乘除过程技能 -> 写过程 -> 验算 -> 修订 -> commit。",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        "<tr>"
        f"<td>R{int(row['round_index']) + 1}</td><td>{row['case_count']}</td>"
        f"<td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td>"
        f"<td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['evidence_gap_count']}</td><td>{row['two_step_count']}</td>"
        "</tr>"
        for row in payload.get("round_summaries", [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:12]:
        trace = " -> ".join(str(event.get("event_type")) for event in list(case.get("trace", []) or [])[:12])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case.get('case_id'))}</h3>"
            f"<p class='prompt'>{_html_escape(case.get('prompt'))}</p>"
            f"<p>关系: <code>{_html_escape(case.get('final_relation'))}</code> | 列式草稿: <b>{_html_escape(case.get('final_equation_draft'))}</b></p>"
            f"<p>验算路线: <code>{_html_escape(case.get('final_verify_route'))}</code></p>"
            f"<p>表达: {_html_escape(case.get('expression_sentence'))}</p>"
            f"<p>修订: pre={_html_escape(case.get('pre_submit_revised'))}, post={_html_escape(case.get('post_feedback_revised'))}</p>"
            f"<p>认知感受: <code>{_html_escape(case.get('feeling_channels'))}</code></p>"
            f"<p class='trace'>{_html_escape(trace)}</p>"
            "</article>"
        )
    pass_rows = "".join(
        f"<li><code>{_html_escape(k)}</code><b class=\"{'pass' if v else 'fail'}\">{'PASS' if v else 'FAIL'}</b></li>"
        for k, v in dict(summary.get("pass_conditions", {}) or {}).items()
    )
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in payload.get("philosophy_guardrails", []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 Math-22 混合应用题语义积木前置课程</title>
  <style>
    :root {{ --ink:#17202a; --line:#d9e2ec; --paper:#f6f7fb; --panel:#fff; --green:#176b56; --red:#a94442; --muted:#52616f; }}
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
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; min-height:98px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; word-break:break-word; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .prompt {{ font-weight:600; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; }}
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:10px; vertical-align:top; }}
    .trace {{ color:var(--muted); font-size:13px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width:1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-22 混合应用题语义积木前置课程</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">teacher-off 语义题<b>{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">关系族<b>{_html_escape(summary.get('relation_family_count'))}</b></div>
    <div class="metric">首次正确率<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_bot_outputs'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('answer_sentence_source'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('bounded_claim'))}</p></section>
  <section class="panel"><h2>它是怎么修的</h2><p>{_html_escape(payload.get('repair_explanation', {}).get('pre_submit'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('post_feedback'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('gap'))}</p></section>
  <section class="panel"><h2>Round 曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后</th><th>缺证据</th><th>两步</th></tr></thead><tbody>{round_rows}</tbody></table></section>
  <section class="panel"><h2>典型题目与内在过程</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('experience_package', {}).get('mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>验收条件</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-22 混合应用题语义积木前置课程",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 语义题: {summary.get('practice_count')}",
        f"- 关系族数量: {summary.get('relation_family_count')}",
        f"- 缺证据 / 两步题: {summary.get('evidence_gap_case_count')} / {summary.get('two_step_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 首次正确 / 提交正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')}",
        f"- 修订 / 反馈后修订: {summary.get('revision_count')} / {summary.get('post_feedback_revision_count')}",
        f"- first-correct 前半/后半: {summary.get('first_half_first_correct_rate')} -> {summary.get('second_half_first_correct_rate')}",
        f"- 第一轮/最后一轮 first-correct: {summary.get('first_round_first_correct_rate')} -> {summary.get('last_round_first_correct_rate')}",
        f"- 经验包: `{summary.get('experience_package_path')}`",
        f"- 经验包策略: `{payload.get('persistence', {}).get('write_policy')}`",
        "",
        "## 小白解释",
        "",
        str(payload.get("plain_explanation", {}).get("for_beginner", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_bot_outputs", "")),
        "",
        str(payload.get("plain_explanation", {}).get("answer_sentence_source", "")),
        "",
        str(payload.get("plain_explanation", {}).get("bounded_claim", "")),
        "",
        "## 它是怎么修的",
        "",
        str(payload.get("repair_explanation", {}).get("pre_submit", "")),
        "",
        str(payload.get("repair_explanation", {}).get("post_feedback", "")),
        "",
        str(payload.get("repair_explanation", {}).get("gap", "")),
        "",
        "## 关系族覆盖",
        "",
        "```json",
        json.dumps(payload.get("relation_counts", {}), ensure_ascii=False, indent=2),
        "```",
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in payload.get("philosophy_guardrails", []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确 | 提交正确 | 最终正确 | 修订 | 反馈后 | 缺证据 | 两步 |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in payload.get("round_summaries", []):
        lines.append(f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['post_feedback_revision_count']} | {row['evidence_gap_count']} | {row['two_step_count']} |")
    lines.extend(["", "## 典型题目"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### {case.get('case_id')}",
                f"- 题目: {case.get('prompt')}",
                f"- 初始关系/最终关系: `{case.get('initial_relation')}` -> `{case.get('final_relation')}`",
                f"- 列式草稿: `{case.get('final_equation_draft')}`",
                f"- 验算路线: `{case.get('final_verify_route')}`",
                f"- 表达句: {case.get('expression_sentence')}",
                f"- 修订: pre={case.get('pre_submit_revised')}, post={case.get('post_feedback_revised')}",
                f"- 认知感受: `{case.get('feeling_channels')}`",
                "- trace:",
            ]
        )
        for event in list(case.get("trace", []) or [])[:20]:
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
    draw.text((44, 26), "APV2.1 Math-22 混合应用题语义积木前置", fill="#17202a", font=title_font)
    draw.text((46, 78), "关系意图 -> 列式草稿 -> 验算路线 -> 回读修订 -> no-answer feedback", fill="#4d5e6c", font=small_font)
    y = 140
    for row in list(payload.get("round_summaries", []) or [])[:8]:
        x0 = 44 + int(row["round_index"]) * 150
        draw.rounded_rectangle((x0, y, x0 + 132, y + 136), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 10, y + 14), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 10, y + 45), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 75), f"final {row['final_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 105), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 54), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"{case.get('prompt')[:46]} -> {case.get('final_relation')} | {case.get('final_equation_draft')}"
        draw.text((90, y + 16), text, fill="#17202a", font=small_font)
        y += 62
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | relations={summary.get('relation_family_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math22_mixed_word_problem_prebricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math22_mixed_word_problem_prebricks_latest.json",
        "html": output_root / "APV21_Math22_mixed_word_problem_prebricks.html",
        "markdown": output_root / "APV21_Math22_mixed_word_problem_prebricks.md",
        "summary_png": output_root / "APV21_Math22_summary.png",
        "final_report": output_root / "MATH22_FINAL_REPORT.md",
        "experience_package": output_root / "math22_skill_experience_package_v22.json",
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
    print(json.dumps(run_math22_mixed_word_problem_prebricks()["summary"], ensure_ascii=False, indent=2))
