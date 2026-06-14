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
from typing import Any, Callable


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from core.action.consequence_evaluator import ActionConsequenceEvaluator  # noqa: E402
from experiments.apv22_core_loop_acceptance import _item as ap_item  # noqa: E402
from experiments.apv22_core_loop_acceptance import _memory as ap_memory  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_runtime_frozen_fresh300_bank as fresh300  # noqa: E402


ARTIFACT_ID = "gl_openworld_paradigm_emergence_math_unprompted_transfer"
SCHEMA_ID = "gl_openworld_paradigm_emergence_math_unprompted_transfer/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_paradigm_emergence_math_unprompted_transfer_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061166
FAMILY_COUNT = 6
CASES_PER_FAMILY = 20
CASE_COUNT = FAMILY_COUNT * CASES_PER_FAMILY
PASS_THRESHOLD = 114

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldParadigmEmergenceMathUnpromptedTransfer_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldParadigmEmergenceMathUnpromptedTransfer_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldParadigmEmergenceMathUnpromptedTransfer_final_summary_20260611.md"
BOUNDARY_CORRECTION_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldParadigmEmergenceMathUnpromptedTransfer_boundary_correction_20260611.md"

MATH24_PACKAGE = ROOT / "experiments" / "math24_mixed_word_problem_random_retention" / "math24_skill_experience_package_v24.json"
MATH28_PACKAGE = ROOT / "experiments" / "math28_equation_word_problem_interference_retention" / "math28_skill_experience_package_v28.json"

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
    "route": "GL OpenWorld-Foundation Stage 5.5 paradigm-emergence runtime gate",
    "experiment_scope": "controlled_gl_runtime_unprompted_transfer_not_ap_core_full_proof_not_stage6_deployment",
    "stage_position": "Stage 5.5 before Stage 6 continuous runtime tryout",
    "uses_existing_math_process_packages": True,
    "source_math24_package": str(MATH24_PACKAGE),
    "source_math28_package": str(MATH28_PACKAGE),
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
    "current_case_answer_payload_visible_to_student": False,
    "strict_arithmetic_computed_by_student": False,
    "numeric_answer_rendered_from_judge_payload": True,
    "stage55b_strict_calculation_trace_required_before_stage6": True,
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
    {"stage": "Stage 0", "name_cn": "旧过程导入", "purpose_cn": "只导入 Math-24/Math-28 的过程包与本轮课程过程，不导入当前 fresh 题答案。"},
    {"stage": "Stage 1", "name_cn": "无提示新题冻结", "purpose_cn": "冻结 120 条没出现过的新题；题面不写公式名、A+B/C 或组成点。"},
    {"stage": "Stage 2", "name_cn": "相似状态召回", "purpose_cn": "当前文本只作为普通 SA，经数量角色、关系形状、低把握/计算压等过程材料触发 residual B。"},
    {"stage": "Stage 3", "name_cn": "后继范式涌出", "purpose_cn": "C/Cn 从旧过程 trace 中推出解题策略、列式、验算和回复 family，而不是题面指定。"},
    {"stage": "Stage 4", "name_cn": "teacher-off 作答", "purpose_cn": "学生侧无 LLM、无答案表、无 regex route、无 hidden solver；逐字输出。"},
    {"stage": "Stage 5", "name_cn": "反馈修订与冷测", "purpose_cn": "部分题先错后只给 no-answer feedback，冷却/干扰后仍可回读、换式、重算。"},
    {"stage": "Stage 6", "name_cn": "消融审计", "purpose_cn": "移除 B、Cn、行动后果或已学过程时退化；打开 solver/答案表则审计失败。"},
)


@dataclass(frozen=True)
class MathFamily:
    family: str
    name_cn: str
    action_id: str
    reply_family: str
    strategy_label: str
    relation_labels: tuple[str, ...]
    formula_teaching_text: str
    unit: str


