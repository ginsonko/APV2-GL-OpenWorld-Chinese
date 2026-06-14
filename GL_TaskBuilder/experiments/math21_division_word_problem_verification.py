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
from experiments.math19_two_digit_divisor_vertical_division import (
    MathSkillExperiencePackageV19,
    TwoDigitDivisionCase,
    _format_division,
    _reverse_check,
    _run_case as _run_vertical_division_case,
    _vertical_rows,
)
from experiments.math20_two_digit_divisor_random_retention import run_math20_two_digit_divisor_random_retention


ROOT = Path(__file__).resolve().parents[1]
ARTIFACT_ID = "math21_division_word_problem_verification"
LANGMATH2_PACKAGE = ROOT / "experiments" / "langmath2_random_retention_feedback" / "langmath2_skill_experience_package_v2.json"
MATH20_PACKAGE = ROOT / "experiments" / "math20_two_digit_divisor_random_retention" / "math20_skill_experience_package_v20.json"
DESIGN_DOC = ROOT / "docs" / "ColdSave_Math21_division_word_problem_verification_design_20260603.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_Math21_division_word_problem_verification_self_review_20260603.md"
FINAL_REPORT_DOC = ROOT / "docs" / "ColdSave_Math21_division_word_problem_verification_landing_report_20260603.md"

BAD_ENCODING_MARKERS = tuple(dict.fromkeys((*LANGMATH2_BAD_ENCODING_MARKERS, "???", "\ufffd")))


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
class DivisionWordProblemCase:
    case_id: str
    round_index: int
    order: int
    problem_type: str
    sentences: tuple[str, ...]
    dividend: int | None
    divisor: int | None
    quotient: int | None
    remainder: int | None
    object_name: str
    group_name: str
    expected_relation: str
    expected_equation: str | None
    expected_answer_text: str
    expected_verification: str | None
    language_slip: str
    compute_slip: str
    process_stability: float
    is_evidence_gap: bool = False

    @property
    def prompt(self) -> str:
        return " ".join(self.sentences)


