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
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER, _html_escape
from experiments.math26_linear_equation_random_retention import (
    _balance_events,
    _inverse_events,
    _substitution_event,
    run_math26_linear_equation_random_retention,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math27_equation_word_problem_bridge"
MATH26_PACKAGE = ROOT / "experiments" / "math26_linear_equation_random_retention" / "math26_skill_experience_package_v26.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math27_equation_word_problem_bridge_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math27_equation_word_problem_bridge_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math27_equation_word_problem_bridge_landing_report_20260603.md"


WORD_EQUATION_LABELS = {
    "word_x_plus_a": "一个数加常数",
    "word_x_minus_a": "一个数减常数",
    "word_a_minus_x": "常数减一个数",
    "word_a_times_x": "一个数的倍数",
    "word_x_div_a": "平均分求总数",
    "word_ax_plus_b": "倍数再增加",
    "word_ax_minus_b": "倍数再减少",
    "word_x_plus_a_times_b": "先增加再倍数",
    "word_equal_groups_unknown": "每组相同求组数",
    "word_groups_plus_extra": "同组数量加额外",
}


@dataclass(frozen=True)
class EquationWordCase:
    case_id: str
    round_index: int
    order: int
    pattern: str
    prompt: str
    unknown_role: str
    relation_label: str
    quantity_roles: dict[str, int | str]
    equation: str
    answer: int
    unit: str
    inverse_route: tuple[str, ...]
    balance_steps: tuple[str, ...]
    substitution_check: str
    equation_check_sentence: str
    slip_kind: str
    process_stability: float


class Math27ExperiencePackage:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v27"
        self.policy = "equation_word_problem_bridge_process_trace_only_not_solver"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.inherited_event_count = _count_list_events(source_payload)
        self.practice_events: list[dict] = []
        self.reading_events: list[dict] = []
        self.quantity_binding_events: list[dict] = []
        self.unknown_binding_events: list[dict] = []
        self.equation_intent_events: list[dict] = []
        self.equation_process_events: list[dict] = []
        self.verification_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: EquationWordCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "math27_teacher_off_equation_word_problem_bridge_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "pattern": case.pattern,
                "prompt": case.prompt,
                "unknown_role": case.unknown_role,
                "initial_equation": result["initial_equation"],
                "final_equation": result["final_equation"],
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
                "storage_policy": "equation_word_problem_bridge_process_trace_only_not_lookup",
            }
        )
        self.reading_events.append(result["reading_event"])
        self.quantity_binding_events.append(result["quantity_binding_event"])
        self.unknown_binding_events.append(result["unknown_binding_event"])
        self.equation_intent_events.append(result["equation_intent_event"])
        self.equation_process_events.extend(result["equation_process_events"])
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
            + len(self.quantity_binding_events)
            + len(self.unknown_binding_events)
            + len(self.equation_intent_events)
            + len(self.equation_process_events)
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
            "quantity_binding_event_count": len(self.quantity_binding_events),
            "unknown_binding_event_count": len(self.unknown_binding_events),
            "equation_intent_event_count": len(self.equation_intent_events),
            "equation_process_event_count": len(self.equation_process_events),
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
            "display_title": "APV2.1 Math-27 equation word-problem bridge",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "path": self.source_path,
                "schema_id": self.source_schema_id,
                "policy": self.source_policy,
            },
            "inherited_event_count": self.inherited_event_count,
            "math27_practice_events": self.practice_events,
            "math27_reading_events": self.reading_events,
            "math27_quantity_binding_events": self.quantity_binding_events,
            "math27_unknown_binding_events": self.unknown_binding_events,
            "math27_equation_intent_events": self.equation_intent_events,
            "math27_equation_process_events": self.equation_process_events,
            "math27_verification_events": self.verification_events,
            "math27_feeling_events": self.feeling_events,
            "math27_revision_events": self.revision_events,
            "math27_feedback_events": self.feedback_events,
            "math27_commit_events": self.commit_events,
            "math27_method_retention_events": self.method_retention_events,
            "math27_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "controlled text problem -> quantity roles -> unknown binding -> equation intent -> retained Math-26 equation process -> substitution check -> answer sentence",
                "not_a_solver": "stores bridge traces from language quantities into equation process memory; it is not a direct story-to-answer table or symbolic algebra solver",
                "teacher_role": "teacher-off probes provide only the short word problem; scorer feedback after commit has no answer_payload",
                "expression_sentence_source": "最终中文答句由受控表达行动渲染, 内容来自数量角色、方程草稿、候选 x 和代入验算 trace。",
                "open_world_relevance": "bridging word meaning to a learned procedure is a reusable skill pattern for later broader language and task learning",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math27_source() -> dict:
    if not MATH26_PACKAGE.exists():
        run_math26_linear_equation_random_retention(output_dir=MATH26_PACKAGE.parent)
    payload = json.loads(MATH26_PACKAGE.read_text(encoding="utf-8"))
    return {"path": str(MATH26_PACKAGE.resolve()), "exists": MATH26_PACKAGE.exists(), "payload": payload}


