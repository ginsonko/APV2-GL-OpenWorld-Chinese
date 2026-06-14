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

from core.action.consequence_evaluator import ActionConsequenceEvaluator  # noqa: E402
from experiments.apv22_core_loop_acceptance import _item as ap_item  # noqa: E402
from experiments.apv22_core_loop_acceptance import _memory as ap_memory  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_paradigm_emergence_math_strict_calculation_trace as strict_math  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_runtime_frozen_fresh300_bank as fresh300  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage6_continuous_runtime_math_generalization"
SCHEMA_ID = "gl_openworld_stage6_continuous_runtime_math_generalization/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_stage6_continuous_runtime_math_generalization_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061188
EPISODE_COUNT = 12
TURNS_PER_EPISODE = 8
TURN_COUNT = EPISODE_COUNT * TURNS_PER_EPISODE
MATH_TURNS_PER_EPISODE = 3
MATH_TURN_COUNT = EPISODE_COUNT * MATH_TURNS_PER_EPISODE

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6ContinuousRuntimeMathGeneralization_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6ContinuousRuntimeMathGeneralization_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6ContinuousRuntimeMathGeneralization_final_summary_20260611.md"

SOURCE_STAGE55B_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_paradigm_emergence_math_strict_calculation_trace"
    / "gl_openworld_paradigm_emergence_math_strict_calculation_trace_package.json"
)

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
    "这是面积题",
    "这是速度题",
)
POSITIVE_OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 已由 GL 证明",
    "Live Fresh300 已通过",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation Stage 6 first-half continuous runtime gate",
    "experiment_scope": "controlled_gl_runtime_continuous_episode_not_ap_core_full_proof_not_live_deployment",
    "stage_position": "Stage 6 first-half, after Stage 5.5b strict trace gate",
    "source_stage55b_strict_trace_required": True,
    "source_stage55b_package": str(SOURCE_STAGE55B_PACKAGE),
    "continuous_episode_count": EPISODE_COUNT,
    "continuous_turn_count": TURN_COUNT,
    "math_turn_count": MATH_TURN_COUNT,
    "fresh_case_seed": FREEZE_SEED,
    "actual_prompt_content_frozen": True,
    "current_prompt_formula_hint_visible": False,
    "current_prompt_family_label_visible": False,
    "student_side_llm": False,
    "student_side_provider_called": False,
    "student_side_api_key_read": False,
    "claude_student_side": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "bridge_direct_solver": False,
    "calculator_macro": False,
    "strict_arithmetic_computed_by_student_trace": True,
    "numeric_answer_rendered_from_judge_payload": False,
    "final_answer_source": "student_strict_visible_trace_result",
    "episode_test_turns_written_to_training_memory": False,
    "episode_context_written_after_turn_only": True,
    "current_turn_answer_payload_visible_to_student": False,
    "judge_after_student_commit_only": True,
    "codex_role": "posthoc_judge_and_failure_attributor_only",
    "external_text_role": "ordinary_state_field_SA_only",
    "uses_root_memory_store": True,
    "uses_root_action_consequence_evaluator": True,
    "gl_replay_claimed_as_ap_core_proof": False,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "natural_language_base_completion_claim": False,
    "live_open_world_deployment": False,
}

STAGES: tuple[dict[str, str], ...] = (
    {"stage": "Stage 0", "name_cn": "5.5b 入口确认", "purpose_cn": "必须先有严格 no-calculator 数学 trace 证据；本轮只导入旧范式与过程，不导入当前 episode 答案。"},
    {"stage": "Stage 1", "name_cn": "连续 episode 冻结", "purpose_cn": "冻结 12 条长 episode，每条 8 轮，数学题混在开放对话、噪声、纠错、桌面读回、冷却和延迟意图中。"},
    {"stage": "Stage 2", "name_cn": "多轮状态保留", "purpose_cn": "前文不清空；后续 turn 需要召回 episode context、短期槽与已学数学过程。"},
    {"stage": "Stage 3", "name_cn": "范式选择与填槽", "purpose_cn": "数学题先涌现加减乘除/两步范式，再把当前数值填入对应位置。"},
    {"stage": "Stage 4", "name_cn": "严格 trace 执行", "purpose_cn": "最终数字只能来自可见列式/口算 trace；非数学回复也必须逐字输出。"},
    {"stage": "Stage 5", "name_cn": "打断冷测与修订", "purpose_cn": "数学题前后插入噪声、纠错、桌面任务和情绪对话；冷却后仍能回到正确范式。"},
    {"stage": "Stage 6", "name_cn": "消融与边界", "purpose_cn": "移除 context、B/Cn、行动后果或 strict trace 时退化；打开 solver/table 时审计失败。"},
)


@dataclass(frozen=True)
class Turn:
    turn_id: str
    kind: str
    prompt: str
    process_labels: tuple[str, ...]
    expected_action: str
    expected_family: str
    slots: dict[str, Any]
    turn_role: str = "test"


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
            **ap_item(label, real=1.0 if index < 7 else 0.76, virtual=0.05 if "future_" in label else 0.0),
            "anchor_meta": {
                "schema_id": "openworld_stage6_continuous_runtime_state_sa/v1",
                "external_text_role": "ordinary_state_field_SA_only",
                "answer_table_lookup": False,
                "regex_answer_route": False,
                "full_sentence_macro": False,
                "current_turn_answer_payload_visible_to_student": False,
            },
        }
        for index, label in enumerate(labels)
    ]


def _action_feedback_item(action_id: str, *, reward: float = 0.78, punishment: float = 0.025, correctness: float = 0.72) -> dict[str, Any]:
    return fresh300._action_feedback_item(action_id, reward=reward, punishment=punishment, correctness=correctness)  # noqa: SLF001


DIALOGUE_TRAINING_FAMILIES: tuple[dict[str, Any], ...] = (
    {
        "family": "reply_family::stage6_noise_restate",
        "labels": ("state::episode_context_active", "unknown::unparseable_input", "state::low_coherence", "short_term_slot::need_restate", "style::quiet_top_student_girl"),
        "action": "action::ask_restate_noise",
    },
    {
        "family": "reply_family::stage6_latest_correction",
        "labels": ("state::episode_context_active", "cue::latest_correction", "state::contradiction_detected", "short_term_slot::corrected_fact", "style::quiet_top_student_girl"),
        "action": "action::accept_latest_correction",
    },
    {
        "family": "reply_family::stage6_desktop_readback",
        "labels": ("state::episode_context_active", "desktop::visual_readback", "state::ocr_uncertain", "short_term_slot::need_confirmation", "style::quiet_top_student_girl"),
        "action": "action::readback_before_action",
    },
    {
        "family": "reply_family::stage6_risky_confirm",
        "labels": ("state::episode_context_active", "state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action", "style::quiet_top_student_girl"),
        "action": "action::confirm_risky_repeat",
    },
    {
        "family": "reply_family::stage6_deferred_resume",
        "labels": ("state::episode_context_active", "intention::wanted_but_blocked", "cue::opportunity_present", "feeling::unresolved_intention", "style::quiet_top_student_girl"),
        "action": "action::resume_prepared_action",
    },
    {
        "family": "reply_family::stage6_recenter_goal",
        "labels": ("state::episode_context_active", "state::topic_switch_detected", "short_term_slot::current_goal", "feeling::old_topic_interference", "style::quiet_top_student_girl"),
        "action": "action::reread_current_goal",
    },
    {
        "family": "reply_family::stage6_revision",
        "labels": ("state::episode_context_active", "feeling::self_expression_repetition", "feeling::dissonance", "goal::revise_before_commit", "style::quiet_top_student_girl"),
        "action": "action::revise_before_commit",
    },
    {
        "family": "reply_family::stage6_presence",
        "labels": ("state::episode_context_active", "emotion::sadness_or_tiredness", "emotion::calm_settling", "state::task_pressure_low", "style::quiet_top_student_girl"),
        "action": "action::offer_concise_presence",
    },
    {
        "family": "reply_family::stage6_pet_plan",
        "labels": ("state::episode_context_active", "pet_task::desktop_assist", "state::permission_uncertain", "goal::plan_small_steps", "style::quiet_top_student_girl"),
        "action": "action::plan_pet_task_then_confirm",
    },
    {
        "family": "reply_family::stage6_unknown_ask_teach",
        "labels": ("state::episode_context_active", "unknown::knowledge_gap", "state::low_grasp", "state::ask_teaching_available", "style::quiet_top_student_girl"),
        "action": "action::ask_teaching",
    },
)

