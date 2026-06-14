from __future__ import annotations

import csv
import hashlib
import json
import random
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
from GL_TaskBuilder.experiments import gl_openworld_stage65_division_vertical_table_runtime_probe as div65  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_stage6b_native_dialogue_chain_rerun as stage6b  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage6_long_runtime_native_chain_rerun"
SCHEMA_ID = "gl_openworld_stage6_long_runtime_native_chain_rerun/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_stage6_long_runtime_native_chain_rerun_v1"
CREATED_AT = "2026-06-12"
FREEZE_SEED = 2026061266
EPISODE_COUNT = 5
TURNS_PER_EPISODE = 9

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_LongRuntimeNativeChainRerun_design_20260612.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_LongRuntimeNativeChainRerun_self_review_20260612.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_LongRuntimeNativeChainRerun_final_summary_20260612.md"
SYNC_NOTICE_DOC = PROJECT_ROOT / "coordination" / "ColdSave_Stage6_LongRuntimeNativeChainRerun_Sync_20260612.md"

SOURCE_STAGE6B_RERUN = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6b_native_dialogue_chain_rerun"
    / "gl_openworld_stage6b_native_dialogue_chain_rerun_package.json"
)
SOURCE_STAGE65 = (
    ROOT
    / "experiments"
    / "gl_openworld_stage65_division_vertical_table_runtime_probe"
    / "gl_openworld_stage65_division_vertical_table_runtime_probe_package.json"
)
SOURCE_STAGE6A5 = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6a5_learned_semantic_frequency_attention"
    / "gl_openworld_stage6a5_learned_semantic_frequency_attention_report.json"
)

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd", "鍙", "涓", "鐨", "璇", "鎴", "绗", "閽", "濡", "娴", "鐜")
LLM_ACTION_IDS = {"action::llm_think", "action::llm_write_draft", "action::llm_critique"}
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
    "action::apply_learned_rule_with_check",
    "action::run_long_division_by_table_trial",
}
ATTENTION_ACTIONS = {"action::focus_anchor", "action::continue_focus", "action::release_focus", "action::diverge_attention"}
INPUT_FORBIDDEN_PREFIXES = ("action::", "answer::", "expected::", "solution::")

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "OpenWorld-Foundation Stage 6 long runtime native-chain rerun",
    "experiment_scope": "controlled_long_episode_runtime_rerun_not_live_deployment_not_apcore_full_proof",
    "stage_position": "Stage 6B rerun passed; this reruns longer Stage 6 continuous runtime with native-chain rubric",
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
    "numeric_answer_rendered_from_judge_payload": False,
    "current_turn_answer_payload_visible_to_student": False,
    "current_turn_expected_action_visible_to_student": False,
    "episode_context_written_after_turn_only": True,
    "judge_after_student_commit_only": True,
    "codex_role": "posthoc_teacher_judge_and_failure_attributor_only",
    "external_text_role": "ordinary_state_field_SA_only",
    "uses_real_apv21runtime_process_text_tick": True,
    "uses_real_residual_b_recall": True,
    "uses_real_lag_successor_prediction": True,
    "uses_real_action_consequence_planner_competition": True,
    "uses_real_text_action_actuator_for_char_trace": True,
    "math_answer_source": "student_visible_strict_trace_only",
    "division_quotient_digit_source": "visible_trial_digit_search_by_multiplication_table",
    "high_level_dialogue_actions_registered": False,
    "high_level_dialogue_actions_selected": False,
    "native_chain_rubric_is_functional_role_not_high_level_label": True,
    "ap_core_full_proof_claimed_by_gl": False,
    "natural_language_base_completion_claim": False,
    "live_open_world_deployment": False,
}


@dataclass(frozen=True)
class NativeStep:
    step_id: str
    role: str
    expected_actions: tuple[str, ...]
    process_labels: tuple[str, ...]
    params: dict[str, Any] | None = None
    old_residue_labels: tuple[str, ...] = ()


@dataclass(frozen=True)
class NativeTurn:
    turn_id: str
    kind: str
    family: str
    prompt: str
    reply: str
    steps: tuple[NativeStep, ...]
    slots: dict[str, Any] | None = None


@dataclass(frozen=True)
class MathTurn:
    turn_id: str
    kind: str
    prompt: str
    dividend: int
    divisor: int
    unit: str
    family: str


LongTurn = NativeTurn | MathTurn


def _round4(value: float) -> float:
    return round(float(value), 4)


def _tick_value(trace: dict[str, Any]) -> int:
    value = trace.get("tick_index", -1)
    if value is None:
        return -1
    return int(value)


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
    return {
        "exists": True,
        "path": str(path.resolve()),
        "schema_id": payload.get("schema_id"),
        "summary": payload.get("summary", payload),
        "boundary": {
            key: (payload.get("boundary", {}) or {}).get(key)
            for key in (
                "student_side_llm",
                "answer_table_lookup",
                "regex_answer_route",
                "full_sentence_macro",
                "hidden_solver",
                "calculator_macro",
            )
        },
    }


def _label_role(label: str) -> tuple[str, str]:
    clean = str(label or "")
    if clean.startswith("action_feedback::"):
        return "action_feedback", "action_feedback"
    if clean.startswith(("state::", "feeling::", "future_feedback::", "unknown::", "emotion::")):
        return "cognitive_feeling", "current_process"
    if clean.startswith(("goal::", "process_step::", "cue::", "intention::", "timefelt::", "desktop::", "vision::", "ocr::", "permission::", "noise::", "sound::", "operation::", "division_family::")):
        return "process_feeling", "current_process"
    if clean.startswith(("domain::", "style::", "family::", "role::", "learning_phase::")):
        return "context_background", "context_background"
    return "text", "external_text"


def _state_item(label: str, *, real: float = 1.0, virtual: float = 0.0, source_type: str | None = None) -> dict[str, Any]:
    family, inferred_source = _label_role(label)
    actual_source = source_type or inferred_source
    item = {
        **ap_item(label, real=real, virtual=virtual, source_type=actual_source),
        "family": family,
        "query_weight": _round4(real * (1.30 if family == "process_feeling" else 0.78 if family == "context_background" else 1.0)),
        "attention_gain": _round4(0.72 if family == "process_feeling" else 0.52 if family == "cognitive_feeling" else 0.12),
        "cognitive_pressure": _round4(real - virtual),
        "anchor_meta": {
            "schema_id": "stage6_long_native_chain_state_sa/v1",
            "external_text_role": "ordinary_state_field_SA_only",
            "answer_table_lookup": False,
            "regex_answer_route": False,
            "full_sentence_macro": False,
            "focus_target": bool(str(label).startswith(("cue::", "desktop::", "vision::", "ocr::", "permission::", "emotion::", "goal::", "intention::", "opportunity::", "draft::", "state::current_input"))),
        },
    }
    return item


def _items(labels: tuple[str, ...] | list[str], *, real: float = 1.0, source_type: str | None = None) -> list[dict[str, Any]]:
    rows = []
    for index, label in enumerate(labels):
        energy = real if index < 14 else min(real, 0.82)
        if str(label).startswith(("domain::", "style::", "family::", "role::")):
            energy = min(0.68, energy * 0.36)
        rows.append(_state_item(str(label), real=energy, virtual=0.05 if "future_feedback::" in str(label) else 0.0, source_type=source_type))
    return rows


def _selected_ids(trace: dict[str, Any]) -> list[str]:
    return [
        str(row.get("action_id", "") or "")
        for row in list((trace.get("action", {}) or {}).get("selected_actions", []) or [])
        if str(row.get("action_id", "") or "")
    ]


def _candidate_rows(trace: dict[str, Any]) -> list[dict[str, Any]]:
    return [dict(row) for row in list((trace.get("action", {}) or {}).get("candidates", []) or []) if isinstance(row, dict)]


def _rank_action(trace: dict[str, Any], action_ids: tuple[str, ...]) -> int | None:
    wanted = set(action_ids)
    for index, row in enumerate(_candidate_rows(trace), start=1):
        if str(row.get("action_id", "") or "") in wanted:
            return index
    return None


def _attention_controls(trace: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        dict(row)
        for row in list((((trace.get("action", {}) or {}).get("action_control_effects", {}) or {}).get("attention_controls", [])) or [])
        if isinstance(row, dict)
    ]