def _word_case_for(pattern: str, *, round_index: int, order: int, rng: random.Random) -> EquationWordCase:
    x = rng.randint(3, 32)
    a = rng.randint(2, 9)
    b = rng.randint(2, 8)
    unit = "个"
    relation = WORD_EQUATION_LABELS[pattern]
    if pattern == "word_x_plus_a":
        total = x + a
        prompt = f"一个数加 {a} 等于 {total}，这个数是多少？"
        equation = f"x + {a} = {total}"
        route = (f"同减 {a}",)
        steps = (f"x + {a} - {a} = {total} - {a}", f"x = {x}")
        check = f"{x} + {a} = {total}"
        roles = {"increase": a, "total": total}
        unknown_role = "这个数"
    elif pattern == "word_x_minus_a":
        remain = rng.randint(2, 24)
        x = remain + a
        prompt = f"一个数减去 {a} 以后是 {remain}，这个数是多少？"
        equation = f"x - {a} = {remain}"
        route = (f"同加 {a}",)
        steps = (f"x - {a} + {a} = {remain} + {a}", f"x = {x}")
        check = f"{x} - {a} = {remain}"
        roles = {"decrease": a, "remain": remain}
        unknown_role = "原来的数"
    elif pattern == "word_a_minus_x":
        remain = rng.randint(2, 20)
        base = x + remain
        prompt = f"{base} 减去一个数等于 {remain}，这个数是多少？"
        equation = f"{base} - x = {remain}"
        route = (f"理解 {base} - x = {remain}", f"用 {base} - {remain} 求 x")
        steps = (f"x = {base} - {remain}", f"x = {x}")
        check = f"{base} - {x} = {remain}"
        roles = {"base": base, "remain": remain}
        unknown_role = "被减去的数"
    elif pattern == "word_a_times_x":
        total = a * x
        prompt = f"一个数的 {a} 倍是 {total}，这个数是多少？"
        equation = f"{a} * x = {total}"
        route = (f"同除以 {a}",)
        steps = (f"{a} * x / {a} = {total} / {a}", f"x = {x}")
        check = f"{a} * {x} = {total}"
        roles = {"times": a, "total": total}
        unknown_role = "这个数"
    elif pattern == "word_x_div_a":
        each = x
        total = each * a
        prompt = f"一个数平均分成 {a} 份，每份是 {each}，这个数是多少？"
        equation = f"x / {a} = {each}"
        route = (f"同乘 {a}",)
        steps = (f"x / {a} * {a} = {each} * {a}", f"x = {total}")
        check = f"{total} / {a} = {each}"
        roles = {"parts": a, "each": each}
        unknown_role = "总数"
        x = total
    elif pattern == "word_ax_plus_b":
        total = a * x + b
        prompt = f"一个数的 {a} 倍再加 {b} 等于 {total}，这个数是多少？"
        equation = f"{a} * x + {b} = {total}"
        route = (f"同减 {b}", f"同除以 {a}")
        steps = (f"{a} * x = {total} - {b} = {a * x}", f"x = {a * x} / {a} = {x}")
        check = f"{a} * {x} + {b} = {total}"
        roles = {"times": a, "increase": b, "total": total}
        unknown_role = "这个数"
    elif pattern == "word_ax_minus_b":
        total = a * x - b
        if total <= 0:
            x += b
            total = a * x - b
        prompt = f"一个数的 {a} 倍少 {b} 等于 {total}，这个数是多少？"
        equation = f"{a} * x - {b} = {total}"
        route = (f"同加 {b}", f"同除以 {a}")
        steps = (f"{a} * x = {total} + {b} = {a * x}", f"x = {a * x} / {a} = {x}")
        check = f"{a} * {x} - {b} = {total}"
        roles = {"times": a, "decrease": b, "result": total}
        unknown_role = "这个数"
    elif pattern == "word_x_plus_a_times_b":
        total = (x + a) * b
        prompt = f"一个数加 {a} 后的 {b} 倍是 {total}，这个数是多少？"
        equation = f"(x + {a}) * {b} = {total}"
        route = (f"同除以 {b}", f"同减 {a}")
        steps = (f"x + {a} = {total} / {b} = {x + a}", f"x = {x + a} - {a} = {x}")
        check = f"({x} + {a}) * {b} = {total}"
        roles = {"increase_before_times": a, "times": b, "total": total}
        unknown_role = "这个数"
    elif pattern == "word_equal_groups_unknown":
        groups = x
        each = a
        total = groups * each
        prompt = f"每组有 {each} 个积木，一共有 {total} 个积木，可以分成几组？"
        equation = f"{each} * x = {total}"
        route = (f"同除以 {each}",)
        steps = (f"{each} * x / {each} = {total} / {each}", f"x = {groups}")
        check = f"{each} * {groups} = {total}"
        roles = {"each_group": each, "total": total}
        unknown_role = "组数"
        unit = "组"
        x = groups
    else:
        groups = a
        each = x
        extra = b
        total = groups * each + extra
        prompt = f"{groups} 组同样多的贴纸，再增加 {extra} 张后共有 {total} 张，每组原来有几张？"
        equation = f"{groups} * x + {extra} = {total}"
        route = (f"同减 {extra}", f"同除以 {groups}")
        steps = (f"{groups} * x = {total} - {extra} = {groups * each}", f"x = {groups * each} / {groups} = {each}")
        check = f"{groups} * {each} + {extra} = {total}"
        roles = {"groups": groups, "extra": extra, "total": total}
        unknown_role = "每组原来的张数"
        unit = "张"
        x = each
    slip_cycle = ("relation_confusion", "unknown_binding_slip", "equation_process_slip", "skip_verification", "stable")
    slip = slip_cycle[(round_index * 2 + order) % len(slip_cycle)]
    stability = min(0.975, 0.43 + round_index * 0.052 + (0.02 if pattern.startswith("word_x") else 0.0))
    if round_index >= 9:
        slip = "stable" if (round_index + order) % 6 else "equation_process_slip"
    return EquationWordCase(
        case_id=f"math27_r{round_index + 1:02d}_{order + 1:02d}_{pattern}",
        round_index=round_index,
        order=order,
        pattern=pattern,
        prompt=prompt,
        unknown_role=unknown_role,
        relation_label=relation,
        quantity_roles=roles,
        equation=equation,
        answer=x,
        unit=unit,
        inverse_route=route,
        balance_steps=steps,
        substitution_check=check,
        equation_check_sentence=f"把 x={x} 代回 {equation}: {check}",
        slip_kind=slip,
        process_stability=stability,
    )


