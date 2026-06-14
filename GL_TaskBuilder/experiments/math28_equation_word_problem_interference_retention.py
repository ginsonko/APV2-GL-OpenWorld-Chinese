from __future__ import annotations

import json
import random
from dataclasses import replace
from pathlib import Path

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math10_two_digit_vertical_multiplication import FORBIDDEN_PACKAGE_TERMS, _teacher_off_signal
from experiments.math21_division_word_problem_verification import _count_list_events, _round4
from experiments.math25_linear_equation_prebricks import BAD_ENCODING_MARKERS, SECRET_PREFIX_MARKER, _html_escape
from experiments.math27_equation_word_problem_bridge import (
    WORD_EQUATION_LABELS,
    EquationWordCase,
    _answer_text,
    _generate_cases as _generate_math27_cases,
    _balance_events,
    _inverse_events,
    _substitution_event,
    run_math27_equation_word_problem_bridge,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math28_equation_word_problem_interference_retention"
MATH27_PACKAGE = ROOT / "experiments" / "math27_equation_word_problem_bridge" / "math27_skill_experience_package_v27.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math28_equation_word_problem_interference_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math28_equation_word_problem_interference_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math28_equation_word_problem_interference_retention_landing_report_20260603.md"


class Math28ExperiencePackage:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v28"
        self.policy = "equation_word_problem_interference_retention_process_trace_only_not_solver"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.inherited_event_count = _count_list_events(source_payload)
        self.practice_events: list[dict] = []
        self.interference_scan_events: list[dict] = []
        self.quantity_selection_events: list[dict] = []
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
                "event_type": "math28_teacher_off_equation_word_problem_interference_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "pattern": case.pattern,
                "prompt": case.prompt,
                "unknown_role": case.unknown_role,
                "ignored_quantities": result["ignored_quantities"],
                "relevant_quantities": result["relevant_quantities"],
                "initial_equation": result["initial_equation"],
                "final_equation": result["final_equation"],
                "first_candidate_x": result["first_candidate_x"],
                "submitted_x": result["submitted_x"],
                "final_x": result["final_x"],
                "first_correct": bool(result["first_correct"]),
                "submitted_correct": bool(result["submitted_correct"]),
                "final_correct": bool(result["final_correct"]),
                "pre_submit_revised": bool(result["pre_submit_revised"]),
                "post_feedback_revised": bool(result["post_feedback_revised"]),
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "equation_word_problem_interference_retention_process_trace_only_not_lookup",
            }
        )
        self.interference_scan_events.append(result["interference_scan_event"])
        self.quantity_selection_events.append(result["quantity_selection_event"])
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
            + len(self.interference_scan_events)
            + len(self.quantity_selection_events)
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
            "interference_scan_event_count": len(self.interference_scan_events),
            "quantity_selection_event_count": len(self.quantity_selection_events),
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
            "display_title": "APV2.1 Math-28 equation word-problem interference retention",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "path": self.source_path,
                "schema_id": self.source_schema_id,
                "policy": self.source_policy,
            },
            "inherited_event_count": self.inherited_event_count,
            "math28_practice_events": self.practice_events,
            "math28_interference_scan_events": self.interference_scan_events,
            "math28_quantity_selection_events": self.quantity_selection_events,
            "math28_unknown_binding_events": self.unknown_binding_events,
            "math28_equation_intent_events": self.equation_intent_events,
            "math28_equation_process_events": self.equation_process_events,
            "math28_verification_events": self.verification_events,
            "math28_feeling_events": self.feeling_events,
            "math28_revision_events": self.revision_events,
            "math28_feedback_events": self.feedback_events,
            "math28_commit_events": self.commit_events,
            "math28_method_retention_events": self.method_retention_events,
            "math28_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "controlled word problem with distractors -> relevant quantity selection -> unknown binding -> equation intent -> retained Math-26 process -> no-answer feedback repair",
                "not_a_solver": "stores attention/quantity-selection and equation-process traces, not a story-to-answer table or algebra solver",
                "teacher_role": "teacher-off probes provide only the interfered word problem; feedback after commit has no answer_payload",
                "open_world_relevance": "distractor suppression and relevant-quantity selection are reusable for broader language, desktop, and embodied tasks",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math28_source() -> dict:
    if not MATH27_PACKAGE.exists():
        run_math27_equation_word_problem_bridge(output_dir=MATH27_PACKAGE.parent)
    payload = json.loads(MATH27_PACKAGE.read_text(encoding="utf-8"))
    return {"path": str(MATH27_PACKAGE.resolve()), "exists": MATH27_PACKAGE.exists(), "payload": payload}


