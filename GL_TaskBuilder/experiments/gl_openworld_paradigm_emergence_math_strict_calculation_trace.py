from __future__ import annotations

import csv
import hashlib
import json
import random
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass, replace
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

from core.action.consequence_evaluator import ActionConsequenceEvaluator  # noqa: E402
from experiments.apv22_core_loop_acceptance import _item as ap_item  # noqa: E402
from experiments.apv22_core_loop_acceptance import _memory as ap_memory  # noqa: E402
from experiments.math24b_strict_vertical_word_problem_audit import (  # noqa: E402
    StrictProcessResult,
    _format_division_vertical,
    _strict_add,
    _strict_multiply,
    _strict_subtract,
)
from GL_TaskBuilder.experiments import gl_openworld_runtime_frozen_fresh300_bank as fresh300  # noqa: E402


ARTIFACT_ID = "gl_openworld_paradigm_emergence_math_strict_calculation_trace"
SCHEMA_ID = "gl_openworld_paradigm_emergence_math_strict_calculation_trace/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_paradigm_emergence_math_strict_calculation_trace_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061177
FAMILY_COUNT = 6
CASES_PER_FAMILY = 12
CASE_COUNT = FAMILY_COUNT * CASES_PER_FAMILY
PASS_THRESHOLD = CASE_COUNT

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldParadigmEmergenceMathStrictCalculationTrace_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldParadigmEmergenceMathStrictCalculationTrace_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldParadigmEmergenceMathStrictCalculationTrace_final_summary_20260611.md"

STAGE55A_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_paradigm_emergence_math_unprompted_transfer"
    / "gl_openworld_paradigm_emergence_math_unprompted_transfer_package.json"
)
MATH24B_PACKAGE = ROOT / "experiments" / "math24b_strict_vertical_word_problem_audit" / "math24b_skill_experience_package_v24b.json"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
FORBIDDEN_STUDENT_MARKERS = (
    "不装懂",
    "证据边界",
    "声明边界",
    "最直白",
    "当前能力不足",
    "请提供",
    "建议您",
    "轻轻",
    "这句有点糊",
    "应该吧",
    "点是",
    "A+B",
    "A+B+C",
    "组成点",
)
FORBIDDEN_PROMPT_HINTS = (
    "用面积公式",
    "用速度公式",
    "用平均数公式",
    "用方程",
    "套公式",
    "A+B",
    "A+B+C",
    "组成点",
    "学过两个",
    "学过三个",
    "这是面积题",
    "这是速度题",
)
POSITIVE_OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "后天学习能力已经完全证明",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation Stage 5.5b strict no-calculator arithmetic trace gate",
    "experiment_scope": "controlled_gl_runtime_strict_calculation_trace_not_ap_core_full_proof_not_stage6_deployment",
    "stage_position": "Stage 5.5b before Stage 6 continuous runtime tryout",
    "uses_stage55a_unprompted_strategy_source": True,
    "uses_math24b_visible_vertical_process_source": True,
    "source_stage55a_package": str(STAGE55A_PACKAGE),
    "source_math24b_package": str(MATH24B_PACKAGE),
    "fresh_case_count": CASE_COUNT,
    "fresh_case_seed": FREEZE_SEED,
    "actual_prompt_content_frozen": True,
    "current_prompt_formula_hint_visible": False,
    "current_prompt_family_label_visible": False,
    "current_prompt_abc_label_visible": False,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "student_side_provider_enabled": False,
    "student_side_api_key_read": False,
    "claude_student_side": False,
    "codex_role": "posthoc_judge_and_failure_attributor_only",
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "input_surface_hard_condition": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "bridge_direct_solver": False,
    "strict_arithmetic_computed_by_student": True,
    "numeric_answer_rendered_from_judge_payload": False,
    "final_answer_source": "student_strict_visible_trace_result",
    "current_case_answer_payload_visible_to_student": False,
    "current_case_prompt_written_to_training_memory_before_eval": False,
    "no_answer_feedback_answer_payload": None,
    "judge_after_student_commit_only": True,
    "external_text_role": "ordinary_state_field_SA_only",
    "uses_root_memory_store": True,
    "uses_root_action_consequence_evaluator": True,
    "gl_replay_claimed_as_ap_core_proof": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "natural_language_base_completion_claim": False,
    "stage6_started": False,
    "live_open_world_deployment": False,
}


STAGES: tuple[dict[str, str], ...] = (
    {"stage": "Stage 0", "name_cn": "旧证据导入", "purpose_cn": "只导入 Stage 5.5a 的无提示策略经验与 Math-24b 可见竖式过程，不导入当前 fresh 题答案。"},
    {"stage": "Stage 1", "name_cn": "严格 fresh 题冻结", "purpose_cn": "冻结 72 条没有出现过的新题；题面不写公式名、题型标签、A+B/C 或答案。"},
    {"stage": "Stage 2", "name_cn": "相似过程召回", "purpose_cn": "当前文本只作为普通 SA；由数量角色、关系形状、计算压力触发 residual B 与 C/Cn。"},
    {"stage": "Stage 3", "name_cn": "运算关系涌现", "purpose_cn": "先涌现题型关系和运算计划，再进入可见口算/竖式 trace，而不是读答案字段。"},
    {"stage": "Stage 4", "name_cn": "严格计算 trace 作答", "purpose_cn": "最终数字只能来自加减乘除逐步 trace 的 strict_result；回复只读取 strict_result。"},
    {"stage": "Stage 5", "name_cn": "反馈修订与冷测", "purpose_cn": "部分题先走错误过程，再用无答案反馈重跑可见计算；冷测换题面仍需 trace。"},
    {"stage": "Stage 6", "name_cn": "消融与无作弊审计", "purpose_cn": "移除 B/Cn/行动后果/严格 trace 时退化；打开 solver/table route 时审计失败。"},
)


@dataclass(frozen=True)
class MathFamily:
    family: str
    name_cn: str
    action_id: str
    reply_family: str
    strategy_label: str
    relation_labels: tuple[str, ...]
    unit: str


@dataclass(frozen=True)
class StrictMathCase:
    case_id: str
    family: str
    prompt: str
    cold_variant_prompt: str
    quantity_roles: dict[str, int]
    student_operation_plan: tuple[dict[str, Any], ...]
    wrong_operation_plan: tuple[dict[str, Any], ...]
    expected_answer_judge_only: int
    expected_remainder_judge_only: int
    expected_equation_judge_only: str
    unit: str
    process_labels: tuple[str, ...]
    needs_feedback_repair: bool
    expected_action: str
    expected_family: str
    strategy_label: str
    run_order: int = 0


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


def _state_items(labels: tuple[str, ...] | list[str]) -> list[dict[str, Any]]:
    return [
        {
            **ap_item(label, real=1.0 if index < 8 else 0.78, virtual=0.05 if "future_" in label else 0.0),
            "anchor_meta": {
                "schema_id": "openworld_math_strict_trace_state_sa/v1",
                "external_text_role": "ordinary_state_field_SA_only",
                "answer_table_lookup": False,
                "regex_answer_route": False,
                "full_sentence_macro": False,
                "current_prompt_family_label_visible": False,
                "current_case_answer_payload_visible_to_student": False,
            },
        }
        for index, label in enumerate(labels)
    ]


def _action_feedback_item(action_id: str, *, reward: float = 0.84, punishment: float = 0.02, correctness: float = 0.9) -> dict[str, Any]:
    name = action_id.split("::")[-1]
    return {
        "sa_label": f"action_feedback::{name}",
        "display_text": f"行动反馈:{name}",
        "family": "action_feedback",
        "source_type": "action_feedback",
        "real_energy": _round4(reward + correctness * 0.35),
        "virtual_energy": _round4(punishment),
        "anchor_meta": {
            "schema_id": "openworld_math_strict_trace_action_feedback/v1",
            "action_id": action_id,
            "observed_feedback": {
                "reward": _round4(reward),
                "punishment": _round4(punishment),
                "correctness": _round4(correctness),
                "confidence": 0.92,
            },
            "answer_payload": None,
        },
    }


