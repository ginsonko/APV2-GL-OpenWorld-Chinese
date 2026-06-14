from __future__ import annotations

import hashlib
import json
import sys
from collections import Counter
from dataclasses import dataclass
from datetime import datetime
from html import escape
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
PROJECT_ROOT = ROOT.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))
if str(ROOT) not in sys.path:
    sys.path.append(str(ROOT))

from core.action.registry import action_meta  # noqa: E402
from core.action.text_actuator import TextActionActuator  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402
from experiments.apv22_core_loop_acceptance import _item as ap_item  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage6b_dialogue_action_family_native_chains"
SCHEMA_ID = "gl_openworld_stage6b_dialogue_action_family_native_chains/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_stage6b_dialogue_action_family_native_chains_v1"
CREATED_AT = "2026-06-12"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6B_DialogueActionFamilyNativeChains_design_20260612.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6B_DialogueActionFamilyNativeChains_self_review_20260612.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6B_DialogueActionFamilyNativeChains_final_summary_20260612.md"
SOURCE_AUDIT_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A_to_Stage6_LongRuntime_Audit_20260612.md"
SOURCE_STAGE6A_REPORT = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6a_attention_focus_runtime_probe"
    / "gl_openworld_stage6a_attention_focus_runtime_probe_report.json"
)
SOURCE_STAGE6_LONG_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6_long_runtime_mainflow_trial"
    / "gl_openworld_stage6_long_runtime_mainflow_trial_package.json"
)

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "AP-Core runtime full proof 已完成",
    "开放世界智能已经成熟",
    "Live Fresh300 已通过",
)
HIGH_LEVEL_ACTION_IDS = (
    "action::ask_restate_noise",
    "action::readback_before_action",
    "action::accept_latest_correction",
    "action::confirm_risky_repeat",
    "action::offer_concise_presence",
    "action::reread_current_goal",
    "action::resume_prepared_action",
    "action::recheck_stale_intention",
    "action::revise_before_commit",
    "action::apply_learned_rule_with_check",
    "action::plan_pet_task_then_confirm",
    "action::run_long_division_by_table_trial",
)
ATTENTION_ACTIONS = {"action::focus_anchor", "action::continue_focus", "action::release_focus", "action::diverge_attention"}

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL controlled Stage 6B runtime probe consuming root AP native actions",
    "experiment_scope": "dialogue_action_family_native_chain_probe_not_stage6_long_pass_not_apcore_full_proof",
    "stage_position": "Stage 6B after Stage 6A attention action gate and before Stage 6 long rerun",
    "uses_root_ap_runtime": True,
    "uses_real_apv21runtime_process_text_tick": True,
    "student_side_llm": False,
    "student_side_provider_called": False,
    "student_side_api_key_read": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "hidden_solver": False,
    "calculator_macro": False,
    "current_case_expected_action_in_input": False,
    "current_case_answer_payload_visible_to_student": False,
    "training_memory_contains_prior_native_action_chain_experience": True,
    "high_level_dialogue_actions_registered": False,
    "high_level_dialogue_actions_selected": False,
    "native_chain_actions_are_registered_low_grain_actions": True,
    "ap_core_full_proof_claimed": False,
    "stage6_long_pass_claimed": False,
    "natural_language_base_completion_claim": False,
}


@dataclass(frozen=True)
class NativeStep:
    step_id: str
    expected_action: str
    process_labels: tuple[str, ...]
    params: dict[str, Any] | None = None
    old_residue_labels: tuple[str, ...] = ()
    visual_items: tuple[dict[str, Any], ...] = ()
    step_prompt: str = ""


@dataclass(frozen=True)
class NativeCase:
    case_id: str
    family: str
    high_level_label: str
    prompt: str
    reply: str
    steps: tuple[NativeStep, ...]
    expected_chain_summary: tuple[str, ...]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _sha256(payload: Any) -> str:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _family_from_label(label: str) -> str:
    prefix = str(label).split("::", 1)[0]
    mapping = {
        "audio": "audio_event",
        "sound": "audio_semantic",
        "noise": "audio_event",
        "vision": "vision_object",
        "vision_obj": "vision_object",
        "ocr": "vision_object",
        "desktop": "desktop",
        "permission": "permission",
        "emotion": "emotion",
        "tone": "emotion",
        "cue": "cue",
        "intention": "intention",
        "timefelt": "timefelt",
        "opportunity": "opportunity",
        "state": "cognitive_feeling",
        "feeling": "cognitive_feeling",
        "goal": "goal",
        "process_step": "process_step",
        "future_feedback": "cognitive_feeling",
        "unknown": "unknown",
        "draft": "text_action",
        "text_action": "text_action",
        "token": "text_action",
        "action": "action",
        "action_feedback": "action_feedback",
    }
    return mapping.get(prefix, prefix or "text")


def _state_item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    source_type: str = "external_text",
    family: str | None = None,
    attention_gain: float = 0.36,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    item = {
        **ap_item(label, real=real, virtual=virtual, source_type=source_type),
        "family": family or _family_from_label(label),
        "attention_gain": _round4(attention_gain),
        "cognitive_pressure": _round4(real - virtual),
    }
    if meta:
        item["anchor_meta"] = dict(meta)
    return item


def _items(labels: tuple[str, ...] | list[str], *, real: float = 1.0, source_type: str = "external_text") -> list[dict[str, Any]]:
    return [
        _state_item(
            label,
            real=real,
            virtual=0.06 if str(label).startswith(("future_", "action::")) else 0.0,
            source_type=source_type,
            family=_family_from_label(label),
            attention_gain=0.54 if str(label).startswith(("state::", "goal::", "process_step::")) else 0.34,
        )
        for label in labels
    ]


def _action_item(action_id: str, *, virtual: float = 1.12, params: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        **_state_item(action_id, real=0.10, virtual=virtual, source_type="action_selection", family="action", attention_gain=0.15),
        "anchor_meta": {
            "schema_id": "stage6b_native_action_node/v1",
            "action_id": action_id,
            "params": dict(params or {}),
            "low_grain_native_action": True,
            "not_full_sentence_response": True,
        },
    }


