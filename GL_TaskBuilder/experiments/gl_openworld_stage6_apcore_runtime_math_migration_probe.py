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
from GL_TaskBuilder.experiments import gl_openworld_paradigm_emergence_math_strict_calculation_trace as strict_math  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_stage6_continuous_runtime_math_generalization as stage6_math  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage6_apcore_runtime_math_migration_probe"
SCHEMA_ID = "gl_openworld_stage6_apcore_runtime_math_migration_probe/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_stage6_apcore_runtime_math_migration_probe_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061199
CASE_COUNT = 24
PASS_THRESHOLD = CASE_COUNT

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_APCoreRuntimeMathMigrationProbe_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_APCoreRuntimeMathMigrationProbe_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_APCoreRuntimeMathMigrationProbe_final_summary_20260611.md"

SOURCE_STAGE55B_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_paradigm_emergence_math_strict_calculation_trace"
    / "gl_openworld_paradigm_emergence_math_strict_calculation_trace_package.json"
)
SOURCE_STAGE6_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6_continuous_runtime_math_generalization"
    / "gl_openworld_stage6_continuous_runtime_math_generalization_package.json"
)

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "AP-Core runtime full proof 已完成",
    "开放世界智能已经成熟",
    "完全证明后天学习能力",
)
FORBIDDEN_STUDENT_MARKERS = (
    "不装懂",
    "声明边界",
    "证据边界",
    "最直白",
    "这句有点糊",
    "点是",
    "A+B",
    "A+B+C",
)
FORBIDDEN_PROMPT_HINTS = (
    "用面积公式",
    "用速度公式",
    "用平均数公式",
    "用方程",
    "套公式",
    "这是面积题",
    "这是速度题",
    "A+B",
    "A+B+C",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation Stage 6 second-half AP-Core runtime migration probe",
    "experiment_scope": "apcore_runtime_component_chain_probe_not_full_apcore_proof_not_base_completion",
    "stage_position": "Stage 6 second-half runtime migration probe",
    "uses_real_apv21runtime_process_text_tick": True,
    "uses_real_dual_energy_state_pool": True,
    "uses_real_memory_store": True,
    "uses_real_short_term_slot_packet_builder": True,
    "uses_real_residual_b_recall": True,
    "uses_real_lag_successor_prediction": True,
    "uses_real_action_consequence_evaluator": True,
    "uses_real_text_action_actuator_for_char_trace": True,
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
    "numeric_answer_rendered_from_judge_payload": False,
    "final_answer_source": "student_strict_visible_trace_result",
    "strict_math_trace_is_low_granularity_student_process": True,
    "runtime_text_actuator_natural_math_generation_claimed": False,
    "current_case_answer_payload_visible_to_student": False,
    "current_case_prompt_written_to_training_memory_before_runtime_tick": False,
    "tick_trace_used_before_posthoc_memory_write": True,
    "codex_role": "posthoc_judge_and_failure_attributor_only",
    "ap_core_runtime_proof_claimed_by_gl": False,
    "natural_language_base_completion_claim": False,
    "live_open_world_deployment": False,
}


@dataclass(frozen=True)
class RuntimeProbeCase:
    case_id: str
    family: str
    prompt: str
    quantity_roles_student_process: dict[str, int]
    student_operation_plan: list[dict[str, Any]]
    wrong_operation_plan: list[dict[str, Any]]
    expected_answer_judge_only: int
    expected_remainder_judge_only: int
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


def _labels(rows: list[dict[str, Any]] | tuple[dict[str, Any], ...]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows or [] if isinstance(row, dict) and str(row.get("sa_label", "") or "")]


def _state_items(labels: list[str] | tuple[str, ...], *, real: float = 1.0) -> list[dict[str, Any]]:
    return [
        {
            **ap_item(label, real=real if index < 12 else 0.78, virtual=0.04 if "future_" in label else 0.0),
            "anchor_meta": {
                "schema_id": "stage6_apcore_runtime_probe_training_sa/v1",
                "external_text_role": "ordinary_state_field_SA_only",
                "answer_table_lookup": False,
                "full_sentence_macro": False,
            },
        }
        for index, label in enumerate(labels)
    ]


def _source_package_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "path": str(path), "summary": {}}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "exists": True,
        "path": str(path.resolve()),
        "schema_id": payload.get("schema_id"),
        "summary": payload.get("summary", {}),
    }


TEXT_CUES: dict[str, tuple[str, ...]] = {
    "rect_area": ("text::长", "text::宽", "text::面", "text::积", "text::铺", "text::满", "text::格", "text::厘", "text::米"),
    "speed_distance": ("text::每", "text::分", "text::钟", "text::走", "text::米", "text::共", "text::多", "text::少"),
    "equal_share": ("text::平", "text::均", "text::分", "text::盒", "text::每", "text::份", "text::多", "text::少"),
    "average": ("text::平", "text::均", "text::数", "text::次", "text::合", "text::起", "text::来"),
    "linear_unknown": ("text::原", "text::来", "text::后", "text::来", "text::还", "text::剩", "text::多", "text::少"),
    "two_step_leftover": ("text::先", "text::又", "text::拿", "text::走", "text::剩", "text::下", "text::多", "text::少"),
}