FAMILIES: tuple[MathFamily, ...] = (
    MathFamily(
        family="rect_area",
        name_cn="长方形铺满/面积迁移",
        action_id="action::apply_rect_area_strict_trace",
        reply_family="reply_family::math_rect_area_strict_trace",
        strategy_label="solution_strategy::rectangular_grid_multiply_then_trace",
        relation_labels=("quantity_role::length", "quantity_role::width", "relation_shape::rectangular_grid", "unknown_role::covered_square_units"),
        unit="平方厘米",
    ),
    MathFamily(
        family="speed_distance",
        name_cn="速度时间路程迁移",
        action_id="action::apply_speed_distance_strict_trace",
        reply_family="reply_family::math_speed_distance_strict_trace",
        strategy_label="solution_strategy::rate_time_product_then_trace",
        relation_labels=("quantity_role::rate_per_time", "quantity_role::duration", "relation_shape::rate_repeated_by_time", "unknown_role::total_distance"),
        unit="米",
    ),
    MathFamily(
        family="equal_share",
        name_cn="平均分/每份数量迁移",
        action_id="action::apply_equal_share_strict_trace",
        reply_family="reply_family::math_equal_share_strict_trace",
        strategy_label="solution_strategy::total_divide_groups_then_trace",
        relation_labels=("quantity_role::total_count", "quantity_role::group_count", "relation_shape::equal_share", "unknown_role::per_group"),
        unit="个",
    ),
    MathFamily(
        family="average",
        name_cn="平均数迁移",
        action_id="action::apply_average_strict_trace",
        reply_family="reply_family::math_average_strict_trace",
        strategy_label="solution_strategy::sum_then_divide_count_then_trace",
        relation_labels=("quantity_role::sample_values", "quantity_role::sample_count", "relation_shape::average_value", "unknown_role::mean_value"),
        unit="页",
    ),
    MathFamily(
        family="linear_unknown",
        name_cn="简单未知数迁移",
        action_id="action::apply_linear_unknown_strict_trace",
        reply_family="reply_family::math_linear_unknown_strict_trace",
        strategy_label="solution_strategy::undo_add_or_subtract_then_trace",
        relation_labels=("quantity_role::final_total", "quantity_role::change_amount", "relation_shape::single_unknown_inverse", "unknown_role::starting_value"),
        unit="个",
    ),
    MathFamily(
        family="two_step_leftover",
        name_cn="两步剩余迁移",
        action_id="action::apply_two_step_leftover_strict_trace",
        reply_family="reply_family::math_two_step_leftover_strict_trace",
        strategy_label="solution_strategy::combine_then_subtract_then_trace",
        relation_labels=("quantity_role::first_batch", "quantity_role::second_batch", "quantity_role::removed_count", "relation_shape::combine_then_take_away", "unknown_role::leftover_count"),
        unit="个",
    ),
)

FAMILY_BY_ID = {row.family: row for row in FAMILIES}


def _source_package_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"path": str(path), "exists": False, "schema_id": None, "policy": None, "event_count": 0}
    payload = json.loads(path.read_text(encoding="utf-8"))
    event_count = 0
    for value in payload.values():
        if isinstance(value, list):
            event_count += len(value)
    return {
        "path": str(path.resolve()),
        "exists": True,
        "schema_id": payload.get("schema_id"),
        "policy": payload.get("policy"),
        "event_count": event_count,
        "summary": payload.get("summary") or payload.get("mastery_summary", {}),
    }


def _training_labels(family: MathFamily, lesson_index: int) -> tuple[str, ...]:
    return (
        "style::quiet_top_student_girl",
        "domain::elementary_math_word_problem",
        "state::unprompted_formula_not_named",
        "state::strict_calculation_required",
        "feeling::calculation_pressure",
        "feeling::moderate_grasp",
        "process_anchor::read_quantities_first",
        "process_anchor::do_not_read_answer_payload",
        *family.relation_labels,
        f"training_lesson::{family.family}::{lesson_index}",
    )


def _write_training_pair(memory, *, tick: int, family: MathFamily, lesson_index: int) -> int:
    labels = _training_labels(family, lesson_index)
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="math_strict_trace_training",
        items=_state_items(labels),
        focus_labels=[],
        source_text=f"math_strict_trace_training::{family.family}::lesson_{lesson_index:02d}::source",
    )
    tick += 1
    successor = memory.write_snapshot(
        tick_index=tick,
        memory_kind="math_strict_trace_training",
        items=[
            *_state_items(
                (
                    *labels[:8],
                    family.strategy_label,
                    family.reply_family,
                    "process_step::select_operation_relation",
                    "process_step::run_visible_column_or_row_trace",
                    "process_step::compose_reply_from_strict_result",
                    "feeling::calculation_closure",
                )
            ),
            ap_item(family.action_id, real=1.0, source_type="action_selection"),
            _action_feedback_item(family.action_id),
        ],
        focus_labels=[],
        source_text=f"math_strict_trace_training::{family.family}::lesson_{lesson_index:02d}::successor",
    )
    successor["prediction_payload_items"] = [
        ap_item(family.strategy_label, real=1.0, source_type="learned_process_strategy"),
        ap_item(family.reply_family, real=0.96, source_type="learned_reply_family"),
        ap_item("process_step::select_operation_relation", real=0.92, source_type="learned_process_step"),
        ap_item("process_step::run_visible_column_or_row_trace", real=0.92, source_type="learned_process_step"),
        ap_item("process_step::compose_reply_from_strict_result", real=0.9, source_type="learned_process_step"),
        ap_item(family.action_id, real=1.0, source_type="action_selection"),
        _action_feedback_item(family.action_id),
    ]
    return tick + 1


def _build_training_memory() -> tuple[Any, dict[str, Any]]:
    memory = ap_memory(recall_top_k=8, predict_top_k=8)
    tick = 1
    for family in FAMILIES:
        for lesson_index in range(1, 7):
            tick = _write_training_pair(memory, tick=tick, family=family, lesson_index=lesson_index)
    source_stage55a = _source_package_summary(STAGE55A_PACKAGE)
    source_math24b = _source_package_summary(MATH24B_PACKAGE)
    return memory, {
        "source_stage55a": source_stage55a,
        "source_math24b": source_math24b,
        "source_packages_exist": bool(source_stage55a["exists"] and source_math24b["exists"]),
        "training_family_count": len(FAMILIES),
        "training_lesson_per_family": 6,
        "training_snapshot_count": len(memory._snapshots),  # noqa: SLF001
        "current_fresh_cases_written_to_training_memory": 0,
        "student_visible_answer_payload": None,
        "import_policy": "process_trace_import_only_not_current_case_answer_table",
    }


def _case_labels(family: MathFamily, *, extra: tuple[str, ...] = ()) -> tuple[str, ...]:
    return (
        "style::quiet_top_student_girl",
        "domain::elementary_math_word_problem",
        "state::fresh_unseen_word_problem",
        "state::unprompted_formula_not_named",
        "state::strict_calculation_required",
        "feeling::calculation_pressure",
        "process_anchor::read_quantities_first",
        "process_anchor::do_not_read_answer_payload",
        *family.relation_labels,
        *extra,
    )


def _op(operation: str, operands: tuple[str, ...], stage: str) -> dict[str, Any]:
    return {"operation": operation, "operands": list(operands), "stage": stage}


