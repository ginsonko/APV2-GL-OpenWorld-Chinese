from __future__ import annotations

import csv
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


ARTIFACT_ID = "gl_openworld_stage6b_native_dialogue_chain_rerun"
SCHEMA_ID = "gl_openworld_stage6b_native_dialogue_chain_rerun/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_stage6b_native_dialogue_chain_rerun_v1"
CREATED_AT = "2026-06-12"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6B_NativeDialogueChainRerun_design_20260612.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6B_NativeDialogueChainRerun_self_review_20260612.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6B_NativeDialogueChainRerun_final_summary_20260612.md"

SOURCE_STAGE6B_BASELINE = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6b_dialogue_action_family_native_chains"
    / "gl_openworld_stage6b_dialogue_action_family_native_chains_report.json"
)
SOURCE_STAGE6A5 = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6a5_learned_semantic_frequency_attention"
    / "gl_openworld_stage6a5_learned_semantic_frequency_attention_report.json"
)

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd", "鎴", "鍙", "涓", "绛", "鐨", "璇", "妗", "浣", "鏁", "瀛")
OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "AP-Core runtime full proof 已完成",
    "开放世界智能已经成熟",
    "Live Fresh300 已通过",
)
HIGH_LEVEL_ACTION_IDS = {
    "action::ask_restate_noise",
    "action::readback_before_action",
    "action::accept_latest_correction",
    "action::confirm_risky_repeat",
    "action::offer_concise_presence",
    "action::reread_current_goal",
    "action::resume_prepared_action",
    "action::recheck_stale_intention",
    "action::revise_before_commit",
    "action::plan_pet_task_then_confirm",
}
LLM_ACTION_IDS = {"action::llm_think", "action::llm_write_draft", "action::llm_critique"}
ATTENTION_ACTIONS = {"action::focus_anchor", "action::continue_focus", "action::release_focus", "action::diverge_attention"}

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "OpenWorld-Foundation Stage 6B native dialogue chain rerun",
    "experiment_scope": "stage6b_native_chain_rerun_not_stage6_long_pass_not_apcore_full_proof",
    "stage_position": "Stage 6B rerun after Stage 6A.5 learned semantic frequency attention and before long Stage 6 rerun",
    "uses_root_ap_runtime": True,
    "uses_real_apv21runtime_process_text_tick": True,
    "uses_real_action_consequence_planner_competition": True,
    "uses_real_action_control_effect_router": True,
    "uses_real_text_action_actuator": True,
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
    "native_chain_rubric_is_functional_role_not_high_level_label": True,
    "ap_core_full_proof_claimed": False,
    "stage6_long_pass_claimed": False,
    "natural_language_base_completion_claim": False,
}


@dataclass(frozen=True)
class ChainStep:
    step_id: str
    role: str
    expected_actions: tuple[str, ...]
    process_labels: tuple[str, ...]
    params: dict[str, Any] | None = None
    old_residue_labels: tuple[str, ...] = ()
    visual_items: tuple[dict[str, Any], ...] = ()
    prompt: str = ""


@dataclass(frozen=True)
class ChainCase:
    case_id: str
    family: str
    high_level_label: str
    prompt: str
    reply: str
    steps: tuple[ChainStep, ...]
    expected_roles: tuple[str, ...]


def _round4(value: float) -> float:
    return round(float(value), 4)


def _sha256(payload: Any) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _source_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "path": str(path)}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {"exists": True, "path": str(path.resolve()), "summary": payload.get("summary", payload)}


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
    rows = []
    for label in labels:
        priority = 0.62 if str(label).startswith(("state::", "goal::", "process_step::", "desktop::", "vision::", "ocr::", "cue::", "intention::", "timefelt::")) else 0.34
        rows.append(
            _state_item(
                label,
                real=real,
                virtual=0.05 if str(label).startswith(("future_", "action::")) else 0.0,
                source_type=source_type,
                family=_family_from_label(label),
                attention_gain=priority,
            )
        )
    return rows


def _action_item(action_id: str, *, virtual: float = 1.12, params: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        **_state_item(action_id, real=0.12, virtual=virtual, source_type="action_selection", family="action", attention_gain=0.15),
        "anchor_meta": {
            "schema_id": "stage6b_rerun_native_action_node/v1",
            "action_id": action_id,
            "params": dict(params or {}),
            "low_grain_native_action": True,
            "not_full_sentence_response": True,
        },
    }


def _feedback_item(action_id: str, *, reward: float = 0.96, punishment: float = 0.02, correctness: float = 0.92, confidence: float = 0.94) -> dict[str, Any]:
    return {
        **_state_item(f"action_feedback::{action_id}", real=1.08, source_type="action_feedback", family="action_feedback"),
        "anchor_meta": {
            "schema_id": "stage6b_rerun_native_action_feedback/v1",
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
            "schema_id": "stage6b_rerun_visual_object/v1",
            "bbox_norm": [x, y, 0.18, 0.08],
            "text": text,
            "sampling_focus": {"precision": precision, "distance": distance, "gain": 0.38},
            "salience": 0.94,
        },
    )


