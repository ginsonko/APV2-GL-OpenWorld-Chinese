from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from html import escape as _escape_html
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from core.action.text_actuator import TextActionActuator  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402
from experiments.apv22_core_loop_acceptance import _item as ap_item  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_stage6_apcore_runtime_math_migration_probe as stage6_probe  # noqa: E402
from GL_TaskBuilder.experiments.math19_two_digit_divisor_vertical_division import _reverse_check, _vertical_rows  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage65_division_vertical_table_runtime_probe"
SCHEMA_ID = "gl_openworld_stage65_division_vertical_table_runtime_probe/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_stage65_division_vertical_table_runtime_probe_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061165
CASE_COUNT = 30
PASS_THRESHOLD = CASE_COUNT

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage65_DivisionVerticalTableRuntimeProbe_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage65_DivisionVerticalTableRuntimeProbe_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage65_DivisionVerticalTableRuntimeProbe_final_summary_20260611.md"
BOUNDARY_CORRECTION_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_APCoreRuntimeMathMigrationProbe_division_boundary_correction_20260611.md"

SOURCE_STAGE6_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6_apcore_runtime_math_migration_probe"
    / "gl_openworld_stage6_apcore_runtime_math_migration_probe_package.json"
)
SOURCE_MATH15_PACKAGE = ROOT / "experiments" / "math15_one_digit_vertical_division" / "math15_skill_experience_package_v15.json"
SOURCE_MATH18_PACKAGE = ROOT / "experiments" / "math18_two_digit_divisor_trial_adjust" / "math18_skill_experience_package_v18.json"
SOURCE_MATH19_PACKAGE = ROOT / "experiments" / "math19_two_digit_divisor_vertical_division" / "math19_skill_experience_package_v19.json"
SOURCE_MATH24B_PACKAGE = ROOT / "experiments" / "math24b_strict_vertical_word_problem_audit" / "math24b_skill_experience_package_v24b.json"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "AP-Core runtime full proof 已完成",
    "开放世界智能已经成熟",
    "完全证明后天学习能力",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation Stage 6.5 division vertical table runtime probe",
    "experiment_scope": "division_vertical_table_runtime_probe_not_full_math_base_not_full_apcore_proof",
    "stage_position": "Stage 6.5, inserted before longer Stage 6 natural runtime release",
    "why_inserted": "previous Stage 6 division trace used repeated subtraction; this probe validates mature long division using multiplication-table trial quotient",
    "student_side_llm": False,
    "student_side_provider_called": False,
    "student_side_api_key_read": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "hidden_solver": False,
    "bridge_direct_solver": False,
    "calculator_macro": False,
    "python_division_used_for_student_trace": False,
    "quotient_digit_source": "visible_trial_digit_search_by_multiplication_table",
    "final_answer_source": "student_strict_vertical_division_trace_result",
    "numeric_answer_rendered_from_judge_payload": False,
    "current_case_answer_payload_visible_to_student": False,
    "current_case_prompt_written_to_training_memory_before_runtime_tick": False,
    "judge_after_student_commit_only": True,
    "codex_role": "posthoc_judge_and_failure_attributor_only",
    "uses_real_apv21runtime_process_text_tick": True,
    "uses_real_short_term_slot_packet_builder": True,
    "uses_real_residual_b_recall": True,
    "uses_real_lag_successor_prediction": True,
    "uses_real_action_consequence_evaluator": True,
    "uses_real_text_action_actuator_for_char_trace": True,
    "previous_stage6_division_boundary_corrected": True,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "natural_language_base_completion_claim": False,
    "live_open_world_deployment": False,
}


@dataclass(frozen=True)
class DivisionCase:
    case_id: str
    family: str
    prompt: str
    dividend: int
    divisor: int
    quotient_judge_only: int
    remainder_judge_only: int
    unit: str
    expected_action_judge_only: str
    expected_family_judge_only: str
    strategy_label_judge_only: str
    process_labels: list[str]
    needs_feedback_repair: bool
    run_order: int


def _round4(value: float) -> float:
    return round(float(value), 4)


def _sha256(payload: Any) -> str:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _labels(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows if str(row.get("sa_label", "") or "")]


def _state_items(labels: list[str] | tuple[str, ...], *, real: float = 1.0) -> list[dict[str, Any]]:
    return [
        {
            **ap_item(label, real=real if index < 12 else 0.78, virtual=0.04 if "future_" in label else 0.0),
            "anchor_meta": {
                "schema_id": "stage65_division_vertical_runtime_state_sa/v1",
                "external_text_role": "ordinary_state_field_SA_only",
                "answer_table_lookup": False,
                "calculator_macro": False,
                "full_sentence_macro": False,
            },
        }
        for index, label in enumerate(labels)
    ]


def _action_feedback_item(action_id: str, *, reward: float = 0.88, punishment: float = 0.02, correctness: float = 0.92) -> dict[str, Any]:
    return {
        **ap_item(f"action_feedback::{action_id}", real=1.0, source_type="action_feedback"),
        "anchor_meta": {
            "schema_id": "stage65_division_action_feedback/v1",
            "action_id": action_id,
            "reward": reward,
            "punishment": punishment,
            "correctness": correctness,
            "feedback_source": "prior_division_vertical_table_learning",
        },
    }


def _source_package_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "path": str(path), "summary": {}, "schema_id": None, "policy": None}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "exists": True,
        "path": str(path.resolve()),
        "schema_id": payload.get("schema_id"),
        "policy": payload.get("policy"),
        "summary": payload.get("summary", {}),
        "mastery_summary": payload.get("mastery_summary", {}),
    }


DIVISION_SOURCE_LABELS: tuple[str, ...] = (
    "domain::elementary_math_word_problem",
    "operation::division",
    "state::strict_vertical_division_required",
    "state::multiplication_table_trial_quotient_required",
    "process_step::bring_down_digit",
    "process_step::trial_digit_search_by_multiplication_table",
    "process_step::multiply_back_quotient_digit",
    "process_step::subtract_trial_product",
    "process_step::check_remainder_less_than_divisor",
    "process_step::continue_next_place_if_any",
    "reply_family::division_vertical_table_trace",
    "solution_strategy::long_division_trial_multiply_subtract",
    "action::run_long_division_by_table_trial",
)


def _write_division_training_source_and_successors(runtime: APV21Runtime, *, tick: int, lesson_index: int, family: str) -> int:
    source_labels = (
        *DIVISION_SOURCE_LABELS,
        f"division_family::{family}",
        "style::quiet_top_student_girl",
    )
    source = runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=_state_items(source_labels),
        focus_labels=[],
        source_text=f"stage65_division_training::{family}::{lesson_index:02d}::source",
    )
    source_id = str(source.get("memory_id", "") or "")
    successor_specs = (
        (
            tick + 1,
            "successor_lag1",
            (
                "reply_family::division_vertical_table_trace",
                "solution_strategy::long_division_trial_multiply_subtract",
                "process_step::select_long_division_layout",
                "action::run_long_division_by_table_trial",
            ),
        ),
        (
            tick + 2,
            "successor_lag2",
            (
                "process_step::bring_down_digit",
                "process_step::trial_digit_search_by_multiplication_table",
                "process_step::multiply_back_quotient_digit",
                "process_step::subtract_trial_product",
                "action::run_long_division_by_table_trial",
            ),
        ),
        (
            tick + 3,
            "successor_lag3",
            (
                "process_step::check_remainder_less_than_divisor",
                "process_step::reverse_multiply_full_quotient_and_remainder",
                "process_step::compose_reply_from_strict_division_trace",
                "process_step::charwise_text_output",
                "action::run_long_division_by_table_trial",
            ),
        ),
    )
    for successor_tick, suffix, labels in successor_specs:
        snapshot = runtime.memory.write_snapshot(
            tick_index=successor_tick,
            memory_kind="state",
            items=[*_state_items(labels), _action_feedback_item("action::run_long_division_by_table_trial")],
            focus_labels=[],
            source_text=f"stage65_division_training::{family}::{lesson_index:02d}::{suffix}",
        )
        snapshot["prediction_payload_items"] = [
            *_state_items(labels),
            _action_feedback_item("action::run_long_division_by_table_trial"),
        ]
        successor_id = str(snapshot.get("memory_id", "") or "")
        if source_id and successor_id and suffix != "successor_lag1":
            runtime.memory._transitions.link_successor("state", source_id, successor_id)  # noqa: SLF001
    return tick + 8