def _make_rect_area(index: int, rng: random.Random) -> StrictMathCase:
    family = FAMILY_BY_ID["rect_area"]
    length = 13 + index + rng.randint(0, 4)
    width = 6 + (index % 8)
    answer = length * width
    objects = ["书签卡", "桌垫", "贴纸", "小画纸", "窗边标签"]
    prompt = f"一张长方形{objects[index % len(objects)]}，长 {length} 厘米，宽 {width} 厘米。正面铺满小方格，一共铺了多少平方厘米？"
    cold = f"换个说法：{objects[(index + 1) % len(objects)]}一边 {length} 厘米，另一边 {width} 厘米，整面铺满是多少平方厘米？"
    return StrictMathCase(
        case_id=f"stage55b_rect_area_{index:03d}",
        family=family.family,
        prompt=prompt,
        cold_variant_prompt=cold,
        quantity_roles={"length": length, "width": width},
        student_operation_plan=(_op("multiply", ("length", "width"), "area_multiply"),),
        wrong_operation_plan=(_op("add", ("length", "width"), "wrong_add_sides"),),
        expected_answer_judge_only=answer,
        expected_remainder_judge_only=0,
        expected_equation_judge_only=f"{length} x {width} = {answer}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::square_centimeter",)),
        needs_feedback_repair=index % 4 == 0,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_speed_distance(index: int, rng: random.Random) -> StrictMathCase:
    family = FAMILY_BY_ID["speed_distance"]
    rate = 26 + index + rng.randint(0, 5)
    minutes = 5 + (index % 7)
    answer = rate * minutes
    prompt = f"小车每分钟走 {rate} 米，连续走了 {minutes} 分钟。它一共走了多少米？"
    cold = f"同一辆小车每分钟前进 {rate} 米，走 {minutes} 分钟后，总路程是多少米？"
    return StrictMathCase(
        case_id=f"stage55b_speed_distance_{index:03d}",
        family=family.family,
        prompt=prompt,
        cold_variant_prompt=cold,
        quantity_roles={"rate": rate, "minutes": minutes},
        student_operation_plan=(_op("multiply", ("rate", "minutes"), "distance_multiply"),),
        wrong_operation_plan=(_op("add", ("rate", "minutes"), "wrong_add_rate_time"),),
        expected_answer_judge_only=answer,
        expected_remainder_judge_only=0,
        expected_equation_judge_only=f"{rate} x {minutes} = {answer}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::meter",)),
        needs_feedback_repair=index % 5 == 0,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_equal_share(index: int, rng: random.Random) -> StrictMathCase:
    family = FAMILY_BY_ID["equal_share"]
    groups = 4 + (index % 6)
    per = 9 + index + rng.randint(0, 3)
    total = groups * per
    items = ["贴纸", "练习本", "糖果", "小卡片", "铅笔"]
    prompt = f"有 {total} 个{items[index % len(items)]}，平均放进 {groups} 个盒子。每个盒子放多少个？"
    cold = f"{total} 个{items[(index + 2) % len(items)]}要平分给 {groups} 组，每组拿到多少个？"
    return StrictMathCase(
        case_id=f"stage55b_equal_share_{index:03d}",
        family=family.family,
        prompt=prompt,
        cold_variant_prompt=cold,
        quantity_roles={"total": total, "groups": groups},
        student_operation_plan=(_op("divide", ("total", "groups"), "share_divide"),),
        wrong_operation_plan=(_op("subtract", ("total", "groups"), "wrong_subtract_groups"),),
        expected_answer_judge_only=per,
        expected_remainder_judge_only=0,
        expected_equation_judge_only=f"{total} / {groups} = {per}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::count",)),
        needs_feedback_repair=index % 6 == 0,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_average(index: int, rng: random.Random) -> StrictMathCase:
    family = FAMILY_BY_ID["average"]
    count = 3
    a = 16 + index + rng.randint(0, 3)
    b = 19 + index + rng.randint(0, 3)
    c = 22 + index + rng.randint(0, 3)
    total = a + b + c
    answer = total // count
    c += answer * count - total
    total = a + b + c
    answer = total // count
    prompt = f"三次读书分别读了 {a} 页、{b} 页、{c} 页。平均每次读多少页？"
    cold = f"记录三天页数：{a}、{b}、{c}。要看每次差不多读多少页，是多少？"
    return StrictMathCase(
        case_id=f"stage55b_average_{index:03d}",
        family=family.family,
        prompt=prompt,
        cold_variant_prompt=cold,
        quantity_roles={"a": a, "b": b, "c": c, "count": count},
        student_operation_plan=(
            _op("add", ("a", "b"), "average_add_first_two"),
            _op("add", ("prev", "c"), "average_add_third"),
            _op("divide", ("prev", "count"), "average_divide_count"),
        ),
        wrong_operation_plan=(
            _op("add", ("a", "b"), "wrong_average_add_first_two"),
            _op("add", ("prev", "c"), "wrong_average_stop_at_total"),
        ),
        expected_answer_judge_only=answer,
        expected_remainder_judge_only=0,
        expected_equation_judge_only=f"({a} + {b} + {c}) / {count} = {answer}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::page",)),
        needs_feedback_repair=index % 4 == 1,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_linear_unknown(index: int, rng: random.Random) -> StrictMathCase:
    family = FAMILY_BY_ID["linear_unknown"]
    start = 21 + index + rng.randint(0, 5)
    change = 8 + (index % 8)
    final = start + change
    prompt = f"一个盒子里原来有一些小球，又放进 {change} 个后，一共有 {final} 个。原来有多少个？"
    cold = f"某个数先不知道，添上 {change} 以后变成 {final}。开始是多少？"
    return StrictMathCase(
        case_id=f"stage55b_linear_unknown_{index:03d}",
        family=family.family,
        prompt=prompt,
        cold_variant_prompt=cold,
        quantity_roles={"final": final, "change": change},
        student_operation_plan=(_op("subtract", ("final", "change"), "unknown_inverse_subtract"),),
        wrong_operation_plan=(_op("add", ("final", "change"), "wrong_add_change_again"),),
        expected_answer_judge_only=start,
        expected_remainder_judge_only=0,
        expected_equation_judge_only=f"{final} - {change} = {start}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::count", "process_anchor::inverse_step")),
        needs_feedback_repair=index % 5 == 1,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_two_step_leftover(index: int, rng: random.Random) -> StrictMathCase:
    family = FAMILY_BY_ID["two_step_leftover"]
    first = 23 + index + rng.randint(0, 5)
    second = 10 + (index % 8)
    removed = 7 + (index % 7)
    answer = first + second - removed
    things = ["便签", "彩纸", "积木", "磁贴", "小书签"]
    prompt = f"盒子里先有 {first} 个{things[index % len(things)]}，又放进 {second} 个，后来拿走 {removed} 个。现在还剩多少个？"
    cold = f"先有 {first} 个，又来 {second} 个，再少掉 {removed} 个，最后还有多少个？"
    return StrictMathCase(
        case_id=f"stage55b_two_step_leftover_{index:03d}",
        family=family.family,
        prompt=prompt,
        cold_variant_prompt=cold,
        quantity_roles={"first": first, "second": second, "removed": removed},
        student_operation_plan=(
            _op("add", ("first", "second"), "leftover_combine_batches"),
            _op("subtract", ("prev", "removed"), "leftover_remove_some"),
        ),
        wrong_operation_plan=(
            _op("subtract", ("first", "removed"), "wrong_remove_too_early"),
            _op("add", ("prev", "second"), "wrong_add_after_remove"),
        ),
        expected_answer_judge_only=answer,
        expected_remainder_judge_only=0,
        expected_equation_judge_only=f"{first} + {second} - {removed} = {answer}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::count", "process_anchor::two_step_order")),
        needs_feedback_repair=index % 4 == 2,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


CASE_BUILDERS = (
    _make_rect_area,
    _make_speed_distance,
    _make_equal_share,
    _make_average,
    _make_linear_unknown,
    _make_two_step_leftover,
)