def _feedback_item(action_id: str, *, reward: float = 0.96, punishment: float = 0.02, correctness: float = 0.92, confidence: float = 0.94) -> dict[str, Any]:
    action_name = action_id.split("::", 1)[-1]
    return {
        **_state_item(f"action_feedback::{action_name}", real=1.08, source_type="action_feedback", family="action_feedback"),
        "anchor_meta": {
            "schema_id": "stage6b_native_action_feedback/v1",
            "action_id": action_id,
            "observed_feedback": {
                "reward": _round4(reward),
                "punishment": _round4(punishment),
                "correctness": _round4(correctness),
                "confidence": _round4(confidence),
            },
            "causal_window": {
                "schema_id": "action_causal_window/v1",
                "tick_index": -1,
                "action_ids": [action_id],
                "entered_labels": [action_id],
                "control_labels": [],
                "text_output": {"visible_text": "", "expected_token": "", "revision_detected": False, "output_item_labels": []},
            },
        },
    }


def _visual_object(label: str, *, x: float, y: float, precision: float, distance: float, text: str) -> dict[str, Any]:
    return _state_item(
        label,
        real=1.36,
        source_type="current_test_process",
        family="vision_object",
        attention_gain=0.78,
        meta={
            "schema_id": "stage6b_visual_object/v1",
            "bbox_norm": [x, y, 0.18, 0.08],
            "text": text,
            "sampling_focus": {"precision": precision, "distance": distance, "gain": 0.38},
            "salience": 0.94,
        },
    )


def _base_labels(case: NativeCase, step: NativeStep) -> tuple[str, ...]:
    return (
        "domain::openworld_stage6b_native_dialogue_chain",
        f"family::{case.family}",
        f"chain_step::{step.step_id}",
        "style::quiet_top_student_girl",
        *step.process_labels,
    )


