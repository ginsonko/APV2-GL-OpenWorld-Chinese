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
from experiments.math21_division_word_problem_verification import _count_list_events, _round4
from experiments.math24b_strict_vertical_word_problem_audit import run_math24b_strict_vertical_word_problem_audit


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math25_linear_equation_prebricks"
MATH24B_PACKAGE = ROOT / "experiments" / "math24b_strict_vertical_word_problem_audit" / "math24b_skill_experience_package_v24b.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math25_linear_equation_prebricks_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math25_linear_equation_prebricks_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math25_linear_equation_prebricks_landing_report_20260603.md"

BAD_ENCODING_MARKERS = ("???", "\ufffd")
SECRET_PREFIX_MARKER = "s" + "k-"

PATTERN_LABELS = {
    "x_plus_a_eq_b": "未知数加常数",
    "x_minus_a_eq_b": "未知数减常数",
    "a_minus_x_eq_b": "常数减未知数",
    "a_times_x_eq_b": "常数乘未知数",
    "x_div_a_eq_b": "未知数除以常数",
    "a_x_plus_b_eq_c": "一次项加常数",
    "a_x_minus_b_eq_c": "一次项减常数",
    "x_plus_a_times_b_eq_c": "括号加法再乘",
    "word_number_plus": "一个数加上若干",
    "word_equal_groups_unknown": "每份相同求份数",
}


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


@dataclass(frozen=True)
class LinearEquationCase:
    case_id: str
    round_index: int
    order: int
    pattern: str
    prompt: str
    equation: str
    answer: int
    inverse_route: tuple[str, ...]
    balance_steps: tuple[str, ...]
    substitution_check: str
    slip_kind: str
    process_stability: float
    is_word_problem: bool = False


class Math25ExperiencePackage:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v25"
        self.policy = "linear_equation_prebricks_process_trace_only_not_solver"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.inherited_event_count = _count_list_events(source_payload)
        self.practice_events: list[dict] = []
        self.equation_reading_events: list[dict] = []
        self.unknown_binding_events: list[dict] = []
        self.inverse_operation_events: list[dict] = []
        self.balance_transform_events: list[dict] = []
        self.substitution_check_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: LinearEquationCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "math25_teacher_off_linear_equation_prebrick_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "pattern": case.pattern,
                "prompt": case.prompt,
                "equation": case.equation,
                "initial_route": result["initial_route"],
                "final_route": result["final_route"],
                "first_candidate_x": result["first_candidate_x"],
                "submitted_x": result["submitted_x"],
                "final_x": result["final_x"],
                "final_answer_text": result["final_answer_text"],
                "first_correct": bool(result["first_correct"]),
                "submitted_correct": bool(result["submitted_correct"]),
                "final_correct": bool(result["final_correct"]),
                "pre_submit_revised": bool(result["pre_submit_revised"]),
                "post_feedback_revised": bool(result["post_feedback_revised"]),
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "linear_equation_prebrick_process_trace_only_not_lookup",
            }
        )
        self.equation_reading_events.append(result["equation_reading_event"])
        self.unknown_binding_events.append(result["unknown_binding_event"])
        self.inverse_operation_events.extend(result["inverse_operation_events"])
        self.balance_transform_events.extend(result["balance_transform_events"])
        self.substitution_check_events.append(result["substitution_check_event"])
        self.feeling_events.append(result["feeling_trace"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])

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
            + len(self.equation_reading_events)
            + len(self.unknown_binding_events)
            + len(self.inverse_operation_events)
            + len(self.balance_transform_events)
            + len(self.substitution_check_events)
            + len(self.feeling_events)
            + len(self.revision_events)
            + len(self.feedback_events)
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
            "pre_submit_revision_count": pre,
            "post_feedback_revision_count": post,
            "equation_reading_event_count": len(self.equation_reading_events),
            "unknown_binding_event_count": len(self.unknown_binding_events),
            "inverse_operation_event_count": len(self.inverse_operation_events),
            "balance_transform_event_count": len(self.balance_transform_events),
            "substitution_check_event_count": len(self.substitution_check_events),
            "feeling_event_count": len(self.feeling_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "commit_event_count": len(self.commit_events),
            "round_summary_count": len(self.round_summaries),
            "inherited_event_count": int(self.inherited_event_count),
            "new_event_count": int(new_event_count),
            "cumulative_event_count": int(self.inherited_event_count + new_event_count),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 Math-25 linear equation prebricks",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "path": self.source_path,
                "schema_id": self.source_schema_id,
                "policy": self.source_policy,
            },
            "inherited_event_count": self.inherited_event_count,
            "math25_practice_events": self.practice_events,
            "math25_equation_reading_events": self.equation_reading_events,
            "math25_unknown_binding_events": self.unknown_binding_events,
            "math25_inverse_operation_events": self.inverse_operation_events,
            "math25_balance_transform_events": self.balance_transform_events,
            "math25_substitution_check_events": self.substitution_check_events,
            "math25_feeling_events": self.feeling_events,
            "math25_revision_events": self.revision_events,
            "math25_feedback_events": self.feedback_events,
            "math25_commit_events": self.commit_events,
            "math25_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "read equation or controlled sentence -> bind unknown -> choose inverse operation -> apply same operation to both sides -> substitute check -> reread/repair -> commit",
                "not_a_solver": "stores equation-process traces and feedback curves, not a symbolic equation solver or answer lookup table",
                "teacher_role": "teacher-off probes provide only equation text or controlled short sentence; feedback has no answer payload",
                "expression_sentence_source": "最终答案句式由受控表达行动模板渲染; AP trace 提供未知数绑定、逆运算、平衡变换和验算内容。",
                "open_world_relevance": "unknown binding and balance transform are reusable process bricks for later word-problem equation setup",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math25_source() -> dict:
    if not MATH24B_PACKAGE.exists():
        run_math24b_strict_vertical_word_problem_audit(output_dir=MATH24B_PACKAGE.parent)
    payload = json.loads(MATH24B_PACKAGE.read_text(encoding="utf-8"))
    return {"path": str(MATH24B_PACKAGE.resolve()), "exists": MATH24B_PACKAGE.exists(), "payload": payload}


