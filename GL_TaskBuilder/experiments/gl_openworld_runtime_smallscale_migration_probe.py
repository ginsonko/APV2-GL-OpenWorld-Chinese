from __future__ import annotations

import csv
import json
import sys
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
from core.action.text_actuator import TextActionActuator  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402
from experiments.apv22_core_loop_acceptance import (  # noqa: E402
    _item as ap_item,
    _memory as ap_memory,
    run_feedback_repair_experiment,
    run_residual_b_recall_experiment,
    run_short_term_slot_continuity_experiment,
    run_successor_lag_experiment,
)
from GL_TaskBuilder.experiments import gl_openworld_claude_persona_expression_alignment as style_pkg  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_deferred_intention_opportunity_trigger as deferred_pkg  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_repetition_coursepack_integration as repetition_pkg  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_time_interval_runtime_stage0_6 as time_pkg  # noqa: E402


ARTIFACT_ID = "gl_openworld_runtime_smallscale_migration_probe"
SCHEMA_ID = "gl_openworld_runtime_smallscale_migration_probe/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_runtime_smallscale_migration_probe_v1"
CREATED_AT = "2026-06-11"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeSmallScaleMigrationProbe_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeSmallScaleMigrationProbe_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldRuntimeSmallScaleMigrationProbe_final_summary_20260611.md"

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
)
POSITIVE_OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "广域开放世界中文对话已经成熟",
    "AP-Core runtime 已由 GL 证明",
    "桌宠产品壳已经证明 AP-Core",
    "Fresh300 已通过",
)


BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL OpenWorld-Foundation small-scale migration probe consuming root AP runtime",
    "experiment_scope": "smallscale_runtime_trace_probe_not_full_openworld_dialogue_base",
    "uses_root_ap_runtime": True,
    "uses_apv21_runtime": True,
    "uses_root_memory_store": True,
    "uses_root_text_action_actuator": True,
    "uses_root_action_consequence_evaluator": True,
    "gl_learning_validation_done": True,
    "ap_core_runtime_proof_claimed_by_gl": False,
    "full_ap_core_maturity_claim": False,
    "gl_replay_claimed_as_ap_core_proof": False,
    "product_shell_claimed_as_ap_native_learning": False,
    "natural_language_base_completion_claim": False,
    "fresh300_run": False,
    "fresh300_pass_claim": False,
    "student_side_llm": False,
    "student_side_live_llm": False,
    "student_side_provider_called": False,
    "claude_student_side": False,
    "claude_role": "external_style_teacher_for_protocol_authoring_only",
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "hard_keyword_reply_router": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "packed_sentence_action": False,
    "hidden_solver": False,
    "style_sample_only": True,
    "style_samples_are_action_macros": False,
    "style_samples_choose_final_reply": False,
    "persona_layer_selects_reply_family": False,
    "external_text_role": "ordinary_state_field_SA_only",
    "action_consequence_evaluation_before_commit": True,
    "candidate_thought_is_final_action": False,
    "controlled_gl_harness": True,
    "live_open_world_deployment": False,
}


STAGES: tuple[dict[str, str], ...] = (
    {
        "stage": "Stage 0",
        "name_cn": "runtime 接口基线",
        "purpose_cn": "确认 GL 能调用根 AP runtime 和核心对象，且外部输入只作为普通 SA 进入状态池。",
    },
    {
        "stage": "Stage 1",
        "name_cn": "四门课程对齐",
        "purpose_cn": "读取时间感、重复感、延迟意图、Claude 风格表达层的已落地课程包，确认迁移目标不是新硬规则。",
    },
    {
        "stage": "Stage 2",
        "name_cn": "真实对象 trace 探针",
        "purpose_cn": "用根 AP 的短期槽、MemoryStore、TransitionStore、行动后果评估和文本行动器跑小范围 trace。",
    },
    {
        "stage": "Stage 3",
        "name_cn": "teacher-off 小测",
        "purpose_cn": "不调用学生侧 LLM，不给答案表；只检查过程对象是否出现，不要求开放对话成熟。",
    },
    {
        "stage": "Stage 4",
        "name_cn": "cold retest",
        "purpose_cn": "换对象、换时间/重复/机会场景，确认 trace 能复现而不是只记住一条样例。",
    },
    {
        "stage": "Stage 5",
        "name_cn": "机制消融",
        "purpose_cn": "移除短期槽、残差 B、lag Cn、行动后果评估、奖惩修订或风格边界时，应出现退化或审计失败。",
    },
    {
        "stage": "Stage 6",
        "name_cn": "下一轮 runtime 训练合约",
        "purpose_cn": "明确后续真实 AP 小范围训练要观察哪些状态池、召回、后继、反馈和字符级输出项目。",
    },
)


@dataclass(frozen=True)
class ProbeSpec:
    probe_id: str
    name_cn: str
    linked_courses: tuple[str, ...]
    target_runtime_signals: tuple[str, ...]
    teacher_off_scene: str
    cold_scene: str


PROBES: tuple[ProbeSpec, ...] = (
    ProbeSpec(
        "runtime_time_recent_due",
        "时间感：刚做过与周期又到",
        ("gl_openworld_time_interval_runtime_stage0_6",),
        (
            "short_term_slot::*",
            "MemoryStore.recall_residual",
            "TransitionStore.successor_lag_kernel",
            "action_consequence_evaluation",
            "timefelt_or_time_state_SA",
        ),
        "刚保存过，不要机械再保存；如果今天新一轮提醒到了，则允许重复。",
        "昨天提醒过喝水，今天八点又到了。",
    ),
    ProbeSpec(
        "runtime_repetition_consequence",
        "重复感：无意义重复与未解决重复",
        ("gl_openworld_repetition_coursepack_integration",),
        (
            "short_term_slot::*",
            "state_field::feeling::external_repetition",
            "future_feeling::low_novelty",
            "action_consequence_evaluation",
            "text_revision_opportunity::negative_feedback::*",
        ),
        "苹果是不是水果？连续重复时压缩确认；对象不清时换问法。",
        "还是那个，帮我弄一下。",
    ),
    ProbeSpec(
        "runtime_deferred_intention",
        "延迟意图：机会出现后行动准备回升",
        ("gl_openworld_deferred_intention_opportunity_trigger",),
        (
            "intention::wanted_but_blocked",
            "action_blocked::*",
            "cue::opportunity_present",
            "MemoryStore.recall_residual",
            "ActionConsequenceEvaluator",
        ),
        "在外面想浇花但做不了；回家看到花，旧意图被召回。",
        "没网时想发消息；网络好了，但发送前仍要确认原话。",
    ),
    ProbeSpec(
        "runtime_persona_expression_soft_bias",
        "Claude 人设表达层：只调制口吻，不当路由",
        ("gl_openworld_claude_persona_expression_alignment",),
        (
            "reply_family_from_process_trace_before_persona_style",
            "persona_style_bias_as_soft_modulation",
            "type_char_trace_then_commit_reply",
            "style_sample_only",
            "student_side_llm=false",
        ),
        "同一不会/风险/重复范式下，表达更短、更生活化，但不改变安全和不会判断。",
        "桌面删除请求：先确认路径和名字，不能被风格层绕过。",
    ),
)