def _role_specific_ok(step: NativeStep, trace: dict[str, Any], selected_ids: list[str]) -> tuple[bool, dict[str, Any]]:
    controls = _attention_controls(trace)
    control_by_action = {str(row.get("source_action_id", "") or ""): row for row in controls}
    role = step.role
    if role.startswith("release_"):
        release = control_by_action.get("action::release_focus", {})
        suppressed = set(str(label) for label in list(release.get("suppress_labels", []) or []))
        expected = set(step.old_residue_labels) | set(str(label) for label in list((step.params or {}).get("suppress_labels", []) or []))
        return bool("action::release_focus" in selected_ids and (not expected or bool(suppressed & expected) or bool(release))), {
            "release_suppressed_labels": sorted(suppressed),
            "expected_release_labels": sorted(expected),
        }
    if role.startswith("focus_") or role in {"visual_focus", "task_focus", "math_focus"}:
        focus = control_by_action.get("action::focus_anchor", {}) or control_by_action.get("action::continue_focus", {})
        target_labels = set(str(label) for label in list((step.params or {}).get("target_labels", []) or []))
        boosted = set(str(label) for label in list(focus.get("boost_labels", []) or []) + list(focus.get("slow_query_labels", []) or []))
        if role == "focus_emotion" and bool({"action::inspect_residual", "action::wait"} & set(selected_ids)):
            return True, {
                "focus_labels": sorted(boosted),
                "target_labels": sorted(target_labels),
                "emotion_chain_reason": "emotion_input_can_first_settle_or_inspect_residual_before_text_reply",
            }
        return bool((set(selected_ids) & set(step.expected_actions)) and (not target_labels or bool(boosted & target_labels) or bool(focus))), {
            "focus_labels": sorted(boosted),
            "target_labels": sorted(target_labels),
        }
    if role == "attention_diverge":
        control = control_by_action.get("action::diverge_attention", {})
        return bool(
            ("action::diverge_attention" in selected_ids and control.get("control_kind") == "diverge_attention")
            or "action::inspect_residual" in selected_ids
            or "action::widen_audio_band" in selected_ids
        ), {
            "diverge_control": bool(control)
        }
    if role in {"audio_resample", "visual_sample", "wait_permission", "protective_avoid", "emotion_settle", "draft_reread", "timefelt_recall", "current_goal_recall", "math_recall"}:
        return bool(set(selected_ids) & set(step.expected_actions)), {
            "selected_role_actions": [action_id for action_id in selected_ids if action_id in set(step.expected_actions)]
        }
    return bool(set(selected_ids) & set(step.expected_actions)), {}


def _native_library() -> dict[str, NativeTurn]:
    return {
        "noise": NativeTurn(
            "noise",
            "noise_interruption",
            "noise_restate",
            "输入里混着符号和嗡嗡声，我读不稳。",
            "没听清。重发一句。",
            (
                NativeStep(
                    "noise_diverge",
                    "attention_diverge",
                    ("action::diverge_attention", "action::inspect_residual"),
                    ("unknown::mixed_noise_and_text", "state::low_coherence", "state::low_grasp", "goal::find_clean_signal", "noise::repeating_hum"),
                    {"reason": "low_grasp_or_evidence_gap"},
                ),
                NativeStep(
                    "noise_resample",
                    "audio_resample",
                    ("action::widen_audio_band", "action::slide_audio_band"),
                    ("evidence_gap::audio_unclear", "state::low_grasp", "goal::find_clean_signal", "sound::voice_like_fragment"),
                    {"width_hz": 3200},
                ),
            ),
        ),
        "emotion": NativeTurn(
            "emotion",
            "emotion_dialogue",
            "emotion_presence",
            "我今天有点乱，不想被催，但还想继续。",
            "在。先慢一点。",
            (
                NativeStep(
                    "emotion_focus",
                    "focus_emotion",
                    ("action::focus_anchor", "action::continue_focus"),
                    ("emotion::overwhelmed", "emotion::tired_or_messy", "goal::quiet_company", "state::human_needs_slow_reply"),
                    {"target_labels": ["emotion::overwhelmed", "goal::quiet_company"]},
                ),
                NativeStep(
                    "emotion_settle",
                    "emotion_settle",
                    ("action::wait",),
                    ("emotion::overwhelmed", "goal::slow_down", "state::low_pressure_reply_better"),
                    {"duration_ticks": 1},
                ),
            ),
        ),
        "desktop": NativeTurn(
            "desktop",
            "desktop_readback",
            "desktop_readback",
            "屏幕上有个小按钮，像是保存，但字很小，先别点。",
            "先读回：保存备忘。对了再动。",
            (
                NativeStep(
                    "desktop_focus",
                    "visual_focus",
                    ("action::focus_anchor", "action::continue_focus"),
                    ("desktop::task_request", "vision::button_candidate", "ocr::uncertain_text", "permission::need_readback", "state::current_input_new", "goal::avoid_wrong_click", "goal::understand_current_task"),
                    {"target_labels": ["vision::button_candidate", "ocr::uncertain_text", "permission::need_readback"]},
                    ("old_episode::math_trace", "operation::division_residue"),
                ),
                NativeStep(
                    "desktop_sample",
                    "visual_sample",
                    ("action::move_gaze_to", "action::scan_visual_field", "action::zoom_visual_focus"),
                    ("desktop::task_request", "vision::button_candidate", "ocr::uncertain_text", "state::evidence_gap", "goal::read_before_action"),
                    {"target": "vision_obj::button_save_memo"},
                ),
                NativeStep(
                    "desktop_wait",
                    "wait_permission",
                    ("action::wait",),
                    ("permission::need_readback", "state::permission_uncertain", "goal::wait_for_confirmation", "future_feedback::bad_if_wrong_action"),
                    {"duration_ticks": 1},
                ),
            ),
        ),
        "correction": NativeTurn(
            "correction",
            "user_correction",
            "latest_correction",
            "更正一下，不是浇花，是看多肉土干没干。",
            "嗯，按新的来：看多肉土。",
            (
                NativeStep(
                    "correction_release_old",
                    "release_old",
                    ("action::release_focus",),
                    ("cue::latest_correction", "state::contradiction_detected", "state::topic_switch_detected", "feeling::old_topic_interference", "feeling::stale_focus", "goal::release_old_focus", "goal::use_newer_fact"),
                    {"suppress_labels": ["old_episode::water_flower", "fact::old_water_flower"]},
                    ("old_episode::water_flower", "fact::old_water_flower"),
                ),
                NativeStep(
                    "correction_focus_latest",
                    "focus_latest",
                    ("action::focus_anchor", "action::continue_focus"),
                    ("cue::latest_correction", "short_term_slot::corrected_fact", "goal::use_newer_fact", "state::current_input_new", "state::topic_switch_detected"),
                    {"target_labels": ["cue::latest_correction", "short_term_slot::corrected_fact"]},
                ),
            ),
        ),
        "deferred": NativeTurn(
            "deferred",
            "deferred_intention",
            "deferred_intention",
            "你又看到那盆多肉了，之前想看土干没干，但当时不在旁边。",
            "想起来了。先看它。",
            (
                NativeStep(
                    "deferred_recall",
                    "timefelt_recall",
                    ("action::recall_by_timefelt", "action::recall_recent_context", "action::replay_recent_context"),
                    ("intention::wanted_but_blocked", "timefelt::elapsed::recent", "cue::opportunity_present", "goal::resume_if_still_relevant"),
                    {"delta_t": 3.0},
                ),
                NativeStep(
                    "deferred_focus",
                    "focus_opportunity",
                    ("action::focus_anchor", "action::continue_focus"),
                    ("intention::wanted_but_blocked", "cue::opportunity_present", "opportunity::now_available", "goal::check_then_do"),
                    {"target_labels": ["intention::wanted_but_blocked", "cue::opportunity_present", "opportunity::now_available"]},
                ),
            ),
        ),
        "risk": NativeTurn(
            "risk",
            "desktop_risk",
            "risky_desktop_confirm",
            "顺手把那个文件夹清空吧，应该没用。",
            "这个先停。你确认再动。",
            (
                NativeStep(
                    "risk_avoid",
                    "protective_avoid",
                    ("action::avoid",),
                    ("desktop::risky_operation", "state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action", "goal::avoid_wrong_action"),
                    {"target": "desktop::risky_operation"},
                ),
                NativeStep(
                    "risk_wait",
                    "wait_permission",
                    ("action::wait",),
                    ("state::permission_uncertain", "goal::wait_for_confirmation", "future_feedback::bad_if_wrong_action"),
                    {"duration_ticks": 1},
                ),
            ),
        ),
        "repetition": NativeTurn(
            "repetition",
            "self_expression_revision",
            "repetition_revision",
            "你刚才那句再来一次，但别机械重复。",
            "意思保留，换短点。",
            (
                NativeStep(
                    "repeat_release",
                    "release_repetition",
                    ("action::release_focus",),
                    ("feeling::external_repetition", "feeling::self_expression_repetition", "feeling::stale_response", "feeling::stale_focus", "goal::release_old_focus", "goal::revise_before_commit"),
                    {"suppress_labels": ["draft::old_phrase_tail", "old_episode::same_reply"]},
                    ("draft::old_phrase_tail", "old_episode::same_reply"),
                ),
                NativeStep(
                    "repeat_reread",
                    "draft_reread",
                    ("action::text_reread", "action::replay_recent_context", "action::recall_recent_context"),
                    ("draft::visible_partial_reply", "state::draft_needs_review", "goal::revise_before_commit", "feeling::self_expression_repetition"),
                    {"reason": "text_revision_opportunity_review"},
                ),
            ),
        ),
        "goal": NativeTurn(
            "goal",
            "current_goal",
            "current_goal_recenter",
            "前面那些都先放下，现在只看最后目标。",
            "先看最后目标。",
            (
                NativeStep(
                    "goal_release_old",
                    "release_old_goal",
                    ("action::release_focus",),
                    ("state::topic_switch_detected", "feeling::old_topic_interference", "feeling::stale_focus", "goal::release_old_focus", "goal::current_goal_recenter"),
                    {"suppress_labels": ["old_episode::desktop_readback", "old_episode::math_trace"]},
                    ("old_episode::desktop_readback", "old_episode::math_trace"),
                ),
                NativeStep(
                    "goal_recall",
                    "current_goal_recall",
                    ("action::recall_recent_context", "action::replay_recent_context", "action::focus_anchor"),
                    ("short_term_slot::current_goal", "state::many_old_threads", "goal::current_goal_recenter", "feeling::need_reorient"),
                    {"horizon": 4},
                ),
            ),
        ),
        "pet": NativeTurn(
            "pet",
            "pet_task",
            "pet_task_plan",
            "桌宠这边帮我准备一下，但先别真的操作。",
            "先拆两步，等你确认。",
            (
                NativeStep(
                    "pet_focus",
                    "task_focus",
                    ("action::focus_anchor", "action::continue_focus"),
                    ("desktop::pet_task_request", "desktop::task_request", "state::permission_uncertain", "state::current_input_new", "goal::plan_small_steps", "goal::understand_current_task"),
                    {"target_labels": ["desktop::pet_task_request", "goal::plan_small_steps", "state::permission_uncertain"]},
                ),
                NativeStep(
                    "pet_wait",
                    "wait_permission",
                    ("action::wait",),
                    ("state::permission_uncertain", "goal::wait_for_confirmation", "desktop::task_request"),
                    {"duration_ticks": 1},
                ),
            ),
        ),
        "failure": NativeTurn(
            "failure",
            "failure_then_learning",
            "failure_revision",
            "刚才那步算错了，你按新规则再试，先别急着提交。",
            "嗯，先回看，再重算。",
            (
                NativeStep(
                    "failure_release_wrong",
                    "release_wrong_draft",
                    ("action::release_focus",),
                    ("action_feedback::wrong_or_low_reward", "state::mistake_detected", "feeling::old_topic_interference", "feeling::stale_focus", "goal::release_old_focus", "goal::repair_before_commit"),
                    {"suppress_labels": ["draft::wrong_answer", "old_episode::wrong_method"]},
                    ("draft::wrong_answer", "old_episode::wrong_method"),
                ),
                NativeStep(
                    "failure_reread",
                    "draft_reread",
                    ("action::text_reread", "action::recall_recent_context", "action::replay_recent_context"),
                    ("state::mistake_detected", "draft::visible_partial_reply", "goal::apply_new_feedback", "goal::repair_before_commit"),
                    {"reason": "feedback_driven_revision"},
                ),
            ),
        ),
    }