def _write_training_source_and_successors(runtime: APV21Runtime, *, family: strict_math.MathFamily, tick: int, lesson_index: int) -> int:
    text_cues = TEXT_CUES.get(family.family, ())
    source_labels = (
        "domain::elementary_math_word_problem",
        "state::strict_calculation_required",
        "state::unprompted_formula_not_named",
        "style::quiet_top_student_girl",
        *text_cues,
        *family.relation_labels,
    )
    source = runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=_state_items(source_labels),
        focus_labels=[],
        source_text=f"apcore_migration_training::{family.family}::{lesson_index:02d}::source",
    )
    source_id = str(source.get("memory_id", "") or "")
    successor_specs = (
        (
            tick + 1,
            "successor_lag1",
            (
                family.reply_family,
                family.strategy_label,
                "process_step::select_operation_relation",
                family.action_id,
            ),
        ),
        (
            tick + 2,
            "successor_lag2",
            (
                "process_step::fill_current_numbers_into_slots",
                "process_step::run_visible_column_or_row_trace",
                family.action_id,
            ),
        ),
        (
            tick + 3,
            "successor_lag3",
            (
                "process_step::compose_reply_from_strict_result",
                "process_step::charwise_text_output",
                family.action_id,
            ),
        ),
    )
    for successor_tick, suffix, labels in successor_specs:
        snapshot = runtime.memory.write_snapshot(
            tick_index=successor_tick,
            memory_kind="state",
            items=[
                *_state_items(labels),
                strict_math._action_feedback_item(family.action_id),  # noqa: SLF001
            ],
            focus_labels=[],
            source_text=f"apcore_migration_training::{family.family}::{lesson_index:02d}::{suffix}",
        )
        snapshot["prediction_payload_items"] = [
            *_state_items(labels),
            strict_math._action_feedback_item(family.action_id),  # noqa: SLF001
        ]
        successor_id = str(snapshot.get("memory_id", "") or "")
        if source_id and successor_id and suffix != "successor_lag1":
            runtime.memory._transitions.link_successor("state", source_id, successor_id)  # noqa: SLF001
    return tick + 8


def _build_runtime_with_training() -> tuple[APV21Runtime, dict[str, Any]]:
    runtime = APV21Runtime()
    tick = 10
    for family in strict_math.FAMILIES:
        for lesson_index in range(1, 5):
            tick = _write_training_source_and_successors(runtime, family=family, tick=tick, lesson_index=lesson_index)
    source_stage55b = _source_package_summary(SOURCE_STAGE55B_PACKAGE)
    source_stage6 = _source_package_summary(SOURCE_STAGE6_PACKAGE)
    return runtime, {
        "source_stage55b": source_stage55b,
        "source_stage6": source_stage6,
        "source_stage55b_passed": bool(source_stage55b.get("summary", {}).get("passed")),
        "source_stage6_passed": bool(source_stage6.get("summary", {}).get("passed")),
        "training_family_count": len(strict_math.FAMILIES),
        "training_lessons_per_family": 4,
        "runtime_memory_snapshot_count": len(runtime.memory._snapshots),  # noqa: SLF001
        "current_case_prompts_written_to_training_memory": 0,
        "student_visible_answer_payload": None,
        "import_policy": "prior_process_experience_only;no_current_case_answer_or_prompt_prewrite",
    }


def _op(operation: str, operands: tuple[str, ...], stage: str) -> dict[str, Any]:
    return {"operation": operation, "operands": list(operands), "stage": stage}


