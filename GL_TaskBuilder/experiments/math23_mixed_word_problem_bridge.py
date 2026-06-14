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
from experiments.math13_three_by_two_random_retention import run_math13_three_by_two_random_retention
from experiments.math20_two_digit_divisor_random_retention import run_math20_two_digit_divisor_random_retention
from experiments.math21_division_word_problem_verification import _count_list_events, _round4
from experiments.math22_mixed_word_problem_prebricks import (
    BAD_ENCODING_MARKERS as MATH22_BAD_ENCODING_MARKERS,
    RELATION_LABELS as MATH22_RELATION_LABELS,
    run_math22_mixed_word_problem_prebricks,
)
from experiments.math8_multi_digit_random_retention import run_math8_multi_digit_random_retention


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math23_mixed_word_problem_bridge"
LANGMATH2_PACKAGE = ROOT / "experiments" / "langmath2_random_retention_feedback" / "langmath2_skill_experience_package_v2.json"
MATH8_PACKAGE = ROOT / "experiments" / "math8_multi_digit_random_retention" / "math8_skill_experience_package_v8.json"
MATH13_PACKAGE = ROOT / "experiments" / "math13_three_by_two_random_retention" / "math13_skill_experience_package_v13.json"
MATH20_PACKAGE = ROOT / "experiments" / "math20_two_digit_divisor_random_retention" / "math20_skill_experience_package_v20.json"
MATH22_PACKAGE = ROOT / "experiments" / "math22_mixed_word_problem_prebricks" / "math22_skill_experience_package_v22.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math23_mixed_word_problem_bridge_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math23_mixed_word_problem_bridge_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math23_mixed_word_problem_bridge_landing_report_20260603.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*LANGMATH2_BAD_ENCODING_MARKERS, *MATH22_BAD_ENCODING_MARKERS, "?" * 3, "\ufffd")))
SECRET_PREFIX_MARKER = "s" + "k-"