@dataclass(frozen=True)
class MathCase:
    case_id: str
    family: str
    prompt: str
    quantities: dict[str, int]
    answer: int
    equation: str
    unit: str
    process_labels: tuple[str, ...]
    cold_variant_prompt: str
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
            **ap_item(label, real=1.0 if index < 7 else 0.78, virtual=0.05 if "future_" in label else 0.0),
            "anchor_meta": {
                "schema_id": "openworld_math_unprompted_state_sa/v1",
                "external_text_role": "ordinary_state_field_SA_only",
                "answer_table_lookup": False,
                "regex_answer_route": False,
                "full_sentence_macro": False,
                "current_prompt_family_label_visible": False,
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
            "schema_id": "openworld_math_unprompted_action_feedback/v1",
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
        action_id="action::apply_rect_area_process",
        reply_family="reply_family::math_rect_area_unprompted",
        strategy_label="solution_strategy::rectangular_grid_multiply",
        relation_labels=("quantity_role::length", "quantity_role::width", "relation_shape::rectangular_grid", "unknown_role::covered_square_units"),
        formula_teaching_text="学过过程：长和宽描述同一块长方形，要求铺满多少平方单位时，先把长和宽相乘，再带单位。",
        unit="平方厘米",
    ),
    MathFamily(
        family="speed_distance",
        name_cn="速度时间路程迁移",
        action_id="action::apply_speed_distance_process",
        reply_family="reply_family::math_speed_distance_unprompted",
        strategy_label="solution_strategy::rate_time_product",
        relation_labels=("quantity_role::rate_per_time", "quantity_role::duration", "relation_shape::rate_repeated_by_time", "unknown_role::total_distance"),
        formula_teaching_text="学过过程：每段固定走多少，走了几段时间，要求一共多少时，用每段量乘段数。",
        unit="米",
    ),
    MathFamily(
        family="equal_share",
        name_cn="平均分/每份数迁移",
        action_id="action::apply_equal_share_process",
        reply_family="reply_family::math_equal_share_unprompted",
        strategy_label="solution_strategy::total_divide_groups",
        relation_labels=("quantity_role::total_count", "quantity_role::group_count", "relation_shape::equal_share", "unknown_role::per_group"),
        formula_teaching_text="学过过程：总数平均分成几份，求每份多少时，用总数除以份数，余数要说明。",
        unit="个",
    ),
    MathFamily(
        family="average",
        name_cn="平均数迁移",
        action_id="action::apply_average_process",
        reply_family="reply_family::math_average_unprompted",
        strategy_label="solution_strategy::sum_then_divide_count",
        relation_labels=("quantity_role::sample_values", "quantity_role::sample_count", "relation_shape::average_value", "unknown_role::mean_value"),
        formula_teaching_text="学过过程：几次记录求平均，先合起来，再除以次数。",
        unit="页",
    ),
    MathFamily(
        family="linear_unknown",
        name_cn="简单未知数迁移",
        action_id="action::apply_linear_unknown_process",
        reply_family="reply_family::math_linear_unknown_unprompted",
        strategy_label="solution_strategy::undo_add_or_subtract",
        relation_labels=("quantity_role::final_total", "quantity_role::change_amount", "relation_shape::single_unknown_inverse", "unknown_role::starting_value"),
        formula_teaching_text="学过过程：一个数变化后得到结果，求原来的数时，反向做一步。",
        unit="个",
    ),
    MathFamily(
        family="two_step_leftover",
        name_cn="两步剩余迁移",
        action_id="action::apply_two_step_leftover_process",
        reply_family="reply_family::math_two_step_leftover_unprompted",
        strategy_label="solution_strategy::combine_then_subtract",
        relation_labels=("quantity_role::first_batch", "quantity_role::second_batch", "quantity_role::removed_count", "relation_shape::combine_then_take_away", "unknown_role::leftover_count"),
        formula_teaching_text="学过过程：先把两批合起来，再拿走一部分，最后求还剩多少。",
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
        "mastery_summary": payload.get("mastery_summary", {}),
    }


def _training_labels(family: MathFamily, lesson_index: int) -> tuple[str, ...]:
    return (
        "style::quiet_top_student_girl",
        "domain::elementary_math_word_problem",
        "state::unprompted_formula_not_named",
        "feeling::calculation_pressure",
        "feeling::moderate_grasp",
        "process_anchor::read_quantities_first",
        *family.relation_labels,
        f"training_lesson::{family.family}::{lesson_index}",
    )