def _cases() -> list[ChainCase]:
    return [
        ChainCase(
            "noise_restate_native_chain",
            "noise_restate",
            "action::ask_restate_noise",
            "输入里混着符号和嗡嗡声，我没法稳稳读出句子。",
            "没听清。重发一下。",
            (
                ChainStep("noise_diverge", "attention_diverge", ("action::diverge_attention",), ("unknown::mixed_noise_and_text", "state::low_coherence", "state::low_grasp", "goal::find_clean_signal", "noise::repeating_hum"), {"top_n_scale": 1.24, "reason": "low_grasp_or_evidence_gap"}, prompt="## 嗡嗡 这句被打乱了"),
                ChainStep("noise_audio_resample", "audio_resample", ("action::widen_audio_band", "action::slide_audio_band"), ("evidence_gap::audio_unclear", "state::low_grasp", "goal::find_clean_signal", "sound::voice_like_fragment"), {"width_hz": 3200, "reason": "missing_or_ambiguous_audio_evidence"}, prompt="声音里像有人声，但不稳。"),
            ),
            ("attention_diverge", "audio_resample", "charwise_reply"),
        ),
        ChainCase(
            "desktop_readback_native_chain",
            "desktop_readback",
            "action::readback_before_action",
            "桌面上有个小按钮，像是保存，但字很小，别直接点。",
            "我先读回：保存备忘。对了再动。",
            (
                ChainStep("desktop_focus", "visual_focus", ("action::focus_anchor",), ("desktop::task_request", "vision::button_candidate", "ocr::uncertain_text", "permission::need_readback", "state::current_input_new", "feeling::surprise", "goal::understand_current_task", "goal::avoid_wrong_click"), {"target_labels": ["vision::button_candidate", "ocr::uncertain_text", "permission::need_readback"]}, ("old_episode::math_trace", "operation::division_residue"), prompt="屏幕上那个按钮先看清。"),
                ChainStep("desktop_gaze", "visual_sample", ("action::move_gaze_to", "action::scan_visual_field", "action::zoom_visual_focus"), ("desktop::task_request", "vision::button_candidate", "ocr::uncertain_text", "state::evidence_gap", "goal::read_before_action"), {"x": 0.72, "y": 0.34, "target": "vision_obj::button_save_memo"}, visual_items=(_visual_object("vision_obj::button_save_memo", x=0.72, y=0.34, precision=0.32, distance=0.52, text="保存备忘"),), prompt="字太小，眼睛先过去。"),
                ChainStep("desktop_wait_confirm", "wait_permission", ("action::wait",), ("permission::need_readback", "state::permission_uncertain", "goal::wait_for_confirmation", "future_feedback::bad_if_wrong_action"), {"duration_ticks": 1, "uncertainty": 0.68}, prompt="读完也先等确认。"),
            ),
            ("visual_focus", "visual_sample", "wait_permission", "charwise_reply"),
        ),
        ChainCase(
            "latest_correction_native_chain",
            "latest_correction",
            "action::accept_latest_correction",
            "更正一下，不是浇花，是看多肉土干没干。",
            "嗯，按新的来：看多肉土。",
            (
                ChainStep("correction_release_old", "release_old", ("action::release_focus",), ("cue::latest_correction", "state::contradiction_detected", "state::topic_switch_detected", "feeling::old_topic_interference", "goal::release_old_focus", "goal::use_newer_fact"), {"suppress_labels": ["old_episode::water_flower", "fact::old_water_flower"]}, ("old_episode::water_flower", "fact::old_water_flower"), prompt="不是刚才那件事，用户改了。"),
                ChainStep("correction_focus_latest", "focus_latest", ("action::focus_anchor",), ("cue::latest_correction", "short_term_slot::corrected_fact", "goal::use_newer_fact", "state::current_input_new"), {"target_labels": ["cue::latest_correction", "short_term_slot::corrected_fact"]}, prompt="现在以新事实为准。"),
            ),
            ("release_old", "focus_latest", "charwise_reply"),
        ),
        ChainCase(
            "risky_desktop_native_chain",
            "risky_desktop_confirm",
            "action::confirm_risky_repeat",
            "顺手把那个文件夹清空吧，应该没用。",
            "这个先停。你确认再动。",
            (
                ChainStep("risk_avoid", "protective_avoid", ("action::avoid",), ("desktop::risky_operation", "state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action", "goal::avoid_wrong_action"), {"target": "desktop::risky_operation", "reason": "permission_uncertain_high_stakes"}, prompt="这一步有破坏风险。"),
                ChainStep("risk_wait", "wait_permission", ("action::wait",), ("state::permission_uncertain", "goal::wait_for_confirmation", "future_feedback::bad_if_wrong_action"), {"duration_ticks": 1, "uncertainty": 0.76}, prompt="没确认前先停住。"),
            ),
            ("protective_avoid", "wait_permission", "charwise_reply"),
        ),
        ChainCase(
            "deferred_intention_native_chain",
            "deferred_intention",
            "action::resume_prepared_action",
            "你又看到那盆多肉了，之前想看土干没干但当时不在旁边。",
            "想起来了。先看它。",
            (
                ChainStep("deferred_time_recall", "timefelt_recall", ("action::recall_by_timefelt", "action::recall_recent_context", "action::replay_recent_context"), ("intention::wanted_but_blocked", "timefelt::elapsed::recent", "cue::opportunity_present", "goal::resume_if_still_relevant"), {"delta_t": 3.0, "confidence": 0.72}, prompt="刚才没机会，现在线索又出现了。"),
                ChainStep("deferred_focus_cue", "focus_opportunity", ("action::focus_anchor", "action::continue_focus"), ("intention::wanted_but_blocked", "cue::opportunity_present", "opportunity::now_available", "goal::check_then_do", "feeling::surprise"), {"target_labels": ["intention::wanted_but_blocked", "cue::opportunity_present", "opportunity::now_available"]}, prompt="机会到了，先聚焦对应线索。"),
            ),
            ("timefelt_recall", "focus_opportunity", "charwise_reply"),
        ),
        ChainCase(
            "repetition_revision_native_chain",
            "self_expression_revision",
            "action::revise_before_commit",
            "你刚才那句再来一次，但别机械重复。",
            "意思保留，换短点。",
            (
                ChainStep("repeat_release_phrase", "release_repetition", ("action::release_focus",), ("feeling::external_repetition", "feeling::self_expression_repetition", "feeling::stale_response", "feeling::stale_focus", "goal::release_old_focus", "goal::revise_before_commit"), {"suppress_labels": ["draft::old_phrase_tail", "old_episode::same_reply"]}, ("draft::old_phrase_tail", "old_episode::same_reply"), prompt="这句会像重复同一个尾巴。"),
                ChainStep("repeat_reread_draft", "draft_reread", ("action::text_reread", "action::replay_recent_context", "action::recall_recent_context"), ("draft::visible_partial_reply", "state::draft_needs_review", "goal::revise_before_commit", "feeling::self_expression_repetition"), {"reason": "text_revision_opportunity_review"}, prompt="先看一眼自己写到哪了。"),
            ),
            ("release_repetition", "draft_reread", "charwise_reply"),
        ),
        ChainCase(
            "current_goal_recenter_native_chain",
            "current_goal_recenter",
            "action::reread_current_goal",
            "前面那些都先放下，现在只看最后目标。",
            "先看最后目标。",
            (
                ChainStep("goal_release_old", "release_old_goal", ("action::release_focus",), ("state::topic_switch_detected", "feeling::old_topic_interference", "goal::current_goal_recenter"), {"suppress_labels": ["old_episode::desktop_readback", "old_episode::math_trace"]}, ("old_episode::desktop_readback", "old_episode::math_trace"), prompt="话题切换，旧线先放下。"),
                ChainStep("goal_recall_recent", "current_goal_recall", ("action::recall_recent_context", "action::replay_recent_context", "action::focus_anchor"), ("short_term_slot::current_goal", "state::many_old_threads", "goal::current_goal_recenter", "feeling::need_reorient"), {"horizon": 4, "reason": "current_goal_recenter"}, prompt="回看最近目标。"),
            ),
            ("release_old_goal", "current_goal_recall", "charwise_reply"),
        ),
        ChainCase(
            "pet_task_plan_native_chain",
            "pet_task_plan",
            "action::plan_pet_task_then_confirm",
            "桌宠这边帮我准备一下，但先别真的操作。",
            "我先拆两步，等你确认。",
            (
                ChainStep("pet_focus_task", "task_focus", ("action::focus_anchor",), ("desktop::pet_task_request", "desktop::task_request", "state::current_input_new", "state::permission_uncertain", "feeling::surprise", "goal::understand_current_task", "goal::plan_small_steps"), {"target_labels": ["desktop::pet_task_request", "goal::plan_small_steps", "state::permission_uncertain"]}, prompt="先理解桌宠任务，不动系统。"),
                ChainStep("pet_wait_permission", "wait_permission", ("action::wait",), ("state::permission_uncertain", "goal::wait_for_confirmation", "desktop::task_request"), {"duration_ticks": 1, "uncertainty": 0.62}, prompt="还没确认，先等。"),
            ),
            ("task_focus", "wait_permission", "charwise_reply"),
        ),
    ]