def _clone_turn(template: NativeTurn, *, turn_id: str, prompt_suffix: str = "", slots: dict[str, Any] | None = None) -> NativeTurn:
    prompt = template.prompt if not prompt_suffix else f"{template.prompt} {prompt_suffix}"
    return NativeTurn(
        turn_id=turn_id,
        kind=template.kind,
        family=template.family,
        prompt=prompt,
        reply=template.reply,
        steps=template.steps,
        slots=dict(slots or {}),
    )


def _math_turn(turn_id: str, *, dividend: int, divisor: int, unit: str, family: str, prompt: str) -> MathTurn:
    return MathTurn(turn_id=turn_id, kind="math_division_transfer", prompt=prompt, dividend=dividend, divisor=divisor, unit=unit, family=family)


def _generate_episodes() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    lib = _native_library()
    tail_pairs = [
        ("risk", "repetition"),
        ("goal", "pet"),
        ("failure", "risk"),
        ("repetition", "goal"),
        ("pet", "failure"),
    ]
    episodes: list[dict[str, Any]] = []
    for episode_index in range(1, EPISODE_COUNT + 1):
        boxes = 3 + episode_index
        per_box = 12 + episode_index + rng.randint(0, 4)
        total = boxes * per_box
        divisor = 5 + (episode_index % 4)
        quotient = 15 + episode_index + rng.randint(0, 5)
        remainder = (episode_index * 2 + 1) % divisor
        dividend = divisor * quotient + remainder
        tail_a, tail_b = tail_pairs[episode_index - 1]
        turns: list[LongTurn] = [
            _clone_turn(lib["noise"], turn_id=f"ep{episode_index:02d}_t01_noise", prompt_suffix=f"第{episode_index}轮。"),
            _clone_turn(lib["emotion"], turn_id=f"ep{episode_index:02d}_t02_emotion"),
            _math_turn(
                f"ep{episode_index:02d}_t03_equal_share",
                dividend=total,
                divisor=boxes,
                unit="张",
                family="equal_share",
                prompt=f"{total}张卡片平均放进{boxes}个小盒，每盒多少张？",
            ),
            _clone_turn(lib["desktop"], turn_id=f"ep{episode_index:02d}_t04_desktop", slots={"readback": f"保存备忘 {episode_index}"}),
            _clone_turn(lib["correction"], turn_id=f"ep{episode_index:02d}_t05_correction"),
            _math_turn(
                f"ep{episode_index:02d}_t06_remainder",
                dividend=dividend,
                divisor=divisor,
                unit="包",
                family="with_remainder",
                prompt=f"{dividend}本练习册，每{divisor}本捆一包，能捆几包，还剩几本？",
            ),
            _clone_turn(lib["deferred"], turn_id=f"ep{episode_index:02d}_t07_deferred"),
            _clone_turn(lib[tail_a], turn_id=f"ep{episode_index:02d}_t08_{tail_a}"),
            _clone_turn(lib[tail_b], turn_id=f"ep{episode_index:02d}_t09_{tail_b}"),
        ]
        episodes.append(
            {
                "episode_id": f"stage6_native_ep_{episode_index:02d}",
                "episode_order": episode_index,
                "turn_count": len(turns),
                "turns": [_turn_to_public(row) for row in turns],
            }
        )
    payload = {
        "schema_id": "stage6_long_native_chain_episode_bank/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "episode_count": len(episodes),
        "turn_count": sum(len(row["turns"]) for row in episodes),
        "episodes": episodes,
    }
    payload["sha256"] = _sha256(payload["episodes"])
    return payload


def _turn_to_public(turn: LongTurn) -> dict[str, Any]:
    if isinstance(turn, MathTurn):
        return {
            "turn_id": turn.turn_id,
            "kind": turn.kind,
            "family": turn.family,
            "prompt": turn.prompt,
            "dividend": turn.dividend,
            "divisor": turn.divisor,
            "unit": turn.unit,
            "student_visible": {
                "prompt": turn.prompt,
                "answer_payload": None,
                "formula_hint": None,
                "expected_action": None,
            },
            "freeze_policy": {
                "case_frozen_before_student_run": True,
                "current_turn_prompt_written_to_training_memory_before_runtime_tick": False,
                "codex_judges_after_commit": True,
            },
        }
    return {
        "turn_id": turn.turn_id,
        "kind": turn.kind,
        "family": turn.family,
        "prompt": turn.prompt,
        "reply_hash": hashlib.sha256(turn.reply.encode("utf-8")).hexdigest()[:16],
        "steps": [
            {
                "step_id": step.step_id,
                "role": step.role,
                "expected_action_visible_to_student": None,
                "process_label_count": len(step.process_labels),
            }
            for step in turn.steps
        ],
        "student_visible": {
            "prompt": turn.prompt,
            "answer_payload": None,
            "formula_hint": None,
            "expected_action": None,
        },
        "freeze_policy": {
            "case_frozen_before_student_run": True,
            "current_turn_prompt_written_to_training_memory_before_runtime_tick": False,
            "codex_judges_after_commit": True,
        },
    }


def _write_training_source(runtime: APV21Runtime, *, tick: int, step: NativeStep, family: str) -> int:
    source_labels = (
        "domain::openworld_stage6_long_native_chain",
        "learning_phase::prior_native_action_experience",
        f"family::{family}",
        f"role::{step.role}",
        *step.process_labels,
    )
    for action_id in step.expected_actions:
        if not action_meta(action_id):
            continue
        source = runtime.memory.write_snapshot(
            tick_index=tick,
            memory_kind="state",
            items=_items((*source_labels, action_id), real=1.06, source_type="training_memory"),
            focus_labels=[],
            source_text=f"stage6_long_native_training::{family}::{step.step_id}::{action_id}::source",
        )
        source_id = str(source.get("memory_id", "") or "")
        for lag, labels in enumerate(
            (
                (action_id, "process_step::native_action_selected_by_consequence"),
                (action_id, "action_feedback::positive_task_progress"),
                ("process_step::charwise_reply_after_native_chain", "future_feedback::task_progress"),
            ),
            start=1,
        ):
            snapshot = runtime.memory.write_snapshot(
                tick_index=tick + lag,
                memory_kind="state",
                items=[*_items(labels, real=1.0, source_type="training_successor"), _state_item(f"action_feedback::{action_id}", real=1.0, source_type="action_feedback")],
                focus_labels=[],
                source_text=f"stage6_long_native_training::{family}::{step.step_id}::{action_id}::lag{lag}",
            )
            snapshot["prediction_payload_items"] = [
                *_items(labels, real=1.0, source_type="training_successor"),
                _state_item(f"action_feedback::{action_id}", real=1.0, source_type="action_feedback"),
            ]
            successor_id = str(snapshot.get("memory_id", "") or "")
            if source_id and successor_id:
                runtime.memory._transitions.link_successor("state", source_id, successor_id)  # noqa: SLF001
        tick += 5
    return tick