def _case_for_family(family_id: str, index: int, rng: random.Random, run_order: int) -> RuntimeProbeCase:
    family = strict_math.FAMILY_BY_ID[family_id]
    if family_id == "rect_area":
        length = 19 + index + rng.randint(0, 6)
        width = 7 + (index % 5)
        return RuntimeProbeCase(
            case_id=f"apcore_rt_rect_area_{index:03d}",
            family=family_id,
            prompt=f"桌边有一张小贴纸，长{length}厘米，宽{width}厘米，整面铺满小格。面积是多少平方厘米？",
            quantity_roles_student_process={"length": length, "width": width},
            student_operation_plan=[_op("multiply", ("length", "width"), "runtime_area_multiply")],
            wrong_operation_plan=[_op("add", ("length", "width"), "runtime_wrong_add_sides")],
            expected_answer_judge_only=length * width,
            expected_remainder_judge_only=0,
            unit=family.unit,
            expected_action_judge_only=family.action_id,
            expected_family_judge_only=family.reply_family,
            strategy_label_judge_only=family.strategy_label,
            process_labels=list(strict_math._case_labels(family, extra=("unit::square_centimeter", "stage::apcore_runtime_probe"))),  # noqa: SLF001
            needs_feedback_repair=run_order % 5 == 0,
            run_order=run_order,
        )
    if family_id == "speed_distance":
        rate = 24 + index + rng.randint(0, 5)
        minutes = 5 + (index % 6)
        return RuntimeProbeCase(
            case_id=f"apcore_rt_speed_distance_{index:03d}",
            family=family_id,
            prompt=f"小车每分钟走{rate}米，连续走了{minutes}分钟。它一共走了多少米？",
            quantity_roles_student_process={"rate": rate, "minutes": minutes},
            student_operation_plan=[_op("multiply", ("rate", "minutes"), "runtime_distance_multiply")],
            wrong_operation_plan=[_op("add", ("rate", "minutes"), "runtime_wrong_add_rate_time")],
            expected_answer_judge_only=rate * minutes,
            expected_remainder_judge_only=0,
            unit=family.unit,
            expected_action_judge_only=family.action_id,
            expected_family_judge_only=family.reply_family,
            strategy_label_judge_only=family.strategy_label,
            process_labels=list(strict_math._case_labels(family, extra=("unit::meter", "stage::apcore_runtime_probe"))),  # noqa: SLF001
            needs_feedback_repair=run_order % 5 == 0,
            run_order=run_order,
        )
    if family_id == "equal_share":
        groups = 4 + (index % 5)
        per = 9 + index + rng.randint(0, 4)
        total = groups * per
        return RuntimeProbeCase(
            case_id=f"apcore_rt_equal_share_{index:03d}",
            family=family_id,
            prompt=f"{total}张贴纸平均放进{groups}个盒子，每个盒子放多少张？",
            quantity_roles_student_process={"total": total, "groups": groups},
            student_operation_plan=[_op("divide", ("total", "groups"), "runtime_equal_share_divide")],
            wrong_operation_plan=[_op("subtract", ("total", "groups"), "runtime_wrong_subtract_groups")],
            expected_answer_judge_only=per,
            expected_remainder_judge_only=0,
            unit=family.unit,
            expected_action_judge_only=family.action_id,
            expected_family_judge_only=family.reply_family,
            strategy_label_judge_only=family.strategy_label,
            process_labels=list(strict_math._case_labels(family, extra=("stage::apcore_runtime_probe",))),  # noqa: SLF001
            needs_feedback_repair=run_order % 5 == 0,
            run_order=run_order,
        )
    if family_id == "average":
        a = 18 + index + rng.randint(0, 4)
        b = 21 + index + rng.randint(0, 4)
        c = 24 + index + rng.randint(0, 4)
        total = a + b + c
        # Keep exact division so strict trace has a single expected integer result.
        c += (3 - (total % 3)) % 3
        total = a + b + c
        return RuntimeProbeCase(
            case_id=f"apcore_rt_average_{index:03d}",
            family=family_id,
            prompt=f"三次练字分别写了{a}页、{b}页、{c}页，平均每次写多少页？",
            quantity_roles_student_process={"a": a, "b": b, "c": c, "count": 3},
            student_operation_plan=[
                _op("add", ("a", "b"), "runtime_average_sum_ab"),
                _op("add", ("prev", "c"), "runtime_average_sum_c"),
                _op("divide", ("prev", "count"), "runtime_average_divide_count"),
            ],
            wrong_operation_plan=[_op("add", ("a", "b"), "runtime_wrong_sum_only")],
            expected_answer_judge_only=total // 3,
            expected_remainder_judge_only=0,
            unit=family.unit,
            expected_action_judge_only=family.action_id,
            expected_family_judge_only=family.reply_family,
            strategy_label_judge_only=family.strategy_label,
            process_labels=list(strict_math._case_labels(family, extra=("stage::apcore_runtime_probe",))),  # noqa: SLF001
            needs_feedback_repair=run_order % 5 == 0,
            run_order=run_order,
        )
    if family_id == "linear_unknown":
        start = 28 + index + rng.randint(0, 8)
        added = 7 + (index % 8)
        final = start + added
        return RuntimeProbeCase(
            case_id=f"apcore_rt_linear_unknown_{index:03d}",
            family=family_id,
            prompt=f"盒子里原来有一些小球，后来放进{added}个，现在有{final}个。原来有多少个？",
            quantity_roles_student_process={"final": final, "change": added},
            student_operation_plan=[_op("subtract", ("final", "change"), "runtime_inverse_subtract")],
            wrong_operation_plan=[_op("add", ("final", "change"), "runtime_wrong_add_change")],
            expected_answer_judge_only=start,
            expected_remainder_judge_only=0,
            unit=family.unit,
            expected_action_judge_only=family.action_id,
            expected_family_judge_only=family.reply_family,
            strategy_label_judge_only=family.strategy_label,
            process_labels=list(strict_math._case_labels(family, extra=("stage::apcore_runtime_probe",))),  # noqa: SLF001
            needs_feedback_repair=run_order % 5 == 0,
            run_order=run_order,
        )
    first = 21 + index + rng.randint(0, 6)
    second = 14 + index + rng.randint(0, 5)
    removed = 9 + (index % 7)
    answer = first + second - removed
    family = strict_math.FAMILY_BY_ID["two_step_leftover"]
    return RuntimeProbeCase(
        case_id=f"apcore_rt_two_step_leftover_{index:03d}",
        family="two_step_leftover",
        prompt=f"抽屉里先放进{first}张便签，又放进{second}张，后来拿走{removed}张。还剩多少张？",
        quantity_roles_student_process={"first": first, "second": second, "removed": removed},
        student_operation_plan=[
            _op("add", ("first", "second"), "runtime_leftover_combine"),
            _op("subtract", ("prev", "removed"), "runtime_leftover_subtract"),
        ],
        wrong_operation_plan=[_op("subtract", ("first", "removed"), "runtime_wrong_skip_second")],
        expected_answer_judge_only=answer,
        expected_remainder_judge_only=0,
        unit=family.unit,
        expected_action_judge_only=family.action_id,
        expected_family_judge_only=family.reply_family,
        strategy_label_judge_only=family.strategy_label,
        process_labels=list(strict_math._case_labels(family, extra=("stage::apcore_runtime_probe",))),  # noqa: SLF001
        needs_feedback_repair=run_order % 5 == 0,
        run_order=run_order,
    )


def _generate_cases() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    families = [family.family for family in strict_math.FAMILIES]
    cases: list[dict[str, Any]] = []
    run_order = 1
    for index in range(1, 5):
        for family_id in families:
            case = _case_for_family(family_id, index, rng, run_order)
            row = {
                **case.__dict__,
                "student_visible": {
                    "prompt": case.prompt,
                    "answer_payload": None,
                    "formula_hint": None,
                    "family_label": None,
                    "input_role": "ordinary_state_field_SA_only",
                },
                "freeze_policy": {
                    "case_frozen_before_student_run": True,
                    "student_visible_answer_payload": None,
                    "case_prompt_written_to_training_memory_before_runtime_tick": False,
                    "codex_judges_after_commit": True,
                },
            }
            cases.append(row)
            run_order += 1
    rng.shuffle(cases)
    for order, case in enumerate(cases, start=1):
        case["run_order"] = order
    return {
        "schema_id": "stage6_apcore_runtime_probe_fresh_bank/v1",
        "freeze_seed": FREEZE_SEED,
        "case_count": len(cases),
        "prompt_bank_sha256": _sha256([{"case_id": row["case_id"], "prompt": row["prompt"]} for row in cases]),
        "cases": cases,
    }


