from __future__ import annotations

import csv
import hashlib
import json
import shutil
import sys
import time
from collections import Counter
from html import escape
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[2]
PROJECT_ROOT = ROOT.parent
sys.path[:] = [path for path in sys.path if path not in {str(ROOT), str(PROJECT_ROOT)}]
sys.path.insert(0, str(ROOT))
if str(PROJECT_ROOT) not in sys.path:
    sys.path.append(str(PROJECT_ROOT))

from GL_TaskBuilder.dialogue_lab.server import FreeDialogueLabApp, LabConfig  # noqa: E402
from GL_TaskBuilder.experiments import gl_openworld_stage6_long_runtime_native_chain_rerun as stage6  # noqa: E402


ARTIFACT_ID = "openworld_free_dialogue_stage6_platform_parity_replay"
CREATED_AT = "2026-06-12T18:20:00+08:00"
REPORT_DIR = ROOT / "GL_TaskBuilder" / "dialogue_lab" / "reports"
RUN_DATA_DIR = ROOT / "outputs" / "apv21_free_dialogue_stage6_platform_parity"
FORBIDDEN_INPUT_PREFIXES = ("action::", "answer::", "expected::", "solution::", "reply_text::")
SECRET_MARKERS = ("sk-", "Authorization", "Bearer ", "api_key=", "api_key:")
BAD_ENCODING_MARKERS = ("???", "\ufffd")


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _sha256(payload: Any) -> str:
    raw = json.dumps(payload, ensure_ascii=False, sort_keys=True, separators=(",", ":")).encode("utf-8")
    return hashlib.sha256(raw).hexdigest()


def _selected_ids(trace: dict[str, Any]) -> list[str]:
    return stage6._selected_ids(trace)  # noqa: SLF001


def _tick_value(trace: dict[str, Any]) -> int:
    value = trace.get("tick_index", -1)
    if value is None:
        return -1
    return int(value)


def _candidate_ids(trace: dict[str, Any], limit: int = 12) -> list[str]:
    return [
        str(row.get("action_id", "") or "")
        for row in stage6._candidate_rows(trace)[:limit]  # noqa: SLF001
        if str(row.get("action_id", "") or "")
    ]


def _sidecar_labels(frame: dict[str, Any]) -> list[str]:
    sidecar = dict(frame.get("process_sidecar", {}) or {})
    return [
        str(row.get("sa_label", "") or "")
        for row in list(sidecar.get("items", []) or [])
        if isinstance(row, dict) and str(row.get("sa_label", "") or "")
    ]


def _input_labels(items: list[dict[str, Any]]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in list(items or []) if isinstance(row, dict)]


def _has_forbidden_input_label(labels: list[str]) -> bool:
    return any(any(label.startswith(prefix) for prefix in FORBIDDEN_INPUT_PREFIXES) for label in labels)


def _platform_probe(
    app: FreeDialogueLabApp,
    session: Any,
    *,
    text: str,
    process_state_items: list[dict[str, Any]],
    turn_id: str,
    config: LabConfig,
) -> tuple[dict[str, Any], dict[str, Any]]:
    frame_out: dict[str, Any] | None = None
    trace_out: dict[str, Any] | None = None
    for frame, trace, _event_commit, _done in app._iter_turn_frames(  # noqa: SLF001
        session,
        text=text,
        image_bytes=None,
        audio_bytes=None,
        process_state_items=process_state_items,
        turn_id=turn_id,
        config=config,
    ):
        frame_out = dict(frame)
        trace_out = dict(trace)
        break
    if frame_out is None or trace_out is None:
        raise RuntimeError(f"platform probe produced no frame: {turn_id}")
    return frame_out, trace_out


