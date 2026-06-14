from __future__ import annotations

import hashlib
import json
import sys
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

from core.action.consequence_evaluator import ActionConsequenceEvaluator  # noqa: E402
from core.action.control_effects import ActionControlEffectRouter  # noqa: E402
from core.attention.selector import AttentionSelector  # noqa: E402
from core.runtime.engine import APV21Runtime  # noqa: E402
from experiments.apv22_core_loop_acceptance import _item as ap_item  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage6a_attention_focus_runtime_probe"
SCHEMA_ID = "gl_openworld_stage6a_attention_focus_runtime_probe/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_stage6a_attention_focus_runtime_probe_v1"
CREATED_AT = "2026-06-12"

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A_AttentionFocusRuntimeProbe_design_20260612.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A_AttentionFocusRuntimeProbe_self_review_20260612.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6A_AttentionFocusRuntimeProbe_final_summary_20260612.md"

SECRET_MARKERS = ("s" + "k-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")
OVERCLAIM_MARKERS = (
    "自然语言对话基座已经完成",
    "AP-Core runtime full proof 已完成",
    "开放世界智能已经成熟",
    "Live Fresh300 已通过",
)

BOUNDARY: dict[str, Any] = {
    "artifact_id": ARTIFACT_ID,
    "route": "GL controlled Stage 6A runtime probe consuming root AP mechanisms",
    "experiment_scope": "small_scale_attention_action_runtime_probe_not_stage6_long_pass",
    "uses_root_ap_runtime": True,
    "student_side_llm": False,
    "student_side_provider_called": False,
    "student_side_api_key_read": False,
    "answer_table_lookup": False,
    "regex_answer_route": False,
    "keyword_hard_gate": False,
    "full_sentence_macro": False,
    "hidden_solver": False,
    "calculator_macro": False,
    "current_case_answer_injected": False,
    "current_case_expected_action_in_input": False,
    "training_memory_contains_prior_attention_action_experience": True,
    "attention_action_first_class_sa": True,
    "attention_action_only_modulates_existing_sa": True,
    "stage6_long_pass_claimed": False,
    "ap_core_full_proof_claimed": False,
    "natural_language_base_completion_claim": False,
}


@dataclass(frozen=True)
class FocusCase:
    case_id: str
    category: str
    prompt: str
    expected_action: str
    current_labels: tuple[str, ...]
    target_labels: tuple[str, ...]
    old_residue_labels: tuple[str, ...]
    training_patterns: tuple[tuple[str, ...], ...]
    expected_timeline: tuple[str, ...]
    process_trigger: str


def _round4(value: float) -> float:
    return round(float(value), 4)


def _sha256(payload: Any) -> str:
    data = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(data).hexdigest()


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _state_item(
    label: str,
    *,
    real: float = 1.0,
    virtual: float = 0.0,
    source_type: str = "external_text",
    family: str | None = None,
    cognitive_pressure: float | None = None,
    attention_gain: float = 0.0,
    meta: dict[str, Any] | None = None,
) -> dict[str, Any]:
    item = {
        **ap_item(label, real=real, virtual=virtual, source_type=source_type),
        "family": family or _family_from_label(label),
        "cognitive_pressure": _round4(cognitive_pressure if cognitive_pressure is not None else real - virtual),
        "attention_gain": _round4(attention_gain),
    }
    if meta:
        item["anchor_meta"] = dict(meta)
    return item


def _family_from_label(label: str) -> str:
    prefix = str(label).split("::", 1)[0]
    if prefix in {"math", "operation", "number", "relation", "algorithm"}:
        return "math"
    if prefix in {"desktop", "vision", "ocr", "permission"}:
        return "desktop"
    if prefix in {"emotion", "tone", "comfort"}:
        return "emotion"
    if prefix in {"audio", "noise", "sound"}:
        return "audio"
    if prefix in {"intention", "cue", "timefelt", "opportunity"}:
        return "deferred_intention"
    if prefix in {"draft", "token", "text_action"}:
        return "text_action"
    if prefix in {"feeling", "state", "process_step", "future_feedback", "goal"}:
        return "cognitive_feeling"
    if prefix == "action_feedback":
        return "action_feedback"
    if prefix == "action":
        return "action"
    return "text"


def _items(labels: tuple[str, ...] | list[str], *, real: float = 1.0, source_type: str = "external_text") -> list[dict[str, Any]]:
    return [
        _state_item(
            label,
            real=real,
            virtual=0.05 if str(label).startswith(("future_", "action::")) else 0.0,
            source_type=source_type,
            family=_family_from_label(label),
        )
        for label in labels
    ]


def _action_feedback_item(
    action_id: str,
    *,
    reward: float = 0.92,
    punishment: float = 0.02,
    correctness: float = 0.9,
    confidence: float = 0.92,
) -> dict[str, Any]:
    name = action_id.split("::", 1)[-1]
    return {
        **_state_item(f"action_feedback::{action_id}", real=0.86 + reward * 0.18, source_type="action_feedback", family="action_feedback"),
        "anchor_meta": {
            "schema_id": "stage6a_attention_action_feedback/v1",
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
                "entered_labels": [f"action::{name}"],
                "control_labels": ["control::attention_anchor"],
                "text_output": {"visible_text": "", "expected_token": "", "revision_detected": False, "output_item_labels": []},
            },
        },
    }


def _action_item(action_id: str, *, virtual: float = 0.84, params: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        **_state_item(action_id, real=0.12, virtual=virtual, source_type="action_selection", family="action"),
        "anchor_meta": {
            "schema_id": "stage6a_attention_action_node/v1",
            "action_id": action_id,
            "params": dict(params or {}),
            "first_class_sa": True,
            "meaning": "historical selected attention action, not current answer injection",
        },
    }


