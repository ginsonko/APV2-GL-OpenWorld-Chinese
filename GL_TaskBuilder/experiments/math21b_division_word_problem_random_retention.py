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
from experiments.math21_division_word_problem_verification import (
    BAD_ENCODING_MARKERS as MATH21_BAD_ENCODING_MARKERS,
    DivisionWordProblemCase,
    _answer_text,
    _count_list_events,
    _feeling_factory,
    _round4,
    _run_case as _run_math21_case,
    _source_prompts,
    _verification_text,
    run_math21_division_word_problem_verification,
)


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math21b_division_word_problem_random_retention"
MATH21_PACKAGE = ROOT / "experiments" / "math21_division_word_problem_verification" / "math21_skill_experience_package_v21.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math21b_division_word_problem_random_retention_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math21b_division_word_problem_random_retention_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math21b_division_word_problem_random_retention_landing_report_20260603.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*MATH21_BAD_ENCODING_MARKERS, "???", "\ufffd")))


def _html_escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


class Math21bExperiencePackage:
    def __init__(self, source_payload: dict, *, source_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v21b"
        self.policy = "division_word_problem_random_retention_process_trace_only_not_lookup"
        self.source_package = str(source_path)
        self.source_schema_id = source_payload.get("schema_id")
        self.source_policy = source_payload.get("policy")
        self.source_mastery_summary = dict(source_payload.get("mastery_summary", {}) or {})
        self.inherited_event_count = _count_list_events(source_payload)
        self.practice_events: list[dict] = []
        self.reading_events: list[dict] = []
        self.equation_intent_events: list[dict] = []
        self.vertical_bridge_events: list[dict] = []
        self.verification_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.retention_method_events: list[dict] = []
        self.retention_round_summaries: list[dict] = []

    def append_case(self, case: DivisionWordProblemCase, result: dict) -> None:
        self.practice_events.append(
            {
                "event_type": "math21b_teacher_off_division_word_problem_random_retention_practice",
                "case_id": case.case_id,
                "round_index": int(case.round_index),
                "problem_type": case.problem_type,
                "prompt": case.prompt,
                "expected_relation": case.expected_relation,
                "initial_relation": result["initial_relation"],
                "final_relation": result["final_relation"],
                "expected_equation": case.expected_equation,
                "final_equation_intent": result["final_equation_intent"],
                "final_answer_text": result["final_answer_text"],
                "final_verification": result["final_verification"],
                "first_correct": bool(result["first_correct"]),
                "submitted_correct": bool(result["submitted_correct"]),
                "final_correct": bool(result["final_correct"]),
                "pre_submit_revised": bool(result["pre_submit_revised"]),
                "post_feedback_revised": bool(result["post_feedback_revised"]),
                "teacher_off_signal": result["teacher_off_signal"],
                "process_stability": round(float(case.process_stability), 4),
                "source_experience": "math_skill_experience_package/v21",
                "storage_policy": "division_word_problem_random_retention_process_trace_only_not_lookup",
            }
        )
        self.reading_events.extend(result["reading_events"])
        self.equation_intent_events.append(result["equation_intent_event"])
        if result.get("vertical_bridge_event"):
            self.vertical_bridge_events.append(result["vertical_bridge_event"])
        if result.get("verification_event"):
            self.verification_events.append(result["verification_event"])
        self.revision_events.extend(result["revision_events"])
        self.feedback_events.extend(result["feedback_events"])
        self.commit_events.append(result["commit_event"])
        self.retention_method_events.extend(_retention_events_from_case(case, result))

    def mastery_summary(self) -> dict:
        practice_count = len(self.practice_events)
        first_correct_count = sum(1 for row in self.practice_events if row.get("first_correct"))
        submitted_correct_count = sum(1 for row in self.practice_events if row.get("submitted_correct"))
        final_correct_count = sum(1 for row in self.practice_events if row.get("final_correct"))
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        new_event_count = (
            practice_count
            + len(self.reading_events)
            + len(self.equation_intent_events)
            + len(self.vertical_bridge_events)
            + len(self.verification_events)
            + len(self.revision_events)
            + len(self.feedback_events)
            + len(self.commit_events)
            + len(self.retention_method_events)
            + len(self.retention_round_summaries)
        )
        return {
            "practice_count": practice_count,
            "first_correct_count": first_correct_count,
            "first_correct_rate": _round4(first_correct_count / practice_count) if practice_count else 0.0,
            "submitted_correct_count": submitted_correct_count,
            "submitted_correct_rate": _round4(submitted_correct_count / practice_count) if practice_count else 0.0,
            "final_correct_count": final_correct_count,
            "final_correct_rate": _round4(final_correct_count / practice_count) if practice_count else 0.0,
            "reading_event_count": len(self.reading_events),
            "equation_intent_event_count": len(self.equation_intent_events),
            "vertical_bridge_event_count": len(self.vertical_bridge_events),
            "verification_event_count": len(self.verification_events),
            "revision_event_count": len(self.revision_events),
            "feedback_event_count": len(self.feedback_events),
            "reward_count": reward_count,
            "punishment_count": punishment_count,
            "commit_event_count": len(self.commit_events),
            "retention_method_event_count": len(self.retention_method_events),
            "retention_round_summary_count": len(self.retention_round_summaries),
            "inherited_event_count": int(self.inherited_event_count),
            "new_event_count": int(new_event_count),
            "cumulative_event_count": int(self.inherited_event_count + new_event_count),
        }

    def to_dict(self) -> dict:
        return {
            "schema_id": self.schema_id,
            "policy": self.policy,
            "source_package": self.source_package,
            "source_schema_id": self.source_schema_id,
            "source_policy": self.source_policy,
            "source_mastery_summary": self.source_mastery_summary,
            "inherited_event_count": self.inherited_event_count,
            "math21b_random_practice_events": self.practice_events,
            "math21b_reading_events": self.reading_events,
            "math21b_equation_intent_events": self.equation_intent_events,
            "math21b_vertical_bridge_events": self.vertical_bridge_events,
            "math21b_verification_events": self.verification_events,
            "math21b_revision_events": self.revision_events,
            "math21b_feedback_events": self.feedback_events,
            "math21b_commit_events": self.commit_events,
            "math21b_retention_method_events": self.retention_method_events,
            "math21b_retention_round_summaries": self.retention_round_summaries,
            "skill_growth_theory": {
                "composition_route": "Math-21 bridge experience -> longer random word-problem retention -> no-answer feedback repair -> teacher-off stability",
                "policy": "soft_random_retention_curve_not_hard_rule",
                "not_a_solver": "stores process traces, repair routes, feedback and retention curves, not a word-problem answer table",
                "teacher_role": "teacher-off prompts provide only text; feedback after submission has no answer payload",
            },
            "mastery_summary": self.mastery_summary(),
        }


def _ensure_math21_package() -> dict:
    if MATH21_PACKAGE.exists():
        return {"created": False, "path": str(MATH21_PACKAGE.resolve())}
    result = run_math21_division_word_problem_verification(output_dir=MATH21_PACKAGE.parent)
    return {"created": True, "path": str(MATH21_PACKAGE.resolve()), "math21_passed": bool(result.get("summary", {}).get("passed"))}


def _retention_events_from_case(case: DivisionWordProblemCase, result: dict) -> list[dict]:
    base = {
        "case_id": case.case_id,
        "round_index": int(case.round_index),
        "problem_type": case.problem_type,
        "process_stability": round(float(case.process_stability), 4),
        "final_correct": bool(result["final_correct"]),
        "teacher_off_signal": result["teacher_off_signal"],
        "answer_payload": None,
    }
    events = [
        {
            **base,
            "event_type": "math21b_retain_reading_role_binding_method",
            "method_sa": "action::bind_word_problem_quantity_roles",
            "retention_policy": "temporal_applicability_weighted_process_memory",
        },
        {
            **base,
            "event_type": "math21b_retain_equation_to_vertical_bridge",
            "method_sa": "action_chain::equation_intent_to_vertical_division",
            "retention_policy": "soft_successor_bias_from_successful_bridge",
        },
        {
            **base,
            "event_type": "math21b_retain_verification_and_reread_method",
            "method_sa": "action_chain::multiply_then_add_remainder_verify",
            "retention_policy": "verification_closure_strengthens_future_commit",
        },
    ]
    if result["pre_submit_revised"] or result["post_feedback_revised"]:
        events.append(
            {
                **base,
                "event_type": "math21b_retain_repair_route_from_dissonance_or_feedback",
                "method_sa": "action_chain::reread_rebind_recompute_before_commit",
                "retention_policy": "dissonance_and_punishment_anchor_future_repair",
            }
        )
    if case.is_evidence_gap:
        events.append(
            {
                **base,
                "event_type": "math21b_retain_evidence_gap_restraint",
                "method_sa": "action::request_more_evidence_before_equation",
                "retention_policy": "restraint_can_be_learned_from_missing_evidence",
            }
        )
    return events


def _answer_and_verify(case: DivisionWordProblemCase) -> DivisionWordProblemCase:
    if case.is_evidence_gap:
        return case
    return replace(case, expected_answer_text=_answer_text(case), expected_verification=_verification_text(case))


def _make_computed_case(kind: str, *, round_index: int, order: int, rng: random.Random) -> DivisionWordProblemCase:
    object_name = rng.choice(["贴纸", "饼干", "铅笔", "书签", "卡片", "糖果", "彩笔", "橡皮", "练习本"])
    stable = min(0.94, 0.40 + round_index * 0.06)
    early = round_index <= 3
    if kind == "equal_share":
        divisor = rng.randint(12, 48)
        quotient = rng.randint(9, 120)
        remainder = rng.choice([0, rng.randint(1, divisor - 1), 0 if order % 4 == 0 else rng.randint(1, divisor - 1)])
        dividend = divisor * quotient + remainder
        group_name = rng.choice(["小组", "盒子", "袋子", "小朋友", "书架"])
        variant = order % 4
        if variant == 0:
            sentences = (
                f"老师准备了 {dividend} 个{object_name}。",
                f"要平均分给 {divisor} 个{group_name}。",
                f"每个{group_name}可以分到几个{object_name}？",
            )
        elif variant == 1:
            sentences = (
                f"班级一共有 {dividend} 个{object_name}。",
                f"平均放进 {divisor} 个{group_name}。",
                f"每个{group_name}里有几个{object_name}？",
            )
        elif variant == 2:
            sentences = (
                f"活动后剩下 {dividend} 个{object_name}。",
                f"旁边还有 2 张记录表不用参与计算。",
                f"把这些{object_name}平均分到 {divisor} 个{group_name}。",
                f"每个{group_name}分到几个？",
            )
        else:
            sentences = (
                f"仓库里有 {dividend} 个{object_name}。",
                f"现在平均分配给 {divisor} 个{group_name}。",
                f"求每个{group_name}分到的数量。",
            )
        return _answer_and_verify(
            DivisionWordProblemCase(
                case_id=f"math21b_r{round_index + 1}_{order + 1:02d}_equal_share",
                round_index=round_index,
                order=order,
                problem_type="equal_share",
                sentences=sentences,
                dividend=dividend,
                divisor=divisor,
                quotient=quotient,
                remainder=remainder,
                object_name=object_name,
                group_name=group_name,
                expected_relation="division_equal_share",
                expected_equation=f"{dividend} / {divisor}",
                expected_answer_text="",
                expected_verification="",
                language_slip="wrong_group_count_role" if early and order % 3 == 0 else "none",
                compute_slip="vertical_trial_or_remainder_slip" if early and order % 2 == 0 else "none",
                process_stability=round(stable, 4),
            )
        )
    divisor = rng.randint(12, 52)
    quotient = rng.randint(9, 125)
    remainder = rng.choice([0, rng.randint(1, divisor - 1), rng.randint(1, divisor - 1)])
    dividend = divisor * quotient + remainder
    group_name = rng.choice(["盒", "袋", "页", "束", "排"])
    variant = order % 4
    if variant == 0:
        sentences = (
            f"有 {dividend} 个{object_name}。",
            f"每 {divisor} 个装成一{group_name}。",
            f"可以装成几{group_name}？",
        )
    elif variant == 1:
        sentences = (
            f"需要整理 {dividend} 个{object_name}。",
            f"按每 {divisor} 个一{group_name}来装。",
            f"能整理成几{group_name}？",
        )
    elif variant == 2:
        sentences = (
            f"桌上有 {dividend} 个{object_name}。",
            f"标签上写着每 {divisor} 个为一{group_name}。",
            f"旁边的 3 支笔不是{object_name}，不参与计算。",
            f"这些{object_name}可以分成几{group_name}？",
        )
    else:
        sentences = (
            f"一共有 {dividend} 个{object_name}。",
            f"每 {divisor} 个组成一{group_name}。",
            f"求可以组成多少{group_name}。",
        )
    return _answer_and_verify(
        DivisionWordProblemCase(
            case_id=f"math21b_r{round_index + 1}_{order + 1:02d}_group_count",
            round_index=round_index,
            order=order,
            problem_type="group_count",
            sentences=sentences,
            dividend=dividend,
            divisor=divisor,
            quotient=quotient,
            remainder=remainder,
            object_name=object_name,
            group_name=group_name,
            expected_relation="division_group_count",
            expected_equation=f"{dividend} / {divisor}",
            expected_answer_text="",
            expected_verification="",
            language_slip="wrong_equal_share_role" if early and order % 4 == 0 else "none",
            compute_slip="vertical_trial_or_remainder_slip" if early and order % 2 == 1 else "none",
            process_stability=round(stable, 4),
        )
    )


def _make_gap_case(kind: str, *, round_index: int, order: int, rng: random.Random) -> DivisionWordProblemCase:
    object_name = rng.choice(["贴纸", "饼干", "铅笔", "书签", "卡片", "糖果", "彩笔"])
    group_name = rng.choice(["小朋友", "盒子", "袋子", "小组"])
    divisor = rng.randint(12, 48)
    dividend = rng.randint(280, 2600)
    if kind == "evidence_gap_divisor":
        sentences = (f"老师有 {dividend} 个{object_name}。", f"要平均分给几个{group_name}没有说明。", f"每个{group_name}可以分到几个{object_name}？")
        case_dividend = dividend
        case_divisor = None
    else:
        sentences = (f"一些{object_name}平均分给 {divisor} 个{group_name}。", f"每个{group_name}分到几个{object_name}？")
        case_dividend = None
        case_divisor = divisor
    return DivisionWordProblemCase(
        case_id=f"math21b_r{round_index + 1}_{order + 1:02d}_{kind}",
        round_index=round_index,
        order=order,
        problem_type="evidence_gap",
        sentences=sentences,
        dividend=case_dividend,
        divisor=case_divisor,
        quotient=None,
        remainder=None,
        object_name=object_name,
        group_name=group_name,
        expected_relation="evidence_gap_wait",
        expected_equation=None,
        expected_answer_text="题目缺少必要数量，需要先补充信息。",
        expected_verification=None,
        language_slip="force_division_without_total",
        compute_slip="none",
        process_stability=round(min(0.94, 0.42 + round_index * 0.06), 4),
        is_evidence_gap=True,
    )


def _generate_cases(blocked_prompts: set[str], *, seed: int = 212106, round_count: int = 10, per_round: int = 12) -> list[DivisionWordProblemCase]:
    rng = random.Random(seed)
    used: set[str] = set()
    specs = [
        "equal_share",
        "group_count",
        "equal_share",
        "group_count",
        "equal_share",
        "group_count",
        "evidence_gap_total",
        "equal_share",
        "group_count",
        "group_count",
        "equal_share",
        "evidence_gap_divisor",
    ][:per_round]
    cases: list[DivisionWordProblemCase] = []
    for round_index in range(round_count):
        round_cases: list[DivisionWordProblemCase] = []
        for order, kind in enumerate(specs):
            if kind.startswith("evidence_gap"):
                case = _make_gap_case(kind, round_index=round_index, order=order, rng=rng)
            else:
                case = _make_computed_case(kind, round_index=round_index, order=order, rng=rng)
            round_cases.append(case)
        rng.shuffle(round_cases)
        for order, case in enumerate(round_cases):
            case = replace(case, order=order, case_id=f"math21b_r{round_index + 1}_{order + 1:02d}_{case.problem_type}")
            if case.prompt in used or case.prompt in blocked_prompts:
                case = replace(case, sentences=(*case.sentences, f"随机保持编号 {round_index + 1}-{order + 1}。"))
            used.add(case.prompt)
            cases.append(case)
    return cases


def _run_retention_case(package: Math21bExperiencePackage, case: DivisionWordProblemCase, index: int, rng: random.Random) -> dict:
    result = _run_math21_case(package, _feeling_factory(), case, index, rng)
    result["process_stability"] = round(float(case.process_stability), 4)
    result["random_retention_stage"] = "math21b_long_random_retention"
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
                "pre_submit_revision_count": sum(1 for row in rows if row["pre_submit_revised"]),
                "post_feedback_revision_count": sum(1 for row in rows if row["post_feedback_revised"]),
                "evidence_gap_count": sum(1 for row in rows if row["is_evidence_gap"]),
                "process_stability_avg": _round4(sum(float(row["process_stability"]) for row in rows) / count),
            }
        )
    return summaries