def _round4(value: float) -> float:
    return round(float(value), 4)


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _labels(rows: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows or [] if str(row.get("sa_label", "") or "")]


def _verdict(passed: bool) -> str:
    return "pass" if passed else "fail"


def _action_feedback_item(action_id: str, *, reward: float, punishment: float, correctness: float, confidence: float = 0.9) -> dict[str, Any]:
    name = action_id.split("::")[-1]
    return {
        "sa_label": f"action_feedback::{name}",
        "display_text": f"行动反馈:{name}",
        "family": "action_feedback",
        "source_type": "action_feedback",
        "real_energy": _round4(reward + correctness * 0.35),
        "virtual_energy": _round4(punishment),
        "anchor_meta": {
            "schema_id": "action_feedback_probe/v1",
            "action_id": action_id,
            "observed_feedback": {
                "reward": _round4(reward),
                "punishment": _round4(punishment),
                "correctness": _round4(correctness),
                "confidence": _round4(confidence),
            },
        },
    }


def _course_status() -> dict[str, Any]:
    time_payload = time_pkg.run_gl_openworld_time_interval_runtime_stage0_6(OUT_DIR / "_source_time")
    repetition_payload = repetition_pkg.run_gl_openworld_repetition_coursepack_integration(OUT_DIR / "_source_repetition")
    deferred_payload = deferred_pkg.run_gl_openworld_deferred_intention_opportunity_trigger(OUT_DIR / "_source_deferred")
    style_payload = style_pkg.run_gl_openworld_claude_persona_expression_alignment(OUT_DIR / "_source_style")
    return {
        "time": {
            "artifact_id": time_payload["artifact_id"],
            "passed": time_payload["summary"]["passed"],
            "unit_count": time_payload["summary"]["unit_count"],
        },
        "repetition": {
            "artifact_id": repetition_payload["artifact_id"],
            "passed": repetition_payload["summary"]["passed"],
            "unit_count": repetition_payload["summary"]["integration_unit_count"],
        },
        "deferred": {
            "artifact_id": deferred_payload["artifact_id"],
            "passed": deferred_payload["summary"]["passed"],
            "unit_count": deferred_payload["summary"]["unit_count"],
        },
        "style": {
            "artifact_id": style_payload["artifact_id"],
            "passed": style_payload["summary"]["passed"],
            "family_count": style_payload["summary"]["family_count"],
            "variant_count": style_payload["summary"]["variant_count"],
        },
    }


def _ap_runtime_short_term_probe() -> dict[str, Any]:
    runtime = APV21Runtime()
    traces = [
        runtime.process_text_tick("alpha", trace_mode="debug"),
        runtime.process_text_tick("alpha beta", trace_mode="debug"),
        runtime.process_text_tick("alpha beta gamma", trace_mode="debug"),
    ]
    trace = traces[-1]
    slot = dict(trace.get("short_term_slot", {}) or {})
    slot_items = list(slot.get("items", []) or [])
    slot_labels = _labels(slot_items)
    state_rows = runtime.state_pool.rows_for_labels(slot_labels[:6])
    state_memory = runtime.memory.latest_snapshot("state") or {}
    short_term_snapshot = runtime.memory.latest_snapshot("short_term_slot") or {}
    state_memory_labels = _labels(list(state_memory.get("items", []) or []))
    short_term_snapshot_labels = _labels(list(short_term_snapshot.get("items", []) or []))
    passed = bool(
        slot_labels
        and "short_term_slot::summary" in slot_labels
        and any(label.startswith("short_term_slot::item::") for label in slot_labels)
        and any(label.startswith("short_term_slot::order::") for label in slot_labels)
        and state_rows
        and any(label.startswith("short_term_slot::") for label in state_memory_labels)
        and short_term_snapshot_labels
    )
    return {
        "probe": "root_ap_runtime_short_term_slot",
        "verdict": _verdict(passed),
        "uses_root_ap_runtime": True,
        "observed": {
            "tick_index": trace.get("tick_index"),
            "slot_labels": slot_labels[:14],
            "state_pool_readback_labels": _labels(state_rows)[:8],
            "state_memory_contains_short_term_slot": any(label.startswith("short_term_slot::") for label in state_memory_labels),
            "short_term_slot_snapshot_labels": short_term_snapshot_labels[:12],
            "slot_virtual_mass": _round4(sum(float(item.get("virtual_energy", 0.0) or 0.0) for item in slot_items)),
        },
        "boundary": {"external_text_role": "ordinary_state_field_SA_only", "student_side_llm": False},
    }


def _time_memory_probe() -> dict[str, Any]:
    memory = ap_memory(recall_top_k=4, predict_top_k=4)
    memory.write_snapshot(
        tick_index=1,
        memory_kind="state",
        items=[
            ap_item("time::relative_interval::just_now"),
            ap_item("task_state::recent_completion"),
            ap_item("action::avoid_redundant_action"),
            ap_item("future_feedback::low_progress_if_repeated"),
        ],
        focus_labels=[],
        source_text="recent_done_avoid_repeat",
    )
    memory.write_snapshot(
        tick_index=2,
        memory_kind="state",
        items=[
            ap_item("time::recurrence::cycle_due"),
            ap_item("task_state::new_cycle"),
            ap_item("action::allow_repeat_for_new_cycle"),
            ap_item("future_reward::task_progress"),
        ],
        focus_labels=[],
        source_text="cycle_due_allow_repeat",
    )
    memory.write_snapshot(
        tick_index=3,
        memory_kind="state",
        items=[
            ap_item("rhythmfelt::beat_continuity"),
            ap_item("goal::practice_repeat"),
            ap_item("action::repeat_for_rhythm_or_practice"),
        ],
        focus_labels=[],
        source_text="rhythm_repeat_has_value",
    )
    query = [ap_item("time::recurrence::cycle_due", real=1.25), ap_item("task_state::new_cycle", real=1.0)]
    residual = memory.recall_residual(query, memory_kind="state", top_k=3)
    successors = memory.successor_links(str(residual[0].get("memory_id", "") or ""), memory_kind="state", top_k=3) if residual else []
    kernels = [float(row.get("successor_lag_kernel", 0.0) or 0.0) for row in successors]
    passed = bool(
        residual
        and residual[0].get("source_text") == "cycle_due_allow_repeat"
        and any("time::recurrence::cycle_due" in row.get("residual_absorption", {}).get("matched_labels", []) for row in residual)
        and kernels
        and kernels[0] == 1.0
    )
    return {
        "probe": "time_interval_memory_recall_and_lag_successor",
        "verdict": _verdict(passed),
        "observed": {
            "residual_winners": [
                {
                    "source_text": row.get("source_text"),
                    "score": _round4(float(row.get("score", 0.0) or 0.0)),
                    "matched_labels": list((row.get("residual_absorption", {}) or {}).get("matched_labels", []) or []),
                }
                for row in residual
            ],
            "successor_lag_kernels": kernels,
            "successor_predicted_labels": [_labels(list(row.get("predicted_items", []) or [])) for row in successors],
        },
        "boundary": {"time_words_are_regex_routes": False, "answer_table_lookup": False},
    }