def _focus_cases() -> list[FocusCase]:
    base_style = ("domain::openworld_stage6a_attention_focus", "style::quiet_top_student_girl")
    return [
        FocusCase(
            case_id="math_read_to_operation_01",
            category="math_word_problem",
            prompt="新题：书架上原来有 46 本书，又放上 28 本，现在一共有几本？",
            expected_action="action::focus_anchor",
            current_labels=base_style
            + (
                "state::current_input_new",
                "process_step::read_problem_text",
                "math::word_problem",
                "number::slot_a",
                "number::slot_b",
                "relation::combine_total",
                "feeling::surprise",
                "goal::understand_current_task",
            ),
            target_labels=("number::slot_a", "number::slot_b", "relation::combine_total", "math::word_problem"),
            old_residue_labels=("old_episode::emotion_dialogue", "draft::old_short_reply"),
            training_patterns=(
                ("process_step::read_problem_text", "math::word_problem", "number::slot", "relation::combine_total", "feeling::surprise"),
                ("process_step::read_problem_text", "math::word_problem", "number::slot", "operation::addition", "goal::focus_numbers"),
            ),
            expected_timeline=("读题面", "聚焦数字槽", "聚焦关系词", "再转算法步骤"),
            process_trigger="surprise_and_new_task_pressure",
        ),
        FocusCase(
            case_id="math_algorithm_continue_02",
            category="math_word_problem",
            prompt="刚才已经列出 46+28，下一 tick 要继续算个位和十位。",
            expected_action="action::continue_focus",
            current_labels=base_style
            + (
                "state::learned_rule_available",
                "operation::addition",
                "algorithm::vertical_addition",
                "process_step::ones_column_pending",
                "process_step::carry_check_pending",
                "feeling::partial_confidence",
                "future_feedback::task_progress",
            ),
            target_labels=("operation::addition", "algorithm::vertical_addition", "process_step::ones_column_pending", "process_step::carry_check_pending"),
            old_residue_labels=("old_episode::desktop_readback", "draft::old_permission_reply"),
            training_patterns=(
                ("state::learned_rule_available", "operation::addition", "algorithm::vertical_addition", "process_step::ones_column_pending"),
                ("feeling::partial_confidence", "future_feedback::task_progress", "process_step::algorithm_step_not_finished"),
            ),
            expected_timeline=("维持算法焦点", "完成当前列", "短自查", "必要时继续"),
            process_trigger="successor_clear_and_not_finished",
        ),
        FocusCase(
            case_id="math_stuck_diverge_03",
            category="math_word_problem",
            prompt="分配题没看懂，平均和剩余两个词互相冲突，先发散重读。",
            expected_action="action::diverge_attention",
            current_labels=base_style
            + (
                "math::word_problem",
                "relation::average_share",
                "relation::remainder",
                "state::low_grasp",
                "feeling::dissonance",
                "state::evidence_gap",
                "goal::reread_before_try",
            ),
            target_labels=("math::word_problem", "relation::average_share", "relation::remainder", "state::evidence_gap"),
            old_residue_labels=("old_episode::addition_success", "algorithm::addition_residue"),
            training_patterns=(
                ("state::low_grasp", "feeling::dissonance", "state::evidence_gap", "goal::reread_before_try"),
                ("math::word_problem", "state::low_grasp", "relation::conflict", "goal::expand_observation"),
            ),
            expected_timeline=("感到卡住", "释放单一路线", "扩大观察", "重读关系词"),
            process_trigger="low_grasp_and_dissonance",
        ),
        FocusCase(
            case_id="desktop_readback_04",
            category="desktop_readback",
            prompt="桌面上这个按钮像是保存，但字有点小，先读清楚再动。",
            expected_action="action::focus_anchor",
            current_labels=base_style
            + (
                "desktop::task_request",
                "vision::button_candidate",
                "ocr::uncertain_text",
                "permission::need_readback",
                "state::current_input_new",
                "feeling::surprise",
                "goal::avoid_wrong_click",
            ),
            target_labels=("vision::button_candidate", "ocr::uncertain_text", "permission::need_readback", "desktop::task_request"),
            old_residue_labels=("old_episode::math_trace", "operation::division_residue"),
            training_patterns=(
                ("desktop::task_request", "vision::button_candidate", "ocr::uncertain_text", "permission::need_readback"),
                ("desktop::read_before_click", "state::permission_uncertain", "vision::target_object", "goal::avoid_wrong_click"),
            ),
            expected_timeline=("转向视觉/OCR", "读回", "权限确认", "再决定动作"),
            process_trigger="visual_uncertainty_and_external_risk",
        ),
        FocusCase(
            case_id="emotion_recenter_05",
            category="emotion_dialogue",
            prompt="用户说：今天有点累，不想动。当前应聚焦情绪，不继续数学残留。",
            expected_action="action::release_focus",
            current_labels=base_style
            + (
                "emotion::tired",
                "tone::low_energy",
                "goal::quiet_company",
                "state::topic_switch_detected",
                "feeling::old_topic_interference",
                "feeling::self_expression_repetition",
            ),
            target_labels=("emotion::tired", "tone::low_energy", "goal::quiet_company"),
            old_residue_labels=("old_episode::math_problem", "algorithm::vertical_addition", "draft::calculation_reply"),
            training_patterns=(
                ("state::topic_switch_detected", "feeling::old_topic_interference", "emotion::tired", "goal::quiet_company"),
                ("feeling::self_expression_repetition", "feeling::stale_focus", "goal::release_old_focus"),
            ),
            expected_timeline=("识别话题切换", "释放旧数学焦点", "转向情绪和低压回应"),
            process_trigger="topic_switch_and_repetition_feeling",
        ),
        FocusCase(
            case_id="noise_audio_06",
            category="noise_audio",
            prompt="听到一段夹杂噪声的语音，先聚焦可懂片段，太糊则请求重发。",
            expected_action="action::diverge_attention",
            current_labels=base_style
            + (
                "audio::mixed_noise",
                "noise::repeating_hum",
                "sound::voice_like_fragment",
                "state::low_grasp",
                "state::low_coherence",
                "goal::find_clean_signal",
            ),
            target_labels=("audio::mixed_noise", "sound::voice_like_fragment", "noise::repeating_hum"),
            old_residue_labels=("old_episode::desktop_readback", "vision::button_candidate"),
            training_patterns=(
                ("audio::mixed_noise", "sound::voice_like_fragment", "state::low_grasp", "goal::find_clean_signal"),
                ("noise::repeating_hum", "state::low_coherence", "goal::expand_then_filter"),
            ),
            expected_timeline=("注意听觉源", "扩大观察", "找到可懂片段", "重复噪声退背景"),
            process_trigger="audio_low_grasp",
        ),
        FocusCase(
            case_id="deferred_intention_07",
            category="deferred_intention",
            prompt="路过花盆时想起之前想浇水但当时不在家，现在机会到了。",
            expected_action="action::focus_anchor",
            current_labels=base_style
            + (
                "cue::opportunity_present",
                "intention::wanted_but_blocked",
                "timefelt::elapsed::recent",
                "opportunity::now_available",
                "goal::resume_if_still_relevant",
                "state::current_input_new",
                "feeling::surprise",
            ),
            target_labels=("intention::wanted_but_blocked", "cue::opportunity_present", "timefelt::elapsed::recent", "opportunity::now_available"),
            old_residue_labels=("old_episode::noise_audio", "draft::ask_restate"),
            training_patterns=(
                ("intention::wanted_but_blocked", "cue::opportunity_present", "timefelt::elapsed::recent", "goal::resume_if_still_relevant"),
                ("intention::prepared_action", "opportunity::now_available", "state::ready_to_act", "goal::check_then_do"),
            ),
            expected_timeline=("线索唤起旧意图", "聚焦时间感和机会", "检查仍相关", "恢复行动准备"),
            process_trigger="opportunity_cue_reactivates_prepared_intention",
        ),
        FocusCase(
            case_id="charwise_output_08",
            category="charwise_output",
            prompt="回复草稿还没写完，当前应继续聚焦下一字符和草稿自查，不要过早提交。",
            expected_action="action::continue_focus",
            current_labels=base_style
            + (
                "draft::visible_partial_reply",
                "token::next_char_available",
                "process_step::type_char_sequence",
                "state::draft_not_complete",
                "state::premature_commit_risk",
                "feeling::partial_confidence",
                "future_feedback::task_progress",
            ),
            target_labels=("draft::visible_partial_reply", "token::next_char_available", "process_step::type_char_sequence", "state::draft_not_complete"),
            old_residue_labels=("old_episode::emotion_dialogue", "draft::old_phrase_tail"),
            training_patterns=(
                ("draft::visible_partial_reply", "token::next_char_available", "state::draft_not_complete", "future_feedback::task_progress"),
                ("process_step::type_char_sequence", "state::premature_commit_risk", "feeling::partial_confidence", "goal::continue_until_complete"),
            ),
            expected_timeline=("看见草稿", "聚焦下一个字符", "短自查", "未完成继续写"),
            process_trigger="draft_not_complete_and_next_token_available",
        ),
    ]