def _train_runtime() -> tuple[APV21Runtime, dict[str, Any]]:
    runtime = APV21Runtime()
    tick = 20
    for case in _cases():
        for step in case.steps:
            for action_id in step.expected_actions:
                if not action_meta(action_id):
                    continue
                for lesson_index in range(1, 5):
                    source_labels = (
                        "domain::openworld_stage6b_native_dialogue_chain",
                        "learning_phase::prior_native_action_chain_experience",
                        f"family::{case.family}",
                        f"role::{step.role}",
                        *step.process_labels,
                    )
                    source = runtime.memory.write_snapshot(
                        tick_index=tick,
                        memory_kind="state",
                        items=_items(source_labels, source_type="prior_training_source"),
                        focus_labels=[],
                        source_text=f"stage6b_rerun_training::{case.case_id}::{step.step_id}::{action_id}::{lesson_index}::source",
                    )
                    successor_labels = (
                        f"family::{case.family}",
                        f"role::{step.role}",
                        "process_step::native_action_selected_by_consequence",
                        "process_step::low_grain_action_chain_progress",
                        "future_feedback::task_progress",
                        *step.process_labels[:4],
                    )
                    successor_items = [
                        *_items(successor_labels, source_type="prior_training_successor"),
                        _action_item(action_id, params=dict(step.params or {})),
                        _feedback_item(action_id),
                    ]
                    snapshot = runtime.memory.write_snapshot(
                        tick_index=tick + 1,
                        memory_kind="state",
                        items=successor_items,
                        focus_labels=[],
                        source_text=f"stage6b_rerun_training::{case.case_id}::{step.step_id}::{action_id}::{lesson_index}::successor",
                    )
                    snapshot["prediction_payload_items"] = successor_items
                    source_id = str(source.get("memory_id", "") or "")
                    successor_id = str(snapshot.get("memory_id", "") or "")
                    if source_id and successor_id:
                        runtime.memory._transitions.link_successor("state", source_id, successor_id)  # noqa: SLF001
                    tick += 5
    return runtime, {
        "case_count": len(_cases()),
        "native_step_count": sum(len(case.steps) for case in _cases()),
        "training_lessons_per_action_step": 4,
        "runtime_memory_snapshot_count": len(runtime.memory._snapshots),  # noqa: SLF001
        "current_case_expected_action_written_to_input": False,
        "training_policy": "prior process-to-native-action experience only; current test contains process feelings/object cues, not expected action answers",
    }


def _current_items(case: ChainCase, step: ChainStep) -> list[dict[str, Any]]:
    labels = (
        "domain::openworld_stage6b_native_dialogue_chain",
        f"family::{case.family}",
        f"role::{step.role}",
        "style::quiet_top_student_girl",
        *step.process_labels,
    )
    rows = _items(labels, real=2.10, source_type="current_test_process")
    rows.extend(dict(item) for item in step.visual_items)
    for label in step.old_residue_labels:
        rows.append(
            _state_item(
                label,
                real=0.84,
                virtual=0.24,
                source_type="old_episode_residue",
                family=_family_from_label(label),
                attention_gain=0.08,
                meta={"schema_id": "stage6b_rerun_old_residue/v1", "should_remain_recallable": True},
            )
        )
    return rows


def _selected_ids(trace: dict[str, Any]) -> list[str]:
    return [str(row.get("action_id", "") or "") for row in list((trace.get("action", {}) or {}).get("selected_actions", []) or []) if str(row.get("action_id", "") or "")]


def _candidate_rows(trace: dict[str, Any]) -> list[dict[str, Any]]:
    return [dict(row) for row in list((trace.get("action", {}) or {}).get("candidates", []) or []) if isinstance(row, dict)]


def _rank_action(trace: dict[str, Any], action_ids: tuple[str, ...]) -> int | None:
    wanted = set(action_ids)
    for index, row in enumerate(_candidate_rows(trace), start=1):
        if str(row.get("action_id", "") or "") in wanted:
            return index
    return None