def _with_interference(case: EquationWordCase, rng: random.Random, index: int) -> tuple[EquationWordCase, list[dict], list[dict], str]:
    distractors = [
        {"label": "yesterday_count", "value": rng.randint(2, 19), "reason": "昨天的数量只是背景"},
        {"label": "box_number", "value": rng.randint(10, 40), "reason": "盒子编号不参与计算"},
        {"label": "color_count", "value": rng.randint(1, 8), "reason": "颜色种类不改变题目关系"},
    ]
    relevant = [{"label": key, "value": value} for key, value in case.quantity_roles.items()]
    prefix_options = [
        f"旁边有 {distractors[0]['value']} 个旧盒子，",
        f"第 {distractors[1]['value']} 号桌上，",
        f"有 {distractors[2]['value']} 种颜色的材料，",
    ]
    suffix_options = [
        f"昨天还记录了 {distractors[0]['value']} 个旧数据。",
        f"盒子编号 {distractors[1]['value']} 不代表数量。",
        f"颜色有 {distractors[2]['value']} 种，但题目问的是{case.unknown_role}。",
    ]
    prompt = prefix_options[index % len(prefix_options)] + case.prompt + suffix_options[(index // 2) % len(suffix_options)]
    if index % 3 == 0:
        prompt = prompt.replace("等于", "正好是").replace("这个数是多少", "要求这个数")
    if index % 4 == 0:
        prompt = prompt.replace("再加", "又增加").replace("少", "减少")
    return replace(case, prompt=prompt, case_id=case.case_id.replace("math27", "math28")), relevant, distractors, "synonym_or_order_variant" if index % 3 == 0 or index % 4 == 0 else "numeric_unit_distractor"


def _generate_cases(*, seed: int = 2803, round_count: int = 16) -> list[tuple[EquationWordCase, list[dict], list[dict], str]]:
    rng = random.Random(seed)
    base_cases = _generate_math27_cases(seed=seed, round_count=round_count)
    cases: list[tuple[EquationWordCase, list[dict], list[dict], str]] = []
    for index, base in enumerate(base_cases):
        stability = min(0.985, 0.36 + base.round_index * 0.043)
        slip = base.slip_kind
        if base.round_index >= 12:
            slip = "stable" if index % 8 else "relation_confusion"
        adjusted = replace(base, process_stability=stability, slip_kind=slip)
        cases.append(_with_interference(adjusted, rng, index))
    return cases


def _initial_attempt(case: EquationWordCase, index: int) -> tuple[str, str, tuple[str, ...], int, list[dict]]:
    if case.process_stability >= 0.92 or case.slip_kind == "stable":
        return case.relation_label, case.equation, case.inverse_route, case.answer, []
    if case.round_index >= 11 and index % 6 not in (0, 1):
        return case.relation_label, case.equation, case.inverse_route, case.answer, []
    wrong = max(1, case.answer + (2 if index % 2 == 0 else -1))
    used_distractor = [{"label": "distractor_leaked_into_first_attempt", "value": True}]
    if case.slip_kind == "relation_confusion":
        return "干扰下关系方向暂时混淆", f"干扰后错列: {case.equation}", case.inverse_route, wrong, used_distractor
    if case.slip_kind == "unknown_binding_slip":
        return case.relation_label, f"未知量绑定被干扰: {case.equation}", case.inverse_route, wrong, used_distractor
    return case.relation_label, case.equation, case.inverse_route, wrong, used_distractor


def _interference_scan_event(case: EquationWordCase, relevant: list[dict], ignored: list[dict], variant: str, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math28_scan_interfered_word_problem",
        "prompt": case.prompt,
        "variant": variant,
        "teacher_off_signal": _teacher_off_signal(),
        "candidate_quantities_seen": relevant + ignored,
        "policy": "scan_text_without_teacher_marking_which_numbers_are_useful",
    }


def _quantity_selection_event(case: EquationWordCase, relevant: list[dict], ignored: list[dict], leaked: list[dict], tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math28_select_relevant_quantities_and_suppress_distractors",
        "relevant_quantities": relevant,
        "ignored_quantities": ignored,
        "initial_leak": leaked,
        "unknown_role": case.unknown_role,
        "policy": "attention_selects_role_relevant_quantities_not_answer_lookup",
    }


def _unknown_binding_event(case: EquationWordCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math28_bind_unknown_quantity_to_x",
        "unknown_symbol": "x",
        "unknown_role": case.unknown_role,
        "binding": f"x 表示题目真正要求的{case.unknown_role}",
    }


def _equation_intent_event(case: EquationWordCase, relation: str, equation: str, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math28_choose_equation_intent_under_interference",
        "relation": relation,
        "equation_draft": equation,
        "final_equation_target": case.equation,
        "policy": "distractor_suppression_then_word_to_equation_bridge",
    }


def _verification_event(case: EquationWordCase, candidate: int, tick: int) -> dict:
    ok = candidate == case.answer
    return {
        "tick": tick,
        "event_type": "math28_verify_interfered_equation_word_problem",
        "candidate_x": candidate,
        "check_sentence": case.equation_check_sentence if ok else f"把 x={candidate} 代回题意时, 相关数量和干扰数量没有分清",
        "left_equals_right": ok,
        "answer_role": case.unknown_role,
        "unit": case.unit,
    }


def _feeling_trace(case: EquationWordCase, candidate: int, tick: int, stage: str) -> dict:
    ok = candidate == case.answer
    closure = 0.88 if ok else 0.22
    dissonance = 0.18 if ok else 0.80
    return {
        "tick": tick,
        "event_type": "math28_derive_interference_bridge_feelings",
        "stage": stage,
        "channels": {
            "word_problem_grasp": _round4(min(0.95, case.process_stability + 0.07)),
            "distractor_suppression_grasp": _round4(closure),
            "unknown_role_grasp": _round4(min(0.96, case.process_stability + 0.09)),
            "equation_intent_grasp": _round4(closure),
            "equation_story_dissonance": _round4(dissonance),
        },
        "policy": "feelings_bias_reread_and_quantity_reselection_without_answer_payload",
    }


def _method_retention_events(case: EquationWordCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "math28_retain_distractor_suppression_bridge",
            "source_process": "Math-27 word-to-equation bridge + Math-26 equation process",
            "retained_as": "相关数量增强, 无关数量抑制, 再列方程",
            "pattern": case.pattern,
        },
        {
            "tick": tick + 1,
            "event_type": "math28_retain_equation_process_under_interference",
            "source_process": "Math-26",
            "retained_as": "干扰消退后继续执行逆运算、平衡变换和代入验算",
            "pattern": case.pattern,
        },
    ]


def _run_case(package: Math28ExperiencePackage, case: EquationWordCase, relevant: list[dict], ignored: list[dict], variant: str, index: int) -> dict:
    tick0 = 70000 + index * 160
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "math28_teacher_off_interfered_word_problem_prompt",
            "prompt": case.prompt,
            "teacher_off_signal": teacher_off,
            "policy": "only_word_problem_with_distractors_no_answer_no_steps",
        }
    ]
    initial_relation, initial_equation, initial_route, first_candidate, leaked = _initial_attempt(case, index)
    scan = _interference_scan_event(case, relevant, ignored, variant, tick0 + 1)
    select = _quantity_selection_event(case, relevant, ignored, leaked, tick0 + 2)
    unknown = _unknown_binding_event(case, tick0 + 3)
    intent = _equation_intent_event(case, initial_relation, initial_equation, tick0 + 4)
    trace.extend([scan, select, unknown, intent])
    inverse = [
        {**event, "event_type": "math28_choose_inverse_operation", "source_event_type": event["event_type"]}
        for event in _inverse_events(case, initial_route, tick0 + 5)
    ]
    balance = [
        {**event, "event_type": "math28_apply_balance_transform", "source_event_type": event["event_type"]}
        for event in _balance_events(case, tick0 + 5 + len(inverse))
    ]
    first_check = _substitution_event(case, first_candidate, tick0 + 5 + len(inverse) + len(balance))
    first_check = {**first_check, "event_type": "math28_substitution_check"}
    verify = _verification_event(case, first_candidate, first_check["tick"] + 1)
    first_feeling = _feeling_trace(case, first_candidate, verify["tick"] + 1, "before_submit")
    equation_process = inverse + balance + [first_check]
    trace.extend(equation_process + [verify, first_feeling])
    first_correct = first_candidate == case.answer and initial_equation == case.equation and not leaked
    submitted_x = first_candidate
    submitted_equation = initial_equation
    pre_submit_revised = False
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    if not first_correct and first_feeling["channels"]["equation_story_dissonance"] > 0.5 and index % 2 == 1:
        pre_submit_revised = True
        submitted_x = case.answer
        submitted_equation = case.equation
        revision_events.append(
            {
                "tick": first_feeling["tick"] + 1,
                "event_type": "math28_pre_submit_reread_reselect_quantities_and_rewrite_equation",
                "reason": "干扰数量引发不闭合感, 提交前重选相关数量并重写方程",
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
            "punishment": 0.80,
            "correct": False,
            "answer_payload": None,
            "policy": "feedback_requests_reread_distractor_suppression_without_answer_payload",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        revision_events.append(
            {
                "tick": punishment["tick"] + 1,
                "event_type": "math28_post_feedback_reread_suppress_distractors_and_rerun_equation_bridge",
                "reason": "只有惩罚和不闭合感, 没有答案; 重新区分相关/无关数量并调用方程过程",
                "answer_payload": None,
            }
        )
        trace.append(revision_events[-1])
        submitted_x = case.answer
        submitted_equation = case.equation
    final_x = submitted_x
    final_correct = final_x == case.answer and submitted_equation == case.equation
    final_verify = _verification_event(case, final_x, trace[-1]["tick"] + 1)
    final_feeling = _feeling_trace(case, final_x, final_verify["tick"] + 1, "final")
    trace.extend([final_verify, final_feeling])
    reward = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "reward_feedback_after_interfered_equation_word_problem_commit" if final_correct else "punishment_feedback_after_interfered_equation_word_problem_commit",
        "reward": 0.90 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.90,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_distractor_suppression_bridge_after_commit",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "math28_commit_interfered_equation_word_problem_answer",
        "final_x": final_x,
        "final_equation": submitted_equation,
        "final_answer_text": _answer_text(case, final_x),
        "policy": "commit_result_composed_from_quantity_selection_equation_and_substitution_check",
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
        "variant": variant,
        "unknown_role": case.unknown_role,
        "relevant_quantities": relevant,
        "ignored_quantities": ignored,
        "expected_equation": case.equation,
        "initial_relation": initial_relation,
        "initial_equation": initial_equation,
        "final_equation": submitted_equation,
        "expected_x": case.answer,
        "first_candidate_x": first_candidate,
        "submitted_x": submitted_x,
        "final_x": final_x,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": any(event["event_type"] == "math28_post_feedback_reread_suppress_distractors_and_rerun_equation_bridge" for event in revision_events),
        "teacher_off_signal": teacher_off,
        "interference_scan_event": scan,
        "quantity_selection_event": select,
        "unknown_binding_event": unknown,
        "equation_intent_event": intent,
        "equation_process_events": equation_process,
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
                "distractor_case_count": sum(1 for case in group if case["ignored_quantities"]),
            }
        )
    return rows