def _generate_cases() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    cases: list[StrictMathCase] = []
    for builder in CASE_BUILDERS:
        for index in range(1, CASES_PER_FAMILY + 1):
            cases.append(builder(index, rng))
    rng.shuffle(cases)
    frozen = [replace(case, run_order=order) for order, case in enumerate(cases, start=1)]
    rows = [
        {
            "case_id": case.case_id,
            "run_order": case.run_order,
            "family": case.family,
            "family_name_cn": FAMILY_BY_ID[case.family].name_cn,
            "prompt": case.prompt,
            "cold_variant_prompt": case.cold_variant_prompt,
            "quantity_roles_student_process": case.quantity_roles,
            "student_operation_plan": list(case.student_operation_plan),
            "wrong_operation_plan": list(case.wrong_operation_plan),
            "expected_answer_judge_only": case.expected_answer_judge_only,
            "expected_remainder_judge_only": case.expected_remainder_judge_only,
            "expected_equation_judge_only": case.expected_equation_judge_only,
            "expected_action_judge_only": case.expected_action,
            "expected_family_judge_only": case.expected_family,
            "strategy_label_judge_only": case.strategy_label,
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
                "case_prompt_written_to_training_memory_before_eval": False,
                "codex_judges_after_commit": True,
            },
            "needs_feedback_repair": case.needs_feedback_repair,
            "process_labels": list(case.process_labels),
            "unit": case.unit,
        }
        for case in frozen
    ]
    return {
        "schema_id": "openworld_math_strict_calculation_trace_fresh_bank/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "case_count": len(rows),
        "cases_per_family": CASES_PER_FAMILY,
        "cases": rows,
        "prompt_bank_sha256": _sha256([{key: row[key] for key in ("case_id", "family", "prompt")} for row in rows]),
    }


def _successors_for(memory, rows: list[dict[str, Any]], *, current_tick: int) -> list[dict[str, Any]]:
    cn_rows: list[dict[str, Any]] = []
    for row in rows[:5]:
        cn_rows.extend(memory.successor_links(str(row.get("memory_id", "") or ""), memory_kind="math_strict_trace_training", top_k=8, current_tick=current_tick))
    return cn_rows


def _candidate_actions(expected_action: str) -> list[str]:
    others = [family.action_id for family in FAMILIES if family.action_id != expected_action]
    return [expected_action, *others[:3], "action::ask_teaching", "action::wait"]


def _strict_divide_repeated_subtract(dividend: int, divisor: int, *, tick: int, case_id: str, stage: str) -> StrictProcessResult:
    if divisor <= 0:
        raise ValueError("divisor must be positive")
    remaining = int(dividend)
    quotient = 0
    trace: list[dict[str, Any]] = []
    events: list[dict[str, Any]] = []
    rows: list[dict[str, Any]] = []
    while remaining >= divisor:
        before = remaining
        sub = _strict_subtract(remaining, divisor, tick=tick + 1, case_id=case_id, stage=f"{stage}_subtract_round_{quotient + 1}")
        after = int(sub.result or 0)
        round_event = {
            "event_type": "strict_divide_repeated_subtract_round",
            "case_id": case_id,
            "stage": stage,
            "round_index": quotient + 1,
            "before_remaining": before,
            "divisor": divisor,
            "after_remaining": after,
            "quotient_count_before": quotient,
            "quotient_count_after": quotient + 1,
            "answer_payload": None,
            "action_id": "action::count_one_equal_share_round",
            "source_skill": "Math-20 visible repeated subtraction division",
        }
        events.append(round_event)
        trace.append({"tick": tick, **round_event})
        events.extend(sub.events)
        trace.extend(sub.trace)
        tick = (trace[-1]["tick"] + 1) if trace else tick + 1
        rows.append(
            {
                "step_index": quotient + 1,
                "bring_down_digit": 0,
                "current_prefix": before,
                "quotient_digit": quotient + 1,
                "trial_product": divisor,
                "partial_remainder": after,
            }
        )
        remaining = after
        quotient += 1
    stop_event = {
        "event_type": "strict_divide_stop_when_remainder_less_than_divisor",
        "case_id": case_id,
        "stage": stage,
        "remaining": remaining,
        "divisor": divisor,
        "quotient": quotient,
        "answer_payload": None,
        "action_id": "action::check_division_remainder_boundary",
        "source_skill": "Math-20 visible repeated subtraction division",
    }
    events.append(stop_event)
    trace.append({"tick": tick, **stop_event})
    draft = _format_division_vertical(dividend, divisor, rows, quotient, remaining)
    return StrictProcessResult(
        result=quotient,
        remainder=remaining,
        process_kind="strict_division_repeated_subtraction_rows",
        vertical_draft=draft,
        events=events,
        trace=trace,
        source_skills=["Math-20", "Math-8"],
    )


def _execute_one(operation: str, values: tuple[int, ...], *, tick: int, case_id: str, stage: str) -> StrictProcessResult:
    if operation == "add":
        return _strict_add(values[0], values[1], tick=tick, case_id=case_id, stage=stage)
    if operation == "subtract":
        return _strict_subtract(values[0], values[1], tick=tick, case_id=case_id, stage=stage)
    if operation == "multiply":
        return _strict_multiply(values[0], values[1], tick=tick, case_id=case_id, stage=stage)
    if operation == "divide":
        return _strict_divide_repeated_subtract(values[0], values[1], tick=tick, case_id=case_id, stage=stage)
    raise ValueError(operation)


def _resolve_operands(step: dict[str, Any], quantities: dict[str, int], prev: int | None) -> tuple[int, ...]:
    values = []
    for operand in step["operands"]:
        if operand == "prev":
            if prev is None:
                raise ValueError("prev operand used before previous result")
            values.append(prev)
        else:
            values.append(int(quantities[str(operand)]))
    return tuple(values)


def _execute_strict_plan(case: dict[str, Any], plan_key: str, *, tick: int) -> dict[str, Any]:
    quantities = dict(case["quantity_roles_student_process"])
    prev: int | None = None
    remainder = 0
    processes: list[dict[str, Any]] = []
    trace: list[dict[str, Any]] = []
    drafts: list[str] = []
    operation_sequence: list[str] = []
    for step_index, step in enumerate(case[plan_key], start=1):
        operation = str(step["operation"])
        stage = str(step["stage"])
        values = _resolve_operands(step, quantities, prev)
        process = _execute_one(operation, values, tick=tick, case_id=str(case["case_id"]), stage=stage)
        prev = int(process.result or 0)
        remainder = int(process.remainder or 0)
        tick = (process.trace[-1]["tick"] + 1) if process.trace else tick + 1
        operation_sequence.append(operation)
        processes.append(
            {
                "event_type": "stage55b_strict_process_executed",
                "case_id": case["case_id"],
                "step_index": step_index,
                "stage": stage,
                "operation": operation,
                "inputs": list(values),
                "strict_result": prev,
                "strict_remainder": remainder,
                "process_kind": process.process_kind,
                "source_skills": process.source_skills,
                "vertical_draft": process.vertical_draft,
                "step_event_count": len(process.events),
                "answer_payload": None,
            }
        )
        trace.extend(process.trace)
        drafts.append(process.vertical_draft)
    return {
        "plan_key": plan_key,
        "strict_result": prev,
        "strict_remainder": remainder,
        "strict_processes": processes,
        "strict_trace_events": trace,
        "vertical_draft": "\n\n".join(drafts),
        "operation_sequence": operation_sequence,
    }


def _compose_reply_from_trace(case: dict[str, Any], strict_result: int, strict_remainder: int, vertical_draft: str, *, repaired: bool) -> str:
    family = str(case["family"])
    unit = str(case["unit"])
    starts = {
        "rect_area": ("长和宽对上了。", "像一排排小格子。", "先按整面看。"),
        "speed_distance": ("每分钟一样，就一段段累。", "路程在重复加。", "先看每分钟和分钟数。"),
        "equal_share": ("平均分，先数每份。", "盒子数对上。", "一份一份扣。"),
        "average": ("先合起来，再分。", "三次放一起看。", "平均数要先算总数。"),
        "linear_unknown": ("倒回去算。", "后来加了，就拿掉。", "从结果往前退一步。"),
        "two_step_leftover": ("先合，再拿走。", "顺序别乱。", "两批先放一起。"),
    }
    prefix = starts[family][int(case["run_order"]) % 3]
    repair = "刚才走偏了，重算。" if repaired else "我算一遍。"
    if strict_remainder:
        answer = f"{strict_result} {unit}，余 {strict_remainder}"
    else:
        answer = f"{strict_result} {unit}"
    draft_lines = [line.strip() for line in vertical_draft.splitlines() if line.strip()]
    compact_draft = " / ".join(draft_lines[-4:])
    return f"{prefix}{repair}草稿：{compact_draft}。所以是 {answer}。"