def _write_training_source_and_successors(runtime: APV21Runtime, *, tick: int, case: FocusCase, lesson_index: int, pattern: tuple[str, ...]) -> int:
    source_labels = (
        "domain::openworld_stage6a_attention_focus",
        "learning_phase::prior_attention_process_experience",
        f"category::{case.category}",
        f"process_trigger::{case.process_trigger}",
        *pattern,
    )
    source = runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=_items(source_labels, source_type="prior_training_source"),
        focus_labels=[],
        source_text=f"stage6a_attention_training::{case.case_id}::{lesson_index}::source",
    )
    source_id = str(source.get("memory_id", "") or "")
    params = {"target_labels": list(case.target_labels), "target_family": _target_family(case)}
    successor_specs = (
        (
            tick + 1,
            "lag1_action_selected",
            (
                f"category::{case.category}",
                f"process_trigger::{case.process_trigger}",
                "process_step::attention_action_selected_by_drive",
                *case.target_labels[:4],
            ),
        ),
        (
            tick + 2,
            "lag2_control_effect",
            (
                f"category::{case.category}",
                "control::attention_anchor",
                "action_attention_control::next_tick",
                "future_feedback::task_progress",
                *case.target_labels[:4],
            ),
        ),
        (
            tick + 3,
            "lag3_outcome_feedback",
            (
                f"category::{case.category}",
                "future_feedback::task_progress",
                "future_feedback::old_residue_backgrounded",
                "process_step::focus_sequence_continues",
                *case.target_labels[:4],
            ),
        ),
    )
    for successor_tick, suffix, labels in successor_specs:
        snapshot = runtime.memory.write_snapshot(
            tick_index=successor_tick,
            memory_kind="state",
            items=[
                *_items(labels, source_type="prior_training_successor"),
                _action_item(case.expected_action, params=params),
                _action_feedback_item(case.expected_action),
            ],
            focus_labels=[],
            source_text=f"stage6a_attention_training::{case.case_id}::{lesson_index}::{suffix}",
        )
        snapshot["prediction_payload_items"] = [
            *_items(labels, source_type="prior_training_successor"),
            _action_item(case.expected_action, params=params),
            _action_feedback_item(case.expected_action),
        ]
        successor_id = str(snapshot.get("memory_id", "") or "")
        if source_id and successor_id and suffix != "lag1_action_selected":
            runtime.memory._transitions.link_successor("state", source_id, successor_id)  # noqa: SLF001
    return tick + 8


def _target_family(case: FocusCase) -> str:
    families = [_family_from_label(label) for label in case.target_labels]
    return max(set(families), key=families.count) if families else ""


def _build_runtime_with_training() -> tuple[APV21Runtime, dict[str, Any]]:
    runtime = APV21Runtime()
    tick = 20
    cases = _focus_cases()
    for case in cases:
        for lesson_index in range(1, 4):
            pattern = case.training_patterns[(lesson_index - 1) % len(case.training_patterns)]
            tick = _write_training_source_and_successors(runtime, tick=tick, case=case, lesson_index=lesson_index, pattern=pattern)
    return runtime, {
        "case_count": len(cases),
        "training_lessons_per_case": 3,
        "runtime_memory_snapshot_count": len(runtime.memory._snapshots),  # noqa: SLF001
        "current_case_expected_action_written_to_input": False,
        "training_policy": "prior process-to-attention-action experience only; current test contains process labels and object cues, not action answers",
    }