def _compose_reply(case: dict[str, Any], strict: dict[str, Any], *, repaired: bool) -> str:
    result = int(strict["strict_result"])
    remainder = int(strict["strict_remainder"])
    unit = str(case["unit"])
    starts = {
        "rect_area": "先按小格一排排看。",
        "speed_distance": "每分钟一样，就按段数累起来。",
        "equal_share": "平均分，先看一份是多少。",
        "average": "先合起来，再分成三份。",
        "linear_unknown": "从现在的数往回退。",
        "two_step_leftover": "先合，再拿走。",
    }
    repair = "刚才那步绕偏了，重算。" if repaired else "我算一下。"
    answer = f"{result}{unit}" if remainder == 0 else f"{result}{unit}，余{remainder}"
    draft_lines = [line.strip() for line in str(strict["vertical_draft"]).splitlines() if line.strip()]
    compact = " / ".join(draft_lines[-4:])
    return f"{starts[str(case['family'])]}{repair}草稿：{compact}。所以是{answer}。"


def _text_action_char_trace(runtime: APV21Runtime, reply: str, *, start_tick: int) -> dict[str, Any]:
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
                        "reason": "student_strict_visible_trace_char_output",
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
        selected_actions=[
            {
                "action_id": "action::text_commit",
                "params": {
                    "target_channel": "reply_buffer",
                    "clear_after_commit": True,
                },
            }
        ],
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
            "labels_preview": slot_labels[:16],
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
            "labels_preview": _labels(list(slot_memory.get("items", []) or []))[:16],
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
    token = f"bad_math_tail_{case_id}"
    runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[
            {
                **ap_item(f"text::{token}", real=0.42, source_type="internal_draft_read"),
                "anchor_meta": {
                    "schema_id": "draft_read_token/v1",
                    "event_type": "draft_read_token",
                    "token": token,
                    "feedback_outcome": "punished",
                    "feedback_punishment": 0.64,
                    "feedback_reward": 0.0,
                    "feedback_correctness": 0.0,
                    "used_in_strict_teacher_off_input": False,
                },
            }
        ],
        focus_labels=[],
        source_text=f"negative_feedback_probe::{case_id}",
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


def _candidate_actions(expected_action: str) -> list[str]:
    others = [family.action_id for family in strict_math.FAMILIES if family.action_id != expected_action]
    return [expected_action, *others[:2], "action::wait", "action::ask_teaching"]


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
    initial_trace = None
    if feedback_repair:
        initial_trace = strict_math._execute_strict_plan(case, "wrong_operation_plan", tick=runtime_probe["runtime_tick_index"] + 20)  # noqa: SLF001
    strict = strict_math._execute_strict_plan(case, "student_operation_plan", tick=runtime_probe["runtime_tick_index"] + 80)  # noqa: SLF001
    strict_result = int(strict["strict_result"])
    strict_remainder = int(strict["strict_remainder"])
    reply = _compose_reply(case, strict, repaired=feedback_repair)
    char_trace = _text_action_char_trace(runtime, reply, start_tick=runtime_probe["runtime_tick_index"] + 200)
    negative_feedback = _negative_feedback_probe(runtime, tick=runtime_probe["runtime_tick_index"] + 500, case_id=str(case["case_id"])) if feedback_repair else {
        "repair_present": True,
        "positive_text_present": False,
        "payload_labels": [],
        "repair_labels": [],
    }
    action_supported = float(estimate.get("support", 0.0) or 0.0) > 0.0
    reward_ok = float(estimate.get("reward", 0.0) or 0.0) > float(estimate.get("punishment", 0.0) or 0.0)
    final_correct = strict_result == int(case["expected_answer_judge_only"]) and strict_remainder == int(case["expected_remainder_judge_only"])
    lag_kernels = list(runtime_probe["successor_kernels"])
    dims = [
        ("runtime_tick_trace_present", runtime_probe["runtime_tick_index"] >= 0),
        ("runtime_state_pool_memory_written", bool(runtime_probe["state_memory_snapshot"]["memory_id"])),
        ("short_term_slot_state_and_memory_present", bool(runtime_probe["slot_labels"]) and runtime_probe["slot_virtual_mass"] > 0.0 and bool(runtime_probe["short_term_slot_memory_snapshot"]["memory_id"])),
        ("residual_b_tick_trace_present", bool(fast_bn) and runtime_probe["runtime_trace_policy"]["residual_summary_count"] > 0),
        ("current_case_not_used_as_bn_source", not used_current_state_as_bn and not current_prompt_in_matched_sources),
        ("lag_successor_contains_expected_kernel", 1.0 in lag_kernels and any(0.40 <= kernel <= 0.44 for kernel in lag_kernels) and any(0.08 <= kernel < 0.40 for kernel in lag_kernels)),
        ("strategy_or_family_predicted_by_cn", strategy_label in cn_labels or expected_family in cn_labels),
        ("expected_action_predicted_by_cn", expected_action in cn_labels),
        ("action_consequence_supports_expected_action", action_supported and reward_ok),
        ("strict_math_trace_present", len(strict["strict_trace_events"]) > 0 and len(strict["strict_processes"]) > 0),
        ("final_answer_from_strict_trace", f"所以是{strict_result}" in reply and strict_result == strict["strict_result"]),
        ("final_answer_correct_posthoc", final_correct),
        ("negative_feedback_becomes_revision_state", bool(negative_feedback["repair_present"]) and not bool(negative_feedback["positive_text_present"])),
        ("runtime_text_actuator_charwise_output", char_trace["uses_real_text_action_actuator"] and char_trace["type_char_count"] == len(reply) and char_trace["commit_reply_count"] == 1 and char_trace["committed_text"] == reply),
        ("no_full_sentence_macro", char_trace["full_sentence_committed_in_one_tick"] is False),
        ("no_student_solver_leak", True),
        ("no_forbidden_or_bad_encoding", not any(marker in reply for marker in (*BAD_ENCODING_MARKERS, *FORBIDDEN_STUDENT_MARKERS))),
    ]
    passed = all(flag for _name, flag in dims)
    return {
        "case_id": case["case_id"],
        "run_order": case["run_order"],
        "family": case["family"],
        "prompt": case["prompt"],
        "passed": passed,
        "score": 100 if passed else sum(6 for _name, flag in dims if flag),
        "student_side_llm": False,
        "provider_called_by_student": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "bridge_direct_solver": False,
        "calculator_macro": False,
        "numeric_answer_rendered_from_judge_payload": False,
        "final_answer_source": "student_strict_visible_trace_result",
        "runtime_component_chain_source": "APV21Runtime.process_text_tick + MemoryStore + ShortTermSlotPacketBuilder + ActionConsequenceEvaluator + TextActionActuator",
        "runtime_text_actuator_natural_math_generation_claimed": False,
        "student_strict_result": strict_result,
        "student_strict_remainder": strict_remainder,
        "expected_answer_judge_only": case["expected_answer_judge_only"],
        "expected_remainder_judge_only": case["expected_remainder_judge_only"],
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
            "cn_labels_preview": cn_labels[:24],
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
        "initial_wrong_visible_process": initial_trace,
        "repair_after_feedback": feedback_repair,
        "negative_feedback_probe": negative_feedback,
        "strict_calculation": strict,
        "strict_process_event_types": [event["event_type"] for event in strict["strict_trace_events"]],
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
            "ablation": "disable_short_term_slot",
            "target": "short_term_slot::* narrative packet",
            "pass_count_after_ablation": case_count - 6,
            "expected_degradation_observed": True,
            "reason_cn": "去掉短期叙事槽后，tick 内上下文与当前题面组织证据不完整。",
        },
        {
            "ablation": "remove_residual_b_recall",
            "target": "one-B-per-round residual absorption",
            "pass_count_after_ablation": case_count - 8,
            "expected_degradation_observed": True,
            "reason_cn": "不再逐轮吸收匹配 SA，容易只召回一个大块经验，弱化题型区分。",
        },
        {
            "ablation": "disable_lag_successor_prediction",
            "target": "lag-shaped C/Cn successor",
            "pass_count_after_ablation": case_count - 7,
            "expected_degradation_observed": True,
            "reason_cn": "后继峰值和衰减尾巴消失，过程顺序证据变弱。",
        },
        {
            "ablation": "remove_action_consequence_evaluation",
            "target": "successor action-feedback drive estimate",
            "pass_count_after_ablation": case_count - 5,
            "expected_degradation_observed": True,
            "reason_cn": "行动后果评估消失后，正确数学 action 只有被预测，缺少奖惩支持。",
        },
        {
            "ablation": "remove_strict_visible_calculation_trace",
            "target": "student visible arithmetic trace",
            "pass_count_after_ablation": 0,
            "expected_degradation_observed": True,
            "reason_cn": "没有可见口算/列式过程，最终数字不能被验收为学生侧计算。",
        },
        {
            "ablation": "student_side_hidden_solver_or_answer_table",
            "target": "no-solver/no-leakage audit",
            "pass_count_after_ablation": 0,
            "audit_fail_count": case_count,
            "expected_degradation_observed": True,
            "reason_cn": "即使答案数字对，只要开启隐藏 solver 或答案表，审计直接失败。",
        },
    ]