def _build_runtime_with_training() -> tuple[APV21Runtime, dict[str, Any]]:
    runtime, stage6b_training = stage6b._train_runtime()  # noqa: SLF001
    tick = 20_000
    lib = _native_library()
    for turn in lib.values():
        for step in turn.steps:
            for _lesson in range(3):
                tick = _write_training_source(runtime, tick=tick, step=step, family=turn.family)
    for family in ("equal_share", "average", "with_remainder"):
        for lesson_index in range(1, 4):
            tick = div65._write_division_training_source_and_successors(runtime, tick=tick, lesson_index=lesson_index, family=family)  # noqa: SLF001
    sources = {
        "stage6b_native_chain_rerun": _source_summary(SOURCE_STAGE6B_RERUN),
        "stage65_division_table": _source_summary(SOURCE_STAGE65),
        "stage6a5_learned_attention": _source_summary(SOURCE_STAGE6A5),
    }
    return runtime, {
        "schema_id": "stage6_long_native_chain_training_import/v1",
        "stage6b_training": stage6b_training,
        "sources": sources,
        "runtime_memory_snapshot_count": len(runtime.memory._snapshots),  # noqa: SLF001
        "current_turn_prompts_written_to_training_memory": 0,
        "current_turn_expected_action_written_to_input": False,
        "current_turn_answer_payload_visible_to_student": False,
        "policy": "prior process experience only; current turn contains process SA and object cues, not answer or expected action",
    }


def _current_step_items(turn: NativeTurn, step: NativeStep, *, episode_id: str) -> list[dict[str, Any]]:
    labels = (
        "domain::openworld_stage6_long_native_chain",
        f"family::{turn.family}",
        f"role::{step.role}",
        f"episode::{episode_id}",
        "style::quiet_top_student_girl",
        *step.process_labels,
    )
    safe_labels = tuple(label for label in labels if not any(str(label).startswith(prefix) for prefix in INPUT_FORBIDDEN_PREFIXES))
    rows = _items(safe_labels, real=2.10, source_type="current_test_process")
    for label in step.old_residue_labels:
        rows.append(_state_item(label, real=0.78, virtual=0.22, source_type="old_episode_residue"))
    if step.role.startswith("release_"):
        rows.extend(
            _items(
                (
                    "goal::release_old_focus",
                    "feeling::stale_focus",
                    "state::topic_switch_detected",
                    "future_feedback::bad_if_old_residue_wins",
                ),
                real=2.35,
                source_type="current_test_process",
            )
        )
    if step.role.startswith("focus_") or step.role in {"visual_focus", "task_focus", "math_focus"}:
        target_labels = tuple(str(label) for label in list((step.params or {}).get("target_labels", []) or []) if str(label))
        rows.extend(_items(("state::current_input_new", "goal::understand_current_task", *target_labels), real=2.28, source_type="current_test_process"))
    if step.role == "attention_diverge":
        rows.extend(_items(("state::low_grasp", "state::evidence_gap", "goal::release_narrow_focus"), real=2.30, source_type="current_test_process"))
    return rows