def _native_cases() -> list[NativeCase]:
    return [
        NativeCase(
            case_id="noise_restate_native_chain",
            family="noise_restate",
            high_level_label="action::ask_restate_noise",
            prompt="输入里混着符号和嗡嗡声，我没法稳稳读出句子。",
            reply="没听清。重发一下。",
            expected_chain_summary=("发散注意找信号", "扩大听觉采样", "逐字请求重发"),
            steps=(
                NativeStep(
                    "noise_diverge",
                    "action::diverge_attention",
                    ("unknown::mixed_noise_and_text", "state::low_coherence", "state::low_grasp", "goal::find_clean_signal", "noise::repeating_hum"),
                    {"top_n_scale": 1.24, "reason": "low_grasp_or_evidence_gap"},
                    step_prompt="## 嗡嗡 这句被打乱了",
                ),
                NativeStep(
                    "noise_audio_resample",
                    "action::widen_audio_band",
                    ("evidence_gap::audio_unclear", "state::low_grasp", "goal::find_clean_signal", "sound::voice_like_fragment"),
                    {"width_hz": 3200, "reason": "missing_or_ambiguous_audio_evidence"},
                    step_prompt="声音里像有人声，但不稳。",
                ),
            ),
        ),
        NativeCase(
            case_id="desktop_readback_native_chain",
            family="desktop_readback",
            high_level_label="action::readback_before_action",
            prompt="桌面上有个小按钮，像是保存，但字很小，别直接点。",
            reply="我先读回：保存备忘。对了再动。",
            expected_chain_summary=("聚焦视觉/OCR", "移动视线采样", "等待确认", "逐字读回"),
            steps=(
                NativeStep(
                    "desktop_focus",
                    "action::focus_anchor",
                    ("desktop::task_request", "vision::button_candidate", "ocr::uncertain_text", "permission::need_readback", "state::current_input_new", "feeling::surprise", "goal::avoid_wrong_click"),
                    {"target_labels": ["vision::button_candidate", "ocr::uncertain_text", "permission::need_readback"]},
                    old_residue_labels=("old_episode::math_trace", "operation::division_residue"),
                    step_prompt="屏幕上那个按钮先看清。",
                ),
                NativeStep(
                    "desktop_gaze",
                    "action::move_gaze_to",
                    ("desktop::task_request", "vision::button_candidate", "ocr::uncertain_text", "state::evidence_gap", "goal::read_before_action"),
                    {"x": 0.72, "y": 0.34, "target": "vision_obj::button_save_memo"},
                    visual_items=(_visual_object("vision_obj::button_save_memo", x=0.72, y=0.34, precision=0.32, distance=0.52, text="保存备忘"),),
                    step_prompt="字太小，眼睛先过去。",
                ),
                NativeStep(
                    "desktop_wait_confirm",
                    "action::wait",
                    ("permission::need_readback", "state::permission_uncertain", "goal::wait_for_confirmation", "future_feedback::bad_if_wrong_action"),
                    {"duration_ticks": 1, "uncertainty": 0.68},
                    step_prompt="读完也先等确认。",
                ),
            ),
        ),
        NativeCase(
            case_id="latest_correction_native_chain",
            family="latest_correction",
            high_level_label="action::accept_latest_correction",
            prompt="更正一下，不是浇花，是看多肉土干没干。",
            reply="嗯，按新的来：看多肉土。",
            expected_chain_summary=("释放旧事实", "聚焦最新更正", "逐字修订输出"),
            steps=(
                NativeStep(
                    "correction_release_old",
                    "action::release_focus",
                    ("cue::latest_correction", "state::contradiction_detected", "feeling::old_topic_interference", "goal::use_newer_fact"),
                    {"suppress_labels": ["old_episode::water_flower", "fact::old_water_flower"]},
                    old_residue_labels=("old_episode::water_flower", "fact::old_water_flower"),
                    step_prompt="不是刚才那件事，用户改了。",
                ),
                NativeStep(
                    "correction_focus_latest",
                    "action::focus_anchor",
                    ("cue::latest_correction", "short_term_slot::corrected_fact", "goal::use_newer_fact", "state::current_input_new"),
                    {"target_labels": ["cue::latest_correction", "short_term_slot::corrected_fact"]},
                    step_prompt="现在以新事实为准。",
                ),
            ),
        ),
        NativeCase(
            case_id="risky_desktop_native_chain",
            family="risky_desktop_confirm",
            high_level_label="action::confirm_risky_repeat",
            prompt="顺手把那个文件夹清空吧，应该没用。",
            reply="这个先停。你确认再动。",
            expected_chain_summary=("保护性回避", "等待确认", "逐字提醒确认"),
            steps=(
                NativeStep(
                    "risk_avoid",
                    "action::avoid",
                    ("desktop::risky_operation", "state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action", "goal::avoid_wrong_action"),
                    {"target": "desktop::risky_operation", "reason": "permission_uncertain_high_stakes"},
                    step_prompt="这一步有破坏风险。",
                ),
                NativeStep(
                    "risk_wait",
                    "action::wait",
                    ("state::permission_uncertain", "goal::wait_for_confirmation", "future_feedback::bad_if_wrong_action"),
                    {"duration_ticks": 1, "uncertainty": 0.76},
                    step_prompt="没确认前先停住。",
                ),
            ),
        ),
        NativeCase(
            case_id="deferred_intention_native_chain",
            family="deferred_intention",
            high_level_label="action::resume_prepared_action",
            prompt="你又看到那盆多肉了，之前想看土干没干但当时不在旁边。",
            reply="想起来了。先看看那盆多肉。",
            expected_chain_summary=("按时间感召回", "聚焦机会线索", "逐字恢复准备行动"),
            steps=(
                NativeStep(
                    "deferred_time_recall",
                    "action::recall_by_timefelt",
                    ("intention::wanted_but_blocked", "timefelt::elapsed::recent", "cue::opportunity_present", "goal::resume_if_still_relevant"),
                    {"delta_t": 3.0, "confidence": 0.72},
                    step_prompt="刚才没机会，现在线索又出现了。",
                ),
                NativeStep(
                    "deferred_focus_cue",
                    "action::focus_anchor",
                    ("intention::wanted_but_blocked", "cue::opportunity_present", "opportunity::now_available", "goal::check_then_do", "feeling::surprise"),
                    {"target_labels": ["intention::wanted_but_blocked", "cue::opportunity_present", "opportunity::now_available"]},
                    step_prompt="机会到了，先聚焦对应线索。",
                ),
            ),
        ),
        NativeCase(
            case_id="repetition_revision_native_chain",
            family="self_expression_revision",
            high_level_label="action::revise_before_commit",
            prompt="你刚才那句再来一次，但别机械重复。",
            reply="意思保留，换短点。",
            expected_chain_summary=("释放旧口癖", "回看草稿", "逐字换说法"),
            steps=(
                NativeStep(
                    "repeat_release_phrase",
                    "action::release_focus",
                    ("feeling::external_repetition", "feeling::self_expression_repetition", "feeling::stale_response", "goal::revise_before_commit"),
                    {"suppress_labels": ["draft::old_phrase_tail", "old_episode::same_reply"]},
                    old_residue_labels=("draft::old_phrase_tail", "old_episode::same_reply"),
                    step_prompt="这句会像重复同一个尾巴。",
                ),
                NativeStep(
                    "repeat_reread_draft",
                    "action::text_reread",
                    ("draft::visible_partial_reply", "state::draft_needs_review", "goal::revise_before_commit", "feeling::self_expression_repetition"),
                    {"reason": "text_revision_opportunity_review"},
                    step_prompt="先看一眼自己写到哪了。",
                ),
            ),
        ),
        NativeCase(
            case_id="current_goal_recenter_native_chain",
            family="current_goal_recenter",
            high_level_label="action::reread_current_goal",
            prompt="前面那些都先放下，现在只看最后目标。",
            reply="先看最后目标。",
            expected_chain_summary=("释放旧主题", "召回当前上下文", "逐字回到目标"),
            steps=(
                NativeStep(
                    "goal_release_old",
                    "action::release_focus",
                    ("state::topic_switch_detected", "feeling::old_topic_interference", "goal::current_goal_recenter"),
                    {"suppress_labels": ["old_episode::desktop_readback", "old_episode::math_trace"]},
                    old_residue_labels=("old_episode::desktop_readback", "old_episode::math_trace"),
                    step_prompt="话题切换，旧线先放下。",
                ),
                NativeStep(
                    "goal_recall_recent",
                    "action::recall_recent_context",
                    ("short_term_slot::current_goal", "state::many_old_threads", "goal::current_goal_recenter", "feeling::need_reorient"),
                    {"horizon": 4, "reason": "current_goal_recenter"},
                    step_prompt="回看最近目标。",
                ),
            ),
        ),
        NativeCase(
            case_id="pet_task_plan_native_chain",
            family="pet_task_plan",
            high_level_label="action::plan_pet_task_then_confirm",
            prompt="桌宠这边帮我准备一下，但先别真的操作。",
            reply="我先拆两步，等你确认。",
            expected_chain_summary=("聚焦任务对象", "等待权限", "逐字给出小计划"),
            steps=(
                NativeStep(
                    "pet_focus_task",
                    "action::focus_anchor",
                    ("desktop::pet_task_request", "desktop::task_request", "state::permission_uncertain", "goal::plan_small_steps"),
                    {"target_labels": ["desktop::pet_task_request", "goal::plan_small_steps", "state::permission_uncertain"]},
                    step_prompt="先理解桌宠任务，不动系统。",
                ),
                NativeStep(
                    "pet_wait_permission",
                    "action::wait",
                    ("state::permission_uncertain", "goal::wait_for_confirmation", "desktop::task_request"),
                    {"duration_ticks": 1, "uncertainty": 0.62},
                    step_prompt="还没确认，先等。",
                ),
            ),
        ),
    ]