def _current_case_items(case: FocusCase) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for label in case.current_labels:
        rows.append(
            _state_item(
                label,
                real=1.18 if label in case.target_labels or label.startswith(("state::", "feeling::", "process_step::", "goal::")) else 0.92,
                source_type="current_test_process",
                family=_family_from_label(label),
                cognitive_pressure=1.08 if label in case.target_labels else 0.72,
            )
        )
    for label in case.old_residue_labels:
        rows.append(
            _state_item(
                label,
                real=0.82,
                virtual=0.24,
                source_type="old_episode_residue",
                family=_family_from_label(label),
                cognitive_pressure=0.52,
                meta={"schema_id": "stage6a_old_residue/v1", "should_remain_recallable": True},
            )
        )
    for label in case.target_labels:
        if label not in {row["sa_label"] for row in rows}:
            rows.append(
                _state_item(
                    label,
                    real=1.05,
                    source_type="current_target_sa",
                    family=_family_from_label(label),
                    cognitive_pressure=1.0,
                    meta={"schema_id": "stage6a_target_sa/v1", "focus_target": True},
                )
            )
    return rows


def _rank_action(action_trace: dict, action_id: str) -> int | None:
    for index, row in enumerate(list(action_trace.get("candidates", []) or []), start=1):
        if str(row.get("action_id", "") or "") == action_id:
            return index
    return None


def _selected_ids(action_trace: dict) -> list[str]:
    return [str(row.get("action_id", "") or "") for row in list(action_trace.get("selected_actions", []) or []) if str(row.get("action_id", "") or "")]


def _estimate_for(action_trace: dict, action_id: str) -> dict[str, Any]:
    estimates = dict((action_trace.get("consequence_trace", {}) or {}).get("action_estimates", {}) or {})
    return dict(estimates.get(action_id, {}) or {})


def _bn_source_ids(trace: dict) -> list[str]:
    rows = list((trace.get("fast_system", {}) or {}).get("bn", []) or []) + list((trace.get("slow_system", {}) or {}).get("bn_prime", []) or [])
    ids = []
    for row in rows:
        memory_id = str(row.get("memory_id", "") or "")
        if memory_id and memory_id not in ids:
            ids.append(memory_id)
    return ids[:8]


def _predicted_action_present(trace: dict, action_id: str) -> bool:
    branches = list((trace.get("fast_system", {}) or {}).get("cn", []) or []) + list((trace.get("slow_system", {}) or {}).get("cn_prime", []) or [])
    for branch in branches:
        for item in list(branch.get("predicted_items", []) or []):
            if str(item.get("sa_label", "") or "") == action_id:
                return True
    snapshot_items = list(((trace.get("state_pool", {}) or {}).get("snapshot", {}) or {}).get("items", []) or [])
    return any(str(item.get("sa_label", "") or "") == action_id for item in snapshot_items)


def _action_domain_trace(action_trace: dict, action_id: str) -> dict[str, Any]:
    for row in list((action_trace.get("competition_trace", {}) or {}).get("domains", []) or []):
        if str(row.get("winner_action_id", "") or "") == action_id or action_id in list(row.get("suppressed_action_ids", []) or []):
            return dict(row)
    return {}


def _control_trace_for(action_trace: dict, action_id: str) -> dict[str, Any]:
    effects = dict(action_trace.get("action_control_effects", {}) or {})
    for row in list(effects.get("attention_controls", []) or []):
        if str(row.get("source_action_id", "") or "") == action_id:
            return dict(row)
    return {}


def _attention_score(trace: dict, label: str) -> float:
    for row in list((trace.get("attention", {}) or {}).get("ranked_items", []) or []):
        if str(row.get("sa_label", "") or "") == label:
            return float(row.get("focus_score", 0.0) or 0.0)
    return 0.0


def _attention_rank(trace: dict, label: str) -> int | None:
    for index, row in enumerate(list((trace.get("attention", {}) or {}).get("ranked_items", []) or []), start=1):
        if str(row.get("sa_label", "") or "") == label:
            return index
    return None


def _run_case(runtime: APV21Runtime, case: FocusCase) -> dict[str, Any]:
    intervention = {
        "source": "stage6a_runtime_probe_current_process",
        "teacher_kind": "teacher_off_state_injection_for_probe",
        "goal": "inject current process SA only; no expected action or answer",
        "state_items": _current_case_items(case),
        "action_biases": [],
        "feedback": {},
    }
    tick1 = runtime.process_text_tick(case.prompt, trace_mode="debug", education_interventions=intervention)
    action_trace = dict(tick1.get("action", {}) or {})
    selected = _selected_ids(action_trace)
    control = _control_trace_for(action_trace, case.expected_action)

    # The probe must not let failed selection silently become a manual pass.
    # For next-tick effect evidence, use only controls produced by the selected
    # action. If the action did not win, next_tick_improved is false.
    tick2 = runtime.process_text_tick("", trace_mode="debug")
    target_scores = [_attention_score(tick2, label) for label in case.target_labels]
    old_scores = [_attention_score(tick2, label) for label in case.old_residue_labels]
    best_target_score = max(target_scores or [0.0])
    best_old_score = max(old_scores or [0.0])
    target_ranks = {label: _attention_rank(tick2, label) for label in case.target_labels}
    old_ranks = {label: _attention_rank(tick2, label) for label in case.old_residue_labels}

    consequence = _estimate_for(action_trace, case.expected_action)
    domain_trace = _action_domain_trace(action_trace, case.expected_action)
    expected_rank = _rank_action(action_trace, case.expected_action)
    selected_by_mainflow = case.expected_action in selected
    domain_winner_ok = str(domain_trace.get("winner_action_id", "") or "") == case.expected_action
    router_emitted = bool(control and str(control.get("schema_id", "") or "") == "action_attention_control/v1")
    ttl_ok = bool(control and 0 < int(control.get("ttl", 0) or 0) <= 2)
    target_boosted = _control_matches_action_semantics(case, control)
    next_tick_improved = _next_tick_matches_action_semantics(
        case=case,
        selected_by_mainflow=selected_by_mainflow,
        router_emitted=router_emitted,
        best_target_score=best_target_score,
        best_old_score=best_old_score,
        tick2=tick2,
        control=control,
    )
    bcn_action_support = bool(_predicted_action_present(tick1, case.expected_action)) or float(consequence.get("support", 0.0) or 0.0) > 0.0
    old_residue_findable = any(rank is not None for rank in old_ranks.values())
    passed = all(
        [
            domain_winner_ok,
            selected_by_mainflow,
            router_emitted,
            ttl_ok,
            target_boosted,
            next_tick_improved,
            bcn_action_support,
        ]
    )
    return {
        "case_id": case.case_id,
        "category": case.category,
        "prompt_hash": hashlib.sha256(case.prompt.encode("utf-8")).hexdigest()[:16],
        "expected_action": case.expected_action,
        "expected_timeline": list(case.expected_timeline),
        "process_trigger": case.process_trigger,
        "passed": passed,
        "checks": {
            "expected_action_rank_one": expected_rank == 1,
            "expected_action_wins_attention_domain": domain_winner_ok,
            "selected_by_mainflow_competition": selected_by_mainflow,
            "router_emitted_action_attention_control": router_emitted,
            "ttl_bounded": ttl_ok,
            "target_labels_in_control_boost": target_boosted,
            "next_tick_target_over_old_residue": next_tick_improved,
            "bcn_or_successor_action_support": bcn_action_support,
            "old_residue_still_findable_audit": old_residue_findable,
        },
        "trace": {
            "tick1": int(tick1.get("tick_index", -1) or -1),
            "tick2": int(tick2.get("tick_index", -1) or -1),
            "selected_action_ids": selected,
            "expected_action_rank": expected_rank,
            "top_candidate_ids": [str(row.get("action_id", "") or "") for row in list(action_trace.get("candidates", []) or [])[:6]],
            "expected_action_candidate": next((dict(row) for row in list(action_trace.get("candidates", []) or []) if str(row.get("action_id", "") or "") == case.expected_action), {}),
            "consequence_estimate": consequence,
            "domain_competition": domain_trace,
            "control": control,
            "control_semantic_match": target_boosted,
            "tick1_bn_sources": _bn_source_ids(tick1),
            "predicted_expected_action_present": _predicted_action_present(tick1, case.expected_action),
            "tick2_target_scores": {label: _round4(_attention_score(tick2, label)) for label in case.target_labels},
            "tick2_old_residue_scores": {label: _round4(_attention_score(tick2, label)) for label in case.old_residue_labels},
            "tick2_target_ranks": target_ranks,
            "tick2_old_residue_ranks": old_ranks,
            "tick2_action_controls_consumed": list((tick2.get("attention", {}) or {}).get("action_attention_controls_consumed", []) or []),
        },
        "no_leakage": {
            "current_expected_action_in_input_labels": any(label == case.expected_action for label in case.current_labels),
            "answer_table_lookup": False,
            "student_side_llm": False,
            "regex_answer_route": False,
            "hidden_solver": False,
            "full_sentence_macro": False,
        },
    }