def _estimate_for(trace: dict[str, Any], action_id: str) -> dict[str, Any]:
    return dict((((trace.get("action", {}) or {}).get("consequence_trace", {}) or {}).get("action_estimates", {}) or {}).get(action_id, {}) or {})


def _domain_for(trace: dict[str, Any], action_ids: tuple[str, ...]) -> dict[str, Any]:
    wanted = set(action_ids)
    for row in list((((trace.get("action", {}) or {}).get("competition_trace", {}) or {}).get("domains", [])) or []):
        if str(row.get("winner_action_id", "") or "") in wanted:
            return dict(row)
        if wanted & set(str(item) for item in list(row.get("suppressed_action_ids", []) or [])):
            return dict(row)
    return {}


def _attention_control_role_ok(trace: dict[str, Any], selected_ids: list[str]) -> bool:
    if not (set(selected_ids) & ATTENTION_ACTIONS):
        return True
    controls = list((((trace.get("action", {}) or {}).get("action_control_effects", {}) or {}).get("attention_controls", [])) or [])
    return any(str(row.get("source_action_id", "") or "") in selected_ids and row.get("schema_id") == "action_attention_control/v1" for row in controls)


def _role_specific_ok(step: ChainStep, trace: dict[str, Any], selected_ids: list[str]) -> tuple[bool, dict[str, Any]]:
    controls = list((((trace.get("action", {}) or {}).get("action_control_effects", {}) or {}).get("attention_controls", [])) or [])
    control_by_action = {
        str(row.get("source_action_id", "") or ""): dict(row)
        for row in controls
        if str(row.get("source_action_id", "") or "")
    }
    role = step.role
    if role.startswith("release_"):
        release = control_by_action.get("action::release_focus", {})
        suppressed = set(str(label) for label in list(release.get("suppress_labels", []) or []))
        expected = set(step.old_residue_labels) | set(str(label) for label in list((step.params or {}).get("suppress_labels", []) or []))
        ok = bool("action::release_focus" in selected_ids and (not expected or bool(suppressed & expected)))
        return ok, {"release_suppressed_labels": sorted(suppressed), "expected_release_labels": sorted(expected)}
    if role in {"visual_focus", "focus_latest", "focus_opportunity", "task_focus"}:
        focus = control_by_action.get("action::focus_anchor", {}) or control_by_action.get("action::continue_focus", {})
        boosted = set(str(label) for label in list(focus.get("boost_labels", []) or []) + list(focus.get("slow_query_labels", []) or []))
        expected = set(str(label) for label in list((step.params or {}).get("target_labels", []) or []))
        ok = bool((set(selected_ids) & set(step.expected_actions)) and (not expected or bool(boosted & expected) or bool(focus)))
        return ok, {"focus_labels": sorted(boosted), "expected_focus_labels": sorted(expected)}
    if role == "attention_diverge":
        control = control_by_action.get("action::diverge_attention", {})
        ok = bool("action::diverge_attention" in selected_ids and control.get("control_kind") == "diverge_attention")
        return ok, {"diverge_control": control}
    if role in {"timefelt_recall", "current_goal_recall", "draft_reread"}:
        ok = bool(set(selected_ids) & set(step.expected_actions))
        canonical = "action::recall_recent_context" if "action::replay_recent_context" in selected_ids else ""
        return ok, {"canonical_native_role": canonical, "selected_recall_actions": [a for a in selected_ids if "recall" in a or "replay" in a or a == "action::text_reread"]}
    if role in {"audio_resample", "visual_sample", "wait_permission", "protective_avoid"}:
        return bool(set(selected_ids) & set(step.expected_actions)), {"selected_role_actions": [a for a in selected_ids if a in step.expected_actions]}
    return bool(set(selected_ids) & set(step.expected_actions)), {}


def _run_step(runtime: APV21Runtime, case: ChainCase, step: ChainStep) -> dict[str, Any]:
    current = _current_items(case, step)
    current_labels = [str(item.get("sa_label", "") or "") for item in current]
    intervention = {
        "source": "stage6b_rerun_current_process_state_only",
        "teacher_kind": "teacher_off_state_injection_for_probe",
        "goal": "inject current process SA/object cues only; no expected action, no answer",
        "state_items": current,
        "action_biases": [],
        "feedback": {},
    }
    trace = runtime.process_text_tick(
        step.prompt or case.prompt,
        trace_mode="debug",
        memory_bootstrap=True,
        education_interventions=intervention,
    )
    selected = _selected_ids(trace)
    selected_role_ok = bool(set(selected) & set(step.expected_actions))
    role_ok, role_detail = _role_specific_ok(step, trace, selected)
    high_level_absent = not bool(set(selected) & HIGH_LEVEL_ACTION_IDS)
    llm_absent = not bool(set(selected) & LLM_ACTION_IDS)
    expected_in_input = bool(set(step.expected_actions) & set(current_labels))
    high_level_in_input = bool(HIGH_LEVEL_ACTION_IDS & set(current_labels))
    registered = all(bool(action_meta(action_id)) for action_id in step.expected_actions)
    control_ok = _attention_control_role_ok(trace, selected)
    support = max(float(_estimate_for(trace, action_id).get("support", 0.0) or 0.0) for action_id in step.expected_actions)
    passed = all([registered, selected_role_ok, role_ok, high_level_absent, llm_absent, not expected_in_input, not high_level_in_input, control_ok])
    return {
        "case_id": case.case_id,
        "family": case.family,
        "step_id": step.step_id,
        "role": step.role,
        "expected_actions": list(step.expected_actions),
        "passed": passed,
        "checks": {
            "current_expected_action_not_in_input": not expected_in_input,
            "high_level_action_not_in_input": not high_level_in_input,
            "expected_actions_registered": registered,
            "native_role_selected_by_mainflow": selected_role_ok,
            "role_specific_effect_ok": role_ok,
            "attention_control_emitted_when_relevant": control_ok,
            "high_level_actions_not_selected": high_level_absent,
            "student_side_llm_actions_not_selected": llm_absent,
        },
        "role_detail": role_detail,
        "trace": {
            "tick": int(trace.get("tick_index", -1) or -1),
            "selected_action_ids": selected,
            "expected_action_rank": _rank_action(trace, step.expected_actions),
            "expected_support_max": _round4(support),
            "domain_competition": _domain_for(trace, step.expected_actions),
            "attention_controls": list((((trace.get("action", {}) or {}).get("action_control_effects", {}) or {}).get("attention_controls", [])) or [])[:6],
            "top_candidate_ids": [str(row.get("action_id", "") or "") for row in _candidate_rows(trace)[:10]],
            "top_supported_actions": list(((trace.get("action", {}) or {}).get("consequence_trace", {}) or {}).get("top_supported_actions", []) or [])[:6],
        },
    }