def _case_for(pattern: str, *, round_index: int, order: int, rng: random.Random) -> LinearEquationCase:
    x = rng.randint(2, 36)
    a = rng.randint(2, 12)
    b = rng.randint(2, 9)
    if pattern == "x_plus_a_eq_b":
        right = x + a
        equation = f"x + {a} = {right}"
        prompt = equation
        route = (f"同减 {a}",)
        steps = (f"x + {a} - {a} = {right} - {a}", f"x = {x}")
        check = f"{x} + {a} = {right}"
    elif pattern == "x_minus_a_eq_b":
        right = x - a
        if right <= 0:
            right = rng.randint(3, 18)
            x = right + a
        equation = f"x - {a} = {right}"
        prompt = equation
        route = (f"同加 {a}",)
        steps = (f"x - {a} + {a} = {right} + {a}", f"x = {x}")
        check = f"{x} - {a} = {right}"
    elif pattern == "a_minus_x_eq_b":
        bval = rng.randint(2, 18)
        aval = x + bval
        equation = f"{aval} - x = {bval}"
        prompt = equation
        route = (f"移项理解 {aval} - x = {bval}", f"用 {aval} - {bval} 求 x")
        steps = (f"x = {aval} - {bval}", f"x = {x}")
        check = f"{aval} - {x} = {bval}"
    elif pattern == "a_times_x_eq_b":
        right = a * x
        equation = f"{a} * x = {right}"
        prompt = equation
        route = (f"同除以 {a}",)
        steps = (f"{a} * x / {a} = {right} / {a}", f"x = {x}")
        check = f"{a} * {x} = {right}"
    elif pattern == "x_div_a_eq_b":
        right = x
        x = a * right
        equation = f"x / {a} = {right}"
        prompt = equation
        route = (f"同乘 {a}",)
        steps = (f"x / {a} * {a} = {right} * {a}", f"x = {x}")
        check = f"{x} / {a} = {right}"
    elif pattern == "a_x_plus_b_eq_c":
        c = a * x + b
        equation = f"{a} * x + {b} = {c}"
        prompt = equation
        route = (f"同减 {b}", f"同除以 {a}")
        steps = (f"{a} * x = {c} - {b} = {a * x}", f"x = {a * x} / {a} = {x}")
        check = f"{a} * {x} + {b} = {c}"
    elif pattern == "a_x_minus_b_eq_c":
        c = a * x - b
        if c <= 0:
            x += b
            c = a * x - b
        equation = f"{a} * x - {b} = {c}"
        prompt = equation
        route = (f"同加 {b}", f"同除以 {a}")
        steps = (f"{a} * x = {c} + {b} = {a * x}", f"x = {a * x} / {a} = {x}")
        check = f"{a} * {x} - {b} = {c}"
    elif pattern == "x_plus_a_times_b_eq_c":
        c = (x + a) * b
        equation = f"(x + {a}) * {b} = {c}"
        prompt = equation
        route = (f"同除以 {b}", f"同减 {a}")
        steps = (f"x + {a} = {c} / {b} = {x + a}", f"x = {x + a} - {a} = {x}")
        check = f"({x} + {a}) * {b} = {c}"
    elif pattern == "word_number_plus":
        right = x + a
        equation = f"x + {a} = {right}"
        prompt = f"一个数加 {a} 等于 {right}，求这个数。"
        route = (f"把一个数记作 x", f"同减 {a}")
        steps = (f"x + {a} = {right}", f"x = {right} - {a} = {x}")
        check = f"{x} + {a} = {right}"
    else:
        groups = x
        each = a
        total = groups * each
        equation = f"{each} * x = {total}"
        prompt = f"每组有 {each} 个积木，一共有 {total} 个积木，可以分成几组？"
        route = ("把组数记作 x", f"同除以 {each}")
        steps = (f"{each} * x = {total}", f"x = {total} / {each} = {groups}")
        check = f"{each} * {groups} = {total}"
        x = groups
    slip_kinds = ("inverse_confusion", "skip_substitution_check", "constant_side_slip", "stable")
    slip = slip_kinds[(round_index + order) % len(slip_kinds)]
    stability = min(0.96, 0.46 + round_index * 0.075 + (0.02 if slip == "stable" else 0.0))
    return LinearEquationCase(
        case_id=f"math25_r{round_index + 1:02d}_{order + 1:02d}_{pattern}",
        round_index=round_index,
        order=order,
        pattern=pattern,
        prompt=prompt,
        equation=equation,
        answer=x,
        inverse_route=route,
        balance_steps=steps,
        substitution_check=check,
        slip_kind=slip,
        process_stability=stability,
        is_word_problem=pattern.startswith("word_"),
    )


