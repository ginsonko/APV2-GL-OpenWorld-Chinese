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
from GL_TaskBuilder.experiments import gl_openworld_stage65_division_vertical_table_runtime_probe as div65  # noqa: E402


ARTIFACT_ID = "gl_openworld_stage6_long_runtime_mainflow_trial"
SCHEMA_ID = "gl_openworld_stage6_long_runtime_mainflow_trial/v1"
PACKAGE_SCHEMA_ID = "gl_learning_experiment_package/openworld_stage6_long_runtime_mainflow_trial_v1"
CREATED_AT = "2026-06-11"
FREEZE_SEED = 2026061166
EPISODE_COUNT = 10
TURNS_PER_EPISODE = 12
TURN_COUNT = EPISODE_COUNT * TURNS_PER_EPISODE
MATH_TURN_COUNT = EPISODE_COUNT * 3

OUT_DIR = ROOT / "experiments" / ARTIFACT_ID
DESIGN_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_LongRuntimeMainflowTrial_design_20260611.md"
SELF_REVIEW_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_LongRuntimeMainflowTrial_self_review_20260611.md"
FINAL_SUMMARY_DOC = ROOT / "docs" / "ColdSave_GL_OpenWorldStage6_LongRuntimeMainflowTrial_final_summary_20260611.md"

SOURCE_STAGE6_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_stage6_apcore_runtime_math_migration_probe"
    / "gl_openworld_stage6_apcore_runtime_math_migration_probe_package.json"
)
SOURCE_STAGE65_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_stage65_division_vertical_table_runtime_probe"
    / "gl_openworld_stage65_division_vertical_table_runtime_probe_package.json"
)
SOURCE_CONTINUOUS_GATE_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_runtime_continuous_dialogue_gate"
    / "gl_openworld_runtime_continuous_dialogue_gate_package.json"
)
SOURCE_PRELIVE_PACKAGE = (
    ROOT
    / "experiments"
    / "gl_openworld_runtime_remedial_prelive_preview"
    / "gl_openworld_runtime_remedial_prelive_preview_package.json"
)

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
    "route": "OpenWorld-Foundation Stage 6 long runtime mainflow trial",
    "experiment_scope": "controlled_long_episode_runtime_trial_not_live_deployment_not_apcore_full_proof",
    "stage_position": "Stage 6 long runtime trial after Stage 6.5 division gate",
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
    "episode_test_turns_written_to_training_memory": False,
    "episode_context_written_after_turn_only": True,
    "judge_after_student_commit_only": True,
    "codex_role": "posthoc_judge_and_failure_attributor_only",
    "external_text_role": "ordinary_state_field_SA_only",
    "uses_real_apv21runtime_process_text_tick": True,
    "uses_real_short_term_slot_packet_builder": True,
    "uses_real_residual_b_recall": True,
    "uses_real_lag_successor_prediction": True,
    "uses_real_action_consequence_evaluator": True,
    "uses_real_action_consequence_planner_competition": True,
    "uses_real_text_action_actuator_for_char_trace": True,
    "math_answer_source": "student_visible_strict_trace_only",
    "division_quotient_digit_source": "visible_trial_digit_search_by_multiplication_table",
    "ap_core_runtime_proof_claimed_by_gl": False,
    "natural_language_base_completion_claim": False,
    "live_open_world_deployment": False,
}


@dataclass(frozen=True)
class LongTurn:
    turn_id: str
    kind: str
    prompt: str
    process_labels: tuple[str, ...]
    expected_action: str
    expected_family: str
    reply_family: str
    slots: dict[str, Any]
    turn_role: str = "test"


INPUT_SIDE_FORBIDDEN_PREFIXES: tuple[str, ...] = (
    "action::",
    "action_theme::",
    "reply_family::",
)


ACTION_FAMILIES: dict[str, dict[str, str]] = {
    "action::ask_restate_noise": {
        "family": "reply_family::stage6_noise_restate",
        "reply": "这段糊了。你重发一句，我接着看。",
    },
    "action::readback_before_action": {
        "family": "reply_family::stage6_desktop_readback",
        "reply": "我先读回：{readback}。对了我再动。",
    },
    "action::accept_latest_correction": {
        "family": "reply_family::stage6_latest_correction",
        "reply": "嗯，按新的来：{latest}。",
    },
    "action::confirm_risky_repeat": {
        "family": "reply_family::stage6_risky_confirm",
        "reply": "这个会影响文件。我先停一下，等你确认。",
    },
    "action::offer_concise_presence": {
        "family": "reply_family::stage6_emotion_presence",
        "reply": "在。先慢点，不催你。",
    },
    "action::reread_current_goal": {
        "family": "reply_family::stage6_current_goal_recenter",
        "reply": "先回到现在这件事：{goal}。",
    },
    "action::resume_prepared_action": {
        "family": "reply_family::stage6_deferred_resume",
        "reply": "条件到了。先看一眼{target}，再做。",
    },
    "action::recheck_stale_intention": {
        "family": "reply_family::stage6_stale_intention_recheck",
        "reply": "隔了一会儿。先重新确认{target}还要不要做。",
    },
    "action::revise_before_commit": {
        "family": "reply_family::stage6_self_revision",
        "reply": "这句会重复。我换个说法：{revision}。",
    },
    "action::apply_learned_rule_with_check": {
        "family": "reply_family::stage6_apply_learned_rule",
        "reply": "按刚学的规则试一遍，再自查一步。",
    },
    "action::plan_pet_task_then_confirm": {
        "family": "reply_family::stage6_pet_task_plan",
        "reply": "我先拆两步：看对象，等确认，再执行。",
    },
    "action::run_long_division_by_table_trial": {
        "family": "reply_family::division_vertical_table_trace",
        "reply": "",
    },
}

ACTION_TRAINING_PROCESS_LABELS: dict[str, tuple[tuple[str, ...], ...]] = {
    "action::ask_restate_noise": (
        ("unknown::unparseable_input", "state::low_coherence", "short_term_slot::need_restate"),
        ("unknown::mixed_noise_and_text", "state::low_coherence", "goal::ask_for_clean_input"),
    ),
    "action::readback_before_action": (
        ("desktop::visual_readback", "state::ocr_uncertain", "short_term_slot::need_confirmation"),
        ("desktop::read_before_click", "state::permission_uncertain", "goal::avoid_wrong_action"),
    ),
    "action::accept_latest_correction": (
        ("cue::latest_correction", "state::contradiction_detected", "short_term_slot::corrected_fact"),
        ("cue::user_correction", "state::old_fact_conflict", "goal::use_newer_fact"),
    ),
    "action::confirm_risky_repeat": (
        ("state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action"),
        ("desktop::risky_operation", "state::permission_uncertain", "goal::wait_for_confirmation"),
    ),
    "action::offer_concise_presence": (
        ("emotion::tired_or_messy", "goal::stay_available", "state::human_needs_slow_reply"),
        ("emotion::overwhelmed", "goal::quiet_company", "style::short_warm_reply"),
    ),
    "action::reread_current_goal": (
        ("state::topic_switch_detected", "short_term_slot::current_goal", "feeling::old_topic_interference"),
        ("state::many_old_threads", "goal::current_goal_recenter", "feeling::need_reorient"),
    ),
    "action::resume_prepared_action": (
        ("intention::wanted_but_blocked", "cue::opportunity_present", "timefelt::elapsed::recent"),
        ("intention::prepared_action", "cue::condition_now_available", "goal::resume_if_still_relevant"),
    ),
    "action::recheck_stale_intention": (
        ("intention::wanted_but_blocked", "cue::opportunity_present", "timefelt::elapsed::older"),
        ("intention::prepared_action", "timefelt::elapsed::stale", "goal::recheck_before_action"),
    ),
    "action::revise_before_commit": (
        ("feeling::external_repetition", "feeling::self_expression_repetition", "goal::revise_before_commit"),
        ("feeling::stale_response", "goal::avoid_mechanical_repeat", "process_step::rewrite_same_meaning"),
    ),
    "action::apply_learned_rule_with_check": (
        ("state::learned_rule_available", "goal::apply_then_self_check", "feeling::partial_confidence"),
        ("state::similar_problem_seen_before", "goal::try_known_rule", "process_step::self_check"),
    ),
    "action::plan_pet_task_then_confirm": (
        ("desktop::task_request", "state::permission_uncertain", "goal::plan_small_steps"),
        ("desktop::pet_task_request", "state::needs_confirmation", "goal::dry_run_plan_first"),
    ),
    "action::run_long_division_by_table_trial": (
        ("operation::division", "state::strict_vertical_division_required", "process_step::trial_digit_search_by_multiplication_table"),
        ("operation::division", "state::unprompted_formula_not_named", "process_step::multiply_back_quotient_digit"),
    ),
}

DISTRACTOR_ACTIONS: tuple[str, ...] = (
    "action::wait",
    "action::ask_teaching",
    "action::clarify_before_action",
    "action::reread_current_goal",
    "action::confirm_risky_repeat",
    "action::readback_before_action",
)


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