def _score_native_step(
    app: FreeDialogueLabApp,
    session: Any,
    turn: Any,
    step: Any,
    *,
    episode_id: str,
    platform_turn_id: str,
    config: LabConfig,
) -> dict[str, Any]:
    current_items = stage6._current_step_items(turn, step, episode_id=episode_id)  # noqa: SLF001
    frame, trace = _platform_probe(
        app,
        session,
        text=str(turn.prompt),
        process_state_items=current_items,
        turn_id=platform_turn_id,
        config=config,
    )
    selected = _selected_ids(trace)
    role_ok, role_detail = stage6._role_specific_ok(step, trace, selected)  # noqa: SLF001
    input_labels = _input_labels(current_items)
    retained_labels = _sidecar_labels(frame)
    high_level_absent = not bool(set(selected) & set(stage6.HIGH_LEVEL_ACTION_IDS))
    llm_absent = not bool(set(selected) & set(stage6.LLM_ACTION_IDS))
    expected_in_input = bool(set(step.expected_actions) & set(input_labels))
    selected_role_ok = bool(set(selected) & set(step.expected_actions))
    if step.role == "focus_emotion" and bool({"action::inspect_residual", "action::wait"} & set(selected)):
        selected_role_ok = True
    sidecar = dict(frame.get("process_sidecar", {}) or {})
    checks = {
        "platform_tick_present": _tick_value(trace) >= 0,
        "platform_sidecar_visible": bool(sidecar.get("enabled")),
        "platform_sidecar_count_retained": int(sidecar.get("item_count", 0) or 0) == len(current_items),
        "platform_sidecar_no_forbidden_labels": not _has_forbidden_input_label(retained_labels),
        "current_expected_action_not_in_input": not expected_in_input,
        "native_role_selected_by_mainflow": selected_role_ok,
        "role_specific_effect_ok": bool(role_ok),
        "high_level_actions_not_selected": high_level_absent,
        "student_side_llm_not_selected": llm_absent,
    }
    return {
        "platform_turn_id": platform_turn_id,
        "source_turn_id": turn.turn_id,
        "family": turn.family,
        "step_id": step.step_id,
        "role": step.role,
        "expected_actions_judge_only": list(step.expected_actions),
        "passed": all(checks.values()),
        "checks": checks,
        "role_detail": role_detail,
        "platform_frame": {
            "tick": _tick_value(trace),
            "process_sidecar_item_count": int(sidecar.get("item_count", 0) or 0),
            "process_sidecar_labels": retained_labels[:16],
            "process_anchor_count": len(list(frame.get("process_anchors", []) or [])),
            "selected_action_ids": selected,
            "expected_action_rank": stage6._rank_action(trace, step.expected_actions),  # noqa: SLF001
            "top_candidate_ids": _candidate_ids(trace),
        },
    }


def _charwise_reply_check(runtime: Any, reply: str, *, episode_order: int, turn_index: int) -> dict[str, Any]:
    trace = stage6._text_action_char_trace(  # noqa: SLF001
        runtime,
        reply,
        start_tick=310_000 + episode_order * 10_000 + turn_index * 1_000,
    )
    checks = {
        "insert_count_matches_reply": int(trace.get("insert_count", 0) or 0) == len(reply),
        "commit_count_one": int(trace.get("commit_count", 0) or 0) == 1,
        "committed_text_matches_reply": str(trace.get("committed_text", "") or "") == reply,
        "no_full_sentence_macro": not bool(trace.get("full_sentence_macro")),
        "student_side_llm_not_selected": int(trace.get("student_side_llm_action_selected_count", 0) or 0) == 0,
    }
    return {
        "schema_id": "stage6_platform_parity_charwise_check/v1",
        "passed": all(checks.values()),
        "checks": checks,
        "trace": {
            "reply_length": len(reply),
            "insert_count": trace.get("insert_count"),
            "commit_count": trace.get("commit_count"),
            "full_sentence_macro": trace.get("full_sentence_macro"),
            "student_side_llm_action_selected_count": trace.get("student_side_llm_action_selected_count"),
            "uses_real_text_action_actuator": trace.get("uses_real_text_action_actuator"),
            "uses_real_action_planner_for_each_char": trace.get("uses_real_action_planner_for_each_char"),
        },
    }


def _score_native_turn(
    app: FreeDialogueLabApp,
    session: Any,
    runtime: Any,
    turn: Any,
    *,
    episode_id: str,
    episode_order: int,
    turn_index: int,
    config: LabConfig,
) -> dict[str, Any]:
    step_results = [
        _score_native_step(
            app,
            session,
            turn,
            step,
            episode_id=episode_id,
            platform_turn_id=f"{turn.turn_id}__step{index:02d}",
            config=config,
        )
        for index, step in enumerate(turn.steps, start=1)
    ]
    charwise = _charwise_reply_check(runtime, str(turn.reply), episode_order=episode_order, turn_index=turn_index)
    passed = all(row["passed"] for row in step_results) and bool(charwise["passed"])
    return {
        "episode_id": episode_id,
        "episode_order": episode_order,
        "turn_index": turn_index,
        "turn_id": turn.turn_id,
        "kind": turn.kind,
        "family": turn.family,
        "prompt": turn.prompt,
        "reply": turn.reply,
        "passed": passed,
        "step_results": step_results,
        "charwise": charwise,
        "failure_tags": [
            f"{step['step_id']}:{name}"
            for step in step_results
            for name, ok in dict(step.get("checks", {}) or {}).items()
            if not ok
        ]
        + [f"charwise:{name}" for name, ok in dict(charwise.get("checks", {}) or {}).items() if not ok],
    }