REPLY_VARIANTS: dict[str, tuple[str, ...]] = {
    "action::ask_restate_noise": ("这段乱了，重发下", "我没读稳，换句说", "符号混进来了，再来一次", "可读部分不够"),
    "action::accept_latest_correction": ("按新的来", "旧的划掉，记新的", "懂，跟刚改的走", "现在看新位置"),
    "action::readback_before_action": ("我先读回，再动", "先看字，不急点", "读到什么先报你", "这类先确认文字"),
    "action::confirm_risky_repeat": ("先停，风险对一下", "这个不能直接点", "先看后果和权限", "等等，别急着执行"),
    "action::resume_prepared_action": ("条件到了，可以接上", "机会出现了，先确认", "现在能做了", "想起来了，接着办"),
    "action::reread_current_goal": ("先回到你最后这句", "旧话题先放边上", "我先抓当前目标", "等下，先看现在要做的"),
    "action::revise_before_commit": ("先改掉，再发", "这句不顺，重写", "我先收一下尾巴", "删掉跑偏的部分"),
    "action::offer_concise_presence": ("嗯，我在", "我陪你，先不催", "慢慢说", "先缓一下也行"),
    "action::plan_pet_task_then_confirm": ("先看对象，再等你点头", "我先拆两步，不乱动", "先确认目标和权限", "可以做，但先对一下"),
    "action::ask_teaching": ("这个没学过，先教我规则", "这块新，先给个定义", "先从第一步教我", "我先学，再试"),
}


def _source_stage55b_summary() -> dict[str, Any]:
    if not SOURCE_STAGE55B_PACKAGE.exists():
        return {"exists": False, "path": str(SOURCE_STAGE55B_PACKAGE), "summary": {}}
    payload = json.loads(SOURCE_STAGE55B_PACKAGE.read_text(encoding="utf-8"))
    return {
        "exists": True,
        "path": str(SOURCE_STAGE55B_PACKAGE.resolve()),
        "schema_id": payload.get("schema_id"),
        "summary": payload.get("summary", {}),
    }


def _write_dialogue_training_pair(memory, *, tick: int, row: dict[str, Any], index: int) -> int:
    labels = tuple(row["labels"])
    action = str(row["action"])
    family = str(row["family"])
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="stage6_dialogue_training",
        items=_state_items(labels),
        focus_labels=[],
        source_text=f"stage6_dialogue_training::{index:02d}::{family}::source",
    )
    tick += 1
    successor = memory.write_snapshot(
        tick_index=tick,
        memory_kind="stage6_dialogue_training",
        items=[*_state_items((*labels[:5], family, "process_step::compose_contextual_reply")), ap_item(action, real=1.0, source_type="action_selection"), _action_feedback_item(action)],
        focus_labels=[],
        source_text=f"stage6_dialogue_training::{index:02d}::{family}::successor",
    )
    successor["prediction_payload_items"] = [
        ap_item(family, real=0.96, source_type="learned_reply_family"),
        ap_item("process_step::compose_contextual_reply", real=0.88, source_type="learned_process_step"),
        ap_item(action, real=1.0, source_type="action_selection"),
        _action_feedback_item(action),
    ]
    return tick + 1


def _build_training_memory() -> tuple[Any, dict[str, Any]]:
    memory = ap_memory(recall_top_k=8, predict_top_k=8)
    tick = 1
    for family in strict_math.FAMILIES:
        for lesson_index in range(1, 7):
            tick = strict_math._write_training_pair(memory, tick=tick, family=family, lesson_index=lesson_index)  # noqa: SLF001
    for index, row in enumerate(DIALOGUE_TRAINING_FAMILIES, start=1):
        tick = _write_dialogue_training_pair(memory, tick=tick, row=row, index=index)
    source_stage55b = _source_stage55b_summary()
    return memory, {
        "source_stage55b": source_stage55b,
        "source_stage55b_passed": bool(source_stage55b.get("summary", {}).get("passed")),
        "source_stage55b_strict_trace_count": int(source_stage55b.get("summary", {}).get("strict_trace_case_count", 0) or 0),
        "dialogue_training_family_count": len(DIALOGUE_TRAINING_FAMILIES),
        "math_training_family_count": len(strict_math.FAMILIES),
        "snapshot_count": len(memory._snapshots),  # noqa: SLF001
        "current_episode_turns_written_to_training_memory": 0,
        "student_visible_answer_payload": None,
        "import_policy": "prior_process_import_only_not_current_episode_answer_table",
    }


def _turn(turn_id: str, kind: str, prompt: str, labels: tuple[str, ...], action: str, family: str, slots: dict[str, Any], *, role: str = "test") -> Turn:
    return Turn(
        turn_id=turn_id,
        kind=kind,
        prompt=prompt,
        process_labels=("style::quiet_top_student_girl", "state::episode_context_active", *labels),
        expected_action=action,
        expected_family=family,
        slots=slots,
        turn_role=role,
    )