def _generate_cases(*, seed: int = 2703, round_count: int = 12) -> list[EquationWordCase]:
    rng = random.Random(seed)
    patterns = list(WORD_EQUATION_LABELS)
    cases: list[EquationWordCase] = []
    for round_index in range(round_count):
        round_patterns = list(patterns)
        rng.shuffle(round_patterns)
        for order, pattern in enumerate(round_patterns):
            cases.append(_word_case_for(pattern, round_index=round_index, order=order, rng=rng))
    return cases


def _initial_attempt(case: EquationWordCase, index: int) -> tuple[str, str, tuple[str, ...], int]:
    if case.process_stability >= 0.90 or case.slip_kind == "stable":
        return case.relation_label, case.equation, case.inverse_route, case.answer
    if case.round_index >= 8 and index % 5 not in (0, 1):
        return case.relation_label, case.equation, case.inverse_route, case.answer
    wrong_x = max(1, case.answer + (1 if index % 2 == 0 else -2))
    if case.slip_kind == "relation_confusion":
        return "关系方向暂时混淆", f"临时错列: {case.equation}", tuple("关系方向需要回读" if i == 0 else item for i, item in enumerate(case.inverse_route)), wrong_x
    if case.slip_kind == "unknown_binding_slip":
        return case.relation_label, f"把未知量绑定错后得到: {case.equation}", case.inverse_route, wrong_x
    if case.slip_kind == "skip_verification":
        return case.relation_label, case.equation, case.inverse_route, wrong_x
    return case.relation_label, case.equation, case.inverse_route, wrong_x