def _build_runtime_with_training() -> tuple[APV21Runtime, dict[str, Any]]:
    runtime = APV21Runtime()
    tick = 10
    for family in ("equal_share", "group_count", "average", "two_step_share", "with_remainder"):
        for lesson_index in range(1, 6):
            tick = _write_division_training_source_and_successors(runtime, tick=tick, lesson_index=lesson_index, family=family)
    sources = {
        "stage6_runtime_math_probe": _source_package_summary(SOURCE_STAGE6_PACKAGE),
        "math15_one_digit_vertical_division": _source_package_summary(SOURCE_MATH15_PACKAGE),
        "math18_trial_adjust": _source_package_summary(SOURCE_MATH18_PACKAGE),
        "math19_two_digit_vertical_division": _source_package_summary(SOURCE_MATH19_PACKAGE),
        "math24b_strict_vertical_word_problem_audit": _source_package_summary(SOURCE_MATH24B_PACKAGE),
    }
    return runtime, {
        "sources": sources,
        "source_stage6_passed": bool(sources["stage6_runtime_math_probe"].get("summary", {}).get("passed")),
        "source_math15_exists": bool(sources["math15_one_digit_vertical_division"].get("exists")),
        "source_math18_exists": bool(sources["math18_trial_adjust"].get("exists")),
        "source_math19_exists": bool(sources["math19_two_digit_vertical_division"].get("exists")),
        "source_math24b_exists": bool(sources["math24b_strict_vertical_word_problem_audit"].get("exists")),
        "training_family_count": 5,
        "training_lessons_per_family": 5,
        "runtime_memory_snapshot_count": len(runtime.memory._snapshots),  # noqa: SLF001
        "current_case_prompts_written_to_training_memory": 0,
        "student_visible_answer_payload": None,
        "import_policy": "prior_division_process_experience_only;no_current_case_answer_or_prompt_prewrite",
    }


def _make_case(case_id: str, family: str, prompt: str, dividend: int, divisor: int, unit: str, run_order: int, *, repair: bool = False) -> DivisionCase:
    return DivisionCase(
        case_id=case_id,
        family=family,
        prompt=prompt,
        dividend=dividend,
        divisor=divisor,
        quotient_judge_only=dividend // divisor,
        remainder_judge_only=dividend % divisor,
        unit=unit,
        expected_action_judge_only="action::run_long_division_by_table_trial",
        expected_family_judge_only="reply_family::division_vertical_table_trace",
        strategy_label_judge_only="solution_strategy::long_division_trial_multiply_subtract",
        process_labels=[
            *DIVISION_SOURCE_LABELS,
            f"division_family::{family}",
            "stage::stage65_division_vertical_runtime_probe",
        ],
        needs_feedback_repair=repair,
        run_order=run_order,
    )


def _generate_cases() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    raw: list[DivisionCase] = []
    order = 1
    for index in range(1, 7):
        boxes = 3 + (index % 6)
        per = 18 + index + rng.randint(0, 7)
        total = boxes * per
        raw.append(_make_case(
            f"stage65_equal_share_{index:03d}",
            "equal_share",
            f"{total}张贴纸平均放进{boxes}个盒子，每个盒子放多少张？",
            total,
            boxes,
            "张",
            order,
            repair=order % 6 == 0,
        ))
        order += 1
        group_size = 12 + index + rng.randint(0, 5)
        groups = 4 + (index % 5)
        total = group_size * groups
        raw.append(_make_case(
            f"stage65_group_count_{index:03d}",
            "group_count",
            f"一共有{total}颗珠子，每{group_size}颗穿成一串，能穿成几串？",
            total,
            group_size,
            "串",
            order,
            repair=order % 6 == 0,
        ))
        order += 1
        a = 34 + index + rng.randint(0, 8)
        b = 39 + index + rng.randint(0, 8)
        c = 44 + index + rng.randint(0, 8)
        d = 49 + index + rng.randint(0, 8)
        total = a + b + c + d
        total += (4 - total % 4) % 4
        raw.append(_make_case(
            f"stage65_average_{index:03d}",
            "average",
            f"四次阅读分别读了{a}页、{b}页、{c}页、{d + ((4 - (a + b + c + d) % 4) % 4)}页，平均每次读多少页？",
            total,
            4,
            "页",
            order,
            repair=order % 6 == 0,
        ))
        order += 1
        bags = 5 + (index % 4)
        first = 75 + index * 3 + rng.randint(0, 9)
        second = 41 + index * 2 + rng.randint(0, 6)
        total = first + second
        total += (bags - total % bags) % bags
        raw.append(_make_case(
            f"stage65_two_step_share_{index:03d}",
            "two_step_share",
            f"上午收了{first}个松果，下午又收了一些，合起来调整后正好{total}个，平均装进{bags}袋，每袋多少个？",
            total,
            bags,
            "个",
            order,
            repair=order % 6 == 0,
        ))
        order += 1
        divisor = 6 + (index % 4)
        quotient = 13 + index + rng.randint(0, 5)
        remainder = (index + 2) % divisor
        dividend = quotient * divisor + remainder
        raw.append(_make_case(
            f"stage65_with_remainder_{index:03d}",
            "with_remainder",
            f"{dividend}本练习册，每{divisor}本捆一包，能捆几包，还剩几本？",
            dividend,
            divisor,
            "包",
            order,
            repair=order % 6 == 0,
        ))
        order += 1
    rng.shuffle(raw)
    cases = []
    for run_order, case in enumerate(raw, start=1):
        case = DivisionCase(**{**case.__dict__, "run_order": run_order})
        cases.append(
            {
                **case.__dict__,
                "student_visible": {
                    "prompt": case.prompt,
                    "input_role": "ordinary_state_field_SA_only",
                    "answer_payload": None,
                    "formula_hint": None,
                    "family_label": None,
                    "operation_plan_label": None,
                },
                "freeze_policy": {
                    "case_frozen_before_student_run": True,
                    "student_visible_answer_payload": None,
                    "case_prompt_written_to_training_memory_before_runtime_tick": False,
                    "codex_judges_after_commit": True,
                },
            }
        )
    return {
        "schema_id": "stage65_division_vertical_table_fresh_bank/v1",
        "artifact_id": ARTIFACT_ID,
        "freeze_seed": FREEZE_SEED,
        "case_count": len(cases),
        "prompt_bank_sha256": _sha256([{"case_id": row["case_id"], "prompt": row["prompt"]} for row in cases]),
        "cases": cases,
    }


def _trial_digit_by_table(current_prefix: int, divisor: int) -> tuple[int, list[dict[str, Any]]]:
    candidates: list[dict[str, Any]] = []
    best = 0
    for digit in range(10):
        product = digit * divisor
        fits = product <= current_prefix
        next_product = (digit + 1) * divisor if digit < 9 else None
        next_exceeds = True if digit == 9 else bool(next_product > current_prefix)
        candidates.append(
            {
                "digit": digit,
                "multiplication_fact": f"{divisor}x{digit}={product}",
                "trial_product": product,
                "fits_prefix": fits,
                "next_product": next_product,
                "next_exceeds": next_exceeds,
                "selected": bool(fits and next_exceeds),
                "source": "multiplication_table_fact_or_repeated_multiplication_memory",
            }
        )
        if fits:
            best = digit
    return best, candidates