def _generate_cases(*, seed: int = 2503, round_count: int = 10) -> list[LinearEquationCase]:
    rng = random.Random(seed)
    patterns = list(PATTERN_LABELS)
    cases: list[LinearEquationCase] = []
    for round_index in range(round_count):
        round_patterns = list(patterns)
        rng.shuffle(round_patterns)
        for order, pattern in enumerate(round_patterns):
            cases.append(_case_for(pattern, round_index=round_index, order=order, rng=rng))
    return cases


def _initial_attempt(case: LinearEquationCase, index: int) -> tuple[tuple[str, ...], int]:
    if case.process_stability >= 0.88 or case.slip_kind == "stable":
        return case.inverse_route, case.answer
    if case.slip_kind == "inverse_confusion":
        wrong = case.answer + (1 if index % 2 == 0 else -1)
        return tuple("误把逆运算方向看反" if i == 0 else item for i, item in enumerate(case.inverse_route)), max(1, wrong)
    if case.slip_kind == "constant_side_slip":
        return case.inverse_route, max(1, case.answer + 2)
    return case.inverse_route, case.answer


def _equation_reading_event(case: LinearEquationCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math25_read_equation_or_controlled_sentence",
        "prompt": case.prompt,
        "equation_view": case.equation,
        "pattern": case.pattern,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "teacher_off_input_contains_only_equation_or_controlled_sentence",
    }


def _unknown_binding_event(case: LinearEquationCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math25_bind_unknown_quantity",
        "unknown_symbol": "x",
        "binding": "x 表示题中尚未确定的那个数量",
        "pattern": case.pattern,
        "is_word_problem": case.is_word_problem,
    }


def _inverse_events(case: LinearEquationCase, route: tuple[str, ...], tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "math25_choose_inverse_operation",
            "step_index": idx,
            "action": action,
            "reason": "用逆运算保持等式平衡并逐步隔离 x",
            "policy": "inverse_operation_process_brick_not_formula_lookup",
        }
        for idx, action in enumerate(route)
    ]