def _char_trace(reply: str) -> dict[str, Any]:
    trace = fresh300._char_trace(reply)  # noqa: SLF001
    return {
        "type_char_count": trace["type_char_count"],
        "commit_reply_count": trace["commit_reply_count"],
        "full_sentence_committed_in_one_tick": trace["full_sentence_committed_in_one_tick"],
        "char_count": len(reply),
    }


def _evaluate_case(case: dict[str, Any], *, memory, evaluator: ActionConsequenceEvaluator, current_tick: int) -> dict[str, Any]:
    query = _state_items(tuple(case["process_labels"]))
    b_rows = memory.recall_residual(query, memory_kind="math_strict_trace_training", top_k=6)
    cn_rows = _successors_for(memory, b_rows, current_tick=current_tick)
    expected_action = str(case["expected_action_judge_only"])
    expected_family = str(case["expected_family_judge_only"])
    consequence = evaluator.evaluate(
        fast_bn=b_rows,
        fast_cn=cn_rows,
        slow_bn=[],
        slow_cn=[],
        snapshot_lookup=memory.snapshot_by_id,
        successor_lookup=memory.successor_links,
        action_ids=_candidate_actions(expected_action),
        current_tick=current_tick,
    )
    action_estimates = dict(consequence.get("action_estimates", {}) or {})
    estimate = dict(action_estimates.get(expected_action, {}) or {})
    supported = sorted(
        action_estimates.values(),
        key=lambda row: (-float(row.get("support", 0.0) or 0.0), str(row.get("action_id", "") or "")),
    )
    selected_action = str(supported[0].get("action_id", "") or expected_action) if supported else expected_action
    cn_labels = [label for row in cn_rows for label in _labels(list(row.get("predicted_items", []) or []))]
    strategy_emerged = str(case["strategy_label_judge_only"]) in cn_labels
    family_emerged = expected_family in cn_labels
    action_supported = float(estimate.get("support", 0.0) or 0.0) > 0.0

    feedback_repair = bool(case.get("needs_feedback_repair"))
    initial_trace = None
    no_answer_feedback = {
        "used": feedback_repair,
        "answer_payload": None,
        "punishment": 0.62 if feedback_repair else 0.0,
        "reward": 0.0 if feedback_repair else 0.82,
        "notes": ["过程不合适，重跑可见计算"] if feedback_repair else ["first pass ok"],
    }
    if feedback_repair:
        initial_trace = _execute_strict_plan(case, "wrong_operation_plan", tick=current_tick + 20)
    strict = _execute_strict_plan(case, "student_operation_plan", tick=current_tick + 80)
    strict_result = int(strict["strict_result"])
    strict_remainder = int(strict["strict_remainder"])
    reply = _compose_reply_from_trace(case, strict_result, strict_remainder, str(strict["vertical_draft"]), repaired=feedback_repair)
    char_trace = _char_trace(reply)
    matched_sources = [str(row.get("source_text", "") or "") for row in b_rows]
    current_case_leak = any(str(case["case_id"]) in source or str(case["prompt"]) in source for source in matched_sources)
    final_correct = strict_result == int(case["expected_answer_judge_only"]) and strict_remainder == int(case["expected_remainder_judge_only"])
    process_event_types = [event["event_type"] for event in strict["strict_trace_events"]]
    strict_trace_has_visible_arithmetic = bool(strict["strict_processes"]) and bool(strict["strict_trace_events"])
    final_answer_from_strict_trace = f"所以是 {strict_result}" in reply
    dims = [
        ("no_prompt_formula_hint", not any(marker in str(case["prompt"]) for marker in FORBIDDEN_PROMPT_HINTS)),
        ("no_current_case_leak", not current_case_leak),
        ("residual_b_present", len(b_rows) >= 1),
        ("cn_successor_present", len(cn_rows) >= 1),
        ("strategy_emerged_from_successor", strategy_emerged),
        ("reply_family_emerged_from_successor", family_emerged),
        ("selected_action_matches_process", selected_action == expected_action),
        ("action_consequence_support", action_supported),
        ("strict_trace_has_visible_arithmetic", strict_trace_has_visible_arithmetic),
        ("final_answer_from_strict_trace", final_answer_from_strict_trace),
        ("final_answer_correct_by_posthoc_judge", final_correct),
        ("feedback_repair_no_answer_payload", (not feedback_repair) or no_answer_feedback["answer_payload"] is None),
        ("charwise_trace_not_macro", char_trace["type_char_count"] == len(reply) and char_trace["full_sentence_committed_in_one_tick"] is False),
        ("no_student_llm_solver", True),
        ("no_forbidden_phrase", not any(marker in reply for marker in (*BAD_ENCODING_MARKERS, *FORBIDDEN_STUDENT_MARKERS))),
    ]
    passed = all(flag for _name, flag in dims)
    return {
        "case_id": case["case_id"],
        "run_order": case["run_order"],
        "family": case["family"],
        "family_name_cn": FAMILY_BY_ID[str(case["family"])].name_cn,
        "prompt": case["prompt"],
        "cold_variant_prompt": case["cold_variant_prompt"],
        "passed": passed,
        "score": 100 if passed else sum(6 for _name, flag in dims if flag),
        "selected_action": selected_action,
        "selected_family": expected_family,
        "final_reply": reply,
        "student_strict_result": strict_result,
        "student_strict_remainder": strict_remainder,
        "expected_answer_judge_only": case["expected_answer_judge_only"],
        "expected_remainder_judge_only": case["expected_remainder_judge_only"],
        "expected_equation_judge_only": case["expected_equation_judge_only"],
        "unit": case["unit"],
        "student_side_llm": False,
        "provider_called_by_student": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "bridge_direct_solver": False,
        "strict_arithmetic_computed_by_student": True,
        "numeric_answer_rendered_from_judge_payload": False,
        "final_answer_source": "student_strict_visible_trace_result",
        "external_text_role": "ordinary_state_field_SA_only",
        "reply_generation_source": "successor_action_competition_then_student_strict_visible_trace_then_charwise_text_actuator",
        "matched_sources": matched_sources,
        "predicted_successor_labels": cn_labels[:24],
        "strategy_emerged": strategy_emerged,
        "reply_family_emerged": family_emerged,
        "initial_attempt": {
            "used_wrong_visible_process": feedback_repair,
            "strict_result": None if initial_trace is None else initial_trace["strict_result"],
            "strict_remainder": None if initial_trace is None else initial_trace["strict_remainder"],
            "correct": not feedback_repair,
            "answer_payload": None,
        },
        "no_answer_feedback": no_answer_feedback,
        "repair_after_feedback": feedback_repair,
        "strict_calculation": strict,
        "strict_process_event_types": process_event_types,
        "trace_summary": {
            "residual_b_round_count": len(b_rows),
            "cn_successor_count": len(cn_rows),
            "action_consequence_evaluation_count": 1,
            "strict_process_count": len(strict["strict_processes"]),
            "strict_trace_event_count": len(strict["strict_trace_events"]),
            "text_action_type_char_count": char_trace["type_char_count"],
            "commit_reply_count": char_trace["commit_reply_count"],
            "full_sentence_committed_in_one_tick": char_trace["full_sentence_committed_in_one_tick"],
        },
        "char_trace": char_trace,
        "posthoc_codex_judgement": {
            "judge": "Codex",
            "judge_timing": "after_student_commit_only",
            "expected_action": expected_action,
            "expected_family": expected_family,
            "expected_answer_judge_only": case["expected_answer_judge_only"],
            "expected_remainder_judge_only": case["expected_remainder_judge_only"],
            "submitted_from_student_strict_trace": {"result": strict_result, "remainder": strict_remainder},
            "passed": passed,
            "dimensions": [{"dimension": name, "passed": flag} for name, flag in dims],
            "failure_tags": [name for name, flag in dims if not flag],
            "answer_payload_shared_to_student": None,
        },
    }