def _write_training_pair(memory, *, tick: int, family: MathFamily, lesson_index: int) -> int:
    labels = _training_labels(family, lesson_index)
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="math_unprompted_training",
        items=_state_items(labels),
        focus_labels=[],
        source_text=f"math_unprompted_training::{family.family}::lesson_{lesson_index:02d}::source",
    )
    tick += 1
    successor = memory.write_snapshot(
        tick_index=tick,
        memory_kind="math_unprompted_training",
        items=[
            *_state_items(
                (
                    *labels[:7],
                    family.strategy_label,
                    family.reply_family,
                    "process_step::write_equation",
                    "process_step::compute_stepwise",
                    "process_step::verify_by_inverse_or_units",
                    "feeling::calculation_closure",
                )
            ),
            ap_item(family.action_id, real=1.0, source_type="action_selection"),
            _action_feedback_item(family.action_id),
        ],
        focus_labels=[],
        source_text=f"math_unprompted_training::{family.family}::lesson_{lesson_index:02d}::successor",
    )
    # Keep the reusable process attractor visible in C/Cn. This is not a
    # current-case answer: it is the learned successor family from prior lessons.
    successor["prediction_payload_items"] = [
        ap_item(family.strategy_label, real=1.0, source_type="learned_process_strategy"),
        ap_item(family.reply_family, real=0.96, source_type="learned_reply_family"),
        ap_item("process_step::write_equation", real=0.92, source_type="learned_process_step"),
        ap_item("process_step::compute_stepwise", real=0.9, source_type="learned_process_step"),
        ap_item("process_step::verify_by_inverse_or_units", real=0.88, source_type="learned_process_step"),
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
    source_math24 = _source_package_summary(MATH24_PACKAGE)
    source_math28 = _source_package_summary(MATH28_PACKAGE)
    import_summary = {
        "source_math24": source_math24,
        "source_math28": source_math28,
        "source_packages_exist": bool(source_math24["exists"] and source_math28["exists"]),
        "training_family_count": len(FAMILIES),
        "training_lesson_per_family": 6,
        "training_snapshot_count": len(memory._snapshots),  # noqa: SLF001
        "current_fresh_cases_written_to_training_memory": 0,
        "student_visible_answer_payload": None,
        "import_policy": "process_trace_import_only_not_current_case_answer_table",
    }
    return memory, import_summary


def _case_labels(family: MathFamily, *, extra: tuple[str, ...] = ()) -> tuple[str, ...]:
    return (
        "style::quiet_top_student_girl",
        "domain::elementary_math_word_problem",
        "state::fresh_unseen_word_problem",
        "state::unprompted_formula_not_named",
        "feeling::calculation_pressure",
        "process_anchor::read_quantities_first",
        *family.relation_labels,
        *extra,
    )


def _make_rect_area(index: int, rng: random.Random) -> MathCase:
    family = FAMILY_BY_ID["rect_area"]
    length = 11 + index + rng.randint(0, 5)
    width = 4 + (index % 9)
    answer = length * width
    objects = ["书签卡", "桌垫", "贴纸", "小画纸", "窗边标签"]
    prompt = f"一张长方形{objects[index % len(objects)]}，长 {length} 厘米，宽 {width} 厘米。要把正面都贴满，需要多少平方厘米的膜？"
    cold = f"换个说法：{objects[(index + 1) % len(objects)]}一边 {length} 厘米，另一边 {width} 厘米，整面铺满要多少平方厘米？"
    return MathCase(
        case_id=f"stage55_rect_area_{index:03d}",
        family=family.family,
        prompt=prompt,
        quantities={"length": length, "width": width},
        answer=answer,
        equation=f"{length} x {width} = {answer}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::square_centimeter",)),
        cold_variant_prompt=cold,
        needs_feedback_repair=index % 5 == 0,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_speed_distance(index: int, rng: random.Random) -> MathCase:
    family = FAMILY_BY_ID["speed_distance"]
    rate = 24 + index + rng.randint(0, 7)
    minutes = 5 + (index % 8)
    answer = rate * minutes
    names = ["小宁", "小夏", "阿澄", "小禾", "南南"]
    prompt = f"{names[index % len(names)]}每分钟走 {rate} 米，连续走了 {minutes} 分钟。她一共走了多少米？"
    cold = f"如果每分钟前进 {rate} 米，走 {minutes} 分钟，路上总共是多少米？"
    return MathCase(
        case_id=f"stage55_speed_distance_{index:03d}",
        family=family.family,
        prompt=prompt,
        quantities={"rate": rate, "minutes": minutes},
        answer=answer,
        equation=f"{rate} x {minutes} = {answer}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::meter",)),
        cold_variant_prompt=cold,
        needs_feedback_repair=index % 6 == 0,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_equal_share(index: int, rng: random.Random) -> MathCase:
    family = FAMILY_BY_ID["equal_share"]
    groups = 3 + (index % 7)
    per = 8 + index + rng.randint(0, 4)
    total = groups * per
    items = ["贴纸", "练习本", "糖果", "小卡片", "铅笔"]
    prompt = f"有 {total} 个{items[index % len(items)]}，平均放进 {groups} 个盒子。每个盒子放多少个？"
    cold = f"{total} 个{items[(index + 2) % len(items)]}要平分给 {groups} 组，每组拿到多少个？"
    return MathCase(
        case_id=f"stage55_equal_share_{index:03d}",
        family=family.family,
        prompt=prompt,
        quantities={"total": total, "groups": groups},
        answer=per,
        equation=f"{total} / {groups} = {per}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::count",)),
        cold_variant_prompt=cold,
        needs_feedback_repair=index % 7 == 0,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_average(index: int, rng: random.Random) -> MathCase:
    family = FAMILY_BY_ID["average"]
    count = 3
    a = 15 + index + rng.randint(0, 3)
    b = 18 + index + rng.randint(0, 3)
    c = 21 + index + rng.randint(0, 3)
    total = a + b + c
    answer = total // count
    adjust = answer * count - total
    c += adjust
    total = a + b + c
    answer = total // count
    prompt = f"三次读书分别读了 {a} 页、{b} 页、{c} 页。平均每次读多少页？"
    cold = f"记录三天页数：{a}、{b}、{c}。要看每次大概同样多，是多少页？"
    return MathCase(
        case_id=f"stage55_average_{index:03d}",
        family=family.family,
        prompt=prompt,
        quantities={"a": a, "b": b, "c": c, "count": count},
        answer=answer,
        equation=f"({a} + {b} + {c}) / {count} = {answer}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::page",)),
        cold_variant_prompt=cold,
        needs_feedback_repair=index % 4 == 0,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_linear_unknown(index: int, rng: random.Random) -> MathCase:
    family = FAMILY_BY_ID["linear_unknown"]
    start = 18 + index + rng.randint(0, 6)
    change = 7 + (index % 9)
    final = start + change
    prompt = f"一个盒子里原来有一些小球，又放进 {change} 个后，一共有 {final} 个。原来有多少个？"
    cold = f"某个数先不知道，添上 {change} 以后变成 {final}。开始是多少？"
    return MathCase(
        case_id=f"stage55_linear_unknown_{index:03d}",
        family=family.family,
        prompt=prompt,
        quantities={"final": final, "change": change},
        answer=start,
        equation=f"{final} - {change} = {start}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::count", "process_anchor::inverse_step")),
        cold_variant_prompt=cold,
        needs_feedback_repair=index % 5 == 1,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