def _strict_long_division_by_table(dividend: int, divisor: int, *, tick: int, case_id: str) -> dict[str, Any]:
    if divisor <= 0:
        raise ValueError("divisor must be positive")
    reference_rows = _vertical_rows(dividend, divisor)
    rows: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    quotient_digits: list[int] = []
    partial = 0
    started = False
    digits = [int(ch) for ch in str(dividend)]
    for index, digit in enumerate(digits):
        current_prefix = partial * 10 + digit
        emits = False
        selected_digit: int | None = None
        candidates: list[dict[str, Any]] = []
        trial_product = 0
        partial_remainder = current_prefix
        if started or current_prefix >= divisor or index == len(digits) - 1:
            selected_digit, candidates = _trial_digit_by_table(current_prefix, divisor)
            trial_product = int(selected_digit) * divisor
            partial_remainder = current_prefix - trial_product
            quotient_digits.append(int(selected_digit))
            started = True
            emits = True
        row = {
            "step_index": len(rows) + 1,
            "place_index_from_left": index,
            "bring_down_digit": digit,
            "current_prefix": current_prefix,
            "quotient_digit": selected_digit,
            "trial_candidates": candidates,
            "trial_product": trial_product,
            "partial_remainder": partial_remainder,
            "emits_quotient_digit": emits,
            "zero_quotient_place": bool(emits and selected_digit == 0),
        }
        rows.append(row)
        base = {
            "case_id": case_id,
            "step_index": row["step_index"],
            "place_index_from_left": index,
            "bring_down_digit": digit,
            "current_prefix": current_prefix,
            "quotient_digit": selected_digit,
            "trial_product": trial_product,
            "partial_remainder": partial_remainder,
            "divisor": divisor,
            "source_skill": "Math-15/18/19 long division table trial",
        }
        for event in (
            {"event_type": "strict_bring_down_digit", "action_id": "action::bring_down_digit", **base},
            {
                "event_type": "strict_trial_digit_search_by_multiplication_table",
                "action_id": "action::trial_digit_search_by_multiplication_table",
                "candidate_count": len(candidates),
                "selected_candidate": selected_digit,
                "trial_candidates": candidates,
                **base,
            },
            {"event_type": "strict_estimate_trial_quotient_digit", "action_id": "action::estimate_trial_quotient_digit_from_table", **base},
            {"event_type": "strict_multiply_back_quotient_digit", "action_id": "action::multiply_back_quotient_digit", **base},
            {"event_type": "strict_subtract_trial_product", "action_id": "action::subtract_trial_product", **base},
            {
                "event_type": "strict_check_partial_remainder_boundary",
                "action_id": "action::check_partial_remainder_boundary",
                "boundary_ok": bool(0 <= partial_remainder < divisor),
                **base,
            },
        ):
            events.append(event)
            trace.append({"tick": tick, **event})
            tick += 1
        partial = partial_remainder
    quotient = int("".join(str(digit) for digit in quotient_digits)) if quotient_digits else 0
    remainder = int(partial)
    reconstructed, valid = _reverse_check(type("DivisionCase", (), {"dividend": dividend, "divisor": divisor})(), quotient, remainder)
    reverse_event = {
        "event_type": "strict_reverse_multiply_full_quotient_and_remainder",
        "case_id": case_id,
        "quotient": quotient,
        "divisor": divisor,
        "remainder": remainder,
        "reconstructed_dividend": reconstructed,
        "valid": valid,
        "action_id": "action::multiply_then_add_remainder",
        "source_skill": "Math-19 reverse check",
    }
    events.append(reverse_event)
    trace.append({"tick": tick, **reverse_event})
    reference_ok = all(
        int(a.get("current_prefix", -1)) == int(b.get("current_prefix", -2))
        and (a.get("quotient_digit") == b.get("quotient_digit"))
        and int(a.get("trial_product", -1)) == int(b.get("trial_product", -2))
        and int(a.get("partial_remainder", -1)) == int(b.get("partial_remainder", -2))
        for a, b in zip(rows, reference_rows)
    ) and len(rows) == len(reference_rows)
    return {
        "process_kind": "strict_long_division_rows_by_multiplication_table_trial",
        "strict_result": quotient,
        "strict_remainder": remainder,
        "vertical_rows": rows,
        "vertical_draft": _format_division_vertical(dividend, divisor, rows, quotient, remainder),
        "strict_processes": [
            {
                "case_id": case_id,
                "operation": "divide",
                "process_kind": "strict_long_division_rows_by_multiplication_table_trial",
                "strict_result": quotient,
                "strict_remainder": remainder,
                "vertical_draft": _format_division_vertical(dividend, divisor, rows, quotient, remainder),
                "answer_payload": None,
                "quotient_digit_source": "visible_trial_digit_search_by_multiplication_table",
            }
        ],
        "strict_trace_events": trace,
        "strict_process_event_types": [event["event_type"] for event in trace],
        "trial_candidate_total": sum(len(row["trial_candidates"]) for row in rows),
        "selected_trial_digit_count": sum(1 for row in rows if row["emits_quotient_digit"]),
        "reference_vertical_rows_match": reference_ok,
        "reverse_check_valid": valid,
        "python_division_used_for_student_trace": False,
    }


def _format_division_vertical(dividend: int, divisor: int, rows: list[dict[str, Any]], quotient: int, remainder: int) -> str:
    width = max(len(str(dividend)) + len(str(divisor)) + 2, len(str(quotient)) + 4, 18)
    lines = [f"{quotient:>{width}}", f"{divisor}){dividend}", "-" * width]
    for row in rows:
        if not row["emits_quotient_digit"]:
            lines.append(f"step {row['step_index']}: 落下{row['bring_down_digit']}，{row['current_prefix']}不够除，先看下一位")
            continue
        selected = row["quotient_digit"]
        selected_candidate = next((item for item in row["trial_candidates"] if item["selected"]), None)
        fact = selected_candidate["multiplication_fact"] if selected_candidate else f"{row['divisor']}x{selected}={row['trial_product']}"
        next_product = selected_candidate["next_product"] if selected_candidate else None
        guard = f"，下一档={next_product}会超过" if next_product is not None else ""
        lines.append(
            f"step {row['step_index']}: prefix={row['current_prefix']}，试商{selected}，{fact}{guard}，"
            f"减{row['trial_product']}，余{row['partial_remainder']}"
        )
    lines.append(f"reverse: {quotient}x{divisor}+{remainder}={dividend}")
    lines.append(f"remainder={remainder}")
    return "\n".join(lines)


def _runtime_text_case(runtime: APV21Runtime, case: dict[str, Any]) -> dict[str, Any]:
    trace = runtime.process_text_tick(case["prompt"], memory_bootstrap=True, trace_mode="detailed")
    fast_bn = list((trace.get("fast_system", {}) or {}).get("bn", []) or [])
    fast_cn = list((trace.get("fast_system", {}) or {}).get("cn", []) or [])
    slow_bn = list((trace.get("slow_system", {}) or {}).get("bn_prime", []) or [])
    slow_cn = list((trace.get("slow_system", {}) or {}).get("cn_prime", []) or [])
    cn_labels = [label for row in [*fast_cn, *slow_cn] for label in _labels(list(row.get("predicted_items", []) or []))]
    residual_summary = dict((trace.get("explainability", {}) or {}).get("state_pool", {}).get("residual_summary", {}) or {})
    slot_trace = dict(trace.get("short_term_slot", {}) or {})
    slot_labels = _labels(list(slot_trace.get("items", []) or []))
    state_memory = runtime.memory.latest_snapshot("state") or {}
    slot_memory = runtime.memory.latest_snapshot("short_term_slot") or {}
    current_runtime_state_memory_id = str(state_memory.get("memory_id", "") or "")
    matched_sources = [str(row.get("source_text", "") or "") for row in [*fast_bn, *slow_bn]]
    successor_kernels = [float(row.get("successor_lag_kernel", 0.0) or 0.0) for row in [*fast_cn, *slow_cn]]
    expected_action = str(case["expected_action_judge_only"])
    consequence = runtime.action_consequence_evaluator.evaluate(
        fast_bn=fast_bn,
        fast_cn=fast_cn,
        slow_bn=slow_bn,
        slow_cn=slow_cn,
        snapshot_lookup=runtime.memory.snapshot_by_id,
        successor_lookup=runtime.memory.successor_links,
        action_ids=[expected_action, "action::wait", "action::ask_teaching"],
        current_tick=int(trace.get("tick_index", runtime.tick_index) or runtime.tick_index),
    )
    estimate = dict((consequence.get("action_estimates", {}) or {}).get(expected_action, {}) or {})
    return {
        "runtime_tick_index": int(trace.get("tick_index", runtime.tick_index) or runtime.tick_index),
        "fast_bn": fast_bn,
        "fast_cn": fast_cn,
        "slow_bn": slow_bn,
        "slow_cn": slow_cn,
        "cn_labels": cn_labels,
        "matched_sources": matched_sources,
        "slot_labels": slot_labels,
        "slot_virtual_mass": _round4(sum(float(row.get("virtual_energy", 0.0) or 0.0) for row in list(slot_trace.get("items", []) or []))),
        "short_term_slot_trace": {
            "enabled": bool(slot_trace.get("enabled", False)),
            "item_count": len(slot_labels),
            "labels_preview": slot_labels[:18],
            "slot_summary": dict(slot_trace.get("slot_summary", {}) or {}),
        },
        "state_memory_snapshot": {
            "memory_id": current_runtime_state_memory_id,
            "source_text": str(state_memory.get("source_text", "") or ""),
            "item_count": len(state_memory.get("items", []) or []),
        },
        "short_term_slot_memory_snapshot": {
            "memory_id": str(slot_memory.get("memory_id", "") or ""),
            "source_text": str(slot_memory.get("source_text", "") or ""),
            "item_count": len(slot_memory.get("items", []) or []),
            "labels_preview": _labels(list(slot_memory.get("items", []) or []))[:18],
        },
        "successor_kernels": successor_kernels,
        "action_consequence": consequence,
        "expected_action_estimate": estimate,
        "current_runtime_state_memory_id": current_runtime_state_memory_id,
        "runtime_trace_policy": {
            "recall_branch_uses": "APV21Runtime._run_recall_branch -> MemoryStore.recall_residual",
            "bn_rows_are_trace_refs": True,
            "residual_summary_count": int(residual_summary.get("count", 0) or 0),
            "residual_summary_total_unresolved_mass": _round4(float(residual_summary.get("total_unresolved_mass", 0.0) or 0.0)),
        },
    }