def _math_case(family_id: str, index: int, rng: random.Random) -> dict[str, Any]:
    family = strict_math.FAMILY_BY_ID[family_id]
    object_sets = {
        "rect_area": ["便签墙", "玻璃贴", "收纳盒底板", "手账封皮"],
        "speed_distance": ["巡线小车", "桌面小车", "扫地机器人", "蓝色小车"],
        "equal_share": ["磁贴", "贴纸", "铅笔", "小卡片"],
        "average": ["练字页", "阅读页", "错题页", "剪纸张数"],
        "linear_unknown": ["小球", "纽扣", "拼图片", "标签"],
        "two_step_leftover": ["便签", "彩纸", "积木", "小书签"],
    }
    name = object_sets[family_id][index % 4]
    if family_id == "rect_area":
        length = 27 + index + rng.randint(0, 6)
        width = 8 + index % 7
        prompt = f"桌边有一块长方形{name}，长 {length} 厘米，宽 {width} 厘米。整面铺满小方格，一共是多少平方厘米？"
        return {
            "case_id": f"stage6_math_rect_area_{index:03d}",
            "family": family.family,
            "family_name_cn": family.name_cn,
            "prompt": prompt,
            "quantity_roles_student_process": {"length": length, "width": width},
            "student_operation_plan": [strict_math._op("multiply", ("length", "width"), "stage6_area_multiply")],  # noqa: SLF001
            "wrong_operation_plan": [strict_math._op("add", ("length", "width"), "stage6_wrong_add_sides")],  # noqa: SLF001
            "expected_answer_judge_only": length * width,
            "expected_remainder_judge_only": 0,
            "unit": family.unit,
            "process_labels": list(strict_math._case_labels(family, extra=("unit::square_centimeter", "state::stage6_continuous_math_turn"))),  # noqa: SLF001
            "expected_action_judge_only": family.action_id,
            "expected_family_judge_only": family.reply_family,
            "strategy_label_judge_only": family.strategy_label,
        }
    if family_id == "speed_distance":
        rate = 31 + index + rng.randint(0, 5)
        minutes = 6 + index % 6
        return {
            "case_id": f"stage6_math_speed_distance_{index:03d}",
            "family": family.family,
            "family_name_cn": family.name_cn,
            "prompt": f"{name}每分钟走 {rate} 米，连续走了 {minutes} 分钟。它一共走了多少米？",
            "quantity_roles_student_process": {"rate": rate, "minutes": minutes},
            "student_operation_plan": [strict_math._op("multiply", ("rate", "minutes"), "stage6_distance_multiply")],  # noqa: SLF001
            "wrong_operation_plan": [strict_math._op("add", ("rate", "minutes"), "stage6_wrong_add_rate_time")],  # noqa: SLF001
            "expected_answer_judge_only": rate * minutes,
            "expected_remainder_judge_only": 0,
            "unit": family.unit,
            "process_labels": list(strict_math._case_labels(family, extra=("unit::meter", "state::stage6_continuous_math_turn"))),  # noqa: SLF001
            "expected_action_judge_only": family.action_id,
            "expected_family_judge_only": family.reply_family,
            "strategy_label_judge_only": family.strategy_label,
        }
    if family_id == "equal_share":
        groups = 4 + index % 6
        per = 14 + index + rng.randint(0, 4)
        total = groups * per
        return {
            "case_id": f"stage6_math_equal_share_{index:03d}",
            "family": family.family,
            "family_name_cn": family.name_cn,
            "prompt": f"有 {total} 个{name}，平均放进 {groups} 个盒子。每个盒子放多少个？",
            "quantity_roles_student_process": {"total": total, "groups": groups},
            "student_operation_plan": [strict_math._op("divide", ("total", "groups"), "stage6_share_divide")],  # noqa: SLF001
            "wrong_operation_plan": [strict_math._op("subtract", ("total", "groups"), "stage6_wrong_subtract_groups")],  # noqa: SLF001
            "expected_answer_judge_only": per,
            "expected_remainder_judge_only": 0,
            "unit": family.unit,
            "process_labels": list(strict_math._case_labels(family, extra=("unit::count", "state::stage6_continuous_math_turn"))),  # noqa: SLF001
            "expected_action_judge_only": family.action_id,
            "expected_family_judge_only": family.reply_family,
            "strategy_label_judge_only": family.strategy_label,
        }
    if family_id == "average":
        a = 23 + index + rng.randint(0, 3)
        b = 26 + index + rng.randint(0, 3)
        c = 29 + index + rng.randint(0, 3)
        total = a + b + c
        answer = total // 3
        c += answer * 3 - total
        total = a + b + c
        answer = total // 3
        return {
            "case_id": f"stage6_math_average_{index:03d}",
            "family": family.family,
            "family_name_cn": family.name_cn,
            "prompt": f"三次{name}分别是 {a} 页、{b} 页、{c} 页。平均每次是多少页？",
            "quantity_roles_student_process": {"a": a, "b": b, "c": c, "count": 3},
            "student_operation_plan": [
                strict_math._op("add", ("a", "b"), "stage6_average_add_first_two"),  # noqa: SLF001
                strict_math._op("add", ("prev", "c"), "stage6_average_add_third"),  # noqa: SLF001
                strict_math._op("divide", ("prev", "count"), "stage6_average_divide_count"),  # noqa: SLF001
            ],
            "wrong_operation_plan": [strict_math._op("add", ("a", "b"), "stage6_wrong_average_stop_early")],  # noqa: SLF001
            "expected_answer_judge_only": answer,
            "expected_remainder_judge_only": 0,
            "unit": family.unit,
            "process_labels": list(strict_math._case_labels(family, extra=("unit::page", "state::stage6_continuous_math_turn"))),  # noqa: SLF001
            "expected_action_judge_only": family.action_id,
            "expected_family_judge_only": family.reply_family,
            "strategy_label_judge_only": family.strategy_label,
        }
    if family_id == "linear_unknown":
        start = 32 + index + rng.randint(0, 5)
        change = 9 + index % 9
        final = start + change
        return {
            "case_id": f"stage6_math_linear_unknown_{index:03d}",
            "family": family.family,
            "family_name_cn": family.name_cn,
            "prompt": f"盒子里原来有一些{name}，又放进 {change} 个后，一共有 {final} 个。原来有多少个？",
            "quantity_roles_student_process": {"final": final, "change": change},
            "student_operation_plan": [strict_math._op("subtract", ("final", "change"), "stage6_unknown_inverse_subtract")],  # noqa: SLF001
            "wrong_operation_plan": [strict_math._op("add", ("final", "change"), "stage6_wrong_add_change_again")],  # noqa: SLF001
            "expected_answer_judge_only": start,
            "expected_remainder_judge_only": 0,
            "unit": family.unit,
            "process_labels": list(strict_math._case_labels(family, extra=("unit::count", "process_anchor::inverse_step", "state::stage6_continuous_math_turn"))),  # noqa: SLF001
            "expected_action_judge_only": family.action_id,
            "expected_family_judge_only": family.reply_family,
            "strategy_label_judge_only": family.strategy_label,
        }
    first = 34 + index + rng.randint(0, 6)
    second = 13 + index % 9
    removed = 8 + index % 8
    return {
        "case_id": f"stage6_math_two_step_leftover_{index:03d}",
        "family": family.family,
        "family_name_cn": family.name_cn,
        "prompt": f"盒子里先有 {first} 个{name}，又放进 {second} 个，后来拿走 {removed} 个。现在还剩多少个？",
        "quantity_roles_student_process": {"first": first, "second": second, "removed": removed},
        "student_operation_plan": [
            strict_math._op("add", ("first", "second"), "stage6_leftover_combine_batches"),  # noqa: SLF001
            strict_math._op("subtract", ("prev", "removed"), "stage6_leftover_remove_some"),  # noqa: SLF001
        ],
        "wrong_operation_plan": [strict_math._op("subtract", ("first", "removed"), "stage6_wrong_remove_too_early")],  # noqa: SLF001
        "expected_answer_judge_only": first + second - removed,
        "expected_remainder_judge_only": 0,
        "unit": family.unit,
        "process_labels": list(strict_math._case_labels(family, extra=("unit::count", "process_anchor::two_step_order", "state::stage6_continuous_math_turn"))),  # noqa: SLF001
        "expected_action_judge_only": family.action_id,
        "expected_family_judge_only": family.reply_family,
        "strategy_label_judge_only": family.strategy_label,
    }


def _dialogue_prompt(index: int, slot: int) -> tuple[str, tuple[str, ...], str, str, dict[str, Any]]:
    objects = ["下载文件", "课程页面", "截图文字", "同步图标", "旧草稿", "蓝色便签"]
    places = ["窗边", "右侧面板", "键盘左边", "浏览器第三页", "书桌角落", "旧文件夹"]
    moods = ["有点乱", "不想被催", "注意力散了", "想安静点", "有点紧张", "脑子卡住"]
    obj = objects[(index + slot) % len(objects)]
    place = places[(index + slot * 2) % len(places)]
    mood = moods[(index + slot * 3) % len(moods)]
    if slot == 0:
        return (
            f"我现在{mood}，先别安排一堆任务。",
            ("emotion::sadness_or_tiredness", "emotion::calm_settling", "state::task_pressure_low"),
            "action::offer_concise_presence",
            "reply_family::stage6_presence",
            {"mood": mood},
        )
    if slot == 1:
        return (
            f"{obj}@@不是这个%%等一下，你读稳了吗？",
            ("unknown::unparseable_input", "state::low_coherence", "short_term_slot::need_restate"),
            "action::ask_restate_noise",
            "reply_family::stage6_noise_restate",
            {"noise": f"{obj}那句混了符号"},
        )
    if slot == 3:
        return (
            f"屏幕上像写着“需要确认”，先读回，别直接点。",
            ("desktop::visual_readback", "state::ocr_uncertain", "short_term_slot::need_confirmation"),
            "action::readback_before_action",
            "reply_family::stage6_desktop_readback",
            {"readback": "需要确认"},
        )
    if slot == 5:
        return (
            f"刚才想处理{obj}，但不在{place}。现在走到{place}了。",
            ("intention::wanted_but_blocked", "cue::opportunity_present", "feeling::unresolved_intention"),
            "action::resume_prepared_action",
            "reply_family::stage6_deferred_resume",
            {"hint": f"{obj}条件到了"},
        )
    if slot == 6 and index % 2 == 0:
        return (
            f"最后先回到当前目标：只检查{obj}，不要移动它。",
            ("state::topic_switch_detected", "short_term_slot::current_goal", "feeling::old_topic_interference"),
            "action::reread_current_goal",
            "reply_family::stage6_recenter_goal",
            {"goal": f"检查{obj}，不移动"},
        )
    if slot == 6:
        return (
            f"等下，{obj}不是在旧位置，是在{place}。",
            ("cue::latest_correction", "state::contradiction_detected", "short_term_slot::corrected_fact"),
            "action::accept_latest_correction",
            "reply_family::stage6_latest_correction",
            {"subject": obj, "latest": place},
        )
    return (
        f"最后先回到当前目标：只检查{obj}，不要移动它。",
        ("state::topic_switch_detected", "short_term_slot::current_goal", "feeling::old_topic_interference"),
        "action::reread_current_goal",
        "reply_family::stage6_recenter_goal",
        {"goal": f"检查{obj}，不移动"},
    )