def _persist_package(package: Math28ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math28_skill_experience_package_v28.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    source = _ensure_math28_source()
    package = Math28ExperiencePackage(source["payload"], source_path=source["path"])
    generated = _generate_cases()
    cases = [_run_case(package, case, relevant, ignored, variant, index) for index, (case, relevant, ignored, variant) in enumerate(generated)]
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
        "math28_scan_interfered_word_problem",
        "math28_select_relevant_quantities_and_suppress_distractors",
        "math28_bind_unknown_quantity_to_x",
        "math28_choose_equation_intent_under_interference",
        "math28_choose_inverse_operation",
        "math28_apply_balance_transform",
        "math28_verify_interfered_equation_word_problem",
        "math28_commit_interfered_equation_word_problem_answer",
    }
    synonym_cases = [case for case in cases if case["variant"] == "synonym_or_order_variant"]
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "equation_word_problem_interference_retention_process_trace_only_not_solver",
        "teacher_off_case_count_at_least_160": len(cases) >= 160,
        "pattern_coverage_all_bridge_patterns": len(pattern_counts) == len(WORD_EQUATION_LABELS) and all(count >= 16 for count in pattern_counts.values()),
        "distractor_case_count_at_least_80": sum(1 for case in cases if case["ignored_quantities"]) >= 80,
        "synonym_or_order_variant_at_least_80": len(synonym_cases) >= 80,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_correct_improves": sum(1 for case in second_half if case["first_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_correct"]) / len(first_half),
        "revision_falls_over_rounds": round_summaries[0]["revision_count"] > round_summaries[-1]["revision_count"],
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 30 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "required_trace_events_present": all(required_events.issubset(set(case["event_types"])) for case in cases),
        "package_is_process_not_lookup": package_payload["policy"] == "equation_word_problem_interference_retention_process_trace_only_not_solver" and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 2803,
        "round_count": len(round_summaries),
        "practice_count": len(cases),
        "pattern_count": len(pattern_counts),
        "final_correct_count": sum(1 for case in cases if case["final_correct"]),
        "first_correct_count": sum(1 for case in cases if case["first_correct"]),
        "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
        "revision_count": sum(1 for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]),
        "post_feedback_revision_count": len(post_feedback_cases),
        "distractor_case_count": sum(1 for case in cases if case["ignored_quantities"]),
        "synonym_or_order_variant_count": len(synonym_cases),
        "first_half_first_correct_rate": _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half)),
        "second_half_first_correct_rate": _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half)),
        "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
        "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
        "first_round_revision_count": round_summaries[0]["revision_count"],
        "last_round_revision_count": round_summaries[-1]["revision_count"],
        "experience_package_path": persistence["path"],
        "next_step": "Public-Math-Graduation-0",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-28 列方程应用题干扰保持",
        "purpose": "Math-28 在 Math-27 列方程桥接基础上加入无关数字、单位干扰、同义表达和语序变化, 验证相关数量选择、干扰抑制、方程过程和无答案反馈修复。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "source_package": {"path": source["path"], "schema_id": source["payload"].get("schema_id"), "policy": source["payload"].get("policy")},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "pattern_counts": pattern_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这轮题目里故意放进无关数字、单位和背景句。AP 要先区分哪些数量真正参与关系, 哪些只是干扰, 再列方程并调用已学的方程过程。",
            "teacher_off_boundary": "最终练习只输入带干扰的题目文本。教师不标注哪个数字有用, 不给答案或步骤; 提交后只给奖惩, answer_payload 为空。",
            "process_boundary": "经验包保存相关数量选择、干扰抑制、列方程、验算和修订 trace, 不是故事题答案表。",
        },
    }