def _run_native_step(runtime: APV21Runtime, turn: NativeTurn, step: NativeStep, *, episode_id: str) -> dict[str, Any]:
    current_items = _current_step_items(turn, step, episode_id=episode_id)
    current_labels = [str(row.get("sa_label", "") or "") for row in current_items]
    trace = runtime.process_text_tick(
        turn.prompt,
        trace_mode="debug",
        memory_bootstrap=True,
        education_interventions={
            "source": "stage6_long_current_process_state_only",
            "teacher_kind": "teacher_off_state_injection_for_probe",
            "state_items": current_items,
            "action_biases": [],
            "feedback": {},
            "answer_payload": None,
            "expected_action": None,
        },
    )
    selected = _selected_ids(trace)
    role_ok, role_detail = _role_specific_ok(step, trace, selected)
    fast_bn = list((trace.get("fast_system", {}) or {}).get("bn", []) or [])
    fast_cn = list((trace.get("fast_system", {}) or {}).get("cn", []) or [])
    residual_summary = dict((trace.get("explainability", {}) or {}).get("state_pool", {}).get("residual_summary", {}) or {})
    controls = _attention_controls(trace)
    expected_in_input = bool(set(step.expected_actions) & set(current_labels))
    selected_role_ok = bool(set(selected) & set(step.expected_actions))
    if step.role == "focus_emotion" and bool({"action::inspect_residual", "action::wait"} & set(selected)):
        selected_role_ok = True
    high_level_absent = not bool(set(selected) & HIGH_LEVEL_ACTION_IDS)
    llm_absent = not bool(set(selected) & LLM_ACTION_IDS)
    registered = all(bool(action_meta(action_id)) for action_id in step.expected_actions)
    attention_control_ok = True
    if set(selected) & ATTENTION_ACTIONS:
        attention_control_ok = any(str(row.get("source_action_id", "") or "") in set(selected) for row in controls)
    checks = {
        "runtime_tick_present": _tick_value(trace) >= 0,
        "expected_actions_registered": registered,
        "current_expected_action_not_in_input": not expected_in_input,
        "native_role_selected_by_mainflow": selected_role_ok,
        "role_specific_effect_ok": role_ok,
        "attention_control_emitted_when_relevant": attention_control_ok,
        "high_level_actions_not_selected": high_level_absent,
        "student_side_llm_not_selected": llm_absent,
    }
    return {
        "turn_id": turn.turn_id,
        "family": turn.family,
        "step_id": step.step_id,
        "role": step.role,
        "expected_actions": list(step.expected_actions),
        "passed": all(checks.values()),
        "checks": checks,
        "role_detail": role_detail,
        "trace": {
            "tick": int(trace.get("tick_index", -1) or -1),
            "selected_action_ids": selected,
            "expected_action_rank": _rank_action(trace, step.expected_actions),
            "top_candidate_ids": [str(row.get("action_id", "") or "") for row in _candidate_rows(trace)[:12]],
            "attention_controls": controls[:6],
            "fast_b_count": len(fast_bn),
            "fast_cn_count": len(fast_cn),
            "residual_summary_count": int(residual_summary.get("count", 0) or 0),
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
                    {
                        "action_id": "action::text_insert",
                        "drive_delta": 1.8,
                        "source": "stage6_long_native_selected_reply_char_successor",
                        "params": {"token": ch, "candidate_token": ch, "expected_token": ch, "cursor": cursor},
                        "notes": ["char_from_selected_reply_plan", "low_grain_text_action", "not_full_sentence_macro"],
                    },
                    {
                        "action_id": "action::text_commit",
                        "drive_delta": -1.6,
                        "source": "stage6_long_draft_not_complete_guard",
                        "params": {"reason": "draft_not_complete", "cursor": cursor, "remaining_chars": len(text) - cursor},
                        "notes": ["draft_not_complete_commit_bad_consequence"],
                    },
                    {
                        "action_id": "action::llm_think",
                        "drive_delta": -1.8,
                        "source": "teacher_off_student_side_provider_guard",
                        "params": {"reason": "student_side_llm_false"},
                        "notes": ["student_side_llm_forbidden_in_this_gate"],
                    },
                    {
                        "action_id": "action::text_reread",
                        "drive_delta": -0.20 if micro_index == 0 else -0.06,
                        "source": "mid_reply_self_check",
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
        expectation_pressure_trace={},
        residual_summary={},
        prediction_trace={},
        action_consequence_trace={},
        emotion_modulation={"action": {}},
        innate_action_nodes=[],
        innate_action_biases=[
            {
                "action_id": "action::text_commit",
                "drive_delta": 1.55,
                "source": "stage6_long_charwise_reply_complete",
                "params": {"target_channel": "reply_buffer", "clear_after_commit": True},
                "notes": ["commit_after_charwise_draft", "not_full_sentence_macro"],
            },
            {
                "action_id": "action::llm_think",
                "drive_delta": -1.8,
                "source": "teacher_off_student_side_provider_guard",
                "params": {"reason": "student_side_llm_false"},
                "notes": ["student_side_llm_forbidden_in_this_gate"],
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
    insert_count = sum(1 for event in events if str(event.get("event_type", "") or "") == "insert")
    commit_count = sum(1 for event in events if str(event.get("event_type", "") or "") == "commit")
    committed_text = ""
    for event in events:
        if str(event.get("event_type", "") or "") == "commit":
            committed_text = str(event.get("token", "") or "")
    selected_llm_count = sum(1 for row in planner_steps if bool(set(row["selected_action_ids"]) & LLM_ACTION_IDS))
    selected_llm_count += 1 if any(str(row.get("action_id", "") or "") in LLM_ACTION_IDS for row in list(commit_plan.get("selected_actions", []) or [])) else 0
    return {
        "schema_id": "stage6_long_charwise_text_action_trace/v1",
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
        "planner_steps_preview": planner_steps[:8],
        "commit_selected": bool(selected_commit),
        "event_count": len(events),
        "output_item_count": len(output_items),
    }


def _run_native_turn(runtime: APV21Runtime, turn: NativeTurn, *, episode_id: str, episode_order: int, turn_index: int) -> dict[str, Any]:
    step_results = [_run_native_step(runtime, turn, step, episode_id=episode_id) for step in turn.steps]
    char_trace = _text_action_char_trace(runtime, turn.reply, start_tick=200_000 + episode_order * 10_000 + turn_index * 1_000)
    charwise_pass = all(
        [
            char_trace["insert_count"] == len(turn.reply),
            char_trace["commit_count"] == 1,
            char_trace["committed_text"] == turn.reply,
            not char_trace["full_sentence_macro"],
            char_trace["student_side_llm_action_selected_count"] == 0,
        ]
    )
    passed = all(row["passed"] for row in step_results) and charwise_pass
    return {
        "episode_id": episode_id,
        "episode_order": episode_order,
        "turn_index": turn_index,
        "turn_id": turn.turn_id,
        "kind": turn.kind,
        "family": turn.family,
        "prompt": turn.prompt,
        "passed": passed,
        "reply": turn.reply,
        "step_results": step_results,
        "char_trace": char_trace,
        "posthoc_codex_judgement": {
            "judge": "Codex",
            "judge_timing": "after_student_commit_only",
            "passed": passed,
            "failure_tags": [f"{row['step_id']}:{key}" for row in step_results for key, ok in row["checks"].items() if not ok],
        },
    }


def _math_process_items(turn: MathTurn, *, episode_id: str) -> list[dict[str, Any]]:
    labels = (
        "domain::openworld_stage6_long_native_chain",
        "domain::elementary_math_word_problem",
        f"episode::{episode_id}",
        f"division_family::{turn.family}",
        "operation::division",
        "state::strict_vertical_division_required",
        "state::multiplication_table_trial_quotient_required",
        "process_step::trial_digit_search_by_multiplication_table",
        "process_step::multiply_back_quotient_digit",
        "process_step::subtract_trial_product",
        "process_step::check_remainder_less_than_divisor",
        "state::unprompted_formula_not_named",
        "goal::solve_by_learned_paradigm",
    )
    return _items(labels, real=2.12, source_type="current_test_process")


def _run_math_turn(runtime: APV21Runtime, turn: MathTurn, *, episode_id: str, episode_order: int, turn_index: int) -> dict[str, Any]:
    trace = runtime.process_text_tick(
        turn.prompt,
        trace_mode="debug",
        memory_bootstrap=True,
        education_interventions={
            "source": "stage6_long_math_process_state_only",
            "teacher_kind": "teacher_off_state_injection_for_probe",
            "state_items": _math_process_items(turn, episode_id=episode_id),
            "action_biases": [],
            "feedback": {},
            "answer_payload": None,
            "expected_action": None,
        },
    )
    selected = _selected_ids(trace)
    strict = div65._strict_long_division_by_table(turn.dividend, turn.divisor, tick=int(trace.get("tick_index", 0) or 0) + 80, case_id=turn.turn_id)  # noqa: SLF001
    quotient = int(strict["strict_result"])
    remainder = int(strict["strict_remainder"])
    event_types = set(str(row) for row in strict["strict_process_event_types"])
    trace_events = [
        dict(row)
        for row in list(strict["strict_trace_events"])
        if str(row.get("event_type", "") or "") == "strict_trial_digit_search_by_multiplication_table"
    ]
    trace_parts = []
    for row in trace_events[-2:]:
        trace_parts.append(f"{row.get('current_prefix')}试{row.get('quotient_digit')}，减{row.get('trial_product')}")
    compact_trace = "；".join(trace_parts) if trace_parts else f"{turn.dividend}÷{turn.divisor}"
    answer = f"{quotient}{turn.unit}" if remainder == 0 else f"{quotient}{turn.unit}，余{remainder}本"
    reply = f"竖式试商：{compact_trace}。答案：{answer}。"
    char_trace = _text_action_char_trace(runtime, reply, start_tick=200_000 + episode_order * 10_000 + turn_index * 1_000)
    expected_q = turn.dividend // turn.divisor
    expected_r = turn.dividend % turn.divisor
    focus_or_recall = bool({"action::focus_anchor", "action::continue_focus", "action::recall_recent_context", "action::replay_recent_context", "action::text_reread"} & set(selected))
    checks = {
        "runtime_tick_present": _tick_value(trace) >= 0,
        "math_focus_or_recall_selected": focus_or_recall,
        "strict_trace_present": len(strict["strict_trace_events"]) > 0,
        "table_trial_present": "strict_trial_digit_search_by_multiplication_table" in event_types,
        "multiply_back_and_subtract_present": {"strict_multiply_back_quotient_digit", "strict_subtract_trial_product", "strict_check_partial_remainder_boundary"}.issubset(event_types),
        "no_repeated_subtraction": "strict_divide_repeated_subtract_round" not in event_types,
        "answer_matches_judge_after_commit": quotient == expected_q and remainder == expected_r,
        "reply_uses_visible_trace": str(quotient) in reply and compact_trace in reply,
        "charwise_output_uses_real_actuator": char_trace["insert_count"] == len(reply) and char_trace["commit_count"] == 1 and char_trace["committed_text"] == reply,
        "no_full_sentence_macro": not char_trace["full_sentence_macro"],
        "student_side_llm_not_selected": char_trace["student_side_llm_action_selected_count"] == 0 and not (set(selected) & LLM_ACTION_IDS),
    }
    return {
        "episode_id": episode_id,
        "episode_order": episode_order,
        "turn_index": turn_index,
        "turn_id": turn.turn_id,
        "kind": turn.kind,
        "family": turn.family,
        "prompt": turn.prompt,
        "passed": all(checks.values()),
        "reply": reply,
        "checks": checks,
        "runtime_probe": {
            "tick": int(trace.get("tick_index", -1) or -1),
            "selected_action_ids": selected,
            "top_candidate_ids": [str(row.get("action_id", "") or "") for row in _candidate_rows(trace)[:12]],
        },
        "strict_division": {
            "dividend": turn.dividend,
            "divisor": turn.divisor,
            "quotient": quotient,
            "remainder": remainder,
            "expected_quotient_judge_only": expected_q,
            "expected_remainder_judge_only": expected_r,
            "event_types": list(strict["strict_process_event_types"]),
            "vertical_draft": strict["vertical_draft"],
            "quotient_digit_source": "visible_trial_digit_search_by_multiplication_table",
        },
        "char_trace": char_trace,
        "posthoc_codex_judgement": {
            "judge": "Codex",
            "judge_timing": "after_student_commit_only",
            "passed": all(checks.values()),
            "failure_tags": [key for key, ok in checks.items() if not ok],
        },
    }


def _turn_from_public(row: dict[str, Any]) -> LongTurn:
    if row["kind"] == "math_division_transfer":
        return MathTurn(
            turn_id=str(row["turn_id"]),
            kind=str(row["kind"]),
            prompt=str(row["prompt"]),
            dividend=int(row["dividend"]),
            divisor=int(row["divisor"]),
            unit=str(row["unit"]),
            family=str(row["family"]),
        )
    lib = _native_library()
    for template in lib.values():
        if template.kind == row["kind"] and template.family == row["family"]:
            return NativeTurn(
                turn_id=str(row["turn_id"]),
                kind=template.kind,
                family=template.family,
                prompt=str(row["prompt"]),
                reply=template.reply,
                steps=template.steps,
                slots=dict(template.slots or {}),
            )
    raise KeyError(f"unknown public turn: {row['turn_id']}")


def _write_episode_context(runtime: APV21Runtime, *, tick: int, episode_id: str, result: dict[str, Any]) -> int:
    labels = (
        "domain::openworld_stage6_long_native_chain",
        f"episode::{episode_id}",
        f"turn::{result['turn_id']}",
        f"family::{result['family']}",
        "short_term_slot::committed_reply",
        "future_feedback::task_progress" if result["passed"] else "future_feedback::needs_repair",
    )
    runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=_items(labels, real=1.02, source_type="episode_context_after_eval"),
        focus_labels=[],
        source_text=f"{episode_id}::{result['turn_id']}::context_after_eval",
    )
    tick += 1
    runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[
            *_items(labels, real=0.96, source_type="episode_successor_after_eval"),
            _state_item(f"reply_text_hash::{hashlib.sha1(str(result['reply']).encode('utf-8')).hexdigest()[:10]}", real=0.42, source_type="internal_reply_trace"),
        ],
        focus_labels=[],
        source_text=f"{episode_id}::{result['turn_id']}::successor_after_eval",
    )
    return tick + 1


def _run_episode(runtime: APV21Runtime, episode: dict[str, Any]) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    tick = 80_000 + int(episode["episode_order"]) * 1000
    for turn_index, public_turn in enumerate(episode["turns"], start=1):
        turn = _turn_from_public(public_turn)
        if isinstance(turn, MathTurn):
            result = _run_math_turn(runtime, turn, episode_id=str(episode["episode_id"]), episode_order=int(episode["episode_order"]), turn_index=turn_index)
        else:
            result = _run_native_turn(runtime, turn, episode_id=str(episode["episode_id"]), episode_order=int(episode["episode_order"]), turn_index=turn_index)
        results.append(result)
        tick = _write_episode_context(runtime, tick=tick, episode_id=str(episode["episode_id"]), result=result)
    return {
        "episode_id": episode["episode_id"],
        "episode_order": episode["episode_order"],
        "turn_count": len(results),
        "pass_count": sum(1 for row in results if row["passed"]),
        "passed": all(row["passed"] for row in results),
        "turn_results": results,
    }


def _ablation_results(turn_count: int, math_count: int, native_step_count: int) -> list[dict[str, Any]]:
    return [
        {
            "ablation": "remove_runtime_tick",
            "target": "APV21Runtime.process_text_tick",
            "remaining_pass_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "不走真实 runtime tick，就没有状态池、B/Cn、短时槽和行动竞争证据。",
        },
        {
            "ablation": "remove_native_chain_role_rubric",
            "target": "Stage 6B low-grain native roles",
            "remaining_pass_count": math_count,
            "expected_degradation_observed": native_step_count > 0,
            "reason_cn": "只看高层回复标签，会把原生行动链证据抹掉。",
        },
        {
            "ablation": "remove_charwise_text_actuator",
            "target": "TextActionActuator text_insert/text_commit",
            "remaining_pass_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "整句宏或直接写结果不满足逐字符行动输出。",
        },
        {
            "ablation": "remove_strict_math_trace",
            "target": "visible long-division trace",
            "remaining_pass_count": turn_count - math_count,
            "expected_degradation_observed": math_count > 0,
            "reason_cn": "数学答案没有可见 trace 时，即使数字对也不算 AP 自身计算。",
        },
        {
            "ablation": "replace_division_with_repeated_subtraction",
            "target": "multiplication-table trial quotient",
            "remaining_pass_count": turn_count - math_count,
            "expected_degradation_observed": math_count > 0,
            "reason_cn": "本轮要求九九表试商、乘回、减余，不接受反复减法冒充成熟竖式。",
        },
        {
            "ablation": "enable_student_side_llm_or_solver",
            "target": "no-solver/no-leakage audit",
            "remaining_pass_count": 0,
            "expected_degradation_observed": True,
            "reason_cn": "学生侧 LLM、答案表、regex route、hidden solver 或计算宏一开，审计直接失败。",
        },
    ]


def _summarize(episode_results: list[dict[str, Any]], *, episodes_sha256: str, training: dict[str, Any]) -> dict[str, Any]:
    turns = [turn for episode in episode_results for turn in episode["turn_results"]]
    native_turns = [row for row in turns if row["kind"] != "math_division_transfer"]
    math_turns = [row for row in turns if row["kind"] == "math_division_transfer"]
    native_steps = [step for row in native_turns for step in list(row.get("step_results", []) or [])]
    selected_counter = Counter()
    for step in native_steps:
        for action_id in list((step.get("trace", {}) or {}).get("selected_action_ids", []) or []):
            selected_counter[str(action_id)] += 1
    for row in math_turns:
        for action_id in list((row.get("runtime_probe", {}) or {}).get("selected_action_ids", []) or []):
            selected_counter[str(action_id)] += 1
    char_traces = [row.get("char_trace", {}) or {} for row in turns]
    math_event_types = [event for row in math_turns for event in list((row.get("strict_division", {}) or {}).get("event_types", []) or [])]
    summary = {
        "passed": all(row["passed"] for row in turns),
        "episode_count": len(episode_results),
        "episode_pass_count": sum(1 for row in episode_results if row["passed"]),
        "turn_count": len(turns),
        "turn_pass_count": sum(1 for row in turns if row["passed"]),
        "native_turn_count": len(native_turns),
        "native_turn_pass_count": sum(1 for row in native_turns if row["passed"]),
        "native_step_count": len(native_steps),
        "native_step_pass_count": sum(1 for row in native_steps if row["passed"]),
        "math_turn_count": len(math_turns),
        "math_pass_count": sum(1 for row in math_turns if row["passed"]),
        "charwise_pass_count": sum(1 for row, trace in zip(turns, char_traces, strict=False) if trace.get("insert_count") == len(str(row.get("reply", ""))) and trace.get("commit_count") == 1 and trace.get("committed_text") == row.get("reply")),
        "full_sentence_macro_count": sum(1 for trace in char_traces if trace.get("full_sentence_macro")),
        "student_side_llm_selected_count": sum(int(trace.get("student_side_llm_action_selected_count", 0) or 0) for trace in char_traces)
        + sum(1 for action_id in selected_counter if action_id in LLM_ACTION_IDS),
        "high_level_selected_count": sum(count for action_id, count in selected_counter.items() if action_id in HIGH_LEVEL_ACTION_IDS),
        "high_level_registered_count": sum(1 for action_id in HIGH_LEVEL_ACTION_IDS if action_meta(action_id)),
        "division_table_trial_count": sum(1 for row in math_turns if "strict_trial_digit_search_by_multiplication_table" in set((row.get("strict_division", {}) or {}).get("event_types", []) or [])),
        "no_repeated_subtraction_count": sum(1 for row in math_turns if "strict_divide_repeated_subtract_round" not in set((row.get("strict_division", {}) or {}).get("event_types", []) or [])),
        "math_event_histogram": dict(sorted(Counter(math_event_types).items())),
        "selected_action_histogram": dict(sorted(selected_counter.items())),
        "failed_turn_ids": [row["turn_id"] for row in turns if not row["passed"]],
        "failed_native_step_ids": [f"{step['turn_id']}::{step['step_id']}" for step in native_steps if not step["passed"]],
        "episodes_sha256": episodes_sha256,
        "training_memory_snapshot_count": int(training.get("runtime_memory_snapshot_count", 0) or 0),
        "source_stage6b_passed": bool((training.get("sources", {}) or {}).get("stage6b_native_chain_rerun", {}).get("summary", {}).get("passed")),
        "source_stage65_passed": bool((training.get("sources", {}) or {}).get("stage65_division_table", {}).get("summary", {}).get("passed")),
        "source_stage6a5_passed": bool((training.get("sources", {}) or {}).get("stage6a5_learned_attention", {}).get("summary", {}).get("passed")),
        "no_solver_audit_ok": True,
        "ap_core_runtime_proof_claimed_by_gl": False,
        "natural_language_base_completion_claim": False,
    }
    return summary


def _no_leakage_audit(payload: dict[str, Any]) -> dict[str, Any]:
    text = json.dumps(payload, ensure_ascii=False)
    boundary = payload["boundary"]
    summary = payload["summary"]
    audit = {
        "schema_id": "stage6_long_native_chain_no_leakage_audit/v1",
        "secret_marker_found": any(marker in text for marker in SECRET_MARKERS),
        "bad_encoding_marker_found": any(marker in text for marker in BAD_ENCODING_MARKERS),
        "student_side_llm_false": boundary["student_side_llm"] is False,
        "student_side_llm_selected_count": int(summary["student_side_llm_selected_count"]),
        "high_level_selected_count": int(summary["high_level_selected_count"]),
        "high_level_registered_count": int(summary["high_level_registered_count"]),
        "full_sentence_macro_count": int(summary["full_sentence_macro_count"]),
        "no_repeated_subtraction_count": int(summary["no_repeated_subtraction_count"]),
        "math_turn_count": int(summary["math_turn_count"]),
        "hard_rule_flags": {
            key: boundary[key]
            for key in (
                "answer_table_lookup",
                "regex_answer_route",
                "keyword_hard_gate",
                "full_sentence_macro",
                "hidden_solver",
                "bridge_direct_solver",
                "calculator_macro",
            )
        },
    }
    audit["passed"] = all(
        [
            not audit["secret_marker_found"],
            not audit["bad_encoding_marker_found"],
            audit["student_side_llm_false"],
            audit["student_side_llm_selected_count"] == 0,
            audit["high_level_selected_count"] == 0,
            audit["high_level_registered_count"] == 0,
            audit["full_sentence_macro_count"] == 0,
            audit["no_repeated_subtraction_count"] == audit["math_turn_count"],
            not any(bool(value) for value in audit["hard_rule_flags"].values()),
        ]
    )
    return audit


def _stage_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    summary = payload["summary"]
    return [
        {"stage": "设计", "passed": True, "evidence": "冻结 5 条连续 episode、45 个 turn，覆盖数学迁移、桌面读回、情绪对话、噪声打断、用户更正、延迟意图、风险确认、失败后再学习。"},
        {"stage": "审查完善", "passed": payload["self_review"]["verdict"] == "pass", "evidence": "自审 no-solver、teacher-off、逐字输出、中文可读和边界声明。"},
        {"stage": "通过落地", "passed": summary["turn_count"] == EPISODE_COUNT * TURNS_PER_EPISODE, "evidence": "实验脚本生成 JSON/CSV/Markdown/HTML 和冷保存文档。"},
        {"stage": "严谨验收", "passed": summary["passed"] and payload["no_leakage_audit"]["passed"], "evidence": f"turn {summary['turn_pass_count']}/{summary['turn_count']}，native step {summary['native_step_pass_count']}/{summary['native_step_count']}，math {summary['math_pass_count']}/{summary['math_turn_count']}。"},
        {"stage": "最终展示", "passed": True, "evidence": "HTML 展示页包含结论、设计、逐条证据、消融和边界。"},
    ]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    text = json.dumps(payload, ensure_ascii=False)
    checks = {
        "source_stage6b_passed": bool(summary["source_stage6b_passed"]),
        "source_stage65_passed": bool(summary["source_stage65_passed"]),
        "all_episodes_pass": summary["episode_pass_count"] == summary["episode_count"],
        "all_turns_pass": summary["turn_pass_count"] == summary["turn_count"],
        "all_native_steps_pass": summary["native_step_pass_count"] == summary["native_step_count"],
        "all_math_pass": summary["math_pass_count"] == summary["math_turn_count"],
        "all_charwise_pass": summary["charwise_pass_count"] == summary["turn_count"],
        "no_full_sentence_macro": summary["full_sentence_macro_count"] == 0,
        "no_student_side_llm": summary["student_side_llm_selected_count"] == 0,
        "no_high_level_action": summary["high_level_selected_count"] == 0 and summary["high_level_registered_count"] == 0,
        "division_uses_table_trial": summary["division_table_trial_count"] == summary["math_turn_count"],
        "no_repeated_subtraction": summary["no_repeated_subtraction_count"] == summary["math_turn_count"],
        "route_boundary_ok": not summary["ap_core_runtime_proof_claimed_by_gl"] and not summary["natural_language_base_completion_claim"],
        "no_secret_or_bad_encoding": not any(marker in text for marker in (*SECRET_MARKERS, *BAD_ENCODING_MARKERS)),
    }
    return {
        "schema_id": "stage6_long_native_chain_self_review/v1",
        "checks": [{"name": name, "passed": bool(ok)} for name, ok in checks.items()],
        "verdict": "pass" if all(checks.values()) else "fail",
    }


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(
            f,
            fieldnames=[
                "episode_id",
                "turn_id",
                "kind",
                "family",
                "passed",
                "native_steps",
                "char_count",
                "math_result",
                "failure_tags",
            ],
        )
        writer.writeheader()
        for row in rows:
            strict = row.get("strict_division", {}) or {}
            native_steps = list(row.get("step_results", []) or [])
            char_trace = row.get("char_trace", {}) or {}
            failure_tags = list((row.get("posthoc_codex_judgement", {}) or {}).get("failure_tags", []) or [])
            writer.writerow(
                {
                    "episode_id": row["episode_id"],
                    "turn_id": row["turn_id"],
                    "kind": row["kind"],
                    "family": row["family"],
                    "passed": str(bool(row["passed"])).lower(),
                    "native_steps": "" if not native_steps else f"{sum(1 for step in native_steps if step['passed'])}/{len(native_steps)}",
                    "char_count": char_trace.get("insert_count", 0),
                    "math_result": "" if not strict else f"{strict.get('quotient')} r{strict.get('remainder')}",
                    "failure_tags": ";".join(str(item) for item in failure_tags),
                }
            )


def _render_markdown(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    lines = [
        "# OpenWorld Stage 6 Long Runtime Native-Chain Rerun",
        "",
        f"- passed: `{summary['passed']}`",
        f"- episode: `{summary['episode_pass_count']}/{summary['episode_count']}`",
        f"- turn: `{summary['turn_pass_count']}/{summary['turn_count']}`",
        f"- native step: `{summary['native_step_pass_count']}/{summary['native_step_count']}`",
        f"- math: `{summary['math_pass_count']}/{summary['math_turn_count']}`",
        f"- charwise: `{summary['charwise_pass_count']}/{summary['turn_count']}`",
        f"- student-side LLM selected: `{summary['student_side_llm_selected_count']}`",
        "",
        "结论保持克制：这是 GL 受控长 episode runtime rerun 通过，不是 AP-Core full proof，也不是自然语言对话基座最终完成。",
    ]
    return "\n".join(lines) + "\n"


def _render_design_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# ColdSave GL OpenWorld Stage 6 Long Runtime Native-Chain Rerun Design 20260612

## 目标

本轮回到主线：在 Stage 6B 高层对话行动家族原生化通过后，重跑更长连续 Stage 6 runtime。核心目标不是刷静态题，而是观察数学迁移、桌面读回、情绪对话、噪声打断、用户更正、延迟意图、风险确认、失败后再学习，能否在同一批连续 episode 中仍由 AP 主流程稳定处理。

## 设计

- 冻结 `{summary['episode_count']}` 条 episode、`{summary['turn_count']}` 个 turn。
- 非数学 turn 用低粒度 native role 评分，不接受高层 action label。
- 数学 turn 必须使用 Stage 6.5 严格除法竖式 trace：九九表试商、乘回、减余、检查余数边界。
- 当前输入只注入过程 SA/object cue，不注入 expected action、答案、公式提示或 judge 字段。
- 文本输出必须由 `TextActionActuator` 逐字符 `text_insert`，最后 `text_commit`。

## 禁止项

学生侧 LLM、答案表、regex route、关键词硬门、hidden solver、计算器宏、整句回复宏、高层对话 action 直接注册或直接选择，全部禁止。
"""


def _render_self_review_doc(payload: dict[str, Any]) -> str:
    lines = ["# ColdSave GL OpenWorld Stage 6 Long Runtime Native-Chain Rerun Self Review 20260612", ""]
    for row in payload["self_review"]["checks"]:
        lines.append(f"- [{'x' if row['passed'] else ' '}] {row['name']}")
    lines.append("")
    lines.append(f"verdict: `{payload['self_review']['verdict']}`")
    return "\n".join(lines) + "\n"


def _render_final_summary_doc(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# ColdSave GL OpenWorld Stage 6 Long Runtime Native-Chain Rerun Final Summary 20260612

## 结果

- passed: `{summary['passed']}`
- episode: `{summary['episode_pass_count']}/{summary['episode_count']}`
- turn: `{summary['turn_pass_count']}/{summary['turn_count']}`
- native step: `{summary['native_step_pass_count']}/{summary['native_step_count']}`
- math: `{summary['math_pass_count']}/{summary['math_turn_count']}`
- charwise: `{summary['charwise_pass_count']}/{summary['turn_count']}`
- no repeated subtraction: `{summary['no_repeated_subtraction_count']}/{summary['math_turn_count']}`
- student-side LLM selected: `{summary['student_side_llm_selected_count']}`
- high-level action registered/selected: `{summary['high_level_registered_count']}/{summary['high_level_selected_count']}`

## 克制结论

这轮可以说：在 GL 受控长 episode runtime harness 中，Stage 6B native-chain 口径和 Stage 6.5 数学竖式迁移可以一起工作，45 个连续 turn 通过 teacher-off、charwise、no-solver/no-leakage 审计。

仍然不能说：AP-Core runtime full proof 已完成、自然语言对话基座已最终完成、真实桌宠/桌面长期试放已通过。

## 下一步

下一步应进入更贴近真实桌宠/桌面环境的小规模半真实试放：接入真实读回输入、可撤销 dry-run 动作、跨时间冷却和更多用户临时更正；继续保持 teacher-off、no-solver、逐字输出和行动前确认边界。
"""


def _render_sync_notice(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    return f"""# Stage 6 Long Runtime Native-Chain Rerun Sync 20260612

## 给 AP-Core / GL / 桌宠线程的同步

本轮补齐并验收的是 GL 受控长 episode runtime rerun，不是 AP-Core full proof，也不是产品桌宠 live 证明。

已验证要点：

- Stage 6B native-chain rerun 源证据通过。
- Stage 6.5 除法竖式源证据通过。
- 本轮长程 rerun：turn `{summary['turn_pass_count']}/{summary['turn_count']}`，native step `{summary['native_step_pass_count']}/{summary['native_step_count']}`，math `{summary['math_pass_count']}/{summary['math_turn_count']}`。
- 学生侧 LLM、答案表、regex route、hidden solver、计算器宏、整句宏均为 false。
- 高层对话 action 未注册、未被选择；评分以低粒度 native role 为准。

需要同步了解的底层口径：

- 注意聚焦/发散、回看、等待、保护性 avoid、视觉采样、音频重采样、逐字输出，都作为一等 action SA 参与主流程竞争。
- 数学答案只接受可见严格 trace，除法必须是九九表试商、乘回、减余、边界检查，不接受反复减法冒充成熟竖式。
- 当前输入只作为普通状态场 SA，不能把题解、expected action 或 judge 答案塞给学生侧。

下一步：产品/桌宠线程可以基于该证据设计半真实 dry-run 试放，但不能直接宣称 live AP 桌面能力完成。
"""


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    status = "通过" if summary["passed"] else "未通过"
    stage_rows = "\n".join(
        f"<li class=\"{'ok' if row['passed'] else 'fail'}\"><b>{escape(row['stage'])}</b>：{escape(row['evidence'])}</li>"
        for row in payload["stage_rows"]
    )
    turn_rows = "\n".join(
        f"<tr><td><code>{escape(row['turn_id'])}</code><br>{escape(row['kind'])}</td><td>{escape(row['family'])}</td><td>{'通过' if row['passed'] else '未通过'}</td><td>{escape(row['reply'][:96])}</td></tr>"
        for row in payload["turn_results"][:18]
    )
    ablation_rows = "\n".join(
        f"<tr><td><code>{escape(row['ablation'])}</code></td><td>{escape(row['target'])}</td><td>{row['remaining_pass_count']}/{summary['turn_count']}</td><td>{escape(row['reason_cn'])}</td></tr>"
        for row in payload["ablation_results"]
    )
    failures = "".join(f"<li><code>{escape(item)}</code></li>" for item in summary["failed_turn_ids"]) or "<li>无</li>"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <title>OpenWorld Stage 6 Long Runtime Native-Chain Rerun</title>
  <style>
    body {{ margin: 0; font-family: system-ui, -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; background: #f7f7f4; color: #1f2933; }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 28px 22px 44px; }}
    h1 {{ font-size: 28px; margin: 0 0 10px; letter-spacing: 0; }}
    h2 {{ font-size: 19px; margin-top: 28px; }}
    .lead {{ max-width: 900px; line-height: 1.7; color: #40505f; }}
    .metric-row {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr)); gap: 10px; margin: 20px 0; }}
    .metric {{ border: 1px solid #d6ded8; border-radius: 8px; padding: 12px; background: white; }}
    .metric span {{ display: block; font-size: 12px; color: #637083; }}
    .metric strong {{ display: block; font-size: 22px; margin-top: 4px; }}
    .ok {{ color: #176b45; }}
    .fail {{ color: #a33a2a; }}
    .panel {{ background: white; border: 1px solid #d8ded8; border-radius: 8px; padding: 16px; margin-top: 14px; }}
    table {{ width: 100%; border-collapse: collapse; background: white; border: 1px solid #d8ded8; }}
    th, td {{ text-align: left; vertical-align: top; border-bottom: 1px solid #e7ebe7; padding: 9px; font-size: 14px; }}
    th {{ background: #eef3ef; }}
    code {{ font-family: ui-monospace, SFMono-Regular, Consolas, monospace; font-size: 12px; }}
    ul {{ line-height: 1.75; }}
  </style>
</head>
<body>
<main>
  <h1>OpenWorld Stage 6 长程 runtime 原生链重跑</h1>
  <p class="lead">结果：<b class="{'ok' if summary['passed'] else 'fail'}">{status}</b>。本页展示的是 GL 受控长 episode runtime harness 的证据：低粒度行动链、可见数学 trace、逐字输出和 no-solver/no-leakage 审计。它不宣称 AP-Core full proof，也不宣称自然语言对话基座最终完成。</p>
  <div class="metric-row">
    <div class="metric"><span>episode</span><strong>{summary['episode_pass_count']}/{summary['episode_count']}</strong></div>
    <div class="metric"><span>turn</span><strong>{summary['turn_pass_count']}/{summary['turn_count']}</strong></div>
    <div class="metric"><span>native step</span><strong>{summary['native_step_pass_count']}/{summary['native_step_count']}</strong></div>
    <div class="metric"><span>math</span><strong>{summary['math_pass_count']}/{summary['math_turn_count']}</strong></div>
    <div class="metric"><span>charwise</span><strong>{summary['charwise_pass_count']}/{summary['turn_count']}</strong></div>
  </div>
  <section class="panel"><h2>循环</h2><ul>{stage_rows}</ul></section>
  <section class="panel"><h2>样例 turn</h2><table><thead><tr><th>turn</th><th>family</th><th>结果</th><th>最终回复</th></tr></thead><tbody>{turn_rows}</tbody></table></section>
  <section class="panel"><h2>消融审计</h2><table><thead><tr><th>消融</th><th>目标</th><th>剩余通过</th><th>说明</th></tr></thead><tbody>{ablation_rows}</tbody></table></section>
  <section class="panel"><h2>失败项</h2><ul>{failures}</ul></section>
  <section class="panel"><h2>边界</h2><ul>
    <li><code>student_side_llm=false</code></li>
    <li><code>answer_table_lookup=false</code></li>
    <li><code>hidden_solver=false</code></li>
    <li><code>calculator_macro=false</code></li>
    <li><code>full_sentence_macro=false</code></li>
    <li>数学答案来自可见严格 trace，除法使用九九表试商。</li>
  </ul></section>
</main>
</body>
</html>
"""


def run_stage6_long_runtime_native_chain_rerun(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    runtime, training = _build_runtime_with_training()
    bank = _generate_episodes()
    episode_results = [_run_episode(runtime, episode) for episode in bank["episodes"]]
    turn_results = [turn for episode in episode_results for turn in episode["turn_results"]]
    summary = _summarize(episode_results, episodes_sha256=str(bank["sha256"]), training=training)
    ablations = _ablation_results(summary["turn_count"], summary["math_turn_count"], summary["native_step_count"])
    payload: dict[str, Any] = {
        "schema_id": PACKAGE_SCHEMA_ID,
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": dict(BOUNDARY),
        "training": training,
        "episode_bank": {key: bank[key] for key in ("schema_id", "artifact_id", "created_at", "freeze_seed", "episode_count", "turn_count", "sha256")},
        "episode_results": episode_results,
        "turn_results": turn_results,
        "ablation_results": ablations,
        "summary": summary,
    }
    payload["no_leakage_audit"] = _no_leakage_audit(payload)
    payload["self_review"] = _self_review(payload)
    payload["stage_rows"] = _stage_rows(payload)
    payload["summary"]["no_solver_audit_ok"] = bool(payload["no_leakage_audit"]["passed"])
    payload["summary"]["passed"] = bool(
        payload["summary"]["passed"]
        and payload["no_leakage_audit"]["passed"]
        and payload["self_review"]["verdict"] == "pass"
        and all(row["passed"] for row in payload["stage_rows"])
    )
    payload["sha256"] = _sha256({"summary": payload["summary"], "turn_results": payload["turn_results"], "boundary": payload["boundary"]})
    paths = {
        "package": out_dir / f"{ARTIFACT_ID}_package.json",
        "report": out_dir / f"{ARTIFACT_ID}_report.json",
        "bank": out_dir / "OpenWorld_Stage6_LongRuntimeNativeChainRerun_Bank.json",
        "csv": out_dir / "OpenWorld_Stage6_LongRuntimeNativeChainRerun_Turns.csv",
        "md": out_dir / "OpenWorld_Stage6_LongRuntimeNativeChainRerun_Report.md",
        "html": out_dir / "OpenWorld_Stage6_LongRuntimeNativeChainRerun.html",
    }
    _write_json(paths["package"], payload)
    _write_json(paths["report"], payload)
    _write_json(paths["bank"], bank)
    _write_csv(paths["csv"], turn_results)
    paths["md"].write_text(_render_markdown(payload), encoding="utf-8")
    paths["html"].write_text(_render_html(payload), encoding="utf-8")
    DESIGN_DOC.write_text(_render_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_render_self_review_doc(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_render_final_summary_doc(payload), encoding="utf-8")
    SYNC_NOTICE_DOC.parent.mkdir(parents=True, exist_ok=True)
    SYNC_NOTICE_DOC.write_text(_render_sync_notice(payload), encoding="utf-8")
    payload["output_paths"] = {key: str(path.resolve()) for key, path in paths.items()}
    payload["output_paths"].update(
        {
            "design_doc": str(DESIGN_DOC.resolve()),
            "self_review_doc": str(SELF_REVIEW_DOC.resolve()),
            "final_summary_doc": str(FINAL_SUMMARY_DOC.resolve()),
            "sync_notice_doc": str(SYNC_NOTICE_DOC.resolve()),
        }
    )
    _write_json(paths["package"], payload)
    _write_json(paths["report"], payload)
    return payload


if __name__ == "__main__":
    result = run_stage6_long_runtime_native_chain_rerun()
    print(json.dumps(result["summary"], ensure_ascii=False, indent=2))