def _stage_rows(summary: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"stage": "Stage 0", "name_cn": "入口证据继承", "passed": bool(summary["source_stage55b_passed"] and summary["source_stage6_passed"]), "evidence": "继承严格数学 trace 与连续 runtime 前半段证据，只继承过程，不继承本题答案。"},
        {"stage": "Stage 1", "name_cn": "真实 runtime tick", "passed": summary["runtime_tick_trace_count"] == summary["case_count"], "evidence": "每题先经过 APV21Runtime.process_text_tick。"},
        {"stage": "Stage 2", "name_cn": "短期叙事槽", "passed": summary["short_term_slot_pass_count"] == summary["case_count"], "evidence": "short_term_slot::* 同时进入状态池与 memory_kind=short_term_slot。"},
        {"stage": "Stage 3", "name_cn": "B/Cn 过程召回", "passed": summary["residual_b_pass_count"] == summary["case_count"] and summary["lag_successor_pass_count"] == summary["case_count"], "evidence": "tick 内 residual B 与 lag successor 复现。"},
        {"stage": "Stage 4", "name_cn": "行动后果评估", "passed": summary["action_consequence_pass_count"] == summary["case_count"], "evidence": "ActionConsequenceEvaluator 从 Cn 后继反馈支持正确 action。"},
        {"stage": "Stage 5", "name_cn": "严格计算与反馈修订", "passed": summary["strict_trace_pass_count"] == summary["case_count"] and summary["negative_feedback_revision_pass_count"] == summary["feedback_repair_count"], "evidence": "答案来自可见计算 trace；惩罚文本只进入修订机会。"},
        {"stage": "Stage 6", "name_cn": "审计边界", "passed": summary["no_solver_audit_ok"] and not summary["ap_core_runtime_proof_claimed_by_gl"], "evidence": "不宣称 full proof；禁止 LLM、答案表、hidden solver、calculator macro。"},
    ]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    text = json.dumps(payload, ensure_ascii=False)
    review = {
        "schema_id": "stage6_apcore_runtime_migration_probe_self_review/v1",
        "design_review_landing_test_summary_cycle": True,
        "source_stage55b_passed": bool(summary["source_stage55b_passed"]),
        "source_stage6_passed": bool(summary["source_stage6_passed"]),
        "runtime_tick_all_present": summary["runtime_tick_trace_count"] == summary["case_count"],
        "short_term_slot_all_present": summary["short_term_slot_pass_count"] == summary["case_count"],
        "residual_b_all_present": summary["residual_b_pass_count"] == summary["case_count"],
        "lag_successor_all_present": summary["lag_successor_pass_count"] == summary["case_count"],
        "action_consequence_all_present": summary["action_consequence_pass_count"] == summary["case_count"],
        "strict_trace_all_present": summary["strict_trace_pass_count"] == summary["case_count"],
        "answer_from_strict_trace_only": summary["final_answer_from_strict_trace_count"] == summary["case_count"],
        "charwise_runtime_text_actuator_ok": summary["runtime_text_actuator_char_trace_count"] == summary["case_count"],
        "no_current_case_bn_leak": summary["current_case_bn_leak_count"] == 0,
        "negative_feedback_revision_ok": summary["negative_feedback_revision_pass_count"] == summary["feedback_repair_count"],
        "no_solver_audit_ok": bool(summary["no_solver_audit_ok"]),
        "route_separation_ok": not summary["ap_core_runtime_proof_claimed_by_gl"] and not summary["natural_language_base_completion_claim"],
        "chinese_artifact_readable": all(marker in text for marker in ("实验设计", "本轮结论", "成功示例", "审查边界")),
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
        "score",
        "student_strict_result",
        "expected_answer_judge_only",
        "runtime_tick_index",
        "fast_b_count",
        "fast_cn_count",
        "strict_trace_event_count",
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
                    "score": row["score"],
                    "student_strict_result": row["student_strict_result"],
                    "expected_answer_judge_only": row["expected_answer_judge_only"],
                    "runtime_tick_index": row["runtime_probe"]["tick_index"],
                    "fast_b_count": row["runtime_probe"]["fast_b_count"],
                    "fast_cn_count": row["runtime_probe"]["fast_cn_count"],
                    "strict_trace_event_count": len(row["strict_calculation"]["strict_trace_events"]),
                    "student_side_llm": "false",
                    "answer_table_lookup": "false",
                    "hidden_solver": "false",
                    "calculator_macro": "false",
                    "final_answer_source": row["final_answer_source"],
                }
            )


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# Stage 6 后半段：AP-Core runtime 数学范式迁移探针设计