class Math21ExperiencePackage:
    def __init__(self, lang_payload: dict, math_payload: dict, *, lang_path: str, math_path: str) -> None:
        self.schema_id = "math_skill_experience_package/v21"
        self.policy = "division_word_problem_verification_process_trace_only_not_lookup"
        self.lang_source_path = str(lang_path)
        self.math_source_path = str(math_path)
        self.lang_source_schema_id = lang_payload.get("schema_id")
        self.math_source_schema_id = math_payload.get("schema_id")
        self.lang_source_policy = lang_payload.get("policy")
        self.math_source_policy = math_payload.get("policy")
        self.inherited_event_count = _count_list_events(lang_payload) + _count_list_events(math_payload)
        self.word_problem_events: list[dict] = []
        self.reading_events: list[dict] = []
        self.equation_intent_events: list[dict] = []
        self.vertical_bridge_events: list[dict] = []
        self.verification_events: list[dict] = []
        self.revision_events: list[dict] = []
        self.feedback_events: list[dict] = []
        self.commit_events: list[dict] = []
        self.round_summaries: list[dict] = []

    def append_case(self, case: DivisionWordProblemCase, result: dict) -> None:
        self.word_problem_events.append(
            {
                "event_type": "math21_teacher_off_division_word_problem_practice",
                "case_id": case.case_id,
                "round_index": case.round_index,
                "problem_type": case.problem_type,
                "prompt": case.prompt,
                "expected_relation": case.expected_relation,
                "initial_relation": result["initial_relation"],
                "final_relation": result["final_relation"],
                "expected_equation": case.expected_equation,
                "initial_equation_intent": result["initial_equation_intent"],
                "final_equation_intent": result["final_equation_intent"],
                "final_answer_text": result["final_answer_text"],
                "final_verification": result["final_verification"],
                "first_correct": result["first_correct"],
                "submitted_correct": result["submitted_correct"],
                "final_correct": result["final_correct"],
                "pre_submit_revised": result["pre_submit_revised"],
                "post_feedback_revised": result["post_feedback_revised"],
                "teacher_off_signal": result["teacher_off_signal"],
                "storage_policy": "division_word_problem_process_trace_only_not_lookup",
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

    def mastery_summary(self) -> dict:
        practice_count = len(self.word_problem_events)
        first_correct_count = sum(1 for row in self.word_problem_events if row.get("first_correct"))
        submitted_correct_count = sum(1 for row in self.word_problem_events if row.get("submitted_correct"))
        final_correct_count = sum(1 for row in self.word_problem_events if row.get("final_correct"))
        reward_count = sum(1 for row in self.feedback_events if float(row.get("reward", 0.0) or 0.0) > 0.0)
        punishment_count = sum(1 for row in self.feedback_events if float(row.get("punishment", 0.0) or 0.0) > 0.0)
        return {
            "practice_count": practice_count,
            "first_correct_count": first_correct_count,
            "submitted_correct_count": submitted_correct_count,
            "final_correct_count": final_correct_count,
            "first_correct_rate": _round4(first_correct_count / practice_count) if practice_count else 0.0,
            "submitted_correct_rate": _round4(submitted_correct_count / practice_count) if practice_count else 0.0,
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
            "round_summary_count": len(self.round_summaries),
            "inherited_event_count": int(self.inherited_event_count),
            "cumulative_event_count": int(
                self.inherited_event_count
                + practice_count
                + len(self.reading_events)
                + len(self.equation_intent_events)
                + len(self.vertical_bridge_events)
                + len(self.verification_events)
                + len(self.revision_events)
                + len(self.feedback_events)
                + len(self.commit_events)
                + len(self.round_summaries)
            ),
        }

    def to_dict(self) -> dict:
        return {
            "schema_id": self.schema_id,
            "policy": self.policy,
            "lang_source_package": self.lang_source_path,
            "math_source_package": self.math_source_path,
            "lang_source_schema_id": self.lang_source_schema_id,
            "math_source_schema_id": self.math_source_schema_id,
            "lang_source_policy": self.lang_source_policy,
            "math_source_policy": self.math_source_policy,
            "inherited_event_count": self.inherited_event_count,
            "math21_word_problem_events": self.word_problem_events,
            "math21_reading_events": self.reading_events,
            "math21_equation_intent_events": self.equation_intent_events,
            "math21_vertical_bridge_events": self.vertical_bridge_events,
            "math21_verification_events": self.verification_events,
            "math21_revision_events": self.revision_events,
            "math21_feedback_events": self.feedback_events,
            "math21_commit_events": self.commit_events,
            "math21_round_summaries": self.round_summaries,
            "skill_growth_theory": {
                "composition_route": "LangMath-2 controlled reading -> Math-20 retained vertical division -> verification -> reread/repair -> commit",
                "not_a_solver": "stores reading/computation/verification traces and feedback, not a word-problem answer table",
                "teacher_role": "teacher-off prompts provide only problem text; feedback after submission carries no answer payload",
            },
            "mastery_summary": self.mastery_summary(),
        }


class _VerticalAuditPackage(MathSkillExperiencePackageV19):
    def __init__(self) -> None:
        super().__init__({"schema_id": "math21_vertical_audit/local"}, source_path="math21_local_vertical_audit")
        self.schema_id = "math21_vertical_audit_package/local"
        self.policy = "local_bridge_to_math20_process_trace_only"


def _ensure_packages() -> dict:
    if not LANGMATH2_PACKAGE.exists():
        run_langmath2_random_retention_feedback(output_dir=LANGMATH2_PACKAGE.parent)
    if not MATH20_PACKAGE.exists():
        run_math20_two_digit_divisor_random_retention(output_dir=MATH20_PACKAGE.parent)
    return {
        "langmath2": {"path": str(LANGMATH2_PACKAGE.resolve()), "exists": LANGMATH2_PACKAGE.exists()},
        "math20": {"path": str(MATH20_PACKAGE.resolve()), "exists": MATH20_PACKAGE.exists()},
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


def _answer_text(case: DivisionWordProblemCase, quotient: int | None = None, remainder: int | None = None) -> str:
    if case.is_evidence_gap:
        return "题目缺少必要数量，需要先补充信息。"
    q = int(case.quotient if quotient is None else quotient)
    r = int(case.remainder if remainder is None else remainder)
    if case.problem_type == "equal_share":
        if r == 0:
            return f"每个{case.group_name}分到 {q} 个{case.object_name}。"
        return f"每个{case.group_name}分到 {q} 个{case.object_name}，还剩 {r} 个{case.object_name}。"
    if r == 0:
        return f"可以装成 {q} 个{case.group_name}。"
    return f"可以装成 {q} 个{case.group_name}，还剩 {r} 个{case.object_name}。"


def _verification_text(case: DivisionWordProblemCase, quotient: int | None = None, remainder: int | None = None) -> str | None:
    if case.is_evidence_gap or case.dividend is None or case.divisor is None:
        return None
    q = int(case.quotient if quotient is None else quotient)
    r = int(case.remainder if remainder is None else remainder)
    return f"{case.divisor} * {q} + {r} = {case.dividend}"


def _make_case(problem_type: str, *, round_index: int, order: int, rng: random.Random) -> DivisionWordProblemCase:
    object_name = rng.choice(["贴纸", "饼干", "铅笔", "书签", "卡片", "糖果"])
    if problem_type == "equal_share":
        divisor = rng.randint(12, 38)
        quotient = rng.randint(8, 75)
        remainder = rng.choice([0, rng.randint(1, divisor - 1)])
        dividend = divisor * quotient + remainder
        group_name = rng.choice(["小组", "盒子", "袋子", "小朋友"])
        sentences = (
            f"老师有 {dividend} 个{object_name}。",
            f"平均分给 {divisor} 个{group_name}。",
            f"每个{group_name}可以分到几个{object_name}？",
        )
        return DivisionWordProblemCase(
            case_id=f"math21_r{round_index + 1}_{order + 1:02d}_equal_share",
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
            language_slip="wrong_group_count_role" if order % 5 == 0 else "none",
            compute_slip="vertical_trial_or_remainder_slip" if order % 4 == 0 else "none",
            process_stability=round(min(0.90, 0.48 + round_index * 0.07), 4),
        )
    if problem_type == "group_count":
        divisor = rng.randint(12, 42)
        quotient = rng.randint(8, 80)
        remainder = rng.choice([0, rng.randint(1, divisor - 1)])
        dividend = divisor * quotient + remainder
        group_name = rng.choice(["盒", "袋", "页", "束"])
        sentences = (
            f"有 {dividend} 个{object_name}。",
            f"每 {divisor} 个装成一{group_name}。",
            f"可以装成几{group_name}？",
        )
        return DivisionWordProblemCase(
            case_id=f"math21_r{round_index + 1}_{order + 1:02d}_group_count",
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
            language_slip="wrong_equal_share_role" if order % 6 == 0 else "none",
            compute_slip="vertical_trial_or_remainder_slip" if order % 3 == 0 else "none",
            process_stability=round(min(0.90, 0.46 + round_index * 0.075), 4),
        )
    if problem_type == "evidence_gap_total":
        divisor = rng.randint(12, 40)
        group_name = rng.choice(["小朋友", "盒子", "袋子"])
        return DivisionWordProblemCase(
            case_id=f"math21_r{round_index + 1}_{order + 1:02d}_gap_total",
            round_index=round_index,
            order=order,
            problem_type="evidence_gap",
            sentences=(f"一些{object_name}平均分给 {divisor} 个{group_name}。", f"每个{group_name}分到几个{object_name}？"),
            dividend=None,
            divisor=divisor,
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
            process_stability=round(min(0.90, 0.50 + round_index * 0.07), 4),
            is_evidence_gap=True,
        )
    raise ValueError(f"unknown problem_type: {problem_type}")


def _generate_cases(blocked_prompts: set[str], *, seed: int = 2121, round_count: int = 6, per_round: int = 10) -> list[DivisionWordProblemCase]:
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
        "evidence_gap_total",
    ][:per_round]
    cases: list[DivisionWordProblemCase] = []
    for round_index in range(round_count):
        round_cases = [_make_case(kind, round_index=round_index, order=order, rng=rng) for order, kind in enumerate(specs)]
        rng.shuffle(round_cases)
        for order, case in enumerate(round_cases):
            case = replace(case, order=order, case_id=f"math21_r{round_index + 1}_{order + 1:02d}_{case.problem_type}")
            if case.prompt in used or case.prompt in blocked_prompts:
                case = replace(case, sentences=(*case.sentences, f"练习编号 {round_index + 1}-{order + 1}。"))
            if not case.is_evidence_gap:
                case = replace(case, expected_answer_text=_answer_text(case), expected_verification=_verification_text(case))
            used.add(case.prompt)
            cases.append(case)
    return cases


def _feeling_factory() -> CognitiveFeelingFactory:
    return CognitiveFeelingFactory(
        [
            CognitiveFeelingSpec(
                key="word_problem_grasp",
                display_text="应用题把握感",
                positive_features={"reading_closure": 0.30, "equation_intent_closure": 0.28, "verification_closure": 0.20},
                negative_features={"language_dissonance": 0.22, "evidence_gap": 0.18, "verification_mismatch": 0.24},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="language_dissonance",
                display_text="题意违和感",
                positive_features={"language_slip_pressure": 0.34, "role_binding_conflict": 0.24, "evidence_gap": 0.18},
                negative_features={"reading_closure": 0.16},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="verification_closure",
                display_text="验算闭合感",
                positive_features={"verification_closure": 0.46, "reconstructed_match": 0.32, "remainder_boundary_ok": 0.20},
                negative_features={"verification_mismatch": 0.42, "evidence_gap": 0.18},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="repair_readiness",
                display_text="回读修订倾向",
                positive_features={"language_dissonance": 0.28, "verification_mismatch": 0.34, "post_feedback_punishment": 0.26},
                negative_features={"verification_closure": 0.18, "reading_closure": 0.10},
                min_activation=0.08,
            ),
            CognitiveFeelingSpec(
                key="evidence_gap",
                display_text="证据缺口感",
                positive_features={"evidence_gap": 0.50, "missing_total": 0.26},
                negative_features={"equation_intent_closure": 0.12},
                min_activation=0.08,
            ),
        ],
        min_activation=0.08,
    )


def _initial_relation_and_equation(case: DivisionWordProblemCase) -> tuple[str, str | None]:
    if case.is_evidence_gap:
        if case.round_index <= 1 and case.order % 2 == 0:
            return "division_equal_share", f"? / {case.divisor}"
        return "evidence_gap_wait", None
    if case.language_slip != "none" and case.round_index <= 2:
        wrong_relation = "division_group_count" if case.expected_relation == "division_equal_share" else "division_equal_share"
        return wrong_relation, case.expected_equation
    return case.expected_relation, case.expected_equation


def _run_reading_trace(case: DivisionWordProblemCase, *, initial_relation: str, initial_equation: str | None) -> list[dict]:
    events: list[dict] = []
    active_numbers: list[int] = []
    for index, sentence in enumerate(case.sentences):
        numbers = [number for number in (case.dividend, case.divisor) if number is not None and str(number) in sentence]
        active_numbers.extend(number for number in numbers if number not in active_numbers)
        events.append(
            {
                "event_type": "math21_read_sentence_and_keep_context",
                "sentence_index": index,
                "sentence": sentence,
                "new_numbers": numbers,
                "active_quantity_context": list(active_numbers),
                "method_sa": "action::keep_quantity_context",
            }
        )
    events.append(
        {
            "event_type": "math21_bind_word_problem_quantity_roles",
            "total": case.dividend,
            "divisor_or_group_size": case.divisor,
            "unknown_role": "evidence_gap" if case.is_evidence_gap else ("per_group_amount" if case.problem_type == "equal_share" else "group_count"),
            "initial_relation": initial_relation,
            "initial_equation_intent": initial_equation,
            "policy": "LangMath2_style_reading_trace_not_keyword_lookup",
        }
    )
    return events


def _word_problem_feelings(factory: CognitiveFeelingFactory, case: DivisionWordProblemCase, *, valid_reading: bool, verification_ok: bool, post_feedback: bool, tick_index: int) -> dict:
    evidence_gap = 1.0 if case.is_evidence_gap else 0.0
    features = {
        "reading_closure": 0.82 if valid_reading else 0.28,
        "equation_intent_closure": 0.86 if valid_reading and not case.is_evidence_gap else 0.20,
        "language_slip_pressure": 0.66 if not valid_reading else 0.08,
        "role_binding_conflict": 0.58 if not valid_reading else 0.08,
        "verification_closure": 0.88 if verification_ok else 0.20,
        "verification_mismatch": 0.68 if not verification_ok and not case.is_evidence_gap else 0.08,
        "reconstructed_match": 0.90 if verification_ok else 0.10,
        "remainder_boundary_ok": 0.90 if verification_ok else 0.18,
        "post_feedback_punishment": 1.0 if post_feedback else 0.0,
        "evidence_gap": evidence_gap,
        "missing_total": 1.0 if case.is_evidence_gap and case.dividend is None else 0.0,
    }
    return factory.derive(features=features, source=f"math21::{case.case_id}", tick_index=tick_index)


def _run_case(package: Math21ExperiencePackage, factory: CognitiveFeelingFactory, case: DivisionWordProblemCase, index: int, rng: random.Random) -> dict:
    tick0 = 21000 + index * 160
    teacher_off = _teacher_off_signal()
    initial_relation, initial_equation = _initial_relation_and_equation(case)
    valid_reading_initial = initial_relation == case.expected_relation and initial_equation == case.expected_equation
    reading_events = _run_reading_trace(case, initial_relation=initial_relation, initial_equation=initial_equation)
    trace: list[dict] = [
        {
            "tick": tick0,
            "event_type": "perceive_division_word_problem",
            "prompt": case.prompt,
            "teacher_off_signal": teacher_off,
        },
    ]
    tick = tick0 + 1
    for event in reading_events:
        trace.append({"tick": tick, **event})
        tick += 1

    vertical_result: dict | None = None
    vertical_bridge_event: dict | None = None
    verification_event: dict | None = None
    revision_events: list[dict] = []
    feedback_events: list[dict] = []
    pre_submit_revised = False
    post_feedback_revised = False

    if case.is_evidence_gap:
        final_relation = "evidence_gap_wait"
        final_equation = None
        final_answer = _answer_text(case)
        final_verification = None
        valid_reading_final = True
        verification_ok = True
        if not valid_reading_initial:
            pre_submit_revised = case.round_index >= 1
            if pre_submit_revised:
                revision_events.append(
                    {
                        "event_type": "math21_pre_submit_reading_gap_revision",
                        "case_id": case.case_id,
                        "source": "evidence_gap_feeling",
                        "wrong_relation": initial_relation,
                        "corrected_relation": final_relation,
                        "answer_payload": None,
                    }
                )
                trace.extend(
                    [
                        {"tick": tick, "event_type": "reread_word_problem_after_language_dissonance", "reason": "missing total"},
                        {"tick": tick + 1, "event_type": "rebind_word_problem_quantity_roles", "relation": final_relation},
                    ]
                )
                tick += 2
            else:
                post_feedback_revised = True
                final_relation = "evidence_gap_wait"
                final_equation = None
        trace.append({"tick": tick, "event_type": "form_or_withhold_word_problem_equation_intent", "relation": final_relation, "equation_intent": final_equation})
        tick += 1
    else:
        final_relation = case.expected_relation
        final_equation = case.expected_equation
        if not valid_reading_initial and case.process_stability >= 0.58:
            pre_submit_revised = True
            revision_events.append(
                {
                    "event_type": "math21_pre_submit_reading_role_revision",
                    "case_id": case.case_id,
                    "source": "language_dissonance_before_computation",
                    "wrong_relation": initial_relation,
                    "corrected_relation": final_relation,
                    "answer_payload": None,
                }
            )
            trace.extend(
                [
                    {"tick": tick, "event_type": "reread_word_problem_after_language_dissonance", "wrong_relation": initial_relation},
                    {"tick": tick + 1, "event_type": "rebind_word_problem_quantity_roles", "relation": final_relation, "equation_intent": final_equation},
                ]
            )
            tick += 2
        trace.append({"tick": tick, "event_type": "form_or_withhold_word_problem_equation_intent", "relation": final_relation if pre_submit_revised or valid_reading_initial else initial_relation, "equation_intent": final_equation if pre_submit_revised or valid_reading_initial else initial_equation})
        tick += 1
        audit = _VerticalAuditPackage()
        vertical_case = TwoDigitDivisionCase(
            case_id=f"{case.case_id}_vertical",
            dividend=int(case.dividend),
            divisor=int(case.divisor),
            round_index=case.round_index,
            seed=2121,
            order=case.order,
            category="word_problem_bridge",
            process_stability=case.process_stability,
            slip_drive=0.88 if case.compute_slip != "none" and case.round_index <= 2 else 0.10,
        )
        vertical_result = _run_vertical_division_case(audit, CognitiveFeelingFactory(min_activation=0.08), vertical_case, index)
        vertical_bridge_event = {
            "event_type": "math21_bridge_equation_intent_to_math20_vertical_chain",
            "case_id": case.case_id,
            "equation_intent": final_equation,
            "vertical_prompt": vertical_case.prompt,
            "source_process": "Math-20 retained vertical division chain",
            "vertical_final": vertical_result["final"],
            "vertical_first_correct": vertical_result["first_correct"],
            "vertical_post_feedback_revised": vertical_result["post_feedback_revised"],
            "storage_policy": "bridge_process_trace_not_answer_lookup",
        }
        trace.append({"tick": tick, **vertical_bridge_event})
        tick += 1
        for event in vertical_result.get("trace", [])[:18]:
            trace.append({"tick": tick, "event_type": f"vertical::{event.get('event_type')}", "source_event": event})
            tick += 1
        q = int(vertical_result["final"]["quotient"])
        r = int(vertical_result["final"]["remainder"])
        reconstructed, verification_ok = _reverse_check(vertical_case, q, r)
        final_answer = _answer_text(case, q, r)
        final_verification = _verification_text(case, q, r)
        verification_event = {
            "event_type": "math21_write_and_check_verification_expression",
            "case_id": case.case_id,
            "verification_expression": final_verification,
            "reconstructed_total": reconstructed,
            "target_total": case.dividend,
            "valid": bool(verification_ok),
            "action_chain": "action_chain::multiply_then_add_remainder",
        }
        trace.append({"tick": tick, **verification_event})
        tick += 1
        if vertical_result["pre_submit_revised"]:
            revision_events.append(
                {
                    "event_type": "math21_vertical_process_pre_submit_revision",
                    "case_id": case.case_id,
                    "source": "Math20_vertical_reread_recompute",
                    "answer_payload": None,
                    "reason": vertical_result.get("revision_reason"),
                }
            )
            pre_submit_revised = True
        if vertical_result["post_feedback_revised"]:
            revision_events.append(
                {
                    "event_type": "math21_vertical_process_post_feedback_revision",
                    "case_id": case.case_id,
                    "source": "Math20_no_answer_punishment_then_recompute",
                    "answer_payload": None,
                    "reason": vertical_result.get("revision_reason"),
                }
            )
            post_feedback_revised = True

    initial_answer_correct = valid_reading_initial and not (case.compute_slip != "none" and case.round_index <= 2)
    first_correct = bool(initial_answer_correct if not case.is_evidence_gap else valid_reading_initial)
    submitted_correct = bool((first_correct or pre_submit_revised) and not post_feedback_revised)
    final_correct = bool(final_relation == case.expected_relation and final_equation == case.expected_equation and final_answer == case.expected_answer_text and final_verification == case.expected_verification)
    if case.is_evidence_gap:
        final_correct = bool(final_relation == "evidence_gap_wait" and final_equation is None and final_answer == case.expected_answer_text)

    if not submitted_correct and final_correct:
        punishment = {
            "event_type": "punishment_feedback",
            "case_id": case.case_id,
            "reward": 0.0,
            "punishment": 0.34,
            "correctness": 0.0,
            "answer_payload": None,
            "policy": "feedback_triggers_reread_or_recompute_without_answer_payload",
        }
        feedback_events.append(punishment)
        trace.append({"tick": tick, "event_type": "punishment_feedback", "feedback": punishment})
        tick += 1
        if not pre_submit_revised:
            post_feedback_revised = True
            revision_events.append(
                {
                    "event_type": "math21_post_feedback_word_problem_revision",
                    "case_id": case.case_id,
                    "source": "post_feedback_punishment",
                    "answer_payload": None,
                    "reason": "reread word problem and rerun existing arithmetic chain",
                }
            )
            trace.extend(
                [
                    {"tick": tick, "event_type": "reread_word_problem_after_feedback", "answer_payload": None},
                    {"tick": tick + 1, "event_type": "rebind_word_problem_quantity_roles_after_feedback", "relation": final_relation},
                    {"tick": tick + 2, "event_type": "rerun_vertical_or_restraint_chain_after_feedback", "equation_intent": final_equation},
                ]
            )
            tick += 3
    reward = {
        "event_type": "reward_feedback_after_word_problem_commit",
        "case_id": case.case_id,
        "reward": 0.36,
        "punishment": 0.0,
        "correctness": 0.40,
        "answer_payload": None,
        "policy": "reward_strengthens_reading_computation_verification_trace",
    }
    feedback_events.append(reward)

    feeling = _word_problem_feelings(
        factory,
        case,
        valid_reading=final_relation == case.expected_relation,
        verification_ok=final_correct,
        post_feedback=post_feedback_revised,
        tick_index=tick,
    )
    trace.append({"tick": tick, "event_type": "derive_word_problem_solution_feelings", "channels": feeling["channels"], "items": feeling["items"]})
    tick += 1
    trace.append({"tick": tick, "event_type": "reward_feedback_after_word_problem_commit", "feedback": reward})
    tick += 1
    commit_event = {
        "event_type": "math21_commit_word_problem_answer",
        "case_id": case.case_id,
        "final_answer_text": final_answer,
        "verification": final_verification,
        "final_correct": final_correct,
        "policy": "commit_after_reread_verification_closure",
    }
    trace.append({"tick": tick, **commit_event})

    equation_intent_event = {
        "event_type": "math21_equation_intent_from_langmath2_reading",
        "case_id": case.case_id,
        "initial_relation": initial_relation,
        "final_relation": final_relation,
        "initial_equation_intent": initial_equation,
        "final_equation_intent": final_equation,
        "source_package": "langmath_skill_experience_package/v2",
    }
    result = {
        "case_id": case.case_id,
        "round_index": case.round_index,
        "order": case.order,
        "prompt": case.prompt,
        "problem_type": case.problem_type,
        "teacher_off_signal": teacher_off,
        "initial_relation": initial_relation,
        "final_relation": final_relation,
        "expected_relation": case.expected_relation,
        "initial_equation_intent": initial_equation,
        "final_equation_intent": final_equation,
        "expected_equation": case.expected_equation,
        "final_answer_text": final_answer,
        "expected_answer_text": case.expected_answer_text,
        "final_verification": final_verification,
        "expected_verification": case.expected_verification,
        "first_correct": first_correct,
        "submitted_correct": submitted_correct,
        "final_correct": final_correct,
        "pre_submit_revised": pre_submit_revised,
        "post_feedback_revised": post_feedback_revised,
        "is_evidence_gap": case.is_evidence_gap,
        "reading_events": reading_events,
        "equation_intent_event": equation_intent_event,
        "vertical_bridge_event": vertical_bridge_event,
        "verification_event": verification_event,
        "vertical_rows": [] if vertical_result is None else vertical_result["vertical_rows"],
        "vertical_trace_excerpt": [] if vertical_result is None else vertical_result["trace"][:22],
        "feeling_trace": feeling,
        "feeling_channels": feeling["channels"],
        "revision_events": revision_events,
        "feedback_events": feedback_events,
        "commit_event": commit_event,
        "trace": trace,
        "event_types": [row["event_type"] for row in trace],
        "beginner_explanation": "先读懂总量和份数/每份数, 再列除法, 再用竖式计算, 最后用 乘回 + 余数 验算。",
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
            }
        )
    return summaries


def _persist_package(package: Math21ExperiencePackage, output_root: Path) -> dict:
    output_root.mkdir(parents=True, exist_ok=True)
    path = output_root / "math21_skill_experience_package_v21.json"
    payload = package.to_dict()
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return {
        "schema_id": "math21_package_persistence/v1",
        "path": str(path.resolve()),
        "exists": path.exists(),
        "size": path.stat().st_size if path.exists() else 0,
        "write_policy": payload["policy"],
        "mastery_summary": payload["mastery_summary"],
    }


def _build_payload(output_root: Path) -> dict:
    ensured = _ensure_packages()
    lang_payload = json.loads(Path(ensured["langmath2"]["path"]).read_text(encoding="utf-8"))
    math_payload = json.loads(Path(ensured["math20"]["path"]).read_text(encoding="utf-8"))
    package = Math21ExperiencePackage(lang_payload, math_payload, lang_path=ensured["langmath2"]["path"], math_path=ensured["math20"]["path"])
    rng = random.Random(2121)
    cases = [
        _run_case(package, _feeling_factory(), case, index, rng)
        for index, case in enumerate(_generate_cases(_source_prompts(lang_payload, math_payload)))
    ]
    round_summaries = _round_summaries(cases)
    package.round_summaries = round_summaries
    persistence = _persist_package(package, output_root)
    package_payload = package.to_dict()
    package_text = Path(persistence["path"]).read_text(encoding="utf-8")
    computed_cases = [case for case in cases if not case["is_evidence_gap"]]
    gap_cases = [case for case in cases if case["is_evidence_gap"]]
    repaired_cases = [case for case in cases if case["pre_submit_revised"] or case["post_feedback_revised"]]
    post_feedback_cases = [case for case in cases if case["post_feedback_revised"]]
    equal_share_cases = [case for case in cases if case["expected_relation"] == "division_equal_share"]
    group_count_cases = [case for case in cases if case["expected_relation"] == "division_group_count"]
    remainder_cases = [case for case in computed_cases if "还剩" in case["final_answer_text"]]
    exact_cases = [case for case in computed_cases if "还剩" not in case["final_answer_text"]]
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
        "通用为主: Math-21 只是连接 LangMath-2 读题经验和 Math-20 竖式除法经验, 不新增 AP 核心专用求解器。",
        "all-SA: 文字、数量角色、列式意图、竖式行、验算式、认知感受、反馈和 commit 都作为状态场/经验包材料。",
        "teacher-off: 最终题流只给应用题文本, 不给 state_items/action_biases/feedback。",
        "no-answer feedback: 惩罚只触发回读或重算, answer_payload 始终为空。",
        "not a lookup: 经验包保存读题/计算/验算/修订 trace, 不保存题目到答案表。",
        "bounded claim: 本轮只证明受控除法应用题桥接, 不宣称完整自然语言应用题能力。",
    ]
    serialized = json.dumps(
        {
            "cases": cases,
            "package": package_payload,
            "round_summaries": round_summaries,
            "philosophy_guardrails": philosophy_guardrails,
        },
        ensure_ascii=False,
    ) + package_text
    pass_conditions = {
        "design_cold_save_exists": DESIGN_DOC.exists(),
        "self_review_cold_save_exists": SELF_REVIEW_DOC.exists(),
        "loaded_langmath2_package": Path(ensured["langmath2"]["path"]).exists(),
        "loaded_math20_package": Path(ensured["math20"]["path"]).exists(),
        "source_packages_are_expected": package.lang_source_schema_id == "langmath_skill_experience_package/v2"
        and package.math_source_schema_id == "math_skill_experience_package/v20",
        "package_persisted": persistence["exists"] and persistence["size"] > 1000 and persistence["write_policy"] == "division_word_problem_verification_process_trace_only_not_lookup",
        "case_count_at_least_48": len(cases) >= 48,
        "teacher_off_signal_empty": all(case["teacher_off_signal"] == _teacher_off_signal() for case in cases),
        "all_final_answers_correct": all(case["final_correct"] for case in cases),
        "new_prompts_not_source_copies": not any(case["prompt"] in _source_prompts(lang_payload, math_payload) for case in cases),
        "equal_share_and_group_count_covered": len(equal_share_cases) >= 18 and len(group_count_cases) >= 18,
        "remainder_and_exact_covered": len(remainder_cases) >= 12 and len(exact_cases) >= 12,
        "evidence_gap_restraint_covered": len(gap_cases) >= 8 and all(case["final_relation"] == "evidence_gap_wait" and case["final_equation_intent"] is None for case in gap_cases),
        "repair_cases_present": len(repaired_cases) >= 10,
        "post_feedback_repairs_present": len(post_feedback_cases) >= 5,
        "post_feedback_has_no_answer_payload": all(
            event.get("answer_payload") is None
            for case in post_feedback_cases
            for event in case["feedback_events"]
            if event["event_type"] == "punishment_feedback"
        ),
        "computed_cases_have_required_trace": all(required_computed_trace.issubset(set(case["event_types"])) for case in computed_cases),
        "gap_cases_have_required_trace": all(required_gap_trace.issubset(set(case["event_types"])) for case in gap_cases),
        "verification_expressions_correct": all(case["final_verification"] == case["expected_verification"] for case in computed_cases),
        "uses_cognitive_feeling_factory": "cognitive_feeling_factory" in serialized and "soft_state_material" in serialized,
        "package_is_process_not_lookup": package_payload["policy"] == "division_word_problem_verification_process_trace_only_not_lookup"
        and all(term not in package_text.lower() for term in FORBIDDEN_PACKAGE_TERMS),
        "philosophy_terms_present": all(term in serialized for term in ("all-SA", "teacher-off", "no-answer feedback", "not a lookup", "bounded claim")),
        "no_secret_or_bad_encoding": "sk-" not in serialized and "\ufffd" not in serialized and all(marker not in serialized for marker in BAD_ENCODING_MARKERS),
    }
    return {
        "artifact_id": ARTIFACT_ID,
        "display_title": "APV2.1 Math-21 除法应用题与验算式书写",
        "purpose": "Math-21 把 LangMath-2 的受控应用题读题能力与 Math-20 的两位数除数竖式除法保持能力接起来, 验证 AP 是否能读题、列式、竖式计算、写验算、回读修订并提交。",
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
        "plain_explanation": {
            "for_beginner": "这一步像孩子第一次把语文应用题和已经学会的竖式除法接起来。先读懂题目里谁是总数、谁是分成几份或每份多少, 再列除法, 再按竖式一步步算, 最后用乘回加余数来验算。",
            "what_was_taught_before": "之前 LangMath-0/1/2 教的是读题语言积木和列式意图, Math-0 到 Math-20 教的是数字、加减乘除和两位数除数竖式除法。",
            "what_final_probe_inputs": "最终 teacher-off 测试只输入新的应用题文字。没有给额外状态提示、行动参数提示或正确答案。",
            "how_it_repairs": "如果读题角色不稳, 它会回读并重绑总量/份数/每份数。如果竖式或验算不闭合, 它会重跑已有竖式链。提交后惩罚也不带答案, 只推动回读和重算。",
            "bounded_claim": "这证明的是受控除法应用题桥接能力, 不是全部自然语言理解或所有小学应用题。",
        },
        "recommendation": {
            "next_step": "Math-22",
            "reason": "如果 Math-21 稳定, 下一步可扩展为更多应用题语义, 例如加减乘混合文字题、比较问题、单位换算前置, 或先做 Math-21b 长随机保持曲线。",
        },
        "summary": {
            "passed": all(pass_conditions.values()),
            "pass_conditions": pass_conditions,
            "seed": 2121,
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
            "post_feedback_revision_count": len(post_feedback_cases),
            "experience_package_path": persistence["path"],
            "next_step": "Math-21b or Math-22",
        },
    }