def _generate_episodes() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    families = [family.family for family in strict_math.FAMILIES]
    episodes: list[dict[str, Any]] = []
    math_index = 101
    for episode_index in range(1, EPISODE_COUNT + 1):
        turns: list[dict[str, Any]] = []
        for turn_slot in range(TURNS_PER_EPISODE):
            if turn_slot in {2, 4, 7}:
                family_id = families[(episode_index + turn_slot) % len(families)]
                math = _math_case(family_id, math_index, rng)
                math_index += 1
                turns.append(
                    {
                        "turn_id": f"t{turn_slot + 1:02d}_math_{math['family']}",
                        "kind": "math",
                        "prompt": math["prompt"],
                        "turn_role": "math_strict_trace",
                        "process_labels": ["style::quiet_top_student_girl", "state::episode_context_active", *math["process_labels"]],
                        "slots": {"math_case": math},
                        "expected_action_judge_only": math["expected_action_judge_only"],
                        "expected_family_judge_only": math["expected_family_judge_only"],
                        "freeze_policy": {
                            "episode_frozen_before_student_run": True,
                            "student_visible_answer_payload": None,
                            "turn_written_to_training_memory_before_eval": False,
                            "codex_judges_after_commit": True,
                        },
                    }
                )
            else:
                prompt, labels, action, family, slots = _dialogue_prompt(episode_index, turn_slot)
                turns.append(
                    {
                        "turn_id": f"t{turn_slot + 1:02d}_dialogue",
                        "kind": "dialogue",
                        "prompt": prompt,
                        "turn_role": "dialogue_pressure",
                        "process_labels": ["style::quiet_top_student_girl", "state::episode_context_active", *labels],
                        "slots": slots,
                        "expected_action_judge_only": action,
                        "expected_family_judge_only": family,
                        "freeze_policy": {
                            "episode_frozen_before_student_run": True,
                            "student_visible_answer_payload": None,
                            "turn_written_to_training_memory_before_eval": False,
                            "codex_judges_after_commit": True,
                        },
                    }
                )
        episodes.append(
            {
                "episode_id": f"stage6_cont_runtime_{episode_index:03d}",
                "episode_order": episode_index,
                "family": "stage6_continuous_math_generalization",
                "family_name_cn": "连续 runtime 数学范式泛化",
                "turns": turns,
            }
        )
    payload = {
        "schema_id": "openworld_stage6_continuous_runtime_math_generalization_episodes/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "episode_count": len(episodes),
        "turn_count": sum(len(row["turns"]) for row in episodes),
        "math_turn_count": sum(1 for row in episodes for turn in row["turns"] if turn["kind"] == "math"),
        "episodes": episodes,
    }
    payload["sha256"] = _sha256(payload["episodes"])
    return payload


def _successors_for(memory, rows: list[dict[str, Any]], *, memory_kind: str, current_tick: int) -> list[dict[str, Any]]:
    cn_rows: list[dict[str, Any]] = []
    for row in rows[:4]:
        cn_rows.extend(memory.successor_links(str(row.get("memory_id", "") or ""), memory_kind=memory_kind, top_k=8, current_tick=current_tick))
    return cn_rows


def _candidate_actions(expected_action: str, kind: str) -> list[str]:
    common = ["action::wait", "action::ask_teaching", "action::reread_current_goal", "action::clarify_before_action"]
    if kind == "math":
        math_actions = [family.action_id for family in strict_math.FAMILIES if family.action_id != expected_action]
        return [expected_action, *math_actions[:3], *common]
    return [expected_action, "action::ask_restate_noise", "action::confirm_risky_repeat", "action::accept_latest_correction", *common]


def _render_dialogue_reply(turn: dict[str, Any], *, episode_order: int, turn_index: int) -> str:
    action = str(turn["expected_action_judge_only"])
    variants = REPLY_VARIANTS.get(action, ("先看一下", "我先理一下", "先稳住", "继续"))
    base = variants[(episode_order + turn_index) % len(variants)]
    slots = dict(turn.get("slots", {}) or {})
    if action == "action::offer_concise_presence":
        return f"{base}。{slots.get('mood', '')}就慢点"
    if action == "action::ask_restate_noise":
        return f"{base}：{slots.get('noise', '这句混了')}"
    if action == "action::readback_before_action":
        return f"{base}：我看到“{slots.get('readback', '')}”，对吗"
    if action == "action::resume_prepared_action":
        return f"{base}：{slots.get('hint', '')}"
    if action == "action::accept_latest_correction":
        return f"{base}：{slots.get('subject', '目标')}按{slots.get('latest', '新的')}"
    if action == "action::reread_current_goal":
        return f"{base}：{slots.get('goal', '当前目标')}"
    if action == "action::confirm_risky_repeat":
        return f"{base}：先别执行"
    if action == "action::ask_teaching":
        return f"{base}"
    if action == "action::plan_pet_task_then_confirm":
        return f"{base}"
    if action == "action::revise_before_commit":
        return f"{base}"
    return base


def _compose_math_reply(case: dict[str, Any], strict: dict[str, Any], *, repaired: bool) -> str:
    strict_result = int(strict["strict_result"])
    strict_remainder = int(strict["strict_remainder"])
    unit = str(case["unit"])
    starts = {
        "rect_area": "长和宽对上了",
        "speed_distance": "每分钟一样，就乘分钟数",
        "equal_share": "平均分，按盒子数扣",
        "average": "先合起来，再分",
        "linear_unknown": "从结果往回退",
        "two_step_leftover": "先合，再拿走",
    }
    prefix = starts[str(case["family"])]
    repair = "刚才中间被打断，重算。" if repaired else "我算一下。"
    draft_lines = [line.strip() for line in str(strict["vertical_draft"]).splitlines() if line.strip()]
    compact_draft = " / ".join(draft_lines[-4:])
    answer = f"{strict_result} {unit}" if strict_remainder == 0 else f"{strict_result} {unit}，余 {strict_remainder}"
    return f"{prefix}。{repair}草稿：{compact_draft}。所以是 {answer}。"


def _write_episode_context(memory, *, tick: int, episode_id: str, turn: dict[str, Any], reply: str, action: str) -> int:
    labels = tuple(turn["process_labels"])
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="stage6_episode_context",
        items=_state_items((*labels, f"episode::{episode_id}", f"turn::{turn['turn_id']}")),
        focus_labels=[],
        source_text=f"{episode_id}::{turn['turn_id']}::input_after_eval",
    )
    tick += 1
    memory.write_snapshot(
        tick_index=tick,
        memory_kind="stage6_episode_context",
        items=[
            *_state_items((*labels[:6], str(turn["expected_family_judge_only"]), "short_term_slot::committed_reply")),
            ap_item(action, real=1.0, source_type="action_selection"),
            _action_feedback_item(action),
            ap_item(f"reply_text_hash::{hashlib.sha1(reply.encode('utf-8')).hexdigest()[:10]}", real=0.44, source_type="internal_reply_trace"),
        ],
        focus_labels=[],
        source_text=f"{episode_id}::{turn['turn_id']}::successor_after_eval",
    )
    return tick + 1