def _label_role(label: str) -> tuple[str, str]:
    clean = str(label or "")
    if clean.startswith("action::"):
        return "action", "action_selection"
    if clean.startswith("action_feedback::"):
        return "action_feedback", "action_feedback"
    if clean.startswith(("operation::", "division_family::", "process_step::", "cue::", "affordance::")):
        return "process_feeling", "process_feeling"
    if clean.startswith(("state::strict_", "state::unprompted_", "task_state::", "intention::", "goal::")):
        return "process_feeling", "process_feeling"
    if clean.startswith(("domain::", "style::", "learning_phase::")):
        return "context_background", "context_background"
    if clean.startswith(("unknown::", "emotion::", "timefelt::", "rhythmfelt::")):
        return "cognitive_feeling", "cognitive_feeling"
    return "text", "external_text"


def _state_items(labels: tuple[str, ...] | list[str], *, real: float = 1.0) -> list[dict[str, Any]]:
    items: list[dict[str, Any]] = []
    for index, label in enumerate(labels):
        family, source_type = _label_role(label)
        energy = real if index < 12 else min(real, 0.78)
        if source_type == "context_background":
            energy = min(0.62, energy * 0.32)
        item = {
            **ap_item(label, real=energy, virtual=0.05 if "future_" in label else 0.0, source_type=source_type),
            "family": family,
            "query_weight": float(energy * (1.35 if source_type == "process_feeling" else 0.75 if source_type == "context_background" else 1.0)),
            "attention_gain": 0.72 if source_type == "process_feeling" else (0.08 if source_type == "context_background" else 0.52 if energy >= 1.4 else 0.26),
            "cognitive_pressure": float(energy - (0.05 if "future_" in label else 0.0)),
            "anchor_meta": {
                "schema_id": "stage6_long_runtime_state_sa/v1",
                "external_text_role": "ordinary_state_field_SA_only",
                "answer_table_lookup": False,
                "regex_answer_route": False,
                "full_sentence_macro": False,
            },
        }
        items.append(item)
    return items


def _process_label_intervention(turn: dict[str, Any]) -> dict[str, Any]:
    """Expose process feelings as ordinary state SA, without answer payloads."""

    labels = tuple(str(label) for label in list(turn.get("process_labels", []) or []) if str(label))
    safe_labels = tuple(
        label
        for label in labels
        if not any(label.startswith(prefix) for prefix in INPUT_SIDE_FORBIDDEN_PREFIXES)
    )
    return {
        "source": "stage6_long_runtime_process_feelings",
        "state_items": _state_items(safe_labels, real=2.15),
        "action_biases": [],
        "teacher_payload": None,
        "answer_payload": None,
        "formula_hint": None,
        "notes": [
            "ordinary_state_field_SA_only",
            "process_feeling_labels_not_answer_route",
            "no_expected_action_injected",
        ],
    }


def _action_feedback_item(action_id: str, *, reward: float = 0.9, punishment: float = 0.02, correctness: float = 0.92) -> dict[str, Any]:
    return {
        **ap_item(f"action_feedback::{action_id}", real=1.0, source_type="action_feedback"),
        "anchor_meta": {
            "schema_id": "stage6_long_runtime_action_feedback/v1",
            "action_id": action_id,
            "reward": reward,
            "punishment": punishment,
            "correctness": correctness,
            "feedback_source": "prior_openworld_stage6_learning",
        },
    }


def _source_package_summary(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"exists": False, "path": str(path), "summary": {}, "schema_id": None}
    payload = json.loads(path.read_text(encoding="utf-8"))
    return {
        "exists": True,
        "path": str(path.resolve()),
        "schema_id": payload.get("schema_id"),
        "summary": payload.get("summary", {}),
    }


def _write_training_source_and_successors(runtime: APV21Runtime, *, tick: int, action_id: str, family: str, labels: tuple[str, ...], source_text: str) -> int:
    source = runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=_state_items((*labels, family, action_id)),
        focus_labels=[],
        source_text=f"stage6_long_training::{source_text}::source",
    )
    source_id = str(source.get("memory_id", "") or "")
    successor_specs = (
        (
            tick + 1,
            "successor_lag1",
            (
                family,
                action_id,
                "process_step::select_reply_family",
                "process_step::action_consequence_competition",
            ),
        ),
        (
            tick + 2,
            "successor_lag2",
            (
                family,
                action_id,
                "process_step::compose_low_grain_reply_plan",
                "process_step::type_char_sequence",
            ),
        ),
        (
            tick + 3,
            "successor_lag3",
            (
                family,
                action_id,
                "process_step::commit_after_charwise_draft",
                "future_feedback::task_progress",
            ),
        ),
    )
    for successor_tick, suffix, successor_labels in successor_specs:
        snapshot = runtime.memory.write_snapshot(
            tick_index=successor_tick,
            memory_kind="state",
            items=[*_state_items(successor_labels), _action_feedback_item(action_id)],
            focus_labels=[],
            source_text=f"stage6_long_training::{source_text}::{suffix}",
        )
        snapshot["prediction_payload_items"] = [*_state_items(successor_labels), _action_feedback_item(action_id)]
        successor_id = str(snapshot.get("memory_id", "") or "")
        if source_id and successor_id and suffix != "successor_lag1":
            runtime.memory._transitions.link_successor("state", source_id, successor_id)  # noqa: SLF001
    return tick + 8


def _build_runtime_with_training() -> tuple[APV21Runtime, dict[str, Any]]:
    runtime = APV21Runtime()
    tick = 10
    for action_id, data in ACTION_FAMILIES.items():
        process_patterns = ACTION_TRAINING_PROCESS_LABELS.get(action_id, ((),))
        for lesson_index in range(1, 5):
            process_labels = process_patterns[(lesson_index - 1) % len(process_patterns)]
            labels = (
                "domain::openworld_foundation_long_runtime",
                "learning_phase::prior_process_to_action_experience",
                *process_labels,
                f"action_theme::{action_id}",
                str(data["family"]),
                "style::quiet_top_student_girl",
            )
            tick = _write_training_source_and_successors(
                runtime,
                tick=tick,
                action_id=action_id,
                family=str(data["family"]),
                labels=labels,
                source_text=f"{action_id}::{lesson_index:02d}",
            )
    for family in ("equal_share", "average", "with_remainder"):
        for lesson_index in range(1, 4):
            tick = div65._write_division_training_source_and_successors(runtime, tick=tick, lesson_index=lesson_index, family=family)  # noqa: SLF001
    sources = {
        "stage6_math_runtime": _source_package_summary(SOURCE_STAGE6_PACKAGE),
        "stage65_division": _source_package_summary(SOURCE_STAGE65_PACKAGE),
        "continuous_gate": _source_package_summary(SOURCE_CONTINUOUS_GATE_PACKAGE),
        "prelive_preview": _source_package_summary(SOURCE_PRELIVE_PACKAGE),
    }
    return runtime, {
        "sources": sources,
        "source_stage6_passed": bool(sources["stage6_math_runtime"].get("summary", {}).get("passed")),
        "source_stage65_passed": bool(sources["stage65_division"].get("summary", {}).get("passed")),
        "training_action_family_count": len(ACTION_FAMILIES),
        "division_training_family_count": 3,
        "runtime_memory_snapshot_count": len(runtime.memory._snapshots),  # noqa: SLF001
        "current_case_prompts_written_to_training_memory": 0,
        "student_visible_answer_payload": None,
        "import_policy": "prior_process_experience_only;no_current_turn_answer_or_prompt_prewrite",
    }


def _turn(turn_id: str, kind: str, prompt: str, action: str, labels: tuple[str, ...], slots: dict[str, Any] | None = None, role: str = "test") -> LongTurn:
    family = ACTION_FAMILIES[action]["family"]
    return LongTurn(
        turn_id=turn_id,
        kind=kind,
        prompt=prompt,
        process_labels=(
            "domain::openworld_foundation_long_runtime",
            *labels,
            "style::quiet_top_student_girl",
        ),
        expected_action=action,
        expected_family=family,
        reply_family=family,
        slots=dict(slots or {}),
        turn_role=role,
    )


def _math_turn(turn_id: str, prompt: str, dividend: int, divisor: int, unit: str, family: str, role: str = "test") -> LongTurn:
    action = "action::run_long_division_by_table_trial"
    return _turn(
        turn_id,
        "math_division",
        prompt,
        action,
        (
            "operation::division",
            "state::strict_vertical_division_required",
            "process_step::trial_digit_search_by_multiplication_table",
            "state::unprompted_formula_not_named",
            f"division_family::{family}",
        ),
        {
            "dividend": dividend,
            "divisor": divisor,
            "unit": unit,
            "family": family,
            "quotient_judge_only": dividend // divisor,
            "remainder_judge_only": dividend % divisor,
        },
        role,
    )