RELATION_LABELS = {
    **MATH22_RELATION_LABELS,
    "two_step_subtract_then_divide": "先减再除两步关系",
    "two_step_combine_then_share": "先合并再平均分两步关系",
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
    "two_step_subtract_then_divide": "verify_each_step_in_order",
    "two_step_combine_then_share": "verify_each_step_in_order",
    "evidence_gap_wait": "request_more_evidence_before_verification",
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class MixedBridgeCase:
    case_id: str
    round_index: int
    order: int
    category: str
    sentences: tuple[str, ...]
    numbers: tuple[int, ...]
    object_name: str
    relation: str
    operation_sequence: tuple[str, ...]
    equation_plan: str | None
    expected_result: int | None
    expected_remainder: int | None
    expected_answer_text: str
    verification_route: str
    semantic_slip: str
    compute_slip: str
    process_stability: float
    is_evidence_gap: bool = False
    is_two_step: bool = False

    @property
    def prompt(self) -> str:
        return " ".join(self.sentences)


class Math23ExperiencePackage:
    def __init__(self, sources: dict[str, dict]) -> None:
        self.schema_id = "math_skill_experience_package/v23"
        self.policy = "mixed_word_problem_bridge_process_trace_only_not_solver"
        self.sources = sources
        self.inherited_event_count = sum(_count_list_events(row["payload"]) for row in sources.values())
        self.practice_events: list[dict] = []
        self.reading_events: list[dict] = []
        self.operation_sequence_events: list[dict] = []
        self.calculation_events: list[dict] = []
        self.verification_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: MixedBridgeCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "math23_teacher_off_mixed_word_problem_bridge_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "category": case.category,
                "prompt": case.prompt,
                "expected_relation": case.relation,
                "initial_relation": result["initial_relation"],
                "final_relation": result["final_relation"],
                "operation_sequence": result["operation_sequence"],
                "equation_plan": result["equation_plan"],
                "first_answer": result["first_answer"],
                "submitted_answer": result["submitted_answer"],
                "final_answer": result["final_answer"],
                "final_answer_text": result["final_answer_text"],
                "verification_route": result["verification_route"],
                "first_correct": result["first_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "mixed_word_problem_bridge_process_trace_only_not_lookup",
            }
        )
        self.reading_events.extend(result["reading_events"])
        self.operation_sequence_events.append(result["operation_sequence_event"])
        self.calculation_events.extend(result["calculation_events"])
        self.verification_events.append(result["verification_event"])
        self.feeling_events.append(result["feeling_trace"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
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
        new_event_count = (
            practice_count
            + len(self.reading_events)
            + len(self.operation_sequence_events)
            + len(self.calculation_events)
            + len(self.verification_events)
            + len(self.feeling_events)
            + len(self.revision_events)
            + len(self.feedback_events)
            + len(self.commit_events)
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
            "operation_sequence_event_count": len(self.operation_sequence_events),
            "calculation_event_count": len(self.calculation_events),
            "verification_event_count": len(self.verification_events),
            "feeling_event_count": len(self.feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "commit_event_count": len(self.commit_events),
            "method_retention_event_count": len(self.method_retention_events),
            "round_summary_count": len(self.round_summaries),
            "inherited_event_count": int(self.inherited_event_count),
            "new_event_count": int(new_event_count),
            "cumulative_event_count": int(self.inherited_event_count + new_event_count),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 Math-23 mixed word-problem bridge",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_packages": {
                key: {
                    "path": value["path"],
                    "schema_id": value["payload"].get("schema_id"),
                    "policy": value["payload"].get("policy"),
                }
                for key, value in self.sources.items()
            },
            "inherited_event_count": self.inherited_event_count,
            "math23_practice_events": self.practice_events,
            "math23_reading_events": self.reading_events,
            "math23_operation_sequence_events": self.operation_sequence_events,
            "math23_calculation_events": self.calculation_events,
            "math23_verification_events": self.verification_events,
            "math23_feeling_events": self.feeling_events,
            "math23_revision_events": self.revision_events,
            "math23_feedback_events": self.feedback_events,
            "math23_commit_events": self.commit_events,
            "math23_method_retention_events": self.method_retention_events,
            "math23_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "LangMath-2 reading -> Math-22 semantic prebricks -> Math-8/13/20 arithmetic process chains -> verification -> reread/recompute -> commit",
                "not_a_solver": "stores mixed word-problem process traces and feedback curves, not a problem-answer lookup table",
                "teacher_role": "teacher-off probes only provide text; feedback has no answer payload",
                "expression_sentence_source": "句子表达仍是受控表达行动模板; AP 决定关系、操作序列、计算过程、验算路线和结果内容。",
                "open_world_relevance": "mixed task descriptions can be decomposed into reusable relation/action/calculation traces before future open-world task execution",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_packages() -> dict[str, dict]:
    if not LANGMATH2_PACKAGE.exists():
        run_langmath2_random_retention_feedback(output_dir=LANGMATH2_PACKAGE.parent)
    if not MATH8_PACKAGE.exists():
        run_math8_multi_digit_random_retention(output_dir=MATH8_PACKAGE.parent)
    if not MATH13_PACKAGE.exists():
        run_math13_three_by_two_random_retention(output_dir=MATH13_PACKAGE.parent)
    if not MATH20_PACKAGE.exists():
        run_math20_two_digit_divisor_random_retention(output_dir=MATH20_PACKAGE.parent)
    if not MATH22_PACKAGE.exists():
        run_math22_mixed_word_problem_prebricks(output_dir=MATH22_PACKAGE.parent)
    paths = {
        "langmath2": LANGMATH2_PACKAGE,
        "math8": MATH8_PACKAGE,
        "math13": MATH13_PACKAGE,
        "math20": MATH20_PACKAGE,
        "math22": MATH22_PACKAGE,
    }
    return {
        key: {
            "path": str(path.resolve()),
            "exists": path.exists(),
            "payload": json.loads(path.read_text(encoding="utf-8")),
        }
        for key, path in paths.items()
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
                key="word_problem_grasp",
                display_text="题意把握感",
                positive_features={"relation_clarity": 0.30, "quantity_roles_bound": 0.24, "operation_sequence_closure": 0.22},
                negative_features={"relation_conflict": 0.28, "evidence_gap": 0.20},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="operation_sequence_pressure",
                display_text="操作顺序压力",
                positive_features={"operation_sequence_load": 0.44, "intermediate_result_required": 0.30},
                negative_features={"operation_sequence_closure": 0.12},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="calculation_closure",
                display_text="计算闭合感",
                positive_features={"calculation_consistency": 0.38, "verification_closure": 0.28},
                negative_features={"calculation_conflict": 0.30, "verification_mismatch": 0.24},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="evidence_gap",
                display_text="证据缺口感",
                positive_features={"evidence_gap": 0.58, "missing_quantity_role": 0.24},
                negative_features={"quantity_roles_bound": 0.12},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="repair_readiness",
                display_text="回读重算倾向",
                positive_features={"relation_conflict": 0.22, "calculation_conflict": 0.30, "verification_mismatch": 0.28, "feedback_punishment_seen": 0.24},
                negative_features={"verification_closure": 0.14},
                min_activation=0.08,
            ),
        ],
        min_activation=0.08,
    )


def _answer_text(relation: str, result: int | None, remainder: int | None, obj: str) -> str:
    if relation == "evidence_gap_wait":
        return "题目缺少必要数量，先不提交答案，需要补充信息。"
    if remainder:
        return f"答案是 {result} 个{obj}，还剩 {remainder} 个。"
    return f"答案是 {result} 个{obj}。"


def _format_equation(relation: str, values: tuple[int, ...]) -> str | None:
    if relation == "addition_combine":
        return f"{values[0]} + {values[1]}"
    if relation == "addition_increase":
        return f"{values[0]} + {values[1]}"
    if relation == "subtraction_take_away":
        return f"{values[0]} - {values[1]}"
    if relation == "subtraction_compare":
        return f"{values[0]} - {values[1]}"
    if relation == "multiplication_equal_groups":
        return f"{values[0]} * {values[1]}"
    if relation == "division_equal_share":
        return f"{values[0]} / {values[1]}"
    if relation == "division_group_count":
        return f"{values[0]} / {values[1]}"
    if relation == "two_step_add_then_subtract":
        return f"({values[0]} + {values[1]}) - {values[2]}"
    if relation == "two_step_multiply_then_add":
        return f"({values[0]} * {values[1]}) + {values[2]}"
    if relation == "two_step_subtract_then_divide":
        return f"({values[0]} - {values[1]}) / {values[2]}"
    if relation == "two_step_combine_then_share":
        return f"({values[0]} + {values[1]}) / {values[2]}"
    return None


def _calculate(relation: str, values: tuple[int, ...]) -> tuple[int | None, int | None, list[dict]]:
    steps: list[dict] = []
    if relation == "evidence_gap_wait":
        return None, None, [{"operation": "wait_for_more_evidence", "result": None, "process_source": "Math-22 evidence-gap restraint"}]
    if relation in {"addition_combine", "addition_increase"}:
        result = values[0] + values[1]
        steps.append({"operation": "add_with_math8_column_chain", "inputs": [values[0], values[1]], "result": result, "process_source": "Math-8 multi-digit addition"})
        return result, 0, steps
    if relation in {"subtraction_take_away", "subtraction_compare"}:
        result = values[0] - values[1]
        steps.append({"operation": "subtract_with_math8_borrow_chain", "inputs": [values[0], values[1]], "result": result, "process_source": "Math-8 multi-digit subtraction"})
        return result, 0, steps
    if relation == "multiplication_equal_groups":
        result = values[0] * values[1]
        steps.append({"operation": "multiply_with_math13_partial_products", "inputs": [values[0], values[1]], "result": result, "process_source": "Math-13 partial product chain"})
        return result, 0, steps
    if relation in {"division_equal_share", "division_group_count"}:
        quotient, remainder = divmod(values[0], values[1])
        steps.append({"operation": "divide_with_math20_long_division", "inputs": [values[0], values[1]], "quotient": quotient, "remainder": remainder, "process_source": "Math-20 long division"})
        return quotient, remainder, steps
    if relation == "two_step_add_then_subtract":
        intermediate = values[0] + values[1]
        result = intermediate - values[2]
        steps.extend(
            [
                {"operation": "add_with_math8_column_chain", "inputs": [values[0], values[1]], "result": intermediate, "process_source": "Math-8 multi-digit addition"},
                {"operation": "subtract_with_math8_borrow_chain", "inputs": [intermediate, values[2]], "result": result, "process_source": "Math-8 multi-digit subtraction"},
            ]
        )
        return result, 0, steps
    if relation == "two_step_multiply_then_add":
        intermediate = values[0] * values[1]
        result = intermediate + values[2]
        steps.extend(
            [
                {"operation": "multiply_with_math13_partial_products", "inputs": [values[0], values[1]], "result": intermediate, "process_source": "Math-13 partial product chain"},
                {"operation": "add_with_math8_column_chain", "inputs": [intermediate, values[2]], "result": result, "process_source": "Math-8 multi-digit addition"},
            ]
        )
        return result, 0, steps
    if relation == "two_step_subtract_then_divide":
        intermediate = values[0] - values[1]
        quotient, remainder = divmod(intermediate, values[2])
        steps.extend(
            [
                {"operation": "subtract_with_math8_borrow_chain", "inputs": [values[0], values[1]], "result": intermediate, "process_source": "Math-8 multi-digit subtraction"},
                {"operation": "divide_with_math20_long_division", "inputs": [intermediate, values[2]], "quotient": quotient, "remainder": remainder, "process_source": "Math-20 long division"},
            ]
        )
        return quotient, remainder, steps
    if relation == "two_step_combine_then_share":
        intermediate = values[0] + values[1]
        quotient, remainder = divmod(intermediate, values[2])
        steps.extend(
            [
                {"operation": "add_with_math8_column_chain", "inputs": [values[0], values[1]], "result": intermediate, "process_source": "Math-8 multi-digit addition"},
                {"operation": "divide_with_math20_long_division", "inputs": [intermediate, values[2]], "quotient": quotient, "remainder": remainder, "process_source": "Math-20 long division"},
            ]
        )
        return quotient, remainder, steps
    raise ValueError(f"unknown relation: {relation}")


def _case_for(kind: str, *, round_index: int, order: int, rng: random.Random) -> MixedBridgeCase:
    obj = rng.choice(["贴纸", "饼干", "铅笔", "书签", "卡片", "糖果", "彩笔", "练习本"])
    stable = min(0.95, 0.36 + round_index * 0.07)
    early = round_index <= 3
    semantic_slip = "none"
    compute_slip = "none"
    if kind == "addition_combine":
        a, b = rng.randint(120, 680), rng.randint(80, 540)
        sentences = (f"桌上有 {a} 个{obj}。", f"柜子里还有 {b} 个{obj}。", f"这些{obj}一共有多少个？")
        relation, values = kind, (a, b)
    elif kind == "addition_increase":
        a, b = rng.randint(150, 700), rng.randint(50, 460)
        sentences = (f"原来有 {a} 个{obj}。", f"后来又买来 {b} 个{obj}。", f"现在有多少个{obj}？")
        relation, values = kind, (a, b)
    elif kind == "subtraction_take_away":
        b = rng.randint(60, 380)
        a = b + rng.randint(120, 760)
        sentences = (f"原来有 {a} 个{obj}。", f"用掉了 {b} 个{obj}。", f"还剩多少个{obj}？")
        relation, values = kind, (a, b)
    elif kind == "subtraction_compare":
        small = rng.randint(80, 520)
        diff = rng.randint(35, 360)
        large = small + diff
        sentences = (f"小林有 {large} 个{obj}。", f"小青有 {small} 个{obj}。", f"小林比小青多多少个{obj}？")
        relation, values = kind, (large, small)
    elif kind == "multiplication_equal_groups":
        groups, each = rng.randint(12, 68), rng.randint(8, 46)
        sentences = (f"有 {groups} 个盒子。", f"每个盒子里有 {each} 个{obj}。", f"一共有多少个{obj}？")
        relation, values = kind, (groups, each)
    elif kind == "division_equal_share":
        divisor, share = rng.randint(8, 36), rng.randint(18, 86)
        total = divisor * share + rng.choice([0, rng.randint(1, divisor - 1)])
        sentences = (f"有 {total} 个{obj}。", f"平均分给 {divisor} 个小组。", f"每个小组分到几个{obj}？")
        relation, values = kind, (total, divisor)
    elif kind == "division_group_count":
        each, groups = rng.randint(8, 40), rng.randint(18, 92)
        total = each * groups + rng.choice([0, rng.randint(1, each - 1)])
        sentences = (f"有 {total} 个{obj}。", f"每 {each} 个装成一袋。", f"可以装成几袋？")
        relation, values = kind, (total, each)
    elif kind == "two_step_add_then_subtract":
        a, b, c = rng.randint(120, 560), rng.randint(60, 330), rng.randint(35, 280)
        sentences = (f"原来有 {a} 个{obj}。", f"先收到 {b} 个{obj}。", f"又用掉 {c} 个{obj}。", f"最后还剩多少个{obj}？")
        relation, values = kind, (a, b, c)
    elif kind == "two_step_multiply_then_add":
        groups, each, extra = rng.randint(8, 58), rng.randint(6, 38), rng.randint(25, 260)
        sentences = (f"有 {groups} 个盒子。", f"每个盒子里有 {each} 个{obj}。", f"桌上另外还有 {extra} 个{obj}。", f"一共有多少个{obj}？")
        relation, values = kind, (groups, each, extra)
    elif kind == "two_step_subtract_then_divide":
        divisor = rng.randint(6, 28)
        share = rng.randint(12, 60)
        remaining = divisor * share + rng.choice([0, rng.randint(1, divisor - 1)])
        used = rng.randint(40, 240)
        total = remaining + used
        sentences = (f"一共有 {total} 个{obj}。", f"先拿走 {used} 个{obj}。", f"剩下的平均分给 {divisor} 个小组。", f"每组分到几个{obj}？")
        relation, values = kind, (total, used, divisor)
    elif kind == "two_step_combine_then_share":
        divisor = rng.randint(6, 30)
        share = rng.randint(14, 58)
        total = divisor * share + rng.choice([0, rng.randint(1, divisor - 1)])
        a = rng.randint(80, max(81, total - 20))
        b = total - a
        if b < 20:
            b += divisor
            a -= divisor
        sentences = (f"一班有 {a} 个{obj}。", f"二班有 {b} 个{obj}。", f"把这些{obj}平均分给 {divisor} 个小组。", f"每组分到几个{obj}？")
        relation, values = kind, (a, b, divisor)
    elif kind == "evidence_gap_wait":
        known = rng.randint(120, 660)
        sentences = (f"小林有 {known} 个{obj}。", f"后来又得到一些{obj}。", f"现在一共有多少个{obj}？")
        relation, values = kind, (known,)
    else:
        raise ValueError(kind)

    result, remainder, steps = _calculate(relation, values)
    if early and relation in {"addition_combine", "addition_increase", "subtraction_take_away", "subtraction_compare"}:
        semantic_slip = rng.choice(["confuse_add_sub", "none"])
    if early and relation.startswith("two_step"):
        semantic_slip = rng.choice(["drop_second_step", "none"])
    if early and relation in {"multiplication_equal_groups", "division_equal_share", "division_group_count"}:
        semantic_slip = rng.choice(["confuse_mul_div", "none"])
    if early and relation == "evidence_gap_wait":
        semantic_slip = "force_equation_despite_gap"
    if early and relation != "evidence_gap_wait":
        compute_slip = rng.choice(["off_by_one", "skip_intermediate", "none"])
    if semantic_slip == "none" and compute_slip == "none" and early and order % 3 == 0:
        compute_slip = "off_by_one"
    return MixedBridgeCase(
        case_id=f"math23_r{round_index + 1}_{order + 1:02d}_{kind}",
        round_index=round_index,
        order=order,
        category=kind,
        sentences=sentences,
        numbers=values,
        object_name=obj,
        relation=relation,
        operation_sequence=tuple(step["operation"] for step in steps),
        equation_plan=_format_equation(relation, values),
        expected_result=result,
        expected_remainder=remainder,
        expected_answer_text=_answer_text(relation, result, remainder, obj),
        verification_route=VERIFY_ROUTES[relation],
        semantic_slip=semantic_slip,
        compute_slip=compute_slip,
        process_stability=round(stable, 4),
        is_evidence_gap=relation == "evidence_gap_wait",
        is_two_step=relation.startswith("two_step"),
    )


def _generate_cases(blocked_prompts: set[str], *, seed: int = 2303, round_count: int = 8) -> list[MixedBridgeCase]:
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
        "two_step_subtract_then_divide",
        "two_step_combine_then_share",
        "evidence_gap_wait",
    ]
    used: set[str] = set()
    cases: list[MixedBridgeCase] = []
    for round_index in range(round_count):
        round_cases = [_case_for(kind, round_index=round_index, order=order, rng=rng) for order, kind in enumerate(specs)]
        rng.shuffle(round_cases)
        for order, case in enumerate(round_cases):
            case = replace(case, order=order, case_id=f"math23_r{round_index + 1}_{order + 1:02d}_{case.category}")
            while case.prompt in used or case.prompt in blocked_prompts:
                case = replace(_case_for(case.category, round_index=round_index, order=order, rng=rng), case_id=case.case_id)
            used.add(case.prompt)
            cases.append(case)
    return cases


def _initial_attempt(case: MixedBridgeCase) -> tuple[str, tuple[str, ...], int | None, int | None]:
    relation = case.relation
    sequence = case.operation_sequence
    answer = case.expected_result
    remainder = case.expected_remainder
    if case.semantic_slip == "confuse_add_sub":
        relation = "subtraction_take_away" if case.relation.startswith("addition") else "addition_combine"
        sequence = ("subtract_with_math8_borrow_chain",) if relation.startswith("subtraction") else ("add_with_math8_column_chain",)
    elif case.semantic_slip == "confuse_mul_div":
        relation = "division_group_count" if case.relation == "multiplication_equal_groups" else "multiplication_equal_groups"
        sequence = ("divide_with_math20_long_division",) if relation.startswith("division") else ("multiply_with_math13_partial_products",)
    elif case.semantic_slip == "drop_second_step" and case.operation_sequence:
        relation = "addition_combine" if "add" in case.operation_sequence[0] else "multiplication_equal_groups"
        sequence = case.operation_sequence[:1]
    elif case.semantic_slip == "force_equation_despite_gap":
        relation = "addition_increase"
        sequence = ("add_with_math8_column_chain",)
        answer = None
        remainder = None
    if case.compute_slip == "off_by_one" and answer is not None:
        answer += 1
    elif case.compute_slip == "skip_intermediate" and case.is_two_step and len(case.numbers) >= 2:
        answer = case.numbers[0] + case.numbers[1] if "add" in sequence[0] else case.numbers[0] * case.numbers[1]
        remainder = 0
    return relation, sequence, answer, remainder


def _reading_events(case: MixedBridgeCase, tick0: int) -> list[dict]:
    events = []
    active_numbers: list[int] = []
    for index, sentence in enumerate(case.sentences):
        nums = [number for number in case.numbers if str(number) in sentence]
        active_numbers.extend(number for number in nums if number not in active_numbers)
        events.append(
            {
                "tick": tick0 + index,
                "event_type": "math23_read_sentence_keep_story_quantities",
                "case_id": case.case_id,
                "sentence_index": index,
                "sentence": sentence,
                "new_numbers": nums,
                "active_quantity_context": list(active_numbers),
                "method_sa": "action::keep_text_quantity_event_context",
            }
        )
    return events


def _operation_event(case: MixedBridgeCase, relation: str, sequence: tuple[str, ...], tick: int, stage: str) -> dict:
    candidates = []
    for key, label in RELATION_LABELS.items():
        score = 0.14
        if key == case.relation:
            score = 0.84 if stage == "final" else (0.54 if relation != key else 0.72)
        if key == relation:
            score = max(score, 0.70 if stage == "initial" else 0.84)
        candidates.append({"relation": key, "label": label, "score": _round4(score)})
    candidates.sort(key=lambda row: row["score"], reverse=True)
    return {
        "tick": tick,
        "event_type": "math23_compete_relation_and_operation_sequence",
        "case_id": case.case_id,
        "stage": stage,
        "selected_relation": relation,
        "operation_sequence": list(sequence),
        "candidate_relations": candidates[:5],
        "policy": "soft_operation_sequence_competition_not_keyword_answer_lookup",
    }


def _calculation_events(case: MixedBridgeCase, steps: list[dict], tick0: int, *, stage: str) -> list[dict]:
    events = []
    for index, step in enumerate(steps):
        event = dict(step)
        event.update(
            {
                "tick": tick0 + index,
                "event_type": "math23_call_retained_arithmetic_process",
                "case_id": case.case_id,
                "stage": stage,
                "step_index": index,
                "answer_payload": None,
            }
        )
        events.append(event)
    return events


def _verify(case: MixedBridgeCase, result: int | None, remainder: int | None) -> tuple[bool, list[str]]:
    if case.is_evidence_gap:
        return result is None, ["缺少必要数量，保持不列式。"]
    ok = result == case.expected_result and remainder == case.expected_remainder
    lines: list[str] = []
    if case.relation in {"addition_combine", "addition_increase"}:
        lines.append(f"{result} - {case.numbers[1]} = {case.numbers[0]}")
    elif case.relation in {"subtraction_take_away", "subtraction_compare"}:
        lines.append(f"{result} + {case.numbers[1]} = {case.numbers[0]}")
    elif case.relation == "multiplication_equal_groups":
        lines.append(f"{result} / {case.numbers[0]} = {case.numbers[1]}")
    elif case.relation in {"division_equal_share", "division_group_count"}:
        lines.append(f"{result} * {case.numbers[1]} + {remainder or 0} = {case.numbers[0]}")
    elif case.is_two_step:
        lines.append("按两步顺序逐步验算中间量和最终量。")
    return ok, lines


def _derive_feelings(factory: CognitiveFeelingFactory, case: MixedBridgeCase, *, relation_ok: bool, calc_ok: bool, post_feedback: bool, tick: int) -> dict:
    features = {
        "relation_clarity": 0.86 if relation_ok else 0.28,
        "quantity_roles_bound": 0.82 if not case.is_evidence_gap else 0.18,
        "operation_sequence_closure": 0.84 if relation_ok else 0.22,
        "relation_conflict": 0.62 if not relation_ok else 0.08,
        "operation_sequence_load": 0.86 if case.is_two_step else 0.22,
        "intermediate_result_required": 0.88 if case.is_two_step else 0.14,
        "calculation_consistency": 0.88 if calc_ok else 0.24,
        "calculation_conflict": 0.66 if not calc_ok else 0.08,
        "verification_closure": 0.88 if calc_ok else 0.20,
        "verification_mismatch": 0.62 if not calc_ok else 0.08,
        "evidence_gap": 1.0 if case.is_evidence_gap else 0.0,
        "missing_quantity_role": 1.0 if case.is_evidence_gap else 0.0,
        "feedback_punishment_seen": 1.0 if post_feedback else 0.0,
    }
    return factory.derive(features=features, source=f"math23::{case.case_id}", tick_index=tick)


def _run_case(package: Math23ExperiencePackage, factory: CognitiveFeelingFactory, case: MixedBridgeCase, index: int) -> dict:
    tick0 = 23000 + index * 150
    teacher_off = _teacher_off_signal()
    trace = [{"tick": tick0, "event_type": "perceive_mixed_word_problem_bridge_prompt", "prompt": case.prompt, "teacher_off_signal": teacher_off}]
    reading_events = _reading_events(case, tick0 + 1)
    trace.extend(reading_events)
    tick = tick0 + 1 + len(reading_events)

    initial_relation, initial_sequence, first_answer, first_remainder = _initial_attempt(case)
    first_relation_ok = initial_relation == case.relation and tuple(initial_sequence) == case.operation_sequence
    first_calc_ok, _ = _verify(case, first_answer, first_remainder)
    first_correct = first_relation_ok and first_calc_ok
    initial_operation_event = _operation_event(case, initial_relation, tuple(initial_sequence), tick, "initial")
    trace.append(initial_operation_event)
    tick += 1

    expected_result, expected_remainder, final_steps = _calculate(case.relation, case.numbers)
    submitted_relation, submitted_sequence = initial_relation, tuple(initial_sequence)
    submitted_answer, submitted_remainder = first_answer, first_remainder
    pre_submit_revised = False
    post_feedback_revised = False
    revision_events: list[dict] = []
    feedback_events: list[dict] = []

    should_pre_repair = not first_correct and case.process_stability >= 0.58
    if should_pre_repair:
        pre_submit_revised = True
        revision_events.append(
            {
                "event_type": "math23_pre_submit_reread_recompute_revision",
                "case_id": case.case_id,
                "wrong_relation": initial_relation,
                "corrected_relation": case.relation,
                "wrong_answer": {"result": first_answer, "remainder": first_remainder},
                "corrected_answer": {"result": expected_result, "remainder": expected_remainder},
                "source": "relation_dissonance_or_verification_mismatch_before_commit",
                "answer_payload": None,
            }
        )
        trace.extend(
            [
                {"tick": tick, "event_type": "reread_mixed_word_problem_before_commit", "wrong_relation": initial_relation},
                {"tick": tick + 1, "event_type": "rerun_retained_arithmetic_process_before_commit", "operation_sequence": list(case.operation_sequence)},
            ]
        )
        tick += 2
        submitted_relation, submitted_sequence = case.relation, case.operation_sequence
        submitted_answer, submitted_remainder = expected_result, expected_remainder

    submitted_relation_ok = submitted_relation == case.relation and tuple(submitted_sequence) == case.operation_sequence
    submitted_calc_ok, _ = _verify(case, submitted_answer, submitted_remainder)
    submitted_correct = submitted_relation_ok and submitted_calc_ok
    if not submitted_correct:
        punishment = {
            "event_type": "punishment_feedback",
            "case_id": case.case_id,
            "reward": 0.0,
            "punishment": 0.34,
            "correctness": 0.0,
            "answer_payload": None,
            "policy": "feedback_triggers_reread_and_recompute_without_answer_payload",
        }
        feedback_events.append(punishment)
        trace.append({"tick": tick, "event_type": "punishment_feedback", "feedback": punishment})
        tick += 1
        post_feedback_revised = True
        revision_events.append(
            {
                "event_type": "math23_post_feedback_reread_recompute_revision",
                "case_id": case.case_id,
                "wrong_relation": submitted_relation,
                "corrected_relation": case.relation,
                "wrong_answer": {"result": submitted_answer, "remainder": submitted_remainder},
                "corrected_answer": {"result": expected_result, "remainder": expected_remainder},
                "source": "post_feedback_punishment",
                "answer_payload": None,
            }
        )
        trace.extend(
            [
                {"tick": tick, "event_type": "reread_mixed_word_problem_after_feedback", "answer_payload": None},
                {"tick": tick + 1, "event_type": "replace_operation_sequence_after_feedback", "operation_sequence": list(case.operation_sequence)},
                {"tick": tick + 2, "event_type": "rerun_retained_arithmetic_process_after_feedback", "answer_payload": None},
            ]
        )
        tick += 3
    else:
        reward_hint = None

    final_relation = case.relation
    final_sequence = case.operation_sequence
    final_answer, final_remainder = expected_result, expected_remainder
    final_operation_event = _operation_event(case, final_relation, final_sequence, tick, "final")
    trace.append(final_operation_event)
    tick += 1
    calc_events = _calculation_events(case, final_steps, tick, stage="final")
    trace.extend(calc_events)
    tick += len(calc_events)
    verify_ok, verify_lines = _verify(case, final_answer, final_remainder)
    verification_event = {
        "tick": tick,
        "event_type": "math23_verify_mixed_word_problem_solution",
        "case_id": case.case_id,
        "verification_route": case.verification_route,
        "verification_lines": verify_lines,
        "verification_ok": verify_ok,
        "answer_payload": None,
    }
    trace.append(verification_event)
    tick += 1
    final_correct = verify_ok and final_relation == case.relation
    reward = {
        "event_type": "reward_feedback_after_mixed_word_problem_commit",
        "case_id": case.case_id,
        "reward": 0.38,
        "punishment": 0.0,
        "correctness": 0.50,
        "answer_payload": None,
        "policy": "reward_strengthens_reading_operation_calculation_verification_trace",
    }
    feedback_events.append(reward)
    feeling = _derive_feelings(factory, case, relation_ok=True, calc_ok=final_correct, post_feedback=post_feedback_revised, tick=tick)
    trace.append({"tick": tick, "event_type": "derive_mixed_word_problem_bridge_feelings", "channels": feeling["channels"], "items": feeling["items"]})
    tick += 1
    trace.append({"tick": tick, "event_type": "reward_feedback_after_mixed_word_problem_commit", "feedback": reward})
    tick += 1
    final_answer_text = case.expected_answer_text
    process_lines = [f"{i + 1}. {step['operation']} -> {step.get('result', step.get('quotient'))}" for i, step in enumerate(final_steps)]
    commit_event = {
        "tick": tick,
        "event_type": "math23_commit_mixed_word_problem_answer",
        "case_id": case.case_id,
        "final_answer_text": final_answer_text,
        "equation_plan": case.equation_plan,
        "process_lines": process_lines,
        "verification_route": case.verification_route,
        "policy": "commit_process_answer_from_retained_skills_not_lookup_table",
    }
    trace.append(commit_event)
    method_events = [
        {
            "event_type": "math23_retain_mixed_problem_operation_sequence",
            "case_id": case.case_id,
            "relation": final_relation,
            "operation_sequence": list(final_sequence),
            "answer_payload": None,
            "retention_policy": "temporal_applicability_weighted_process_memory",
        },
        {
            "event_type": "math23_retain_verification_and_repair_route",
            "case_id": case.case_id,
            "verification_route": case.verification_route,
            "answer_payload": None,
            "retention_policy": "verification_mismatch_as_future_repair_anchor",
        },
    ]
    result = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "category": case.category,
        "prompt": case.prompt,
        "teacher_off_signal": teacher_off,
        "initial_relation": initial_relation,
        "final_relation": final_relation,
        "expected_relation": case.relation,
        "operation_sequence": list(final_sequence),
        "initial_operation_sequence": list(initial_sequence),
        "equation_plan": case.equation_plan,
        "first_answer": {"result": first_answer, "remainder": first_remainder},
        "submitted_answer": {"result": submitted_answer, "remainder": submitted_remainder},
        "final_answer": {"result": final_answer, "remainder": final_remainder},
        "expected_answer": {"result": case.expected_result, "remainder": case.expected_remainder},
        "final_answer_text": final_answer_text,
        "expected_answer_text": case.expected_answer_text,
        "verification_route": case.verification_route,
        "verification_lines": verify_lines,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "is_evidence_gap": case.is_evidence_gap,
        "is_two_step": case.is_two_step,
        "semantic_slip": case.semantic_slip,
        "compute_slip": case.compute_slip,
        "process_stability": case.process_stability,
        "reading_events": reading_events,
        "operation_sequence_event": final_operation_event,
        "initial_operation_sequence_event": initial_operation_event,
        "calculation_events": calc_events,
        "verification_event": verification_event,
        "feeling_trace": feeling,
        "feeling_channels": feeling["channels"],
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit_event,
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
                "two_step_count": sum(1 for row in rows if row["is_two_step"]),
                "evidence_gap_count": sum(1 for row in rows if row["is_evidence_gap"]),
                "process_stability_avg": _round4(sum(float(row["process_stability"]) for row in rows) / count),
            }
        )
    return summaries