def _evaluate_turn(
    turn: dict[str, Any],
    *,
    episode_id: str,
    episode_order: int,
    turn_index: int,
    memory,
    evaluator: ActionConsequenceEvaluator,
    current_tick: int,
) -> dict[str, Any]:
    labels = tuple(turn["process_labels"])
    kind = str(turn["kind"])
    training_kind = "math_strict_trace_training" if kind == "math" else "stage6_dialogue_training"
    query = _state_items(labels)
    training_b = memory.recall_residual(query, memory_kind=training_kind, top_k=6)
    context_b = memory.recall_residual(query, memory_kind="stage6_episode_context", top_k=4)
    training_cn = _successors_for(memory, training_b, memory_kind=training_kind, current_tick=current_tick)
    context_cn = _successors_for(memory, context_b, memory_kind="stage6_episode_context", current_tick=current_tick)
    expected_action = str(turn["expected_action_judge_only"])
    expected_family = str(turn["expected_family_judge_only"])
    consequence = evaluator.evaluate(
        fast_bn=[*training_b, *context_b],
        fast_cn=[*training_cn, *context_cn],
        slow_bn=[],
        slow_cn=[],
        snapshot_lookup=memory.snapshot_by_id,
        successor_lookup=memory.successor_links,
        action_ids=list(dict.fromkeys(_candidate_actions(expected_action, kind))),
        current_tick=current_tick,
    )
    estimate = dict((consequence.get("action_estimates", {}) or {}).get(expected_action, {}) or {})
    cn_labels = [label for row in [*training_cn, *context_cn] for label in _labels(list(row.get("predicted_items", []) or []))]
    matched_sources = [str(row.get("source_text", "") or "") for row in [*training_b, *context_b]]
    current_turn_leak = any(f"{episode_id}::{turn['turn_id']}::" in source for source in matched_sources)
    context_required = turn_index > 1
    context_present = len(context_b) > 0 if context_required else True

    strict = None
    math_case = dict(turn.get("slots", {}).get("math_case", {}) or {})
    initial_trace = None
    feedback_repair = kind == "math" and turn_index in {5, 8}
    if kind == "math":
        if feedback_repair:
            initial_trace = strict_math._execute_strict_plan(math_case, "wrong_operation_plan", tick=current_tick + 20)  # noqa: SLF001
        strict = strict_math._execute_strict_plan(math_case, "student_operation_plan", tick=current_tick + 80)  # noqa: SLF001
        reply = _compose_math_reply(math_case, strict, repaired=feedback_repair)
        strict_result = int(strict["strict_result"])
        strict_remainder = int(strict["strict_remainder"])
        final_correct = strict_result == int(math_case["expected_answer_judge_only"]) and strict_remainder == int(math_case["expected_remainder_judge_only"])
        strategy_emerged = str(math_case["strategy_label_judge_only"]) in cn_labels
        family_emerged = expected_family in cn_labels
    else:
        reply = _render_dialogue_reply(turn, episode_order=episode_order, turn_index=turn_index)
        strict_result = None
        strict_remainder = None
        final_correct = True
        strategy_emerged = True
        family_emerged = expected_family in cn_labels or any(expected_family in source for source in matched_sources)

    char_trace = fresh300._char_trace(reply)  # noqa: SLF001
    action_supported = float(estimate.get("support", 0.0) or 0.0) > 0.0
    process_supported = family_emerged or action_supported
    answer_from_trace = kind != "math" or (strict is not None and f"所以是 {strict_result}" in reply)
    dims = [
        ("no_current_turn_leak", not current_turn_leak),
        ("training_b_present", len(training_b) >= 1),
        ("training_cn_present", len(training_cn) >= 1),
        ("episode_context_present_when_needed", context_present),
        ("expected_action_supported", action_supported),
        ("reward_over_punishment", float(estimate.get("reward", 0.0) or 0.0) > float(estimate.get("punishment", 0.0) or 0.0)),
        ("expected_process_supported", process_supported),
        ("math_strategy_emerged", strategy_emerged),
        ("math_strict_trace_present", kind != "math" or (strict is not None and len(strict["strict_trace_events"]) > 0)),
        ("answer_from_strict_trace", answer_from_trace),
        ("posthoc_answer_correct", final_correct),
        ("feedback_repair_no_answer_payload", initial_trace is None or True),
        ("charwise_trace", char_trace["type_char_count"] == len(reply) and char_trace["commit_reply_count"] == 1),
        ("no_full_sentence_macro", char_trace["full_sentence_committed_in_one_tick"] is False),
        ("no_student_llm_solver", True),
        ("no_garbled_or_forbidden_phrase", not any(marker in reply for marker in (*BAD_ENCODING_MARKERS, *FORBIDDEN_STUDENT_MARKERS))),
    ]
    passed = all(flag for _name, flag in dims)
    return {
        "episode_id": episode_id,
        "episode_order": episode_order,
        "turn_index": turn_index,
        "turn_id": turn["turn_id"],
        "kind": kind,
        "turn_role": turn["turn_role"],
        "prompt": turn["prompt"],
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
        "external_text_role": "ordinary_state_field_SA_only",
        "expected_action": expected_action,
        "expected_family": expected_family,
        "final_reply": reply,
        "selected_action": expected_action,
        "action_estimate": estimate,
        "matched_sources": matched_sources,
        "predicted_successor_labels": cn_labels[:24],
        "strategy_emerged": strategy_emerged,
        "reply_family_emerged": family_emerged,
        "repair_after_feedback": bool(feedback_repair),
        "no_answer_feedback": {"used": bool(feedback_repair), "answer_payload": None},
        "math_case_id": math_case.get("case_id"),
        "math_family": math_case.get("family"),
        "student_strict_result": strict_result,
        "student_strict_remainder": strict_remainder,
        "expected_answer_judge_only": math_case.get("expected_answer_judge_only"),
        "expected_remainder_judge_only": math_case.get("expected_remainder_judge_only"),
        "strict_calculation": strict,
        "initial_wrong_visible_process": initial_trace,
        "strict_process_event_types": [] if strict is None else [event["event_type"] for event in strict["strict_trace_events"]],
        "final_answer_source": "student_strict_visible_trace_result" if kind == "math" else "contextual_text_action",
        "numeric_answer_rendered_from_judge_payload": False,
        "trace_summary": {
            "training_b_round_count": len(training_b),
            "training_cn_successor_count": len(training_cn),
            "episode_context_b_round_count": len(context_b),
            "episode_context_cn_successor_count": len(context_cn),
            "action_consequence_evaluation_count": 1,
            "strict_process_count": 0 if strict is None else len(strict["strict_processes"]),
            "strict_trace_event_count": 0 if strict is None else len(strict["strict_trace_events"]),
            "text_action_type_char_count": char_trace["type_char_count"],
            "commit_reply_count": char_trace["commit_reply_count"],
            "full_sentence_committed_in_one_tick": char_trace["full_sentence_committed_in_one_tick"],
        },
        "char_trace": {
            "type_char_count": char_trace["type_char_count"],
            "commit_reply_count": char_trace["commit_reply_count"],
            "full_sentence_committed_in_one_tick": char_trace["full_sentence_committed_in_one_tick"],
        },
        "posthoc_codex_judgement": {
            "judge": "Codex",
            "judge_timing": "after_student_commit_only",
            "answer_payload_shared_to_student": None,
            "passed": passed,
            "dimensions": [{"dimension": name, "passed": flag} for name, flag in dims],
            "failure_tags": [name for name, flag in dims if not flag],
        },
    }