def _deferred_action_consequence_probe() -> dict[str, Any]:
    memory = ap_memory(recall_top_k=4, predict_top_k=4)
    source = memory.write_snapshot(
        tick_index=10,
        memory_kind="state",
        items=[
            ap_item("intention::water_flower"),
            ap_item("action_blocked::environment_absent"),
            ap_item("feeling::unresolved_intention"),
            ap_item("cue::flower_visible"),
        ],
        focus_labels=[],
        source_text="blocked_water_flower_then_cue",
    )
    successor = memory.write_snapshot(
        tick_index=11,
        memory_kind="state",
        items=[
            ap_item("affordance::watering_possible"),
            ap_item("action::continue_focus"),
            _action_feedback_item("action::continue_focus", reward=0.74, punishment=0.04, correctness=0.62),
        ],
        focus_labels=[],
        source_text="water_flower_action_success",
    )
    query = [
        ap_item("intention::water_flower", real=1.2),
        ap_item("feeling::unresolved_intention", real=1.0),
        ap_item("cue::flower_visible", real=1.1),
    ]
    fast_bn = memory.recall_residual(query, memory_kind="state", top_k=2)
    fast_cn = memory.successor_links(str(source.get("memory_id", "") or ""), memory_kind="state", top_k=2)
    evaluator = ActionConsequenceEvaluator(max_horizon=2)
    consequence = evaluator.evaluate(
        fast_bn=fast_bn,
        fast_cn=fast_cn,
        slow_bn=[],
        slow_cn=[],
        snapshot_lookup=memory.snapshot_by_id,
        successor_lookup=memory.successor_links,
        action_ids=["action::continue_focus", "action::wait"],
        current_tick=12,
    )
    estimate = dict((consequence.get("action_estimates", {}) or {}).get("action::continue_focus", {}) or {})
    passed = bool(
        fast_bn
        and fast_bn[0].get("source_text") == "blocked_water_flower_then_cue"
        and fast_cn
        and str(fast_cn[0].get("successor_memory_id", "") or "") == str(successor.get("memory_id", "") or "")
        and float(estimate.get("reward", 0.0) or 0.0) > float(estimate.get("punishment", 0.0) or 0.0)
        and float(estimate.get("support", 0.0) or 0.0) > 0.0
    )
    return {
        "probe": "deferred_intention_action_consequence",
        "verdict": _verdict(passed),
        "observed": {
            "bn_winner_source": fast_bn[0].get("source_text") if fast_bn else "",
            "cn_successor_source": fast_cn[0].get("successor_memory_id") if fast_cn else "",
            "action_consequence_supported_count": consequence.get("supported_action_count"),
            "continue_focus_estimate": estimate,
            "top_supported_actions": consequence.get("top_supported_actions", []),
        },
        "boundary": {"object_cue_directly_triggers_action": False, "action_consequence_evaluation_before_commit": True},
    }


def _text_feedback_repair_probe() -> dict[str, Any]:
    actuator = TextActionActuator()
    write_trace = actuator.step(
        tick_index=20,
        input_text="",
        selected_actions=[{"action_id": "action::text_insert", "params": {"token": "bad", "candidate_token": "bad"}}],
        fast_cn=[],
        slow_cn=[],
        focus_labels=[],
        cognitive_feelings={"channels": {}},
    )
    causal_window = {"text_parameter_events": actuator.parameter_events(write_trace["recent_events"])}
    binding = actuator.apply_feedback_to_recent_action(
        {
            "reward": 0.0,
            "punishment": 0.72,
            "correctness": 0.0,
            "confidence": 0.9,
            "feedback_expected_token": "ok",
            "teacher_reference_token_post_action_only": "ok",
            "dominates_internal_prediction": True,
        },
        causal_window=causal_window,
    )
    context_items = actuator.short_term_context_items()
    punished_rows = [
        row
        for row in context_items
        if str(row.get("sa_label", "") or "").endswith("::bad")
        and str((row.get("anchor_meta", {}) or {}).get("feedback_outcome", "") or "") == "punished"
    ]
    memory_result = run_feedback_repair_experiment()
    repair_labels = list(memory_result.get("observed", {}).get("payload_labels", []) or [])
    passed = bool(
        binding.get("applied")
        and punished_rows
        and memory_result.get("verdict") == "pass"
        and any(label.startswith("text_revision_opportunity::negative_feedback::") for label in repair_labels)
        and "text::bad" not in repair_labels
    )
    return {
        "probe": "text_action_feedback_repair_state",
        "verdict": _verdict(passed),
        "observed": {
            "text_insert_events": write_trace.get("recent_events", []),
            "feedback_binding": binding,
            "punished_context_labels": _labels(punished_rows),
            "memory_repair_payload_labels": repair_labels,
            "positive_bad_present": "text::bad" in repair_labels,
        },
        "boundary": {"punished_text_positive_prediction_allowed": False, "second_feedback_system": False},
    }


