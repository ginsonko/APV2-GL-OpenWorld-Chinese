from __future__ import annotations

import json
import sys
from dataclasses import replace
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from config.defaults import RuntimeConfig, ShortTermSlotConfig
from core.runtime.engine import APV21Runtime
from memory.spacetime.transition_store import TransitionStore
from memory.store import MemoryStore


def _round4(value: float) -> float:
    return round(float(value), 4)


def _item(label: str, *, real: float = 1.0, virtual: float = 0.0, source_type: str = "external_text") -> dict:
    token = str(label).split("::")[-1]
    return {
        "sa_label": str(label),
        "display_text": token,
        "family": "text",
        "source_type": source_type,
        "real_energy": float(real),
        "virtual_energy": float(virtual),
        "cognitive_pressure": float(real - virtual),
    }


def _memory(*, recall_top_k: int = 4, predict_top_k: int = 4) -> MemoryStore:
    return MemoryStore(
        recall_top_k=recall_top_k,
        predict_top_k=predict_top_k,
        prediction_energy_scale=0.72,
        max_snapshots_per_kind=96,
        candidate_limit=48,
        scoring_candidate_limit=48,
        online_enabled=True,
        online_min_support_to_promote=1,
        online_per_tick_update_limit=64,
        transition_learned_weight=0.18,
    )


def _write(memory: MemoryStore, tick: int, labels: list[str], source_text: str) -> dict:
    return memory.write_snapshot(
        tick_index=int(tick),
        memory_kind="state",
        items=[_item(label) for label in labels],
        focus_labels=[],
        source_text=source_text,
    )


def _labels(rows: list[dict]) -> list[str]:
    return [str(row.get("sa_label", "") or "") for row in rows or [] if str(row.get("sa_label", "") or "")]


def _verdict(passed: bool, partial: bool = False) -> str:
    if passed:
        return "pass"
    if partial:
        return "partial"
    return "fail"


def run_feedback_repair_experiment() -> dict:
    memory = _memory()
    memory.write_snapshot(
        tick_index=12,
        memory_kind="state",
        items=[
            {
                **_item("text::bad", real=0.42, source_type="internal_draft_read"),
                "last_seen_tick": 12,
                "anchor_meta": {
                    "schema_id": "draft_read_token/v1",
                    "event_type": "draft_read_token",
                    "token": "bad",
                    "feedback_outcome": "punished",
                    "feedback_punishment": 0.62,
                    "feedback_reward": 0.0,
                    "feedback_correctness": 0.0,
                    "used_in_strict_teacher_off_input": False,
                },
            },
            {
                **_item("text::ok", real=0.30, source_type="external_teacher"),
                "last_seen_tick": 12,
                "anchor_meta": {
                    "schema_id": "draft_read_token/v1",
                    "event_type": "draft_read_token",
                    "token": "ok",
                    "feedback_outcome": "rewarded",
                    "feedback_punishment": 0.0,
                    "feedback_reward": 0.50,
                    "feedback_correctness": 0.7,
                    "current_read_tick": True,
                    "current_glyph_role": "read_tick_target",
                    "prediction_payload_priority": "current_glyph_character",
                    "used_in_strict_teacher_off_input": False,
                },
            },
        ],
        focus_labels=[],
        source_text="feedback repair probe",
    )
    snapshot = memory.latest_snapshot("state") or {}
    payload = list(snapshot.get("prediction_payload_items", []) or [])
    payload_labels = _labels(payload)
    repair_rows = [row for row in payload if str(row.get("sa_label", "")).startswith("text_revision_opportunity::negative_feedback::bad")]
    positive_bad_present = "text::bad" in payload_labels
    repair_present = bool(repair_rows)
    meta = dict((repair_rows[0].get("anchor_meta", {}) if repair_rows else {}) or {})
    passed = bool(
        not positive_bad_present
        and repair_present
        and meta.get("feedback_outcome") == "repair"
        and meta.get("source_feedback_outcome") == "punished"
        and meta.get("positive_text_prediction_allowed") is False
    )
    return {
        "experiment": "FeedbackRepair-1",
        "design": "Punishment-dominant text is projected into repair context instead of positive text prediction.",
        "verdict": _verdict(passed, repair_present and not positive_bad_present),
        "observed": {
            "payload_labels": payload_labels,
            "positive_bad_present": positive_bad_present,
            "repair_present": repair_present,
            "repair_meta": meta,
        },
        "boundary": {
            "second_feedback_system": False,
            "uses_reward_punishment_correctness": True,
            "answer_table_lookup": False,
            "student_side_llm": False,
        },
    }