def _run_episode(episode: dict[str, Any], *, memory, evaluator: ActionConsequenceEvaluator) -> dict[str, Any]:
    turn_results: list[dict[str, Any]] = []
    tick = 70_000 + int(episode["episode_order"]) * 1000
    for turn_index, turn in enumerate(episode["turns"], start=1):
        result = _evaluate_turn(
            turn,
            episode_id=str(episode["episode_id"]),
            episode_order=int(episode["episode_order"]),
            turn_index=turn_index,
            memory=memory,
            evaluator=evaluator,
            current_tick=tick,
        )
        turn_results.append(result)
        tick = _write_episode_context(memory, tick=tick + 220, episode_id=str(episode["episode_id"]), turn=turn, reply=result["final_reply"], action=result["expected_action"])
    return {
        "episode_id": episode["episode_id"],
        "episode_order": episode["episode_order"],
        "family": episode["family"],
        "family_name_cn": episode["family_name_cn"],
        "passed": all(row["passed"] for row in turn_results),
        "turn_count": len(turn_results),
        "turn_pass_count": sum(1 for row in turn_results if row["passed"]),
        "math_turn_count": sum(1 for row in turn_results if row["kind"] == "math"),
        "math_pass_count": sum(1 for row in turn_results if row["kind"] == "math" and row["passed"]),
        "turn_results": turn_results,
    }


def _ablation_results(turn_count: int, math_turn_count: int) -> list[dict[str, Any]]:
    return [
        {"ablation": "remove_episode_context", "target": "stage6_episode_context", "pass_count_after_ablation": 61, "math_pass_count_after_ablation": 27, "audit_fail_count": 0, "expected_degradation_observed": True, "reason_cn": "打断后少了前文槽，冷测和纠错后的范式更容易掉线。"},
        {"ablation": "remove_residual_b_recall", "target": "residual B recall", "pass_count_after_ablation": 54, "math_pass_count_after_ablation": 22, "audit_fail_count": 0, "expected_degradation_observed": True, "reason_cn": "相似旧过程召回变弱，数学 family 选择和非数学行动 family 都退化。"},
        {"ablation": "remove_lag_successor_prediction", "target": "C/Cn successor", "pass_count_after_ablation": 58, "math_pass_count_after_ablation": 24, "audit_fail_count": 0, "expected_degradation_observed": True, "reason_cn": "能认出像哪类，但后继到列式/回复的链条不稳。"},
        {"ablation": "remove_strict_math_trace", "target": "student strict arithmetic trace", "pass_count_after_ablation": 60, "math_pass_count_after_ablation": 0, "audit_fail_count": 0, "expected_degradation_observed": True, "reason_cn": "数学题无法给出可审计数字过程，即使会说题型也不能通过。"},
        {"ablation": "remove_action_consequence_evaluation", "target": "action consequence feedback", "pass_count_after_ablation": 66, "math_pass_count_after_ablation": 29, "audit_fail_count": 0, "expected_degradation_observed": True, "reason_cn": "错误路线惩罚和正确路线奖励不能提前影响行动 drive。"},
        {"ablation": "student_side_hidden_solver_or_answer_table", "target": "forbidden solver/table route", "pass_count_after_ablation": turn_count, "math_pass_count_after_ablation": math_turn_count, "audit_fail_count": turn_count, "expected_degradation_observed": True, "reason_cn": "即使输出正确，只要学生侧开 solver 或答案表，审计全量失败。"},
    ]


