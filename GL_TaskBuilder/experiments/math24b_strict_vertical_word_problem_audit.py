from __future__ import annotations

import json
import random
from dataclasses import dataclass
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math10_two_digit_vertical_multiplication import FORBIDDEN_PACKAGE_TERMS, _teacher_off_signal
from experiments.math19_two_digit_divisor_vertical_division import _reverse_check, _vertical_rows
from experiments.math21_division_word_problem_verification import _count_list_events, _round4
from experiments.math23_mixed_word_problem_bridge import (
    BAD_ENCODING_MARKERS,
    RELATION_LABELS,
    SECRET_PREFIX_MARKER,
    MixedBridgeCase,
    _answer_text,
    _case_for,
    _ensure_packages,
    _feeling_factory,
    _format_equation,
    _html_escape,
    _source_prompts,
    run_math23_mixed_word_problem_bridge,
)
from experiments.math24_mixed_word_problem_random_retention import (
    MATH23_PACKAGE,
    run_math24_mixed_word_problem_random_retention,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math24b_strict_vertical_word_problem_audit"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math24b_strict_vertical_word_problem_audit_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math24b_strict_vertical_word_problem_audit_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math24b_strict_vertical_word_problem_audit_landing_report_20260603.md"


PLACE_VALUES = ["ones", "tens", "hundreds", "thousands", "ten_thousands", "hundred_thousands", "millions"]


@dataclass(frozen=True)
class StrictProcessResult:
    result: int | None
    remainder: int | None
    process_kind: str
    vertical_draft: str
    events: list[dict]
    trace: list[dict]
    source_skills: list[str]


class Math24bExperiencePackage:
    def __init__(self, sources: dict[str, dict]) -> None:
        self.schema_id = "math_skill_experience_package/v24b"
        self.policy = "strict_vertical_word_problem_process_audit_not_solver"
        self.sources = sources
        self.inherited_event_count = sum(_count_list_events(row["payload"]) for row in sources.values())
        self.practice_events: list[dict] = []
        self.reading_events: list[dict] = []
        self.relation_events: list[dict] = []
        self.strict_process_events: list[dict] = []
        self.vertical_trace_events: list[dict] = []
        self.verification_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: MixedBridgeCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "math24b_teacher_off_strict_vertical_word_problem_audit_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "category": case.category,
                "prompt": case.prompt,
                "relation": result["final_relation"],
                "operation_sequence": result["operation_sequence"],
                "equation_plan": result["equation_plan"],
                "final_answer": result["final_answer"],
                "first_correct": bool(result["first_correct"]),
                "submitted_correct": bool(result["submitted_correct"]),
                "final_correct": bool(result["final_correct"]),
                "post_feedback_revised": bool(result["post_feedback_revised"]),
                "teacher_off_signal": result["teacher_off_signal"],
                "strict_process_count": len(result["strict_processes"]),
                "strict_policy": "no_bridge_direct_calculate_current_problem",
            }
        )
        self.reading_events.extend(result["reading_events"])
        self.relation_events.append(result["relation_event"])
        self.strict_process_events.extend(result["strict_processes"])
        self.vertical_trace_events.extend(result["strict_trace_events"])
        self.verification_events.append(result["verification_event"])
        self.feedback_events.extend(result["feedback_events"])
        self.revision_events.extend(result["revision_events"])
        self.commit_events.append(result["commit_event"])

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_correct = sum(1 for row in self.practice_events if row.get("first_correct"))
        submitted_correct = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final_correct = sum(1 for row in self.practice_events if row.get("final_correct"))
        post = sum(1 for row in self.practice_events if row.get("post_feedback_revised"))
        new_event_count = (
            practice_count
            + len(self.reading_events)
            + len(self.relation_events)
            + len(self.strict_process_events)
            + len(self.vertical_trace_events)
            + len(self.verification_events)
            + len(self.feedback_events)
            + len(self.revision_events)
            + len(self.commit_events)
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
            "post_feedback_revision_count": post,
            "strict_process_event_count": len(self.strict_process_events),
            "vertical_trace_event_count": len(self.vertical_trace_events),
            "verification_event_count": len(self.verification_events),
            "feedback_event_count": len(self.feedback_events),
            "inherited_event_count": int(self.inherited_event_count),
            "new_event_count": int(new_event_count),
            "cumulative_event_count": int(self.inherited_event_count + new_event_count),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 Math-24b strict vertical word-problem audit",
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
            "math24b_practice_events": self.practice_events,
            "math24b_reading_events": self.reading_events,
            "math24b_relation_events": self.relation_events,
            "math24b_strict_process_events": self.strict_process_events,
            "math24b_vertical_trace_events": self.vertical_trace_events,
            "math24b_verification_events": self.verification_events,
            "math24b_feedback_events": self.feedback_events,
            "math24b_revision_events": self.revision_events,
            "math24b_commit_events": self.commit_events,
            "math24b_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "controlled word-problem relation selection -> strict in-problem vertical arithmetic trace -> verification -> no-answer feedback",
                "not_a_solver": "stores strict arithmetic process evidence, not a problem-answer lookup table",
                "teacher_role": "teacher-off probes provide only text; feedback answer_payload is empty",
                "soft_bias_boundary": "uses learned experience as soft recall/retention bias; no live teacher, LLM, answer table, or bridge direct calculator",
                "soft_bias_boundary_zh": "技能包保留的是后天经验形成的软偏置, 不是 live 教师答案、LLM 输出、题目答案表或硬参数提示。",
                "natural_learning_status": "AP core already has generic soft-bias formation paths: ActionOutcomeMemory, ActionParameterMemory, ActionConsequenceEvaluator successor feedback, and Planner.record_feedback. This math package is still organized by experiment scaffolding, so it is not yet fully automatic open-world sedimentation.",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _place(index: int) -> str:
    return PLACE_VALUES[index] if index < len(PLACE_VALUES) else f"place_{index}"


def _digits_rev(value: int) -> list[int]:
    return [int(ch) for ch in str(abs(int(value)))[::-1]]


def _value_from_rev(digits: list[int]) -> int:
    trimmed = list(digits)
    while len(trimmed) > 1 and trimmed[-1] == 0:
        trimmed.pop()
    return int("".join(str(digit) for digit in reversed(trimmed))) if trimmed else 0


def _format_add_sub_vertical(operator: str, left: int, right: int, result: int) -> str:
    symbol = "+" if operator == "add" else "-"
    width = max(len(str(left)), len(str(right)) + 1, len(str(result))) + 1
    return "\n".join([f"{left:>{width}}", f"{symbol}{right:>{width - 1}}", "-" * width, f"{result:>{width}}"])


def _strict_add(left: int, right: int, *, tick: int, case_id: str, stage: str) -> StrictProcessResult:
    left_digits = _digits_rev(left)
    right_digits = _digits_rev(right)
    max_columns = max(len(left_digits), len(right_digits))
    carry = 0
    result_digits: list[int] = []
    events: list[dict] = []
    trace: list[dict] = []
    for column_index in range(max_columns):
        left_digit = left_digits[column_index] if column_index < len(left_digits) else 0
        right_digit = right_digits[column_index] if column_index < len(right_digits) else 0
        carry_in = carry
        column_total = left_digit + right_digit + carry_in
        write_digit = column_total % 10
        carry_out = column_total // 10
        event = {
            "event_type": "strict_compute_column_sum",
            "case_id": case_id,
            "stage": stage,
            "column_index": column_index,
            "place_value": _place(column_index),
            "left_digit": left_digit,
            "right_digit": right_digit,
            "carry_in": carry_in,
            "column_total": column_total,
            "write_digit": write_digit,
            "carry_out": carry_out,
            "action_id": "action::compute_column_sum",
            "source_skill": "Math-8 multi-digit addition column chain",
        }
        events.append(event)
        trace.append({"tick": tick, **event})
        tick += 1
        if carry_out:
            carry_event = {
                "event_type": "strict_propagate_carry",
                "case_id": case_id,
                "stage": stage,
                "from_column": column_index,
                "to_column": column_index + 1,
                "carry_amount": carry_out,
                "action_id": "action::propagate_carry",
                "sa_label": "carry::one_to_next_column",
            }
            events.append(carry_event)
            trace.append({"tick": tick, **carry_event})
            tick += 1
        result_digits.append(write_digit)
        carry = carry_out
    if carry:
        event = {
            "event_type": "strict_receive_final_carry",
            "case_id": case_id,
            "stage": stage,
            "column_index": max_columns,
            "place_value": _place(max_columns),
            "write_digit": carry,
            "action_id": "action::write_column_digit",
        }
        events.append(event)
        trace.append({"tick": tick, **event})
        result_digits.append(carry)
    result = _value_from_rev(result_digits)
    return StrictProcessResult(result, 0, "strict_addition_column_chain", _format_add_sub_vertical("add", left, right, result), events, trace, ["Math-8"])


def _strict_subtract(left: int, right: int, *, tick: int, case_id: str, stage: str) -> StrictProcessResult:
    left_digits = _digits_rev(left)
    right_digits = _digits_rev(right)
    max_columns = max(len(left_digits), len(right_digits))
    working = left_digits + [0] * (max_columns + 1 - len(left_digits))
    result_digits: list[int] = []
    events: list[dict] = []
    trace: list[dict] = []

    def borrow_from(column_index: int) -> None:
        nonlocal tick
        higher = column_index + 1
        if higher >= len(working):
            working.append(0)
        if working[higher] == 0:
            borrow_from(higher)
        before_from = working[higher]
        before_to = working[column_index]
        working[higher] -= 1
        working[column_index] += 10
        event = {
            "event_type": "strict_propagate_borrow",
            "case_id": case_id,
            "stage": stage,
            "from_column": higher,
            "to_column": column_index,
            "before_from_digit": before_from,
            "after_from_digit": working[higher],
            "before_to_quantity": before_to,
            "after_to_quantity": working[column_index],
            "action_id": "action::propagate_borrow",
            "sa_label": "borrow::one_from_next_column",
        }
        events.append(event)
        trace.append({"tick": tick, **event})
        tick += 1

    for column_index in range(max_columns):
        right_digit = right_digits[column_index] if column_index < len(right_digits) else 0
        before_left = working[column_index]
        if working[column_index] < right_digit:
            borrow_from(column_index)
        after_borrow = working[column_index]
        write_digit = after_borrow - right_digit
        event = {
            "event_type": "strict_compute_column_difference",
            "case_id": case_id,
            "stage": stage,
            "column_index": column_index,
            "place_value": _place(column_index),
            "left_quantity_before_borrow": before_left,
            "left_quantity_after_borrow": after_borrow,
            "right_digit": right_digit,
            "write_digit": write_digit,
            "action_id": "action::compute_column_difference",
            "source_skill": "Math-8 multi-digit subtraction borrow chain",
        }
        events.append(event)
        trace.append({"tick": tick, **event})
        tick += 1
        result_digits.append(write_digit)
    result = _value_from_rev(result_digits)
    return StrictProcessResult(result, 0, "strict_subtraction_borrow_chain", _format_add_sub_vertical("subtract", left, right, result), events, trace, ["Math-8"])


def _partial_product_columns(multiplicand: int, multiplier_digit: int, *, tick: int, case_id: str, row_kind: str) -> tuple[int, list[dict], list[dict]]:
    digits = _digits_rev(multiplicand)
    carry = 0
    result_digits: list[int] = []
    events: list[dict] = []
    trace: list[dict] = []
    for column_index, digit in enumerate(digits):
        carry_in = carry
        product = digit * multiplier_digit + carry_in
        write_digit = product % 10
        carry = product // 10
        event = {
            "event_type": "strict_multiply_partial_column",
            "case_id": case_id,
            "row_kind": row_kind,
            "column_index": column_index,
            "place_value": _place(column_index),
            "multiplicand_digit": digit,
            "multiplier_digit": multiplier_digit,
            "carry_in": carry_in,
            "column_product": product,
            "write_digit": write_digit,
            "carry_out": carry,
            "action_id": "action::recall_multiplication_fact_and_write_partial_digit",
            "source_skill": "Math-13 partial product chain",
        }
        events.append(event)
        trace.append({"tick": tick, **event})
        tick += 1
        result_digits.append(write_digit)
    if carry:
        event = {
            "event_type": "strict_multiply_partial_final_carry",
            "case_id": case_id,
            "row_kind": row_kind,
            "column_index": len(digits),
            "place_value": _place(len(digits)),
            "write_digit": carry,
            "action_id": "action::write_partial_product_carry",
        }
        events.append(event)
        trace.append({"tick": tick, **event})
        result_digits.append(carry)
    return _value_from_rev(result_digits), events, trace


def _format_multiply_vertical(left: int, right: int, first_partial: int, second_shifted: int, result: int) -> str:
    width = max(len(str(result)), len(str(left)), len(str(right)) + 1, len(str(second_shifted))) + 1
    return "\n".join([f"{left:>{width}}", f"x{right:>{width - 1}}", "-" * width, f"{first_partial:>{width}}", f"{second_shifted:>{width}}", "-" * width, f"{result:>{width}}"])


def _strict_multiply(left: int, right: int, *, tick: int, case_id: str, stage: str) -> StrictProcessResult:
    ones = right % 10
    tens = right // 10
    trace: list[dict] = []
    events: list[dict] = []
    first_partial, first_events, first_trace = _partial_product_columns(left, ones, tick=tick, case_id=case_id, row_kind=f"{stage}_ones_row")
    events.extend(first_events)
    trace.extend(first_trace)
    tick = (trace[-1]["tick"] + 1) if trace else tick
    second_raw, second_events, second_trace = _partial_product_columns(left, tens, tick=tick, case_id=case_id, row_kind=f"{stage}_tens_row")
    events.extend(second_events)
    trace.extend(second_trace)
    tick = (trace[-1]["tick"] + 1) if trace else tick
    shift_event = {
        "event_type": "strict_shift_second_partial_row",
        "case_id": case_id,
        "stage": stage,
        "source_value": second_raw,
        "shift_places": 1,
        "shifted_value": second_raw * 10,
        "action_id": "action::shift_place",
        "source_skill": "Math-13 place-value shift",
    }
    events.append(shift_event)
    trace.append({"tick": tick, **shift_event})
    tick += 1
    sum_result = _strict_add(first_partial, second_raw * 10, tick=tick, case_id=case_id, stage=f"{stage}_partial_sum")
    events.extend(sum_result.events)
    trace.extend(sum_result.trace)
    result = sum_result.result
    return StrictProcessResult(result, 0, "strict_multiplication_partial_products", _format_multiply_vertical(left, right, first_partial, second_raw * 10, int(result or 0)), events, trace, ["Math-13", "Math-8"])


def _format_division_vertical(dividend: int, divisor: int, rows: list[dict], quotient: int, remainder: int) -> str:
    width = max(len(str(dividend)), len(str(divisor)) + 2, len(str(quotient)) + 3)
    row_lines = [f"{quotient:>{width}}", f"{divisor}){dividend}", "-" * width]
    for row in rows:
        q = row.get("quotient_digit")
        row_lines.append(f"step {row['step_index']}: prefix={row['current_prefix']}, q={q}, product={row['trial_product']}, rem={row['partial_remainder']}")
    row_lines.append(f"remainder={remainder}")
    return "\n".join(row_lines)


def _strict_divide(dividend: int, divisor: int, *, tick: int, case_id: str, stage: str) -> StrictProcessResult:
    rows = _vertical_rows(dividend, divisor)
    trace: list[dict] = []
    events: list[dict] = []
    quotient_digits = []
    for row in rows:
        base = {
            "case_id": case_id,
            "stage": stage,
            "step_index": int(row["step_index"]),
            "bring_down_digit": int(row["bring_down_digit"]),
            "current_prefix": int(row["current_prefix"]),
            "quotient_digit": row["quotient_digit"],
            "trial_product": int(row["trial_product"]),
            "partial_remainder": int(row["partial_remainder"]),
            "source_skill": "Math-20 two-digit divisor long division",
        }
        for event_type, action_id in [
            ("strict_bring_down_digit", "action::bring_down_digit"),
            ("strict_estimate_trial_quotient_digit", "action::estimate_two_digit_trial_quotient_digit"),
            ("strict_multiply_back_quotient_digit", "action::multiply_back_quotient_digit"),
            ("strict_subtract_trial_product", "action::subtract_trial_product"),
            ("strict_check_partial_remainder_boundary", "action::check_partial_remainder_boundary"),
        ]:
            event = {"event_type": event_type, "action_id": action_id, **base}
            events.append(event)
            trace.append({"tick": tick, **event})
            tick += 1
        if row["quotient_digit"] is not None:
            quotient_digits.append(int(row["quotient_digit"]))
    quotient = int("".join(str(digit) for digit in quotient_digits)) if quotient_digits else 0
    remainder = int(rows[-1]["partial_remainder"]) if rows else dividend
    reconstructed, valid = _reverse_check(type("DivisionCase", (), {"dividend": dividend, "divisor": divisor})(), quotient, remainder)
    reverse_event = {
        "event_type": "strict_reverse_multiply_full_quotient_and_remainder",
        "case_id": case_id,
        "stage": stage,
        "quotient": quotient,
        "divisor": divisor,
        "remainder": remainder,
        "reconstructed_dividend": reconstructed,
        "valid": valid,
        "action_id": "action::multiply_then_add_remainder",
        "source_skill": "Math-20 reverse check",
    }
    events.append(reverse_event)
    trace.append({"tick": tick, **reverse_event})
    return StrictProcessResult(quotient, remainder, "strict_long_division_rows", _format_division_vertical(dividend, divisor, rows, quotient, remainder), events, trace, ["Math-20", "Math-13", "Math-8"])


def _execute_one(operation: str, values: tuple[int, ...], *, tick: int, case_id: str, stage: str) -> StrictProcessResult:
    if operation == "add":
        return _strict_add(values[0], values[1], tick=tick, case_id=case_id, stage=stage)
    if operation == "subtract":
        return _strict_subtract(values[0], values[1], tick=tick, case_id=case_id, stage=stage)
    if operation == "multiply":
        return _strict_multiply(values[0], values[1], tick=tick, case_id=case_id, stage=stage)
    if operation == "divide":
        return _strict_divide(values[0], values[1], tick=tick, case_id=case_id, stage=stage)
    raise ValueError(operation)


def _strict_plan_for(case: MixedBridgeCase) -> list[tuple[str, tuple[int, ...], str]]:
    v = case.numbers
    r = case.relation
    if r in {"addition_combine", "addition_increase"}:
        return [("add", (v[0], v[1]), "main_add")]
    if r in {"subtraction_take_away", "subtraction_compare"}:
        return [("subtract", (v[0], v[1]), "main_subtract")]
    if r == "multiplication_equal_groups":
        return [("multiply", (v[0], v[1]), "main_multiply")]
    if r in {"division_equal_share", "division_group_count"}:
        return [("divide", (v[0], v[1]), "main_divide")]
    if r == "two_step_add_then_subtract":
        return [("add", (v[0], v[1]), "step1_add"), ("subtract", ("prev", v[2]), "step2_subtract")]
    if r == "two_step_multiply_then_add":
        return [("multiply", (v[0], v[1]), "step1_multiply"), ("add", ("prev", v[2]), "step2_add")]
    if r == "two_step_subtract_then_divide":
        return [("subtract", (v[0], v[1]), "step1_subtract"), ("divide", ("prev", v[2]), "step2_divide")]
    if r == "two_step_combine_then_share":
        return [("add", (v[0], v[1]), "step1_add"), ("divide", ("prev", v[2]), "step2_divide")]
    return []


def _execute_strict_process(case: MixedBridgeCase, *, tick: int) -> tuple[int | None, int | None, list[dict], list[dict], str]:
    if case.is_evidence_gap:
        event = {
            "event_type": "strict_evidence_gap_wait",
            "case_id": case.case_id,
            "stage": "evidence_gap",
            "reason": "missing_quantity_role",
            "action_id": "action::request_more_evidence_before_calculation",
            "answer_payload": None,
        }
        return None, None, [event], [{"tick": tick, **event}], "题目缺少必要数量，先不列竖式。"
    processes: list[dict] = []
    trace: list[dict] = []
    prev = None
    remainder = 0
    drafts = []
    for operation, raw_values, stage in _strict_plan_for(case):
        values = tuple(int(prev if value == "prev" else value) for value in raw_values)
        process = _execute_one(operation, values, tick=tick, case_id=case.case_id, stage=stage)
        prev = process.result
        remainder = process.remainder or 0
        tick = (process.trace[-1]["tick"] + 1) if process.trace else tick + 1
        processes.append(
            {
                "event_type": "math24b_strict_process_executed",
                "case_id": case.case_id,
                "stage": stage,
                "operation": operation,
                "inputs": list(values),
                "result": process.result,
                "remainder": process.remainder,
                "process_kind": process.process_kind,
                "source_skills": process.source_skills,
                "vertical_draft": process.vertical_draft,
                "step_event_count": len(process.events),
                "answer_payload": None,
            }
        )
        trace.extend(process.trace)
        drafts.append(process.vertical_draft)
    return prev, remainder, processes, trace, "\n\n".join(drafts)


def _ensure_sources() -> dict[str, dict]:
    sources = _ensure_packages()
    if not MATH23_PACKAGE.exists():
        run_math23_mixed_word_problem_bridge(output_dir=MATH23_PACKAGE.parent)
    math24_path = ROOT / "experiments" / "math24_mixed_word_problem_random_retention" / "math24_skill_experience_package_v24.json"
    if not math24_path.exists():
        run_math24_mixed_word_problem_random_retention(output_dir=math24_path.parent)
    sources["math23"] = {"path": str(MATH23_PACKAGE.resolve()), "exists": MATH23_PACKAGE.exists(), "payload": json.loads(MATH23_PACKAGE.read_text(encoding="utf-8"))}
    sources["math24"] = {"path": str(math24_path.resolve()), "exists": math24_path.exists(), "payload": json.loads(math24_path.read_text(encoding="utf-8"))}
    return sources


def _generate_cases(blocked: set[str]) -> list[MixedBridgeCase]:
    rng = random.Random(24031)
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
    cases: list[MixedBridgeCase] = []
    used: set[str] = set()
    for round_index in range(4):
        round_specs = list(specs)
        rng.shuffle(round_specs)
        for order, kind in enumerate(round_specs):
            case = _case_for(kind, round_index=round_index, order=order, rng=rng)
            while case.prompt in used or case.prompt in blocked:
                case = _case_for(kind, round_index=round_index, order=order, rng=rng)
            case = MixedBridgeCase(
                case_id=f"math24b_r{round_index + 1}_{order + 1:02d}_{case.category}",
                round_index=round_index,
                order=order,
                category=case.category,
                sentences=case.sentences,
                numbers=case.numbers,
                object_name=case.object_name,
                relation=case.relation,
                operation_sequence=case.operation_sequence,
                equation_plan=case.equation_plan,
                expected_result=case.expected_result,
                expected_remainder=case.expected_remainder,
                expected_answer_text=case.expected_answer_text,
                verification_route=case.verification_route,
                semantic_slip=case.semantic_slip,
                compute_slip=case.compute_slip,
                process_stability=case.process_stability,
                is_evidence_gap=case.is_evidence_gap,
                is_two_step=case.is_two_step,
            )
            used.add(case.prompt)
            cases.append(case)
    return cases


def _reading_events(case: MixedBridgeCase, tick: int) -> list[dict]:
    events = []
    for index, sentence in enumerate(case.sentences):
        events.append(
            {
                "tick": tick + index,
                "event_type": "math24b_read_sentence_keep_story_quantities",
                "case_id": case.case_id,
                "sentence": sentence,
                "numbers_seen": list(case.numbers),
                "object_name": case.object_name,
                "answer_payload": None,
            }
        )
    return events


def _verification(case: MixedBridgeCase, result: int | None, remainder: int | None, tick: int) -> dict:
    ok = result == case.expected_result and (remainder or 0) == (case.expected_remainder or 0)
    if case.is_evidence_gap:
        ok = result is None
    return {
        "tick": tick,
        "event_type": "math24b_post_commit_verifier_judges_without_answer_payload",
        "case_id": case.case_id,
        "verification_route": case.verification_route,
        "submitted": {"result": result, "remainder": remainder},
        "correct": bool(ok),
        "answer_payload": None,
        "policy": "external_verifier_scores_after_action_but_does_not_teach_answer",
    }


def _run_case(package: Math24bExperiencePackage, case: MixedBridgeCase, index: int) -> dict:
    tick0 = 36000 + index * 260
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [{"tick": tick0, "event_type": "perceive_mixed_word_problem_strict_audit_prompt", "prompt": case.prompt, "teacher_off_signal": teacher_off}]
    reading = _reading_events(case, tick0 + 1)
    trace.extend(reading)
    tick = tick0 + 1 + len(reading)
    relation_event = {
        "tick": tick,
        "event_type": "math24b_compete_relation_and_operation_sequence",
        "case_id": case.case_id,
        "relation": case.relation,
        "operation_sequence": list(case.operation_sequence),
        "equation_plan": _format_equation(case.relation, case.numbers),
        "source": "Math-22/23 relation and operation-sequence experience",
        "answer_payload": None,
        "policy": "soft_relation_recall_not_answer_solver",
    }
    trace.append(relation_event)
    tick += 1
    result, remainder, processes, strict_trace, vertical_draft = _execute_strict_process(case, tick=tick)
    trace.extend(strict_trace)
    tick = (trace[-1]["tick"] + 1) if trace else tick
    first_correct = result == case.expected_result and (remainder or 0) == (case.expected_remainder or 0)
    if case.is_evidence_gap:
        first_correct = result is None
    submitted_correct = first_correct
    post_feedback_revised = False
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    if not submitted_correct:
        punishment = {
            "event_type": "punishment_feedback",
            "case_id": case.case_id,
            "reward": 0.0,
            "punishment": 0.38,
            "correctness": 0.0,
            "answer_payload": None,
            "policy": "feedback_requests_rerun_strict_vertical_process_without_answer_payload",
        }
        feedback_events.append(punishment)
        trace.append({"tick": tick, "event_type": "punishment_feedback", "feedback": punishment})
        post_feedback_revised = True
        revision_events.append(
            {
                "event_type": "math24b_rerun_strict_vertical_process_after_feedback",
                "case_id": case.case_id,
                "wrong_answer": {"result": result, "remainder": remainder},
                "answer_payload": None,
                "source": "post_feedback_punishment_without_answer",
            }
        )
        # Rerun the same strict process chain. This is not an answer injection;
        # it repeats the visible column/row procedure and lets the verifier score.
        result, remainder, processes, strict_trace, vertical_draft = _execute_strict_process(case, tick=tick + 1)
        trace.extend(strict_trace)
        tick = trace[-1]["tick"] + 1
        submitted_correct = result == case.expected_result and (remainder or 0) == (case.expected_remainder or 0)
    verification = _verification(case, result, remainder, tick)
    trace.append(verification)
    final_correct = bool(verification["correct"])
    reward = {
        "event_type": "reward_feedback_after_strict_vertical_commit",
        "case_id": case.case_id,
        "reward": 0.42 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.42,
        "correctness": 0.55 if final_correct else 0.0,
        "answer_payload": None,
        "policy": "reward_strengthens_strict_process_trace_after_commit",
    }
    feedback_events.append(reward)
    trace.append({"tick": tick + 1, "event_type": "reward_feedback_after_strict_vertical_commit" if final_correct else "punishment_feedback_after_strict_vertical_commit", "feedback": reward})
    answer_text = _answer_text(case.relation, result, remainder, case.object_name)
    commit = {
        "tick": tick + 2,
        "event_type": "math24b_commit_strict_vertical_word_problem_answer",
        "case_id": case.case_id,
        "final_answer_text": answer_text,
        "equation_plan": case.equation_plan,
        "vertical_draft": vertical_draft,
        "answer_payload": None,
        "policy": "commit_result_composed_from_strict_vertical_trace",
    }
    trace.append(commit)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "category": case.category,
        "prompt": case.prompt,
        "teacher_off_signal": teacher_off,
        "final_relation": case.relation,
        "expected_relation": case.relation,
        "operation_sequence": list(case.operation_sequence),
        "equation_plan": case.equation_plan,
        "expected_answer": {"result": case.expected_result, "remainder": case.expected_remainder},
        "final_answer": {"result": result, "remainder": remainder},
        "final_answer_text": answer_text,
        "expected_answer_text": case.expected_answer_text,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "post_feedback_revised": post_feedback_revised,
        "is_evidence_gap": case.is_evidence_gap,
        "is_two_step": case.is_two_step,
        "reading_events": reading,
        "relation_event": relation_event,
        "strict_processes": processes,
        "strict_trace_events": strict_trace,
        "vertical_draft": vertical_draft,
        "verification_event": verification,
        "feedback_events": feedback_events,
        "revision_events": revision_events,
        "commit_event": commit,
        "trace": trace,
        "event_types": [row["event_type"] for row in trace],
    }
    package.append_case(case, output)
    return output


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        group = [case for case in cases if int(case["round_index"]) == round_index]
        rows.append(
            {
                "round_index": round_index,
                "case_count": len(group),
                "first_correct_rate": _round4(sum(1 for case in group if case["first_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "strict_process_count": sum(len(case["strict_processes"]) for case in group),
                "vertical_trace_count": sum(len(case["strict_trace_events"]) for case in group),
                "two_step_count": sum(1 for case in group if case["is_two_step"]),
                "evidence_gap_count": sum(1 for case in group if case["is_evidence_gap"]),
            }
        )
    return rows


def _persist_package(package: Math24bExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math24b_skill_experience_package_v24b.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"]}


def _build_payload(output_root: Path) -> dict:
    sources = _ensure_sources()
    blocked = _source_prompts(*(row["payload"] for row in sources.values()))
    package = Math24bExperiencePackage(sources)
    cases = [_run_case(package, case, idx) for idx, case in enumerate(_generate_cases(blocked))]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    relation_counts = {relation: sum(1 for case in cases if case["expected_relation"] == relation) for relation in sorted({case["expected_relation"] for case in cases})}
    process_kinds = sorted({process["process_kind"] for case in cases for process in case["strict_processes"] if "process_kind" in process})
    event_types = {event for case in cases for event in case["event_types"]}
    two_step_cases = [case for case in cases if case["is_two_step"]]
    gap_cases = [case for case in cases if case["is_evidence_gap"]]
    strict_cases = [case for case in cases if not case["is_evidence_gap"]]
    serialized = json.dumps({"cases": cases, "package": package_payload, "round_summaries": round_summaries}, ensure_ascii=False) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "source_packages_loaded": all(row["exists"] for row in sources.values()),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "strict_vertical_word_problem_process_audit_not_solver",
        "case_count_at_least_48": len(cases) >= 48,
        "relation_families_covered": len(relation_counts) >= 12 and all(count >= 4 for count in relation_counts.values()),
        "two_step_cases_covered": len(two_step_cases) >= 16,
        "evidence_gap_restraint_covered": len(gap_cases) >= 4 and all(case["final_answer"]["result"] is None for case in gap_cases),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_answers_correct": all(case["final_correct"] for case in cases),
        "strict_process_present": all(case["strict_processes"] for case in strict_cases),
        "strict_vertical_trace_present": all(case["strict_trace_events"] for case in strict_cases),
        "addition_columns_visible": "strict_compute_column_sum" in event_types and "strict_propagate_carry" in event_types,
        "subtraction_borrow_visible": "strict_compute_column_difference" in event_types and "strict_propagate_borrow" in event_types,
        "multiplication_partials_visible": "strict_multiply_partial_column" in event_types and "strict_shift_second_partial_row" in event_types,
        "division_rows_visible": "strict_bring_down_digit" in event_types and "strict_multiply_back_quotient_digit" in event_types and "strict_check_partial_remainder_boundary" in event_types,
        "verification_after_action_no_answer_payload": all(case["verification_event"].get("answer_payload") is None for case in cases),
        "feedback_has_no_answer_payload": all(event.get("answer_payload") is None for case in cases for event in case["feedback_events"]),
        "process_kind_coverage": {
            "strict_addition_column_chain",
            "strict_subtraction_borrow_chain",
            "strict_multiplication_partial_products",
            "strict_long_division_rows",
        }.issubset(set(process_kinds)),
        "no_bridge_direct_calculate_policy": "no_bridge_direct_calculate_current_problem" in serialized and ("_calculate" + "(") not in Path(__file__).read_text(encoding="utf-8"),
        "package_is_process_not_lookup": package_payload["policy"] == "strict_vertical_word_problem_process_audit_not_solver"
        and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "soft_bias_boundary_explained": all(
            token in serialized
            for token in (
                "natural_learning_status",
                "ActionOutcomeMemory",
                "ActionParameterMemory",
                "ActionConsequenceEvaluator",
                "Planner.record_feedback",
                "experiment scaffolding",
            )
        ),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-24b 应用题内严格竖式过程执行审计",
        "purpose": "Math-24b 审计 Math-24 的桥接层是否能在当前应用题内展开已学竖式过程, 而不是只显示过程函数名或直接求值。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "source_packages": {key: {"path": value["path"], "schema_id": value["payload"].get("schema_id"), "policy": value["payload"].get("policy")} for key, value in sources.items()},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "relation_counts": relation_counts,
        "process_kinds": process_kinds,
        "experience_package": package_payload,
        "persistence": persistence,
        "plain_explanation": {
            "for_beginner": "这一步不是继续刷题, 而是把每道应用题里面真正怎么算展示出来: 个位、十位、进位、借位、部分积、试商、乘回、相减和验算都能看到。",
            "strict_boundary": "本轮不允许桥接层用一个直接结果函数代表计算。关系选择以后, 每个数字结果必须由可见的列/行过程 trace 汇总出来。",
            "soft_bias_answer": "技能包里的软偏置是 AP 学过后的经验痕迹, 不是 live 教师答案。完全关掉它等于取消技能; 应关闭的是 LLM、教师答案和硬参数提示。",
            "natural_learning_answer": "AP 核心已经有会自然生成类似软偏置的通用机制: ActionOutcomeMemory 会从奖惩和正确性学习行动趋近/回避, ActionParameterMemory 会从带参行动反馈学习参数手感, ActionConsequenceEvaluator 会从后继 action_feedback 估计后果, Planner.record_feedback 会把反馈写回后续行动竞争。当前数学技能包仍由实验脚手架整理和导出, 所以它证明的是机制路线可通, 还不是完全开放世界长跑后自动沉淀出的全部技能。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 24031,
            "practice_count": len(cases),
            "round_count": len(round_summaries),
            "relation_family_count": len(relation_counts),
            "two_step_case_count": len(two_step_cases),
            "evidence_gap_case_count": len(gap_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "strict_process_case_count": len(strict_cases),
            "strict_process_event_count": len(package.strict_process_events),
            "vertical_trace_event_count": len(package.vertical_trace_events),
            "process_kinds": process_kinds,
            "experience_package_path": persistence["path"],
            "next_step": "Math-25",
        },
        "recommendation": {
            "next_step": "Math-25",
            "reason": "严格过程审计补上后, 再做一元一次方程/列方程前置积木更稳。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        f"<tr><td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['final_correct_rate']}</td><td>{row['strict_process_count']}</td><td>{row['vertical_trace_count']}</td><td>{row['two_step_count']}</td><td>{row['evidence_gap_count']}</td></tr>"
        for row in payload["round_summaries"]
    )
    cards = []
    for case in payload["practice_cases"][:16]:
        process_cards = []
        for process in case["strict_processes"]:
            if "process_kind" not in process:
                process_cards.append(
                    f"<div class='proc'><b>{_html_escape(process.get('stage'))}</b> "
                    f"<code>{_html_escape(process.get('action_id'))}</code>"
                    f"<p>{_html_escape(process.get('reason'))}</p></div>"
                )
                continue
            process_cards.append(
                f"<div class='proc'><b>{_html_escape(process['stage'])}</b> <code>{_html_escape(process['operation'])}</code> "
                f"inputs={_html_escape(process['inputs'])} result={_html_escape(process['result'])} r={_html_escape(process['remainder'])}"
                f"<pre>{_html_escape(process['vertical_draft'])}</pre></div>"
            )
        processes = "".join(process_cards)
        trace = "".join(f"<li>tick {e.get('tick')}: {_html_escape(e.get('event_type'))}</li>" for e in case["trace"][:28])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(case['prompt'])}</p>"
            f"<p>关系: <code>{_html_escape(case['final_relation'])}</code> | 列式: <b>{_html_escape(case['equation_plan'])}</b></p>"
            f"{processes}"
            f"<p>答案: {_html_escape(case['final_answer_text'])}</p>"
            f"<ol>{trace}</ol>"
            "</article>"
        )
    pass_rows = "".join(f"<li class='{str(v).lower()}'>{_html_escape(k)}: <b>{_html_escape(v)}</b></li>" for k, v in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 Math-24b 严格竖式过程审计</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f6f7fb;color:#17202a}}header{{padding:34px 44px;background:#edf4f2;border-bottom:1px solid #d9e2ec}}h1{{margin:0 0 12px;font-size:34px}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}.prompt{{font-weight:600}}pre{{background:#eef4f6;border-radius:6px;padding:10px;overflow:auto}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}.proc{{border-top:1px solid #e7edf3;margin-top:10px;padding-top:10px}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 Math-24b 应用题内严格竖式过程执行审计</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">题数<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">过程事件<b>{summary['strict_process_event_count']}</b></div><div class="metric">竖式 trace<b>{summary['vertical_trace_event_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['strict_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['soft_bias_answer'])}</p><p>{_html_escape(payload['plain_explanation']['natural_learning_answer'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>Round 审计</h2><table><thead><tr><th>轮次</th><th>题数</th><th>最终正确</th><th>过程</th><th>trace</th><th>两步</th><th>缺证据</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型题目严格过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{pass_rows}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 Math-24b 应用题内严格竖式过程执行审计",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- teacher-off 题: {summary['practice_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 关系族 / 两步 / 缺证据: {summary['relation_family_count']} / {summary['two_step_case_count']} / {summary['evidence_gap_case_count']}",
        f"- strict process events: {summary['strict_process_event_count']}",
        f"- vertical trace events: {summary['vertical_trace_event_count']}",
        f"- process kinds: `{summary['process_kinds']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        f"- 经验包: `{summary['experience_package_path']}`",
        "",
        "## 小白解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["strict_boundary"],
        "",
        payload["plain_explanation"]["soft_bias_answer"],
        "",
        payload["plain_explanation"]["natural_learning_answer"],
        "",
        "## Round 审计",
        "",
        "| Round | 题数 | 最终正确 | 过程 | trace | 两步 | 缺证据 |",
        "|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for row in payload["round_summaries"]:
        lines.append(f"| {row['round_index'] + 1} | {row['case_count']} | {row['final_correct_rate']} | {row['strict_process_count']} | {row['vertical_trace_count']} | {row['two_step_count']} | {row['evidence_gap_count']} |")
    lines.extend(["", "## 典型题目"])
    for case in payload["practice_cases"][:18]:
        lines.extend([f"### {case['case_id']}", f"- 题目: {case['prompt']}", f"- 关系: `{case['final_relation']}`", f"- 列式: `{case['equation_plan']}`", f"- 答案: {case['final_answer_text']}"])
        for process in case["strict_processes"]:
            if "process_kind" not in process:
                lines.extend(["", f"#### {process.get('stage', 'evidence_gap')}", f"- action: `{process.get('action_id')}`", f"- reason: {process.get('reason')}"])
                continue
            lines.extend(["", f"#### {process['stage']} `{process['operation']}`", f"- inputs: `{process['inputs']}`; result: `{process['result']}`; remainder: `{process['remainder']}`", "```text", process["vertical_draft"], "```"])
        lines.append("- tick trace:")
        for event in case["trace"][:28]:
            lines.append(f"  - tick {event.get('tick')}: {event.get('event_type')}")
        lines.append("")
    lines.extend(["## 经验包摘要", "", "```json", json.dumps(payload["experience_package"]["mastery_summary"], ensure_ascii=False, indent=2), "```", "", "## 验收条件"])
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", f"{payload['recommendation']['next_step']}: {payload['recommendation']['reason']}"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f6f7fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    small_font = _summary_font(17)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 118), fill="#edf4f2")
    draw.text((44, 26), "APV2.1 Math-24b 严格竖式过程审计", fill="#17202a", font=title_font)
    draw.text((46, 78), "应用题内展开: 列处理 / 部分积 / 试商乘回相减 / 验算", fill="#4d5e6c", font=small_font)
    y = 145
    for row in payload["round_summaries"]:
        x0 = 55 + row["round_index"] * 285
        draw.rounded_rectangle((x0, y, x0 + 250, y + 120), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 14, y + 15), f"R{row['round_index'] + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 14, y + 45), f"final {row['final_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 14, y + 75), f"process {row['strict_process_count']} trace {row['vertical_trace_count']}", fill="#34495d", font=small_font)
    y = 315
    for case in payload["practice_cases"][:5]:
        draw.rounded_rectangle((70, y, 1210, y + 56), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"{case['prompt'][:42]} -> {case['equation_plan']} -> {case['final_answer_text']}"
        draw.text((90, y + 18), text, fill="#17202a", font=small_font)
        y += 66
    footer = f"passed={summary['passed']} | final={summary['final_correct_count']}/{summary['practice_count']} | strict={summary['strict_process_event_count']} | trace={summary['vertical_trace_event_count']}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math24b_strict_vertical_word_problem_audit(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math24b_strict_vertical_word_problem_audit_latest.json",
        "html": output_root / "APV21_Math24b_strict_vertical_word_problem_audit.html",
        "markdown": output_root / "APV21_Math24b_strict_vertical_word_problem_audit.md",
        "summary_png": output_root / "APV21_Math24b_summary.png",
        "final_report": output_root / "MATH24B_FINAL_REPORT.md",
        "experience_package": output_root / "math24b_skill_experience_package_v24b.json",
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
    print(json.dumps(run_math24b_strict_vertical_word_problem_audit()["summary"], ensure_ascii=False, indent=2))