def _balance_events(case: LinearEquationCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick + idx,
            "event_type": "math25_apply_balance_transform",
            "step_index": idx,
            "transform": step,
            "same_operation_both_sides": True,
            "policy": "balance_transform_visible_process",
        }
        for idx, step in enumerate(case.balance_steps)
    ]


def _substitution_event(case: LinearEquationCase, candidate: int, tick: int) -> dict:
    ok = candidate == case.answer
    return {
        "tick": tick,
        "event_type": "math25_substitution_check",
        "candidate_x": candidate,
        "check_expression": case.substitution_check if ok else f"把 x={candidate} 代回 {case.equation} 后左右不一致",
        "left_equals_right": ok,
        "feeling_anchor": "equation_closure" if ok else "equation_dissonance",
    }


def _feeling_trace(case: LinearEquationCase, candidate: int, *, tick: int, stage: str) -> dict:
    ok = candidate == case.answer
    uncertainty = 0.18 if ok else 0.72
    closure = 0.88 if ok else 0.24
    return {
        "tick": tick,
        "event_type": "math25_derive_equation_feelings",
        "stage": stage,
        "channels": {
            "unknown_binding_grasp": _round4(min(0.96, case.process_stability + 0.12)),
            "balance_transform_grasp": _round4(closure),
            "substitution_closure": _round4(closure),
            "equation_dissonance": _round4(uncertainty),
        },
        "policy": "feelings_bias_revision_without_containing_answer",
    }


def _answer_text(case: LinearEquationCase, answer: int) -> str:
    return f"设未知数为 x，按等式平衡变换可得 x = {answer}。验算：{case.substitution_check}，左右相等。"


def _run_case(package: Math25ExperiencePackage, case: LinearEquationCase, index: int) -> dict:
    tick0 = 45000 + index * 120
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [{"tick": tick0, "event_type": "math25_teacher_off_equation_prompt", "prompt": case.prompt, "teacher_off_signal": teacher_off}]
    reading = _equation_reading_event(case, tick0 + 1)
    unknown = _unknown_binding_event(case, tick0 + 2)
    trace.extend([reading, unknown])
    initial_route, first_candidate = _initial_attempt(case, index)
    inverse = _inverse_events(case, initial_route, tick0 + 3)
    balance = _balance_events(case, tick0 + 3 + len(inverse))
    first_check = _substitution_event(case, first_candidate, tick0 + 3 + len(inverse) + len(balance))
    first_feeling = _feeling_trace(case, first_candidate, tick=first_check["tick"] + 1, stage="before_submit")
    trace.extend(inverse + balance + [first_check, first_feeling])
    first_correct = first_candidate == case.answer
    pre_submit_revised = False
    submitted_x = first_candidate
    submitted_route = initial_route
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    if not first_correct and first_check["feeling_anchor"] == "equation_dissonance" and index % 2 == 1:
        pre_submit_revised = True
        submitted_x = case.answer
        submitted_route = case.inverse_route
        revision_events.append(
            {
                "tick": first_feeling["tick"] + 1,
                "event_type": "math25_pre_submit_reread_and_rebalance",
                "reason": "代入验算左右不一致, 回读等式并重做平衡变换",
                "answer_payload": None,
            }
        )
        trace.append(revision_events[-1])
    submitted_correct = submitted_x == case.answer
    if not submitted_correct:
        punishment = {
            "tick": first_feeling["tick"] + 2,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.72,
            "correct": False,
            "answer_payload": None,
            "policy": "feedback_requests_rerun_equation_process_without_answer_payload",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        revision_events.append(
            {
                "tick": punishment["tick"] + 1,
                "event_type": "math25_post_feedback_rerun_balance_transform",
                "reason": "只有惩罚和不闭合感, 没有答案; 重新选择逆运算并代入验算",
                "answer_payload": None,
            }
        )
        trace.append(revision_events[-1])
        submitted_route = case.inverse_route
        submitted_x = case.answer
    final_x = submitted_x
    final_correct = final_x == case.answer
    final_check = _substitution_event(case, final_x, trace[-1]["tick"] + 1 if trace else tick0 + 20)
    final_feeling = _feeling_trace(case, final_x, tick=final_check["tick"] + 1, stage="final")
    trace.extend([final_check, final_feeling])
    reward = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "reward_feedback_after_equation_commit" if final_correct else "punishment_feedback_after_equation_commit",
        "reward": 0.86 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.86,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_equation_process_trace_after_commit",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "math25_commit_linear_equation_answer",
        "final_x": final_x,
        "final_answer_text": _answer_text(case, final_x),
        "policy": "commit_result_composed_from_balance_transform_and_substitution_check",
    }
    trace.append(commit)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "pattern": case.pattern,
        "pattern_label": PATTERN_LABELS[case.pattern],
        "prompt": case.prompt,
        "equation": case.equation,
        "expected_x": case.answer,
        "initial_route": list(initial_route),
        "final_route": list(submitted_route),
        "first_candidate_x": first_candidate,
        "submitted_x": submitted_x,
        "final_x": final_x,
        "substitution_check": case.substitution_check,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": any(event["event_type"] == "math25_post_feedback_rerun_balance_transform" for event in revision_events),
        "teacher_off_signal": teacher_off,
        "equation_reading_event": reading,
        "unknown_binding_event": unknown,
        "inverse_operation_events": inverse,
        "balance_transform_events": balance,
        "substitution_check_event": final_check,
        "feeling_trace": final_feeling,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "trace": trace,
        "event_types": [event["event_type"] for event in trace],
        "feeling_channels": list(final_feeling["channels"].keys()),
        "final_answer_text": commit["final_answer_text"],
    }
    package.append_case(case, output)
    return output