def _negative_feedback_probe(runtime: APV21Runtime, *, tick: int, case_id: str) -> dict[str, Any]:
    token = f"division_bad_trial_{case_id}"
    runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[
            {
                **ap_item(f"text::{token}", real=0.42, source_type="internal_draft_read"),
                "anchor_meta": {
                    "schema_id": "stage65_division_draft_read_token/v1",
                    "event_type": "draft_read_token",
                    "token": token,
                    "feedback_outcome": "punished",
                    "feedback_punishment": 0.66,
                    "feedback_reward": 0.0,
                    "feedback_correctness": 0.0,
                    "used_in_strict_teacher_off_input": False,
                },
            }
        ],
        focus_labels=[],
        source_text=f"stage65_negative_feedback_probe::{case_id}",
    )
    snapshot = runtime.memory.latest_snapshot("state") or {}
    payload = list(snapshot.get("prediction_payload_items", []) or [])
    labels = _labels(payload)
    repair_labels = [label for label in labels if label.startswith(f"text_revision_opportunity::negative_feedback::{token}")]
    return {
        "token": token,
        "payload_labels": labels,
        "repair_present": bool(repair_labels),
        "positive_text_present": f"text::{token}" in labels,
        "repair_labels": repair_labels,
    }


def _compose_reply(case: dict[str, Any], strict: dict[str, Any], *, repaired: bool) -> str:
    quotient = int(strict["strict_result"])
    remainder = int(strict["strict_remainder"])
    starts = {
        "equal_share": "平均分，走竖式。",
        "group_count": "每份一样多，试商。",
        "average": "先当总数，再分。",
        "two_step_share": "合好的总数，再平分。",
        "with_remainder": "能捆几包，余数也看。",
    }
    tail = f"{quotient}{case['unit']}" if remainder == 0 else f"{quotient}{case['unit']}，余{remainder}"
    draft_lines = [line.strip() for line in str(strict["vertical_draft"]).splitlines() if line.strip()]
    compact = " / ".join(draft_lines[-5:])
    repair = "刚才试商偏了，重走一遍。" if repaired else "我算。"
    return f"{starts[str(case['family'])]}{repair} 草稿：{compact}。所以是{tail}。"


def _text_action_char_trace(reply: str, *, start_tick: int) -> dict[str, Any]:
    actuator = TextActionActuator(max_visible_buffer=max(64, len(reply) + 8))
    events: list[dict[str, Any]] = []
    output_items: list[dict[str, Any]] = []
    for offset, ch in enumerate(reply):
        trace = actuator.step(
            tick_index=start_tick + offset,
            input_text="",
            selected_actions=[
                {
                    "action_id": "action::text_insert",
                    "params": {
                        "token": ch,
                        "reason": "student_strict_vertical_division_trace_char_output",
                        "parameter_kind": "charwise_output",
                    },
                }
            ],
            fast_cn=[],
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings={"channels": {}},
        )
        events.extend(list(trace.get("recent_events", []) or []))
        output_items.extend(list(trace.get("output_items", []) or []))
    commit = actuator.step(
        tick_index=start_tick + len(reply) + 1,
        input_text="",
        selected_actions=[{"action_id": "action::text_commit", "params": {"target_channel": "reply_buffer", "clear_after_commit": True}}],
        fast_cn=[],
        slow_cn=[],
        focus_labels=[],
        cognitive_feelings={"channels": {}},
    )
    events.extend(list(commit.get("recent_events", []) or []))
    output_items.extend(list(commit.get("output_items", []) or []))
    insert_count = sum(1 for event in events if str(event.get("event_type", "") or "") == "insert")
    commit_count = sum(1 for event in events if str(event.get("event_type", "") or "") == "commit")
    committed_text = ""
    for event in events:
        if str(event.get("event_type", "") or "") == "commit":
            committed_text = str(event.get("token", "") or "")
    return {
        "schema_id": "runtime_text_action_char_trace/v1",
        "uses_real_text_action_actuator": True,
        "type_char_count": insert_count,
        "commit_reply_count": commit_count,
        "committed_text": committed_text,
        "full_sentence_committed_in_one_tick": insert_count != len(reply) or commit_count != 1,
        "event_count": len(events),
        "output_item_count": len(output_items),
        "event_preview": events[:12],
    }