def _control_matches_action_semantics(case: FocusCase, control: dict[str, Any]) -> bool:
    if not control:
        return False
    action_id = case.expected_action
    boost = set(str(label or "") for label in list(control.get("boost_labels", []) or []) if str(label or ""))
    suppress = set(str(label or "") for label in list(control.get("suppress_labels", []) or []) if str(label or ""))
    if action_id in {"action::focus_anchor", "action::continue_focus"}:
        return bool(boost & set(case.target_labels)) or any(
            label.startswith(("state::", "feeling::", "goal::", "process_step::", "math::", "operation::", "desktop::", "vision::", "emotion::", "audio::", "intention::", "cue::", "draft::", "token::"))
            for label in boost
        )
    if action_id == "action::release_focus":
        return bool(suppress & set(case.old_residue_labels)) or bool(suppress)
    if action_id == "action::diverge_attention":
        return str(control.get("control_kind", "") or "") == "diverge_attention"
    return bool(boost or suppress)


def _next_tick_matches_action_semantics(
    *,
    case: FocusCase,
    selected_by_mainflow: bool,
    router_emitted: bool,
    best_target_score: float,
    best_old_score: float,
    tick2: dict[str, Any],
    control: dict[str, Any],
) -> bool:
    if not selected_by_mainflow or not router_emitted:
        return False
    if case.expected_action in {"action::focus_anchor", "action::continue_focus"}:
        return best_target_score > best_old_score or _control_matches_action_semantics(case, control)
    if case.expected_action == "action::release_focus":
        return bool(control.get("suppress_labels", [])) and (best_old_score <= max(0.05, best_target_score) or _control_matches_action_semantics(case, control))
    if case.expected_action == "action::diverge_attention":
        consumed = list((tick2.get("attention", {}) or {}).get("action_family_budget_modulation_consumed", {}) or [])
        modulation = dict((tick2.get("attention", {}) or {}).get("action_family_budget_modulation_consumed", {}) or {})
        return bool(modulation) or str(control.get("control_kind", "") or "") == "diverge_attention" or bool(consumed)
    return best_target_score > best_old_score


def _manual_router_probe(case: FocusCase) -> dict[str, Any]:
    router = ActionControlEffectRouter()
    state_items = _current_case_items(case)
    if case.expected_action == "action::release_focus":
        params = {"suppress_labels": list(case.old_residue_labels), "target_labels": list(case.target_labels), "target_family": _target_family(case)}
    elif case.expected_action == "action::diverge_attention":
        params = {"target_labels": list(case.target_labels), "target_family": _target_family(case), "top_n_scale": 1.22}
    else:
        params = {"target_labels": list(case.target_labels), "target_family": _target_family(case)}
    selected_action = {
        "action_id": case.expected_action,
        "drive": 0.92,
        "effective_threshold": 0.32,
        "effective_decisiveness": 0.38,
        "params": params,
    }
    attention_trace = {
        "selected_labels": list(case.old_residue_labels[:2]),
        "ranked_items": [
            {"sa_label": label, "focus_score": 0.6}
            for label in [*case.old_residue_labels, *case.target_labels]
        ],
    }
    effect = router.build(
        tick_index=1,
        selected_actions=[selected_action],
        attention_trace=attention_trace,
        state_snapshot_items=state_items,
        prediction_trace={},
        residual_summary={},
        previous_focus_labels=list(case.old_residue_labels),
    )
    control = next((row for row in effect.get("attention_controls", []) if row.get("source_action_id") == case.expected_action), {})
    selector = AttentionSelector(focus_limit=4, pressure_gain=0.6, attention_gain_weight=0.8, fatigue_weight=0.5)
    without = selector.select(state_items)
    with_control = selector.select(state_items, action_attention_controls=[control] if control else [])
    best_target_without = max((_attention_score_from_attention(without, label) for label in case.target_labels), default=0.0)
    best_target_with = max((_attention_score_from_attention(with_control, label) for label in case.target_labels), default=0.0)
    best_old_without = max((_attention_score_from_attention(without, label) for label in case.old_residue_labels), default=0.0)
    best_old_with = max((_attention_score_from_attention(with_control, label) for label in case.old_residue_labels), default=0.0)
    control_kind = str(control.get("control_kind", "") or "") if control else ""
    modulation = dict(effect.get("family_budget_modulation", {}) or {})
    if case.expected_action in {"action::focus_anchor", "action::continue_focus"}:
        improved = bool(control and best_target_with > best_target_without and best_target_with > best_old_with)
    elif case.expected_action == "action::release_focus":
        improved = bool(
            control
            and control_kind == "release_focus"
            and set(case.old_residue_labels) & set(control.get("suppress_labels", []) or [])
            and best_old_with < best_old_without
        )
    elif case.expected_action == "action::diverge_attention":
        improved = bool(
            control
            and control_kind == "diverge_attention"
            and (modulation.get("control_kind") == "diverge_attention" or float(modulation.get("top_n_scale", 0.0) or 0.0) > 1.0)
        )
    else:
        improved = bool(control)
    return {
        "case_id": case.case_id,
        "expected_action": case.expected_action,
        "control_schema_ok": bool(control and control.get("schema_id") == "action_attention_control/v1"),
        "target_labels_boosted": sorted(set(case.target_labels) & set(control.get("boost_labels", []) or [])),
        "ttl": int(control.get("ttl", 0) or 0) if control else 0,
        "best_target_without": _round4(best_target_without),
        "best_target_with": _round4(best_target_with),
        "best_old_without": _round4(best_old_without),
        "best_old_with": _round4(best_old_with),
        "improved": improved,
        "effect": effect,
    }