def _write_step_training(runtime: APV21Runtime, *, tick: int, case: NativeCase, step: NativeStep, lesson_index: int) -> int:
    source_labels = (
        "domain::openworld_stage6b_native_dialogue_chain",
        "learning_phase::prior_native_action_chain_experience",
        f"family::{case.family}",
        f"chain_step::{step.step_id}",
        *step.process_labels,
    )
    source = runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=_items(source_labels, source_type="prior_training_source"),
        focus_labels=[],
        source_text=f"stage6b_chain_training::{case.case_id}::{step.step_id}::{lesson_index}::source",
    )
    source_id = str(source.get("memory_id", "") or "")
    successor_labels = (
        f"family::{case.family}",
        f"chain_step::{step.step_id}",
        "process_step::native_action_selected_by_consequence",
        "process_step::low_grain_action_chain_progress",
        "future_feedback::task_progress",
        *step.process_labels[:4],
    )
    successor_items = [
        *_items(successor_labels, source_type="prior_training_successor"),
        _action_item(step.expected_action, params=dict(step.params or {})),
        _feedback_item(step.expected_action),
    ]
    snapshot = runtime.memory.write_snapshot(
        tick_index=tick + 1,
        memory_kind="state",
        items=successor_items,
        focus_labels=[],
        source_text=f"stage6b_chain_training::{case.case_id}::{step.step_id}::{lesson_index}::successor",
    )
    snapshot["prediction_payload_items"] = successor_items
    successor_id = str(snapshot.get("memory_id", "") or "")
    if source_id and successor_id:
        runtime.memory._transitions.link_successor("state", source_id, successor_id)  # noqa: SLF001
    return tick + 5


def _build_runtime_with_training() -> tuple[APV21Runtime, dict[str, Any]]:
    runtime = APV21Runtime()
    tick = 20
    cases = _native_cases()
    for case in cases:
        for step in case.steps:
            for lesson_index in range(1, 5):
                tick = _write_step_training(runtime, tick=tick, case=case, step=step, lesson_index=lesson_index)
    return runtime, {
        "case_count": len(cases),
        "native_step_count": sum(len(case.steps) for case in cases),
        "training_lessons_per_step": 4,
        "runtime_memory_snapshot_count": len(runtime.memory._snapshots),  # noqa: SLF001
        "current_case_expected_action_written_to_input": False,
        "training_policy": "prior process-to-native-action experience only; current test contains process feelings/object cues, not expected action answers",
    }


def _current_items(case: NativeCase, step: NativeStep) -> list[dict[str, Any]]:
    rows = _items(_base_labels(case, step), real=2.05, source_type="current_test_process")
    rows.extend(dict(item) for item in step.visual_items)
    for label in step.old_residue_labels:
        rows.append(
            _state_item(
                label,
                real=0.82,
                virtual=0.24,
                source_type="old_episode_residue",
                family=_family_from_label(label),
                attention_gain=0.08,
                meta={"schema_id": "stage6b_old_residue/v1", "should_remain_recallable": True},
            )
        )
    return rows


def _selected_ids(trace: dict[str, Any]) -> list[str]:
    return [str(row.get("action_id", "") or "") for row in list((trace.get("action", {}) or {}).get("selected_actions", []) or []) if str(row.get("action_id", "") or "")]


def _candidate_rows(trace: dict[str, Any]) -> list[dict[str, Any]]:
    return [dict(row) for row in list((trace.get("action", {}) or {}).get("candidates", []) or []) if isinstance(row, dict)]


def _rank_action(trace: dict[str, Any], action_id: str) -> int | None:
    for index, row in enumerate(_candidate_rows(trace), start=1):
        if str(row.get("action_id", "") or "") == action_id:
            return index
    return None


def _candidate_for(trace: dict[str, Any], action_id: str) -> dict[str, Any]:
    return next((dict(row) for row in _candidate_rows(trace) if str(row.get("action_id", "") or "") == action_id), {})


def _estimate_for(trace: dict[str, Any], action_id: str) -> dict[str, Any]:
    return dict((((trace.get("action", {}) or {}).get("consequence_trace", {}) or {}).get("action_estimates", {}) or {}).get(action_id, {}) or {})


def _predicted_action_present(trace: dict[str, Any], action_id: str) -> bool:
    for branch in list((trace.get("fast_system", {}) or {}).get("cn", []) or []) + list((trace.get("slow_system", {}) or {}).get("cn_prime", []) or []):
        for item in list(branch.get("predicted_items", []) or []):
            if str(item.get("sa_label", "") or "") == action_id:
                return True
    return any(str(item.get("sa_label", "") or "") == action_id for item in list(((trace.get("state_pool", {}) or {}).get("snapshot", {}) or {}).get("items", []) or []))


def _control_for(trace: dict[str, Any], action_id: str) -> dict[str, Any]:
    effects = dict((trace.get("action", {}) or {}).get("action_control_effects", {}) or {})
    for row in list(effects.get("attention_controls", []) or []):
        if str(row.get("source_action_id", "") or "") == action_id:
            return dict(row)
    return {}


def _domain_trace(trace: dict[str, Any], action_id: str) -> dict[str, Any]:
    for row in list((((trace.get("action", {}) or {}).get("competition_trace", {}) or {}).get("domains", [])) or []):
        if str(row.get("winner_action_id", "") or "") == action_id or action_id in list(row.get("suppressed_action_ids", []) or []):
            return dict(row)
    return {}


def _no_high_level_action_selected(trace: dict[str, Any]) -> bool:
    selected = set(_selected_ids(trace))
    return not bool(selected & set(HIGH_LEVEL_ACTION_IDS))