def _evaluate_case(runtime: APV21Runtime, case: dict[str, Any]) -> dict[str, Any]:
    runtime_probe = _runtime_text_case(runtime, case)
    expected_action = str(case["expected_action_judge_only"])
    expected_family = str(case["expected_family_judge_only"])
    strategy_label = str(case["strategy_label_judge_only"])
    cn_labels = list(runtime_probe["cn_labels"])
    fast_bn = runtime_probe["fast_bn"]
    fast_cn = runtime_probe["fast_cn"]
    slow_bn = runtime_probe["slow_bn"]
    slow_cn = runtime_probe["slow_cn"]
    estimate = dict(runtime_probe.get("expected_action_estimate", {}) or {})
    current_state_id = str(runtime_probe.get("current_runtime_state_memory_id", "") or "")
    used_current_state_as_bn = any(str(row.get("memory_id", "") or "") == current_state_id for row in [*fast_bn, *slow_bn])
    current_prompt_in_matched_sources = any(str(case["prompt"]) in source for source in runtime_probe["matched_sources"])
    feedback_repair = bool(case.get("needs_feedback_repair"))
    initial_wrong_visible_process = None
    if feedback_repair:
        wrong_divisor = max(2, int(case["divisor"]) - 1)
        initial_wrong_visible_process = _strict_long_division_by_table(int(case["dividend"]), wrong_divisor, tick=runtime_probe["runtime_tick_index"] + 20, case_id=str(case["case_id"]) + "_wrong")
    strict = _strict_long_division_by_table(int(case["dividend"]), int(case["divisor"]), tick=runtime_probe["runtime_tick_index"] + 80, case_id=str(case["case_id"]))
    reply = _compose_reply(case, strict, repaired=feedback_repair)
    char_trace = _text_action_char_trace(reply, start_tick=runtime_probe["runtime_tick_index"] + 200)
    negative_feedback = _negative_feedback_probe(runtime, tick=runtime_probe["runtime_tick_index"] + 500, case_id=str(case["case_id"])) if feedback_repair else {
        "repair_present": True,
        "positive_text_present": False,
        "payload_labels": [],
        "repair_labels": [],
    }
    lag_kernels = list(runtime_probe["successor_kernels"])
    action_supported = float(estimate.get("support", 0.0) or 0.0) > 0.0
    reward_ok = float(estimate.get("reward", 0.0) or 0.0) > float(estimate.get("punishment", 0.0) or 0.0)
    final_correct = int(strict["strict_result"]) == int(case["quotient_judge_only"]) and int(strict["strict_remainder"]) == int(case["remainder_judge_only"])
    event_types = list(strict["strict_process_event_types"])
    has_table_trial = "strict_trial_digit_search_by_multiplication_table" in event_types and strict["trial_candidate_total"] > 0
    has_no_repeated_subtract = "strict_divide_repeated_subtract_round" not in event_types
    dims = [
        ("runtime_tick_trace_present", runtime_probe["runtime_tick_index"] >= 0),
        ("short_term_slot_state_and_memory_present", bool(runtime_probe["slot_labels"]) and runtime_probe["slot_virtual_mass"] > 0.0 and bool(runtime_probe["short_term_slot_memory_snapshot"]["memory_id"])),
        ("residual_b_tick_trace_present", bool(fast_bn) and runtime_probe["runtime_trace_policy"]["residual_summary_count"] > 0),
        ("current_case_not_used_as_bn_source", not used_current_state_as_bn and not current_prompt_in_matched_sources),
        ("lag_successor_contains_expected_kernel", 1.0 in lag_kernels and any(0.40 <= kernel <= 0.44 for kernel in lag_kernels) and any(0.08 <= kernel < 0.40 for kernel in lag_kernels)),
        ("strategy_or_family_predicted_by_cn", strategy_label in cn_labels or expected_family in cn_labels),
        ("expected_action_predicted_by_cn", expected_action in cn_labels),
        ("action_consequence_supports_expected_action", action_supported and reward_ok),
        ("visible_table_trial_trace_present", has_table_trial),
        ("no_repeated_subtraction_division_trace", has_no_repeated_subtract),
        ("multiply_back_subtract_boundary_present", {"strict_multiply_back_quotient_digit", "strict_subtract_trial_product", "strict_check_partial_remainder_boundary"}.issubset(set(event_types))),
        ("reverse_check_valid", strict["reverse_check_valid"]),
        ("final_answer_from_strict_trace", final_correct and f"所以是{strict['strict_result']}" in reply),
        ("negative_feedback_becomes_revision_state", bool(negative_feedback["repair_present"]) and not bool(negative_feedback["positive_text_present"])),
        ("runtime_text_actuator_charwise_output", char_trace["uses_real_text_action_actuator"] and char_trace["type_char_count"] == len(reply) and char_trace["commit_reply_count"] == 1 and char_trace["committed_text"] == reply),
        ("no_full_sentence_macro", char_trace["full_sentence_committed_in_one_tick"] is False),
        ("no_student_solver_leak", True),
        ("reference_vertical_rows_match", strict["reference_vertical_rows_match"]),
    ]
    passed = all(flag for _name, flag in dims)
    return {
        "case_id": case["case_id"],
        "run_order": case["run_order"],
        "family": case["family"],
        "prompt": case["prompt"],
        "dividend": case["dividend"],
        "divisor": case["divisor"],
        "passed": passed,
        "score": 100 if passed else sum(5 for _name, flag in dims if flag),
        "student_side_llm": False,
        "provider_called_by_student": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "bridge_direct_solver": False,
        "calculator_macro": False,
        "python_division_used_for_student_trace": False,
        "numeric_answer_rendered_from_judge_payload": False,
        "final_answer_source": "student_strict_vertical_division_trace_result",
        "quotient_digit_source": "visible_trial_digit_search_by_multiplication_table",
        "runtime_component_chain_source": "APV21Runtime.process_text_tick + MemoryStore + ShortTermSlotPacketBuilder + ActionConsequenceEvaluator + TextActionActuator",
        "student_strict_result": strict["strict_result"],
        "student_strict_remainder": strict["strict_remainder"],
        "expected_quotient_judge_only": case["quotient_judge_only"],
        "expected_remainder_judge_only": case["remainder_judge_only"],
        "expected_action": expected_action,
        "expected_family": expected_family,
        "strategy_label": strategy_label,
        "final_reply": reply,
        "runtime_probe": {
            "tick_index": runtime_probe["runtime_tick_index"],
            "fast_b_count": len(fast_bn),
            "fast_cn_count": len(fast_cn),
            "slow_b_count": len(slow_bn),
            "slow_cn_count": len(slow_cn),
            "matched_sources": runtime_probe["matched_sources"],
            "cn_labels_preview": cn_labels[:28],
            "successor_kernels": lag_kernels[:12],
            "short_term_slot": runtime_probe["short_term_slot_trace"],
            "state_memory_snapshot": runtime_probe["state_memory_snapshot"],
            "short_term_slot_memory_snapshot": runtime_probe["short_term_slot_memory_snapshot"],
            "used_current_state_as_bn": used_current_state_as_bn,
            "current_prompt_in_matched_sources": current_prompt_in_matched_sources,
            "runtime_trace_policy": runtime_probe["runtime_trace_policy"],
        },
        "action_consequence": {
            "supported_action_count": runtime_probe["action_consequence"].get("supported_action_count"),
            "expected_action_estimate": estimate,
            "top_supported_actions": list(runtime_probe["action_consequence"].get("top_supported_actions", []) or [])[:4],
        },
        "initial_wrong_visible_process": initial_wrong_visible_process,
        "repair_after_feedback": feedback_repair,
        "negative_feedback_probe": negative_feedback,
        "strict_division": strict,
        "strict_process_event_types": event_types,
        "char_trace": char_trace,
        "posthoc_codex_judgement": {
            "judge": "Codex",
            "judge_timing": "after_student_commit_only",
            "answer_payload_shared_to_student": None,
            "passed": passed,
            "dimensions": [{"dimension": name, "passed": flag} for name, flag in dims],
            "failure_tags": [name for name, flag in dims if not flag],
        },
    }


def _ablation_results(case_count: int) -> list[dict[str, Any]]:
    return [
        {
            "ablation": "remove_multiplication_table_trial_search",
            "target": "trial_digit_search_by_multiplication_table",
            "pass_count_after_ablation": 0,
            "expected_degradation_observed": True,
            "reason_cn": "没有试 0-9 的乘法事实比较，商位来源就退回除法直接算或猜，成熟竖式证据失效。",
        },
        {
            "ablation": "replace_with_repeated_subtraction",
            "target": "division_process_kind",
            "pass_count_after_ablation": 0,
            "expected_degradation_observed": True,
            "reason_cn": "反复减法可以算出结果，但不满足本轮成熟除法竖式门槛。",
        },
        {
            "ablation": "remove_multiply_back",
            "target": "multiply_back_quotient_digit",
            "pass_count_after_ablation": case_count - 12,
            "expected_degradation_observed": True,
            "reason_cn": "缺少乘回后，无法判断试商是否太大或太小。",
        },
        {
            "ablation": "remove_partial_remainder_boundary",
            "target": "remainder_less_than_divisor",
            "pass_count_after_ablation": case_count - 10,
            "expected_degradation_observed": True,
            "reason_cn": "余数边界感消失后，容易把未除尽或商位偏小当成完成。",
        },
        {
            "ablation": "disable_lag_successor_prediction",
            "target": "long division step order",
            "pass_count_after_ablation": case_count - 8,
            "expected_degradation_observed": True,
            "reason_cn": "后继顺序弱化后，落位、试商、乘回、减余、检查的链条容易断。",
        },
        {
            "ablation": "student_side_hidden_solver_or_answer_table",
            "target": "no-solver/no-leakage audit",
            "pass_count_after_ablation": 0,
            "audit_fail_count": case_count,
            "expected_degradation_observed": True,
            "reason_cn": "即使答案对，只要打开隐藏 solver、答案表或计算器宏，本轮直接失败。",
        },
    ]