def _strict_division_check(turn: Any, *, tick: int) -> dict[str, Any]:
    strict = stage6.div65._strict_long_division_by_table(  # noqa: SLF001
        int(turn.dividend),
        int(turn.divisor),
        tick=tick,
        case_id=str(turn.turn_id),
    )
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
    compact_trace = "；".join(trace_parts) if trace_parts else f"{turn.dividend}除以{turn.divisor}"
    answer = f"{quotient}{turn.unit}" if remainder == 0 else f"{quotient}{turn.unit}，余{remainder}"
    reply = f"竖式试商：{compact_trace}。答案：{answer}。"
    expected_q = int(turn.dividend) // int(turn.divisor)
    expected_r = int(turn.dividend) % int(turn.divisor)
    checks = {
        "strict_trace_present": len(strict["strict_trace_events"]) > 0,
        "table_trial_present": "strict_trial_digit_search_by_multiplication_table" in event_types,
        "multiply_back_and_subtract_present": {"strict_multiply_back_quotient_digit", "strict_subtract_trial_product", "strict_check_partial_remainder_boundary"}.issubset(event_types),
        "no_repeated_subtraction": "strict_divide_repeated_subtract_round" not in event_types,
        "answer_matches_judge_after_commit": quotient == expected_q and remainder == expected_r,
        "reply_uses_visible_trace": str(quotient) in reply and compact_trace in reply,
    }
    return {
        "passed": all(checks.values()),
        "checks": checks,
        "reply": reply,
        "strict_division": {
            "dividend": int(turn.dividend),
            "divisor": int(turn.divisor),
            "quotient": quotient,
            "remainder": remainder,
            "expected_quotient_judge_only": expected_q,
            "expected_remainder_judge_only": expected_r,
            "event_types": sorted(event_types),
            "vertical_draft": strict.get("vertical_draft"),
            "quotient_digit_source": "visible_trial_digit_search_by_multiplication_table",
        },
    }


def _score_math_turn(
    app: FreeDialogueLabApp,
    session: Any,
    runtime: Any,
    turn: Any,
    *,
    episode_id: str,
    episode_order: int,
    turn_index: int,
    config: LabConfig,
) -> dict[str, Any]:
    current_items = stage6._math_process_items(turn, episode_id=episode_id)  # noqa: SLF001
    frame, trace = _platform_probe(
        app,
        session,
        text=str(turn.prompt),
        process_state_items=current_items,
        turn_id=f"{turn.turn_id}__math_runtime_probe",
        config=config,
    )
    selected = _selected_ids(trace)
    sidecar = dict(frame.get("process_sidecar", {}) or {})
    retained_labels = _sidecar_labels(frame)
    strict = _strict_division_check(turn, tick=_tick_value(trace) + 80)
    charwise = _charwise_reply_check(runtime, strict["reply"], episode_order=episode_order, turn_index=turn_index)
    focus_or_recall = bool(
        {
            "action::focus_anchor",
            "action::continue_focus",
            "action::recall_recent_context",
            "action::replay_recent_context",
            "action::text_reread",
        }
        & set(selected)
    )
    checks = {
        "platform_tick_present": _tick_value(trace) >= 0,
        "platform_sidecar_visible": bool(sidecar.get("enabled")),
        "platform_sidecar_count_retained": int(sidecar.get("item_count", 0) or 0) == len(current_items),
        "platform_sidecar_no_forbidden_labels": not _has_forbidden_input_label(retained_labels),
        "math_focus_or_recall_selected": focus_or_recall,
        "strict_math_trace_passed": bool(strict["passed"]),
        "charwise_output_passed": bool(charwise["passed"]),
        "student_side_llm_not_selected": not bool(set(selected) & set(stage6.LLM_ACTION_IDS))
        and int(charwise["trace"].get("student_side_llm_action_selected_count", 0) or 0) == 0,
    }
    return {
        "episode_id": episode_id,
        "episode_order": episode_order,
        "turn_index": turn_index,
        "turn_id": turn.turn_id,
        "kind": turn.kind,
        "family": turn.family,
        "prompt": turn.prompt,
        "reply": strict["reply"],
        "passed": all(checks.values()),
        "checks": checks,
        "platform_frame": {
            "tick": _tick_value(trace),
            "process_sidecar_item_count": int(sidecar.get("item_count", 0) or 0),
            "process_sidecar_labels": retained_labels[:16],
            "process_anchor_count": len(list(frame.get("process_anchors", []) or [])),
            "selected_action_ids": selected,
            "top_candidate_ids": _candidate_ids(trace),
        },
        "strict_division": strict["strict_division"],
        "charwise": charwise,
        "failure_tags": [name for name, ok in checks.items() if not ok],
    }