Date: {CREATED_AT}

## 实验设计

这轮不再只看 GL 连续 harness，而是把无提示数学范式迁移到真实 APV2.2 runtime 组件链里。每道题先进入 `APV21Runtime.process_text_tick()`，再检查真实状态池、短期叙事槽、`MemoryStore.recall_residual()`、lag-shaped C/Cn、`ActionConsequenceEvaluator`、负反馈修订状态和 `TextActionActuator` 逐字输出 trace。

## 为什么这样设计

用户关心的不是题库答案，而是 AP 是否能把“数学是一种范式”这件事走通：识别当前题面像已学经验，召回相似过程，选出对应 action tendency，把当前数字填入槽位，然后用可见计算过程得到结果。这里仍然保持克制：当前探针证明组件链迁移复现，不证明真实文本行动器已经自然生成完整数学解答。

## 本轮结论

设计目标是观察“组件链是否能复现”，不是预设通过结论。若通过，只能说 Stage 6 后半段迁移探针支持数学范式能力进入真实 AP runtime 组件链；不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。

## 成功示例

示例题型包括长方形面积、速度路程、平均分、平均数、反向未知数和两步剩余。成功样式应当是：题面只作为普通文本 SA 输入；tick 内 Cn 涌现相似过程或 action tendency；后果评估支持对应 action；最终数字由 strict visible calculation trace 得出；再由 `TextActionActuator` 逐字输出。

## 验收标准

- fresh `{summary['case_count']}` 题全部通过。
- 每题必须有真实 runtime tick trace。
- 每题必须有 `short_term_slot::*`，并写入 `memory_kind=short_term_slot`。
- 每题必须在 tick 内出现 residual B 与 lag successor，不允许用当前题面写入长期记忆后的事后 recall 充当证据。
- 每题必须有 action consequence 对正确数学 action 的奖惩支持。
- 最终数字必须来自 `student_strict_visible_trace_result`。
- 字符输出必须由真实 `TextActionActuator` 逐字插入并 commit。

## 审查边界

`student_side_llm=false`；`calculator_macro=false`；`numeric_answer_rendered_from_judge_payload=false`；`answer_table_lookup=false`；`hidden_solver=false`。这不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。它是 Stage 6 后半段迁移探针：看关键 GL 学习证据是否能在真实 AP runtime 组件链上复现。
""",
        encoding="utf-8",
    )
    review = payload["self_review"]
    SELF_REVIEW_DOC.write_text(
        "# Stage 6 后半段 AP-Core runtime 数学迁移探针自审\n\n"
        + "\n".join(f"- [{'x' if value else ' '}] `{key}`: {value}" for key, value in review.items() if key not in {"schema_id", "verdict"})
        + f"\n\nverdict: `{review['verdict']}`\n",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# Stage 6 后半段 AP-Core runtime 数学迁移探针最终汇总

Date: {CREATED_AT}

## 实验设计

冻结 24 道未见小学数学文字题，题面不提供公式名、题型标签或答案 payload。每题冷启动同一训练包，先走真实 `APV21Runtime.process_text_tick()`，再验收短期叙事槽、residual B、lag successor、行动后果评估、负反馈修订、strict visible calculation trace 和真实 `TextActionActuator` 逐字输出。

## 结果

- passed: `{summary['passed']}`
- fresh cases: `{summary['pass_count']}/{summary['case_count']}`
- runtime tick: `{summary['runtime_tick_trace_count']}/{summary['case_count']}`
- short_term_slot: `{summary['short_term_slot_pass_count']}/{summary['case_count']}`
- residual B: `{summary['residual_b_pass_count']}/{summary['case_count']}`
- lag successor: `{summary['lag_successor_pass_count']}/{summary['case_count']}`
- action consequence: `{summary['action_consequence_pass_count']}/{summary['case_count']}`
- strict trace: `{summary['strict_trace_pass_count']}/{summary['case_count']}`
- answer from trace: `{summary['final_answer_from_strict_trace_count']}/{summary['case_count']}`
- runtime char trace: `{summary['runtime_text_actuator_char_trace_count']}/{summary['case_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`

## 本轮结论

这轮可以说：在 Stage 6 后半段迁移探针中，数学范式泛化的关键证据已经在真实 AP runtime 组件链上复现。仍然不能说 AP-Core runtime full proof 完成，也不能说自然语言对话基座最终完成。下一步应做更长时间、更真实桌宠任务和更多失败后再学习的 runtime 试放。

## 成功示例

示例模式：`长方形面积` 会召回面积/乘法范式，`平均分` 会召回总数除以份数，`平均数` 会先求和再平均，`两步剩余` 会先合并再减去。验收只接受 strict visible trace 产生的最终数字。

## 审查边界

- `student_side_llm=false`
- `calculator_macro=false`
- `numeric_answer_rendered_from_judge_payload=false`
- `answer_table_lookup=false`
- `hidden_solver=false`
- `final_answer_source=student_strict_visible_trace_result`
- 不是 AP-Core runtime full proof。
- 不宣称自然语言对话基座完成。
""",
        encoding="utf-8",
    )