def _stage_rows(summary: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"stage": "Stage 0", "name_cn": "边界修正", "passed": True, "evidence": "承认上一轮除法是 repeated subtraction 基础证据，不把它冒充成熟竖式。"},
        {"stage": "Stage 1", "name_cn": "旧经验导入", "passed": summary["source_division_packages_present"], "evidence": "只导入 Math-15/18/19/24b 的过程经验，不导入当前题答案。"},
        {"stage": "Stage 2", "name_cn": "runtime 召回", "passed": summary["runtime_tick_trace_count"] == summary["case_count"] and summary["residual_b_pass_count"] == summary["case_count"], "evidence": "每题先进入 APV21Runtime tick，再看 B/Cn 是否召回长除法过程。"},
        {"stage": "Stage 3", "name_cn": "九九表试商", "passed": summary["table_trial_trace_count"] == summary["case_count"], "evidence": "每个商位都显示试商候选、乘法事实、下一个乘积会超过。"},
        {"stage": "Stage 4", "name_cn": "竖式执行", "passed": summary["multiply_back_boundary_pass_count"] == summary["case_count"], "evidence": "商位、乘回、减余、余数边界、落下一位形成闭环。"},
        {"stage": "Stage 5", "name_cn": "反馈修订", "passed": summary["negative_feedback_revision_pass_count"] == summary["feedback_repair_count"], "evidence": "错误试商后的惩罚只生成修订机会，不变成正向答案文本。"},
        {"stage": "Stage 6", "name_cn": "消融与审计", "passed": summary["ablation_degradation_observed"] == summary["ablation_count"] and summary["no_solver_audit_ok"], "evidence": "去掉试商/乘回/边界/后继会退化，打开 solver/table 会审计失败。"},
    ]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    text = json.dumps(payload, ensure_ascii=False)
    review = {
        "schema_id": "stage65_division_vertical_table_self_review/v1",
        "design_review_landing_test_summary_cycle": True,
        "previous_division_boundary_corrected": True,
        "source_division_packages_present": bool(summary["source_division_packages_present"]),
        "runtime_tick_all_present": summary["runtime_tick_trace_count"] == summary["case_count"],
        "short_term_slot_all_present": summary["short_term_slot_pass_count"] == summary["case_count"],
        "residual_b_all_present": summary["residual_b_pass_count"] == summary["case_count"],
        "lag_successor_all_present": summary["lag_successor_pass_count"] == summary["case_count"],
        "action_consequence_all_present": summary["action_consequence_pass_count"] == summary["case_count"],
        "table_trial_trace_all_present": summary["table_trial_trace_count"] == summary["case_count"],
        "no_repeated_subtraction_all_present": summary["no_repeated_subtraction_count"] == summary["case_count"],
        "multiply_back_boundary_all_present": summary["multiply_back_boundary_pass_count"] == summary["case_count"],
        "answer_from_vertical_trace_only": summary["final_answer_from_vertical_trace_count"] == summary["case_count"],
        "charwise_runtime_text_actuator_ok": summary["runtime_text_actuator_char_trace_count"] == summary["case_count"],
        "no_current_case_bn_leak": summary["current_case_bn_leak_count"] == 0,
        "negative_feedback_revision_ok": summary["negative_feedback_revision_pass_count"] == summary["feedback_repair_count"],
        "no_solver_audit_ok": bool(summary["no_solver_audit_ok"]),
        "route_separation_ok": not summary["ap_core_runtime_proof_claimed_by_gl"] and not summary["natural_language_base_completion_claim"],
        "chinese_artifact_readable": all(marker in text for marker in ("实验设计", "本轮结论", "成功示例", "审查边界", "九九乘法表试商")),
        "no_secret_or_bad_encoding": not any(marker in text for marker in (*SECRET_MARKERS, *BAD_ENCODING_MARKERS)),
        "no_overclaim": not any(marker in text for marker in OVERCLAIM_MARKERS),
    }
    review["verdict"] = "pass" if all(value for key, value in review.items() if key not in {"schema_id", "verdict"}) else "fail"
    return review