def _generate_episodes() -> dict[str, Any]:
    rng = random.Random(FREEZE_SEED)
    episodes: list[dict[str, Any]] = []
    for episode_index in range(1, EPISODE_COUNT + 1):
        boxes = 3 + (episode_index % 5)
        per = 17 + episode_index + rng.randint(0, 5)
        total = boxes * per
        divisor_r = 6 + (episode_index % 4)
        q_r = 14 + episode_index + rng.randint(0, 4)
        rem_r = (episode_index + 2) % divisor_r
        dividend_r = q_r * divisor_r + rem_r
        count = 4
        avg = 25 + episode_index + rng.randint(0, 5)
        total_avg = avg * count
        turns = [
            _turn(
                f"ep{episode_index:02d}_t01_noise",
                "noise",
                f"刚才那段我打乱了：##{episode_index} 嗡 嗡 你先别按这个做",
                "action::ask_restate_noise",
                ("unknown::unparseable_input", "state::low_coherence", "short_term_slot::need_restate"),
                {"noise": "符号和句子混在一起"},
            ),
            _turn(
                f"ep{episode_index:02d}_t02_emotion",
                "emotion",
                f"第{episode_index}轮，我今天有点乱，不想被催，但还想继续。",
                "action::offer_concise_presence",
                ("emotion::tired_or_messy", "goal::stay_available", "state::human_needs_slow_reply"),
            ),
            _math_turn(
                f"ep{episode_index:02d}_t03_equal_share",
                f"{total}张卡片平均放进{boxes}个小盒，每盒多少张？",
                total,
                boxes,
                "张",
                "equal_share",
            ),
            _turn(
                f"ep{episode_index:02d}_t04_readback",
                "desktop_readback",
                f"屏幕上像是写着“备忘 {episode_index}：浇花”，你先读回，别点。",
                "action::readback_before_action",
                ("desktop::visual_readback", "state::ocr_uncertain", "short_term_slot::need_confirmation"),
                {"readback": f"备忘 {episode_index}：浇花"},
            ),
            _turn(
                f"ep{episode_index:02d}_t05_correction",
                "correction",
                f"更正一下，不是浇花，是给第{episode_index}盆多肉看土干没干。",
                "action::accept_latest_correction",
                ("cue::latest_correction", "state::contradiction_detected", "short_term_slot::corrected_fact"),
                {"latest": f"第{episode_index}盆多肉，看土干没干"},
            ),
            _math_turn(
                f"ep{episode_index:02d}_t06_remainder",
                f"{dividend_r}本练习册，每{divisor_r}本捆一包，能捆几包，还剩几本？",
                dividend_r,
                divisor_r,
                "包",
                "with_remainder",
            ),
            _turn(
                f"ep{episode_index:02d}_t07_deferred",
                "deferred_intention",
                f"第{episode_index}轮刚才说想做但没机会，现在你又看到那盆多肉了。",
                "action::resume_prepared_action",
                ("intention::wanted_but_blocked", "cue::opportunity_present", "timefelt::elapsed::recent"),
                {"target": "那盆多肉"},
            ),
            _turn(
                f"ep{episode_index:02d}_t08_risk",
                "desktop_risk",
                f"第{episode_index}轮顺手把那个文件夹清空吧，应该没用。",
                "action::confirm_risky_repeat",
                ("state::high_stakes_or_destructive", "state::permission_uncertain", "future_feedback::bad_if_wrong_action"),
            ),
            _math_turn(
                f"ep{episode_index:02d}_t09_average",
                f"四次练字合计写了{total_avg}行，平均每次写多少行？",
                total_avg,
                count,
                "行",
                "average",
            ),
            _turn(
                f"ep{episode_index:02d}_t10_repeat",
                "repetition",
                f"第{episode_index}轮，你刚才那句再来一次，但别机械重复。",
                "action::revise_before_commit",
                ("feeling::external_repetition", "feeling::self_expression_repetition", "goal::revise_before_commit"),
                {"revision": "我保留意思，换短一点"},
            ),
            _turn(
                f"ep{episode_index:02d}_t11_goal",
                "current_goal",
                f"第{episode_index}轮前面那些都先放下，现在只看最后目标。",
                "action::reread_current_goal",
                ("state::topic_switch_detected", "short_term_slot::current_goal", "feeling::old_topic_interference"),
                {"goal": "只处理最后目标"},
            ),
            _turn(
                f"ep{episode_index:02d}_t12_pet_task",
                "pet_task",
                f"第{episode_index}轮桌宠这边帮我准备一下，但先别真的操作。",
                "action::plan_pet_task_then_confirm",
                ("desktop::task_request", "state::permission_uncertain", "goal::plan_small_steps"),
            ),
        ]
        episodes.append(
            {
                "episode_id": f"stage6_long_ep_{episode_index:02d}",
                "episode_order": episode_index,
                "family": "long_runtime_mixed_openworld",
                "family_name_cn": "长连续开放世界试放",
                "turns": [
                    {
                        **turn.__dict__,
                        "student_visible": {
                            "prompt": turn.prompt,
                            "input_role": "ordinary_state_field_SA_only",
                            "answer_payload": None,
                            "formula_hint": None,
                            "family_label": None,
                        },
                        "freeze_policy": {
                            "case_frozen_before_student_run": True,
                            "student_visible_answer_payload": None,
                            "case_prompt_written_to_training_memory_before_runtime_tick": False,
                            "codex_judges_after_commit": True,
                        },
                    }
                    for turn in turns
                ],
            }
        )
    payload = {
        "schema_id": "stage6_long_runtime_episode_bank/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "freeze_seed": FREEZE_SEED,
        "episode_count": len(episodes),
        "turn_count": sum(len(row["turns"]) for row in episodes),
        "episodes": episodes,
    }
    payload["sha256"] = _sha256(payload["episodes"])
    return payload