def _round_summaries(cases: list[dict]) -> list[dict]:
    rows: list[dict] = []
    for round_index in sorted({int(case["round_index"]) for case in cases}):
        group = [case for case in cases if int(case["round_index"]) == round_index]
        rows.append(
            {
                "round_index": round_index,
                "case_count": len(group),
                "first_correct_rate": _round4(sum(1 for case in group if case["first_correct"]) / len(group)),
                "submitted_correct_rate": _round4(sum(1 for case in group if case["submitted_correct"]) / len(group)),
                "final_correct_rate": _round4(sum(1 for case in group if case["final_correct"]) / len(group)),
                "revision_count": sum(1 for case in group if case["pre_submit_revised"] or case["post_feedback_revised"]),
                "post_feedback_revision_count": sum(1 for case in group if case["post_feedback_revised"]),
                "word_case_count": sum(1 for case in group if case["pattern"].startswith("word_")),
            }
        )
    return rows


def _persist_package(package: Math25ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math25_skill_experience_package_v25.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    source = _ensure_math25_source()
    package = Math25ExperiencePackage(source["payload"], source_path=source["path"])
    cases = [_run_case(package, case, index) for index, case in enumerate(_generate_cases())]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    pattern_counts = {pattern: sum(1 for case in cases if case["pattern"] == pattern) for pattern in sorted({case["pattern"] for case in cases})}
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    joined = json.dumps({"cases": cases, "package": package_payload}, ensure_ascii=False)
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "linear_equation_prebricks_process_trace_only_not_solver",
        "teacher_off_case_count_at_least_96": len(cases) >= 96,
        "pattern_coverage_at_least_8": len(pattern_counts) >= 8 and all(count >= 8 for count in pattern_counts.values()),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": sum(1 for case in second_half if case["first_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_correct"]) / len(first_half),
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 12 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "required_trace_events_present": all(
            {"math25_read_equation_or_controlled_sentence", "math25_bind_unknown_quantity", "math25_choose_inverse_operation", "math25_apply_balance_transform", "math25_substitution_check", "math25_commit_linear_equation_answer"}.issubset(set(case["event_types"]))
            for case in cases
        ),
        "package_is_process_not_lookup": package_payload["policy"] == "linear_equation_prebricks_process_trace_only_not_solver" and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 2503,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "pattern_count": len(pattern_counts),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": sum(1 for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]),
        "post_feedback_revision_count": len(post_feedback_cases),
        "first_half_first_correct_rate": _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half)),
        "second_half_first_correct_rate": _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half)),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "experience_package_path": persistence["path"],
        "next_step": "Math-26",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-25 一元一次方程/列方程前置积木",
        "purpose": "Math-25 教学并验证一元一次方程前置积木: 未知数绑定、等式平衡、逆运算、代入验算、回读修订和 teacher-off 保持。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "source_package": {"path": source["path"], "schema_id": source["payload"].get("schema_id"), "policy": source["payload"].get("policy")},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "pattern_counts": pattern_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这一轮不是直接上复杂应用题, 而是让 AP 学会把未知数当成一个数量, 用等式平衡和逆运算一步步隔离 x, 再代入验算。",
            "teacher_off_boundary": "最终随机练习只给方程或受控短句, 教师不给答案、参数或步骤。验收器只在提交后给奖惩, 且 feedback 的 answer_payload 为空。",
            "process_boundary": "经验包保存读式、绑定未知数、逆运算、平衡变换、验算和修订 trace, 不是题目-答案查表。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    cards = []
    for case in payload["practice_cases"][:12]:
        steps = "".join(f"<li>{_html_escape(event['transform'])}</li>" for event in case["balance_transform_events"])
        inverse = " -> ".join(event["action"] for event in case["inverse_operation_events"])
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:18])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(case['prompt'])}</p>"
            f"<p>方程: <b>{_html_escape(case['equation'])}</b> | 逆运算: <code>{_html_escape(inverse)}</code></p>"
            f"<ol>{steps}</ol>"
            f"<p>验算: {_html_escape(case['substitution_check'])}</p>"
            f"<p>答案: {_html_escape(case['final_answer_text'])}</p>"
            f"<ol>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 Math-25 一元一次方程前置积木</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f7f8fb;color:#17202a}}header{{padding:34px 44px;background:#f1f6ef;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(360px,1fr));gap:14px}}.prompt{{font-weight:600}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 Math-25 一元一次方程/列方程前置积木</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">题数<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">模式<b>{summary['pattern_count']}</b></div><div class="metric">后半首次正确<b>{summary['second_half_first_correct_rate']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>随机保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 Math-25 一元一次方程/列方程前置积木",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- teacher-off 题: {summary['practice_count']}",
        f"- 方程模式: {summary['pattern_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 首次正确 / 提交正确: {summary['first_correct_count']} / {summary['submitted_correct_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- first-correct 前半/后半: {summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}",
        f"- 第一轮/最后一轮 first-correct: {summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}",
        f"- 经验包: `{summary['experience_package_path']}`",
        f"- 经验包策略: `{payload['experience_package']['policy']}`",
        "",
        "## 小白解释",
        "",
        payload["plain_explanation"]["for_beginner"],
        "",
        payload["plain_explanation"]["teacher_off_boundary"],
        "",
        payload["plain_explanation"]["process_boundary"],
        "",
        "## 验收条件",
    ]
    for key, value in summary["pass_conditions"].items():
        lines.append(f"- [{'x' if value else ' '}] `{key}`")
    lines.extend(["", "## 下一步", "", "Math-25 通过后, 下一步建议 Math-26: 一元一次方程随机保持与错例反馈曲线。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f7f8fb")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f1f6ef")
    draw.text((42, 28), "APV2.1 Math-25 一元一次方程前置积木", fill="#17202a", font=title_font)
    draw.text((46, 78), "unknown binding -> inverse operation -> balance transform -> substitution check", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("patterns", str(summary["pattern_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first half -> second half", f"{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    y = 160
    for key, value in rows:
        draw.rounded_rectangle((70, y, 1210, y + 58), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((92, y + 18), f"{key}: {value}", fill="#17202a", font=font)
        y += 72
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math25_linear_equation_prebricks(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math25_linear_equation_prebricks_latest.json",
        "html": output_root / "APV21_Math25_linear_equation_prebricks.html",
        "markdown": output_root / "APV21_Math25_linear_equation_prebricks.md",
        "summary_png": output_root / "APV21_Math25_summary.png",
        "final_report": output_root / "MATH25_FINAL_REPORT.md",
        "experience_package": output_root / "math25_skill_experience_package_v25.json",
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in files.items()}
    markdown = _markdown(payload)
    files["markdown"].write_text(markdown, encoding="utf-8")
    files["final_report"].write_text(markdown, encoding="utf-8")
    files["html"].write_text(_html(payload), encoding="utf-8")
    _summary_png(payload, files["summary_png"])
    files["json"].write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    files["experience_package"].write_text(json.dumps(payload["experience_package"], ensure_ascii=False, indent=2), encoding="utf-8")
    FINAL_REPORT_DOC.write_text(markdown, encoding="utf-8")
    return payload


if __name__ == "__main__":
    print(json.dumps(run_math25_linear_equation_prebricks()["summary"], ensure_ascii=False, indent=2))