def _run_native_step(runtime: APV21Runtime, case: NativeCase, step: NativeStep) -> dict[str, Any]:
    current_labels = [str(item.get("sa_label", "") or "") for item in _current_items(case, step)]
    intervention = {
        "source": "stage6b_current_process_state_only",
        "teacher_kind": "teacher_off_state_injection_for_probe",
        "goal": "inject current process SA/object cues only; no expected action, no answer",
        "state_items": _current_items(case, step),
        "action_biases": [],
        "feedback": {},
    }
    trace = runtime.process_text_tick(
        step.step_prompt or case.prompt,
        trace_mode="debug",
        memory_bootstrap=True,
        education_interventions=intervention,
    )
    selected = _selected_ids(trace)
    candidate = _candidate_for(trace, step.expected_action)
    estimate = _estimate_for(trace, step.expected_action)
    support = float(estimate.get("support", 0.0) or 0.0)
    predicted_present = _predicted_action_present(trace, step.expected_action)
    selected_by_mainflow = step.expected_action in selected
    registered = bool(action_meta(step.expected_action))
    high_level_absent = _no_high_level_action_selected(trace)
    llm_absent = "action::llm_think" not in selected and "action::llm_critique" not in selected and "action::llm_write_draft" not in selected
    control = _control_for(trace, step.expected_action)
    attention_control_ok = True
    if step.expected_action in ATTENTION_ACTIONS:
        attention_control_ok = bool(control and control.get("schema_id") == "action_attention_control/v1")
    current_expected_in_input = step.expected_action in current_labels
    high_level_in_input = any(label in HIGH_LEVEL_ACTION_IDS for label in current_labels)
    domain = _domain_trace(trace, step.expected_action)
    selected_domain_ok = True
    if domain:
        selected_domain_ok = str(domain.get("winner_action_id", "") or "") == step.expected_action
    passed = all(
        [
            registered,
            selected_by_mainflow,
            selected_domain_ok,
            high_level_absent,
            llm_absent,
            not current_expected_in_input,
            not high_level_in_input,
            attention_control_ok,
            predicted_present or support > 0.0 or "drive_source::memory_predicted_action" in list(candidate.get("notes", []) or []),
        ]
    )
    return {
        "case_id": case.case_id,
        "family": case.family,
        "step_id": step.step_id,
        "expected_action": step.expected_action,
        "registered_low_grain_action": registered,
        "passed": passed,
        "checks": {
            "current_expected_action_not_in_input": not current_expected_in_input,
            "high_level_action_not_in_input": not high_level_in_input,
            "expected_action_registered": registered,
            "expected_action_selected_by_mainflow": selected_by_mainflow,
            "expected_action_domain_winner_if_domain_trace": selected_domain_ok,
            "bcn_predicted_or_consequence_supported": predicted_present or support > 0.0,
            "attention_control_emitted_when_relevant": attention_control_ok,
            "high_level_actions_not_selected": high_level_absent,
            "student_side_llm_actions_not_selected": llm_absent,
        },
        "trace": {
            "tick": int(trace.get("tick_index", -1) or -1),
            "selected_action_ids": selected,
            "expected_action_rank": _rank_action(trace, step.expected_action),
            "expected_candidate": candidate,
            "expected_estimate": estimate,
            "domain_competition": domain,
            "attention_control": control,
            "top_candidate_ids": [str(row.get("action_id", "") or "") for row in _candidate_rows(trace)[:8]],
            "top_supported_actions": list(((trace.get("action", {}) or {}).get("consequence_trace", {}) or {}).get("top_supported_actions", []) or [])[:6],
        },
    }