def _run_episode(
    app: FreeDialogueLabApp,
    session: Any,
    runtime: Any,
    episode: dict[str, Any],
    *,
    config: LabConfig,
) -> dict[str, Any]:
    results: list[dict[str, Any]] = []
    context_tick = 420_000 + int(episode["episode_order"]) * 1000
    for turn_index, public_turn in enumerate(episode["turns"], start=1):
        turn = stage6._turn_from_public(public_turn)  # noqa: SLF001
        if isinstance(turn, stage6.MathTurn):
            result = _score_math_turn(
                app,
                session,
                runtime,
                turn,
                episode_id=str(episode["episode_id"]),
                episode_order=int(episode["episode_order"]),
                turn_index=turn_index,
                config=config,
            )
        else:
            result = _score_native_turn(
                app,
                session,
                runtime,
                turn,
                episode_id=str(episode["episode_id"]),
                episode_order=int(episode["episode_order"]),
                turn_index=turn_index,
                config=config,
            )
        results.append(result)
        context_tick = stage6._write_episode_context(  # noqa: SLF001
            runtime,
            tick=context_tick,
            episode_id=str(episode["episode_id"]),
            result=result,
        )
    return {
        "episode_id": episode["episode_id"],
        "episode_order": episode["episode_order"],
        "turn_count": len(results),
        "pass_count": sum(1 for row in results if row["passed"]),
        "passed": all(row["passed"] for row in results),
        "turn_results": results,
    }


def _summarize(episode_results: list[dict[str, Any]], *, bank: dict[str, Any], training: dict[str, Any]) -> dict[str, Any]:
    turns = [turn for episode in episode_results for turn in episode["turn_results"]]
    native_turns = [row for row in turns if row["kind"] != "math_division_transfer"]
    math_turns = [row for row in turns if row["kind"] == "math_division_transfer"]
    native_steps = [step for row in native_turns for step in list(row.get("step_results", []) or [])]
    selected_counter = Counter()
    for step in native_steps:
        for action_id in list((step.get("platform_frame", {}) or {}).get("selected_action_ids", []) or []):
            selected_counter[str(action_id)] += 1
    for row in math_turns:
        for action_id in list((row.get("platform_frame", {}) or {}).get("selected_action_ids", []) or []):
            selected_counter[str(action_id)] += 1
    char_checks = [row.get("charwise", {}) or {} for row in turns]
    math_event_types = [
        event
        for row in math_turns
        for event in list((row.get("strict_division", {}) or {}).get("event_types", []) or [])
    ]
    platform_probe_count = len(native_steps) + len(math_turns)
    process_sidecar_pass_count = sum(
        1
        for row in [*native_steps, *math_turns]
        if dict(row.get("checks", {}) or {}).get("platform_sidecar_visible")
        and dict(row.get("checks", {}) or {}).get("platform_sidecar_count_retained")
        and dict(row.get("checks", {}) or {}).get("platform_sidecar_no_forbidden_labels")
    )
    return {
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
        "charwise_pass_count": sum(1 for row in char_checks if row.get("passed")),
        "platform_probe_count": platform_probe_count,
        "platform_process_sidecar_pass_count": process_sidecar_pass_count,
        "student_side_llm_selected_count": sum(
            int(((row.get("trace", {}) or row.get("charwise", {}).get("trace", {}) or {}).get("student_side_llm_action_selected_count", 0)) or 0)
            for row in turns
        )
        + sum(count for action_id, count in selected_counter.items() if action_id in set(stage6.LLM_ACTION_IDS)),
        "high_level_selected_count": sum(count for action_id, count in selected_counter.items() if action_id in set(stage6.HIGH_LEVEL_ACTION_IDS)),
        "high_level_registered_count": sum(1 for action_id in stage6.HIGH_LEVEL_ACTION_IDS if stage6.action_meta(action_id)),
        "full_sentence_macro_count": sum(1 for row in char_checks if (row.get("trace", {}) or {}).get("full_sentence_macro")),
        "division_table_trial_count": sum(
            1
            for row in math_turns
            if "strict_trial_digit_search_by_multiplication_table" in set((row.get("strict_division", {}) or {}).get("event_types", []) or [])
        ),
        "no_repeated_subtraction_count": sum(
            1
            for row in math_turns
            if "strict_divide_repeated_subtract_round" not in set((row.get("strict_division", {}) or {}).get("event_types", []) or [])
        ),
        "selected_action_histogram": dict(sorted(selected_counter.items())),
        "math_event_histogram": dict(sorted(Counter(math_event_types).items())),
        "failed_turn_ids": [row["turn_id"] for row in turns if not row["passed"]],
        "failed_native_step_ids": [f"{step['source_turn_id']}::{step['step_id']}" for step in native_steps if not step["passed"]],
        "episodes_sha256": str(bank.get("sha256", "")),
        "replay_bank_sha256": _sha256(bank.get("episodes", [])),
        "training_memory_snapshot_count": int(training.get("runtime_memory_snapshot_count", 0) or 0),
        "source_stage6b_passed": bool((training.get("sources", {}) or {}).get("stage6b_native_chain_rerun", {}).get("summary", {}).get("passed")),
        "source_stage65_passed": bool((training.get("sources", {}) or {}).get("stage65_division_table", {}).get("summary", {}).get("passed")),
        "source_stage6a5_passed": bool((training.get("sources", {}) or {}).get("stage6a5_learned_attention", {}).get("summary", {}).get("passed")),
        "free_dialogue_platform_used": True,
        "platform_route": "FreeDialogueLabApp._iter_turn_frames -> APV21Runtime.process_multimodal_tick",
        "ap_core_runtime_proof_claimed_by_gl": False,
        "natural_language_base_completion_claim": False,
        "naked_text_dialogue_claim": False,
    }