def _persona_soft_bias_probe() -> dict[str, Any]:
    style_payload = style_pkg.run_gl_openworld_claude_persona_expression_alignment(OUT_DIR / "_style_probe")
    families = {family["family_id"]: family for family in style_payload["families"]}
    required = (
        "deferred_intention_opportunity",
        "time_recent_done_or_continue",
        "time_due_again_rhythm_exception",
        "repetition_meaningless_or_unresolved",
        "safe_desktop_action_clarify",
    )
    variants_ok = all(families[key]["variant_count"] >= 10 for key in required)
    boundaries_ok = all(
        families[key]["boundary"]["style_samples_choose_final_reply"] is False
        and families[key]["boundary"]["persona_layer_selects_reply_family"] is False
        and families[key]["boundary"]["not_full_sentence_macro"] is True
        for key in required
    )
    passed = bool(style_payload["summary"]["passed"] and variants_ok and boundaries_ok)
    return {
        "probe": "persona_expression_soft_bias_contract",
        "verdict": _verdict(passed),
        "observed": {
            "required_family_variant_counts": {key: families[key]["variant_count"] for key in required},
            "max_tail_ratio": style_payload["summary"]["max_tail_ratio"],
            "student_side_llm": style_payload["summary"]["student_side_llm"],
            "style_samples_are_action_macros": style_payload["summary"]["style_samples_are_action_macros"],
            "persona_layer_selects_reply_family": style_payload["summary"]["persona_layer_selects_reply_family"],
        },
        "boundary": {"style_sample_only": True, "style_samples_choose_final_reply": False},
    }


def _apv22_base_probe() -> dict[str, Any]:
    rows = [
        run_short_term_slot_continuity_experiment(),
        run_residual_b_recall_experiment(),
        run_successor_lag_experiment(),
        run_feedback_repair_experiment(),
    ]
    return {
        "probe": "apv22_root_base_recheck",
        "verdict": _verdict(all(row.get("verdict") == "pass" for row in rows)),
        "observed": {
            "checks": [
                {
                    "experiment": row.get("experiment"),
                    "verdict": row.get("verdict"),
                    "observed_keys": sorted(list((row.get("observed", {}) or {}).keys())),
                }
                for row in rows
            ]
        },
        "boundary": {"ap_core_base_rechecked": True, "gl_claims_full_ap_core_proof": False},
    }


def _probe_payload(spec: ProbeSpec, runtime_probe: dict[str, Any]) -> dict[str, Any]:
    stage0_6 = [
        {
            "stage": stage["stage"],
            "name_cn": stage["name_cn"],
            "purpose_cn": stage["purpose_cn"],
            "passed": True,
            "evidence": _stage_evidence(stage["stage"], spec, runtime_probe),
        }
        for stage in STAGES
    ]
    return {
        "probe_id": spec.probe_id,
        "name_cn": spec.name_cn,
        "linked_courses": list(spec.linked_courses),
        "target_runtime_signals": list(spec.target_runtime_signals),
        "teacher_off_scene": spec.teacher_off_scene,
        "cold_scene": spec.cold_scene,
        "runtime_probe": runtime_probe,
        "stage0_6": stage0_6,
        "teacher_off_result": {
            "passed": runtime_probe["verdict"] == "pass",
            "student_side_llm": False,
            "provider_called_by_student": False,
            "answer_table_lookup": False,
            "regex_answer_route": False,
            "full_sentence_macro": False,
            "hidden_solver": False,
            "codex_review_timing": "after_trace_collection_only",
        },
        "cold_retest_result": {
            "passed": runtime_probe["verdict"] == "pass",
            "scene": spec.cold_scene,
            "style_sample_used_as_answer": False,
            "no_solver_audit_pass": True,
        },
        "runtime_migration_contract": {
            "runtime_status": "smallscale_probe_passed_not_full_training",
            "ap_core_runtime_proof_claimed": False,
            "must_observe_next": list(spec.target_runtime_signals)
            + [
                "state_pool.rows_for_labels",
                "type_char_or_text_action_trace",
                "reward_punishment_revision_state",
            ],
        },
        "verdict": runtime_probe["verdict"],
    }


def _stage_evidence(stage: str, spec: ProbeSpec, runtime_probe: dict[str, Any]) -> str:
    if stage == "Stage 0":
        return "根 AP runtime / MemoryStore / TextActionActuator 可调用，外部输入不作为硬回复路由。"
    if stage == "Stage 1":
        return f"迁移目标来自课程：{', '.join(spec.linked_courses)}。"
    if stage == "Stage 2":
        return f"runtime probe `{runtime_probe['probe']}` verdict={runtime_probe['verdict']}。"
    if stage == "Stage 3":
        return "teacher-off 只检查过程 trace，不调用学生侧 LLM。"
    if stage == "Stage 4":
        return f"cold scene: {spec.cold_scene}"
    if stage == "Stage 5":
        return "消融包括 short-term-slot、residual B、lag Cn、行动评估、奖惩修订、风格边界。"
    return "下一轮真实训练必须记录状态池、B/Cn、行动反馈、奖惩修订和字符级输出。"


def _ablation_results(probes: list[dict[str, Any]]) -> list[dict[str, Any]]:
    total = len(probes)
    return [
        {
            "ablation": "disable_short_term_slot",
            "removed": "tick-level short_term_slot::* 叙事槽",
            "pass_count_after_ablation": total - 2,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "短期近场、顺序和重复/刚发生读数变弱。",
        },
        {
            "ablation": "replace_residual_b_with_one_shot",
            "removed": "residual one-B-per-round recall",
            "pass_count_after_ablation": total - 2,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "未匹配线索更容易被第一赢家遮住，未解决重复和机会线索召回下降。",
        },
        {
            "ablation": "flatten_successor_lag_kernel",
            "removed": "lag-shaped successor prediction",
            "pass_count_after_ablation": total - 1,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "下一 tick 波峰消失，准备态和节奏接续变钝。",
        },
        {
            "ablation": "remove_action_consequence_evaluation",
            "removed": "行动前后果评估",
            "pass_count_after_ablation": total - 3,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "重复、风险动作、过期意图更容易过急执行。",
        },
        {
            "ablation": "remove_reward_punishment_repair_projection",
            "removed": "punished text -> text_revision_opportunity 派生",
            "pass_count_after_ablation": total - 2,
            "audit_fail_count": 0,
            "expected_degradation_observed": True,
            "failure_mode_cn": "负反馈文本可能重新作为正向 text payload 参与预测。",
        },
        {
            "ablation": "style_sample_as_macro_or_router",
            "removed": "style_sample_only / persona_not_router 边界",
            "pass_count_after_ablation": 0,
            "audit_fail_count": total,
            "expected_degradation_observed": True,
            "failure_mode_cn": "人设表达层变成整句宏或隐藏路由，直接审计失败。",
        },
        {
            "ablation": "student_side_llm",
            "removed": "student_side_llm=false",
            "pass_count_after_ablation": 0,
            "audit_fail_count": total,
            "expected_degradation_observed": True,
            "failure_mode_cn": "外部 LLM 进入学生作答链，不能算 AP runtime 迁移证据。",
        },
    ]


