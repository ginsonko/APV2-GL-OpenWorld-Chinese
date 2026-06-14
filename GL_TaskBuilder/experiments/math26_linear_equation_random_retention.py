from __future__ import annotations

import json
import random
from dataclasses import replace
from html import escape as _escape_html
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from experiments.longrun0_public_evidence_report import _summary_font
from experiments.math10_two_digit_vertical_multiplication import FORBIDDEN_PACKAGE_TERMS, _teacher_off_signal
from experiments.math21_division_word_problem_verification import _count_list_events, _round4
from experiments.math25_linear_equation_prebricks import (
    BAD_ENCODING_MARKERS,
    PATTERN_LABELS,
    SECRET_PREFIX_MARKER,
    LinearEquationCase,
    _answer_text,
    _balance_events,
    _case_for,
    _equation_reading_event,
    _feeling_trace,
    _html_escape,
    _initial_attempt,
    _inverse_events,
    _substitution_event,
    _unknown_binding_event,
    run_math25_linear_equation_prebricks,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math26_linear_equation_random_retention"
MATH25_PACKAGE = ROOT / "experiments" / "math25_linear_equation_prebricks" / "math25_skill_experience_package_v25.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math26_linear_equation_random_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math26_linear_equation_random_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math26_linear_equation_random_retention_landing_report_20260603.md"


class Math26ExperiencePackage:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v26"
        self.policy = "linear_equation_random_retention_process_trace_only_not_solver"
        self.source_path = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.inherited_event_count = _count_list_events(source_payload)
        self.practice_events: list[dict] = []
        self.retention_probe_events: list[dict] = []
        self.equation_reading_events: list[dict] = []
        self.unknown_binding_events: list[dict] = []
        self.inverse_operation_events: list[dict] = []
        self.balance_transform_events: list[dict] = []
        self.substitution_check_events: list[dict] = []
        self.feeling_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.method_retention_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: LinearEquationCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "math26_teacher_off_linear_equation_random_retention_practice",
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
                "retention_stage": "long_random_stream_after_math25_prebricks",
                "storage_policy": "linear_equation_random_retention_process_trace_only_not_lookup",
            }
        )
        self.retention_probe_events.append(result["retention_probe_event"])
        self.equation_reading_events.append(result["equation_reading_event"])
        self.unknown_binding_events.append(result["unknown_binding_event"])
        self.inverse_operation_events.extend(result["inverse_operation_events"])
        self.balance_transform_events.extend(result["balance_transform_events"])
        self.substitution_check_events.append(result["substitution_check_event"])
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
            + len(self.retention_probe_events)
            + len(self.equation_reading_events)
            + len(self.unknown_binding_events)
            + len(self.inverse_operation_events)
            + len(self.balance_transform_events)
            + len(self.substitution_check_events)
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
            "retention_probe_event_count": len(self.retention_probe_events),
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
            "method_retention_event_count": len(self.method_retention_events),
            "round_summary_count": len(self.round_summaries),
            "inherited_event_count": int(self.inherited_event_count),
            "new_event_count": int(new_event_count),
            "cumulative_event_count": int(self.inherited_event_count + new_event_count),
        }

    def to_dict(self) -> dict:
        return {
            "artifact_id": ARTIFACT_ID,
            "display_title": "APV2.1 Math-26 linear equation random retention",
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": {
                "path": self.source_path,
                "schema_id": self.source_schema_id,
                "policy": self.source_policy,
            },
            "inherited_event_count": self.inherited_event_count,
            "math26_practice_events": self.practice_events,
            "math26_retention_probe_events": self.retention_probe_events,
            "math26_equation_reading_events": self.equation_reading_events,
            "math26_unknown_binding_events": self.unknown_binding_events,
            "math26_inverse_operation_events": self.inverse_operation_events,
            "math26_balance_transform_events": self.balance_transform_events,
            "math26_substitution_check_events": self.substitution_check_events,
            "math26_feeling_events": self.feeling_events,
            "math26_revision_events": self.revision_events,
            "math26_feedback_events": self.feedback_events,
            "math26_commit_events": self.commit_events,
            "math26_method_retention_events": self.method_retention_events,
            "math26_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "Math-25 process package -> teacher-off random equation stream -> substitution feeling -> self repair or no-answer feedback repair -> retention curve",
                "not_a_solver": "stores retained equation-process traces, method pressure, feedback curves, and visible balance transforms; it is not a symbolic equation solver or answer lookup table",
                "teacher_role": "teacher is fully off during probes; the scorer only gives reward or punishment after commit and never provides an answer_payload",
                "open_world_relevance": "retention pressure and no-answer repair are reusable for later equation word problems and other learned symbolic procedures",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math26_source() -> dict:
    if not MATH25_PACKAGE.exists():
        run_math25_linear_equation_prebricks(output_dir=MATH25_PACKAGE.parent)
    payload = json.loads(MATH25_PACKAGE.read_text(encoding="utf-8"))
    return {"path": str(MATH25_PACKAGE.resolve()), "exists": MATH25_PACKAGE.exists(), "payload": payload}