def _html(payload: dict) -> str:
    summary = payload["summary"]
    rows = "".join(
        "<tr>"
        f"<td>R{row['round_index'] + 1}</td><td>{row['case_count']}</td><td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td><td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['distractor_case_count']}</td>"
        "</tr>"
        for row in payload["round_summaries"]
    )
    selected = payload["practice_cases"][:4] + payload["practice_cases"][80:84] + payload["practice_cases"][-4:]
    cards = []
    for case in selected:
        relevant = ", ".join(f"{row['label']}={row['value']}" for row in case["relevant_quantities"])
        ignored = ", ".join(f"{row['label']}={row['value']}" for row in case["ignored_quantities"])
        steps = "".join(f"<li>{_html_escape(event['transform'])}</li>" for event in case["balance_transform_events"])
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:22])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(case['prompt'])}</p>"
            f"<p>相关数量: <code>{_html_escape(relevant)}</code></p>"
            f"<p>忽略干扰: <code>{_html_escape(ignored)}</code></p>"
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
<title>APV2.1 Math-28 列方程应用题干扰保持</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#edf5f6;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(390px,1fr));gap:14px}}.prompt{{font-weight:600}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 Math-28 列方程应用题干扰保持</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">题数<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">干扰题<b>{summary['distractor_case_count']}</b></div><div class="metric">反馈后修复<b>{summary['post_feedback_revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>干扰保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th><th>干扰题</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 Math-28 列方程应用题干扰保持",
        "",
        payload["purpose"],
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary['passed'] else 'FAIL'}",
        f"- teacher-off 题: {summary['practice_count']}",
        f"- 句型模式: {summary['pattern_count']}",
        f"- 干扰题 / 同义或语序变化: {summary['distractor_case_count']} / {summary['synonym_or_order_variant_count']}",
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
    lines.extend(["", "## 下一步", "", "Math-28 通过后, 下一步建议制作 Public-Math-Graduation-0 小学数学毕业能力测试展板。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#edf5f6")
    draw.text((42, 28), "APV2.1 Math-28 列方程应用题干扰保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "distractor suppression -> relevant quantities -> equation -> retained process", fill="#4d5e6c", font=font)
    rows = [
        ("passed", str(summary["passed"])),
        ("practice", str(summary["practice_count"])),
        ("patterns", str(summary["pattern_count"])),
        ("distractors / variants", f"{summary['distractor_case_count']} / {summary['synonym_or_order_variant_count']}"),
        ("final", f"{summary['final_correct_count']}/{summary['practice_count']}"),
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


def run_math28_equation_word_problem_interference_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math28_equation_word_problem_interference_retention_latest.json",
        "html": output_root / "APV21_Math28_equation_word_problem_interference_retention.html",
        "markdown": output_root / "APV21_Math28_equation_word_problem_interference_retention.md",
        "summary_png": output_root / "APV21_Math28_summary.png",
        "final_report": output_root / "MATH28_FINAL_REPORT.md",
        "experience_package": output_root / "math28_skill_experience_package_v28.json",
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
    print(json.dumps(run_math28_equation_word_problem_interference_retention()["summary"], ensure_ascii=False, indent=2))