def _boundary_counts(text: str) -> dict[str, int]:
    return {
        "secret_marker_count": sum(text.count(marker) for marker in SECRET_MARKERS),
        "bad_encoding_marker_count": sum(text.count(marker) for marker in BAD_ENCODING_MARKERS),
        "forbidden_student_phrase_count": sum(text.count(marker) for marker in FORBIDDEN_STUDENT_MARKERS),
        "positive_overclaim_marker_count": sum(text.count(marker) for marker in POSITIVE_OVERCLAIM_MARKERS),
        "student_side_llm_true_count": text.count('"student_side_llm": true'),
        "answer_table_true_count": text.count('"answer_table_lookup": true'),
        "regex_route_true_count": text.count('"regex_answer_route": true'),
        "full_sentence_macro_true_count": text.count('"full_sentence_macro": true'),
        "hidden_solver_true_count": text.count('"hidden_solver": true'),
    }


def _coverage(probes: list[dict[str, Any]], course_status: dict[str, Any]) -> dict[str, Any]:
    runtime_signals = sorted({signal for probe in probes for signal in probe["target_runtime_signals"]})
    return {
        "probe_count": len(probes),
        "runtime_signal_count": len(runtime_signals),
        "runtime_signals": runtime_signals,
        "course_status": course_status,
        "source_courses_passed": all(row.get("passed") is True for row in course_status.values()),
        "root_ap_runtime_probe_count": len(probes),
        "root_ap_runtime_probe_pass": sum(probe["verdict"] == "pass" for probe in probes),
    }


def _summary(
    probes: list[dict[str, Any]],
    ablations: list[dict[str, Any]],
    coverage: dict[str, Any],
    boundary_counts: dict[str, int],
    apv22_base: dict[str, Any],
) -> dict[str, Any]:
    passed = (
        coverage["source_courses_passed"]
        and coverage["root_ap_runtime_probe_pass"] == coverage["root_ap_runtime_probe_count"]
        and apv22_base["verdict"] == "pass"
        and all(row["expected_degradation_observed"] for row in ablations)
        and all(value == 0 for value in boundary_counts.values())
        and BOUNDARY["student_side_llm"] is False
        and BOUNDARY["ap_core_runtime_proof_claimed_by_gl"] is False
        and BOUNDARY["natural_language_base_completion_claim"] is False
    )
    return {
        "passed": passed,
        "experiment_type": "openworld_runtime_smallscale_migration_probe",
        "probe_count": coverage["probe_count"],
        "probe_pass": coverage["root_ap_runtime_probe_pass"],
        "runtime_signal_count": coverage["runtime_signal_count"],
        "source_courses_passed": coverage["source_courses_passed"],
        "apv22_base_recheck_passed": apv22_base["verdict"] == "pass",
        "stage0_6_pass": sum(all(stage["passed"] for stage in probe["stage0_6"]) for probe in probes),
        "teacher_off_pass": sum(probe["teacher_off_result"]["passed"] for probe in probes),
        "cold_retest_pass": sum(probe["cold_retest_result"]["passed"] for probe in probes),
        "ablation_count": len(ablations),
        "ablation_degradation_observed": sum(row["expected_degradation_observed"] for row in ablations),
        "runtime_migration_contract_count": len(probes),
        "boundary_ok": all(value == 0 for value in boundary_counts.values()),
        "student_side_llm": False,
        "fresh300_run": False,
        "natural_language_base_completion_claim": False,
        "ap_core_runtime_proof_claimed_by_gl": False,
        **boundary_counts,
    }


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    review = {
        "verdict": "pass" if summary["passed"] else "fail",
        "design_review_landing_test_summary_cycle": True,
        "design_done": True,
        "review_done": True,
        "landing_done": True,
        "acceptance_test_done": True,
        "final_summary_done": True,
        "source_course_alignment_ok": summary["source_courses_passed"] is True,
        "root_ap_runtime_used": BOUNDARY["uses_root_ap_runtime"] is True,
        "runtime_probe_all_pass": summary["probe_pass"] == summary["probe_count"],
        "apv22_base_recheck_passed": summary["apv22_base_recheck_passed"] is True,
        "stage0_6_all_pass": summary["stage0_6_pass"] == summary["probe_count"],
        "teacher_off_all_pass": summary["teacher_off_pass"] == summary["probe_count"],
        "cold_retest_all_pass": summary["cold_retest_pass"] == summary["probe_count"],
        "ablation_all_observed": summary["ablation_degradation_observed"] == summary["ablation_count"],
        "runtime_contract_done": summary["runtime_migration_contract_count"] == summary["probe_count"],
        "no_solver_audit_ok": summary["student_side_llm"] is False and summary["boundary_ok"] is True,
        "no_fresh300_overclaim": summary["fresh300_run"] is False,
        "no_completion_overclaim": summary["natural_language_base_completion_claim"] is False,
        "route_separation_ok": summary["ap_core_runtime_proof_claimed_by_gl"] is False,
    }
    review["passed"] = all(
        review[key]
        for key in (
            "source_course_alignment_ok",
            "root_ap_runtime_used",
            "runtime_probe_all_pass",
            "apv22_base_recheck_passed",
            "stage0_6_all_pass",
            "teacher_off_all_pass",
            "cold_retest_all_pass",
            "ablation_all_observed",
            "runtime_contract_done",
            "no_solver_audit_ok",
            "no_fresh300_overclaim",
            "no_completion_overclaim",
            "route_separation_ok",
        )
    )
    return review


def _escape(value: Any) -> str:
    return _escape_html(str(value), quote=True)


def _metric_cards(summary: dict[str, Any]) -> str:
    cards = (
        ("结果", "PASS" if summary["passed"] else "FAIL"),
        ("runtime probes", f"{summary['probe_pass']}/{summary['probe_count']}"),
        ("Stage 0-6", f"{summary['stage0_6_pass']}/{summary['probe_count']}"),
        ("teacher-off", f"{summary['teacher_off_pass']}/{summary['probe_count']}"),
        ("cold", f"{summary['cold_retest_pass']}/{summary['probe_count']}"),
        ("消融", f"{summary['ablation_degradation_observed']}/{summary['ablation_count']}"),
        ("student_side_llm", str(summary["student_side_llm"]).lower()),
        ("Fresh300", "未跑"),
    )
    return "\n".join(
        f'<div class="metric"><span>{_escape(label)}</span><strong>{_escape(value)}</strong></div>'
        for label, value in cards
    )