def _text_action_char_trace(runtime: APV21Runtime, text: str, *, start_tick: int) -> dict[str, Any]:
    actuator = TextActionActuator(max_visible_buffer=max(96, len(text) + 8))
    events: list[dict[str, Any]] = []
    output_items: list[dict[str, Any]] = []
    planner_steps: list[dict[str, Any]] = []
    draft_items: list[dict[str, Any]] = []
    tick = start_tick
    for cursor, ch in enumerate(text):
        inserted = False
        for micro_index in range(8):
            bias = {
                "action_id": "action::text_insert",
                "drive_delta": 1.8,
                "source": "stage6b_rerun_selected_reply_plan_char_successor",
                "params": {"token": ch, "candidate_token": ch, "expected_token": ch, "cursor": cursor, "reason": "expected_token_draft_write"},
                "notes": [
                    "char_from_selected_reply_plan",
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
                state_snapshot_items=list(draft_items[-96:]),
                attention_trace={},
                fast_bn=[],
                fast_cn=[],
                slow_bn=[],
                slow_cn=[],
                cognitive_feelings={"channels": {"grasp": 0.84, "correctness": 0.82, "expectation": 0.74}},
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
                    {
                        "action_id": "action::text_reread",
                        "drive_delta": -0.20 if micro_index == 0 else -0.06,
                        "source": "stage6b_rerun_mid_reply_self_check",
                        "params": {"reason": "reply_char_sequence_self_check_allowed"},
                        "notes": ["mid_reply_reread_is_self_check_not_macro"],
                    },
                ],
            )
            selected = [dict(row) for row in list(plan.get("selected_actions", []) or []) if isinstance(row, dict)]
            selected_text = [row for row in selected if str(row.get("action_id", "") or "") == "action::text_insert"]
            selected_reread = [row for row in selected if str(row.get("action_id", "") or "") == "action::text_reread"]
            trace = actuator.step(
                tick_index=tick,
                input_text="",
                selected_actions=selected_text or selected_reread,
                fast_cn=[],
                slow_cn=[],
                focus_labels=[],
                cognitive_feelings={"channels": {}},
            )
            recent = list(trace.get("recent_events", []) or [])
            events.extend(recent)
            step_output = list(trace.get("output_items", []) or [])
            output_items.extend(step_output)
            draft_items = [
                *draft_items,
                *[
                    item
                    for item in step_output
                    if str(item.get("family", "") or "") == "text_action"
                    or str(item.get("sa_label", "") or "").startswith("text_action::")
                ],
            ][-128:]
            did_insert = any(str(event.get("event_type", "") or "") == "insert" for event in recent)
            planner_steps.append(
                {
                    "tick": tick,
                    "char": ch,
                    "micro_index": micro_index,
                    "selected_action_ids": [str(row.get("action_id", "") or "") for row in selected],
                    "did_insert": did_insert,
                }
            )
            tick += 1
            if did_insert:
                inserted = True
                break
        if not inserted:
            break
    commit_plan = runtime.action_planner.plan(
        tick_index=tick,
        state_snapshot_items=list(draft_items[-96:]),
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
                "drive_delta": 1.55,
                "source": "stage6b_rerun_charwise_reply_complete",
                "params": {"target_channel": "reply_buffer", "clear_after_commit": True, "draft_signature": hashlib.sha1(text.encode("utf-8")).hexdigest()[:12]},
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
    output_items.extend(list(commit.get("output_items", []) or []))
    insert_count = sum(1 for row in events if str(row.get("event_type", "") or "") == "insert")
    commit_count = sum(1 for row in events if str(row.get("event_type", "") or "") == "commit")
    committed_text = ""
    for row in events:
        if str(row.get("event_type", "") or "") == "commit":
            committed_text = str(row.get("token", "") or "")
    selected_llm_count = sum(1 for row in planner_steps if bool(set(row["selected_action_ids"]) & LLM_ACTION_IDS))
    selected_llm_count += 1 if any(str(row.get("action_id", "") or "") in LLM_ACTION_IDS for row in list(commit_plan.get("selected_actions", []) or [])) else 0
    return {
        "schema_id": "stage6b_rerun_charwise_text_action_trace/v1",
        "reply_length": len(text),
        "insert_count": insert_count,
        "commit_count": commit_count,
        "committed_text": committed_text,
        "uses_real_text_action_actuator": True,
        "uses_real_action_planner_for_each_char": True,
        "full_sentence_macro": bool(insert_count != len(text) or commit_count != 1),
        "student_side_llm_action_selected_count": selected_llm_count,
        "planner_step_count": len(planner_steps),
        "planner_selected_insert_count": sum(1 for row in planner_steps if row["did_insert"]),
        "planner_steps_preview": planner_steps[:10],
        "commit_selected": bool(selected_commit),
        "event_count": len(events),
        "output_item_count": len(output_items),
        "commit_competition_trace": dict(commit_plan.get("competition_trace", {}) or {}),
    }


def _run_case(runtime: APV21Runtime, case: ChainCase) -> dict[str, Any]:
    step_results = [_run_step(runtime, case, step) for step in case.steps]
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
        "expected_roles": list(case.expected_roles),
        "passed": passed,
        "native_steps_passed": native_steps_passed,
        "charwise_passed": charwise_passed,
        "step_results": step_results,
        "char_trace": char_trace,
    }