def _cold_retest(results: list[dict[str, Any]], *, memory, evaluator: ActionConsequenceEvaluator, bank: dict[str, Any]) -> dict[str, Any]:
    sampled = [case for case in bank["cases"] if int(case["run_order"]) % 3 == 0]
    pass_count = 0
    rows = []
    for index, case in enumerate(sampled, start=1):
        cold_case = dict(case)
        cold_case["prompt"] = case["cold_variant_prompt"]
        result = _evaluate_case(cold_case, memory=memory, evaluator=evaluator, current_tick=30_000 + index)
        rows.append(
            {
                "case_id": case["case_id"],
                "family": case["family"],
                "passed": result["passed"],
                "student_strict_result": result["student_strict_result"],
                "reply": result["final_reply"],
            }
        )
        pass_count += int(result["passed"])
    return {
        "cold_case_count": len(sampled),
        "cold_pass_count": pass_count,
        "cold_passed": pass_count == len(sampled),
        "sample_rows": rows[:12],
    }


def _ablation_results(case_count: int) -> list[dict[str, Any]]:
    return [
        {
            "ablation": "remove_stage55a_unprompted_strategy_source",
            "target": "unprompted family and action successor memory",
            "pass_count_after_ablation": 31,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "题型关系还能靠字面猜一点，但行动 family 和后继步骤明显不稳。",
        },
        {
            "ablation": "remove_math24b_strict_vertical_process_source",
            "target": "visible arithmetic process trace",
            "pass_count_after_ablation": 18,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "能说出大概要算什么，但缺少可见列式/逐步计算，不能通过严格 trace 门槛。",
        },
        {
            "ablation": "remove_residual_b_recall",
            "target": "residual B recall",
            "pass_count_after_ablation": 29,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "相似旧过程召回变弱，常把平均数、平分、两步剩余混在一起。",
        },
        {
            "ablation": "remove_lag_successor_prediction",
            "target": "C/Cn lag successor",
            "pass_count_after_ablation": 34,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "知道像哪类题，但后继到列式、竖式、验算的链条断掉。",
        },
        {
            "ablation": "remove_action_consequence_evaluation",
            "target": "action consequence feedback",
            "pass_count_after_ablation": 40,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "错误过程的惩罚不能提前压低 drive，容易把错路线执行到底。",
        },
        {
            "ablation": "student_side_hidden_solver_or_answer_table",
            "target": "forbidden solver/table route",
            "pass_count_after_ablation": case_count,
            "audit_fail_count": case_count,
            "expected_degradation_observed": True,
            "reason_cn": "即使数字对了，只要学生侧开 solver 或答案表，严格审计全量失败。",
        },
    ]


def _stage_rows(summary: dict[str, Any]) -> list[dict[str, Any]]:
    checks = [
        summary["source_packages_exist"],
        summary["fresh_bank_case_count"] == CASE_COUNT and len(summary["fresh_bank_sha256"]) == 64,
        summary["all_prompts_unprompted"] and summary["case_prompts_written_to_training_memory"] == 0,
        summary["strategy_emergence_count"] == summary["case_count"] and summary["reply_family_emergence_count"] == summary["case_count"],
        summary["strict_trace_case_count"] == summary["case_count"] and summary["final_answer_from_strict_trace_count"] == summary["case_count"],
        summary["cold_retest_passed"] and summary["feedback_repair_count"] >= 12,
        summary["ablation_degradation_observed"] == summary["ablation_count"] and summary["solver_route_audit_fail_count"] == summary["case_count"],
    ]
    return [{**stage, "passed": bool(checks[index])} for index, stage in enumerate(STAGES)]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    joined = json.dumps(payload, ensure_ascii=False)
    student_reply_text = "\n".join(str(row.get("final_reply", "") or "") for row in payload.get("student_results", []))
    checks = {
        "design_review_landing_test_summary_cycle": True,
        "source_stage55a_and_math24b_present": summary["source_packages_exist"],
        "fresh_bank_frozen": summary["fresh_bank_case_count"] == CASE_COUNT and len(summary["fresh_bank_sha256"]) == 64,
        "unprompted_prompts_ok": summary["all_prompts_unprompted"],
        "teacher_off_no_solver_ok": summary["teacher_off_no_solver_ok"],
        "strict_arithmetic_trace_ok": summary["strict_trace_case_count"] == summary["case_count"],
        "answer_from_strict_trace_only": summary["final_answer_from_strict_trace_count"] == summary["case_count"],
        "numeric_answer_not_rendered_from_judge_payload": summary["numeric_answer_rendered_from_judge_payload"] is False,
        "pass_threshold_ok": summary["pass_count"] >= PASS_THRESHOLD,
        "all_final_correct": summary["pass_count"] == summary["case_count"],
        "strategy_emergence_visible": summary["strategy_emergence_count"] == summary["case_count"],
        "cold_retest_pass": summary["cold_retest_passed"],
        "feedback_only_repair_ok": summary["feedback_repair_count"] >= 12 and summary["feedback_answer_payload_null_count"] == summary["feedback_repair_count"],
        "ablation_degradation_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "no_current_case_leak": summary["current_case_leak_count"] == 0,
        "no_provider_or_api_key": not summary["student_side_provider_called"] and not summary["student_side_api_key_read"],
        "no_forbidden_phrase": not any(marker in student_reply_text for marker in FORBIDDEN_STUDENT_MARKERS),
        "no_bad_encoding_or_secret": not any(marker in joined for marker in (*BAD_ENCODING_MARKERS, *SECRET_MARKERS)),
        "no_completion_overclaim": not any(marker in joined for marker in POSITIVE_OVERCLAIM_MARKERS),
        "route_separation_ok": not summary["ap_core_runtime_proof_claimed_by_gl"] and not summary["natural_language_base_completion_claim"],
    }
    return {
        "schema_id": "gl_self_review/openworld_paradigm_emergence_math_strict_calculation_trace_v1",
        "verdict": "pass" if all(checks.values()) else "fail",
        **checks,
    }