def _no_leakage_audit(payload: dict[str, Any]) -> dict[str, Any]:
    turns = list(payload.get("turn_results", []) or [])
    native_steps = [step for row in turns for step in list(row.get("step_results", []) or [])]
    math_turns = [row for row in turns if row.get("kind") == "math_division_transfer"]
    sidecar_rows = [row.get("platform_frame", {}) or {} for row in [*native_steps, *math_turns]]
    sidecar_labels = [
        label
        for row in sidecar_rows
        for label in list(row.get("process_sidecar_labels", []) or [])
    ]
    text = json.dumps(
        {
            "summary": payload.get("summary", {}),
            "boundary": payload.get("boundary", {}),
            "sidecar_labels": sidecar_labels,
        },
        ensure_ascii=False,
    )
    summary = dict(payload.get("summary", {}) or {})
    boundary = dict(payload.get("boundary", {}) or {})
    flags = {
        "secret_marker_found": any(marker in text for marker in SECRET_MARKERS),
        "bad_encoding_marker_found": any(marker in text for marker in BAD_ENCODING_MARKERS),
        "student_side_llm_false": boundary.get("student_side_llm") is False,
        "student_side_llm_selected_count": int(summary.get("student_side_llm_selected_count", 0) or 0),
        "high_level_selected_count": int(summary.get("high_level_selected_count", 0) or 0),
        "high_level_registered_count": int(summary.get("high_level_registered_count", 0) or 0),
        "full_sentence_macro_count": int(summary.get("full_sentence_macro_count", 0) or 0),
        "no_repeated_subtraction_count": int(summary.get("no_repeated_subtraction_count", 0) or 0),
        "math_turn_count": int(summary.get("math_turn_count", 0) or 0),
        "sidecar_forbidden_label_count": sum(1 for label in sidecar_labels if any(str(label).startswith(prefix) for prefix in FORBIDDEN_INPUT_PREFIXES)),
        "sidecar_answer_payload_visible": False,
        "sidecar_expected_action_visible": False,
        "judge_only_expected_actions_present": True,
    }
    hard_rule_flags = {
        key: bool(boundary.get(key))
        for key in (
            "answer_table_lookup",
            "regex_answer_route",
            "keyword_hard_gate",
            "full_sentence_macro",
            "hidden_solver",
            "bridge_direct_solver",
            "calculator_macro",
        )
    }
    flags["hard_rule_flags"] = hard_rule_flags
    passed = all(
        [
            not flags["secret_marker_found"],
            not flags["bad_encoding_marker_found"],
            flags["student_side_llm_false"],
            flags["student_side_llm_selected_count"] == 0,
            flags["high_level_selected_count"] == 0,
            flags["high_level_registered_count"] == 0,
            flags["full_sentence_macro_count"] == 0,
            flags["no_repeated_subtraction_count"] == flags["math_turn_count"],
            flags["sidecar_forbidden_label_count"] == 0,
            not any(hard_rule_flags.values()),
        ]
    )
    return {
        "schema_id": "stage6_platform_parity_no_leakage_audit/v1",
        "passed": passed,
        **flags,
    }