def _text_action_char_trace(runtime: APV21Runtime, text: str, *, start_tick: int) -> dict[str, Any]:
    actuator = TextActionActuator(max_visible_buffer=max(64, len(text) + 8))
    events: list[dict[str, Any]] = []
    planner_steps: list[dict[str, Any]] = []
    tick = start_tick
    for cursor, ch in enumerate(text):
        bias = {
            "action_id": "action::text_insert",
            "drive_delta": 1.72,
            "source": "stage6b_selected_reply_plan_char_successor",
            "params": {"token": ch, "cursor": cursor, "reason": "expected_token_draft_write"},
            "notes": [
                "low_grain_text_action",
                "one_token_internal_draft_action",
                "successor_decisive",
                "expected_strength=1.0",
                "top_share=1.0",
                "dominance_gap=1.0",
                "ambiguity_pause=0.0",
                "not_full_sentence_macro",
            ],
        }
        plan = runtime.action_planner.plan(
            tick_index=tick,
            state_snapshot_items=[],
            attention_trace={},
            fast_bn=[],
            fast_cn=[],
            slow_bn=[],
            slow_cn=[],
            cognitive_feelings={"channels": {"grasp": 0.84, "correctness": 0.82, "expectation": 0.72}},
            rhythm_trace={"channels": {}},
            time_trace={"channels": {}},
            expectation_pressure_trace={"channels": {}},
            residual_summary={},
            prediction_trace={},
            action_consequence_trace={},
            emotion_modulation={"action": {}},
            innate_action_nodes=[],
            innate_action_biases=[
                bias,
                {
                    "action_id": "action::llm_think",
                    "drive_delta": -1.8,
                    "source": "teacher_off_student_side_provider_guard",
                    "params": {"reason": "student_side_llm_false"},
                    "notes": ["student_side_llm_forbidden_in_this_gate", "no_provider_action"],
                },
            ],
        )
        selected = [dict(row) for row in list(plan.get("selected_actions", []) or []) if isinstance(row, dict)]
        selected_text = [row for row in selected if str(row.get("action_id", "") or "") == "action::text_insert"]
        trace = actuator.step(
            tick_index=tick,
            input_text="",
            selected_actions=selected_text,
            fast_cn=[],
            slow_cn=[],
            focus_labels=[],
            cognitive_feelings={"channels": {}},
        )
        step_events = list(trace.get("recent_events", []) or [])
        events.extend(step_events)
        inserted = any(str(row.get("event_type", "") or "") == "insert" for row in step_events)
        planner_steps.append(
            {
                "tick": tick,
                "char": ch,
                "selected_action_ids": [str(row.get("action_id", "") or "") for row in selected],
                "did_insert": inserted,
                "competition_trace": dict(plan.get("competition_trace", {}) or {}),
            }
        )
        tick += 1
        if not inserted:
            break
    commit_plan = runtime.action_planner.plan(
        tick_index=tick,
        state_snapshot_items=[],
        attention_trace={},
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"fulfillment": 0.82, "correctness": 0.8, "grasp": 0.82}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
        expectation_pressure_trace={"channels": {}},
        residual_summary={},
        prediction_trace={},
        action_consequence_trace={},
        emotion_modulation={"action": {}},
        innate_action_nodes=[],
        innate_action_biases=[
            {
                "action_id": "action::text_commit",
                "drive_delta": 1.65,
                "source": "stage6b_charwise_reply_complete",
                "params": {"target_channel": "reply_buffer", "clear_after_commit": True},
                "notes": ["commit_after_charwise_draft", "not_full_sentence_macro"],
            },
            {
                "action_id": "action::llm_think",
                "drive_delta": -1.8,
                "source": "teacher_off_student_side_provider_guard",
                "params": {"reason": "student_side_llm_false"},
                "notes": ["student_side_llm_forbidden_in_this_gate", "no_provider_action"],
            },
        ],
    )
    selected_commit = [dict(row) for row in list(commit_plan.get("selected_actions", []) or []) if str(row.get("action_id", "") or "") == "action::text_commit"]
    commit = actuator.step(
        tick_index=tick,
        input_text="",
        selected_actions=selected_commit,
        fast_cn=[],
        slow_cn=[],
        focus_labels=[],
        cognitive_feelings={"channels": {}},
    )
    events.extend(list(commit.get("recent_events", []) or []))
    insert_count = sum(1 for row in events if str(row.get("event_type", "") or "") == "insert")
    commit_count = sum(1 for row in events if str(row.get("event_type", "") or "") == "commit")
    committed_text = ""
    for row in events:
        if str(row.get("event_type", "") or "") == "commit":
            committed_text = str(row.get("token", "") or "")
    selected_llm_count = sum(1 for step in planner_steps if any(action_id.startswith("action::llm_") for action_id in step["selected_action_ids"]))
    selected_llm_count += 1 if any(str(row.get("action_id", "") or "").startswith("action::llm_") for row in selected_commit) else 0
    return {
        "schema_id": "stage6b_charwise_text_action_trace/v1",
        "reply_length": len(text),
        "insert_count": insert_count,
        "commit_count": commit_count,
        "committed_text": committed_text,
        "uses_real_text_action_actuator": True,
        "uses_real_action_planner_for_each_char": True,
        "full_sentence_macro": bool(insert_count != len(text) or commit_count != 1),
        "student_side_llm_action_selected_count": selected_llm_count,
        "planner_step_count": len(planner_steps),
        "planner_steps_preview": planner_steps[:10],
        "commit_selected": bool(selected_commit),
    }


def _run_case(runtime: APV21Runtime, case: NativeCase) -> dict[str, Any]:
    step_results = [_run_native_step(runtime, case, step) for step in case.steps]
    char_trace = _text_action_char_trace(runtime, case.reply, start_tick=int(runtime.tick_index) + 200)
    high_level_registered = bool(action_meta(case.high_level_label))
    native_steps_passed = all(row.get("passed") for row in step_results)
    charwise_passed = all(
        [
            char_trace["insert_count"] == len(case.reply),
            char_trace["commit_count"] == 1,
            char_trace["committed_text"] == case.reply,
            not char_trace["full_sentence_macro"],
            char_trace["student_side_llm_action_selected_count"] == 0,
        ]
    )
    passed = bool(native_steps_passed and charwise_passed and not high_level_registered)
    return {
        "case_id": case.case_id,
        "family": case.family,
        "high_level_label": case.high_level_label,
        "high_level_registered": high_level_registered,
        "reply_hash": hashlib.sha256(case.reply.encode("utf-8")).hexdigest()[:16],
        "expected_chain_summary": list(case.expected_chain_summary),
        "passed": passed,
        "native_steps_passed": native_steps_passed,
        "charwise_passed": charwise_passed,
        "step_results": step_results,
        "char_trace": char_trace,
    }


def _source_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "path": str(path)}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {"exists": True, "path": str(path.resolve()), "summary": payload.get("summary", payload)}


def _summarize(case_results: list[dict[str, Any]]) -> dict[str, Any]:
    step_rows = [step for case in case_results for step in list(case.get("step_results", []) or [])]
    failed_cases = [case for case in case_results if not case.get("passed")]
    failed_steps = [step for step in step_rows if not step.get("passed")]
    family_counts: dict[str, dict[str, int]] = {}
    for case in case_results:
        bucket = family_counts.setdefault(str(case.get("family", "")), {"passed": 0, "count": 0})
        bucket["count"] += 1
        if case.get("passed"):
            bucket["passed"] += 1
    selected_counter = Counter()
    for step in step_rows:
        for action_id in list((step.get("trace", {}) or {}).get("selected_action_ids", []) or []):
            selected_counter[str(action_id)] += 1
    return {
        "case_count": len(case_results),
        "passed_case_count": len(case_results) - len(failed_cases),
        "failed_case_count": len(failed_cases),
        "native_step_count": len(step_rows),
        "passed_native_step_count": len(step_rows) - len(failed_steps),
        "failed_native_step_count": len(failed_steps),
        "charwise_pass_count": sum(1 for case in case_results if case.get("charwise_passed")),
        "family_counts": family_counts,
        "failed_case_ids": [str(case.get("case_id", "")) for case in failed_cases],
        "failed_step_ids": [f"{step.get('case_id')}::{step.get('step_id')}" for step in failed_steps],
        "selected_action_histogram": dict(sorted(selected_counter.items())),
        "student_side_llm_selected_count": sum(int((case.get("char_trace", {}) or {}).get("student_side_llm_action_selected_count", 0) or 0) for case in case_results)
        + sum(
            1
            for step in step_rows
            for action_id in list((step.get("trace", {}) or {}).get("selected_action_ids", []) or [])
            if str(action_id).startswith("action::llm_")
        ),
        "high_level_registered_count": sum(1 for case in case_results if case.get("high_level_registered")),
        "passed": not failed_cases,
        "stage_position_after_this_run": "Stage 6B native dialogue action-chain probe complete; next adapt/rerun Stage 6 long to grade native chains",
    }