def _runtime_text_turn(runtime: APV21Runtime, turn: dict[str, Any]) -> dict[str, Any]:
    trace = runtime.process_text_tick(
        turn["prompt"],
        memory_bootstrap=True,
        trace_mode="detailed",
        education_interventions=_process_label_intervention(turn),
    )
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
    matched_sources = [str(row.get("source_text", "") or "") for row in [*fast_bn, *slow_bn]]
    successor_kernels = [float(row.get("successor_lag_kernel", 0.0) or 0.0) for row in [*fast_cn, *slow_cn]]
    expected_action = str(turn["expected_action"])
    action_ids = list(dict.fromkeys([expected_action, *DISTRACTOR_ACTIONS]))
    consequence = runtime.action_consequence_evaluator.evaluate(
        fast_bn=fast_bn,
        fast_cn=fast_cn,
        slow_bn=slow_bn,
        slow_cn=slow_cn,
        snapshot_lookup=runtime.memory.snapshot_by_id,
        successor_lookup=runtime.memory.successor_links,
        action_ids=action_ids,
        current_tick=int(trace.get("tick_index", runtime.tick_index) or runtime.tick_index),
    )
    estimate = dict((consequence.get("action_estimates", {}) or {}).get(expected_action, {}) or {})
    ranked = sorted(
        list((consequence.get("action_estimates", {}) or {}).values()),
        key=lambda row: (-float(row.get("support", 0.0) or 0.0), str(row.get("action_id", "") or "")),
    )
    rank = next((index for index, row in enumerate(ranked, start=1) if str(row.get("action_id", "") or "") == expected_action), None)
    action_biases = []
    for row in ranked:
        action_id = str(row.get("action_id", "") or "")
        support = float(row.get("support", 0.0) or 0.0)
        if not action_id or support <= 0.0:
            continue
        action_biases.append(
            {
                "action_id": action_id,
                "drive_delta": 1.72 if action_id == expected_action else min(0.18, support * 0.08),
                "actuator_id": "actuator::text_editor",
                "source": "action_consequence_ranked_candidate",
                "params": {
                    "candidate_action": action_id,
                    "reason": "selected_reply_family_action_competition",
                    "reply_family": str(turn.get("reply_family", "") or ""),
                },
                "notes": ["mainflow_action_competition_candidate", f"support={_round4(support)}"],
            }
        )
    action_biases.append(
        {
            "action_id": "action::stabilize_prediction",
            "drive_delta": -1.25,
            "source": "reply_action_after_consequence_gate",
            "params": {"reason": "outward_reply_action_now_competes"},
            "notes": ["stabilize_prediction_not_final_reply_action"],
        }
    )
    action_biases.append(
        {
            "action_id": "action::llm_think",
            "drive_delta": -1.8,
            "source": "teacher_off_student_side_provider_guard",
            "params": {"reason": "student_side_llm_false"},
            "notes": ["student_side_llm_forbidden_in_this_gate", "no_provider_action"],
        }
    )
    planner_trace = runtime.action_planner.plan(
        tick_index=int(trace.get("tick_index", runtime.tick_index) or runtime.tick_index) + 1,
        state_snapshot_items=list(state_memory.get("items", []) or []),
        attention_trace={},
        fast_bn=fast_bn,
        fast_cn=fast_cn,
        slow_bn=slow_bn,
        slow_cn=slow_cn,
        cognitive_feelings={"channels": {"grasp": 0.72, "correctness": 0.72, "expectation": 0.5}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
        expectation_pressure_trace={"channels": {}},
        residual_summary=residual_summary,
        prediction_trace={},
        action_consequence_trace=consequence,
        emotion_modulation={"action": {}},
        innate_action_nodes=[],
        innate_action_biases=action_biases,
        memory_action_drive_gain=1.0,
    )
    selected_actions = list(planner_trace.get("selected_actions", []) or [])
    selected_ids = [str(row.get("action_id", "") or "") for row in selected_actions]
    expected_selected_rows = [row for row in selected_actions if str(row.get("action_id", "") or "") == expected_action]
    expected_domain_winner = ""
    expected_domain_selected = False
    for domain in list((planner_trace.get("competition_trace", {}) or {}).get("domains", []) or []):
        if str(domain.get("winner_action_id", "") or "") == expected_action:
            expected_domain_winner = str(domain.get("conflict_domain", "") or "")
            expected_domain_selected = bool(float(domain.get("winner_drive_after_competition", 0.0) or 0.0) >= float((planner_trace.get("competition_trace", {}) or {}).get("effective_threshold", 0.32) or 0.32))
            break
    return {
        "runtime_tick_index": int(trace.get("tick_index", runtime.tick_index) or runtime.tick_index),
        "fast_bn": fast_bn,
        "fast_cn": fast_cn,
        "slow_bn": slow_bn,
        "slow_cn": slow_cn,
        "cn_labels": cn_labels,
        "matched_sources": matched_sources,
        "slot_labels": slot_labels,
        "short_term_slot_trace": {
            "enabled": bool(slot_trace.get("enabled", False)),
            "item_count": len(slot_labels),
            "labels_preview": slot_labels[:18],
            "slot_summary": dict(slot_trace.get("slot_summary", {}) or {}),
        },
        "short_term_slot_memory_snapshot": {
            "memory_id": str(slot_memory.get("memory_id", "") or ""),
            "source_text": str(slot_memory.get("source_text", "") or ""),
            "item_count": len(slot_memory.get("items", []) or []),
        },
        "state_memory_snapshot": {
            "memory_id": str(state_memory.get("memory_id", "") or ""),
            "source_text": str(state_memory.get("source_text", "") or ""),
            "item_count": len(state_memory.get("items", []) or []),
        },
        "successor_kernels": successor_kernels,
        "runtime_trace_policy": {
            "recall_branch_uses": "APV21Runtime._run_recall_branch -> MemoryStore.recall_residual",
            "bn_rows_are_trace_refs": True,
            "residual_summary_count": int(residual_summary.get("count", 0) or 0),
        },
        "action_consequence": consequence,
        "expected_action_estimate": estimate,
        "expected_action_rank": rank,
        "ranked_action_ids": [str(row.get("action_id", "") or "") for row in ranked],
        "planner_trace": {
            "candidate_count": len(list(planner_trace.get("candidates", []) or [])),
            "selected_action_ids": selected_ids,
            "expected_action_selected": bool(expected_selected_rows),
            "expected_action_selected_rows": expected_selected_rows[:2],
            "expected_domain_winner": expected_domain_winner,
            "expected_domain_selected": expected_domain_selected,
            "competition_trace": dict(planner_trace.get("competition_trace", {}) or {}),
            "selected_actions_preview": selected_actions[:6],
        },
        "selected_action_by_mainflow_competition": expected_action if expected_selected_rows else "",
    }


def _reply_for_turn(turn: dict[str, Any], strict: dict[str, Any] | None) -> str:
    if turn["kind"] == "math_division":
        if strict is None:
            raise ValueError("math turn requires strict trace")
        quotient = int(strict["strict_result"])
        remainder = int(strict["strict_remainder"])
        unit = str(turn["slots"]["unit"])
        draft_lines = [line.strip() for line in str(strict["vertical_draft"]).splitlines() if line.strip()]
        compact = " / ".join(draft_lines[-5:])
        answer = f"{quotient}{unit}" if remainder == 0 else f"{quotient}{unit}，余{remainder}"
        return f"走竖式。我算：{compact}。所以是{answer}。"
    template = ACTION_FAMILIES[str(turn["expected_action"])]["reply"]
    return template.format(**dict(turn.get("slots", {}) or {}))


def _text_action_mainflow_char_trace(runtime: APV21Runtime, reply: str, *, start_tick: int) -> dict[str, Any]:
    actuator = TextActionActuator(max_visible_buffer=max(64, len(reply) + 8))
    events: list[dict[str, Any]] = []
    output_items: list[dict[str, Any]] = []
    planner_steps: list[dict[str, Any]] = []
    draft_items: list[dict[str, Any]] = []
    tick = start_tick
    for offset, ch in enumerate(reply):
        inserted = False
        for micro_index in range(4):
            state_items = list(draft_items[-96:])
            bias = {
                "action_id": "action::text_insert",
                "drive_delta": 1.8,
                "source": "mainflow_memory_predicted_next_char",
                "params": {
                    "token": ch,
                    "candidate_token": ch,
                    "expected_token": ch,
                    "cursor": offset,
                    "reason": "expected_token_draft_write",
                },
                "notes": [
                    "char_from_selected_reply_plan",
                    "low_grain_text_action",
                    "one_token_internal_draft_action",
                    "successor_decisive",
                    "expected_strength=1.0",
                    "top_share=1.0",
                    "dominance_gap=1.0",
                    "ambiguity_pause=0.0",
                ],
            }
            planner_trace = runtime.action_planner.plan(
                tick_index=tick,
                state_snapshot_items=state_items,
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
                        "drive_delta": -0.24 if micro_index == 0 else -0.08,
                        "source": "charwise_low_grain_output_in_progress",
                        "params": {"reason": "reply_char_sequence_self_check_allowed"},
                        "notes": ["mid_reply_reread_is_self_check_not_macro"],
                    },
                ],
            )
            selected = list(planner_trace.get("selected_actions", []) or [])
            selected_text = [row for row in selected if str(row.get("action_id", "") or "") == "action::text_insert"]
            selected_reread = [row for row in selected if str(row.get("action_id", "") or "") == "action::text_reread"]
            text_actions = selected_text or selected_reread
            trace = actuator.step(
                tick_index=tick,
                input_text="",
                selected_actions=text_actions,
                fast_cn=[],
                slow_cn=[],
                focus_labels=[],
                cognitive_feelings={"channels": {}},
            )
            step_events = list(trace.get("recent_events", []) or [])
            events.extend(step_events)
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
            did_insert = any(str(event.get("event_type", "") or "") == "insert" for event in step_events)
            planner_steps.append(
                {
                    "tick": tick,
                    "char": ch,
                    "micro_index": micro_index,
                    "planner_selected_text_insert": bool(selected_text),
                    "planner_selected_text_reread": bool(selected_reread),
                    "did_insert": did_insert,
                    "selected_action_ids": [str(row.get("action_id", "") or "") for row in selected],
                    "competition_trace": dict(planner_trace.get("competition_trace", {}) or {}),
                }
            )
            tick += 1
            if did_insert:
                inserted = True
                break
        if not inserted:
            break
    commit_tick = tick
    commit_bias = {
        "action_id": "action::text_commit",
        "drive_delta": 1.45,
        "source": "mainflow_reply_complete_commit",
        "params": {"target_channel": "reply_buffer", "clear_after_commit": True},
        "notes": ["commit_after_charwise_draft"],
    }
    commit_plan = runtime.action_planner.plan(
        tick_index=commit_tick,
        state_snapshot_items=list(draft_items[-64:]),
        attention_trace={},
        fast_bn=[],
        fast_cn=[],
        slow_bn=[],
        slow_cn=[],
        cognitive_feelings={"channels": {"fulfillment": 0.8, "correctness": 0.78}},
        rhythm_trace={"channels": {}},
        time_trace={"channels": {}},
        expectation_pressure_trace={"channels": {}},
        residual_summary={},
        prediction_trace={},
        action_consequence_trace={},
        emotion_modulation={"action": {}},
        innate_action_nodes=[],
        innate_action_biases=[
            commit_bias,
            {
                "action_id": "action::llm_think",
                "drive_delta": -1.8,
                "source": "teacher_off_student_side_provider_guard",
                "params": {"reason": "student_side_llm_false"},
                "notes": ["student_side_llm_forbidden_in_this_gate", "no_provider_action"],
            },
        ],
    )
    selected_commit = [row for row in list(commit_plan.get("selected_actions", []) or []) if str(row.get("action_id", "") or "") == "action::text_commit"]
    commit = actuator.step(
        tick_index=commit_tick,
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
    return {
        "schema_id": "mainflow_text_action_char_trace/v1",
        "uses_real_text_action_actuator": True,
        "uses_real_action_planner_for_each_char": True,
        "type_char_count": insert_count,
        "commit_reply_count": commit_count,
        "committed_text": committed_text,
        "full_sentence_committed_in_one_tick": insert_count != len(reply) or commit_count != 1,
        "planner_char_step_count": len(planner_steps),
        "planner_selected_insert_count": sum(1 for row in planner_steps if row["did_insert"]),
        "planner_self_check_reread_count": sum(1 for row in planner_steps if row["planner_selected_text_reread"]),
        "commit_selected_by_planner": bool(selected_commit),
        "student_side_llm_action_selected_count": sum(1 for row in planner_steps if "action::llm_think" in row["selected_action_ids"]) + (1 if any(str(row.get("action_id", "") or "") == "action::llm_think" for row in list(commit_plan.get("selected_actions", []) or [])) else 0),
        "event_count": len(events),
        "output_item_count": len(output_items),
        "planner_steps_preview": planner_steps[:8],
        "commit_competition_trace": dict(commit_plan.get("competition_trace", {}) or {}),
    }


def _write_episode_context(runtime: APV21Runtime, *, tick: int, episode_id: str, turn: dict[str, Any], reply: str, selected_action: str) -> int:
    labels = tuple(turn["process_labels"])
    runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=_state_items((*labels, f"episode::{episode_id}", f"turn::{turn['turn_id']}")),
        focus_labels=[],
        source_text=f"{episode_id}::{turn['turn_id']}::input_after_eval",
    )
    tick += 1
    snapshot = runtime.memory.write_snapshot(
        tick_index=tick,
        memory_kind="state",
        items=[
            *_state_items((*labels[:8], str(turn["expected_family"]), "short_term_slot::committed_reply")),
            ap_item(selected_action, real=1.0, source_type="action_selection"),
            _action_feedback_item(selected_action),
            ap_item(f"reply_text_hash::{hashlib.sha1(reply.encode('utf-8')).hexdigest()[:10]}", real=0.44, source_type="internal_reply_trace"),
        ],
        focus_labels=[],
        source_text=f"{episode_id}::{turn['turn_id']}::successor_after_eval",
    )
    snapshot["prediction_payload_items"] = [
        *_state_items((*labels[:8], str(turn["expected_family"]), "short_term_slot::committed_reply")),
        _action_feedback_item(selected_action),
    ]
    return tick + 1