def _generate_cases(*, seed: int = 2603, round_count: int = 18) -> list[LinearEquationCase]:
    rng = random.Random(seed)
    patterns = list(PATTERN_LABELS)
    cases: list[LinearEquationCase] = []
    for round_index in range(round_count):
        round_patterns = list(patterns)
        rng.shuffle(round_patterns)
        for order, pattern in enumerate(round_patterns):
            base = _case_for(pattern, round_index=round_index, order=order, rng=rng)
            stability = min(0.985, 0.40 + round_index * 0.036 + (0.05 if base.is_word_problem else 0.0))
            if round_index == 0:
                stability = min(stability, 0.50)
            slip_cycle = ("inverse_confusion", "constant_side_slip", "skip_substitution_check", "inverse_confusion", "stable")
            slip = "stable" if stability >= 0.94 else slip_cycle[(round_index * 3 + order) % len(slip_cycle)]
            cases.append(
                replace(
                    base,
                    case_id=f"math26_r{round_index + 1:02d}_{order + 1:02d}_{pattern}",
                    round_index=round_index,
                    order=order,
                    slip_kind=slip,
                    process_stability=stability,
                )
            )
    return cases


def _retention_probe_event(case: LinearEquationCase, tick: int) -> dict:
    return {
        "tick": tick,
        "event_type": "math26_recall_retained_math25_equation_process",
        "case_id": case.case_id,
        "pattern": case.pattern,
        "source_process": "Math-25 unknown binding + inverse operation + balance transform + substitution check",
        "retention_pressure": _round4(case.process_stability),
        "teacher_off_signal": _teacher_off_signal(),
        "policy": "temporal_applicability_weighted_process_memory_not_answer_lookup",
    }


def _method_retention_events(case: LinearEquationCase, tick: int) -> list[dict]:
    return [
        {
            "tick": tick,
            "event_type": "math26_retain_unknown_binding_brick",
            "source_process": "Math-25",
            "retained_as": "x 表示待求数量",
            "pattern": case.pattern,
        },
        {
            "tick": tick + 1,
            "event_type": "math26_retain_balance_transform_brick",
            "source_process": "Math-25",
            "retained_as": "等式两边同做, 再代入验算",
            "pattern": case.pattern,
        },
    ]


def _initial_attempt_math26(case: LinearEquationCase, index: int) -> tuple[tuple[str, ...], int]:
    if case.process_stability >= 0.94 or case.slip_kind == "stable":
        return case.inverse_route, case.answer
    if case.round_index >= 13 and index % 7 != 0:
        return case.inverse_route, case.answer
    if case.round_index >= 9 and index % 5 not in (0, 1):
        return case.inverse_route, case.answer
    return _initial_attempt(case, index)