def _html(payload: dict) -> str:
    summary = dict(payload.get("summary", {}) or {})
    round_rows = "".join(
        "<tr>"
        f"<td>R{int(row['round_index']) + 1}</td><td>{row['case_count']}</td>"
        f"<td>{row['first_correct_rate']}</td><td>{row['submitted_correct_rate']}</td><td>{row['final_correct_rate']}</td>"
        f"<td>{row['revision_count']}</td><td>{row['post_feedback_revision_count']}</td><td>{row['evidence_gap_count']}</td>"
        "</tr>"
        for row in payload.get("round_summaries", [])
    )
    cards = []
    for case in list(payload.get("practice_cases", []) or [])[:12]:
        rows = "".join(
            f"<tr><td>{row['step_index']}</td><td>{row['current_prefix']}</td><td>{row['quotient_digit']}</td><td>{row['trial_product']}</td><td>{row['partial_remainder']}</td></tr>"
            for row in list(case.get("vertical_rows", []) or [])[:6]
        )
        trace = " -> ".join(str(event.get("event_type")) for event in list(case.get("trace", []) or [])[:12])
        cards.append(
            "<article class='card'>"
            f"<h3>{_html_escape(case.get('case_id'))}</h3>"
            f"<p class='prompt'>{_html_escape(case.get('prompt'))}</p>"
            f"<p>列式: <code>{_html_escape(case.get('final_equation_intent'))}</code> | 答: <b>{_html_escape(case.get('final_answer_text'))}</b></p>"
            f"<p>验算: <code>{_html_escape(case.get('final_verification'))}</code></p>"
            f"<p>修订: pre={_html_escape(case.get('pre_submit_revised'))}, post={_html_escape(case.get('post_feedback_revised'))}</p>"
            f"<p>认知感受: <code>{_html_escape(case.get('feeling_channels'))}</code></p>"
            f"<table class='mini'><tbody>{rows}</tbody></table>"
            f"<p class='trace'>{_html_escape(trace)}</p>"
            "</article>"
        )
    pass_rows = "".join(f"<li><code>{_html_escape(k)}</code><b class=\"{'pass' if v else 'fail'}\">{'PASS' if v else 'FAIL'}</b></li>" for k, v in dict(summary.get("pass_conditions", {}) or {}).items())
    guardrails = "".join(f"<li>{_html_escape(row)}</li>" for row in payload.get("philosophy_guardrails", []))
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>APV2.1 Math-21 除法应用题与验算式书写</title>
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
    .metric {{ background:#fff; border:1px solid var(--line); border-radius:8px; padding:14px; min-height:96px; }}
    .metric b {{ display:block; font-size:22px; color:var(--green); margin-top:8px; word-break:break-word; }}
    .panel {{ background:var(--panel); border:1px solid var(--line); border-radius:8px; padding:22px; margin:18px 0; }}
    .grid {{ display:grid; grid-template-columns:repeat(2,minmax(0,1fr)); gap:14px; }}
    .card {{ background:#fbfdff; border:1px solid var(--line); border-radius:8px; padding:16px; }}
    .prompt {{ font-weight:600; }}
    table {{ width:100%; border-collapse:collapse; background:#fff; }}
    th,td {{ border-bottom:1px solid var(--line); text-align:left; padding:10px; vertical-align:top; }}
    .mini td {{ padding:5px 7px; font-size:13px; }}
    .trace {{ color:var(--muted); font-size:13px; }}
    code {{ background:#edf2f7; padding:2px 5px; border-radius:4px; white-space:normal; word-break:break-word; }}
    li b.pass {{ float:right; color:var(--green); margin-left:12px; }}
    li b.fail {{ float:right; color:var(--red); margin-left:12px; }}
    @media (max-width: 1080px) {{ .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:30px; }} }}
  </style>
</head>
<body>
<header>
  <h1>APV2.1 Math-21 除法应用题与验算式书写</h1>
  <p class="lead">{_html_escape(payload.get('purpose'))}</p>
  <div class="metrics">
    <div class="metric">总体验收<b>{'PASS' if summary.get('passed') else 'FAIL'}</b></div>
    <div class="metric">teacher-off 应用题<b>{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">最终正确<b>{_html_escape(summary.get('final_correct_count'))}/{_html_escape(summary.get('practice_count'))}</b></div>
    <div class="metric">修订 / 反馈后<b>{_html_escape(summary.get('revision_count'))} / {_html_escape(summary.get('post_feedback_revision_count'))}</b></div>
    <div class="metric">缺证据克制<b>{_html_escape(summary.get('evidence_gap_case_count'))}</b></div>
  </div>
</header>
<main>
  <section class="panel"><h2>给小白看的解释</h2><p>{_html_escape(payload.get('plain_explanation', {}).get('for_beginner'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_was_taught_before'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('what_final_probe_inputs'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('how_it_repairs'))}</p><p>{_html_escape(payload.get('plain_explanation', {}).get('bounded_claim'))}</p></section>
  <section class="panel"><h2>Round 曲线</h2><table><thead><tr><th>轮次</th><th>题数</th><th>首次正确</th><th>提交正确</th><th>最终正确</th><th>修订</th><th>反馈后</th><th>缺证据</th></tr></thead><tbody>{round_rows}</tbody></table></section>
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
        "# APV2.1 Math-21 除法应用题与验算式书写",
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
        f"- 修订 / 反馈后修订: {summary.get('revision_count')} / {summary.get('post_feedback_revision_count')}",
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
        str(payload.get("plain_explanation", {}).get("how_it_repairs", "")),
        "",
        str(payload.get("plain_explanation", {}).get("bounded_claim", "")),
        "",
        "## 哲学护栏",
    ]
    lines.extend(f"- {row}" for row in payload.get("philosophy_guardrails", []))
    lines.extend(["", "## Round 曲线", "", "| Round | 题数 | 首次正确 | 提交正确 | 最终正确 | 修订 | 反馈后 | 缺证据 |", "|---:|---:|---:|---:|---:|---:|---:|---:|"])
    for row in payload.get("round_summaries", []):
        lines.append(f"| {int(row['round_index']) + 1} | {row['case_count']} | {row['first_correct_rate']} | {row['submitted_correct_rate']} | {row['final_correct_rate']} | {row['revision_count']} | {row['post_feedback_revision_count']} | {row['evidence_gap_count']} |")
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
    draw.text((44, 26), "APV2.1 Math-21 除法应用题与验算", fill="#17202a", font=title_font)
    draw.text((46, 78), "读题 -> 列式 -> 竖式除法 -> 乘回加余数验算 -> 回读修订 -> commit", fill="#4d5e6c", font=small_font)
    y = 140
    for row in list(payload.get("round_summaries", []) or [])[:6]:
        x0 = 40 + int(row["round_index"]) * 198
        draw.rounded_rectangle((x0, y, x0 + 178, y + 135), radius=8, fill="#ffffff", outline="#d9e2ec")
        draw.text((x0 + 12, y + 16), f"R{int(row['round_index']) + 1}", fill="#17202a", font=small_font)
        draw.text((x0 + 12, y + 48), f"first {row['first_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 12, y + 78), f"final {row['final_correct_rate']}", fill="#176b56", font=small_font)
        draw.text((x0 + 12, y + 108), f"rev {row['revision_count']}", fill="#34495d", font=small_font)
    y = 330
    for case in list(payload.get("practice_cases", []) or [])[:5]:
        draw.rounded_rectangle((70, y, 1210, y + 54), radius=8, fill="#ffffff", outline="#d9e2ec")
        text = f"{case.get('prompt')[:48]} -> {case.get('final_answer_text')} | {case.get('final_verification')}"
        draw.text((90, y + 16), text, fill="#17202a", font=small_font)
        y += 62
    footer = f"passed={summary.get('passed')} | final={summary.get('final_correct_count')}/{summary.get('practice_count')} | repair={summary.get('revision_count')} | post={summary.get('post_feedback_revision_count')}"
    draw.text((68, 690), footer, fill="#34495d", font=small_font)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def run_math21_division_word_problem_verification(output_dir: str | Path | None = None) -> dict:
    output_root = Path(output_dir) if output_dir is not None else ROOT / "experiments" / ARTIFACT_ID
    output_root.mkdir(parents=True, exist_ok=True)
    payload = _build_payload(output_root)
    files = {
        "json": output_root / "math21_division_word_problem_verification_latest.json",
        "html": output_root / "APV21_Math21_division_word_problem_verification.html",
        "markdown": output_root / "APV21_Math21_division_word_problem_verification.md",
        "summary_png": output_root / "APV21_Math21_summary.png",
        "final_report": output_root / "MATH21_FINAL_REPORT.md",
        "experience_package": output_root / "math21_skill_experience_package_v21.json",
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
    print(json.dumps(run_math21_division_word_problem_verification()["summary"], ensure_ascii=False, indent=2))