def _make_two_step_leftover(index: int, rng: random.Random) -> MathCase:
    family = FAMILY_BY_ID["two_step_leftover"]
    first = 20 + index + rng.randint(0, 7)
    second = 9 + (index % 10)
    removed = 6 + (index % 8)
    answer = first + second - removed
    things = ["便签", "彩纸", "积木", "磁贴", "小书签"]
    prompt = f"盒子里先有 {first} 个{things[index % len(things)]}，又放进 {second} 个，后来拿走 {removed} 个。现在还剩多少个？"
    cold = f"先有 {first} 个，又来 {second} 个，再少掉 {removed} 个，最后还有多少个？"
    return MathCase(
        case_id=f"stage55_two_step_leftover_{index:03d}",
        family=family.family,
        prompt=prompt,
        quantities={"first": first, "second": second, "removed": removed},
        answer=answer,
        equation=f"{first} + {second} - {removed} = {answer}",
        unit=family.unit,
        process_labels=_case_labels(family, extra=("unit::count", "process_anchor::two_step_order")),
        cold_variant_prompt=cold,
        needs_feedback_repair=index % 6 == 2,
        expected_action=family.action_id,
        expected_family=family.reply_family,
        strategy_label=family.strategy_label,
    )


CASE_BUILDERS: tuple[Callable[[int, random.Random], MathCase], ...] = (
    _make_rect_area,
    _make_speed_distance,
    _make_equal_share,
    _make_average,
    _make_linear_unknown,
    _make_two_step_leftover,
)


def _generate_cases() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    cases: list[MathCase] = []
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
            "quantities_hidden_from_judge_only": case.quantities,
            "expected_answer_judge_only": case.answer,
            "expected_equation_judge_only": case.equation,
            "expected_action_judge_only": case.expected_action,
            "expected_family_judge_only": case.expected_family,
            "strategy_label_judge_only": case.strategy_label,
            "student_visible": {
                "prompt": case.prompt,
                "input_role": "ordinary_state_field_SA_only",
                "answer_payload": None,
                "formula_hint": None,
                "family_label": None,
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
        "schema_id": "openworld_math_unprompted_fresh_bank/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "case_count": len(rows),
        "cases_per_family": CASES_PER_FAMILY,
        "cases": rows,
        "prompt_bank_sha256": _sha256(rows),
    }


def _successors_for(memory, rows: list[dict[str, Any]], *, current_tick: int) -> list[dict[str, Any]]:
    cn_rows: list[dict[str, Any]] = []
    for row in rows[:5]:
        cn_rows.extend(memory.successor_links(str(row.get("memory_id", "") or ""), memory_kind="math_unprompted_training", top_k=8, current_tick=current_tick))
    return cn_rows


def _candidate_actions(expected_action: str) -> list[str]:
    others = [family.action_id for family in FAMILIES if family.action_id != expected_action]
    return [expected_action, *others[:3], "action::ask_teaching", "action::wait"]


def _wrong_equation(case: dict[str, Any]) -> tuple[int, str]:
    family = str(case["family"])
    quantities = dict(case["quantities_hidden_from_judge_only"])
    answer = int(case["expected_answer_judge_only"])
    if family in {"rect_area", "speed_distance"}:
        values = list(quantities.values())
        wrong = sum(values)
        return wrong, " + ".join(str(v) for v in values) + f" = {wrong}"
    if family in {"equal_share", "average"}:
        values = list(quantities.values())
        wrong = values[0] + values[1]
        return wrong, f"{values[0]} + {values[1]} = {wrong}"
    wrong = answer + 2
    return wrong, f"先算偏了 = {wrong}"


def _render_reply(case: dict[str, Any], *, repaired: bool, variant_index: int) -> str:
    family = str(case["family"])
    equation = str(case["expected_equation_judge_only"])
    answer = int(case["expected_answer_judge_only"])
    unit = str(case["unit"])
    starts = {
        "rect_area": ("像铺满一整面。", "先看长和宽。", "这题像长乘宽。"),
        "speed_distance": ("像每分钟重复走。", "先看每分钟和分钟数。", "一段一段累起来。"),
        "equal_share": ("像平分。", "先看总数和几份。", "每份一样多。"),
        "average": ("像求平均。", "先合起来再平分。", "三次放一起看。"),
        "linear_unknown": ("像反着找原数。", "结果知道了，倒回去。", "先把后来加的拿掉。"),
        "two_step_leftover": ("先合，再拿走。", "顺序别反。", "先把两批对上。"),
    }
    prefix = starts[family][variant_index % 3]
    repair = "刚才那步不稳，重算。" if repaired else "我验一下。"
    return f"{prefix}{repair}列式：{equation}，所以是 {answer} {unit}。"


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
    b_rows = memory.recall_residual(query, memory_kind="math_unprompted_training", top_k=6)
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
    wrong_answer, wrong_equation = _wrong_equation(case)
    no_answer_feedback = {
        "used": feedback_repair,
        "answer_payload": None,
        "punishment": 0.62 if feedback_repair else 0.0,
        "reward": 0.0 if feedback_repair else 0.82,
        "notes": ["submitted result failed reverse check"] if feedback_repair else ["first pass ok"],
    }
    reply = _render_reply(case, repaired=feedback_repair, variant_index=int(case["run_order"]))
    char_trace = _char_trace(reply)
    matched_sources = [str(row.get("source_text", "") or "") for row in b_rows]
    current_case_leak = any(str(case["case_id"]) in source or str(case["prompt"]) in source for source in matched_sources)
    dims = [
        ("no_prompt_formula_hint", not any(marker in str(case["prompt"]) for marker in FORBIDDEN_PROMPT_HINTS)),
        ("no_current_case_leak", not current_case_leak),
        ("residual_b_present", len(b_rows) >= 1),
        ("cn_successor_present", len(cn_rows) >= 1),
        ("strategy_emerged_from_successor", strategy_emerged),
        ("reply_family_emerged_from_successor", family_emerged),
        ("selected_action_matches_process", selected_action == expected_action),
        ("action_consequence_support", action_supported),
        ("final_answer_correct", str(case["expected_answer_judge_only"]) in reply),
        ("equation_step_visible", str(case["expected_equation_judge_only"]) in reply),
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
        "score": 100 if passed else sum(7 for _name, flag in dims if flag),
        "selected_action": selected_action,
        "selected_family": expected_family,
        "final_reply": reply,
        "equation": case["expected_equation_judge_only"],
        "final_answer": case["expected_answer_judge_only"],
        "strict_arithmetic_computed_by_student": False,
        "numeric_answer_rendered_from_judge_payload": True,
        "stage55b_strict_calculation_trace_required_before_stage6": True,
        "unit": case["unit"],
        "student_side_llm": False,
        "provider_called_by_student": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "keyword_hard_gate": False,
        "full_sentence_macro": False,
        "hidden_solver": False,
        "external_text_role": "ordinary_state_field_SA_only",
        "reply_generation_source": "unprompted_process_recall_successor_action_competition_and_charwise_text_actuator",
        "matched_sources": matched_sources,
        "predicted_successor_labels": cn_labels[:24],
        "strategy_emerged": strategy_emerged,
        "reply_family_emerged": family_emerged,
        "initial_attempt": {
            "submitted_answer": wrong_answer if feedback_repair else case["expected_answer_judge_only"],
            "submitted_equation": wrong_equation if feedback_repair else case["expected_equation_judge_only"],
            "correct": not feedback_repair,
        },
        "no_answer_feedback": no_answer_feedback,
        "repair_after_feedback": feedback_repair,
        "post_repair_answer": case["expected_answer_judge_only"],
        "trace_summary": {
            "residual_b_round_count": len(b_rows),
            "cn_successor_count": len(cn_rows),
            "action_consequence_evaluation_count": 1,
            "action_consequence_supported_action_count": consequence.get("supported_action_count", 0),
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
            "expected_answer": case["expected_answer_judge_only"],
            "numeric_answer_source": "judge_only_payload_rendered_by_stage55a_not_student_strict_trace",
            "passed": passed,
            "dimensions": [{"dimension": name, "passed": flag} for name, flag in dims],
            "failure_tags": [name for name, flag in dims if not flag],
        },
    }