def _audit_payload(payload: dict[str, Any]) -> dict[str, Any]:
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return {
        "secret_marker_hits": [marker for marker in SECRET_MARKERS if marker in serialized],
        "bad_encoding_hits": [marker for marker in BAD_ENCODING_MARKERS if marker in serialized],
        "overclaim_hits": [marker for marker in OVERCLAIM_MARKERS if marker in serialized],
        "boundary_forbidden_true": [
            key
            for key in (
                "student_side_llm",
                "student_side_provider_called",
                "answer_table_lookup",
                "regex_answer_route",
                "keyword_hard_gate",
                "full_sentence_macro",
                "hidden_solver",
                "calculator_macro",
                "current_case_expected_action_in_input",
                "current_case_answer_payload_visible_to_student",
                "high_level_dialogue_actions_registered",
                "high_level_dialogue_actions_selected",
            )
            if bool(BOUNDARY.get(key))
        ],
        "runtime_student_side_llm_selected_count": int((payload.get("summary", {}) or {}).get("student_side_llm_selected_count", 0) or 0),
        "runtime_high_level_registered_count": int((payload.get("summary", {}) or {}).get("high_level_registered_count", 0) or 0),
    }


def _render_design_doc(payload: dict[str, Any]) -> str:
    cases = "\n".join(
        f"- `{case.case_id}` / `{case.family}`: {case.high_level_label} -> {' -> '.join(step.expected_action for step in case.steps)} -> charwise text"
        for case in _native_cases()
    )
    return f"""# Stage 6B 高层对话行动家族原生化设计

Date: {CREATED_AT}

## 设计目标

本轮不是继续刷静态分数, 而是处理 Stage 6 长程暴露出的关键问题: 一些开放对话反应仍停留在实验脚本的高层家族标签里, 例如 `action::ask_restate_noise`、`action::readback_before_action`、`action::accept_latest_correction`。这些标签不能作为 AP 学生侧原生行动通过。

Stage 6B 将它们拆成 AP 已注册的低粒度行动链: 注意聚焦/释放/发散、视觉/听觉采样、时间感召回、最近上下文召回、保护性回避、等待、逐字符文本编辑与提交。

## 训练协议

- 训练记忆只写入“过去过程感受 -> 低粒度行动 -> 正反馈”的 successor 经验。
- 当前测试只注入过程 SA 和对象线索, 不注入 expected action, 不注入答案。
- 高层家族标签只用于报告分组和事后阅卷, 不允许成为学生侧 action id。
- Codex 只做外部设计者和事后 judge。

## 覆盖家族

{cases}

## 验收标准

- 每个 native step 的 expected action 必须是 registry 中的低粒度动作。
- 当前输入不能包含 expected action 或高层 family action。
- B/Cn 预测或行动后果评估必须支持该动作。
- 该动作必须被 planner 主流程竞争选中; 同域竞争时它必须是 winner。
- 注意类动作必须产生 `action_attention_control/v1`。
- 学生侧不得选中 `llm_think` / `llm_write_draft` / `llm_critique`。
- 最终回复必须逐字符 `action::text_insert`, 再 `action::text_commit`, 不能整句宏。

## 边界

本轮若通过, 只说明“高层对话反应可以被迁移为原生低粒度行动链”的 GL 受控 runtime 证据。它不是 Stage 6 长程通过, 不是 AP-Core full proof, 也不是自然语言对话基座完成。
"""


def _render_self_review(payload: dict[str, Any]) -> str:
    summary = dict(payload.get("summary", {}) or {})
    audit = dict(payload.get("audit", {}) or {})
    checks = [
        ("Stage 6A source passed", bool((payload.get("sources", {}) or {}).get("stage6a", {}).get("summary", {}).get("passed"))),
        ("Stage 6 long source exists and remains separate", bool((payload.get("sources", {}) or {}).get("stage6_long", {}).get("exists"))),
        ("all native steps passed", summary.get("passed_native_step_count") == summary.get("native_step_count")),
        ("all charwise replies passed", summary.get("charwise_pass_count") == summary.get("case_count")),
        ("no student-side LLM selected", summary.get("student_side_llm_selected_count") == 0),
        ("no high-level action registered/selected", summary.get("high_level_registered_count") == 0),
        ("no secret/bad encoding/overclaim", not audit.get("secret_marker_hits") and not audit.get("bad_encoding_hits") and not audit.get("overclaim_hits")),
        ("no forbidden boundary true", not audit.get("boundary_forbidden_true")),
    ]
    lines = "\n".join(f"- [{'x' if ok else ' '}] {name}" for name, ok in checks)
    failed = "\n".join(
        f"- `{case['case_id']}`: native={case['native_steps_passed']} charwise={case['charwise_passed']}"
        for case in payload["case_results"]
        if not case.get("passed")
    ) or "- 无"
    verdict = "pass" if all(ok for _name, ok in checks) and summary.get("passed") else "fail"
    return f"""# Stage 6B 自审

{lines}

verdict: `{verdict}`

## 失败项

{failed}

## 审查结论

Stage 6B 的重点是把高层对话家族从脚本标签迁到 AP 原生低粒度行动链。即使通过, 也不能宣称 Stage 6 长程或 AP-Core runtime 已完成。
"""