def run_short_term_slot_continuity_experiment() -> dict:
    runtime = APV21Runtime()
    runtime.process_text_tick("alpha")
    runtime.process_text_tick("alpha beta")
    trace = runtime.process_text_tick("alpha beta gamma")
    slot_trace = dict(trace.get("short_term_slot", {}) or {})
    slot_items = list(slot_trace.get("items", []) or [])
    slot_probe_labels = _labels(slot_items)[:8]
    state_readback_rows = runtime.state_pool.rows_for_labels(slot_probe_labels)
    state_readback_labels = _labels(state_readback_rows)
    state_memory_snapshot = runtime.memory.latest_snapshot("state") or {}
    state_memory_labels = _labels(list(state_memory_snapshot.get("items", []) or []))
    slot_snapshot = runtime.memory.latest_snapshot("short_term_slot") or {}
    slot_snapshot_labels = _labels(list(slot_snapshot.get("items", []) or []))

    disabled_config = replace(
        RuntimeConfig(),
        short_term_slot=ShortTermSlotConfig(enabled=False),
    )
    disabled_runtime = APV21Runtime(config=disabled_config)
    disabled_trace = disabled_runtime.process_text_tick("alpha beta gamma")
    disabled_slot_trace = dict(disabled_trace.get("short_term_slot", {}) or {})
    disabled_state_memory = disabled_runtime.memory.latest_snapshot("state") or {}
    disabled_state_labels = _labels(list(disabled_state_memory.get("items", []) or []))

    slot_virtual_mass = sum(float(row.get("virtual_energy", 0.0) or 0.0) for row in slot_items)
    has_summary = "short_term_slot::summary" in _labels(slot_items)
    has_order = any(label.startswith("short_term_slot::order::") for label in _labels(slot_items))
    state_pool_readback = bool(state_readback_rows)
    state_memory_written = any(label.startswith("short_term_slot::") for label in state_memory_labels)
    snapshot_written = bool(slot_snapshot_labels)
    disabled_clean = not any(label.startswith("short_term_slot::") for label in disabled_state_labels)
    passed = bool(has_summary and has_order and state_pool_readback and state_memory_written and snapshot_written and slot_virtual_mass > 0.0 and disabled_clean)
    return {
        "experiment": "ShortTermSlotContinuity-1",
        "design": "Each tick's focus packet becomes a narrative inner-sense SA packet with virtual energy.",
        "verdict": _verdict(passed, state_pool_readback and snapshot_written),
        "observed": {
            "slot_summary": dict(slot_trace.get("slot_summary", {}) or {}),
            "slot_item_labels": _labels(slot_items),
            "slot_virtual_mass": _round4(slot_virtual_mass),
            "state_pool_readback_labels": state_readback_labels,
            "state_memory_contains_short_term_slot": state_memory_written,
            "short_term_slot_snapshot_labels": slot_snapshot_labels,
            "disabled_slot_trace": disabled_slot_trace,
            "disabled_state_contains_short_term_slot": not disabled_clean,
        },
        "boundary": {
            "external_input_directly_as_native_feeling": False,
            "slot_is_narrative_inner_sense_packet": True,
        },
    }


def run_residual_b_recall_experiment() -> dict:
    memory = _memory(recall_top_k=3, predict_top_k=3)
    _write(memory, 1, ["text::A", "text::B"], "cluster_ab")
    _write(memory, 2, ["text::C", "text::D"], "cluster_cd")
    _write(memory, 3, ["text::A"], "cluster_a_only")
    query = [_item("text::A", real=1.25), _item("text::B", real=1.20), _item("text::C", real=1.10)]
    residual_rows = memory.recall_residual(query, memory_kind="state", top_k=3)
    one_shot_rows = memory.recall(query, memory_kind="state", top_k=3)
    winners = [str(row.get("source_text", "") or "") for row in residual_rows]
    one_shot = [str(row.get("source_text", "") or "") for row in one_shot_rows]
    traces = [dict(row.get("residual_absorption", {}) or {}) for row in residual_rows if row.get("residual_absorption")]
    distinct_winners = len({str(row.get("memory_id", "") or "") for row in residual_rows}) == len(residual_rows)
    mass_declines = all(float(trace.get("residual_mass_after", 0.0) or 0.0) < float(trace.get("residual_mass_before", 0.0) or 0.0) for trace in traces)
    first_absorbs_ab = bool(traces and {"text::A", "text::B"} & set(traces[0].get("matched_labels", []) or []))
    later_reaches_c = any("text::C" in set(trace.get("matched_labels", []) or []) for trace in traces[1:]) or any(w == "cluster_cd" for w in winners[1:])
    passed = bool(distinct_winners and mass_declines and first_absorbs_ab and later_reaches_c)
    return {
        "experiment": "ResidualBRecall-1",
        "design": "B recall selects one winner per round and weakens the SA mass matched by that winner.",
        "verdict": _verdict(passed, distinct_winners and bool(traces)),
        "observed": {
            "residual_winners": winners,
            "one_shot_winners": one_shot,
            "residual_absorption_trace": traces,
            "distinct_winners": distinct_winners,
            "mass_declines": mass_declines,
            "later_reaches_unabsorbed_c": later_reaches_c,
        },
        "boundary": {
            "one_shot_top_k_replacement": False,
            "winner_take_all_only": False,
        },
    }