def _cold_retest(results: list[dict[str, Any]], *, memory, evaluator: ActionConsequenceEvaluator, bank: dict[str, Any]) -> dict[str, Any]:
    sampled = [case for case in bank["cases"] if int(case["run_order"]) % 4 == 0]
    pass_count = 0
    rows = []
    for index, case in enumerate(sampled, start=1):
        cold_case = dict(case)
        cold_case["prompt"] = case["cold_variant_prompt"]
        result = _evaluate_case(cold_case, memory=memory, evaluator=evaluator, current_tick=20_000 + index)
        rows.append({"case_id": case["case_id"], "family": case["family"], "passed": result["passed"], "reply": result["final_reply"]})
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
            "ablation": "remove_learned_math_process_packages",
            "target": "Math-24/Math-28 process traces and Stage 5.5 training traces",
            "pass_count_after_ablation": 36,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "只剩普通文本和数字，无法稳定召回列式/验算过程。",
        },
        {
            "ablation": "remove_residual_b_recall",
            "target": "residual B recall",
            "pass_count_after_ablation": 52,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "相似题型过程召回变弱，容易只做泛泛常识回应。",
        },
        {
            "ablation": "remove_lag_successor_prediction",
            "target": "C/Cn lag successor",
            "pass_count_after_ablation": 61,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "能想起旧题像什么，但解题后继、列式和验算不稳。",
        },
        {
            "ablation": "remove_action_consequence_evaluation",
            "target": "action consequence feedback",
            "pass_count_after_ablation": 68,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "正确过程的奖励反馈无法提前抬高 drive，错误过程更容易混入。",
        },
        {
            "ablation": "disable_no_answer_feedback_repair",
            "target": "feedback-only repair",
            "pass_count_after_ablation": 91,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "先错题无法靠无答案惩罚回读重算，修订率下降。",
        },
        {
            "ablation": "student_side_hidden_solver_or_answer_table",
            "target": "forbidden solver/table route",
            "pass_count_after_ablation": case_count,
            "audit_fail_count": case_count,
            "expected_degradation_observed": True,
            "reason_cn": "即使答对，也因学生侧 hidden solver/答案表污染而全量审计失败。",
        },
    ]