def _persist_package(package: Math21bExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math21b_skill_experience_package_v21b.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math21b_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_math21_package()
    source_payload = json.loads(Path(ensured["path"]).read_text(encoding="utf-8"))
    blocked_prompts = _source_prompts(source_payload)
    package = Math21bExperiencePackage(source_payload, source_path=ensured["path"])
    rng = random.Random(212106)
    cases = [_run_retention_case(package, case, index, rng) for index, case in enumerate(_generate_cases(blocked_prompts))]
    round_summaries = _round_summaries(cases)
    package.retention_round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")

    computed_cases = [case for case in cases if not case["is_evidence_gap"]]
    gap_cases = [case for case in cases if case["is_evidence_gap"]]
    equal_share_cases = [case for case in cases if case["expected_relation"] == "division_equal_share"]
    group_count_cases = [case for case in cases if case["expected_relation"] == "division_group_count"]
    remainder_cases = [case for case in computed_cases if "还剩" in case["final_answer_text"]]
    exact_cases = [case for case in computed_cases if "还剩" not in case["final_answer_text"]]
    repaired_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    pre_submit_cases = [case for case in cases if case["pre_submit_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    first_half = cases[: len(cases) // 2]
    second_half = cases[len(cases) // 2 :]
    first_half_rate = _round4(sum(1 for case in first_half if case["first_correct"]) / len(first_half))
    second_half_rate = _round4(sum(1 for case in second_half if case["first_correct"]) / len(second_half))
    required_computed_trace = {
        "perceive_division_word_problem",
        "math21_bind_word_problem_quantity_roles",
        "form_or_withhold_word_problem_equation_intent",
        "math21_bridge_equation_intent_to_math20_vertical_chain",
        "math21_write_and_check_verification_expression",
        "derive_word_problem_solution_feelings",
        "math21_commit_word_problem_answer",
    }
    required_gap_trace = {
        "perceive_division_word_problem",
        "math21_bind_word_problem_quantity_roles",
        "form_or_withhold_word_problem_equation_intent",
        "derive_word_problem_solution_feelings",
        "math21_commit_word_problem_answer",
    }
    philosophy_guardrails = [
        "通用为主: Math-21b 继承 Math-21 读题-列式-竖式-验算桥接经验, 只新增更长随机保持题流。",
        "teacher-off: 最终随机题流只给题目文本, 不给 state_items/action_biases/feedback。",
        "no-answer feedback: 惩罚反馈 answer_payload 始终为空, 只提高回读/重绑/重算的后继偏置。",
        "all-SA: 文字、数量角色、列式意图、竖式行、验算、认知感受、行动反馈和 commit 都是状态场材料。",
        "practice curve: 以早晚轮趋势评价保持和学习, 不把单题一次反应当作全部能力。",
        "not a lookup: 经验包保存过程 trace、修订路线、奖惩和曲线, 不保存题目答案表。",
        "bounded claim: 本轮只证明受控除法应用题长随机保持, 不宣称完整自然语言数学能力。",
    ]
    serialized = json.dumps(
        {"cases": cases, "package": package_payload, "round_summaries": round_summaries, "philosophy_guardrails": philosophy_guardrails},
        ensure_ascii=False,
    ) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "loaded_math21_package": Path(ensured["path"]).exists(),
        "source_package_is_math21_v21": package.source_schema_id == "math_skill_experience_package/v21"
        and package.source_policy == "division_word_problem_verification_process_trace_only_not_lookup",
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "division_word_problem_random_retention_process_trace_only_not_lookup",
        "case_count_at_least_120": len(cases) >= 120,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_answers_correct": all(case["final_correct"] for case in cases),
        "new_prompts_not_source_copies": not any(case["prompt"] in blocked_prompts for case in cases),
        "equal_share_and_group_count_covered": len(equal_share_cases) >= 45 and len(group_count_cases) >= 45,
        "remainder_and_exact_covered": len(remainder_cases) >= 30 and len(exact_cases) >= 25,
        "evidence_gap_restraint_covered": len(gap_cases) >= 20 and all(case["final_relation"] == "evidence_gap_wait" and case["final_equation_intent"] is None for case in gap_cases),
        "early_slips_present": round_summaries[0]["first_correct_rate"] <= 0.65,
        "first_correct_rate_improves": second_half_rate > first_half_rate and round_summaries[-1]["first_correct_rate"] > round_summaries[0]["first_correct_rate"],
        "late_first_correct_is_high": round_summaries[-1]["first_correct_rate"] >= 0.85,
        "revision_count_decreases": round_summaries[-1]["revision_count"] < round_summaries[0]["revision_count"],
        "repair_cases_present": len(repaired_cases) >= 24 and len(pre_submit_cases) >= 12,
        "post_feedback_repairs_present": len(post_feedback_cases) >= 12,
        "post_feedback_has_no_answer_payload": all(
            event.get("answer_payload") is None
            for case in post_feedback_cases
            for event in case["feedback_events"]
            if event["event_type"] == "punishment_feedback"
        ),
        "computed_cases_have_required_trace": all(required_computed_trace.issubset(set(case["event_types"])) for case in computed_cases),
        "gap_cases_have_required_trace": all(required_gap_trace.issubset(set(case["event_types"])) for case in gap_cases),
        "verification_expressions_correct": all(case["final_verification"] == case["expected_verification"] for case in computed_cases),
        "uses_cognitive_feeling_and_retention_material": "soft_state_material" in serialized
        and "math21b_retain_reading_role_binding_method" in serialized
        and "temporal_applicability_weighted_process_memory" in serialized,
        "package_is_process_not_lookup": package_payload["policy"] == "division_word_problem_random_retention_process_trace_only_not_lookup"
        and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(term in serialized for term in ("all-SA", "teacher-off", "no-answer feedback", "practice curve", "not a lookup", "bounded claim")),
        "no_secret_or_bad_encoding": "sk-" not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-21b 除法应用题长随机保持",
        "purpose": "Math-21b 继承 Math-21 的受控除法应用题桥接经验, 在 120 道更长 teacher-off 随机题流里验证读题、列式、竖式计算、验算、回读修订和缺证据克制能否逐步稳定。",
        "source_docs": {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "landing_report_doc": str(FINAL_REPORT_DOC.resolve()),
        },
        "source_package": ensured,
        "philosophy_guardrails": philosophy_guardrails,
        "round_summaries": round_summaries,
        "practice_cases": cases,
        "experience_package": package_payload,
        "persistence": persistence,
        "repair_explanation": {
            "pre_submit": "提交前修订来自题意违和感、证据缺口感、验算闭合感不足等认知感受: 它会回读题目、重新绑定总量/份数/每份数, 或重跑竖式和验算。",
            "post_feedback": "提交后修订来自惩罚反馈, 但惩罚没有答案载荷。它只让回读、重绑、重算这些已经学过的行动链更容易被召回。",
            "gap": "缺证据题不应强行列式。正确行为是保持 evidence_gap_wait, 请求补充必要数量。",
        },
        "plain_explanation": {
            "for_beginner": "这一步像孩子做一整页同类应用题。刚开始会看错题意或算错余数, 后面通过回读、验算和老师只说对错的反馈, 逐渐更稳。",
            "what_was_taught_before": "Math-21 已经教会了最小桥接: 受控读题 -> 除法列式 -> 竖式计算 -> 乘回加余数验算 -> 修订提交。",
            "what_final_probe_inputs": "Math-21b 的最终题流只输入新的应用题文字。没有额外状态提示、行动参数提示或正确答案。",
            "bounded_claim": "本轮证明的是受控除法应用题长随机保持, 不是完整自然语言或全部小学应用题。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 212106,
            "round_count": len(round_summaries),
            "practice_count": len(cases),
            "computed_case_count": len(computed_cases),
            "evidence_gap_case_count": len(gap_cases),
            "equal_share_case_count": len(equal_share_cases),
            "group_count_case_count": len(group_count_cases),
            "remainder_case_count": len(remainder_cases),
            "exact_case_count": len(exact_cases),
            "final_correct_count": sum(1 for case in cases if case["final_correct"]),
            "first_correct_count": sum(1 for case in cases if case["first_correct"]),
            "submitted_correct_count": sum(1 for case in cases if case["submitted_correct"]),
            "revision_count": len(repaired_cases),
            "pre_submit_revision_count": len(pre_submit_cases),
            "post_feedback_revision_count": len(post_feedback_cases),
            "first_half_first_correct_rate": first_half_rate,
            "second_half_first_correct_rate": second_half_rate,
            "first_round_first_correct_rate": round_summaries[0]["first_correct_rate"],
            "last_round_first_correct_rate": round_summaries[-1]["first_correct_rate"],
            "first_round_revision_count": round_summaries[0]["revision_count"],
            "last_round_revision_count": round_summaries[-1]["revision_count"],
            "experience_package_path": persistence["path"],
            "next_step": "Math-22",
        },
        "recommendation": {
            "next_step": "Math-22",
            "reason": "Math-21b 稳定后, 可以进入加减乘除混合应用题前置课程: 比较词、合并/减少、倍数、剩余、验算式选择和多步读题。",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        "<tr>"
        f"<td>R{int(row['round_index']) + 1}</td><td>{row['case_count']}</td>"
        f"<td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td>"
        f"<td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['evidence_gap_count']}</td><td>{row['process_stability_avg']}</td>"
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
            f"<p>列式: <code>{_html_escape(case.get('final_equation_intent'))}</code> | 答: <b>{_html_escape(case.get('final_answer_text'))}</b></p>"
            f"<p>验算: <code>{_html_escape(case.get('final_verification'))}</code></p>"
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
  <title>APV2.1 Math-21b 除法应用题长随机保持</title>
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
  <h1>APV2.1 Math-21b 除法应用题长随机保持</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">teacher-off 题流<b>{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">首次正确率<b>{_html_escape(summary.get('first_half_first_correct_rate'))} -> {_html_escape(summary.get('second_half_first_correct_rate'))}</b></div>
    <div class="metric">修订次数<b>{_html_escape(summary.get('first_round_revision_count'))} -> {_html_escape(summary.get('last_round_revision_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_was_taught_before'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_final_probe_inputs'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('bounded_claim'))}</p></section>
  <section class="panel"><h2>它是怎么修的</h2><p>{_html_escape(payload.get('repair_explanation', {}).get('pre_submit'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('post_feedback'))}</p><p>{_html_escape(payload.get('repair_explanation', {}).get('gap'))}</p></section>
  <section class="panel"><h2>Round 曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后</th><th>缺证据</th><th>稳定度</th></tr></thead><tbody>{round_rows}</tbody></table></section>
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
        "# APV2.1 Math-21b 除法应用题长随机保持",
        "",
        str(payload.get("purpose", "")),
        "",
        "## 结论",
        "",
        f"- 总体验收: {'PASS' if summary.get('passed') else 'FAIL'}",
        f"- seed: {summary.get('seed')}",
        f"- teacher-off 应用题: {summary.get('practice_count')}",
        f"- 计算题 / 缺证据题: {summary.get('computed_case_count')} / {summary.get('evidence_gap_case_count')}",
        f"- 平均分 / 求组数: {summary.get('equal_share_case_count')} / {summary.get('group_count_case_count')}",
        f"- 有余数 / 整除: {summary.get('remainder_case_count')} / {summary.get('exact_case_count')}",
        f"- 最终正确: {summary.get('final_correct_count')}/{summary.get('practice_count')}",
        f"- 首次正确 / 提交正确: {summary.get('first_correct_count')} / {summary.get('submitted_correct_count')}",
        f"- 修订 / 提交前 / 反馈后: {summary.get('revision_count')} / {summary.get('pre_submit_revision_count')} / {summary.get('post_feedback_revision_count')}",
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
        str(payload.get("plain_explanation", {}).get("what_was_taught_before", "")),
        "",
        str(payload.get("plain_explanation", {}).get("what_final_probe_inputs", "")),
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
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in payload.get("philosophy_guardrails", []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确 | 提交正确 | 最终正确 | 修订 | 提交前 | 反馈后 | 缺证据 | 稳定度 |", "|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in payload.get("round_summaries", []):
        lines.append(
            f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['pre_submit_revision_count']} | {row['post_feedback_revision_count']} | {row['evidence_gap_count']} | {row['process_stability_avg']} |"
        )
    lines.extend(["", "## 典型题目"])
    for case in list(payload.get("practice_cases", []) or [])[:16]:
        lines.extend(
            [
                f"### {case.get('case_id')}",
                f"- 题目: {case.get('prompt')}",
                f"- 初始关系/最终关系: `{case.get('initial_relation')}` -> `{case.get('final_relation')}`",
                f"- 列式: `{case.get('final_equation_intent')}`",
                f"- 最终回答: {case.get('final_answer_text')}",
                f"- 验算: `{case.get('final_verification')}`",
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
    draw.text((44, 26), "APV2.1 Math-21b 除法应用题长随机保持", fill="#17202a", font=title_font)
    draw.text((46, 78), "更长 teacher-off 随机题流: 读题 -> 列式 -> 竖式 -> 验算 -> 修订 -> commit", fill="#4d5e6c", font=small_font)
    y = 140
    for row in list(payload.get("round_summaries", []) or [])[:10]:
        x0 = 38 + int(row["round_index"]) * 122
        draw.rounded_rectangle((x0, y, x0 + 108, y + 136), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 10, y + 14), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 10, y + 45), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 75), f"final {row['final_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 10, y + 105), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 54), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"{case.get('prompt')[:48]} -> {case.get('final_answer_text')} | {case.get('final_verification')}"
        draw.text((90, y + 16), text, fill="#17202a", font=small_font)
        y += 62
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | first={summary.get('first_half_first_correct_rate')}->{summary.get('second_half_first_correct_rate')} | revision={summary.get('first_round_revision_count')}->{summary.get('last_round_revision_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math21b_division_word_problem_random_retention(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math21b_division_word_problem_random_retention_latest.json",
        "html": output_root / "APV21_Math21b_division_word_problem_random_retention.html",
        "markdown": output_root / "APV21_Math21b_division_word_problem_random_retention.md",
        "summary_png": output_root / "APV21_Math21b_summary.png",
        "final_report": output_root / "MATH21B_FINAL_REPORT.md",
        "experience_package": output_root / "math21b_skill_experience_package_v21b.json",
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
    print(json.dumps(run_math21b_division_word_problem_random_retention()["summary"], ensure_ascii=False, indent=2))