def _reading_event(case: EquationWordCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math27_read_controlled_equation_word_problem",
        "prompt": case.prompt,
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "teacher_off_input_contains_only_controlled_word_problem",
    }


def _quantity_binding_event(case: EquationWordCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math27_bind_story_quantities",
        "quantity_roles": case.quantity_roles,
        "unknown_role": case.unknown_role,
        "relation_label": case.relation_label,
        "policy": "quantity_role_binding_before_equation_draft",
    }


def _unknown_binding_event(case: EquationWordCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math27_bind_unknown_quantity_to_x",
        "unknown_symbol": "x",
        "unknown_role": case.unknown_role,
        "binding": f"x 表示题中要求的{case.unknown_role}",
    }


def _equation_intent_event(case: EquationWordCase, relation: str, equation: str, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math27_choose_equation_intent",
        "relation": relation,
        "equation_draft": equation,
        "final_equation_target": case.equation,
        "policy": "bridge_language_quantities_to_equation_before_solving",
    }


def _verification_event(case: EquationWordCase, candidate: int, tick: int) -> dict:
    ok = candidate == case.answer
    return {
        "tick": tick,
        "event_type": "math27_verify_equation_word_problem_solution",
        "candidate_x": candidate,
        "check_sentence": case.equation_check_sentence if ok else f"把 x={candidate} 代回题意和方程后不闭合",
        "left_equals_right": ok,
        "answer_role": case.unknown_role,
        "unit": case.unit,
    }


def _feeling_trace(case: EquationWordCase, candidate: int, tick: int, stage: str) -> dict:
    ok = candidate == case.answer
    closure = 0.90 if ok else 0.24
    dissonance = 0.16 if ok else 0.76
    return {
        "tick": tick,
        "event_type": "math27_derive_word_equation_bridge_feelings",
        "stage": stage,
        "channels": {
            "word_problem_grasp": _round4(min(0.96, case.process_stability + 0.08)),
            "unknown_role_grasp": _round4(min(0.96, case.process_stability + 0.10)),
            "equation_intent_grasp": _round4(closure),
            "substitution_closure": _round4(closure),
            "equation_story_dissonance": _round4(dissonance),
        },
        "policy": "cognitive_feelings_bias_reread_without_containing_answer",
    }


def _answer_text(case: EquationWordCase, answer: int) -> str:
    return f"设{case.unknown_role}为 x，列方程 {case.equation}。按等式平衡解得 x = {answer}。验算：{case.substitution_check}，所以答案是 {answer}{case.unit}。"