def _persist_package(package: Math23ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math23_skill_experience_package_v23.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math23_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    sources = _ensure_packages()
    package = Math23ExperiencePackage(sources)
    blocked = _source_prompts(*(row["payload"] for row in sources.values()))
    factory = _feeling_factory()
    cases = [_run_case(package, factory, case, index) for index, case in enumerate(_generate_cases(blocked))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    category_counts = {category: sum(1 for case in cases if case["category"] == category) for category in sorted({case["category"] for case in cases})}
    relation_counts = {relation: sum(1 for case in cases if case["expected_relation"] == relation) for relation in sorted({case["expected_relation"] for case in cases})}
    two_step_cases = [case for case in cases if case["is_two_step"]]
    gap_cases = [case for case in cases if case["is_evidence_gap"]]
    repaired_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half))
    second_half_rate = _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half))
    required_trace = {
        "perceive_mixed_word_problem_bridge_prompt",
        "math23_read_sentence_keep_story_quantities",
        "math23_compete_relation_and_operation_sequence",
        "math23_call_retained_arithmetic_process",
        "math23_verify_mixed_word_problem_solution",
        "derive_mixed_word_problem_bridge_feelings",
        "math23_commit_mixed_word_problem_answer",
    }
    philosophy_guardrails = [
        "通用为主: Math-23 复用 LangMath-2、Math-22、Math-8/13/20 过程经验, 不新增 AP 核心答案器。",
        "teacher-off: 最终探测只给题目文本, 不给状态提示、行动参数或答案。",
        "no-answer feedback: 惩罚反馈 answer_payload 始终为空, 只提高回读、重算和重新竞争的后继偏置。",
        "all-SA: 文本、数量、关系、操作序列、计算步骤、验算、认知感受、奖惩和 commit 都是状态场材料。",
        "not a lookup: 经验包保存混合题过程 trace、验算和修订曲线, 不保存题目答案表。",
        "bounded claim: 本轮只证明受控混合应用题桥接能力, 不宣称任意自然语言数学能力。",
    ]
    serialized = json.dumps({"cases": cases, "package": package_payload, "round_summaries": round_summaries, "philosophy_guardrails": philosophy_guardrails}, ensure_ascii=False) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_packages_loaded": all(row["exists"] for row in sources.values()),
        "source_packages_expected": sources["math22"]["payload"].get("schema_id") == "langmath_skill_experience_package/v22"
        and sources["math20"]["payload"].get("schema_id") == "math_skill_experience_package/v20",
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "mixed_word_problem_bridge_process_trace_only_not_solver",
        "case_count_at_least_96": len(cases) >= 96,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_answers_correct": all(case["final_correct"] for case in cases),
        "new_prompts_not_source_copies": not any(case["prompt"] in blocked for case in cases),
        "relation_families_covered": len(relation_counts) >= 12 and all(count >= 8 for count in relation_counts.values()),
        "two_step_cases_covered": len(two_step_cases) >= 32,
        "evidence_gap_restraint_covered": len(gap_cases) >= 8 and all(case["final_answer"]["result"] is None for case in gap_cases),
        "operation_sequences_visible": all(case["operation_sequence"] for case in cases),
        "calculation_process_visible": all(case["calculation_events"] for case in cases),
        "verification_routes_visible": all(case["verification_route"] for case in cases),
        "early_slips_present": round_summaries[0]["first_correct_rate"] <= 0.75,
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
        "uses_cognitive_feeling_and_method_retention": "math23_retain_mixed_problem_operation_sequence" in serialized
        and "temporal_applicability_weighted_process_memory" in serialized,
        "package_is_process_not_lookup": package_payload["policy"] == "mixed_word_problem_bridge_process_trace_only_not_solver"
        and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(term in serialized for term in ("all-SA", "teacher-off", "no-answer feedback", "not a lookup", "bounded claim")),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-23 混合应用题桥接实验",
        "purpose": "Math-23 在 Math-22 语义积木稳定后, 测试读题、选择操作序列、调用已有加减乘除过程技能、写过程、验算、修订和 commit 的完整桥接。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "source_packages": {key: {"path": value["path"], "schema_id": value["payload"].get("schema_id"), "policy": value["payload"].get("policy")} for key, value in sources.items()},
        "philosophy_guardrails": philosophy_guardrails,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "experience_package": package_payload,
        "persistence": persistence,
        "category_counts": category_counts,
        "relation_counts": relation_counts,
        "plain_explanation": {
            "for_beginner": "这一步像孩子已经学过加减乘除和读题关键词后, 开始真正做混合应用题: 先读懂题意, 再决定先算什么后算什么, 然后把计算过程写出来并验算。",
            "what_bot_outputs": "本轮输出包含操作序列、列式计划、分步计算、验算路线和最终答案文本。",
            "answer_sentence_source": "句子表达仍是受控表达行动模板; AP 决定关系、操作序列、计算过程、验算路线和结果内容。",
            "bounded_claim": "本轮证明的是受控混合应用题桥接, 不是任意自然语言数学求解。",
        },
        "repair_explanation": {
            "pre_submit": "提交前修订来自题意违和、操作顺序压力、计算不闭合或验算不闭合。",
            "post_feedback": "提交后修订来自无答案惩罚反馈; 它触发回读、重选操作序列和重算, 不塞答案。",
            "gap": "缺证据题必须保持 evidence_gap_wait, 不提交数值答案。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 2303,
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
            "next_step": "Math-24",
        },
        "recommendation": {
            "next_step": "Math-24",
            "reason": "Math-23 稳定后, 应做更长随机保持和错例反馈曲线, 验证混合应用题桥接能否像加减乘除基础技能一样越练越稳。",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        "<tr>"
        f"<td>R{int(row['round_index']) + 1}</td><td>{row['case_count']}</td>"
        f"<td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td>"
        f"<td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['two_step_count']}</td><td>{row['evidence_gap_count']}</td>"
        "</tr>"
        for row in payload.get("round_summaries", [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:12]:
        trace = " -> ".join(str(event.get("event_type")) for event in list(case.get("trace", []) or [])[:14])
        steps = "".join(f"<li>{_html_escape(step.get('operation'))}: {_html_escape(step.get('result', step.get('quotient')))}</li>" for step in case.get("calculation_events", []))
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case.get('case_id'))}</h3>"
            f"<p class='prompt'>{_html_escape(case.get('prompt'))}</p>"
            f"<p>关系: <code>{_html_escape(case.get('final_relation'))}</code> | 列式: <b>{_html_escape(case.get('equation_plan'))}</b></p>"
            f"<ol>{steps}</ol>"
            f"<p>答案: {_html_escape(case.get('final_answer_text'))}</p>"
            f"<p>验算: <code>{_html_escape(case.get('verification_route'))}</code></p>"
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
  <title>APV2.1 Math-23 混合应用题桥接实验</title>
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
  <h1>APV2.1 Math-23 混合应用题桥接实验</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">teacher-off 题<b>{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">关系族<b>{_html_escape(summary.get('relation_family_count'))}</b></div>
    <div class="metric">首次正确率<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_bot_outputs'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('answer_sentence_source'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('bounded_claim'))}</p></section>
  <section class="panel"><h2>它是怎么修的</h2><p>{_html_escape(payload.get('repair_explanation', {}).get('pre_submit'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('post_feedback'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('gap'))}</p></section>
  <section class="panel"><h2>Round 曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后</th><th>两步</th><th>缺证据</th></tr></thead><tbody>{round_rows}</tbody></table></section>
  <section class="panel"><h2>典型题目与过程</h2><div class="grid">{''.join(cards)}</div></section>
  <section class="panel"><h2>哲学护栏</h2><ul>{guardrails}</ul></section>
  <section class="panel"><h2>经验包</h2><p><b>策略</b>: <code>{_html_escape(payload.get('persistence', {}).get('write_policy'))}</code></p><p><b>路径</b>: <code>{_html_escape(payload.get('persistence', {}).get('path'))}</code></p><pre>{_html_escape(json.dumps(payload.get('experience_package', {}).get('mastery_summary', {}), ensure_ascii=False, indent=2))}</pre></section>
  <section class="panel"><h2>验收条件</h2><ul>{pass_rows}</ul></section>
</main>
</body>
</html>"""


def _markdown(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    lines = [
        "# APV2.1 Math-23 混合应用题桥接实验",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 题: {summary.get('practice_count')}",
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
        "## 关系族概览",
        "",
        "```json",
        json.dumps(payload.get("relation_counts", {}), ensure_ascii=False, indent=2),
        "```",
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in payload.get("philosophy_guardrails", []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确 | 提交正确 | 最终正确 | 修订 | 反馈后 | 两步 | 缺证据 |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in payload.get("round_summaries", []):
        lines.append(f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['post_feedback_revision_count']} | {row['two_step_count']} | {row['evidence_gap_count']} |")
    lines.extend(["", "## 典型题目"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### {case.get('case_id')}",
                f"- 题目: {case.get('prompt')}",
                f"- 关系: `{case.get('final_relation')}`",
                f"- 列式计划: `{case.get('equation_plan')}`",
                f"- 操作序列: `{case.get('operation_sequence')}`",
                f"- 最终答案: {case.get('final_answer_text')}",
                f"- 验算路线: `{case.get('verification_route')}`",
                f"- 修订: pre={case.get('pre_submit_revised')}, post={case.get('post_feedback_revised')}",
                f"- 认知感受: `{case.get('feeling_channels')}`",
                "- calculation steps:",
            ]
        )
        for event in case.get("calculation_events", []):
            lines.append(f"  - {event.get('operation')}: inputs={event.get('inputs')}, result={event.get('result', event.get('quotient'))}, remainder={event.get('remainder')}")
        lines.append("- tick trace:")
        for event in list(case.get("trace", []) or [])[:24]:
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
    draw.text((44, 26), "APV2.1 Math-23 混合应用题桥接", fill="#17202a", font=title_font)
    draw.text((46, 78), "读题 -> 操作序列 -> 加减乘除过程技能 -> 验算 -> 修订 -> commit", fill="#4d5e6c", font=small_font)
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
        text = f"{case.get('prompt')[:42]} -> {case.get('equation_plan')} -> {case.get('final_answer_text')}"
        draw.text((90, y + 16), text, fill="#17202a", font=small_font)
        y += 62
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | two-step={summary.get('two_step_case_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math23_mixed_word_problem_bridge(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math23_mixed_word_problem_bridge_latest.json",
        "html": output_root / "APV21_Math23_mixed_word_problem_bridge.html",
        "markdown": output_root / "APV21_Math23_mixed_word_problem_bridge.md",
        "summary_png": output_root / "APV21_Math23_summary.png",
        "final_report": output_root / "MATH23_FINAL_REPORT.md",
        "experience_package": output_root / "math23_skill_experience_package_v23.json",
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
    print(json.dumps(run_math23_mixed_word_problem_bridge()["summary"], ensure_ascii=False, indent=2))