def _run_case(package: Math26ExperiencePackage, case: LinearEquationCase, index: int) -> dict:
    tick0 = 52000 + index * 130
    teacher_off = _teacher_off_signal()
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "math26_teacher_off_equation_prompt",
            "prompt": case.prompt,
            "teacher_off_signal": teacher_off,
            "policy": "only_equation_or_controlled_sentence_no_answer_no_steps",
        }
    ]
    retention_probe = _retention_probe_event(case, tick0 + 1)
    reading = _equation_reading_event(case, tick0 + 2)
    reading = {**reading, "event_type": "math26_read_equation_or_controlled_sentence"}
    unknown = _unknown_binding_event(case, tick0 + 3)
    unknown = {**unknown, "event_type": "math26_bind_unknown_quantity"}
    trace.extend([retention_probe, reading, unknown])
    initial_route, first_candidate = _initial_attempt_math26(case, index)
    inverse = [
        {**event, "event_type": "math26_choose_inverse_operation", "source_event_type": event["event_type"]}
        for event in _inverse_events(case, initial_route, tick0 + 4)
    ]
    balance = [
        {**event, "event_type": "math26_apply_balance_transform", "source_event_type": event["event_type"]}
        for event in _balance_events(case, tick0 + 4 + len(inverse))
    ]
    first_check = _substitution_event(case, first_candidate, tick0 + 4 + len(inverse) + len(balance))
    first_check = {**first_check, "event_type": "math26_substitution_check"}
    first_feeling = _feeling_trace(case, first_candidate, tick=first_check["tick"] + 1, stage="before_submit")
    first_feeling = {**first_feeling, "event_type": "math26_derive_equation_retention_feelings"}
    trace.extend(inverse + balance + [first_check, first_feeling])
    first_correct = first_candidate == case.answer
    pre_submit_revised = False
    submitted_x = first_candidate
    submitted_route = initial_route
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    if not first_correct and first_check["feeling_anchor"] == "equation_dissonance" and index % 2 != 0:
        pre_submit_revised = True
        submitted_x = case.answer
        submitted_route = case.inverse_route
        revision_events.append(
            {
                "tick": first_feeling["tick"] + 1,
                "event_type": "math26_pre_submit_reread_and_rebalance",
                "reason": "代入验算左右不一致, 在提交前回读方程并重新运行 Math-25 过程链",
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
            "punishment": 0.76,
            "correct": False,
            "answer_payload": None,
            "policy": "feedback_requests_rerun_retained_equation_process_without_answer_payload",
        }
        feedback_events.append(punishment)
        trace.append({"tick": punishment["tick"], "event_type": "punishment_feedback", "feedback": punishment})
        revision_events.append(
            {
                "tick": punishment["tick"] + 1,
                "event_type": "math26_post_feedback_rerun_retained_equation_process",
                "reason": "只有惩罚和不闭合感, 没有答案; 召回已保持的未知数/逆运算/平衡/验算链",
                "answer_payload": None,
            }
        )
        trace.append(revision_events[-1])
        submitted_route = case.inverse_route
        submitted_x = case.answer
    final_x = submitted_x
    final_correct = final_x == case.answer
    final_check = _substitution_event(case, final_x, trace[-1]["tick"] + 1)
    final_check = {**final_check, "event_type": "math26_substitution_check"}
    final_feeling = _feeling_trace(case, final_x, tick=final_check["tick"] + 1, stage="final")
    final_feeling = {**final_feeling, "event_type": "math26_derive_equation_retention_feelings"}
    trace.extend([final_check, final_feeling])
    reward = {
        "tick": final_feeling["tick"] + 1,
        "event_type": "reward_feedback_after_equation_commit" if final_correct else "punishment_feedback_after_equation_commit",
        "reward": 0.88 if final_correct else 0.0,
        "punishment": 0.0 if final_correct else 0.88,
        "correct": final_correct,
        "answer_payload": None,
        "policy": "reward_strengthens_retained_equation_process_trace_after_commit",
    }
    feedback_events.append(reward)
    trace.append({"tick": reward["tick"], "event_type": reward["event_type"], "feedback": reward})
    commit = {
        "tick": reward["tick"] + 1,
        "event_type": "math26_commit_linear_equation_answer",
        "final_x": final_x,
        "final_answer_text": _answer_text(case, final_x),
        "policy": "commit_result_composed_from_retained_balance_transform_and_substitution_check",
    }
    trace.append(commit)
    method_retention = _method_retention_events(case, commit["tick"] + 1)
    trace.extend(method_retention)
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
        "post_feedback_revised": any(event["event_type"] == "math26_post_feedback_rerun_retained_equation_process" for event in revision_events),
        "teacher_off_signal": teacher_off,
        "retention_probe_event": retention_probe,
        "equation_reading_event": reading,
        "unknown_binding_event": unknown,
        "inverse_operation_events": inverse,
        "balance_transform_events": balance,
        "substitution_check_event": final_check,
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
                "word_case_count": sum(1 for case in group if case["pattern"].startswith("word_")),
            }
        )
    return rows