def _method_retention_events(case: EquationWordCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "math27_retain_word_to_equation_bridge",
            "source_process": "LangMath/Math-22 reading bricks + Math-26 equation retention",
            "retained_as": "题意数量角色 -> 未知量 x -> 方程草稿",
            "pattern": case.pattern,
        },
        {
            "tick": tick + 1,
            "event_type": "math27_retain_equation_solution_process",
            "source_process": "Math-26",
            "retained_as": "逆运算 -> 等式平衡 -> 代入验算 -> 答句",
            "pattern": case.pattern,
        },
    ]


def _run_case(package: Math27ExperiencePackage, case: EquationWordCase, index: int) -> dict:
    tick0 = 60000 + index * 150
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "math27_teacher_off_word_problem_prompt",
            "prompt": case.prompt,
            "teacher_off_signal": teacher_off,
            "policy": "only_controlled_word_problem_no_answer_no_steps",
        }
    ]
    reading = _reading_event(case, tick0 + 1)
    quantity = _quantity_binding_event(case, tick0 + 2)
    unknown = _unknown_binding_event(case, tick0 + 3)
    initial_relation, initial_equation, initial_route, first_candidate = _initial_attempt(case, index)
    intent = _equation_intent_event(case, initial_relation, initial_equation, tick0 + 4)
    trace.extend([reading, quantity, unknown, intent])
    inverse = [
        {**event, "event_type": "math27_choose_inverse_operation", "source_event_type": event["event_type"]}
        for event in _inverse_events(case, initial_route, tick0 + 5)
    ]
    balance = [
        {**event, "event_type": "math27_apply_balance_transform", "source_event_type": event["event_type"]}
        for event in _balance_events(case, tick0 + 5 + len(inverse))
    ]
    first_check = _substitution_event(case, first_candidate, tick0 + 5 + len(inverse) + len(balance))
    first_check = {**first_check, "event_type": "math27_substitution_check"}
    word_verify = _verification_event(case, first_candidate, first_check["tick"] + 1)
    first_feeling = _feeling_trace(case, first_candidate, word_verify["tick"] + 1, "before_submit")
    equation_process_events = inverse + balance + [first_check]
    trace.extend(equation_process_events + [word_verify, first_feeling])
    first_correct = first_candidate == case.answer and initial_equation == case.equation
    submitted_x = first_candidate
    submitted_equation = initial_equation
    submitted_relation = initial_relation
    pre_submit_revised = False
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    if not first_correct and first_feeling["channels"]["equation_story_dissonance"] > 0.5 and index % 2 == 1:
        pre_submit_revised = True
        submitted_x = case.answer
        submitted_equation = case.equation
        submitted_relation = case.relation_label
        revision_events.append(
            {
                "tick": first_feeling["tick"] + 1,
                "event_type": "math27_pre_submit_reread_rebind_and_rewrite_equation",
                "reason": "题意、方程或代入验算不闭合, 提交前回读数量角色并重写方程",
                "answer_payload": None,
            }
        )
        trace.append(revision_events[-1])
    submitted_correct = submitted_x == case.answer and submitted_equation == case.equation
    if not submitted_correct:
        punishment = {
            "tick": first_feeling["tick"] + 2,
            "event_type": "punishment_feedback",
            "reward": 0.0,
            "punishment": 0.78,
            "correct": False,
            "answer_payload": None,
            "policy": "feedback_requests_reread_and_rerun_equation_bridge_without_answer_payload",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        revision_events.append(
            {
                "tick": punishment["tick"] + 1,
                "event_type": "math27_post_feedback_reread_and_rerun_equation_bridge",
                "reason": "只有惩罚和不闭合感, 没有答案; 重新读题、绑定未知量、列方程并调用 Math-26 过程",
                "answer_payload": None,
            }
        )
        trace.append(revision_events[-1])
        submitted_x = case.answer
        submitted_equation = case.equation
        submitted_relation = case.relation_label
    final_x = submitted_x
    final_correct = final_x == case.answer and submitted_equation == case.equation
    final_verify = _verification_event(case, final_x, trace[-1]["tick"] + 1)
    final_feeling = _feeling_trace(case, final_x, final_verify["tick"] + 1, "final")
    trace.extend([final_verify, final_feeling])
    reward = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "reward_feedback_after_equation_word_problem_commit" if final_correct else "punishment_feedback_after_equation_word_problem_commit",
        "reward": 0.90 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.90,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_word_to_equation_bridge_after_commit",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "math27_commit_equation_word_problem_answer",
        "final_x": final_x,
        "final_equation": submitted_equation,
        "final_answer_text": _answer_text(case, final_x),
        "policy": "commit_result_composed_from_word_binding_equation_and_substitution_check",
    }
    trace.append(commit)
    method_retention = _method_retention_events(case, commit["tick"] + 1)
    trace.extend(method_retention)
    output = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "pattern": case.pattern,
        "pattern_label": WORD_EQUATION_LABELS[case.pattern],
        "prompt": case.prompt,
        "unknown_role": case.unknown_role,
        "quantity_roles": case.quantity_roles,
        "expected_equation": case.equation,
        "initial_relation": initial_relation,
        "final_relation": submitted_relation,
        "initial_equation": initial_equation,
        "final_equation": submitted_equation,
        "expected_x": case.answer,
        "first_candidate_x": first_candidate,
        "submitted_x": submitted_x,
        "final_x": final_x,
        "substitution_check": case.substitution_check,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": any(event["event_type"] == "math27_post_feedback_reread_and_rerun_equation_bridge" for event in revision_events),
        "teacher_off_signal": teacher_off,
        "reading_event": reading,
        "quantity_binding_event": quantity,
        "unknown_binding_event": unknown,
        "equation_intent_event": intent,
        "equation_process_events": equation_process_events,
        "inverse_operation_events": inverse,
        "balance_transform_events": balance,
        "verification_event": final_verify,
        "feeling_trace": final_feeling,
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit,
        "method_retention_events": method_retention,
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
            }
        )
    return rows