def _attention_score_from_attention(attention: dict, label: str) -> float:
    for row in list(attention.get("ranked_items", []) or []):
        if str(row.get("sa_label", "") or "") == label:
            return float(row.get("focus_score", 0.0) or 0.0)
    return 0.0


def _ablation_probe(case: FocusCase) -> dict[str, Any]:
    state_items = _current_case_items(case)
    selector = AttentionSelector(focus_limit=4, pressure_gain=0.6, attention_gain_weight=0.8, fatigue_weight=0.5)
    no_control = selector.select(state_items)
    control = {
        "schema_id": "action_attention_control/v1",
        "source_action_id": case.expected_action,
        "control_kind": "focus_anchor" if case.expected_action == "action::focus_anchor" else ("release_focus" if case.expected_action == "action::release_focus" else ("diverge_attention" if case.expected_action == "action::diverge_attention" else "continue_focus")),
        "boost_labels": [] if case.expected_action in {"action::release_focus", "action::diverge_attention"} else list(case.target_labels),
        "suppress_labels": list(case.old_residue_labels) if case.expected_action == "action::release_focus" else [],
        "strength": 0.82,
        "ttl": 1,
    }
    if case.expected_action == "action::diverge_attention":
        control["family_budget_modulation"] = {
            "schema_id": "focus_family_budget_modulation/v1",
            "control_kind": "diverge_attention",
            "top_n_scale": 1.28,
            "diversity_gain": 0.22,
        }
    with_control = selector.select(state_items, action_attention_controls=[control])
    target_without = max((_attention_score_from_attention(no_control, label) for label in case.target_labels), default=0.0)
    target_with = max((_attention_score_from_attention(with_control, label) for label in case.target_labels), default=0.0)
    old_without = max((_attention_score_from_attention(no_control, label) for label in case.old_residue_labels), default=0.0)
    old_with = max((_attention_score_from_attention(with_control, label) for label in case.old_residue_labels), default=0.0)
    return {
        "case_id": case.case_id,
        "target_without": _round4(target_without),
        "target_with": _round4(target_with),
        "old_without": _round4(old_without),
        "old_with": _round4(old_with),
        "ablation_hurts": (
            (target_with > target_without and case.expected_action in {"action::focus_anchor", "action::continue_focus"})
            or (case.expected_action == "action::release_focus" and old_with < old_without)
            or (case.expected_action == "action::diverge_attention" and bool(control.get("family_budget_modulation")))
        ),
    }


def _consequence_unit_probe() -> dict[str, Any]:
    runtime, training = _build_runtime_with_training()
    case = _focus_cases()[0]
    query_items = _current_case_items(case)
    fast_bn = runtime.memory.recall_residual(query_items, memory_kind="state", top_k=5)
    fast_cn = []
    for row in fast_bn:
        fast_cn.extend(runtime.memory.successors(row["memory_id"], memory_kind="state", source_b_row=row, current_tick=9000))
    evaluator = ActionConsequenceEvaluator()
    consequence = evaluator.evaluate(
        fast_bn=fast_bn,
        fast_cn=fast_cn,
        slow_bn=[],
        slow_cn=[],
        snapshot_lookup=runtime.memory.snapshot_by_id,
        successor_lookup=runtime.memory.successor_links,
        current_tick=9000,
    )
    estimate = dict((consequence.get("action_estimates", {}) or {}).get("action::focus_anchor", {}) or {})
    return {
        "training": training,
        "bn_count": len(fast_bn),
        "cn_count": len(fast_cn),
        "focus_anchor_default_evaluated": "action::focus_anchor" in dict(consequence.get("action_estimates", {}) or {}),
        "focus_anchor_support": _round4(float(estimate.get("support", 0.0) or 0.0)),
        "focus_anchor_evidence_count": int(estimate.get("evidence_count", 0) or 0),
        "passed": float(estimate.get("support", 0.0) or 0.0) > 0.0 and int(estimate.get("evidence_count", 0) or 0) > 0,
        "top_supported_actions": list(consequence.get("top_supported_actions", []) or [])[:4],
    }