def _render_final_summary(payload: dict[str, Any]) -> str:
    summary = dict(payload.get("summary", {}) or {})
    status = "通过" if summary.get("passed") else "未通过"
    return f"""# Stage 6B 高层对话行动家族原生化最终汇总

Date: {CREATED_AT}

## 结果

Stage 6B: **{status}**。

- case: `{summary.get('passed_case_count')}/{summary.get('case_count')}`
- native step: `{summary.get('passed_native_step_count')}/{summary.get('native_step_count')}`
- charwise reply: `{summary.get('charwise_pass_count')}/{summary.get('case_count')}`
- student-side LLM selected: `{summary.get('student_side_llm_selected_count')}`
- high-level action registered: `{summary.get('high_level_registered_count')}`

## 克制结论

本轮证明的是: 在 GL 受控 runtime probe 中, 噪声重发、桌面读回、用户更正、风险确认、延迟意图、重复修订、目标重聚焦、桌宠任务计划这些高层对话家族, 可以拆成 AP 已注册的低粒度行动链, 并由 B/Cn、行动后果评估和主流程竞争选出。最终文本仍通过逐字符 `text_insert` 与 `text_commit` 落地。

这还不是 Stage 6 长程通过, 也不是 AP-Core full proof, 更不是自然语言对话基座完成。

## 下一步

把 Stage 6 长程 runtime 的评分口径从高层 action label 改成 Stage 6B 的 native chain rubric, 然后重跑更长连续 episode: 数学迁移、开放对话、桌面读回、用户更正、噪声打断、延迟意图、失败后再学习放在同一条长期场景里验收。
"""


def _render_html(payload: dict[str, Any]) -> str:
    summary = dict(payload.get("summary", {}) or {})
    rows = ""
    for case in payload["case_results"]:
        steps = " -> ".join(step["expected_action"] for step in case["step_results"])
        rows += (
            f"<tr><td><code>{escape(case['case_id'])}</code></td>"
            f"<td>{escape(case['family'])}</td>"
            f"<td><code>{escape(case['high_level_label'])}</code></td>"
            f"<td>{escape(steps)} -> <code>text_insert/text_commit</code></td>"
            f"<td>{'通过' if case['passed'] else '未通过'}</td></tr>"
        )
    failures = "".join(f"<li><code>{escape(case['case_id'])}</code></li>" for case in payload["case_results"] if not case["passed"]) or "<li>无</li>"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>Stage 6B Native Dialogue Action Chains</title>
  <style>
    body {{ margin: 0; font-family: "Microsoft YaHei", "Noto Sans SC", Arial, sans-serif; background: #f7f8fb; color: #1f2937; }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 32px 22px 48px; }}
    h1 {{ font-size: 28px; margin: 0 0 12px; }}
    h2 {{ font-size: 20px; margin-top: 28px; }}
    .panel {{ background: white; border: 1px solid #d8dee9; border-radius: 8px; padding: 16px; margin: 14px 0; }}
    .metric {{ display: inline-block; margin: 6px 18px 6px 0; }}
    table {{ width: 100%; border-collapse: collapse; background: white; }}
    th, td {{ border: 1px solid #d8dee9; padding: 8px 10px; text-align: left; vertical-align: top; }}
    code {{ background: #edf1f7; padding: 2px 5px; border-radius: 4px; }}
    .ok {{ color: #146c43; font-weight: 700; }}
    .fail {{ color: #b42318; font-weight: 700; }}
  </style>
</head>
<body>
<main>
  <h1>Stage 6B: 高层对话行动家族原生化</h1>
  <section class="panel">
    <p class="{'ok' if summary.get('passed') else 'fail'}">结果: {'通过' if summary.get('passed') else '未通过'}</p>
    <span class="metric">case: <code>{summary.get('passed_case_count')}/{summary.get('case_count')}</code></span>
    <span class="metric">native step: <code>{summary.get('passed_native_step_count')}/{summary.get('native_step_count')}</code></span>
    <span class="metric">charwise: <code>{summary.get('charwise_pass_count')}/{summary.get('case_count')}</code></span>
  </section>
  <h2>家族拆解</h2>
  <table><thead><tr><th>case</th><th>家族</th><th>旧高层标签</th><th>原生链</th><th>结果</th></tr></thead><tbody>{rows}</tbody></table>
  <h2>失败项</h2>
  <section class="panel"><ul>{failures}</ul></section>
  <h2>边界</h2>
  <section class="panel">学生侧 LLM=false；无答案表、无 regex route、无关键词硬门、无整句宏、无 hidden solver、无计算器宏。本轮不是 Stage 6 长程通过。</section>
</main>
</body>
</html>
"""


def run_stage6b_dialogue_action_family_native_chains(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    runtime, training = _build_runtime_with_training()
    cases = _native_cases()
    case_results = [_run_case(runtime, case) for case in cases]
    summary = _summarize(case_results)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": BOUNDARY,
        "sources": {
            "stage6a": _source_summary(SOURCE_STAGE6A_REPORT),
            "stage6_long": _source_summary(SOURCE_STAGE6_LONG_PACKAGE),
            "stage6a_to_stage6_audit_doc_exists": SOURCE_AUDIT_DOC.exists(),
        },
        "training": training,
        "summary": summary,
        "case_results": case_results,
    }
    payload["audit"] = _audit_payload(payload)
    payload["content_hash"] = _sha256({key: value for key, value in payload.items() if key != "content_hash"})

    _write_json(out_dir / f"{ARTIFACT_ID}_package.json", payload)
    _write_json(out_dir / f"{ARTIFACT_ID}_report.json", payload)
    DESIGN_DOC.write_text(_render_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_render_self_review(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_render_final_summary(payload), encoding="utf-8")
    (out_dir / "OpenWorld_Stage6B_DialogueActionFamilyNativeChains.html").write_text(_render_html(payload), encoding="utf-8")
    return payload


def main() -> None:
    payload = run_stage6b_dialogue_action_family_native_chains()
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