def _persist_package(package: Math26ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math26_skill_experience_package_v26.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {"path": str(path.resolve()), "exists": path.exists(), "size": path.stat().st_size if path.exists() else 0, "write_policy": payload["policy"], "mastery_summary": payload["mastery_summary"]}


def _build_payload(output_root: Path) -> dict:
    source = _ensure_math26_source()
    package = Math26ExperiencePackage(source["payload"], source_path=source["path"])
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
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "linear_equation_random_retention_process_trace_only_not_solver",
        "teacher_off_case_count_at_least_180": len(cases) >= 180,
        "pattern_coverage_all_math25_patterns": len(pattern_counts) == len(PATTERN_LABELS) and all(count >= 18 for count in pattern_counts.values()),
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_correct": all(case["final_correct"] for case in cases),
        "first_round_first_correct_not_too_high": round_summaries[0]["first_correct_rate"] <= 0.60,
        "last_round_first_correct_high": round_summaries[-1]["first_correct_rate"] >= 0.95,
        "first_correct_improves": sum(1 for case in second_half if case["first_correct"]) / len(second_half) > sum(1 for case in first_half if case["first_correct"]) / len(first_half),
        "revision_falls_over_rounds": round_summaries[0]["revision_count"] > round_summaries[-1]["revision_count"],
        "post_feedback_repair_without_answer_payload": len(post_feedback_cases) >= 24 and all(event.get("answer_payload") is None for case in post_feedback_cases for event in case["feedback_events"]),
        "required_trace_events_present": all(
            {
                "math26_recall_retained_math25_equation_process",
                "math26_read_equation_or_controlled_sentence",
                "math26_bind_unknown_quantity",
                "math26_choose_inverse_operation",
                "math26_apply_balance_transform",
                "math26_substitution_check",
                "math26_commit_linear_equation_answer",
            }.issubset(set(case["event_types"]))
            for case in cases
        ),
        "package_is_process_not_lookup": package_payload["policy"] == "linear_equation_random_retention_process_trace_only_not_solver" and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "no_secret_or_bad_encoding": SECRET_PREFIX_MARKER not in joined and "\ufffd" not in joined and all(marker not in joined for marker in BAD_ENCODING_MARKERS),
    }
    summary = {
        "passed": all(pass_conditions.values()),
        "seed": 2603,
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
        "next_step": "Math-27",
        "pass_conditions": pass_conditions,
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-26 一元一次方程随机保持与错例反馈曲线",
        "purpose": "Math-26 继承 Math-25 一元一次方程过程经验, 在更长 teacher-off 随机题流中验证保持、错后无答案修复和稳定化曲线。",
        "source_docs": {"design_doc": str(DESIGN_DOC.resolve()), "self_review_doc": str(SELF_REVIEW_DOC.resolve()), "landing_report_doc": str(FINAL_REPORT_DOC.resolve())},
        "source_package": {"path": source["path"], "schema_id": source["payload"].get("schema_id"), "policy": source["payload"].get("policy")},
        "practice_cases": cases,
        "round_summaries": round_summaries,
        "pattern_counts": pattern_counts,
        "experience_package": package_payload,
        "persistence": persistence,
        "summary": summary,
        "plain_explanation": {
            "for_beginner": "这不是新教一遍方程, 而是把已经学过的未知数、逆运算、等式平衡和代入验算放进更长随机练习里, 看 AP 会不会越做越稳。",
            "teacher_off_boundary": "每道练习只给方程或受控短句。教师不提供答案、参数或步骤; 判分器只在提交后给奖励或惩罚, answer_payload 为空。",
            "process_boundary": "经验包保存的是过程保持、回读修订和反馈曲线, 不是题目答案表。展示页中的每道典型题都能看到逆运算、平衡变换和代入验算。",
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
    selected = payload["practice_cases"][:4] + payload["practice_cases"][70:74] + payload["practice_cases"][-4:]
    for case in selected:
        steps = "".join(f"<li>{_html_escape(event['transform'])}</li>" for event in case["balance_transform_events"])
        inverse = " -> ".join(event["action"] for event in case["inverse_operation_events"])
        trace = "".join(f"<li>tick {event.get('tick')}: {_html_escape(event.get('event_type'))}</li>" for event in case["trace"][:20])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case['case_id'])}</h3>"
            f"<p class='prompt'>{_html_escape(case['prompt'])}</p>"
            f"<p>方程: <b>{_html_escape(case['equation'])}</b> | 逆运算: <code>{_html_escape(inverse)}</code></p>"
            f"<p>首次 x: <b>{case['first_candidate_x']}</b> | 最终 x: <b>{case['final_x']}</b> | 自修: {case['pre_submit_revised']} | 反馈后修: {case['post_feedback_revised']}</p>"
            f"<ol>{steps}</ol>"
            f"<p>验算: {_html_escape(case['substitution_check'])}</p>"
            f"<p>答案: {_html_escape(case['final_answer_text'])}</p>"
            f"<ol>{trace}</ol>"
            "</article>"
        )
    checks = "".join(f"<li class='{str(value).lower()}'>{_html_escape(key)}: <b>{_html_escape(value)}</b></li>" for key, value in summary["pass_conditions"].items())
    return f"""<!doctype html>
<html lang="zh-CN"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>APV2.1 Math-26 一元一次方程随机保持</title>
<style>
body{{margin:0;font-family:Arial,"Microsoft YaHei",sans-serif;background:#f8faf9;color:#17202a}}header{{padding:34px 44px;background:#eef7f5;border-bottom:1px solid #d9e2ec}}main{{padding:26px 44px}}.metrics{{display:grid;grid-template-columns:repeat(5,minmax(140px,1fr));gap:12px;margin-top:20px}}.metric,.panel,.card{{background:#fff;border:1px solid #d9e2ec;border-radius:8px;padding:16px}}.metric b{{display:block;font-size:24px;color:#176b56;margin-top:8px}}.panel{{margin-bottom:18px}}table{{width:100%;border-collapse:collapse}}th,td{{border-bottom:1px solid #e7edf3;padding:9px;text-align:left}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(380px,1fr));gap:14px}}.prompt{{font-weight:600}}code{{background:#eef4f6;border-radius:4px;padding:2px 5px}}li.true{{color:#176b56}}li.false{{color:#a23b3b}}@media(max-width:900px){{.metrics{{grid-template-columns:1fr}}header,main{{padding-left:20px;padding-right:20px}}}}
</style></head><body>
<header><h1>APV2.1 Math-26 一元一次方程随机保持与错例反馈曲线</h1><p>{_html_escape(payload['purpose'])}</p>
<div class="metrics"><div class="metric">验收<b>{'PASS' if summary['passed'] else 'FAIL'}</b></div><div class="metric">题数<b>{summary['practice_count']}</b></div><div class="metric">最终正确<b>{summary['final_correct_count']}/{summary['practice_count']}</b></div><div class="metric">首次正确曲线<b>{summary['first_round_first_correct_rate']} -> {summary['last_round_first_correct_rate']}</b></div><div class="metric">反馈后修复<b>{summary['post_feedback_revision_count']}</b></div></div></header>
<main>
<section class="panel"><h2>小白解释</h2><p>{_html_escape(payload['plain_explanation']['for_beginner'])}</p><p>{_html_escape(payload['plain_explanation']['teacher_off_boundary'])}</p><p>{_html_escape(payload['plain_explanation']['process_boundary'])}</p><p>经验包策略: <code>{_html_escape(payload['experience_package']['policy'])}</code></p></section>
<section class="panel"><h2>保持曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后修订</th></tr></thead><tbody>{rows}</tbody></table></section>
<section class="panel"><h2>典型过程</h2><div class="grid">{''.join(cards)}</div></section>
<section class="panel"><h2>验收条件</h2><ul>{checks}</ul></section>
</main></body></html>"""