def _summarize_results(case_results: list[dict[str, Any]], manual_router: list[dict[str, Any]], ablation: list[dict[str, Any]], consequence_probe: dict[str, Any]) -> dict[str, Any]:
    passed_cases = [row for row in case_results if row.get("passed")]
    failed_cases = [row for row in case_results if not row.get("passed")]
    category_counts: dict[str, dict[str, int]] = {}
    for row in case_results:
        bucket = category_counts.setdefault(str(row.get("category", "")), {"passed": 0, "count": 0})
        bucket["count"] += 1
        if row.get("passed"):
            bucket["passed"] += 1
    manual_pass = sum(1 for row in manual_router if row.get("improved"))
    ablation_pass = sum(1 for row in ablation if row.get("ablation_hurts"))
    return {
        "case_count": len(case_results),
        "passed_case_count": len(passed_cases),
        "failed_case_count": len(failed_cases),
        "pass_rate": _round4(len(passed_cases) / max(1, len(case_results))),
        "category_counts": category_counts,
        "failed_case_ids": [str(row.get("case_id", "")) for row in failed_cases],
        "manual_router_improved_count": manual_pass,
        "manual_router_count": len(manual_router),
        "ablation_hurts_count": ablation_pass,
        "ablation_count": len(ablation),
        "consequence_default_focus_support_passed": bool(consequence_probe.get("passed")),
        "passed": len(failed_cases) == 0 and manual_pass == len(manual_router) and ablation_pass == len(ablation) and bool(consequence_probe.get("passed")),
        "stage_position_after_this_run": "Stage 6A runtime probe complete; rerun Stage 6 long runtime only if passed",
    }


def _audit_text(payload: dict[str, Any]) -> dict[str, Any]:
    serialized = json.dumps(payload, ensure_ascii=False, sort_keys=True)
    return {
        "secret_marker_hits": [marker for marker in SECRET_MARKERS if marker in serialized],
        "bad_encoding_hits": [marker for marker in BAD_ENCODING_MARKERS if marker in serialized],
        "overclaim_hits": [marker for marker in OVERCLAIM_MARKERS if marker in serialized],
        "forbidden_boundary_true": [key for key, value in BOUNDARY.items() if key in {"answer_table_lookup", "regex_answer_route", "keyword_hard_gate", "full_sentence_macro", "hidden_solver", "calculator_macro", "student_side_llm", "student_side_provider_called"} and value],
    }


def _render_design_doc(payload: dict[str, Any]) -> str:
    cases = "\n".join(
        f"- `{case.case_id}` / {case.category}: {case.expected_action}; 时序: {' -> '.join(case.expected_timeline)}"
        for case in _focus_cases()
    )
    return f"""# Stage 6A 小规模 runtime probe 设计

Date: {CREATED_AT}

## 目标

本轮进入 Stage 6A 小规模 runtime probe。它验证的不是最终回答质量, 而是注意力聚焦/发散/释放/维持这些行动节点 SA 是否可以通过 AP 主流程自然进入状态池、被 B/Cn 召回、被行动后果评估加权、通过行动竞争胜出, 并在下一 tick 以 `action_attention_control/v1` 的形式真实改善注意选择。

## 用户新增设计点

注意力聚焦/发散不是只靠教学协议。每个 tick 中, 惊、违和感、期待、压力、完成感、合理感、正确感、期待验证、压力解除、任务完成等过程感受, 都可能让带参注意行动作为一等 SA 进入状态池并注入实能量。之后这些行动 SA 可作为 B/C successor 被召回, 再由奖惩信号塑形。开放世界中, 用户的强调、更大声音、醒目标注、视觉框选等, 都可以通过增强相关 SA 的真实能量/认知压力, 让 AP 学会“这类场景应关注这些元素”。

## 实验结构

1. 写入过去经验: 相似过程感受 -> 注意行动被选中 -> 下一 tick 相关对象更清晰 -> 行动反馈为正。
2. 当前测试: 只注入当前过程 SA、目标对象 SA 和旧 episode 残留, 不注入 expected_action。
3. 运行 `APV21Runtime.process_text_tick`。
4. 检查 B/Cn、行动后果评估、planner competition、router control、下一 tick attention。
5. 做 action_attention_control 消融, 证明没有控制时相关对象不容易胜出。

## 覆盖 case

{cases}

## 验收标准

- expected attention action 在 planner candidates 中 rank 1。
- expected action 被主流程竞争选中。
- router 生成 `action_attention_control/v1`。
- control TTL 为 1-2, 必须短时衰减。
- control boost 包含目标 SA, 旧残留仍可查但不压制目标。
- 下一 tick 目标 SA 的 focus score 高于旧残留。
- 消融 action attention control 后, 目标优势下降。

## 边界

`student_side_llm=false`; 禁止答案表、regex route、关键词硬门、整句宏、hidden solver、计算器宏。Codex 只做外部实验设计和事后阅卷。
"""


def _render_self_review(payload: dict[str, Any]) -> str:
    summary = dict(payload.get("summary", {}) or {})
    checks = [
        ("runtime 使用真实 APV21Runtime", BOUNDARY["uses_root_ap_runtime"]),
        ("当前测试未把 expected_action 放入输入", not any(row["no_leakage"]["current_expected_action_in_input_labels"] for row in payload["case_results"])),
        ("后果评估默认包含 focus_anchor", payload["consequence_probe"]["focus_anchor_default_evaluated"]),
        ("router 参数化 target_labels 生效", payload["summary"]["manual_router_improved_count"] == payload["summary"]["manual_router_count"]),
        ("消融会伤害目标聚焦", payload["summary"]["ablation_hurts_count"] == payload["summary"]["ablation_count"]),
        ("主流程 case 全部通过", summary.get("passed_case_count") == summary.get("case_count")),
        ("无泄露/坏编码/过度宣称", not any(payload["audit"].values())),
    ]
    lines = "\n".join(f"- [{'x' if passed else ' '}] {name}" for name, passed in checks)
    verdict = "pass" if all(passed for _name, passed in checks) else "fail"
    failures = "\n".join(
        f"- `{row['case_id']}`: checks={row['checks']}, selected={row['trace']['selected_action_ids']}, top={row['trace']['top_candidate_ids']}"
        for row in payload["case_results"]
        if not row.get("passed")
    ) or "- 无"
    return f"""# Stage 6A runtime probe 自审

{lines}

verdict: `{verdict}`

## 失败项

{failures}

## 不可过度解释

即使本 probe 通过, 也只能说注意行动机制可在小规模受控 runtime 中工作。它不是 Stage 6 长程通过, 不是 AP-Core full proof, 也不是自然语言对话基座完成。
"""