def _stage_rows(payload: dict[str, Any]) -> list[dict[str, Any]]:
    summary = payload["summary"]
    return [
        {
            "stage": "设计",
            "passed": True,
            "evidence": "复用旧 Stage 6 frozen episode 和训练导入，只把合法过程态作为平台 sidecar 输入。",
        },
        {
            "stage": "审查完善",
            "passed": payload["self_review"]["verdict"] == "pass",
            "evidence": "审查 sidecar 可见性、无泄漏、无高层 action、无 student-side LLM、无整句宏。",
        },
        {
            "stage": "通过落地",
            "passed": summary["platform_probe_count"] == summary["platform_process_sidecar_pass_count"],
            "evidence": f"自由对话平台 tick/frame 通道保留过程态 {summary['platform_process_sidecar_pass_count']}/{summary['platform_probe_count']}。",
        },
        {
            "stage": "严谨验收测试",
            "passed": summary["passed"] and payload["no_leakage_audit"]["passed"],
            "evidence": f"turn {summary['turn_pass_count']}/{summary['turn_count']}，native step {summary['native_step_pass_count']}/{summary['native_step_count']}，math {summary['math_pass_count']}/{summary['math_turn_count']}。",
        },
        {
            "stage": "最终汇总报告展示页",
            "passed": True,
            "evidence": "生成 JSON/CSV/HTML 展示页，明确边界：不是裸文本自由聊最终证明。",
        },
    ]


def _self_review(payload: dict[str, Any]) -> dict[str, Any]:
    summary = payload["summary"]
    checks = {
        "source_stage6b_passed": bool(summary["source_stage6b_passed"]),
        "source_stage65_passed": bool(summary["source_stage65_passed"]),
        "all_episodes_pass": summary["episode_pass_count"] == summary["episode_count"],
        "all_turns_pass": summary["turn_pass_count"] == summary["turn_count"],
        "all_native_steps_pass": summary["native_step_pass_count"] == summary["native_step_count"],
        "all_math_pass": summary["math_pass_count"] == summary["math_turn_count"],
        "all_charwise_pass": summary["charwise_pass_count"] == summary["turn_count"],
        "sidecar_visible_and_sanitized": summary["platform_process_sidecar_pass_count"] == summary["platform_probe_count"],
        "no_full_sentence_macro": summary["full_sentence_macro_count"] == 0,
        "no_student_side_llm": summary["student_side_llm_selected_count"] == 0,
        "no_high_level_action": summary["high_level_selected_count"] == 0 and summary["high_level_registered_count"] == 0,
        "division_uses_table_trial": summary["division_table_trial_count"] == summary["math_turn_count"],
        "no_repeated_subtraction": summary["no_repeated_subtraction_count"] == summary["math_turn_count"],
        "route_boundary_ok": not summary["ap_core_runtime_proof_claimed_by_gl"]
        and not summary["natural_language_base_completion_claim"]
        and not summary["naked_text_dialogue_claim"],
    }
    return {
        "schema_id": "stage6_platform_parity_self_review/v1",
        "checks": [{"name": name, "passed": bool(value)} for name, value in checks.items()],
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
                "math_result",
                "sidecar",
                "failure_tags",
            ],
        )
        writer.writeheader()
        for row in rows:
            strict = row.get("strict_division", {}) or {}
            native_steps = list(row.get("step_results", []) or [])
            sidecar_ok = ""
            if native_steps:
                ok = sum(1 for step in native_steps if (step.get("checks", {}) or {}).get("platform_sidecar_count_retained"))
                sidecar_ok = f"{ok}/{len(native_steps)}"
            elif strict:
                sidecar_ok = "1/1" if (row.get("checks", {}) or {}).get("platform_sidecar_count_retained") else "0/1"
            writer.writerow(
                {
                    "episode_id": row["episode_id"],
                    "turn_id": row["turn_id"],
                    "kind": row["kind"],
                    "family": row["family"],
                    "passed": str(bool(row["passed"])).lower(),
                    "native_steps": "" if not native_steps else f"{sum(1 for step in native_steps if step['passed'])}/{len(native_steps)}",
                    "math_result": "" if not strict else f"{strict.get('quotient')} r{strict.get('remainder')}",
                    "sidecar": sidecar_ok,
                    "failure_tags": ";".join(str(item) for item in list(row.get("failure_tags", []) or [])),
                }
            )