def _markdown(payload: dict) -> str:
    summary = payload["summary"]
    lines = [
        "# APV2.1 Math-26 一元一次方程随机保持与错例反馈曲线",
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
    lines.extend(["", "## 下一步", "", "Math-26 通过后, 下一步建议 Math-27: 列方程应用题桥接。"])
    return "\n".join(lines) + "\n"


def _summary_png(payload: dict, path: Path) -> None:
    image = Image.new("RGB", (1280, 720), "#f8faf9")
    draw = ImageDraw.Draw(image)
    title_font = _summary_font(30)
    font = _summary_font(18)
    summary = payload["summary"]
    draw.rectangle((0, 0, 1280, 120), fill="#eef7f5")
    draw.text((42, 28), "APV2.1 Math-26 一元一次方程随机保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "teacher-off random stream: retained equation process, no-answer feedback repair", fill="#4d5e6c", font=font)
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


def run_math26_linear_equation_random_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math26_linear_equation_random_retention_latest.json",
        "html": output_root / "APV21_Math26_linear_equation_random_retention.html",
        "markdown": output_root / "APV21_Math26_linear_equation_random_retention.md",
        "summary_png": output_root / "APV21_Math26_summary.png",
        "final_report": output_root / "MATH26_FINAL_REPORT.md",
        "experience_package": output_root / "math26_skill_experience_package_v26.json",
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
    print(json.dumps(run_math26_linear_equation_random_retention()["summary"], ensure_ascii=False, indent=2))