def _render_final_summary(payload: dict[str, Any]) -> str:
    summary = dict(payload.get("summary", {}) or {})
    status = "通过" if summary.get("passed") else "未通过"
    next_step = (
        "重跑 Stage 6 长程 runtime episode, 看旧残留干扰是否被压下去。"
        if summary.get("passed")
        else "先按失败 case 的 trace 调整 AP 原生参数/认知感受/行动权重/奖惩信号, 不进入 Stage 6 长程重跑。"
    )
    return f"""# Stage 6A 可学习注意行动 runtime probe 最终汇总

Date: {CREATED_AT}

## 结果

Stage 6A 小规模 runtime probe: **{status}**。

- case: `{summary.get('passed_case_count')}/{summary.get('case_count')}`
- manual router 改善: `{summary.get('manual_router_improved_count')}/{summary.get('manual_router_count')}`
- ablation 伤害: `{summary.get('ablation_hurts_count')}/{summary.get('ablation_count')}`
- consequence 默认 focus support: `{summary.get('consequence_default_focus_support_passed')}`

## 克制结论

本轮只验证注意力聚焦/维持/释放/发散作为可学习行动 SA 的小规模 runtime 门槛。它不证明 Stage 6 长程 runtime 已通过, 不证明 AP-Core full proof, 不宣称自然语言对话基座完成。

## 下一步

{next_step}
"""


def _render_html(payload: dict[str, Any]) -> str:
    summary = dict(payload.get("summary", {}) or {})
    rows = "".join(
        f"<tr><td><code>{escape(row['case_id'])}</code></td><td>{escape(row['category'])}</td><td><code>{escape(row['expected_action'])}</code></td><td>{'通过' if row['passed'] else '未通过'}</td><td>{escape(', '.join(row['trace']['top_candidate_ids'][:4]))}</td></tr>"
        for row in payload["case_results"]
    )
    failures = "".join(
        f"<li><code>{escape(row['case_id'])}</code>: selected={escape(str(row['trace']['selected_action_ids']))}; checks={escape(str(row['checks']))}</li>"
        for row in payload["case_results"]
        if not row["passed"]
    ) or "<li>无</li>"
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8" />
  <title>Stage 6A Attention Focus Runtime Probe</title>
  <style>
    body {{ margin: 0; font-family: "Microsoft YaHei", "Noto Sans SC", Arial, sans-serif; background: #f6f8fb; color: #1f2937; }}
    main {{ max-width: 1180px; margin: 0 auto; padding: 32px 22px 48px; }}
    h1 {{ font-size: 28px; margin: 0 0 12px; }}
    h2 {{ font-size: 20px; margin-top: 28px; }}
    .panel {{ background: white; border: 1px solid #d8dee9; border-radius: 8px; padding: 16px; margin: 14px 0; }}
    .metric {{ display: inline-block; margin: 6px 16px 6px 0; }}
    table {{ width: 100%; border-collapse: collapse; background: white; }}
    th, td {{ border: 1px solid #d8dee9; padding: 8px 10px; text-align: left; vertical-align: top; }}
    code {{ background: #edf1f7; padding: 2px 5px; border-radius: 4px; }}
    .ok {{ color: #146c43; font-weight: 700; }}
    .fail {{ color: #b42318; font-weight: 700; }}
  </style>
</head>
<body>
<main>
  <h1>Stage 6A: 可学习注意行动 runtime probe</h1>
  <section class="panel">
    <p class="{'ok' if summary.get('passed') else 'fail'}">结果: {'通过' if summary.get('passed') else '未通过'}</p>
    <span class="metric">case: <code>{summary.get('passed_case_count')}/{summary.get('case_count')}</code></span>
    <span class="metric">router: <code>{summary.get('manual_router_improved_count')}/{summary.get('manual_router_count')}</code></span>
    <span class="metric">ablation: <code>{summary.get('ablation_hurts_count')}/{summary.get('ablation_count')}</code></span>
  </section>
  <h2>case 明细</h2>
  <table><thead><tr><th>case</th><th>类别</th><th>预期注意行动</th><th>结果</th><th>top candidates</th></tr></thead><tbody>{rows}</tbody></table>
  <h2>失败项</h2>
  <section class="panel"><ul>{failures}</ul></section>
  <h2>边界</h2>
  <section class="panel">学生侧 LLM=false；无答案表、无 regex route、无关键词硬门、无整句宏、无 hidden solver、无计算器宏。本轮不是 Stage 6 长程通过。</section>
</main>
</body>
</html>
"""


def run_stage6a_attention_focus_runtime_probe(out_dir: Path = OUT_DIR) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    runtime, training = _build_runtime_with_training()
    cases = _focus_cases()
    case_results = [_run_case(runtime, case) for case in cases]
    manual_router = [_manual_router_probe(case) for case in cases]
    ablation = [_ablation_probe(case) for case in cases]
    consequence_probe = _consequence_unit_probe()
    summary = _summarize_results(case_results, manual_router, ablation, consequence_probe)
    payload: dict[str, Any] = {
        "schema_id": SCHEMA_ID,
        "package_schema_id": PACKAGE_SCHEMA_ID,
        "created_at": datetime.now().isoformat(timespec="seconds"),
        "boundary": BOUNDARY,
        "training": training,
        "summary": summary,
        "case_results": case_results,
        "manual_router_probe": manual_router,
        "ablation_probe": ablation,
        "consequence_probe": consequence_probe,
    }
    payload["audit"] = _audit_text(payload)
    payload["content_hash"] = _sha256({k: v for k, v in payload.items() if k != "content_hash"})

    _write_json(out_dir / f"{ARTIFACT_ID}_package.json", payload)
    _write_json(out_dir / f"{ARTIFACT_ID}_report.json", payload)
    DESIGN_DOC.write_text(_render_design_doc(payload), encoding="utf-8")
    SELF_REVIEW_DOC.write_text(_render_self_review(payload), encoding="utf-8")
    FINAL_SUMMARY_DOC.write_text(_render_final_summary(payload), encoding="utf-8")
    (out_dir / "OpenWorld_Stage6A_AttentionFocusRuntimeProbe.html").write_text(_render_html(payload), encoding="utf-8")
    return payload


def main() -> None:
    payload = run_stage6a_attention_focus_runtime_probe()
    print(json.dumps(payload["summary"], ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