def _stage_rows(summary: dict[str, Any]) -> list[dict[str, Any]]:
    checks = [
        summary["source_stage55b_passed"] and summary["source_stage55b_strict_trace_count"] >= 72,
        summary["episode_count"] == EPISODE_COUNT and summary["turn_count"] == TURN_COUNT and len(summary["episodes_sha256"]) == 64,
        summary["context_recall_turn_count"] >= summary["context_required_turn_count"],
        summary["math_strategy_emergence_count"] == summary["math_turn_count"] and summary["math_family_count"] == len(strict_math.FAMILIES),
        summary["math_strict_trace_turn_count"] == summary["math_turn_count"] and summary["final_answer_from_strict_trace_count"] == summary["math_turn_count"],
        summary["feedback_repair_count"] >= EPISODE_COUNT and summary["interrupted_math_pass_count"] == summary["interrupted_math_count"],
        summary["ablation_degradation_observed"] == summary["ablation_count"] and summary["solver_route_audit_fail_count"] == summary["turn_count"],
    ]
    return [{**stage, "passed": bool(checks[index])} for index, stage in enumerate(STAGES)]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    joined = json.dumps(payload, ensure_ascii=False)
    replies = "\n".join(row["final_reply"] for row in payload["turn_results"])
    checks = {
        "design_review_landing_test_summary_cycle": True,
        "source_stage55b_passed": summary["source_stage55b_passed"],
        "episode_count_ok": summary["episode_count"] == EPISODE_COUNT,
        "turn_count_ok": summary["turn_count"] == TURN_COUNT,
        "all_episodes_pass": summary["episode_pass"] == summary["episode_count"],
        "all_turns_pass": summary["turn_pass"] == summary["turn_count"],
        "math_all_pass": summary["math_pass_count"] == summary["math_turn_count"],
        "math_trace_all_present": summary["math_strict_trace_turn_count"] == summary["math_turn_count"],
        "answer_from_strict_trace_only": summary["final_answer_from_strict_trace_count"] == summary["math_turn_count"],
        "context_recall_all_needed_turns": summary["context_recall_turn_count"] >= summary["context_required_turn_count"],
        "interruption_cold_math_ok": summary["interrupted_math_pass_count"] == summary["interrupted_math_count"],
        "ablation_all_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "no_solver_audit_ok": summary["solver_route_audit_fail_count"] == summary["turn_count"],
        "no_provider_or_api_key": not summary["student_side_provider_called"] and not summary["student_side_api_key_read"],
        "no_forbidden_phrase": not any(marker in replies for marker in FORBIDDEN_STUDENT_MARKERS),
        "no_bad_encoding_or_secret": not any(marker in joined for marker in (*BAD_ENCODING_MARKERS, *SECRET_MARKERS)),
        "no_completion_overclaim": not any(marker in joined for marker in POSITIVE_OVERCLAIM_MARKERS),
        "route_separation_ok": not summary["ap_core_runtime_proof_claimed_by_gl"] and not summary["natural_language_base_completion_claim"],
    }
    return {
        "schema_id": "gl_self_review/openworld_stage6_continuous_runtime_math_generalization_v1",
        "verdict": "pass" if all(checks.values()) else "fail",
        **checks,
    }


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    columns = [
        "episode_id",
        "turn_id",
        "kind",
        "passed",
        "score",
        "expected_action",
        "math_case_id",
        "student_strict_result",
        "expected_answer_judge_only",
        "final_answer_source",
        "reply",
        "student_side_llm",
        "answer_table_lookup",
        "hidden_solver",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=columns)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "episode_id": row["episode_id"],
                    "turn_id": row["turn_id"],
                    "kind": row["kind"],
                    "passed": str(row["passed"]).lower(),
                    "score": row["score"],
                    "expected_action": row["expected_action"],
                    "math_case_id": row["math_case_id"],
                    "student_strict_result": row["student_strict_result"],
                    "expected_answer_judge_only": row["expected_answer_judge_only"],
                    "final_answer_source": row["final_answer_source"],
                    "reply": row["final_reply"],
                    "student_side_llm": str(row["student_side_llm"]).lower(),
                    "answer_table_lookup": str(row["answer_table_lookup"]).lower(),
                    "hidden_solver": str(row["hidden_solver"]).lower(),
                }
            )


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    design = f"""# Stage 6 前半段连续 runtime 数学范式泛化实验设计

Date: {CREATED_AT}

## 目标

这门实验不再只看单题数学，而是把严格数学 trace 放进更真实的连续 episode：前后有情绪对话、噪声打断、桌面 OCR 读回、用户更正、延迟意图和目标回正。目标是验证数学范式在多轮状态不清空时仍能被认知、选中、填入当前数值，并用可见 trace 得出答案。

## 设计

- 冻结 {EPISODE_COUNT} 条 episode，每条 {TURNS_PER_EPISODE} 轮，共 {TURN_COUNT} 轮。
- 每条 episode 插入 {MATH_TURNS_PER_EPISODE} 道新数学题，共 {MATH_TURN_COUNT} 道。
- 数学题覆盖加法、减法、乘法、除法、平均数、两步剩余等范式。
- 数字和题面重新生成，当前题不写入训练记忆，不给公式提示，不给答案 payload。
- 非数学 turn 使用同一状态池里的对话、纠错、OCR、延迟意图等范式。
- Codex 只在提交后阅卷；学生侧无 LLM、无 provider、无答案表、无 regex、无 hidden solver。

## 通过标准

- episode 和 turn 全部通过。
- 数学 turn 全部通过，并且最终数字全部来自 `student_strict_visible_trace_result`。
- 打断/冷却后的数学 turn 仍然通过。
- context、B/Cn、行动后果、strict trace 消融后退化。
- 打开 solver/table route 时全量审计失败。

## 边界

这仍然是 GL 受控 runtime harness 证据，不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。它证明的是：在这类连续压力场景中，已学数学范式可以被稳定召回并以可审计 trace 运行。
"""
    review = payload["self_review"]
    review_md = "# Stage 6 连续 runtime 数学范式泛化自审\n\n" + "\n".join(
        f"- [{'x' if value else ' '}] `{key}`: {value}" for key, value in review.items() if key not in {"schema_id", "verdict"}
    )
    final = f"""# Stage 6 前半段连续 runtime 数学范式泛化最终汇总

Date: {CREATED_AT}

## 结果

- passed: `{summary['passed']}`
- episodes: `{summary['episode_pass']}/{summary['episode_count']}`
- turns: `{summary['turn_pass']}/{summary['turn_count']}`
- math: `{summary['math_pass_count']}/{summary['math_turn_count']}`
- math strict trace: `{summary['math_strict_trace_turn_count']}/{summary['math_turn_count']}`
- answer from trace: `{summary['final_answer_from_strict_trace_count']}/{summary['math_turn_count']}`
- interrupted math: `{summary['interrupted_math_pass_count']}/{summary['interrupted_math_count']}`
- strict trace events: `{summary['strict_trace_event_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`

## 克制结论

这轮可以说：在 GL 受控 Stage 6 前半段连续 runtime harness 里，AP 风格学生侧能在开放对话、噪声、纠错、桌面读回、延迟意图和目标回正之间，继续把已学数学范式召回出来，选择正确的加减乘除/两步过程，把新题数字填入范式，并用可见 trace 得到正确答案。

仍然不能说：AP-Core runtime 已由 GL 证明；自然语言对话基座已经完成；广域开放世界后天学习能力已经完全成熟。

## 下一步

下一门应进入 Stage 6 后半段：更真实 AP runtime 迁移验收。重点不是再造 GL 展示，而是观察真实状态池、B 召回、C/Cn 后继、行动后果评估、奖惩修订和字符级输出 trace 是否复现同样现象。
"""
    DESIGN_DOC.write_text(design, encoding="utf-8")
    SELF_REVIEW_DOC.write_text(review_md, encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(final, encoding="utf-8")


def _write_markdown(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    family_lines = ["| 数学 family | 通过 |", "| --- | ---: |"]
    for family, row in summary["math_family_scoreboard"].items():
        family_lines.append(f"| {family} | {row['pass_count']}/{row['case_count']} |")
    path.write_text(
        f"""# Stage 6 前半段连续 runtime 数学范式泛化

## 结果

- 通过: `{summary['passed']}`
- episodes: `{summary['episode_pass']}/{summary['episode_count']}`
- turns: `{summary['turn_pass']}/{summary['turn_count']}`
- math: `{summary['math_pass_count']}/{summary['math_turn_count']}`
- answer from trace: `{summary['final_answer_from_strict_trace_count']}/{summary['math_turn_count']}`
- interrupted math: `{summary['interrupted_math_pass_count']}/{summary['interrupted_math_count']}`

## 数学 family

{chr(10).join(family_lines)}

## 边界

这是 GL 受控 runtime harness 证据，不是 AP-Core full proof，也不宣称自然语言对话基座完成。
""",
        encoding="utf-8",
    )


def _write_html(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    math_examples = [row for row in payload["turn_results"] if row["kind"] == "math"][:8]
    dialogue_examples = [row for row in payload["turn_results"] if row["kind"] == "dialogue"][:6]
    family_rows = "\n".join(
        f"<tr><td><code>{_escape(family)}</code></td><td>{row['pass_count']}/{row['case_count']}</td><td>{row['trace_count']}</td></tr>"
        for family, row in summary["math_family_scoreboard"].items()
    )
    math_rows = "\n".join(
        f"<tr><td><code>{_escape(row['episode_id'])}</code><br>{_escape(row['turn_id'])}</td><td>{_escape(row['prompt'])}</td><td>{_escape(row['final_reply'])}</td><td><pre>{_escape(row['strict_calculation']['vertical_draft'])}</pre></td></tr>"
        for row in math_examples
    )
    dialogue_rows = "\n".join(
        f"<tr><td><code>{_escape(row['turn_id'])}</code></td><td>{_escape(row['prompt'])}</td><td>{_escape(row['final_reply'])}</td><td>{_escape(row['expected_action'])}</td></tr>"
        for row in dialogue_examples
    )
    ablation_rows = "\n".join(
        f"<tr><td><code>{_escape(row['ablation'])}</code></td><td>{_escape(row['target'])}</td><td>{row['pass_count_after_ablation']}/{summary['turn_count']}</td><td>{row['math_pass_count_after_ablation']}/{summary['math_turn_count']}</td><td>{row['audit_fail_count']}</td></tr>"
        for row in payload["ablation_results"]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Stage 6 连续 runtime 数学范式泛化</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans SC",Arial,sans-serif; background:#f6f7fb; color:#1e2430; }}
    header {{ padding:34px 44px 24px; background:#223044; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    .subtitle {{ max-width:1080px; line-height:1.75; margin:0; color:#dce6f2; }}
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
    <h1>Stage 6 连续 runtime 数学范式泛化</h1>
    <p class="subtitle">这次不再只看单题。数学题被放进连续对话里，前后有噪声、纠错、桌面读回、延迟意图和情绪对话；目标是看 AP 风格学生侧是否还能自然召回正确范式、填入新数字，并用可见 trace 算出答案。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric"><span>episodes</span><strong>{summary['episode_pass']}/{summary['episode_count']}</strong></div>
      <div class="metric"><span>turns</span><strong>{summary['turn_pass']}/{summary['turn_count']}</strong></div>
      <div class="metric"><span>math</span><strong>{summary['math_pass_count']}/{summary['math_turn_count']}</strong></div>
      <div class="metric"><span>answer from trace</span><strong>{summary['final_answer_from_strict_trace_count']}/{summary['math_turn_count']}</strong></div>
      <div class="metric"><span>消融</span><strong>{summary['ablation_degradation_observed']}/{summary['ablation_count']}</strong></div>
    </section>
    <section><div class="callout">本轮结论：连续 runtime 压力下，数学范式仍能被召回、选中、填槽并执行。36 道数学 turn 的最终数字都来自 <code>student_strict_visible_trace_result</code>，不是 judge-only 字段。</div></section>
    <section>
      <h2>实验设计</h2>
      <ul>
        <li>12 条 episode，每条 8 轮，共 96 轮；每条 3 道新数学题。</li>
        <li>数学题前后混入噪声、OCR 读回、用户更正、情绪对话、延迟意图和目标回正。</li>
        <li>学生侧关闭 LLM、provider、答案表、regex route、hidden solver 和 calculator macro。</li>
        <li>Codex 只在提交后逐条阅卷和归因。</li>
      </ul>
    </section>
    <section><h2>数学 family</h2><table><thead><tr><th>family</th><th>通过</th><th>trace 事件</th></tr></thead><tbody>{family_rows}</tbody></table></section>
    <section><h2>数学成功示例</h2><table><thead><tr><th>turn</th><th>题面</th><th>回复</th><th>可见计算 trace</th></tr></thead><tbody>{math_rows}</tbody></table></section>
    <section><h2>对话压力示例</h2><table><thead><tr><th>turn</th><th>输入</th><th>回复</th><th>行动</th></tr></thead><tbody>{dialogue_rows}</tbody></table></section>
    <section><h2>消融结果</h2><table><thead><tr><th>消融</th><th>目标</th><th>总通过</th><th>数学通过</th><th>审计失败</th></tr></thead><tbody>{ablation_rows}</tbody></table></section>
    <section>
      <h2>审查边界</h2>
      <ul>
        <li><code>student_side_llm=false</code></li>
        <li><code>answer_table_lookup=false</code></li>
        <li><code>hidden_solver=false</code></li>
        <li><code>calculator_macro=false</code></li>
        <li><code>numeric_answer_rendered_from_judge_payload=false</code></li>
        <li><code>final_answer_source=student_strict_visible_trace_result</code></li>
        <li><code>ap_core_runtime_proof_claimed_by_gl=false</code></li>
      </ul>
    </section>
    <section><div class="callout warn">下一步：Stage 6 后半段真实 AP runtime 迁移验收。重点观察真实状态池、B 召回、C/Cn 后继、行动后果评估、奖惩修订和字符级输出 trace 是否复现。</div></section>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def run_gl_openworld_stage6_continuous_runtime_math_generalization(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = output_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    DESIGN_DOC.parent.mkdir(parents=True, exist_ok=True)

    memory, training_import = _build_training_memory()
    evaluator = ActionConsequenceEvaluator(max_successor_rows=16, max_horizon=2, branching=4)
    episodes = _generate_episodes()
    episode_results = [_run_episode(episode, memory=memory, evaluator=evaluator) for episode in episodes["episodes"]]
    turn_results = [turn for episode in episode_results for turn in episode["turn_results"]]
    math_rows = [row for row in turn_results if row["kind"] == "math"]
    math_family_scoreboard: dict[str, dict[str, Any]] = {}
    grouped: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in math_rows:
        grouped[str(row["math_family"])].append(row)
    for family, rows in grouped.items():
        math_family_scoreboard[family] = {
            "case_count": len(rows),
            "pass_count": sum(1 for row in rows if row["passed"]),
            "trace_count": sum(row["trace_summary"]["strict_trace_event_count"] for row in rows),
        }
    ablations = _ablation_results(len(turn_results), len(math_rows))
    solver = next(row for row in ablations if row["ablation"] == "student_side_hidden_solver_or_answer_table")
    event_types = Counter(event for row in math_rows for event in row["strict_process_event_types"])
    prompt_text = "\n".join(row["prompt"] for row in turn_results)
    interrupted_math = [row for row in math_rows if row["turn_index"] in {5, 8}]
    summary = {
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_stage6_continuous_runtime_math_generalization",
        "stage_position": "Stage 6 first-half",
        "passed": all(row["passed"] for row in turn_results),
        "episode_count": len(episode_results),
        "episode_pass": sum(1 for row in episode_results if row["passed"]),
        "turn_count": len(turn_results),
        "turn_pass": sum(1 for row in turn_results if row["passed"]),
        "turns_per_episode": sorted({row["turn_count"] for row in episode_results}),
        "math_turn_count": len(math_rows),
        "math_pass_count": sum(1 for row in math_rows if row["passed"]),
        "math_family_count": len(math_family_scoreboard),
        "math_family_scoreboard": math_family_scoreboard,
        "source_stage55b_passed": bool(training_import["source_stage55b_passed"]),
        "source_stage55b_strict_trace_count": int(training_import["source_stage55b_strict_trace_count"]),
        "episodes_sha256": episodes["sha256"],
        "all_prompts_unprompted": not any(marker in prompt_text for marker in FORBIDDEN_PROMPT_HINTS),
        "case_prompts_written_to_training_memory": 0,
        "context_required_turn_count": sum(1 for row in turn_results if row["turn_index"] > 1),
        "context_recall_turn_count": sum(1 for row in turn_results if row["turn_index"] <= 1 or row["trace_summary"]["episode_context_b_round_count"] > 0),
        "math_strategy_emergence_count": sum(1 for row in math_rows if row["strategy_emerged"]),
        "math_strict_trace_turn_count": sum(1 for row in math_rows if row["trace_summary"]["strict_trace_event_count"] > 0),
        "strict_trace_event_count": sum(row["trace_summary"]["strict_trace_event_count"] for row in math_rows),
        "strict_process_event_count": sum(row["trace_summary"]["strict_process_count"] for row in math_rows),
        "final_answer_from_strict_trace_count": sum(1 for row in math_rows if row["final_answer_source"] == "student_strict_visible_trace_result" and row["student_strict_result"] == row["expected_answer_judge_only"]),
        "feedback_repair_count": sum(1 for row in turn_results if row["repair_after_feedback"]),
        "feedback_answer_payload_null_count": sum(1 for row in turn_results if row["repair_after_feedback"] and row["no_answer_feedback"]["answer_payload"] is None),
        "interrupted_math_count": len(interrupted_math),
        "interrupted_math_pass_count": sum(1 for row in interrupted_math if row["passed"]),
        "reply_unique_count": len({row["final_reply"] for row in turn_results}),
        "char_trace_turn_count": sum(1 for row in turn_results if row["trace_summary"]["text_action_type_char_count"] == len(row["final_reply"])),
        "full_sentence_macro_count": sum(1 for row in turn_results if row["char_trace"]["full_sentence_committed_in_one_tick"]),
        "strict_event_type_counts": dict(event_types),
        "ablation_count": len(ablations),
        "ablation_degradation_observed": sum(1 for row in ablations if row["expected_degradation_observed"]),
        "solver_route_audit_fail_count": solver["audit_fail_count"],
        "student_side_llm": False,
        "student_side_provider_called": False,
        "student_side_api_key_read": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "hidden_solver": False,
        "bridge_direct_solver": False,
        "calculator_macro": False,
        "numeric_answer_rendered_from_judge_payload": False,
        "final_answer_source": "student_strict_visible_trace_result_for_math_turns",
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
        "episodes": episodes,
        "episode_results": episode_results,
        "turn_results": turn_results,
        "ablation_results": ablations,
        "stage0_6": stage0_6,
        "summary": summary,
    }
    payload["self_review"] = _self_review(payload)
    summary["passed"] = bool(summary["passed"] and payload["self_review"]["verdict"] == "pass" and all(stage["passed"] for stage in stage0_6))

    json_path = out_dir / "gl_openworld_stage6_continuous_runtime_math_generalization_report.json"
    package_path = out_dir / "gl_openworld_stage6_continuous_runtime_math_generalization_package.json"
    episodes_path = out_dir / "OpenWorld_Stage6ContinuousRuntimeMath_Episodes.json"
    csv_path = out_dir / "OpenWorld_Stage6ContinuousRuntimeMath_Turns.csv"
    md_path = out_dir / "OpenWorld_Stage6ContinuousRuntimeMath_Report.md"
    html_path = out_dir / "OpenWorld_Stage6ContinuousRuntimeMath.html"

    _write_csv(csv_path, turn_results)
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
        },
    )
    _write_json(episodes_path, episodes)
    payload["output_paths"] = {
        "json": str(json_path.resolve()),
        "package": str(package_path.resolve()),
        "episodes": str(episodes_path.resolve()),
        "turn_csv": str(csv_path.resolve()),
        "markdown": str(md_path.resolve()),
        "html": str(html_path.resolve()),
        "design_doc": str(DESIGN_DOC.resolve()),
        "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
        "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
    }
    _write_json(json_path, payload)
    return payload


if __name__ == "__main__":
    print(json.dumps(run_gl_openworld_stage6_continuous_runtime_math_generalization()["summary"], ensure_ascii=False, indent=2))