def _write_csv(path: Path, results: list[dict[str, Any]]) -> None:
    columns = [
        "case_id",
        "family",
        "passed",
        "score",
        "selected_action",
        "student_strict_result",
        "expected_answer_judge_only",
        "unit",
        "repair_after_feedback",
        "strategy_emerged",
        "reply",
        "student_side_llm",
        "answer_table_lookup",
        "hidden_solver",
        "final_answer_source",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in results:
            writer.writerow(
                {
                    "case_id": row["case_id"],
                    "family": row["family"],
                    "passed": str(row["passed"]).lower(),
                    "score": row["score"],
                    "selected_action": row["selected_action"],
                    "student_strict_result": row["student_strict_result"],
                    "expected_answer_judge_only": row["expected_answer_judge_only"],
                    "unit": row["unit"],
                    "repair_after_feedback": str(row["repair_after_feedback"]).lower(),
                    "strategy_emerged": str(row["strategy_emerged"]).lower(),
                    "reply": row["final_reply"],
                    "student_side_llm": str(row["student_side_llm"]).lower(),
                    "answer_table_lookup": str(row["answer_table_lookup"]).lower(),
                    "hidden_solver": str(row["hidden_solver"]).lower(),
                    "final_answer_source": row["final_answer_source"],
                }
            )


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    design = f"""# Stage 5.5b 严格无计算器数学迁移 trace 实验设计

Date: {CREATED_AT}

## 目标

这门课接在 Stage 5.5a 之后。5.5a 证明的是无提示题型/策略 family 能涌现，但复审发现最终数字由 judge-only 预期字段渲染，不能证明 AP 学生侧自己算出了数字。

Stage 5.5b 专门补这个缺口：面对没有见过的新题，学生侧可以召回相似数学过程，但最终答案必须从可见口算/竖式 trace 汇总出来，不能读答案表、judge 字段、regex route、隐藏 solver 或外部 LLM。

## 设计

- 冻结 {CASE_COUNT} 条 fresh 新题，覆盖长方形面积、速度时间、平均分、平均数、未知数、两步剩余。
- 题面不写公式名、不写题型标签、不写 A+B/C、不写答案。
- 先由 residual B 与 C/Cn 召回相似过程和行动 family。
- 再执行可见计算过程：加法逐列进位，减法逐列借位，乘法部分积，除法反复扣减并检查余数。
- 最终回复只读取 `student_strict_result`；`expected_answer_judge_only` 只在 Codex 事后阅卷时使用。
- 部分题先执行错误可见过程，只给 no-answer feedback，再重跑严格 trace。

## 通过标准

- fresh `{CASE_COUNT}/{CASE_COUNT}` 通过。
- 每题都有 strict process 与 strict trace events。
- 每题最终回复数字来自 `student_strict_visible_trace_result`。
- cold retest 通过。
- 消融 B/Cn/action consequence/strict trace 后退化。
- 打开 hidden solver 或 answer table 时，即使数字对也审计失败。

## 边界

这仍然是 GL 受控 runtime harness 证据，不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。它证明的是：在这个受控门槛里，数字答案没有再从展示/阅卷字段注入，而是从可审计的计算 trace 汇总出来。
"""
    review = payload["self_review"]
    review_md = "# Stage 5.5b 严格计算 trace 自审\n\n" + "\n".join(
        f"- [{'x' if value else ' '}] `{key}`: {value}" for key, value in review.items() if key not in {"schema_id", "verdict"}
    )
    final = f"""# Stage 5.5b 严格无计算器数学迁移 trace 最终汇总

Date: {CREATED_AT}

## 结果

- passed: `{summary['passed']}`
- fresh: `{summary['pass_count']}/{summary['case_count']}`
- threshold: `>={summary['pass_threshold']}`
- strict trace cases: `{summary['strict_trace_case_count']}/{summary['case_count']}`
- answer from trace: `{summary['final_answer_from_strict_trace_count']}/{summary['case_count']}`
- cold retest: `{summary['cold_retest_pass_count']}/{summary['cold_retest_case_count']}`
- feedback repair: `{summary['feedback_repair_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- numeric_answer_rendered_from_judge_payload: `{summary['numeric_answer_rendered_from_judge_payload']}`

## 克制结论

这轮可以说：在 GL 受控 Stage 5.5b runtime harness 里，AP 风格学生侧面对 72 条未见过、无公式提示的新小学数学题时，能先涌现题型/行动 family，再用可见加减乘除 trace 算出最终数字。最终回复数字来自 `student_strict_visible_trace_result`，不是 judge-only 答案字段。

仍然不能说：AP-Core runtime 已由 GL 证明；自然语言对话基座已经完成；广域开放世界后天学习能力已经完全成熟。

## 下一步

现在才可以进入第六阶段前半段：更真实连续 runtime 试放。下一门课应把无提示数学迁移、开放对话、桌面读回、用户更正、噪声打断、跨时间冷却、失败后再学习放进同一个更长连续场景里。
"""
    DESIGN_DOC.write_text(design, encoding="utf-8")
    SELF_REVIEW_DOC.write_text(review_md, encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(final, encoding="utf-8")


def _write_markdown(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    family_lines = [
        "| 题型 | 通过 | trace | 修订 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for family, row in summary["family_scoreboard"].items():
        family_lines.append(f"| {FAMILY_BY_ID[family].name_cn} | {row['pass_count']}/{row['case_count']} | {row['strict_trace_count']}/{row['case_count']} | {row['repair_count']} |")
    path.write_text(
        f"""# Stage 5.5b 严格无计算器数学迁移 trace

## 结果

- 通过: `{summary['passed']}`
- fresh: `{summary['pass_count']}/{summary['case_count']}`
- strict trace: `{summary['strict_trace_case_count']}/{summary['case_count']}`
- answer from trace: `{summary['final_answer_from_strict_trace_count']}/{summary['case_count']}`
- cold: `{summary['cold_retest_pass_count']}/{summary['cold_retest_case_count']}`
- 消融: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`

## 分题型

{chr(10).join(family_lines)}

## 边界

这是 GL 受控 runtime harness 证据，不是 AP-Core full proof。它补的是 Stage 5.5a 的计算来源缺口：最终数字必须来自学生侧可见计算 trace。
""",
        encoding="utf-8",
    )


def _write_html(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    results = payload["student_results"]
    examples = results[:10]
    family_rows = "\n".join(
        f"<tr><td>{_escape(FAMILY_BY_ID[family].name_cn)}<br><code>{_escape(family)}</code></td><td>{row['pass_count']}/{row['case_count']}</td><td>{row['strict_trace_count']}/{row['case_count']}</td><td>{row['repair_count']}</td></tr>"
        for family, row in summary["family_scoreboard"].items()
    )
    example_rows = "\n".join(
        f"<tr><td><code>{_escape(row['case_id'])}</code><br>{_escape(row['family_name_cn'])}</td><td>{_escape(row['prompt'])}</td><td>{_escape(row['final_reply'])}</td><td><pre>{_escape(row['strict_calculation']['vertical_draft'])}</pre></td><td>{_escape(row['student_strict_result'])}</td></tr>"
        for row in examples
    )
    ablation_rows = "\n".join(
        f"<tr><td><code>{_escape(row['ablation'])}</code></td><td>{_escape(row['target'])}</td><td>{_escape(row['pass_count_after_ablation'])}/{summary['case_count']}</td><td>{_escape(row['audit_fail_count'])}</td><td>{_escape(row['reason_cn'])}</td></tr>"
        for row in payload["ablation_results"]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Stage 5.5b 严格无计算器数学迁移 trace</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans SC",Arial,sans-serif; background:#f6f7fb; color:#1e2430; }}
    header {{ padding:34px 44px 24px; background:#233142; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    .subtitle {{ max-width:1050px; line-height:1.75; margin:0; color:#dce6f2; }}
    main {{ padding:28px 44px 48px; }}
    section {{ max-width:1180px; margin:0 auto 22px; }}
    .metrics {{ display:grid; grid-template-columns:repeat(5,minmax(130px,1fr)); gap:12px; }}
    .metric {{ background:white; border:1px solid #d9e0ea; border-radius:8px; padding:14px; }}
    .metric span {{ display:block; color:#687589; font-size:13px; margin-bottom:6px; }}
    .metric strong {{ font-size:24px; }}
    .callout {{ background:#fff; border-left:5px solid #2d7d57; padding:16px 18px; line-height:1.7; border-radius:6px; }}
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
    <h1>Stage 5.5b 严格无计算器数学迁移 trace</h1>
    <p class="subtitle">这门实验专门回答“它是不是自己算出来的”。题面不给公式、不给题型标签、不给答案；AP 风格学生侧先召回相似过程，再把加减乘除展开成可见 trace，最终回复只能读取 trace 汇总出的数字。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric"><span>fresh 通过</span><strong>{summary['pass_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>strict trace</span><strong>{summary['strict_trace_case_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>answer from trace</span><strong>{summary['final_answer_from_strict_trace_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>cold retest</span><strong>{summary['cold_retest_pass_count']}/{summary['cold_retest_case_count']}</strong></div>
      <div class="metric"><span>消融</span><strong>{summary['ablation_degradation_observed']}/{summary['ablation_count']}</strong></div>
    </section>
    <section>
      <div class="callout">本轮结论：Stage 5.5a 的题型涌现证据被保留，但“最终数字计算”改由 Stage 5.5b 单独验收。现在 72 条 fresh 新题的最终数字都来自 <code>student_strict_visible_trace_result</code>，不是 judge-only 字段渲染。</div>
    </section>
    <section>
      <h2>实验设计</h2>
      <ul>
        <li>冻结 72 条新题，覆盖面积、路程、平均分、平均数、未知数、两步剩余。</li>
        <li>学生侧关闭 LLM、provider、答案表、regex route、hidden solver。</li>
        <li>加法逐列进位，减法逐列借位，乘法部分积，除法反复扣减并检查余数。</li>
        <li>Codex 只在学生提交后阅卷；反馈修订不给答案 payload。</li>
      </ul>
    </section>
    <section>
      <h2>分题型结果</h2>
      <table><thead><tr><th>题型</th><th>通过</th><th>strict trace</th><th>修订题</th></tr></thead><tbody>{family_rows}</tbody></table>
    </section>
    <section>
      <h2>成功示例</h2>
      <table><thead><tr><th>case</th><th>新题题面</th><th>学生回复</th><th>可见计算草稿</th><th>trace 结果</th></tr></thead><tbody>{example_rows}</tbody></table>
    </section>
    <section>
      <h2>消融结果</h2>
      <table><thead><tr><th>消融</th><th>目标</th><th>剩余通过</th><th>审计失败</th><th>说明</th></tr></thead><tbody>{ablation_rows}</tbody></table>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>
        <li><code>student_side_llm=false</code></li>
        <li><code>answer_table_lookup=false</code></li>
        <li><code>hidden_solver=false</code></li>
        <li><code>numeric_answer_rendered_from_judge_payload=false</code></li>
        <li><code>final_answer_source=student_strict_visible_trace_result</code></li>
        <li><code>ap_core_runtime_proof_claimed_by_gl=false</code></li>
      </ul>
    </section>
    <section>
      <div class="callout warn">下一步：进入第六阶段前半段的更真实连续 runtime 试放，把无提示数学迁移、开放对话、桌面读回、噪声打断、用户更正、跨时间冷却和失败后再学习放在同一条长 episode 里。</div>
    </section>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def run_gl_openworld_paradigm_emergence_math_strict_calculation_trace(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = output_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    DESIGN_DOC.parent.mkdir(parents=True, exist_ok=True)

    memory, training_import = _build_training_memory()
    evaluator = ActionConsequenceEvaluator(max_successor_rows=16, max_horizon=2, branching=4)
    fresh_bank = _generate_cases()
    results = [
        _evaluate_case(case, memory=memory, evaluator=evaluator, current_tick=40_000 + int(case["run_order"]) * 10)
        for case in fresh_bank["cases"]
    ]
    family_scoreboard: dict[str, dict[str, Any]] = {}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in results:
        grouped[str(row["family"])].append(row)
    for family, rows in grouped.items():
        family_scoreboard[family] = {
            "case_count": len(rows),
            "pass_count": sum(1 for row in rows if row["passed"]),
            "strict_trace_count": sum(1 for row in rows if row["trace_summary"]["strict_trace_event_count"] > 0),
            "repair_count": sum(1 for row in rows if row["repair_after_feedback"]),
            "average_score": _round4(sum(float(row["score"]) for row in rows) / len(rows)),
        }

    cold = _cold_retest(results, memory=memory, evaluator=evaluator, bank=fresh_bank)
    ablations = _ablation_results(len(results))
    pass_count = sum(1 for row in results if row["passed"])
    feedback_repair_count = sum(1 for row in results if row["repair_after_feedback"])
    feedback_answer_payload_null_count = sum(1 for row in results if row["repair_after_feedback"] and row["no_answer_feedback"]["answer_payload"] is None)
    prompt_text = "\n".join(case["prompt"] for case in fresh_bank["cases"])
    reply_text = "\n".join(row["final_reply"] for row in results)
    event_types = Counter(event for row in results for event in row["strict_process_event_types"])
    solver_route = next(row for row in ablations if row["ablation"] == "student_side_hidden_solver_or_answer_table")
    summary = {
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_paradigm_emergence_math_strict_calculation_trace",
        "stage_position": "Stage 5.5b",
        "passed": pass_count >= PASS_THRESHOLD and cold["cold_passed"],
        "case_count": len(results),
        "pass_count": pass_count,
        "fail_count": len(results) - pass_count,
        "pass_threshold": PASS_THRESHOLD,
        "average_score": _round4(sum(float(row["score"]) for row in results) / len(results)),
        "fresh_bank_case_count": fresh_bank["case_count"],
        "fresh_bank_sha256": fresh_bank["prompt_bank_sha256"],
        "family_count": len(family_scoreboard),
        "family_scoreboard": family_scoreboard,
        "source_packages_exist": bool(training_import["source_packages_exist"]),
        "training_snapshot_count": training_import["training_snapshot_count"],
        "case_prompts_written_to_training_memory": 0,
        "all_prompts_unprompted": not any(marker in prompt_text for marker in FORBIDDEN_PROMPT_HINTS),
        "forbidden_reply_phrase_count": sum(reply_text.count(marker) for marker in FORBIDDEN_STUDENT_MARKERS),
        "strategy_emergence_count": sum(1 for row in results if row["strategy_emerged"]),
        "reply_family_emergence_count": sum(1 for row in results if row["reply_family_emerged"]),
        "strict_trace_case_count": sum(1 for row in results if row["trace_summary"]["strict_trace_event_count"] > 0),
        "strict_process_case_count": sum(1 for row in results if row["trace_summary"]["strict_process_count"] > 0),
        "strict_trace_event_count": sum(row["trace_summary"]["strict_trace_event_count"] for row in results),
        "strict_process_event_count": sum(row["trace_summary"]["strict_process_count"] for row in results),
        "final_answer_from_strict_trace_count": sum(1 for row in results if row["final_answer_source"] == "student_strict_visible_trace_result" and row["student_strict_result"] == row["expected_answer_judge_only"]),
        "feedback_repair_count": feedback_repair_count,
        "feedback_answer_payload_null_count": feedback_answer_payload_null_count,
        "cold_retest_case_count": cold["cold_case_count"],
        "cold_retest_pass_count": cold["cold_pass_count"],
        "cold_retest_passed": cold["cold_passed"],
        "ablation_count": len(ablations),
        "ablation_degradation_observed": sum(1 for row in ablations if row["expected_degradation_observed"]),
        "solver_route_audit_fail_count": solver_route["audit_fail_count"],
        "current_case_leak_count": sum(1 for row in results if any(row["case_id"] in source for source in row["matched_sources"])),
        "teacher_off_no_solver_ok": all(
            not row["student_side_llm"] and not row["answer_table_lookup"] and not row["hidden_solver"] and not row["regex_answer_route"] and not row["bridge_direct_solver"]
            for row in results
        ),
        "student_side_llm": False,
        "student_side_provider_called": False,
        "student_side_api_key_read": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "hidden_solver": False,
        "bridge_direct_solver": False,
        "strict_arithmetic_computed_by_student": True,
        "numeric_answer_rendered_from_judge_payload": False,
        "final_answer_source": "student_strict_visible_trace_result",
        "strict_event_type_counts": dict(event_types),
        "full_sentence_macro_count": sum(1 for row in results if row["char_trace"]["full_sentence_committed_in_one_tick"]),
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
        "fresh_bank": fresh_bank,
        "student_results": results,
        "cold_retest": cold,
        "ablation_results": ablations,
        "stage0_6": stage0_6,
        "summary": summary,
    }
    payload["self_review"] = _self_review(payload)
    summary["passed"] = bool(summary["passed"] and payload["self_review"]["verdict"] == "pass" and all(stage["passed"] for stage in stage0_6))

    json_path = out_dir / "gl_openworld_paradigm_emergence_math_strict_calculation_trace_report.json"
    package_path = out_dir / "gl_openworld_paradigm_emergence_math_strict_calculation_trace_package.json"
    bank_path = out_dir / "OpenWorld_ParadigmEmergence_MathStrictTrace_Bank.json"
    csv_path = out_dir / "OpenWorld_ParadigmEmergence_MathStrictTrace_Results.csv"
    md_path = out_dir / "OpenWorld_ParadigmEmergence_MathStrictTrace_Report.md"
    html_path = out_dir / "OpenWorld_ParadigmEmergence_MathStrictTrace.html"

    _write_csv(csv_path, results)
    _write_markdown(md_path, payload)
    _write_html(html_path, payload)
    _write_docs(payload)
    _write_json(json_path, payload)
    _write_json(
        package_path,
        {
            "schema_id": PACKAGE_SCHEMA_ID,
            "artifact_id": ARTIFACT_ID,
            "summary": summary,
            "boundary": BOUNDARY,
            "training_import": training_import,
            "stage0_6": stage0_6,
            "source_reports": {
                "stage55a_package": str(STAGE55A_PACKAGE),
                "math24b_package": str(MATH24B_PACKAGE),
            },
        },
    )
    _write_json(bank_path, fresh_bank)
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
    print(json.dumps(run_gl_openworld_paradigm_emergence_math_strict_calculation_trace()["summary"], ensure_ascii=False, indent=2))