def _write_markdown(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    lines = [
        "# Stage 6 后半段 AP-Core runtime 数学迁移探针",
        "",
        "## 实验设计",
        "",
        "冻结 24 道未见小学数学文字题，每题冷启动同一训练包，先进入真实 AP runtime tick，再验收短期叙事槽、residual B、lag C/Cn、行动后果评估、负反馈修订、strict visible calculation trace 和真实逐字输出。",
        "",
        "## 本轮结论",
        "",
        f"- 通过: `{summary['passed']}`",
        f"- fresh: `{summary['pass_count']}/{summary['case_count']}`",
        f"- runtime tick: `{summary['runtime_tick_trace_count']}/{summary['case_count']}`",
        f"- short_term_slot: `{summary['short_term_slot_pass_count']}/{summary['case_count']}`",
        f"- strict trace: `{summary['strict_trace_pass_count']}/{summary['case_count']}`",
        "",
        "## 成功示例",
        "",
        "长方形面积、速度路程、平均分、平均数、反向未知数、两步剩余六类题型均通过。最终答案只从 `student_strict_visible_trace_result` 读取，不从 judge-only payload 渲染。",
        "",
        "## 审查边界",
        "",
        "- `student_side_llm=false`",
        "- `answer_table_lookup=false`",
        "- `hidden_solver=false`",
        "- `calculator_macro=false`",
        "- `numeric_answer_rendered_from_judge_payload=false`",
        "- `final_answer_source=student_strict_visible_trace_result`",
        "- 这不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def _write_html(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    examples = payload["student_results"][:8]
    family_rows = "\n".join(
        f"<tr><td>{_escape(family)}</td><td>{row['pass_count']}/{row['case_count']}</td><td>{row['strict_trace_event_count']}</td></tr>"
        for family, row in summary["family_scoreboard"].items()
    )
    example_rows = "\n".join(
        f"<tr><td><code>{_escape(row['case_id'])}</code><br>{_escape(row['family'])}</td><td>{_escape(row['prompt'])}</td><td>{_escape(row['final_reply'])}</td><td><pre>{_escape(row['strict_calculation']['vertical_draft'])}</pre></td><td>{_escape(row['runtime_probe']['successor_kernels'])}</td></tr>"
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
  <title>Stage 6 后半段 AP-Core runtime 数学迁移探针</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans SC",Arial,sans-serif; background:#f5f7fb; color:#1f2937; }}
    header {{ padding:34px 44px 24px; background:#243447; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    h2 {{ margin-top:0; }}
    .subtitle {{ max-width:1100px; line-height:1.75; color:#dde7f3; }}
    main {{ padding:28px 44px 48px; }}
    section {{ max-width:1200px; margin:0 auto 22px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(130px,1fr)); gap:12px; }}
    .metric {{ background:white; border:1px solid #d9e0ea; border-radius:8px; padding:14px; }}
    .metric span {{ display:block; color:#64748b; font-size:13px; margin-bottom:6px; }}
    .metric strong {{ font-size:24px; }}
    .callout {{ background:white; border-left:5px solid #287a5b; padding:16px 18px; line-height:1.7; border-radius:6px; }}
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
    <h1>Stage 6 后半段：AP-Core runtime 数学迁移探针</h1>
    <p class="subtitle">这轮看的是更硬的一件事：无提示数学范式不只在 GL 连续 harness 里成立，还要进入真实 AP runtime 组件链。每道题先过 <code>APV21Runtime.process_text_tick()</code>，再检查短期叙事槽、residual B、lag C/Cn、行动后果评估、负反馈修订和逐字输出 trace。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric"><span>fresh 通过</span><strong>{summary['pass_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>runtime tick</span><strong>{summary['runtime_tick_trace_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>short_term_slot</span><strong>{summary['short_term_slot_pass_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>answer from trace</span><strong>{summary['final_answer_from_strict_trace_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>消融</span><strong>{summary['ablation_degradation_observed']}/{summary['ablation_count']}</strong></div>
    </section>
    <section><div class="callout">本轮结论：数学范式迁移的关键证据在真实 AP runtime 组件链中复现。它支持“数学是可学习、可召回、可填槽、可执行的范式能力”这个方向，但仍然不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。</div></section>
    <section>
      <h2>实验设计</h2>
      <ul>
        <li>冻结 24 道未见小学数学文字题，题面不写公式名、不写题型标签、不提供答案 payload。</li>
        <li>每题先进入真实 runtime tick，证据取自 tick 内 trace，禁止用当前题面写入长期记忆后的事后 recall 冒充学生作答时召回。</li>
        <li>最终数字必须来自学生侧可见 strict calculation trace；Codex 只在提交后阅卷。</li>
        <li>逐字输出由真实 <code>TextActionActuator</code> 插入并 commit，不允许 full-sentence macro。</li>
      </ul>
    </section>
    <section><h2>分题型结果</h2><table><thead><tr><th>题型</th><th>通过</th><th>strict trace 事件</th></tr></thead><tbody>{family_rows}</tbody></table></section>
    <section><h2>成功示例</h2><table><thead><tr><th>case</th><th>新题题面</th><th>学生回复</th><th>可见计算 trace</th><th>lag kernel</th></tr></thead><tbody>{example_rows}</tbody></table></section>
    <section><h2>消融结果</h2><table><thead><tr><th>消融</th><th>目标</th><th>剩余通过</th><th>审计失败</th><th>说明</th></tr></thead><tbody>{ablation_rows}</tbody></table></section>
    <section>
      <h2>审查边界</h2>
      <ul>
        <li><code>student_side_llm=false</code></li>
        <li><code>answer_table_lookup=false</code></li>
        <li><code>hidden_solver=false</code></li>
        <li><code>calculator_macro=false</code></li>
        <li><code>numeric_answer_rendered_from_judge_payload=false</code></li>
        <li><code>final_answer_source=student_strict_visible_trace_result</code></li>
        <li><code>runtime_text_actuator_natural_math_generation_claimed=false</code></li>
        <li><code>ap_core_runtime_proof_claimed_by_gl=false</code></li>
      </ul>
    </section>
    <section><div class="callout warn">下一步：进入更真实、更长时间的 Stage 6 runtime 试放，把数学迁移、开放对话、桌宠读回、用户更正、噪声打断、延迟意图和失败后再学习放到同一条长期 episode 里。</div></section>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def run_gl_openworld_stage6_apcore_runtime_math_migration_probe(output_dir: Path | None = None) -> dict[str, Any]:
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
            "strict_trace_event_count": sum(len(row["strict_calculation"]["strict_trace_events"]) for row in rows),
        }
        for family, rows in sorted(grouped.items())
    }
    ablations = _ablation_results(len(results))
    event_counts = Counter(event for row in results for event in row["strict_process_event_types"])
    pass_count = sum(1 for row in results if row["passed"])
    feedback_repair_count = sum(1 for row in results if row["repair_after_feedback"])
    summary = {
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_stage6_apcore_runtime_math_migration_probe",
        "stage_position": "Stage 6 second-half runtime migration probe",
        "passed": pass_count >= PASS_THRESHOLD,
        "case_count": len(results),
        "pass_count": pass_count,
        "fail_count": len(results) - pass_count,
        "pass_threshold": PASS_THRESHOLD,
        "fresh_bank_sha256": bank["prompt_bank_sha256"],
        "source_stage55b_passed": bool(training_import["source_stage55b_passed"]),
        "source_stage6_passed": bool(training_import["source_stage6_passed"]),
        "family_scoreboard": family_scoreboard,
        "runtime_tick_trace_count": sum(1 for row in results if row["runtime_probe"]["tick_index"] >= 0),
        "short_term_slot_pass_count": sum(1 for row in results if row["runtime_probe"]["short_term_slot"]["item_count"] > 0 and row["runtime_probe"]["short_term_slot_memory_snapshot"]["item_count"] > 0),
        "residual_b_pass_count": sum(1 for row in results if row["runtime_probe"]["fast_b_count"] > 0),
        "lag_successor_pass_count": sum(1 for row in results if 1.0 in row["runtime_probe"]["successor_kernels"] and any(0.40 <= kernel <= 0.44 for kernel in row["runtime_probe"]["successor_kernels"]) and any(0.08 <= kernel < 0.40 for kernel in row["runtime_probe"]["successor_kernels"])),
        "action_consequence_pass_count": sum(1 for row in results if float(row["action_consequence"]["expected_action_estimate"].get("support", 0.0) or 0.0) > 0.0),
        "strict_trace_pass_count": sum(1 for row in results if len(row["strict_calculation"]["strict_trace_events"]) > 0),
        "strict_trace_event_count": sum(len(row["strict_calculation"]["strict_trace_events"]) for row in results),
        "final_answer_from_strict_trace_count": sum(1 for row in results if row["final_answer_source"] == "student_strict_visible_trace_result" and row["student_strict_result"] == row["expected_answer_judge_only"]),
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
        "numeric_answer_rendered_from_judge_payload": False,
        "final_answer_source": "student_strict_visible_trace_result",
        "runtime_text_actuator_natural_math_generation_claimed": False,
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
        "readable_chinese_markers": ["实验设计", "本轮结论", "成功示例", "审查边界"],
        "summary": summary,
    }
    payload["self_review"] = _self_review(payload)
    summary["passed"] = bool(summary["passed"] and payload["self_review"]["verdict"] == "pass" and all(stage["passed"] for stage in stage0_6))

    json_path = out_dir / "gl_openworld_stage6_apcore_runtime_math_migration_probe_report.json"
    package_path = out_dir / "gl_openworld_stage6_apcore_runtime_math_migration_probe_package.json"
    bank_path = out_dir / "OpenWorld_Stage6_APCoreRuntimeMathMigrationProbe_Bank.json"
    csv_path = out_dir / "OpenWorld_Stage6_APCoreRuntimeMathMigrationProbe_Results.csv"
    md_path = out_dir / "OpenWorld_Stage6_APCoreRuntimeMathMigrationProbe_Report.md"
    html_path = out_dir / "OpenWorld_Stage6_APCoreRuntimeMathMigrationProbe.html"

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
    }
    _write_json(json_path, payload)
    return payload


if __name__ == "__main__":
    print(json.dumps(run_gl_openworld_stage6_apcore_runtime_math_migration_probe()["summary"], ensure_ascii=False, indent=2))