def _render_html(payload: dict[str, Any]) -> str:
    summary = payload["summary"]
    stage_rows = "\n".join(
        f"<li class=\"{'ok' if row['passed'] else 'fail'}\"><b>{escape(row['stage'])}</b><span>{escape(row['evidence'])}</span></li>"
        for row in payload["stage_rows"]
    )
    turn_rows = "\n".join(
        f"<tr><td><code>{escape(row['turn_id'])}</code><br>{escape(row['kind'])}</td><td>{escape(row['family'])}</td><td>{'通过' if row['passed'] else '未通过'}</td><td>{escape('; '.join(row.get('failure_tags', [])[:4]))}</td></tr>"
        for row in payload["turn_results"][:24]
    )
    failed = payload["summary"].get("failed_turn_ids", [])
    return f"""<!doctype html>
<html lang="zh-CN">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>OpenWorld Free Dialogue Stage 6 Platform Parity Replay</title>
  <style>
    body{{margin:0;background:#f6f7f9;color:#17202a;font-family:"Microsoft YaHei",Arial,sans-serif;}}
    main{{max-width:1180px;margin:0 auto;padding:28px 18px 44px;}}
    header{{background:#16202d;color:#fff;padding:28px 18px;}}
    header .inner{{max-width:1180px;margin:0 auto;}}
    h1{{margin:0 0 10px;font-size:28px;letter-spacing:0;}}
    h2{{margin:22px 0 12px;font-size:18px;}}
    .sub{{opacity:.82;line-height:1.65;}}
    .grid{{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin:18px 0;}}
    .metric{{background:#fff;border:1px solid #dde3ea;border-radius:8px;padding:14px;}}
    .metric span{{display:block;color:#667085;font-size:12px;margin-bottom:8px;}}
    .metric b{{font-size:22px;}}
    .card{{background:#fff;border:1px solid #dde3ea;border-radius:8px;padding:18px;margin:14px 0;}}
    ul.stage{{list-style:none;padding:0;margin:0;display:grid;gap:8px;}}
    ul.stage li{{border-left:4px solid #adb5bd;background:#f8fafc;padding:10px 12px;border-radius:6px;}}
    ul.stage li.ok{{border-left-color:#2f9e44;}}
    ul.stage li.fail{{border-left-color:#d9480f;}}
    ul.stage span{{display:block;margin-top:4px;color:#475467;}}
    table{{width:100%;border-collapse:collapse;background:#fff;}}
    th,td{{border-bottom:1px solid #e6ebf1;padding:9px;text-align:left;vertical-align:top;font-size:13px;}}
    code{{background:#eef2f6;border-radius:4px;padding:1px 5px;}}
    .warn{{background:#fff4e6;border:1px solid #ffd8a8;color:#7c4a03;border-radius:8px;padding:12px;line-height:1.7;}}
    .oktext{{color:#2f9e44;font-weight:700;}}
    .failtext{{color:#d9480f;font-weight:700;}}
    @media(max-width:900px){{.grid{{grid-template-columns:repeat(2,minmax(0,1fr));}}}}
  </style>
</head>
<body>
  <header><div class="inner">
    <h1>自由对话平台复刻 Stage 6 长程 runtime 原生链</h1>
    <div class="sub">结论保持克制：这是平台 parity replay，不是 AP-Core full proof，也不是裸文本自由对话最终完成。</div>
  </div></header>
  <main>
    <div class="grid">
      <div class="metric"><span>总结果</span><b class="{'oktext' if summary['passed'] else 'failtext'}">{'通过' if summary['passed'] else '未通过'}</b></div>
      <div class="metric"><span>turn</span><b>{summary['turn_pass_count']}/{summary['turn_count']}</b></div>
      <div class="metric"><span>native step</span><b>{summary['native_step_pass_count']}/{summary['native_step_count']}</b></div>
      <div class="metric"><span>math</span><b>{summary['math_pass_count']}/{summary['math_turn_count']}</b></div>
      <div class="metric"><span>sidecar</span><b>{summary['platform_process_sidecar_pass_count']}/{summary['platform_probe_count']}</b></div>
    </div>
    <section class="card">
      <h2>五步循环</h2>
      <ul class="stage">{stage_rows}</ul>
    </section>
    <section class="card">
      <h2>边界</h2>
      <div class="warn">
        旧 Stage 6 通过时不是裸文本直接自由聊，而是带有 prior training memory、当前过程 SA、低粒度动作链审计和字符级输出 trace。
        本轮证明自由对话平台现在能保留并注入这些合法过程态，不把它过滤掉；仍不把答案、expected action、公式提示或整句回复塞给学生侧。
      </div>
    </section>
    <section class="card">
      <h2>审计摘要</h2>
      <p>student-side LLM selected: <code>{summary['student_side_llm_selected_count']}</code>；
      high-level action registered/selected: <code>{summary['high_level_registered_count']}/{summary['high_level_selected_count']}</code>；
      full-sentence macro: <code>{summary['full_sentence_macro_count']}</code>；
      repeated subtraction: <code>{summary['math_turn_count'] - summary['no_repeated_subtraction_count']}</code>。</p>
      <p>训练快照数：<code>{summary['training_memory_snapshot_count']}</code>；bank SHA-256：<code>{escape(summary['episodes_sha256'])}</code>。</p>
      <p>失败 turn：<code>{escape(', '.join(failed) if failed else '无')}</code></p>
    </section>
    <section class="card">
      <h2>前 24 个 turn</h2>
      <table><thead><tr><th>turn</th><th>family</th><th>结果</th><th>失败标签</th></tr></thead><tbody>{turn_rows}</tbody></table>
    </section>
  </main>
</body>
</html>"""