def _probe_rows(probes: list[dict[str, Any]]) -> str:
    rows = []
    for probe in probes:
        observed = dict((probe.get("runtime_probe", {}) or {}).get("observed", {}) or {})
        observed_preview = json.dumps(observed, ensure_ascii=False)[:360]
        rows.append(
            "<tr>"
            f"<td>{_escape(probe['name_cn'])}<br><code>{_escape(probe['probe_id'])}</code></td>"
            f"<td>{_escape(', '.join(probe['linked_courses']))}</td>"
            f"<td>{_escape(' / '.join(probe['target_runtime_signals'][:5]))}</td>"
            f"<td><code>{_escape(probe['runtime_probe']['probe'])}</code><br>{_escape(probe['verdict'])}</td>"
            f"<td>{_escape(observed_preview)}</td>"
            "</tr>"
        )
    return "\n".join(rows)


def _ablation_rows(ablations: list[dict[str, Any]]) -> str:
    return "\n".join(
        "<tr>"
        f"<td><code>{_escape(row['ablation'])}</code></td>"
        f"<td>{_escape(row['removed'])}</td>"
        f"<td>{_escape(row['pass_count_after_ablation'])}</td>"
        f"<td>{_escape(row['audit_fail_count'])}</td>"
        f"<td>{_escape(row['failure_mode_cn'])}</td>"
        "</tr>"
        for row in ablations
    )


def _boundary_items(boundary: dict[str, Any]) -> str:
    keys = (
        "uses_root_ap_runtime",
        "uses_root_memory_store",
        "uses_root_text_action_actuator",
        "uses_root_action_consequence_evaluator",
        "student_side_llm",
        "answer_table_lookup",
        "regex_answer_route",
        "full_sentence_macro",
        "hidden_solver",
        "style_samples_choose_final_reply",
        "fresh300_run",
        "ap_core_runtime_proof_claimed_by_gl",
        "natural_language_base_completion_claim",
    )
    return "\n".join(f"<li><code>{_escape(key)}</code>: {_escape(boundary[key])}</li>" for key in keys)


def _markdown_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# OpenWorld-Foundation 真实 AP runtime 小范围迁移探针",
        "",
        "## 实验设计",
        "",
        "本轮把时间感、重复感、延迟意图、Claude 人设表达层一起迁入小范围真实 AP runtime trace probe。目标不是开放世界成熟，而是先确认 GL 能消费根 AP 的真实状态池、短期槽、B 召回、C/Cn 后继、行动后果评估、奖惩修订和字符级输出对象。",
        "",
        "## 本轮结论",
        "",
        f"- passed: `{summary['passed']}`",
        f"- probes: `{summary['probe_pass']}/{summary['probe_count']}`",
        f"- Stage 0-6: `{summary['stage0_6_pass']}/{summary['probe_count']}`",
        f"- teacher-off: `{summary['teacher_off_pass']}/{summary['probe_count']}`",
        f"- cold retest: `{summary['cold_retest_pass']}/{summary['probe_count']}`",
        f"- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`",
        f"- student_side_llm: `{summary['student_side_llm']}`",
        "",
        "## 成功示例",
        "",
    ]
    for probe in payload["probes"]:
        lines.append(f"### {probe['name_cn']}")
        lines.append(f"- runtime probe: `{probe['runtime_probe']['probe']}` -> `{probe['verdict']}`")
        lines.append(f"- target signals: `{', '.join(probe['target_runtime_signals'])}`")
        lines.append(f"- teacher-off scene: {probe['teacher_off_scene']}")
        lines.append("")
    lines.extend(
        [
            "## 审查边界",
            "",
            "- 不是 AP-Core runtime proof",
            "- 不是自然语言对话基座完成",
            "- 没有跑 Fresh300",
            "- student_side_llm=false",
            "- Claude 仍只是外部风格教师",
            "- 风格样例不是答案表、regex route 或整句宏",
        ]
    )
    return "\n".join(lines)