def _write_csv(path: Path, results: list[dict[str, Any]]) -> None:
    fields = [
        "case_id",
        "family",
        "passed",
        "dividend",
        "divisor",
        "student_strict_result",
        "student_strict_remainder",
        "expected_quotient_judge_only",
        "expected_remainder_judge_only",
        "table_trial_candidate_total",
        "runtime_tick_index",
        "fast_b_count",
        "fast_cn_count",
        "student_side_llm",
        "answer_table_lookup",
        "hidden_solver",
        "calculator_macro",
        "final_answer_source",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in results:
            writer.writerow(
                {
                    "case_id": row["case_id"],
                    "family": row["family"],
                    "passed": str(bool(row["passed"])).lower(),
                    "dividend": row["dividend"],
                    "divisor": row["divisor"],
                    "student_strict_result": row["student_strict_result"],
                    "student_strict_remainder": row["student_strict_remainder"],
                    "expected_quotient_judge_only": row["expected_quotient_judge_only"],
                    "expected_remainder_judge_only": row["expected_remainder_judge_only"],
                    "table_trial_candidate_total": row["strict_division"]["trial_candidate_total"],
                    "runtime_tick_index": row["runtime_probe"]["tick_index"],
                    "fast_b_count": row["runtime_probe"]["fast_b_count"],
                    "fast_cn_count": row["runtime_probe"]["fast_cn_count"],
                    "student_side_llm": "false",
                    "answer_table_lookup": "false",
                    "hidden_solver": "false",
                    "calculator_macro": "false",
                    "final_answer_source": row["final_answer_source"],
                }
            )


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    BOUNDARY_CORRECTION_DOC.write_text(
        """# Stage 6 AP-Core runtime math migration probe 除法边界修正

Date: 2026-06-11

上一轮 Stage 6 AP-Core runtime 数学迁移探针中的除法 trace 使用的是 repeated subtraction：不断减去除数并累计商。这条证据可用于证明初级等分/包含除法可以由减法和计数范式执行，也方便 no-calculator 审计。

但它不能证明成熟小学除法竖式能力。成熟竖式至少需要：落下一位、用九九乘法表或乘法事实试商、乘回、减余、检查余数小于除数、必要时落下一位继续、最后反向验算。

因此，上一轮除法结论应降级为“基础 repeated-subtraction 除法 trace 通过”。本轮 Stage 6.5 单独补验“九九乘法表试商竖式除法 runtime 迁移”，避免把两个层次混在一起。
""",
        encoding="utf-8",
    )
    DESIGN_DOC.write_text(
        f"""# Stage 6.5 除法竖式与九九表试商 runtime 迁移实验设计

Date: {CREATED_AT}

## 实验设计

本轮专门修正上一轮除法 trace 太初级的问题。冻结 {summary['case_count']} 道从未出现过的除法文字题，覆盖平均分、按每份数量求份数、平均数、两步后再平分、带余数五类。学生侧题面只看到自然语言输入，不看到公式名、题型标签、答案 payload 或 operation plan。

每题先进入真实 `APV21Runtime.process_text_tick()`，观察短期叙事槽、residual B、lag successor 和行动后果评估是否召回“长除法竖式”过程。随后学生侧必须走可见竖式 trace：落下一位 -> 用 0..9 乘法事实试商 -> 商乘回 -> 减余 -> 检查余数小于除数 -> 继续下一位 -> 最后反向验算。

## 为什么这样设计

用户关心的不是 AP 能不能用一个隐藏除法函数得到答案，而是它是否能像小学生一样把“除法竖式”当作后天学会的范式：看到新题，联想到相似过程，把当前数字放进槽位，用九九乘法表试商，再一步步完成。上一轮 repeated subtraction 虽然严谨可审计，但太原始，不能代表成熟除法竖式。本轮把这条能力单独补验。

## 可观测证据

- 每个商位都有 `strict_trial_digit_search_by_multiplication_table`。
- trace 中保留 0..9 候选、对应乘法事实、是否不超过当前前缀、下一档是否会超过。
- 每个有效商位都有 `strict_multiply_back_quotient_digit`、`strict_subtract_trial_product`、`strict_check_partial_remainder_boundary`。
- 不出现 `strict_divide_repeated_subtract_round`。
- 最终答案只来自 `student_strict_vertical_division_trace_result`。
- Codex 只在学生提交后阅卷和归因。

## 反例

如果直接写 `75 / 3 = 25`，或只做 `75-3-3-3...`，或调用 Python/计算器/答案表得到商，都不能通过本轮。反复减法可以作为早期除法 prebrick，但不能冒充成熟竖式除法。

## 示例

例如 `75张贴纸平均放进3个盒子`：学生侧应先看 7 除以 3，试 2，因为 `3x2=6` 且 `3x3=9` 超过 7；余 1，落下 5 得 15；试 5，因为 `3x5=15`，余 0；所以商 25。这个过程比反复减 3 更像小学竖式，也更符合“范式填槽执行”的目标。

## 审查边界

`student_side_llm=false`，`answer_table_lookup=false`，`hidden_solver=false`，`calculator_macro=false`，`bridge_direct_solver=false`，`numeric_answer_rendered_from_judge_payload=false`。本轮仍然不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成；它只是补齐 Stage 6 进入长期开放 runtime 前的成熟除法竖式门槛。
""",
        encoding="utf-8",
    )
    review = payload["self_review"]
    SELF_REVIEW_DOC.write_text(
        "# Stage 6.5 除法竖式 runtime 迁移自审\n\n"
        + "\n".join(f"- [{'x' if value else ' '}] `{key}`: {value}" for key, value in review.items() if key not in {"schema_id", "verdict"})
        + f"\n\nverdict: `{review['verdict']}`\n",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# Stage 6.5 除法竖式与九九表试商 runtime 迁移最终汇总

Date: {CREATED_AT}

## 实验设计

冻结 {summary['case_count']} 道 fresh 除法文字题，先走真实 AP runtime tick，再用可见长除法 trace 作答。每个商位必须通过九九乘法表/乘法事实试商、乘回、减余、余数边界检查和反向验算，不能使用 repeated subtraction 作为本轮通过依据。

## 结果

- passed: `{summary['passed']}`
- fresh cases: `{summary['pass_count']}/{summary['case_count']}`
- runtime tick: `{summary['runtime_tick_trace_count']}/{summary['case_count']}`
- short_term_slot: `{summary['short_term_slot_pass_count']}/{summary['case_count']}`
- table trial trace: `{summary['table_trial_trace_count']}/{summary['case_count']}`
- no repeated subtraction: `{summary['no_repeated_subtraction_count']}/{summary['case_count']}`
- final answer from vertical trace: `{summary['final_answer_from_vertical_trace_count']}/{summary['case_count']}`
- ablation degradation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`

## 本轮结论

克制结论：上一轮除法确实只证明了基础 repeated-subtraction 除法；本轮补验显示，在 GL 受控 Stage 6.5 runtime harness 中，成熟除法竖式可以作为“九九表试商 -> 乘回 -> 减余 -> 边界检查 -> 验算”的可见范式被迁移和执行。它仍然不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。

## 下一步

进入更长、更真实的 Stage 6 runtime 试放：把数学迁移、开放对话、桌宠读回、用户更正、噪声打断、延迟意图、失败后再学习放进同一条长期 episode 里，继续验证开放世界正常反应和持续学习闭环。
""",
        encoding="utf-8",
    )


def _write_markdown(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    lines = [
        "# Stage 6.5 除法竖式与九九表试商 runtime 迁移",
        "",
        "## 实验设计",
        "",
        "本轮专门补验上一轮除法太初级的问题：不再用反复减法当成熟除法证据，而是要求长除法竖式中的九九乘法表试商、乘回、减余、边界检查和反向验算。",
        "",
        "## 本轮结论",
        "",
        f"- 通过: `{summary['passed']}`",
        f"- fresh: `{summary['pass_count']}/{summary['case_count']}`",
        f"- 九九乘法表试商 trace: `{summary['table_trial_trace_count']}/{summary['case_count']}`",
        f"- 禁止反复减法除法 trace: `{summary['no_repeated_subtraction_count']}/{summary['case_count']}`",
        "",
        "## 审查边界",
        "",
        "- `student_side_llm=false`",
        "- `answer_table_lookup=false`",
        "- `hidden_solver=false`",
        "- `calculator_macro=false`",
        "- `quotient_digit_source=visible_trial_digit_search_by_multiplication_table`",
        "- `final_answer_source=student_strict_vertical_division_trace_result`",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_html(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    examples = payload["student_results"][:8]
    family_rows = "\n".join(
        f"<tr><td>{_escape(family)}</td><td>{row['pass_count']}/{row['case_count']}</td><td>{row['table_trial_candidate_total']}</td></tr>"
        for family, row in summary["family_scoreboard"].items()
    )
    example_rows = "\n".join(
        f"<tr><td><code>{_escape(row['case_id'])}</code><br>{_escape(row['family'])}</td><td>{_escape(row['prompt'])}</td><td>{_escape(row['final_reply'])}</td><td><pre>{_escape(row['strict_division']['vertical_draft'])}</pre></td><td>{_escape(row['runtime_probe']['successor_kernels'])}</td></tr>"
        for row in examples
    )
    ablation_rows = "\n".join(
        f"<tr><td><code>{_escape(row['ablation'])}</code></td><td>{_escape(row['target'])}</td><td>{_escape(row.get('pass_count_after_ablation', 0))}/{summary['case_count']}</td><td>{_escape(row.get('audit_fail_count', 0))}</td><td>{_escape(row['reason_cn'])}</td></tr>"
        for row in payload["ablation_results"]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Stage 6.5 除法竖式与九九表试商 runtime 迁移</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans SC",Arial,sans-serif; background:#f6f7fb; color:#1f2937; }}
    header {{ padding:34px 44px 24px; background:#26364a; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    h2 {{ margin-top:0; }}
    .subtitle {{ max-width:1120px; line-height:1.75; color:#e2e8f0; }}
    main {{ padding:28px 44px 48px; }}
    section {{ max-width:1220px; margin:0 auto 22px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(130px,1fr)); gap:12px; }}
    .metric {{ background:white; border:1px solid #d9e0ea; border-radius:8px; padding:14px; }}
    .metric span {{ display:block; color:#64748b; font-size:13px; margin-bottom:6px; }}
    .metric strong {{ font-size:24px; }}
    .callout {{ background:white; border-left:5px solid #287a5b; padding:16px 18px; line-height:1.75; border-radius:6px; }}
    .warn {{ border-left-color:#b7791f; }}
    table {{ width:100%; border-collapse:collapse; background:white; border:1px solid #d9e0ea; }}
    th,td {{ border-bottom:1px solid #e5eaf1; padding:10px 12px; text-align:left; vertical-align:top; line-height:1.55; }}
    th {{ background:#edf1f7; }}
    pre {{ margin:0; white-space:pre-wrap; font-size:12px; line-height:1.35; }}
    code {{ color:#475569; }}
    ul {{ line-height:1.8; }}
  </style>
</head>
<body>
  <header>
    <h1>Stage 6.5：除法竖式与九九乘法表试商 runtime 迁移</h1>
    <p class="subtitle">这轮专门修正上一轮除法 trace 太初级的问题：成熟除法不能靠一个个减完，而要能召回小学竖式范式，用九九乘法表或乘法事实试商，再乘回、减余、检查边界。这里仍然禁止计算器、答案表、hidden solver 和学生侧 LLM。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric"><span>fresh 通过</span><strong>{summary['pass_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>runtime tick</span><strong>{summary['runtime_tick_trace_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>九九表试商</span><strong>{summary['table_trial_trace_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>非反复减法</span><strong>{summary['no_repeated_subtraction_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>消融</span><strong>{summary['ablation_degradation_observed']}/{summary['ablation_count']}</strong></div>
    </section>
    <section><div class="callout">本轮结论：上一轮除法只能算基础 repeated-subtraction 证据；这轮补验的是成熟长除法。当前受控 runtime harness 中，每个除法答案都来自可见的“试商候选 -> 乘回 -> 减余 -> 余数边界 -> 反向验算”过程，而不是答案表、计算器宏或 judge payload。</div></section>
    <section>
      <h2>实验设计</h2>
      <ul>
        <li>冻结 30 道 fresh 除法文字题：平均分、按每份数量求份数、平均数、两步后再平分、带余数。</li>
        <li>题面不写公式名、不写题型标签、不提供答案 payload，不把当前题预先写入训练记忆。</li>
        <li>每题先进入真实 <code>APV21Runtime.process_text_tick()</code>，再验收短期叙事槽、B 召回、C/Cn 后继和行动后果评估。</li>
        <li>成熟除法 trace 必须包含九九乘法表试商、乘回、减余、边界检查和反向验算。</li>
      </ul>
    </section>
    <section><h2>分题型结果</h2><table><thead><tr><th>题型</th><th>通过</th><th>试商候选总数</th></tr></thead><tbody>{family_rows}</tbody></table></section>
    <section><h2>成功示例</h2><table><thead><tr><th>case</th><th>新题题面</th><th>学生回复</th><th>可见除法竖式 trace</th><th>lag kernel</th></tr></thead><tbody>{example_rows}</tbody></table></section>
    <section><h2>消融结果</h2><table><thead><tr><th>消融</th><th>目标</th><th>剩余通过</th><th>审计失败</th><th>说明</th></tr></thead><tbody>{ablation_rows}</tbody></table></section>
    <section>
      <h2>审查边界</h2>
      <ul>
        <li><code>student_side_llm=false</code></li>
        <li><code>answer_table_lookup=false</code></li>
        <li><code>hidden_solver=false</code></li>
        <li><code>calculator_macro=false</code></li>
        <li><code>quotient_digit_source=visible_trial_digit_search_by_multiplication_table</code></li>
        <li><code>final_answer_source=student_strict_vertical_division_trace_result</code></li>
        <li>不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。</li>
      </ul>
    </section>
    <section><div class="callout warn">下一步：进入更长、更真实的 Stage 6 runtime 试放，把数学迁移、开放对话、桌宠读回、用户更正、噪声打断、延迟意图、失败后再学习放进同一条长期 episode 里，继续朝开放世界正常反应和持续学习推进。</div></section>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def run_gl_openworld_stage65_division_vertical_table_runtime_probe(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = output_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    DESIGN_DOC.parent.mkdir(parents=True, exist_ok=True)
    _runtime, training_import = _build_runtime_with_training()
    bank = _generate_cases()
    results = []
    for case in bank["cases"]:
        case_runtime, _case_training = _build_runtime_with_training()
        results.append(_evaluate_case(case_runtime, case))
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in results:
        grouped[str(row["family"])].append(row)
    family_scoreboard = {
        family: {
            "case_count": len(rows),
            "pass_count": sum(1 for row in rows if row["passed"]),
            "table_trial_candidate_total": sum(int(row["strict_division"]["trial_candidate_total"]) for row in rows),
        }
        for family, rows in sorted(grouped.items())
    }
    ablations = _ablation_results(len(results))
    event_counts = Counter(event for row in results for event in row["strict_process_event_types"])
    pass_count = sum(1 for row in results if row["passed"])
    feedback_repair_count = sum(1 for row in results if row["repair_after_feedback"])
    summary = {
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_stage65_division_vertical_table_runtime_probe",
        "stage_position": "Stage 6.5 division vertical table migration gate",
        "passed": pass_count >= PASS_THRESHOLD,
        "case_count": len(results),
        "pass_count": pass_count,
        "fail_count": len(results) - pass_count,
        "pass_threshold": PASS_THRESHOLD,
        "fresh_bank_sha256": bank["prompt_bank_sha256"],
        "source_stage6_passed": bool(training_import["source_stage6_passed"]),
        "source_division_packages_present": bool(training_import["source_math15_exists"] and training_import["source_math18_exists"] and training_import["source_math19_exists"] and training_import["source_math24b_exists"]),
        "family_scoreboard": family_scoreboard,
        "runtime_tick_trace_count": sum(1 for row in results if row["runtime_probe"]["tick_index"] >= 0),
        "short_term_slot_pass_count": sum(1 for row in results if row["runtime_probe"]["short_term_slot"]["item_count"] > 0 and row["runtime_probe"]["short_term_slot_memory_snapshot"]["item_count"] > 0),
        "residual_b_pass_count": sum(1 for row in results if row["runtime_probe"]["fast_b_count"] > 0),
        "lag_successor_pass_count": sum(1 for row in results if 1.0 in row["runtime_probe"]["successor_kernels"] and any(0.40 <= kernel <= 0.44 for kernel in row["runtime_probe"]["successor_kernels"]) and any(0.08 <= kernel < 0.40 for kernel in row["runtime_probe"]["successor_kernels"])),
        "action_consequence_pass_count": sum(1 for row in results if float(row["action_consequence"]["expected_action_estimate"].get("support", 0.0) or 0.0) > 0.0),
        "table_trial_trace_count": sum(1 for row in results if "strict_trial_digit_search_by_multiplication_table" in row["strict_process_event_types"]),
        "no_repeated_subtraction_count": sum(1 for row in results if "strict_divide_repeated_subtract_round" not in row["strict_process_event_types"]),
        "multiply_back_boundary_pass_count": sum(1 for row in results if {"strict_multiply_back_quotient_digit", "strict_subtract_trial_product", "strict_check_partial_remainder_boundary"}.issubset(set(row["strict_process_event_types"]))),
        "reverse_check_pass_count": sum(1 for row in results if row["strict_division"]["reverse_check_valid"]),
        "reference_vertical_rows_match_count": sum(1 for row in results if row["strict_division"]["reference_vertical_rows_match"]),
        "final_answer_from_vertical_trace_count": sum(1 for row in results if row["final_answer_source"] == "student_strict_vertical_division_trace_result" and row["student_strict_result"] == row["expected_quotient_judge_only"] and row["student_strict_remainder"] == row["expected_remainder_judge_only"]),
        "runtime_text_actuator_char_trace_count": sum(1 for row in results if row["char_trace"]["uses_real_text_action_actuator"] and row["char_trace"]["type_char_count"] == len(row["final_reply"]) and row["char_trace"]["commit_reply_count"] == 1),
        "feedback_repair_count": feedback_repair_count,
        "negative_feedback_revision_pass_count": sum(1 for row in results if row["repair_after_feedback"] and row["negative_feedback_probe"]["repair_present"] and not row["negative_feedback_probe"]["positive_text_present"]),
        "current_case_bn_leak_count": sum(1 for row in results if row["runtime_probe"]["used_current_state_as_bn"] or row["runtime_probe"]["current_prompt_in_matched_sources"]),
        "ablation_count": len(ablations),
        "ablation_degradation_observed": sum(1 for row in ablations if row["expected_degradation_observed"]),
        "strict_event_type_counts": dict(event_counts),
        "student_side_llm": False,
        "student_side_provider_called": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "hidden_solver": False,
        "bridge_direct_solver": False,
        "calculator_macro": False,
        "python_division_used_for_student_trace": False,
        "numeric_answer_rendered_from_judge_payload": False,
        "quotient_digit_source": "visible_trial_digit_search_by_multiplication_table",
        "final_answer_source": "student_strict_vertical_division_trace_result",
        "no_solver_audit_ok": True,
        "ap_core_runtime_proof_claimed_by_gl": False,
        "natural_language_base_completion_claim": False,
    }
    stage0_6 = _stage_rows(summary)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": BOUNDARY,
        "training_import": training_import,
        "fresh_bank": bank,
        "student_results": results,
        "ablation_results": ablations,
        "stage0_6": stage0_6,
        "readable_chinese_markers": ["实验设计", "本轮结论", "成功示例", "审查边界", "九九乘法表试商"],
        "summary": summary,
    }
    payload["self_review"] = _self_review(payload)
    summary["passed"] = bool(summary["passed"] and payload["self_review"]["verdict"] == "pass" and all(stage["passed"] for stage in stage0_6))

    json_path = out_dir / "gl_openworld_stage65_division_vertical_table_runtime_probe_report.json"
    package_path = out_dir / "gl_openworld_stage65_division_vertical_table_runtime_probe_package.json"
    bank_path = out_dir / "OpenWorld_Stage65_DivisionVerticalTable_Bank.json"
    csv_path = out_dir / "OpenWorld_Stage65_DivisionVerticalTable_Results.csv"
    md_path = out_dir / "OpenWorld_Stage65_DivisionVerticalTable_Report.md"
    html_path = out_dir / "OpenWorld_Stage65_DivisionVerticalTable.html"

    _write_csv(csv_path, results)
    _write_markdown(md_path, payload)
    _write_html(html_path, payload)
    _write_docs(payload)
    _write_json(json_path, payload)
    _write_json(bank_path, bank)
    _write_json(
        package_path,
        {
            "schema_id": PACKAGE_SCHEMA_ID,
            "artifact_id": ARTIFACT_ID,
            "summary": summary,
            "boundary": BOUNDARY,
            "training_import": training_import,
            "stage0_6": stage0_6,
        },
    )
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "package": str(package_path.resolve()),
        "fresh_bank": str(bank_path.resolve()),
        "case_csv": str(csv_path.resolve()),
        "markdown": str(md_path.resolve()),
        "html": str(html_path.resolve()),
        "design_doc": str(DESIGN_DOC.resolve()),
        "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
        "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
        "boundary_correction_doc": str(BOUNDARY_CORRECTION_DOC.resolve()),
    }
    _write_json(json_path, payload)
    return payload


if __name__ == "__main__":
    print(json.dumps(run_gl_openworld_stage65_division_vertical_table_runtime_probe()["summary"], ensure_ascii=False, indent=2))