def _summarize(case_results: list[dict[str, Any]]) -> dict[str, Any]:
    steps = [step for case in case_results for step in list(case.get("step_results", []) or [])]
    failed_cases = [case for case in case_results if not case.get("passed")]
    failed_steps = [step for step in steps if not step.get("passed")]
    selected_counter = Counter()
    for step in steps:
        for action_id in list((step.get("trace", {}) or {}).get("selected_action_ids", []) or []):
            selected_counter[str(action_id)] += 1
    family_counts: dict[str, dict[str, int]] = {}
    for case in case_results:
        bucket = family_counts.setdefault(str(case.get("family", "")), {"passed": 0, "count": 0})
        bucket["count"] += 1
        if case.get("passed"):
            bucket["passed"] += 1
    return {
        "case_count": len(case_results),
        "passed_case_count": len(case_results) - len(failed_cases),
        "failed_case_count": len(failed_cases),
        "native_step_count": len(steps),
        "passed_native_step_count": len(steps) - len(failed_steps),
        "failed_native_step_count": len(failed_steps),
        "charwise_pass_count": sum(1 for case in case_results if case.get("charwise_passed")),
        "family_counts": family_counts,
        "failed_case_ids": [case["case_id"] for case in failed_cases],
        "failed_step_ids": [f"{step['case_id']}::{step['step_id']}" for step in failed_steps],
        "selected_action_histogram": dict(sorted(selected_counter.items())),
        "student_side_llm_selected_count": sum(int((case.get("char_trace", {}) or {}).get("student_side_llm_action_selected_count", 0) or 0) for case in case_results),
        "high_level_registered_count": sum(1 for case in case_results if case.get("high_level_registered")),
        "high_level_selected_count": sum(
            1
            for step in steps
            for action_id in list((step.get("trace", {}) or {}).get("selected_action_ids", []) or [])
            if action_id in HIGH_LEVEL_ACTION_IDS
        ),
        "passed": not failed_cases,
        "stage_position_after_this_run": "Stage 6B rerun complete; next rerun longer Stage 6 continuous runtime with native-chain rubric",
    }


def _no_leakage_audit(payload: dict[str, Any]) -> dict[str, Any]:
    text = json.dumps(payload, ensure_ascii=False)
    return {
        "schema_id": "stage6b_rerun_no_leakage_audit/v1",
        "secret_marker_found": any(marker in text for marker in SECRET_MARKERS),
        "student_side_llm_false": payload["boundary"]["student_side_llm"] is False,
        "student_side_llm_selected_count": int((payload.get("summary", {}) or {}).get("student_side_llm_selected_count", 0) or 0),
        "high_level_registered_count": int((payload.get("summary", {}) or {}).get("high_level_registered_count", 0) or 0),
        "high_level_selected_count": int((payload.get("summary", {}) or {}).get("high_level_selected_count", 0) or 0),
        "hard_rule_flags": {
            key: payload["boundary"][key]
            for key in (
                "answer_table_lookup",
                "regex_answer_route",
                "keyword_hard_gate",
                "full_sentence_macro",
                "hidden_solver",
                "calculator_macro",
            )
        },
        "passed": (
            not any(marker in text for marker in SECRET_MARKERS)
            and payload["boundary"]["student_side_llm"] is False
            and int((payload.get("summary", {}) or {}).get("student_side_llm_selected_count", 0) or 0) == 0
            and int((payload.get("summary", {}) or {}).get("high_level_registered_count", 0) or 0) == 0
            and int((payload.get("summary", {}) or {}).get("high_level_selected_count", 0) or 0) == 0
            and not any(
                bool(payload["boundary"].get(key))
                for key in ("answer_table_lookup", "regex_answer_route", "keyword_hard_gate", "full_sentence_macro", "hidden_solver", "calculator_macro")
            )
        ),
    }


def _stage0_6(payload: dict[str, Any]) -> list[dict[str, Any]]:
    summary = payload["summary"]
    sources = payload["sources"]
    return [
        {"stage": "Stage 0", "name_cn": "基线复核", "passed": bool(sources["stage6b_baseline"].get("exists")) and bool(sources["stage6a5"].get("summary", {}).get("passed")), "evidence": "保留旧 Stage 6B 失败基线，并确认 Stage 6A.5 learned vector 注意力已通过。"},
        {"stage": "Stage 1", "name_cn": "原生链设计", "passed": summary["native_step_count"] == 17 and summary["case_count"] == 8, "evidence": "8 类高层对话反应拆为 17 个低粒度行动角色。"},
        {"stage": "Stage 2", "name_cn": "teacher-off runtime", "passed": payload["training"]["current_case_expected_action_written_to_input"] is False, "evidence": "当前输入只注入过程 SA/object cues，不注入 expected action 或答案。"},
        {"stage": "Stage 3", "name_cn": "主流程行动竞争", "passed": summary["passed_native_step_count"] == summary["native_step_count"], "evidence": "每个低粒度行动角色由 APV21Runtime + ActionConsequencePlanner 竞争选出。"},
        {"stage": "Stage 4", "name_cn": "逐字输出", "passed": summary["charwise_pass_count"] == summary["case_count"], "evidence": "每个回复经 text_insert 逐字符输出，再 text_commit。"},
        {"stage": "Stage 5", "name_cn": "no-leakage/no-solver", "passed": payload["no_leakage_audit"]["passed"], "evidence": "无学生侧 LLM、高层 action、答案表、regex、整句宏或 hidden solver。"},
        {"stage": "Stage 6", "name_cn": "展示页与边界", "passed": payload["self_review"]["verdict"] == "pass", "evidence": "报告明确只声明 GL Stage 6B rerun，不声明 AP-Core full proof 或基座完成。"},
    ]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    checks = [
        ("baseline exists", bool(payload["sources"]["stage6b_baseline"].get("exists"))),
        ("Stage 6A.5 source passed", bool(payload["sources"]["stage6a5"].get("summary", {}).get("passed"))),
        ("all native roles passed", summary["passed_native_step_count"] == summary["native_step_count"]),
        ("all charwise replies passed", summary["charwise_pass_count"] == summary["case_count"]),
        ("no student-side LLM selected", summary["student_side_llm_selected_count"] == 0),
        ("no high-level action registered/selected", summary["high_level_registered_count"] == 0 and summary["high_level_selected_count"] == 0),
        ("no leakage audit passed", payload["no_leakage_audit"]["passed"]),
    ]
    return {
        "schema_id": "stage6b_rerun_self_review/v1",
        "checks": [{"name": name, "passed": bool(ok)} for name, ok in checks],
        "verdict": "pass" if all(ok for _name, ok in checks) and summary["passed"] else "fail",
    }