def run_successor_lag_experiment() -> dict:
    store = TransitionStore()
    store.register_snapshot({"memory_id": "m0", "memory_kind": "state", "tick_index": 0, "items": []})
    for idx, label in [(1, "text::next"), (2, "text::second"), (3, "text::third")]:
        store.register_snapshot(
            {
                "memory_id": f"m{idx}",
                "memory_kind": "state",
                "tick_index": idx,
                "prediction_payload_items": [_item(label, real=1.0)],
            }
        )
        store.link_successor("state", "m0", f"m{idx}")
    shaped = store.successors("state", "m0", top_k=3, prediction_energy_scale=1.0, lag_shaping_enabled=True)
    flat = store.successors("state", "m0", top_k=3, prediction_energy_scale=1.0, lag_shaping_enabled=False)
    shaped_kernels = [float(row.get("successor_lag_kernel", 0.0) or 0.0) for row in shaped]
    flat_kernels = [float(row.get("successor_lag_kernel", 0.0) or 0.0) for row in flat]
    predicted_energy = [
        float((row.get("predicted_items", [{}]) or [{}])[0].get("virtual_energy", 0.0) or 0.0)
        for row in shaped
    ]
    passed = bool(
        len(shaped_kernels) >= 3
        and shaped_kernels[0] == 1.0
        and 0.40 <= shaped_kernels[1] <= 0.44
        and 0.08 <= shaped_kernels[2] < shaped_kernels[1]
        and all(kernel == 1.0 for kernel in flat_kernels)
        and predicted_energy[0] > predicted_energy[1] > predicted_energy[2]
    )
    return {
        "experiment": "SuccessorLag-1",
        "design": "Successor prediction has a next-tick peak, a sharp second-tick drop, and a decaying tail.",
        "verdict": _verdict(passed, len(shaped_kernels) >= 2 and shaped_kernels[0] > shaped_kernels[1]),
        "observed": {
            "shaped_rows": [
                {
                    "successor_memory_id": row.get("successor_memory_id"),
                    "lag": row.get("successor_lag_ticks"),
                    "kernel": row.get("successor_lag_kernel"),
                    "predicted_labels": _labels(list(row.get("predicted_items", []) or [])),
                    "predicted_energy": [
                        item.get("virtual_energy")
                        for item in list(row.get("predicted_items", []) or [])
                    ],
                }
                for row in shaped
            ],
            "flat_kernels_when_ablation_disables_lag_shape": flat_kernels,
        },
        "boundary": {
            "fixed_ngram_gate": False,
            "lag_shape_is_energy_distribution": True,
        },
    }