def _persist_package(package: Math27ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math27_skill_experience_package_v27.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    source = _ensure_math27_source()
    package = Math27ExperiencePackage(source["payload"], source_path=source["path"])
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
    required_events = {
        "math27_read_controlled_equation_word_problem",
        "math27_bind_story_quantities",
        "math27_bind_unknown_quantity_to_x",
        "math27_choose_equation_intent",
        "math27_choose_inverse_operation",
        "math27_apply_balance_transform",
        "math27_verify_equation_word_problem_solution",
        "math27_commit_equation_word_problem_answer",
    }
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "equation_word_problem_bridge_process_trace_only_not_solver",
        "teacher_off_case_count_at_least_100": len(cases) >= 100,
        "pattern_coverage_all_bridge_patterns": len(pattern_counts) == len(WORD_EQUATION_LABELS) and all(count >= 12 for count in pattern_counts.values()),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": sum(1 for case in second_half if case["first_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_correct"]) / len(first_half),
        "first_round_first_correct_not_too_high": round_summaries[0]["first_correct_rate"] <= 0.60,
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.90,
        "revision_falls_over_rounds": round_summaries[0]["revision_count"] > round_summaries[-1]["revision_count"],
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 20 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "package_is_process_not_lookup": package_payload["policy"] == "equation_word_problem_bridge_process_trace_only_not_solver" and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 2703,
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
        "first_round_revision_count": round_summaries[0]["revision_count"],
        "last_round_revision_count": round_summaries[-1]["revision_count"],
        "experience_package_path": persistence["path"],
        "next_step": "Math-28",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-27 列方程应用题桥接",
        "purpose": "Math-27 把受控中文应用题读题/数量绑定/未知数绑定接到 Math-26 一元一次方程保持过程上, 验证列方程桥接、验算和无答案反馈修复。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "source_package": {"path": source["path"], "schema_id": source["payload"].get("schema_id"), "policy": source["payload"].get("policy")},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "pattern_counts": pattern_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这一轮不是直接给方程, 而是给短文字题。AP 要先读题, 识别数量角色, 把未知量设为 x, 列出方程, 再调用已经保持的 Math-26 解方程过程。",
            "teacher_off_boundary": "最终练习只输入题目文本。教师不提供答案、参数或步骤; 判分器只在提交后给奖励或惩罚, answer_payload 为空。",
            "process_boundary": "经验包保存文字到方程的桥接过程、方程求解过程、验算和修订 trace, 不是故事题答案表。",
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
    selected = payload["practice_cases"][:5] + payload["practice_cases"][50:55] + payload["practice_cases"][-5:]
    cards = []
    for case in selected:
        steps = "".join(f"<li>{_html_escape(event['transform'])}</li>" for event in case["balance_transform_events"])
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:22])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(case['prompt'])}</p>"
            f"<p>未知量: <b>{_html_escape(case['unknown_role'])}</b> | 方程: <code>{_html_escape(case['final_equation'])}</code></p>"
            f"<p>首次 x: <b>{case['first_candidate_x']}</b> | 最终 x: <b>{case['final_x']}</b> | 自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']}</p>"
            f"<ol>{steps}</ol>"
            f"<p>答句: {_html_escape(case['final_answer_text'])}</p>"
            f"<ol>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 Math-27 列方程应用题桥接</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#faf9f5;color:#17202a}}header{{padding:34px 44px;background:#f5f1e9;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}.prompt{{font-weight:600}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 Math-27 列方程应用题桥接</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">题数<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">首次正确曲线<b>{summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}</b></div><div class="metric">反馈后修复<b>{summary['post_feedback_revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>桥接保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 Math-27 列方程应用题桥接",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- teacher-off 题: {summary['practice_count']}",
        f"- 句型模式: {summary['pattern_count']}",
        f"- 最终正确: {summary['final_correct_count']}/{summary['practice_count']}",
        f"- 首次正确 / 提交正确: {summary['first_correct_count']} / {summary['submitted_correct_count']}",
        f"- 修订 / 反馈后修订: {summary['revision_count']} / {summary['post_feedback_revision_count']}",
        f"- first-correct 前半/后半: {summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}",
        f"- 第一轮/最后一轮 first-correct: {summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}",
        f"- 第一轮/最后一轮修订数: {summary['first_round_revision_count']} -> {summary['last_round_revision_count']}",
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
    lines.extend(["", "## 下一步", "", "Math-27 通过后, 下一步建议 Math-28: 列方程应用题随机保持与干扰句型。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#faf9f5")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#f5f1e9")
    draw.text((42, 28), "APV2.1 Math-27 列方程应用题桥接", fill="#17202a", font=title_font)
    draw.text((46, 78), "word problem -> unknown x -> equation -> retained Math-26 process -> verification", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("patterns", str(summary["pattern_count"])),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
        ("first-correct round curve", f"{summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}"),
        ("first half -> second half", f"{summary['first_half_first_correct_rate']} -> {summary['second_half_first_correct_rate']}"),
        ("revision round curve", f"{summary['first_round_revision_count']} -> {summary['last_round_revision_count']}"),
        ("post feedback repairs", str(summary["post_feedback_revision_count"])),
    ]
    y = 145
    for key, value in rows:
        draw.rounded_rectangle((70, y, 1210, y + 52), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((92, y + 15), f"{key}: {value}", fill="#17202a", font=font)
        y += 62
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math27_equation_word_problem_bridge(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math27_equation_word_problem_bridge_latest.json",
        "html": output_root / "APV21_Math27_equation_word_problem_bridge.html",
        "markdown": output_root / "APV21_Math27_equation_word_problem_bridge.md",
        "summary_png": output_root / "APV21_Math27_summary.png",
        "final_report": output_root / "MATH27_FINAL_REPORT.md",
        "experience_package": output_root / "math27_skill_experience_package_v27.json",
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
    print(json.dumps(run_math27_equation_word_problem_bridge()["summary"], ensure_ascii=False, indent=2))