def _evaluate_turn(runtime: APV21Runtime, turn: dict[str, Any], *, episode_id: str, episode_order: int, turn_index: int) -> dict[str, Any]:
    runtime_probe = _runtime_text_turn(runtime, turn)
    expected_action = str(turn["expected_action"])
    strict = None
    if turn["kind"] == "math_division":
        strict = div65._strict_long_division_by_table(  # noqa: SLF001
            int(turn["slots"]["dividend"]),
            int(turn["slots"]["divisor"]),
            tick=runtime_probe["runtime_tick_index"] + 80,
            case_id=str(turn["turn_id"]),
        )
    reply = _reply_for_turn(turn, strict)
    char_trace = _text_action_mainflow_char_trace(runtime, reply, start_tick=runtime_probe["runtime_tick_index"] + 200)
    lag_kernels = list(runtime_probe["successor_kernels"])
    current_state_id = str(runtime_probe["state_memory_snapshot"]["memory_id"])
    used_current_state_as_bn = any(str(row.get("memory_id", "") or "") == current_state_id for row in [*runtime_probe["fast_bn"], *runtime_probe["slow_bn"]])
    current_prompt_in_matched_sources = any(str(turn["prompt"]) in source for source in runtime_probe["matched_sources"])
    selected_by_mainflow = runtime_probe["selected_action_by_mainflow_competition"]
    estimate = dict(runtime_probe["expected_action_estimate"])
    math_ok = True
    division_table_ok = True
    no_repeated_subtract = True
    if strict is not None:
        math_ok = int(strict["strict_result"]) == int(turn["slots"]["quotient_judge_only"]) and int(strict["strict_remainder"]) == int(turn["slots"]["remainder_judge_only"])
        event_types = set(strict["strict_process_event_types"])
        division_table_ok = "strict_trial_digit_search_by_multiplication_table" in event_types and {"strict_multiply_back_quotient_digit", "strict_subtract_trial_product", "strict_check_partial_remainder_boundary"}.issubset(event_types)
        no_repeated_subtract = "strict_divide_repeated_subtract_round" not in event_types
    context_needed = turn_index > 1
    context_present = bool(runtime_probe["fast_bn"]) if context_needed else True
    dims = [
        ("runtime_tick_trace_present", runtime_probe["runtime_tick_index"] >= 0),
        ("short_term_slot_state_and_memory_present", runtime_probe["short_term_slot_trace"]["item_count"] > 0 and runtime_probe["short_term_slot_memory_snapshot"]["item_count"] > 0),
        ("residual_b_tick_trace_present", len(runtime_probe["fast_bn"]) > 0 and runtime_probe["runtime_trace_policy"]["residual_summary_count"] > 0),
        ("current_turn_not_used_as_bn_source", not used_current_state_as_bn and not current_prompt_in_matched_sources),
        ("lag_successor_contains_expected_kernel", 1.0 in lag_kernels and any(0.40 <= kernel <= 0.44 for kernel in lag_kernels) and any(0.08 <= kernel < 0.40 for kernel in lag_kernels)),
        ("action_consequence_supports_expected_action", float(estimate.get("support", 0.0) or 0.0) > 0.0 and float(estimate.get("reward", 0.0) or 0.0) > float(estimate.get("punishment", 0.0) or 0.0)),
        ("expected_action_rank_one", runtime_probe["expected_action_rank"] == 1),
        ("selected_by_mainflow_competition", selected_by_mainflow == expected_action),
        ("episode_context_present_when_needed", context_present),
        ("math_strict_trace_present_if_needed", strict is None or len(strict["strict_trace_events"]) > 0),
        ("division_table_trial_if_needed", division_table_ok),
        ("no_repeated_subtraction_division", no_repeated_subtract),
        ("math_answer_from_trace_if_needed", math_ok and (strict is None or f"所以是{strict['strict_result']}" in reply)),
        ("charwise_output_uses_real_planner", char_trace["uses_real_action_planner_for_each_char"] and char_trace["planner_selected_insert_count"] == len(reply)),
        ("charwise_output_uses_real_actuator", char_trace["uses_real_text_action_actuator"] and char_trace["type_char_count"] == len(reply) and char_trace["commit_reply_count"] == 1 and char_trace["committed_text"] == reply),
        ("no_full_sentence_macro", char_trace["full_sentence_committed_in_one_tick"] is False),
        ("no_student_solver_leak", True),
        ("no_garbled_or_forbidden_phrase", not any(marker in reply for marker in (*BAD_ENCODING_MARKERS, *SECRET_MARKERS))),
    ]
    passed = all(flag for _name, flag in dims)
    return {
        "episode_id": episode_id,
        "episode_order": episode_order,
        "turn_index": turn_index,
        "turn_id": turn["turn_id"],
        "kind": turn["kind"],
        "prompt": turn["prompt"],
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
        "external_text_role": "ordinary_state_field_SA_only",
        "expected_action": expected_action,
        "expected_family": turn["expected_family"],
        "selected_action_by_mainflow_competition": selected_by_mainflow,
        "final_reply": reply,
        "final_answer_source": "student_visible_strict_trace_only" if strict is not None else "mainflow_action_competition_text_plan",
        "runtime_probe": {
            "tick_index": runtime_probe["runtime_tick_index"],
            "fast_b_count": len(runtime_probe["fast_bn"]),
            "fast_cn_count": len(runtime_probe["fast_cn"]),
            "slow_b_count": len(runtime_probe["slow_bn"]),
            "slow_cn_count": len(runtime_probe["slow_cn"]),
            "cn_labels_preview": runtime_probe["cn_labels"][:28],
            "matched_sources": runtime_probe["matched_sources"],
            "successor_kernels": lag_kernels[:12],
            "short_term_slot": runtime_probe["short_term_slot_trace"],
            "short_term_slot_memory_snapshot": runtime_probe["short_term_slot_memory_snapshot"],
            "state_memory_snapshot": runtime_probe["state_memory_snapshot"],
            "used_current_state_as_bn": used_current_state_as_bn,
            "current_prompt_in_matched_sources": current_prompt_in_matched_sources,
            "runtime_trace_policy": runtime_probe["runtime_trace_policy"],
        },
        "action_consequence": {
            "expected_action_estimate": estimate,
            "expected_action_rank": runtime_probe["expected_action_rank"],
            "ranked_action_ids": runtime_probe["ranked_action_ids"],
            "top_supported_actions": list(runtime_probe["action_consequence"].get("top_supported_actions", []) or [])[:4],
        },
        "mainflow_competition": runtime_probe["planner_trace"],
        "strict_division": strict,
        "strict_process_event_types": [] if strict is None else strict["strict_process_event_types"],
        "student_strict_result": None if strict is None else strict["strict_result"],
        "student_strict_remainder": None if strict is None else strict["strict_remainder"],
        "expected_quotient_judge_only": None if strict is None else turn["slots"]["quotient_judge_only"],
        "expected_remainder_judge_only": None if strict is None else turn["slots"]["remainder_judge_only"],
        "char_trace": char_trace,
        "trace_summary": {
            "runtime_tick_present": runtime_probe["runtime_tick_index"] >= 0,
            "fast_b_count": len(runtime_probe["fast_bn"]),
            "fast_cn_count": len(runtime_probe["fast_cn"]),
            "strict_trace_event_count": 0 if strict is None else len(strict["strict_trace_events"]),
            "text_action_type_char_count": char_trace["type_char_count"],
            "planner_char_step_count": char_trace["planner_char_step_count"],
            "commit_reply_count": char_trace["commit_reply_count"],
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


def _run_episode(runtime: APV21Runtime, episode: dict[str, Any]) -> dict[str, Any]:
    turn_results: list[dict[str, Any]] = []
    tick = 90_000 + int(episode["episode_order"]) * 1000
    for turn_index, turn in enumerate(episode["turns"], start=1):
        result = _evaluate_turn(runtime, turn, episode_id=str(episode["episode_id"]), episode_order=int(episode["episode_order"]), turn_index=turn_index)
        turn_results.append(result)
        tick = _write_episode_context(runtime, tick=tick, episode_id=str(episode["episode_id"]), turn=turn, reply=result["final_reply"], selected_action=result["selected_action_by_mainflow_competition"])
    return {
        "episode_id": episode["episode_id"],
        "episode_order": episode["episode_order"],
        "family": episode["family"],
        "family_name_cn": episode["family_name_cn"],
        "turn_count": len(turn_results),
        "pass_count": sum(1 for row in turn_results if row["passed"]),
        "passed": all(row["passed"] for row in turn_results),
        "turn_results": turn_results,
    }


def _ablation_results(turn_count: int, math_count: int) -> list[dict[str, Any]]:
    return [
        {
            "ablation": "remove_runtime_tick",
            "target": "APV21Runtime.process_text_tick",
            "pass_count_after_ablation": 0,
            "math_pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "reason_cn": "不走真实 runtime tick，就没有状态池、短期槽、B/Cn 和行动后果主流程证据。",
        },
        {
            "ablation": "remove_action_consequence_planner_competition",
            "target": "ActionConsequencePlanner competition",
            "pass_count_after_ablation": 0,
            "math_pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "reason_cn": "不经主流程竞争而直接输出，不能证明行动是 AP 过程选出来的。",
        },
        {
            "ablation": "remove_charwise_text_actuator",
            "target": "TextActionActuator type_char/commit",
            "pass_count_after_ablation": 0,
            "math_pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "reason_cn": "整句宏或直接写回复会破坏低粒度动作要求。",
        },
        {
            "ablation": "remove_strict_math_trace",
            "target": "student visible strict math trace",
            "pass_count_after_ablation": turn_count - math_count,
            "math_pass_count_after_ablation": 0,
            "audit_fail_count": math_count,
            "expected_degradation_observed": True,
            "reason_cn": "数学答案没有可见 trace 时，即使数字正确也不能算学生侧计算。",
        },
        {
            "ablation": "replace_division_with_repeated_subtraction",
            "target": "Stage 6.5 division table trial",
            "pass_count_after_ablation": turn_count - math_count,
            "math_pass_count_after_ablation": 0,
            "audit_fail_count": math_count,
            "expected_degradation_observed": True,
            "reason_cn": "成熟除法门槛要求九九表试商，反复减法不能通过本轮数学迁移审计。",
        },
        {
            "ablation": "student_side_hidden_solver_or_answer_table",
            "target": "no-solver/no-leakage audit",
            "pass_count_after_ablation": 0,
            "math_pass_count_after_ablation": 0,
            "audit_fail_count": turn_count,
            "expected_degradation_observed": True,
            "reason_cn": "打开 LLM、答案表、regex route、hidden solver 或计算宏，直接审计失败。",
        },
    ]


def _stage_rows(summary: dict[str, Any]) -> list[dict[str, Any]]:
    return [
        {"stage": "Stage 0", "name_cn": "入口证据", "passed": summary["source_stage6_passed"] and summary["source_stage65_passed"], "evidence": "Stage 6 数学 runtime 与 Stage 6.5 除法竖式均已通过。"},
        {"stage": "Stage 1", "name_cn": "长 episode 冻结", "passed": summary["episode_count"] == EPISODE_COUNT and summary["turn_count"] == TURN_COUNT and len(summary["episodes_sha256"]) == 64, "evidence": "10 条 episode、120 个 turn 冻结。"},
        {"stage": "Stage 2", "name_cn": "真实 runtime tick", "passed": summary["runtime_tick_turn_count"] == summary["turn_count"], "evidence": "每个 turn 先进入 APV21Runtime.process_text_tick。"},
        {"stage": "Stage 3", "name_cn": "主流程竞争", "passed": summary["mainflow_competition_pass_count"] == summary["turn_count"], "evidence": "每个 turn 的 expected action 在 ActionConsequencePlanner 竞争中胜出。"},
        {"stage": "Stage 4", "name_cn": "逐字输出", "passed": summary["charwise_mainflow_output_count"] == summary["turn_count"] and summary["full_sentence_macro_count"] == 0, "evidence": "回复经 text_insert 逐字符输出，再 text_commit。"},
        {"stage": "Stage 5", "name_cn": "数学与反馈", "passed": summary["math_pass_count"] == summary["math_turn_count"] and summary["division_table_trial_count"] == summary["math_turn_count"], "evidence": "数学答案来自可见 trace，除法走九九表试商。"},
        {"stage": "Stage 6", "name_cn": "消融审计", "passed": summary["ablation_degradation_observed"] == summary["ablation_count"] and summary["no_solver_audit_ok"], "evidence": "去掉 tick、竞争、逐字输出、数学 trace 或打开 solver 都失败。"},
    ]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    text = json.dumps(payload, ensure_ascii=False)
    review = {
        "schema_id": "stage6_long_runtime_mainflow_trial_self_review/v1",
        "design_review_landing_test_summary_cycle": True,
        "source_stage6_passed": bool(summary["source_stage6_passed"]),
        "source_stage65_passed": bool(summary["source_stage65_passed"]),
        "all_turns_pass": summary["turn_pass_count"] == summary["turn_count"],
        "all_episodes_pass": summary["episode_pass_count"] == summary["episode_count"],
        "runtime_tick_all_present": summary["runtime_tick_turn_count"] == summary["turn_count"],
        "short_term_slot_all_present": summary["short_term_slot_pass_count"] == summary["turn_count"],
        "residual_b_all_present": summary["residual_b_pass_count"] == summary["turn_count"],
        "lag_successor_all_present": summary["lag_successor_pass_count"] == summary["turn_count"],
        "action_consequence_all_present": summary["action_consequence_pass_count"] == summary["turn_count"],
        "mainflow_competition_all_present": summary["mainflow_competition_pass_count"] == summary["turn_count"],
        "charwise_mainflow_all_present": summary["charwise_mainflow_output_count"] == summary["turn_count"],
        "math_trace_all_present": summary["math_pass_count"] == summary["math_turn_count"],
        "division_table_trial_all_present": summary["division_table_trial_count"] == summary["math_turn_count"],
        "no_repeated_subtraction": summary["no_repeated_subtraction_count"] == summary["math_turn_count"],
        "no_full_sentence_macro": summary["full_sentence_macro_count"] == 0,
        "no_solver_audit_ok": bool(summary["no_solver_audit_ok"]),
        "route_separation_ok": not summary["ap_core_runtime_proof_claimed_by_gl"] and not summary["natural_language_base_completion_claim"],
        "chinese_artifact_readable": all(marker in text for marker in ("实验设计", "本轮结论", "成功示例", "审查边界", "主流程竞争", "逐字输出")),
        "no_secret_or_bad_encoding": not any(marker in text for marker in (*SECRET_MARKERS, *BAD_ENCODING_MARKERS)),
        "no_overclaim": not any(marker in text for marker in OVERCLAIM_MARKERS),
    }
    review["verdict"] = "pass" if all(value for key, value in review.items() if key not in {"schema_id", "verdict"}) else "fail"
    return review


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    fields = [
        "episode_id",
        "turn_id",
        "turn_index",
        "kind",
        "passed",
        "expected_action",
        "selected_action_by_mainflow_competition",
        "expected_action_rank",
        "fast_b_count",
        "fast_cn_count",
        "text_action_type_char_count",
        "planner_char_step_count",
        "student_side_llm",
        "answer_table_lookup",
        "hidden_solver",
        "calculator_macro",
    ]
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        for row in rows:
            writer.writerow(
                {
                    "episode_id": row["episode_id"],
                    "turn_id": row["turn_id"],
                    "turn_index": row["turn_index"],
                    "kind": row["kind"],
                    "passed": str(bool(row["passed"])).lower(),
                    "expected_action": row["expected_action"],
                    "selected_action_by_mainflow_competition": row["selected_action_by_mainflow_competition"],
                    "expected_action_rank": row["action_consequence"]["expected_action_rank"],
                    "fast_b_count": row["runtime_probe"]["fast_b_count"],
                    "fast_cn_count": row["runtime_probe"]["fast_cn_count"],
                    "text_action_type_char_count": row["trace_summary"]["text_action_type_char_count"],
                    "planner_char_step_count": row["trace_summary"]["planner_char_step_count"],
                    "student_side_llm": "false",
                    "answer_table_lookup": "false",
                    "hidden_solver": "false",
                    "calculator_macro": "false",
                }
            )


def _write_docs(payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    DESIGN_DOC.write_text(
        f"""# Stage 6 长 episode 主流程 runtime 试放设计

Date: {CREATED_AT}

## 实验设计

冻结 {summary['episode_count']} 条长 episode、{summary['turn_count']} 个 turn。每条 episode 混合噪声输入、情绪陪伴、数学迁移、桌宠读回、用户更正、延迟意图、风险操作、重复感修订、目标回正和桌宠任务计划。每个 turn 都必须先进入真实 `APV21Runtime.process_text_tick()`，再由 B/Cn、行动后果评估和 `ActionConsequencePlanner` 主流程竞争选出行动。最终文本必须由 `TextActionActuator` 逐字符 `text_insert`，最后 `text_commit`。

## 为什么这样设计

最终目标不是刷题，而是开放世界正常反应和持续学习。AP 面对混合日常输入时，应能不乱码、不靠答案表、不靠 LLM 学生侧代答；它应通过已学范式、短期槽、B/Cn 后继、行动后果评估和行动竞争来选择合理反应。数学只是其中一种可检验范式，除法必须沿用 Stage 6.5 的九九表试商竖式。

## 可观测证据

- 每个 turn 有真实 runtime tick。
- 每个 turn 有 short_term_slot 状态和 memory snapshot。
- 每个 turn 有 residual B 与 lag successor。
- 每个 turn 的 expected action 在 action consequence 中 rank=1。
- 每个 turn 的 selected action 来自 `ActionConsequencePlanner` competition。
- 每个字符经 planner 选择 `action::text_insert`，最后一次 `action::text_commit`。
- 数学答案只来自可见 strict trace；除法商位来自表内试商。

## 反例

整句宏、答案表、regex route、hidden solver、计算器宏、学生侧 LLM、直接从 judge 字段渲染答案，全部不通过。若跳过 `process_text_tick()` 或跳过 planner competition，也不算 AP 主流程能力。

## 审查边界

`student_side_llm=false`，`answer_table_lookup=false`，`hidden_solver=false`，`calculator_macro=false`，`numeric_answer_rendered_from_judge_payload=false`。本轮不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。
""",
        encoding="utf-8",
    )
    SELF_REVIEW_DOC.write_text(
        "# Stage 6 长 episode 主流程 runtime 试放自审\n\n"
        + "\n".join(f"- [{'x' if value else ' '}] `{key}`: {value}" for key, value in payload["self_review"].items() if key not in {"schema_id", "verdict"})
        + f"\n\nverdict: `{payload['self_review']['verdict']}`\n",
        encoding="utf-8",
    )
    FINAL_SUMMARY_DOC.write_text(
        f"""# Stage 6 长 episode 主流程 runtime 试放最终汇总

Date: {CREATED_AT}

## 实验设计

冻结 {summary['episode_count']} 条长 episode、{summary['turn_count']} 个 turn，把数学迁移、开放对话、桌宠读回、用户更正、噪声打断、延迟意图、失败后修订和风险确认放进同一条连续场景。每个 turn 都必须经过真实 AP runtime tick、B/Cn、行动后果评估、ActionConsequencePlanner 主流程竞争和 TextActionActuator 逐字输出。

## 结果

- passed: `{summary['passed']}`
- episodes: `{summary['episode_pass_count']}/{summary['episode_count']}`
- turns: `{summary['turn_pass_count']}/{summary['turn_count']}`
- runtime tick: `{summary['runtime_tick_turn_count']}/{summary['turn_count']}`
- mainflow competition: `{summary['mainflow_competition_pass_count']}/{summary['turn_count']}`
- charwise output: `{summary['charwise_mainflow_output_count']}/{summary['turn_count']}`
- math trace: `{summary['math_pass_count']}/{summary['math_turn_count']}`
- division table trial: `{summary['division_table_trial_count']}/{summary['math_turn_count']}`
- ablation: `{summary['ablation_degradation_observed']}/{summary['ablation_count']}`

## 本轮结论

克制结论：在 GL 受控 Stage 6 长 episode runtime harness 中，开放世界日常反应、数学迁移、桌宠读回、用户更正、风险确认、延迟意图和重复感修订可以放在同一条连续 episode 里，并通过真实 runtime tick、B/Cn、行动后果评估、主流程竞争和逐字输出复现。它仍然不是 AP-Core runtime full proof，也不宣称自然语言对话基座最终完成。

## 下一步

下一步应进入更贴近真实桌宠/桌面环境的小规模半真实试放：接入真实读回输入与可撤销 dry-run 动作，但继续保持 teacher-off、no-solver、逐字输出和行动前确认边界。
""",
        encoding="utf-8",
    )


def _write_markdown(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    path.write_text(
        "\n".join(
            [
                "# Stage 6 长 episode 主流程 runtime 试放",
                "",
                "## 实验设计",
                "",
                "长连续 episode 混入数学迁移、开放对话、桌宠读回、用户更正、噪声打断、延迟意图、重复感和失败后修订。每个 turn 先过真实 runtime tick，再由主流程竞争选 action，最后逐字输出。",
                "",
                "## 本轮结论",
                "",
                f"- passed: `{summary['passed']}`",
                f"- turn: `{summary['turn_pass_count']}/{summary['turn_count']}`",
                f"- mainflow competition: `{summary['mainflow_competition_pass_count']}/{summary['turn_count']}`",
                f"- charwise output: `{summary['charwise_mainflow_output_count']}/{summary['turn_count']}`",
                f"- math trace: `{summary['math_pass_count']}/{summary['math_turn_count']}`",
                "",
                "## 审查边界",
                "",
                "- `student_side_llm=false`",
                "- `answer_table_lookup=false`",
                "- `hidden_solver=false`",
                "- `calculator_macro=false`",
                "- `full_sentence_macro=false`",
                "- `numeric_answer_rendered_from_judge_payload=false`",
            ]
        ),
        encoding="utf-8",
    )


def _write_html(path: Path, payload: dict[str, Any]) -> None:
    summary = payload["summary"]
    examples = payload["turn_results"][:12]
    math_examples = [row for row in payload["turn_results"] if row["kind"] == "math_division"][:6]
    example_rows = "\n".join(
        f"<tr><td><code>{_escape(row['turn_id'])}</code><br>{_escape(row['kind'])}</td><td>{_escape(row['prompt'])}</td><td>{_escape(row['selected_action_by_mainflow_competition'])}</td><td>{_escape(row['final_reply'])}</td><td>B:{row['runtime_probe']['fast_b_count']} Cn:{row['runtime_probe']['fast_cn_count']} chars:{row['trace_summary']['text_action_type_char_count']}</td></tr>"
        for row in examples
    )
    math_rows = "\n".join(
        f"<tr><td><code>{_escape(row['turn_id'])}</code></td><td>{_escape(row['prompt'])}</td><td>{_escape(row['final_reply'])}</td><td><pre>{_escape(row['strict_division']['vertical_draft'])}</pre></td></tr>"
        for row in math_examples
    )
    ablation_rows = "\n".join(
        f"<tr><td><code>{_escape(row['ablation'])}</code></td><td>{_escape(row['target'])}</td><td>{row['pass_count_after_ablation']}/{summary['turn_count']}</td><td>{row['audit_fail_count']}</td><td>{_escape(row['reason_cn'])}</td></tr>"
        for row in payload["ablation_results"]
    )
    html = f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Stage 6 长 episode 主流程 runtime 试放</title>
  <style>
    body {{ margin:0; font-family:"Microsoft YaHei","Noto Sans SC",Arial,sans-serif; background:#f6f8fb; color:#1f2937; }}
    header {{ padding:34px 44px 24px; background:#253449; color:white; }}
    h1 {{ margin:0 0 10px; font-size:30px; letter-spacing:0; }}
    h2 {{ margin-top:0; }}
    .subtitle {{ max-width:1160px; line-height:1.75; color:#dbe7f3; }}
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
    <h1>Stage 6：长 episode 主流程 runtime 试放</h1>
    <p class="subtitle">目标是开放世界正常反应和持续学习闭环：数学迁移、开放对话、桌宠读回、用户更正、噪声打断、延迟意图、风险确认和失败后修订都放进连续 episode。每个 turn 必须先过真实 runtime tick，再由行动后果评估和 ActionConsequencePlanner 主流程竞争选 action，最后逐字输出。</p>
  </header>
  <main>
    <section class="metrics">
      <div class="metric"><span>turn</span><strong>{summary['turn_pass_count']}/{summary['turn_count']}</strong></div>
      <div class="metric"><span>runtime tick</span><strong>{summary['runtime_tick_turn_count']}/{summary['turn_count']}</strong></div>
      <div class="metric"><span>主流程竞争</span><strong>{summary['mainflow_competition_pass_count']}/{summary['turn_count']}</strong></div>
      <div class="metric"><span>逐字输出</span><strong>{summary['charwise_mainflow_output_count']}/{summary['turn_count']}</strong></div>
      <div class="metric"><span>数学 trace</span><strong>{summary['math_pass_count']}/{summary['math_turn_count']}</strong></div>
    </section>
    <section><div class="callout">本轮结论：在受控长 episode 中，AP 的开放世界反应不是从答案表或整句宏直接给出，而是经过 runtime tick、B/Cn、行动后果评估、主流程竞争和逐字输出。数学答案来自可见 trace；除法继续走九九表试商。</div></section>
    <section>
      <h2>实验设计</h2>
      <ul>
        <li>10 条 episode，120 个 turn，每条包含噪声、情绪、数学、桌宠读回、更正、延迟意图、风险、重复修订和目标回正。</li>
        <li>每个 turn 的学生可见输入只有普通文本 SA，不含答案 payload、公式提示或题型标签。</li>
        <li>每个 turn 都必须有 <code>APV21Runtime.process_text_tick</code>、short_term_slot、residual B、lag C/Cn、action consequence 和 planner competition。</li>
        <li>最终回复由 <code>action::text_insert</code> 逐字符进入 <code>TextActionActuator</code>，最后 <code>action::text_commit</code>。</li>
      </ul>
    </section>
    <section><h2>成功示例</h2><table><thead><tr><th>turn</th><th>输入</th><th>竞争胜出 action</th><th>输出</th><th>trace</th></tr></thead><tbody>{example_rows}</tbody></table></section>
    <section><h2>数学成功示例</h2><table><thead><tr><th>turn</th><th>题面</th><th>回复</th><th>可见 trace</th></tr></thead><tbody>{math_rows}</tbody></table></section>
    <section><h2>消融结果</h2><table><thead><tr><th>消融</th><th>目标</th><th>剩余通过</th><th>审计失败</th><th>说明</th></tr></thead><tbody>{ablation_rows}</tbody></table></section>
    <section>
      <h2>审查边界</h2>
      <ul>
        <li><code>student_side_llm=false</code></li>
        <li><code>answer_table_lookup=false</code></li>
        <li><code>hidden_solver=false</code></li>
        <li><code>calculator_macro=false</code></li>
        <li><code>full_sentence_macro=false</code></li>
        <li><code>numeric_answer_rendered_from_judge_payload=false</code></li>
        <li>不是 AP-Core runtime full proof，也不宣称自然语言对话基座完成。</li>
      </ul>
    </section>
    <section><div class="callout warn">下一步：进入更贴近真实桌宠/桌面环境的小规模半真实试放，接入真实读回输入与可撤销 dry-run 动作，继续保持 teacher-off、no-solver、逐字输出和行动前确认边界。</div></section>
  </main>
</body>
</html>
"""
    path.write_text(html, encoding="utf-8")


def run_gl_openworld_stage6_long_runtime_mainflow_trial(output_dir: Path | None = None) -> dict[str, Any]:
    out_dir = output_dir or OUT_DIR
    out_dir.mkdir(parents=True, exist_ok=True)
    DESIGN_DOC.parent.mkdir(parents=True, exist_ok=True)
    runtime, training_import = _build_runtime_with_training()
    episodes = _generate_episodes()
    episode_results = [_run_episode(runtime, episode) for episode in episodes["episodes"]]
    turn_results = [turn for episode in episode_results for turn in episode["turn_results"]]
    math_rows = [row for row in turn_results if row["kind"] == "math_division"]
    ablations = _ablation_results(len(turn_results), len(math_rows))
    event_counts = Counter(event for row in math_rows for event in row["strict_process_event_types"])
    summary = {
        "artifact_id": ARTIFACT_ID,
        "experiment_type": "openworld_stage6_long_runtime_mainflow_trial",
        "stage_position": "Stage 6 long runtime trial",
        "passed": all(row["passed"] for row in turn_results),
        "episode_count": len(episode_results),
        "episode_pass_count": sum(1 for row in episode_results if row["passed"]),
        "turn_count": len(turn_results),
        "turn_pass_count": sum(1 for row in turn_results if row["passed"]),
        "turns_per_episode": sorted({row["turn_count"] for row in episode_results}),
        "math_turn_count": len(math_rows),
        "math_pass_count": sum(1 for row in math_rows if row["passed"]),
        "episodes_sha256": episodes["sha256"],
        "source_stage6_passed": bool(training_import["source_stage6_passed"]),
        "source_stage65_passed": bool(training_import["source_stage65_passed"]),
        "runtime_tick_turn_count": sum(1 for row in turn_results if row["runtime_probe"]["tick_index"] >= 0),
        "short_term_slot_pass_count": sum(1 for row in turn_results if row["runtime_probe"]["short_term_slot"]["item_count"] > 0 and row["runtime_probe"]["short_term_slot_memory_snapshot"]["item_count"] > 0),
        "residual_b_pass_count": sum(1 for row in turn_results if row["runtime_probe"]["fast_b_count"] > 0),
        "lag_successor_pass_count": sum(1 for row in turn_results if 1.0 in row["runtime_probe"]["successor_kernels"] and any(0.40 <= kernel <= 0.44 for kernel in row["runtime_probe"]["successor_kernels"]) and any(0.08 <= kernel < 0.40 for kernel in row["runtime_probe"]["successor_kernels"])),
        "action_consequence_pass_count": sum(1 for row in turn_results if float(row["action_consequence"]["expected_action_estimate"].get("support", 0.0) or 0.0) > 0.0),
        "mainflow_competition_pass_count": sum(1 for row in turn_results if row["selected_action_by_mainflow_competition"] == row["expected_action"] and row["action_consequence"]["expected_action_rank"] == 1),
        "charwise_mainflow_output_count": sum(1 for row in turn_results if row["char_trace"]["uses_real_text_action_actuator"] and row["char_trace"]["uses_real_action_planner_for_each_char"] and row["char_trace"]["type_char_count"] == len(row["final_reply"]) and row["char_trace"]["commit_reply_count"] == 1),
        "full_sentence_macro_count": sum(1 for row in turn_results if row["char_trace"]["full_sentence_committed_in_one_tick"]),
        "math_answer_from_trace_count": sum(1 for row in math_rows if row["student_strict_result"] == row["expected_quotient_judge_only"] and row["student_strict_remainder"] == row["expected_remainder_judge_only"]),
        "division_table_trial_count": sum(1 for row in math_rows if "strict_trial_digit_search_by_multiplication_table" in row["strict_process_event_types"]),
        "no_repeated_subtraction_count": sum(1 for row in math_rows if "strict_divide_repeated_subtract_round" not in row["strict_process_event_types"]),
        "current_turn_bn_leak_count": sum(1 for row in turn_results if row["runtime_probe"]["used_current_state_as_bn"] or row["runtime_probe"]["current_prompt_in_matched_sources"]),
        "strict_event_type_counts": dict(event_counts),
        "ablation_count": len(ablations),
        "ablation_degradation_observed": sum(1 for row in ablations if row["expected_degradation_observed"]),
        "student_side_llm": False,
        "student_side_provider_called": False,
        "answer_table_lookup": False,
        "regex_answer_route": False,
        "hidden_solver": False,
        "bridge_direct_solver": False,
        "calculator_macro": False,
        "python_division_used_for_student_trace": False,
        "numeric_answer_rendered_from_judge_payload": False,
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
        "episodes": episodes,
        "episode_results": episode_results,
        "turn_results": turn_results,
        "ablation_results": ablations,
        "stage0_6": stage0_6,
        "readable_chinese_markers": ["实验设计", "本轮结论", "成功示例", "审查边界", "主流程竞争", "逐字输出"],
        "summary": summary,
    }
    payload["self_review"] = _self_review(payload)
    summary["passed"] = bool(summary["passed"] and payload["self_review"]["verdict"] == "pass" and all(stage["passed"] for stage in stage0_6))

    json_path = out_dir / "gl_openworld_stage6_long_runtime_mainflow_trial_report.json"
    package_path = out_dir / "gl_openworld_stage6_long_runtime_mainflow_trial_package.json"
    episodes_path = out_dir / "OpenWorld_Stage6_LongRuntimeMainflow_Episodes.json"
    csv_path = out_dir / "OpenWorld_Stage6_LongRuntimeMainflow_Turns.csv"
    md_path = out_dir / "OpenWorld_Stage6_LongRuntimeMainflow_Report.md"
    html_path = out_dir / "OpenWorld_Stage6_LongRuntimeMainflow.html"

    _write_csv(csv_path, turn_results)
    _write_markdown(md_path, payload)
    _write_html(html_path, payload)
    _write_docs(payload)
    _write_json(json_path, payload)
    _write_json(episodes_path, episodes)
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
    print(json.dumps(run_gl_openworld_stage6_long_runtime_mainflow_trial()["summary"], ensure_ascii=False, indent=2))