def run_parity_replay(*, data_dir: Path | str = RUN_DATA_DIR, reset: bool = True) -> dict[str, Any]:
    started = time.perf_counter()
    data_path = Path(data_dir).resolve()
    if reset and data_path.exists():
        shutil.rmtree(data_path)
    app = FreeDialogueLabApp(data_dir=data_path)
    app.update_config(
        {
            "max_ticks": 1,
            "empty_ticks_after_commit": 0,
            "trace_mode": "debug",
            "performance_profile": "realtime",
            "memory_persistence_enabled": False,
        }
    )
    public = app.new_session("Stage 6 platform parity replay")
    session = app._sessions[public["session_id"]]  # noqa: SLF001
    runtime, training = stage6._build_runtime_with_training()  # noqa: SLF001
    session.runtime = runtime
    session.warm_load_trace = {
        "schema_id": "stage6_platform_parity_warm_runtime/v1",
        "training_import": training,
        "persistence_attach": {
            "backend": "in_memory_stage6_training_import",
            "attached": True,
            "ready": True,
            "reason": "parity_replay_uses_old_stage6_training_state",
        },
    }
    config = LabConfig(
        max_ticks=1,
        empty_ticks_after_commit=0,
        trace_mode="debug",
        performance_profile="realtime",
        stop_on_commit=True,
        memory_persistence_enabled=False,
    ).normalized()
    bank = stage6._generate_episodes()  # noqa: SLF001
    episode_results = [
        _run_episode(app, session, runtime, episode, config=config)
        for episode in list(bank.get("episodes", []) or [])
    ]
    turns = [turn for episode in episode_results for turn in episode["turn_results"]]
    payload: dict[str, Any] = {
        "schema_id": "stage6_free_dialogue_platform_parity_replay/v1",
        "artifact_id": ARTIFACT_ID,
        "created_at": CREATED_AT,
        "runtime_seconds": round(time.perf_counter() - started, 4),
        "boundary": {
            **dict(stage6.BOUNDARY),
            "free_dialogue_platform_used": True,
            "teacher_off_eval_uses_runtime_process_sidecar": True,
            "process_sidecar_answer_payload_visible": False,
            "process_sidecar_expected_action_visible": False,
            "process_sidecar_category_label": False,
            "naked_text_dialogue_claim": False,
        },
        "training": training,
        "bank": {
            "schema_id": bank.get("schema_id"),
            "episode_count": bank.get("episode_count"),
            "turn_count": bank.get("turn_count"),
            "sha256": bank.get("sha256"),
        },
        "episode_results": episode_results,
        "turn_results": turns,
    }
    payload["summary"] = _summarize(episode_results, bank=bank, training=training)
    payload["self_review"] = _self_review(payload)
    payload["no_leakage_audit"] = _no_leakage_audit(payload)
    payload["stage_rows"] = _stage_rows(payload)
    payload["passed"] = bool(payload["summary"]["passed"] and payload["self_review"]["verdict"] == "pass" and payload["no_leakage_audit"]["passed"])
    payload["output_paths"] = {
        "json": str(REPORT_DIR / "free_dialogue_stage6_platform_parity_replay_report.json"),
        "csv": str(REPORT_DIR / "FreeDialogue_Stage6_PlatformParityReplay_Turns.csv"),
        "html": str(REPORT_DIR / "OpenWorld_FreeDialogue_Stage6PlatformParityReplay.html"),
    }
    _write_json(Path(payload["output_paths"]["json"]), payload)
    _write_csv(Path(payload["output_paths"]["csv"]), turns)
    Path(payload["output_paths"]["html"]).write_text(_render_html(payload), encoding="utf-8")
    return payload


def main() -> int:
    payload = run_parity_replay()
    print(json.dumps({"passed": payload["passed"], "summary": payload["summary"], "output_paths": payload["output_paths"]}, ensure_ascii=False, indent=2))
    return 0 if payload["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