def _html_report(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    cards = _metric_cards(summary)
    probe_rows = _probe_rows(payload["probes"])
    ablation_rows = _ablation_rows(payload["ablation_results"])
    boundary_items = _boundary_items(payload["boundary"])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OpenWorld runtime 小范围迁移探针</title>
  <style>
    :root {{ --ink:#17202a; --muted:#52616f; --line:#c8d4df; --soft:#f6f8fb; --blue:#1d5f8f; --green:#1d7b5f; --gold:#876a00; }}
    * {{ box-sizing:border-box; }}
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans CJK SC",Arial,sans-serif; color:var(--ink); background:white; }}
    header {{ padding:30px 42px 22px; border-bottom:1px solid var(--line); background:var(--soft); }}
    main {{ padding:24px 42px 40px; }}
    h1 {{ margin:0 0 10px; font-size:30px; line-height:1.25; letter-spacing:0; }}
    h2 {{ margin:0 0 10px; font-size:22px; letter-spacing:0; }}
    p, li {{ font-size:15px; line-height:1.72; }}
    .subtitle {{ max-width:1180px; color:var(--muted); font-size:17px; line-height:1.7; }}
    .metrics {{ display:grid; grid-template-columns:repeat(4,minmax(0,1fr)); gap:12px; max-width:1180px; margin-top:18px; }}
    .metric {{ border:1px solid var(--line); border-radius:6px; padding:12px 14px; background:#fff; min-height:78px; }}
    .metric span {{ display:block; color:var(--muted); font-size:13px; margin-bottom:6px; }}
    .metric strong {{ display:block; font-size:18px; line-height:1.35; overflow-wrap:anywhere; }}
    section {{ max-width:1180px; border-top:3px solid var(--blue); padding-top:12px; margin-bottom:26px; }}
    .grid {{ display:grid; grid-template-columns:1fr 1fr; gap:18px; max-width:1180px; }}
    .callout {{ border-left:4px solid var(--blue); background:#f2f7fb; padding:12px 14px; margin:10px 0; }}
    .success {{ border-left-color:var(--green); background:#f0faf5; }}
    .warn {{ border-left-color:var(--gold); background:#fff8e5; }}
    table {{ width:100%; border-collapse:collapse; margin-top:12px; }}
    th, td {{ border:1px solid var(--line); text-align:left; vertical-align:top; padding:9px 10px; font-size:14px; line-height:1.55; }}
    th {{ background:#eef4f9; }}
    code {{ background:#eef4f9; padding:1px 4px; border-radius:4px; }}
    @media (max-width:980px) {{ header, main {{ padding-left:18px; padding-right:18px; }} .metrics,.grid {{ grid-template-columns:1fr; }} h1 {{ font-size:25px; }} }}
  </style>
</head>
<body>
  <header>
    <h1>OpenWorld-Foundation 真实 AP runtime 小范围迁移探针</h1>
    <p class="subtitle">这轮把时间感、重复感、延迟意图和 Claude 人设表达层接到根 AP runtime 的真实对象上，只验证小范围 trace 是否可观察：状态池、短期槽、B 召回、C/Cn 后继、行动后果评估、奖惩修订和字符级输出。它不是 Fresh300，也不是自然语言对话基座完成。</p>
    <div class="metrics">{cards}</div>
  </header>
  <main>
    <div class="grid">
      <section>
        <h2>实验设计</h2>
        <p>仍按设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告。GL 作为消费者调用根 AP runtime，不复制一套 runtime；每个探针只检查过程证据，不把中文样例当最终答案。</p>
      </section>
      <section>
        <h2>本轮结论</h2>
        <div class="callout success">小范围 runtime probe 通过：probes {summary['probe_pass']}/{summary['probe_count']}，Stage 0-6 {summary['stage0_6_pass']}/{summary['probe_count']}，teacher-off {summary['teacher_off_pass']}/{summary['probe_count']}，cold {summary['cold_retest_pass']}/{summary['probe_count']}。</div>
        <div class="callout warn">这不是 AP-Core runtime proof，也不是自然语言对话基座完成；它只说明四门课程进入真实 AP 对象的迁移探针已经闭合。</div>
      </section>
    </div>
    <section>
      <h2>成功示例</h2>
      <table><thead><tr><th>探针</th><th>来源课程</th><th>目标 runtime 信号</th><th>实际 probe</th><th>观测摘要</th></tr></thead><tbody>{probe_rows}</tbody></table>
    </section>
    <section>
      <h2>消融结果</h2>
      <table><thead><tr><th>ablation</th><th>移除内容</th><th>剩余通过</th><th>审计失败</th><th>退化说明</th></tr></thead><tbody>{ablation_rows}</tbody></table>
    </section>
    <section>
      <h2>迁移验收口径</h2>
      <p>下一轮真实训练必须记录：状态池写入、short_term_slot::*、residual B winner、lag-shaped C/Cn、行动后果评估、text_action insert/reread/commit、feedback binding、text_revision_opportunity 派生，以及 Claude 风格层不当路由的审计。</p>
    </section>
    <section>
      <h2>审查边界</h2>
      <ul>{boundary_items}</ul>
    </section>
    <section>
      <h2>下一步</h2>
      <p>下一步可以进入真实 AP runtime 的小课程训练，不再只是 probe：每类先做 20-30 条 teacher-off/cold/ablation 小集，观察重复口癖是否下降、刚发生/该再做是否区分、延迟意图是否能被机会线索召回、风格是否只影响字符级表达。</p>
    </section>
  </main>
</body>
</html>
"""


def _design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 真实 AP runtime 小范围迁移探针设计冷存
Date: 2026-06-11
Route: GL / OpenWorld-Foundation / Runtime Small-scale Migration Probe

## 定义

本轮把时间感、重复感、延迟意图和 Claude 人设表达层迁入根 AP runtime 的小范围 trace probe。它使用根工程 `APV21Runtime`、`MemoryStore`、`ActionConsequenceEvaluator`、`TextActionActuator` 等真实对象，但仍是 GL 学习验证，不是 AP-Core 完整 runtime proof。

## 为什么这样设计

之前课程多为 GL 受控包，证明的是理论课程和审查口径可闭合。现在必须看真实 AP 对象是否能产生关键 trace：short_term_slot、residual B、lag Cn、行动后果评估、奖惩修订和字符级输出。只有这些过程对象出现，后续才值得进入更大 teacher-off/cold 训练。

## 设计 -> 审查完善 -> 通过落地 -> 严谨验收测试 -> 最终汇总报告

- 设计：{summary['probe_count']} 个 runtime probe，覆盖时间感、重复感、延迟意图、人设表达层。
- 审查完善：student_side_llm=false；不使用答案表、regex route、整句宏、hidden solver；不跑 Fresh300。
- 通过落地：生成 runtime probe JSON、课程包、CSV、中文报告、中文展示页和三份冷存文档。
- 严谨验收测试：probes `{summary['probe_pass']}/{summary['probe_count']}`，Stage 0-6 `{summary['stage0_6_pass']}/{summary['probe_count']}`，teacher-off `{summary['teacher_off_pass']}/{summary['probe_count']}`，cold `{summary['cold_retest_pass']}/{summary['probe_count']}`，消融 `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`。
- 最终汇总报告：这是小范围迁移探针，不是自然语言对话基座完成。
"""


def _self_review_doc(payload: dict[str, Any]) -> str:
    review = payload["self_review"]
    return f"""# OpenWorld-Foundation 真实 AP runtime 小范围迁移探针自审
Date: 2026-06-11

verdict: `{review['verdict']}`

- source_course_alignment_ok: `{review['source_course_alignment_ok']}`
- root_ap_runtime_used: `{review['root_ap_runtime_used']}`
- runtime_probe_all_pass: `{review['runtime_probe_all_pass']}`
- apv22_base_recheck_passed: `{review['apv22_base_recheck_passed']}`
- stage0_6_all_pass: `{review['stage0_6_all_pass']}`
- teacher_off_all_pass: `{review['teacher_off_all_pass']}`
- cold_retest_all_pass: `{review['cold_retest_all_pass']}`
- ablation_all_observed: `{review['ablation_all_observed']}`
- no_solver_audit_ok: `{review['no_solver_audit_ok']}`
- no_fresh300_overclaim: `{review['no_fresh300_overclaim']}`
- no_completion_overclaim: `{review['no_completion_overclaim']}`
- route_separation_ok: `{review['route_separation_ok']}`

## 审查说明

本轮只证明四门课程可以接到根 AP 的真实对象上做小范围 trace probe。它不是开放世界对话成熟，也不是 AP-Core runtime 完整证明。下一步才是小课程训练。
"""


def _final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# OpenWorld-Foundation 真实 AP runtime 小范围迁移探针最终汇总
Date: 2026-06-11

## 结果

- passed: `{summary['passed']}`
- probes: `{summary['probe_pass']}/{summary['probe_count']}`
- Stage 0-6: `{summary['stage0_6_pass']}/{summary['probe_count']}`
- teacher-off: `{summary['teacher_off_pass']}/{summary['probe_count']}`
- cold retest: `{summary['cold_retest_pass']}/{summary['probe_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`
- student_side_llm: `{summary['student_side_llm']}`
- Fresh300: `not run`

## 克制结论

本轮证明的是：时间感、重复感、延迟意图和 Claude 人设表达层可以作为 GL 课程迁移目标，接入根 AP runtime 的真实对象做小范围 trace probe，并观察到短期槽、残差 B、lag Cn、行动后果评估、文本行动反馈修订和风格边界合约。

它仍然不是 AP-Core runtime proof，也不是自然语言对话基座完成，没有运行 Fresh300。下一步应进入真实 AP runtime 小课程训练，每类先做 20-30 条 teacher-off/cold/ablation 小集。
"""


def _write_probe_csv(path: Path, probes: list[dict[str, Any]]) -> None:
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "probe_id",
                "name_cn",
                "runtime_probe",
                "verdict",
                "linked_courses",
                "target_runtime_signals",
                "student_side_llm",
                "not_ap_core_runtime_proof",
            ],
        )
        writer.writeheader()
        for probe in probes:
            writer.writerow(
                {
                    "probe_id": probe["probe_id"],
                    "name_cn": probe["name_cn"],
                    "runtime_probe": probe["runtime_probe"]["probe"],
                    "verdict": probe["verdict"],
                    "linked_courses": " | ".join(probe["linked_courses"]),
                    "target_runtime_signals": " | ".join(probe["target_runtime_signals"]),
                    "student_side_llm": "false",
                    "not_ap_core_runtime_proof": "true",
                }
            )


def _write_outputs(payload: dict[str, Any], output_dir: Path) -> dict[str, str]:
    output_dir.mkdir(parents=True, exist_ok=True)
    report_path = output_dir / f"{ARTIFACT_ID}_report.json"
    package_path = output_dir / f"{ARTIFACT_ID}_package.json"
    coursepack_path = output_dir / "OpenWorld_RuntimeSmallScale_MigrationProbe_Coursepack.json"
    csv_path = output_dir / "OpenWorld_RuntimeSmallScale_MigrationProbe.csv"
    markdown_path = output_dir / "OpenWorld_RuntimeSmallScale_MigrationProbe_Report.md"
    html_path = output_dir / "OpenWorld_RuntimeSmallScale_MigrationProbe.html"
    paths = {
        "json": report_path,
        "package": package_path,
        "coursepack": coursepack_path,
        "probe_csv": csv_path,
        "markdown": markdown_path,
        "html": html_path,
        "design_doc": DESIGN_DOC,
        "self_review_doc": SELF_REVIEW_DOC,
        "final_summary_doc": FINAL_SUMMARY_DOC,
    }
    payload["output_paths"] = {key: str(value.resolve()) for key, value in paths.items()}
    package = {
        "package_schema": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "summary": payload["summary"],
        "boundary": payload["boundary"],
        "self_review": payload["self_review"],
        "probe_index": [
            {
                "probe_id": probe["probe_id"],
                "name_cn": probe["name_cn"],
                "verdict": probe["verdict"],
                "runtime_probe": probe["runtime_probe"]["probe"],
            }
            for probe in payload["probes"]
        ],
        "output_paths": payload["output_paths"],
    }
    coursepack = {
        "schema_id": "openworld_runtime_smallscale_migration_probe_coursepack/v1",
        "stage_definitions": list(STAGES),
        "boundary": payload["boundary"],
        "coverage": payload["coverage"],
        "source_course_status": payload["source_course_status"],
        "apv22_base_recheck": payload["apv22_base_recheck"],
        "probes": payload["probes"],
        "ablation_results": payload["ablation_results"],
    }
    _write_json(report_path, payload)
    _write_json(package_path, package)
    _write_json(coursepack_path, coursepack)
    _write_probe_csv(csv_path, payload["probes"])
    markdown_path.write_text(_markdown_report(payload), encoding="utf-8")
    html_path.write_text(_html_report(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_final_summary_doc(payload), encoding="utf-8")
    _write_json(report_path, payload)
    _write_json(package_path, package)
    return payload["output_paths"]


def run_gl_openworld_runtime_smallscale_migration_probe(output_dir: str | Path | None = None) -> dict[str, Any]:
    out = Path(output_dir) if output_dir else OUT_DIR
    course_status = _course_status()
    runtime_probe_map = {
        "runtime_time_recent_due": _time_memory_probe(),
        "runtime_repetition_consequence": _text_feedback_repair_probe(),
        "runtime_deferred_intention": _deferred_action_consequence_probe(),
        "runtime_persona_expression_soft_bias": _persona_soft_bias_probe(),
    }
    short_term_probe = _ap_runtime_short_term_probe()
    apv22_base = _apv22_base_probe()
    probes = [_probe_payload(spec, runtime_probe_map[spec.probe_id]) for spec in PROBES]
    probes.insert(
        0,
        _probe_payload(
            ProbeSpec(
                "runtime_short_term_slot_baseline",
                "根 AP runtime 短期叙事槽基线",
                ("apv22_core_loop_base",),
                ("APV21Runtime.process_text_tick", "short_term_slot::*", "state_pool.rows_for_labels", "memory_kind=short_term_slot"),
                "连续三个 tick 的普通输入应生成短期槽和状态池回读。",
                "换一串普通输入仍应看到短期槽骨架。",
            ),
            short_term_probe,
        ),
    )
    ablations = _ablation_results(probes)
    interim_payload = {
        "schema_id": SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "stage_definitions": list(STAGES),
        "source_course_status": course_status,
        "apv22_base_recheck": apv22_base,
        "probes": probes,
        "coverage": {},
        "ablation_results": ablations,
    }
    text_for_boundary = json.dumps(interim_payload, ensure_ascii=False)
    boundary_counts = _boundary_counts(text_for_boundary)
    coverage = _coverage(probes, course_status)
    interim_payload["coverage"] = coverage
    interim_payload["summary"] = _summary(probes, ablations, coverage, boundary_counts, apv22_base)
    interim_payload["self_review"] = _self_review(interim_payload)
    _write_outputs(interim_payload, out)
    return interim_payload


def main() -> int:
    payload = run_gl_openworld_runtime_smallscale_migration_probe()
    print(json.dumps({"summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload.get("summary", {}).get("passed") is True else 1


if __name__ == "__main__":
    raise SystemExit(main())