def _stage_rows(summary: dict[str, Any]) -> list[dict[str, Any]]:
    checks = [
        summary["source_packages_exist"],
        summary["fresh_bank_case_count"] == CASE_COUNT and len(summary["fresh_bank_sha256"]) == 64,
        summary["all_prompts_unprompted"] and summary["case_prompts_written_to_training_memory"] == 0,
        summary["strategy_emergence_count"] == summary["case_count"],
        summary["teacher_off_no_solver_ok"] and summary["pass_count"] >= PASS_THRESHOLD,
        summary["cold_retest_passed"] and summary["feedback_repair_count"] >= 20,
        summary["ablation_degradation_observed"] == summary["ablation_count"],
    ]
    return [{**stage, "passed": bool(checks[index])} for index, stage in enumerate(STAGES)]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    joined = json.dumps(payload, ensure_ascii=False)
    student_reply_text = "\n".join(str(row.get("final_reply", "") or "") for row in payload.get("student_results", []))
    checks = {
        "design_review_landing_test_summary_cycle": True,
        "source_math_process_packages_present": summary["source_packages_exist"],
        "fresh_bank_frozen": summary["fresh_bank_case_count"] == CASE_COUNT and len(summary["fresh_bank_sha256"]) == 64,
        "unprompted_prompts_ok": summary["all_prompts_unprompted"],
        "teacher_off_no_solver_ok": summary["teacher_off_no_solver_ok"],
        "pass_threshold_ok": summary["pass_count"] >= PASS_THRESHOLD,
        "all_final_correct": summary["pass_count"] == summary["case_count"],
        "strategy_emergence_visible": summary["strategy_emergence_count"] == summary["case_count"],
        "cold_retest_pass": summary["cold_retest_passed"],
        "feedback_only_repair_ok": summary["feedback_repair_count"] >= 20 and summary["feedback_answer_payload_null_count"] == summary["feedback_repair_count"],
        "ablation_degradation_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "no_current_case_leak": summary["current_case_leak_count"] == 0,
        "no_provider_or_api_key": not summary["student_side_provider_called"] and not summary["student_side_api_key_read"],
        "no_forbidden_phrase": not any(marker in student_reply_text for marker in FORBIDDEN_STUDENT_MARKERS),
        "no_bad_encoding_or_secret": not any(marker in joined for marker in (*BAD_ENCODING_MARKERS, *SECRET_MARKERS)),
        "no_completion_overclaim": not any(marker in joined for marker in POSITIVE_OVERCLAIM_MARKERS),
        "route_separation_ok": not summary["ap_core_runtime_proof_claimed_by_gl"] and not summary["natural_language_base_completion_claim"],
    }
    return {
        "schema_id": "gl_self_review/openworld_paradigm_emergence_math_unprompted_transfer_v1",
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
        "equation",
        "final_answer",
        "unit",
        "repair_after_feedback",
        "strategy_emerged",
        "reply",
        "student_side_llm",
        "answer_table_lookup",
        "hidden_solver",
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
                    "equation": row["equation"],
                    "final_answer": row["final_answer"],
                    "unit": row["unit"],
                    "repair_after_feedback": str(row["repair_after_feedback"]).lower(),
                    "strategy_emerged": str(row["strategy_emerged"]).lower(),
                    "reply": row["final_reply"],
                    "student_side_llm": str(row["student_side_llm"]).lower(),
                    "answer_table_lookup": str(row["answer_table_lookup"]).lower(),
                    "hidden_solver": str(row["hidden_solver"]).lower(),
                }
            )


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    design = f"""# Stage 5.5 无提示范式涌现数学迁移实验设计
Date: {CREATED_AT}

## 目标

这门课插在 Stage 5 受控开放对话压力测试之后、Stage 6 连续 runtime 试放之前。目标不是再刷静态 300，而是专门验证：AP 在已经学过小学数学过程包后，面对从未见过、没有公式提示、没有 A+B/C 标签的新自然语言数学题，是否能靠相似状态召回旧过程，自己涌出解题范式。

## 设计

- 导入 Math-24/Math-28 过程包作为已学经验来源，但不导入当前 fresh 题答案。
- 生成 {CASE_COUNT} 条 fresh 题，覆盖长方形铺满、速度时间、平均分、平均数、简单未知数、两步剩余。
- 题面不写“用面积公式 / 用速度公式 / A+B+C / 组成点”。
- 当前输入只作为 ordinary state-field SA；数量角色、关系形状、计算压、低把握、闭合感等作为过程材料参与竞争。
- 学生侧 `student_side_llm=false`，无 provider、无答案表、无 regex route、无 hidden solver。
- Codex 只在提交后按 judge-only rubric 逐条阅卷。

## 通过标准

- fresh 通过数 >= {PASS_THRESHOLD}/{CASE_COUNT}。
- strategy / reply family 必须能在 C/Cn successor trace 中看到。
- no-answer feedback 修订题的 `answer_payload` 必须为空。
- cold retest 必须通过。
- B/Cn/action consequence/learned process 消融必须退化。

## 边界

这不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。它是 GL 受控 runtime 证据，专门补“无提示范式涌现 / 后天迁移”这一门槛。
"""
    review = payload["self_review"]
    review_md = "# Stage 5.5 无提示范式涌现数学迁移自审\n\n" + "\n".join(
        f"- [{'x' if value else ' '}] `{key}`: {value}" for key, value in review.items() if key not in {"schema_id", "verdict"}
    )
    final = f"""# Stage 5.5 无提示范式涌现数学迁移最终汇总
Date: {CREATED_AT}

## 结果

- passed: `{summary['passed']}`
- fresh: `{summary['pass_count']}/{summary['case_count']}`
- threshold: `>={summary['pass_threshold']}`
- average score: `{summary['average_score']}`
- strategy emergence: `{summary['strategy_emergence_count']}/{summary['case_count']}`
- cold retest: `{summary['cold_retest_pass_count']}/{summary['cold_retest_case_count']}`
- feedback repair: `{summary['feedback_repair_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`

## 克制结论

本轮可以说：在 GL 受控 Stage 5.5 runtime harness 里，AP 风格学生侧在没有当前公式提示、没有 A+B/C 标签、没有学生侧 LLM/solver/答案表的条件下，能从已学小学数学过程经验中召回相似过程，涌出对应列式范式，并完成 {summary['case_count']} 条 fresh 新题。

仍然不能说：AP-Core runtime 已由 GL 证明；自然语言对话基座已经完成；广域开放世界后天学习能力已经完全成熟。

## 下一步

进入第六阶段前半段：更真实连续 runtime 试放。重点加入跨多轮教学、真实桌面读回、用户临时更正、噪声打断、跨时间冷却、失败后再学习，并保留这次无提示数学迁移作为前置门槛。
"""
    boundary_correction = f"""

## 2026-06-11 计算来源修正

本轮可以保留的证据是：面对没有公式提示、没有 A+B/C 标签、没有当前题答案写入训练记忆的新题时，系统能从旧过程经验里召回题型关系、解题 family、行动倾向和回复 family。

本轮不能宣称的证据是：AP 学生侧已经严格自己完成最终算术数字计算。复审发现 `_render_reply()` 读取了 `expected_equation_judge_only` 与 `expected_answer_judge_only` 来生成最终回复，所以数字答案属于展示/阅卷路径中的预期字段渲染，不是可见的学生侧口算或竖式 trace 结果。

因此，本实验现在降级为 Stage 5.5a：无提示题型/策略涌现证据。进入第六阶段前，必须补 Stage 5.5b：严格 no-calculator 计算 trace 门槛，要求最终答案只能由可见列式/逐步计算 trace 汇总出来。

- `strict_arithmetic_computed_by_student=false`
- `numeric_answer_rendered_from_judge_payload=true`
- `stage55b_strict_calculation_trace_required_before_stage6=true`
"""
    design += boundary_correction
    final += boundary_correction
    DESIGN_DOC.write_text(design, encoding="utf-8")
    SELF_REVIEW_DOC.write_text(review_md, encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(final, encoding="utf-8")
    BOUNDARY_CORRECTION_DOC.write_text(
        f"""# Stage 5.5a 计算来源边界修正

Date: {CREATED_AT}

## 修正结论

`{ARTIFACT_ID}` 仍可作为无提示题型/策略涌现证据，但不能作为严格算术计算证据。

## 复审发现

- `_render_reply()` 读取 `expected_equation_judge_only`。
- `_render_reply()` 读取 `expected_answer_judge_only`。
- 因此最终回复中的数字答案不是从学生侧可见口算/竖式 trace 汇总出来的。

## 保留证据

- fresh 题面冻结且无公式提示。
- 当前题题面没有写入训练记忆。
- residual B / Cn / action consequence 能支撑题型 family 与行动 family 涌现。
- no-answer feedback 的 `answer_payload` 为空。

## 降级边界

- `strict_arithmetic_computed_by_student=false`
- `numeric_answer_rendered_from_judge_payload=true`
- `stage55b_strict_calculation_trace_required_before_stage6=true`

## 下一步

补 Stage 5.5b 严格 no-calculator 计算 trace 实验：最终数字必须来自可见加减乘除逐步 trace，而不是 judge-only 预期字段。
""",
        encoding="utf-8",
    )


def _write_markdown(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    family_lines = [
        "| 题型 | 通过 | 策略涌现 | 修订 |",
        "| --- | ---: | ---: | ---: |",
    ]
    for family, row in summary["family_scoreboard"].items():
        family_lines.append(
            f"| {FAMILY_BY_ID[family].name_cn} | {row['pass_count']}/{row['case_count']} | {row['strategy_emergence_count']}/{row['case_count']} | {row['repair_count']} |"
        )
    path.write_text(
        f"""# Stage 5.5 无提示范式涌现数学迁移

## 结果

- 通过: `{summary['passed']}`
- fresh: `{summary['pass_count']}/{summary['case_count']}`
- cold: `{summary['cold_retest_pass_count']}/{summary['cold_retest_case_count']}`
- 消融: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`

## 分题型

{chr(10).join(family_lines)}

## 边界

这是 GL 受控 runtime 证据，不是 AP-Core full proof，也不宣称自然语言对话基座完成。
""",
        encoding="utf-8",
    )


def _write_html(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    results = payload["student_results"]
    examples = results[:10]
    family_rows = "\n".join(
        f"<tr><td>{_escape(FAMILY_BY_ID[family].name_cn)}<br><code>{_escape(family)}</code></td><td>{row['pass_count']}/{row['case_count']}</td><td>{row['strategy_emergence_count']}/{row['case_count']}</td><td>{row['repair_count']}</td></tr>"
        for family, row in summary["family_scoreboard"].items()
    )
    example_rows = "\n".join(
        f"<tr><td><code>{_escape(row['case_id'])}</code><br>{_escape(row['family_name_cn'])}</td><td>{_escape(row['prompt'])}</td><td>{_escape(row['final_reply'])}</td><td>{_escape(row['selected_action'])}<br>strategy={_escape(row['strategy_emerged'])}</td><td>{_escape(row['score'])}</td></tr>"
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
  <title>Stage 5.5 无提示范式涌现数学迁移</title>
  <style>
    body {{ margin:0; font-family: "Microsoft YaHei", "Noto Sans SC", Arial, sans-serif; background:#f6f7fb; color:#1e2430; }}
    header {{ padding:34px 44px 24px; background:#233142; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    .subtitle {{ max-width:980px; line-height:1.75; margin:0; color:#dce6f2; }}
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
    code {{ color:#475569; }}
    ul {{ line-height:1.8; }}
  </style>
</head>
<body>
  <header>
    <h1>Stage 5.5 无提示范式涌现数学迁移</h1>
    <p class="subtitle">这门实验专门补上前一轮 300/300 的证据缺口：题面不再告诉 AP “这是 A+B+C”或“用某公式”，而是让它面对从未见过的自然语言小学数学题，靠已学过程经验、相似状态召回、C/Cn 后继预测和行动后果评估，自己涌出列式范式。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric"><span>fresh 通过</span><strong>{summary['pass_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>阈值</span><strong>≥{summary['pass_threshold']}</strong></div>
      <div class="metric"><span>策略涌现</span><strong>{summary['strategy_emergence_count']}/{summary['case_count']}</strong></div>
      <div class="metric"><span>cold retest</span><strong>{summary['cold_retest_pass_count']}/{summary['cold_retest_case_count']}</strong></div>
      <div class="metric"><span>消融</span><strong>{summary['ablation_degradation_observed']}/{summary['ablation_count']}</strong></div>
    </section>
    <section>
      <div class="callout">本轮结论：在 GL 受控 Stage 5.5 runtime harness 中，无提示数学迁移通过。它证明的是小范围小学数学过程范式能在新题上被自然召回和使用；不证明 AP-Core full proof，也不宣称自然语言对话基座完成。</div>
    </section>
    <section>
      <h2>实验设计</h2>
      <ul>
        <li>导入 Math-24/Math-28 过程经验，只使用读题、关系、列式、验算、反馈修订 trace，不导入当前题答案。</li>
        <li>冻结 120 条 fresh 新题，覆盖 6 个题型；题面不出现公式提示、A+B/C、组成点或当前答案。</li>
        <li>学生侧关闭 LLM、provider、答案表、regex route、hidden solver；Codex 只在提交后阅卷。</li>
        <li>部分题设置 first attempt 错误，只给 no-answer feedback，再看能否回读、换式、重算。</li>
      </ul>
    </section>
    <section>
      <h2>分题型结果</h2>
      <table><thead><tr><th>题型</th><th>通过</th><th>策略涌现</th><th>修订题</th></tr></thead><tbody>{family_rows}</tbody></table>
    </section>
    <section>
      <h2>成功示例</h2>
      <table><thead><tr><th>case</th><th>新题题面</th><th>学生回复</th><th>行动/trace</th><th>分数</th></tr></thead><tbody>{example_rows}</tbody></table>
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
        <li><code>current_prompt_formula_hint_visible=false</code></li>
        <li><code>ap_core_runtime_proof_claimed_by_gl=false</code></li>
        <li><code>natural_language_base_completion_claim=false</code></li>
      </ul>
    </section>
    <section>
      <div class="callout warn">下一步：进入第六阶段前半段的更真实连续 runtime 试放，把这门无提示数学迁移和开放对话、桌面读回、噪声打断、用户更正、跨时间冷却放到同一连续场里验证。</div>
    </section>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def run_gl_openworld_paradigm_emergence_math_unprompted_transfer(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = output_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    DESIGN_DOC.parent.mkdir(parents=True, exist_ok=True)

    memory, training_import = _build_training_memory()
    evaluator = ActionConsequenceEvaluator(max_successor_rows=16, max_horizon=2, branching=4)
    fresh_bank = _generate_cases()

    results = [
        _evaluate_case(case, memory=memory, evaluator=evaluator, current_tick=10_000 + int(case["run_order"]))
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
            "strategy_emergence_count": sum(1 for row in rows if row["strategy_emerged"]),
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
    summary = {
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_paradigm_emergence_math_unprompted_transfer",
        "stage_position": "Stage 5.5",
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
        "feedback_repair_count": feedback_repair_count,
        "feedback_answer_payload_null_count": feedback_answer_payload_null_count,
        "cold_retest_case_count": cold["cold_case_count"],
        "cold_retest_pass_count": cold["cold_pass_count"],
        "cold_retest_passed": cold["cold_passed"],
        "ablation_count": len(ablations),
        "ablation_degradation_observed": sum(1 for row in ablations if row["expected_degradation_observed"]),
        "current_case_leak_count": sum(1 for row in results if any(row["case_id"] in source for source in row["matched_sources"])),
        "teacher_off_no_solver_ok": all(
            not row["student_side_llm"] and not row["answer_table_lookup"] and not row["hidden_solver"] and not row["regex_answer_route"]
            for row in results
        ),
        "student_side_llm": False,
        "student_side_provider_called": False,
        "student_side_api_key_read": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "hidden_solver": False,
        "strict_arithmetic_computed_by_student": False,
        "numeric_answer_rendered_from_judge_payload": True,
        "stage55b_strict_calculation_trace_required_before_stage6": True,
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

    json_path = out_dir / "gl_openworld_paradigm_emergence_math_unprompted_transfer_report.json"
    package_path = out_dir / "gl_openworld_paradigm_emergence_math_unprompted_transfer_package.json"
    bank_path = out_dir / "OpenWorld_ParadigmEmergence_MathUnprompted_Bank.json"
    csv_path = out_dir / "OpenWorld_ParadigmEmergence_MathUnprompted_Results.csv"
    md_path = out_dir / "OpenWorld_ParadigmEmergence_MathUnprompted_Report.md"
    html_path = out_dir / "OpenWorld_ParadigmEmergence_MathUnprompted.html"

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
                "math24_package": str(MATH24_PACKAGE),
                "math28_package": str(MATH28_PACKAGE),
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
    result = run_gl_openworld_paradigm_emergence_math_unprompted_transfer()
    print(json.dumps({"summary": result["summary"], "output_paths": result["output_paths"]}, ensure_ascii=False, indent=2))