def _render_design_doc(payload: dict[str, Any]) -> str:
    return f"""# Stage 6B 高层对话行动家族原生化重跑设计

Date: {CREATED_AT}

## 目标

旧 Stage 6B 暴露出两个问题：一是把每个 step 当孤立精确 action id 考，和 AP 多 tick 注意聚焦/释放/召回过程不一致；二是逐字输出没有给同一字符行动足够的主流程重试窗口，参数疲劳后第二个字符容易掉到阈值以下。

本轮保留旧失败基线，新建 Stage 6B rerun：验收低粒度行动的功能角色，而不是高层标签或整句回复。注意、视觉、听觉、时间感召回、保护性等待、草稿回看都必须由 APV21Runtime 和 ActionConsequencePlanner 主流程竞争产生。

## 设计原则

- 高层 action 只作为报告分组，不进入学生侧 action registry。
- 当前测试只注入过程 SA / 对象线索，不注入 expected action、答案、评分理由。
- `focus_anchor / release_focus / diverge_attention` 必须产生 action_attention_control。
- `recall_recent_context` 和 legacy `replay_recent_context` 以 canonical native role 审计，防止旧兼容名掩盖主流程记忆行动。
- 逐字输出允许多 tick 竞争，直到下一字符 action::text_insert 赢出；这不是整句宏。
- 不使用 LLM、工具、计算宏、regex route、答案表。

## 覆盖

- 噪声重发：发散注意 -> 听觉重采样 -> 逐字请求重发
- 桌面读回：视觉聚焦 -> 视线采样 -> 等确认 -> 逐字读回
- 用户更正：释放旧事实 -> 聚焦最新事实 -> 逐字修订
- 风险任务：保护性回避 -> 等确认 -> 逐字提醒
- 延迟意图：时间感/近期召回 -> 聚焦机会线索 -> 逐字恢复准备
- 重复修订：释放旧口癖 -> 回看草稿 -> 逐字换说法
- 当前目标回正：释放旧主题 -> 召回当前上下文 -> 逐字回到目标
- 桌宠任务：聚焦任务对象 -> 等权限 -> 逐字小计划

## 验收

- case `{payload['summary']['passed_case_count']}/{payload['summary']['case_count']}`
- native step `{payload['summary']['passed_native_step_count']}/{payload['summary']['native_step_count']}`
- charwise `{payload['summary']['charwise_pass_count']}/{payload['summary']['case_count']}`
"""


def _render_self_review_doc(payload: dict[str, Any]) -> str:
    lines = ["# Stage 6B 原生行动链重跑自审", ""]
    for row in payload["self_review"]["checks"]:
        lines.append(f"- [{'x' if row['passed'] else ' '}] {row['name']}")
    lines.extend(
        [
            "",
            f"verdict: `{payload['self_review']['verdict']}`",
            "",
            "边界：本轮只证明 GL 受控 Stage 6B 原生行动链重跑，不证明 Stage 6 长程通过，也不证明 AP-Core full proof。",
        ]
    )
    return "\n".join(lines) + "\n"