def run_open_loop_ablation_experiment() -> dict:
    runtime = APV21Runtime()
    for _ in range(4):
        runtime.process_text_tick("sun")
        runtime.process_text_tick("moon")
        runtime.process_text_tick("star")
    trace = runtime.process_text_tick("sun", memory_bootstrap=True)
    fast_cn_items = [
        item
        for branch in trace.get("fast_system", {}).get("cn", []) or []
        for item in branch.get("predicted_items", []) or []
    ]
    predicted_labels = _labels(fast_cn_items)
    slot_labels = _labels(list(trace.get("short_term_slot", {}).get("items", []) or []))

    no_slot_runtime = APV21Runtime(
        config=replace(RuntimeConfig(), short_term_slot=ShortTermSlotConfig(enabled=False))
    )
    for _ in range(4):
        no_slot_runtime.process_text_tick("sun")
        no_slot_runtime.process_text_tick("moon")
        no_slot_runtime.process_text_tick("star")
    no_slot_trace = no_slot_runtime.process_text_tick("sun", memory_bootstrap=True)
    no_slot_labels = _labels(list(no_slot_trace.get("short_term_slot", {}).get("items", []) or []))

    memory = _memory(recall_top_k=3, predict_top_k=3)
    _write(memory, 1, ["text::sun", "text::warm"], "sun_warm")
    _write(memory, 2, ["text::moon", "text::quiet"], "moon_quiet")
    residual = memory.recall_residual([_item("text::sun"), _item("text::moon")], memory_kind="state", top_k=2)
    ordinary = memory.recall([_item("text::sun"), _item("text::moon")], memory_kind="state", top_k=2)
    residual_has_trace = any(row.get("residual_absorption") for row in residual)

    expected_successor_seen = "text::moon" in predicted_labels or any("moon" in str(label) for label in predicted_labels)
    slot_ablation_effect = bool(slot_labels and not no_slot_labels)
    residual_ablation_effect = bool(residual_has_trace and not any(row.get("residual_absorption") for row in ordinary))
    passed = bool(expected_successor_seen and slot_ablation_effect and residual_ablation_effect)
    return {
        "experiment": "OpenLoopAblation-1",
        "design": "A small teacher-off token loop should expose successor prediction while ablations remove their specific traces.",
        "verdict": _verdict(passed, expected_successor_seen and (slot_ablation_effect or residual_ablation_effect)),
        "observed": {
            "predicted_labels_after_sun": predicted_labels[:16],
            "short_term_slot_labels_enabled": slot_labels[:16],
            "short_term_slot_labels_disabled": no_slot_labels[:16],
            "slot_ablation_effect": slot_ablation_effect,
            "residual_winners": [row.get("source_text") for row in residual],
            "ordinary_winners": [row.get("source_text") for row in ordinary],
            "residual_ablation_effect": residual_ablation_effect,
        },
        "boundary": {
            "teacher_off_probe": True,
            "student_side_llm": False,
            "answer_table_lookup": False,
            "full_sentence_macro": False,
        },
    }


def run_acceptance_suite() -> dict:
    experiments = [
        run_feedback_repair_experiment(),
        run_short_term_slot_continuity_experiment(),
        run_residual_b_recall_experiment(),
        run_successor_lag_experiment(),
        run_open_loop_ablation_experiment(),
    ]
    counts = {
        "pass": sum(1 for row in experiments if row.get("verdict") == "pass"),
        "partial": sum(1 for row in experiments if row.get("verdict") == "partial"),
        "fail": sum(1 for row in experiments if row.get("verdict") == "fail"),
    }
    return {
        "schema_id": "apv22_core_loop_acceptance/v1",
        "generated_at": datetime.now().isoformat(timespec="seconds"),
        "ap_core_scope_only": True,
        "gl_learning_protocol_scope": False,
        "experiments": experiments,
        "summary": {
            **counts,
            "all_passed": counts["fail"] == 0 and counts["partial"] == 0,
            "acceptance_policy": "pass_requires_module_specific_trace_and_expected_behavior",
        },
    }


def write_outputs(result: dict, *, output_root: Path | None = None) -> dict:
    stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    out_dir = output_root or (ROOT / "outputs" / f"apv22_core_loop_acceptance_{stamp}")
    out_dir.mkdir(parents=True, exist_ok=True)
    json_path = out_dir / "apv22_core_loop_acceptance.json"
    md_path = out_dir / "apv22_core_loop_acceptance_report.md"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# APV2.2 Core Loop Acceptance Report",
        "",
        f"- generated_at: `{result.get('generated_at')}`",
        f"- all_passed: `{result.get('summary', {}).get('all_passed')}`",
        f"- pass: `{result.get('summary', {}).get('pass')}`",
        f"- partial: `{result.get('summary', {}).get('partial')}`",
        f"- fail: `{result.get('summary', {}).get('fail')}`",
        "",
        "## Experiments",
        "",
    ]
    for row in result.get("experiments", []) or []:
        lines.extend(
            [
                f"### {row.get('experiment')}",
                "",
                f"- verdict: `{row.get('verdict')}`",
                f"- design: {row.get('design')}",
                f"- boundary: `{json.dumps(row.get('boundary', {}), ensure_ascii=False)}`",
                "",
            ]
        )
    md_path.write_text("\n".join(lines), encoding="utf-8")
    return {
        "output_dir": str(out_dir),
        "json_path": str(json_path),
        "markdown_path": str(md_path),
    }


def main() -> int:
    result = run_acceptance_suite()
    paths = write_outputs(result)
    result["artifacts"] = paths
    print(json.dumps({"summary": result["summary"], "artifacts": paths}, ensure_ascii=False, indent=2))
    return 0 if bool(result.get("summary", {}).get("all_passed", False)) else 1


if __name__ == "__main__":
    raise SystemExit(main())