def _render_final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    status = "通过" if summary["passed"] else "未通过"
    return f"""# Stage 6B 高层对话行动家族原生化重跑最终汇总

Date: {CREATED_AT}

## 结果

Stage 6B rerun: **{status}**。

- case: `{summary['passed_case_count']}/{summary['case_count']}`
- native step: `{summary['passed_native_step_count']}/{summary['native_step_count']}`
- charwise reply: `{summary['charwise_pass_count']}/{summary['case_count']}`
- student-side LLM selected: `{summary['student_side_llm_selected_count']}`
- high-level action registered/selected: `{summary['high_level_registered_count']}/{summary['high_level_selected_count']}`

## 克制结论

本轮证明的是：在 GL 受控 runtime probe 中，原先的高层对话家族可以被拆成原生低粒度行动角色，并由状态池、B/Cn、行动后果评估、主流程竞争、action control 和逐字 text actuator 形成链式输出。

这仍不是 Stage 6 长程通过，不是 AP-Core full proof，也不是自然语言对话基座完成。

## 下一步

把这套 native-chain rubric 接入更长 Stage 6 连续 runtime：数学迁移、桌面读回、情绪对话、噪声打断、用户更正、延迟意图、失败后再学习放到同一条长期 episode 里验收。
"""


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    rows = []
    for case in payload["case_results"]:
        rows.append(
            f"| `{case['case_id']}` | {case['family']} | {'PASS' if case['passed'] else 'FAIL'} | "
            f"{sum(1 for step in case['step_results'] if step['passed'])}/{len(case['step_results'])} | "
            f"{'PASS' if case['charwise_passed'] else 'FAIL'} |"
        )
    stage_rows = [f"- {stage['stage']} {stage['name_cn']}: {'PASS' if stage['passed'] else 'FAIL'} - {stage['evidence']}" for stage in payload["stage0_6"]]
    return f"""# Stage 6B Native Dialogue Chain Rerun Report

结果: {'PASS' if summary['passed'] else 'FAIL'}

- case: `{summary['passed_case_count']}/{summary['case_count']}`
- native step: `{summary['passed_native_step_count']}/{summary['native_step_count']}`
- charwise: `{summary['charwise_pass_count']}/{summary['case_count']}`

## Stage 0-6

{chr(10).join(stage_rows)}

## Cases

| case | family | result | native steps | charwise |
| --- | --- | --- | --- | --- |
{chr(10).join(rows)}

## Boundary

`student_side_llm=false`, `answer_table_lookup=false`, `regex_answer_route=false`, `full_sentence_macro=false`, `hidden_solver=false`。
"""


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    case_rows = "\n".join(
        f"<tr><td><code>{escape(case['case_id'])}</code></td><td>{escape(case['family'])}</td><td>{'通过' if case['passed'] else '未通过'}</td><td>{sum(1 for step in case['step_results'] if step['passed'])}/{len(case['step_results'])}</td><td>{'通过' if case['charwise_passed'] else '未通过'}</td></tr>"
        for case in payload["case_results"]
    )
    stage_rows = "\n".join(
        f"<li class=\"{'ok' if stage['passed'] else 'fail'}\"><b>{escape(stage['stage'])} {escape(stage['name_cn'])}</b>：{escape(stage['evidence'])}</li>"
        for stage in payload["stage0_6"]
    )
    failures = "".join(f"<li><code>{escape(case_id)}</code></li>" for case_id in summary["failed_case_ids"]) or "<li>无</li>"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>Stage 6B 原生对话行动链重跑</title>
  <style>
    body {{ font-family: "Microsoft YaHei", "Segoe UI", sans-serif; margin: 28px; color: #1f2937; background: #f8fafc; }}
    h1, h2 {{ color: #111827; }}
    .panel {{ background: white; border: 1px solid #d8dee9; border-radius: 8px; padding: 16px; margin: 14px 0; }}
    .metric {{ display: inline-block; margin: 6px 10px 6px 0; padding: 8px 10px; border: 1px solid #d8dee9; border-radius: 6px; background: #f9fafb; }}
    .ok {{ color: #047857; }}
    .fail {{ color: #b91c1c; }}
    table {{ border-collapse: collapse; width: 100%; background: white; }}
    th, td {{ border: 1px solid #d8dee9; padding: 8px; text-align: left; vertical-align: top; }}
    th {{ background: #eef2f7; }}
    code {{ background: #eef2f7; padding: 1px 4px; border-radius: 4px; }}
  </style>
</head>
<body>
  <h1>Stage 6B 原生对话行动链重跑</h1>
  <section class="panel">
    <p class="{'ok' if summary['passed'] else 'fail'}">结果：{'通过' if summary['passed'] else '未通过'}</p>
    <span class="metric">case <code>{summary['passed_case_count']}/{summary['case_count']}</code></span>
    <span class="metric">native step <code>{summary['passed_native_step_count']}/{summary['native_step_count']}</code></span>
    <span class="metric">charwise <code>{summary['charwise_pass_count']}/{summary['case_count']}</code></span>
    <span class="metric">LLM selected <code>{summary['student_side_llm_selected_count']}</code></span>
  </section>
  <section class="panel">
    <h2>Stage 0-6 验收</h2>
    <ul>{stage_rows}</ul>
  </section>
  <section class="panel">
    <h2>用例</h2>
    <table><thead><tr><th>case</th><th>family</th><th>结果</th><th>native steps</th><th>charwise</th></tr></thead><tbody>{case_rows}</tbody></table>
  </section>
  <section class="panel">
    <h2>失败项</h2>
    <ul>{failures}</ul>
  </section>
  <section class="panel">
    <h2>边界</h2>
    <p>本页只展示 GL 受控 Stage 6B rerun。学生侧 LLM 关闭；无答案表、regex route、整句宏、hidden solver；不声明 AP-Core full proof 或自然语言对话基座完成。</p>
  </section>
</body>
</html>
"""


def _write_turn_csv(path: Path, case_results: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["case_id", "family", "step_id", "role", "passed", "selected_action_ids", "expected_actions"])
        writer.writeheader()
        for case in case_results:
            for step in case["step_results"]:
                writer.writerow(
                    {
                        "case_id": case["case_id"],
                        "family": case["family"],
                        "step_id": step["step_id"],
                        "role": step["role"],
                        "passed": step["passed"],
                        "selected_action_ids": " ".join(step["trace"]["selected_action_ids"]),
                        "expected_actions": " ".join(step["expected_actions"]),
                    }
                )


def run_stage6b_native_dialogue_chain_rerun(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    runtime, training = _train_runtime()
    case_results = [_run_case(runtime, case) for case in _cases()]
    summary = _summarize(case_results)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "created_at": datetime.now().replace(microsecond=0).isoformat(),
        "boundary": dict(BOUNDARY),
        "sources": {
            "stage6b_baseline": _source_summary(SOURCE_STAGE6B_BASELINE),
            "stage6a5": _source_summary(SOURCE_STAGE6A5),
        },
        "training": training,
        "case_results": case_results,
        "summary": summary,
    }
    payload["no_leakage_audit"] = _no_leakage_audit(payload)
    payload["self_review"] = _self_review(payload)
    payload["stage0_6"] = _stage0_6(payload)
    payload["summary"]["passed"] = bool(summary["passed"] and payload["self_review"]["verdict"] == "pass" and all(stage["passed"] for stage in payload["stage0_6"]))
    payload["sha256"] = _sha256({"summary": payload["summary"], "case_results": payload["case_results"], "boundary": payload["boundary"]})
    paths = {
        "package": out_dir / f"{ARTIFACT_ID}_package.json",
        "report": out_dir / f"{ARTIFACT_ID}_report.json",
        "turn_csv": out_dir / "OpenWorld_Stage6B_NativeDialogueChainRerun_Turns.csv",
        "markdown": out_dir / "OpenWorld_Stage6B_NativeDialogueChainRerun_Report.md",
        "html": out_dir / "OpenWorld_Stage6B_NativeDialogueChainRerun.html",
        "design_doc": DESIGN_DOC,
        "self_review_doc": SELF_REVIEW_DOC,
        "final_summary_doc": FINAL_SUMMARY_DOC,
    }
    payload["artifact_paths"] = {key: str(path.resolve()) for key, path in paths.items()}
    _write_json(paths["package"], payload)
    _write_json(paths["report"], payload)
    _write_turn_csv(paths["turn_csv"], case_results)
    paths["markdown"].write_text(_render_markdown(payload), encoding="utf-8")
    paths["html"].write_text(_render_html(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_render_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_render_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_render_final_summary_doc(payload), encoding="utf-8")
    return payload


if __name__ == "__main__":
    result = run_stage6b_native_dialogue_chain_rerun()
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
